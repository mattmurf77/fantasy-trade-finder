"""
sleeper_trades_service.py — capture executed Sleeper league trades.

Market-data readiness (operator directive 2026-07-26; PRD #43 Phase-1 data
foundation / backlog #26). Sleeper's documented public v1 API exposes every
completed transaction per league per leg:

    GET https://api.sleeper.app/v1/league/<league_id>/transactions/<week>

Rows with type="trade" and status="complete" are the raw material for a
future observed-market value model and league-specific market signals.
FTF previously threw these away on every sync — this module stores them,
RAW plus lightly normalized, into `sleeper_trades`
(database.record_sleeper_trades — idempotent on transaction_id).

Capture ONLY: no scoring, no aggregation, no UI. Called from
session_init's background daemon behind flag `market.trade_capture`,
same best-effort contract as trade_block_service / owned-pick sync —
a Sleeper flake just misses one pass; the next sync self-heals because
inserts are idempotent.
"""

from __future__ import annotations

import json
import logging
import urllib.request
from datetime import date, datetime, timezone

from .database import (
    has_manager_profile_capture,
    has_sleeper_trades,
    load_manager_profile_suppressions,
    load_sleeper_trades,
    load_sleeper_waiver_moves,
    record_sleeper_trades,
    record_sleeper_waiver_moves,
    replace_manager_profiles,
)

log = logging.getLogger(__name__)

SLEEPER_API_BASE = "https://api.sleeper.app/v1"

# Sleeper legs run 1..18 (regular season + playoffs); offseason trades land
# on leg 1. The full sweep is the FIRST-TIME backfill for a league — it keeps
# capture complete regardless of when in the season a league is first synced.
# After that only the live legs can gain rows (see `sweep_weeks`).
WEEKS = range(1, 19)

# Tuesday that opens leg 1 of the current NFL regular season (Sleeper rolls
# `leg` on Tuesday, after Monday night; kickoff is the Thursday after).
# Sleeper publishes the authoritative value at /v1/state/nfl, but nothing in
# FTF fetches that endpoint — adding it would spend one upstream call per
# session init, which is exactly what the incremental sweep below exists to
# save. Bump this constant each September.
SEASON_START = date(2026, 9, 8)
LAST_WEEK = 18

# Same rationale as trade_block_service — Cloudflare 1010-bans naked
# urllib UAs.
_HEADERS = {
    "accept": "application/json",
    "user-agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
}


def fetch_week_transactions(
    league_id: str, week: int, *, _opener=None, timeout: int = 15
) -> list:
    """Fetch one leg's raw transaction list. Public read — no auth.

    `_opener` injects a fake urlopen in tests (same pattern as
    trade_block_service / sleeper_write / espn_service).
    """
    if str(league_id).startswith("qa_tp:"):   # onboarding test profile: never reach Sleeper by a namespaced id
        raise ValueError("test-profile league id")
    url = f"{SLEEPER_API_BASE}/league/{league_id}/transactions/{week}"
    from . import review_world as _rw
    if _rw.handles(url):      # review account: answered locally, never Sleeper
        payload = _rw.answer(url)
        return payload if isinstance(payload, list) else []
    request = urllib.request.Request(url)
    for k, v in _HEADERS.items():
        request.add_header(k, v)
    opener = _opener or urllib.request.urlopen
    # obs.api_events — `_sleeper_get` bypass site #3 (sleeper.md §6.3). The
    # 18-week sweep makes this the highest-frequency Sleeper class; success
    # sampling (obs_success_sample_n) keeps its volume bounded.
    from . import api_observability as _api_obs
    from . import sleeper_http as _sleeper_http   # S0 — the shared 429 circuit
    with _sleeper_http.guard(league_id), \
            _api_obs.observe_call("sleeper", "league.transactions",
                                  active=_opener is None,
                                  league_id=league_id, week=week) as _ob:
        with opener(request, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
        payload = json.loads(raw)
        _ob.ok(status=200, response_bytes=len(raw))
    return payload if isinstance(payload, list) else []


def parse_trade_transactions(txns: list, league_id: str) -> list[dict]:
    """Filter a raw transaction list to completed trades and normalize into
    `sleeper_trades` rows. Pure — no I/O.

    The full payload is retained in `raw`; the normalized columns are a
    convenience projection (adds/drops maps, traded picks, FAAB moves),
    never the source of truth.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    rows: list[dict] = []
    for t in txns or []:
        if not isinstance(t, dict):
            continue
        if t.get("type") != "trade" or t.get("status") != "complete":
            continue
        txid = t.get("transaction_id")
        if not txid:
            continue
        traded_at = None
        try:
            ms = t.get("status_updated")
            if ms:
                traded_at = datetime.fromtimestamp(
                    int(ms) / 1000.0, tz=timezone.utc
                ).isoformat()
        except (TypeError, ValueError, OSError):
            traded_at = None
        week = None
        try:
            week = int(t.get("leg")) if t.get("leg") is not None else None
        except (TypeError, ValueError):
            week = None
        rows.append({
            "transaction_id": str(txid),
            "league_id":      str(league_id),
            "week":           week,
            "traded_at":      traded_at,
            "synced_at":      now_iso,
            "roster_ids":     json.dumps(t.get("roster_ids") or []),
            "adds":           json.dumps(t.get("adds") or {}),
            "drops":          json.dumps(t.get("drops") or {}),
            "draft_picks":    json.dumps(t.get("draft_picks") or []),
            "waiver_budget":  json.dumps(t.get("waiver_budget") or []),
            "raw":            json.dumps(t),
        })
    return rows


def current_nfl_week(today: date | None = None) -> int | None:
    """The live NFL leg (1..18), or None when there is no live leg.

    Derived from `SEASON_START` rather than a network read — see that
    constant. None means OFFSEASON (before leg 1 or after leg 18); callers
    must treat it as "no live leg", never as leg 1.
    """
    today = today or datetime.now(timezone.utc).date()
    week = ((today - SEASON_START).days // 7) + 1
    return week if 1 <= week <= LAST_WEEK else None


def sweep_weeks(league_id: str, today: date | None = None,
                *, profiles: bool = False) -> list[int]:
    """Which legs `sync_league_trades` should fetch for this league.

    A league with NO captured rows gets the full 1..18 backfill once. After
    that only the live leg and the one before it can produce new rows — a
    completed trade never mutates, and the leg it lands on can slip by one
    when Sleeper processes an accepted trade late in the week.

    OFFSEASON (`current_nfl_week()` is None) returns [1]: Sleeper books every
    offseason trade on leg 1 of the league's season (see the module note),
    and dynasty's heaviest trading window IS the offseason, so an
    already-swept league keeps one live leg all year.

    `profiles=True` (flag `market.manager_profiles`) adds ONE more reason to
    backfill: a league whose profile capture has not completed a season
    sweep yet (`has_manager_profile_capture`). That is the only extra
    Sleeper traffic the profile capture ever causes — 18 legs, once per
    league — because waiver history before the live legs is otherwise lost.
    `profiles=False` is byte-identical to the pre-profile behavior.
    """
    if not has_sleeper_trades(league_id) or (
            profiles and not has_manager_profile_capture(league_id)):
        return list(WEEKS)
    week = current_nfl_week(today)
    if week is None:
        return [1]
    return [w for w in (week - 1, week) if w >= 1]


def sync_league_trades(league_id: str, *, _opener=None,
                       profiles: bool = False,
                       rosters: list | None = None,
                       league_meta: dict | None = None,
                       players_fn=None,
                       live_user: str | None = None) -> int:
    """Sweep this league's live legs (or backfill all 18 on the first pass),
    store completed trades. Returns the number of NEW trades captured (0 in
    steady state).

    Per-week fetch failures are logged and skipped — one bad leg must not
    drop the rest of the sweep.

    `profiles=True` (flag `market.manager_profiles`, decided by the caller)
    also keeps the waiver / free-agent rows of the SAME payloads and then
    rebuilds the league's manager profiles — no extra fetch beyond the
    one-time backfill in `sweep_weeks`. It needs the caller's `rosters`
    (the daemon's shared `/rosters` read) to attribute anything; without
    them the profile step is skipped entirely, backfill included, so a
    missing roster map can never cost 18 calls per sync. The profile step
    is best-effort and can never fail or change the trade capture.
    `live_user` (the daemon's caller) puts the profile write under that
    account's users-row lock; a deleted account writes no profile.
    """
    profiles = bool(profiles and rosters)
    weeks = sweep_weeks(league_id, profiles=profiles)
    rows: list[dict] = []
    moves: list[dict] = []
    failed_weeks = 0
    for week in weeks:
        try:
            txns = fetch_week_transactions(league_id, week, _opener=_opener)
        except Exception as e:
            failed_weeks += 1
            log.warning("trade capture: league %s week %d fetch failed: %s",
                        league_id, week, e)
            continue
        rows.extend(parse_trade_transactions(txns, league_id))
        if profiles:
            from .manager_profiles import parse_waiver_transactions
            moves.extend(parse_waiver_transactions(txns, league_id))
    n_new = record_sleeper_trades(rows)
    if profiles:
        try:
            record_sleeper_waiver_moves(moves)
            # A backfill that lost a leg writes no profile — no profile rows
            # means no `has_manager_profile_capture` marker, so the next sync
            # re-runs the whole (idempotent) backfill instead of leaving a
            # permanent hole in the season.
            if not (failed_weeks and len(weeks) == len(WEEKS)):
                capture_manager_profiles(league_id, rosters=rosters,
                                         league_meta=league_meta,
                                         players_fn=players_fn,
                                         live_user=live_user)
        except Exception as e:
            log.warning("manager profiles: league %s capture failed: %s",
                        league_id, e)
    return n_new


def capture_manager_profiles(league_id: str, *, rosters: list,
                             league_meta: dict | None,
                             players_fn=None, now=None,
                             live_user: str | None = None) -> int:
    """Rebuild one league's manager_profiles from everything stored for it
    (sleeper_trades + sleeper_waiver_moves). No network: the rosters and
    league meta are the caller's already-fetched payloads, players come
    from our own table. Owners on the deletion suppression list
    (manager_profile_suppressions) get no row. Returns rows written (0 =
    nothing to attribute, previous rows kept)."""
    from .manager_profiles import build_league_profiles
    trades = [json.loads(r["raw"])
              for r in load_sleeper_trades(league_id, limit=100_000)]
    moves = [json.loads(r["raw"]) for r in load_sleeper_waiver_moves(league_id)]
    ids: set[str] = set()
    for t in trades + moves:
        for k in ("adds", "drops"):
            if isinstance(t.get(k), dict):
                ids.update(str(p) for p in t[k])
    if players_fn is None:
        from .database import load_players_by_ids as players_fn
    players = players_fn(sorted(ids)) if ids else {}
    rows = build_league_profiles(
        league_id, trades=trades, moves=moves, rosters=rosters,
        players=players, league_meta=league_meta, now=now)
    # Q-040 (D-282): no row for an owner who deleted their account. One read
    # for the league's owners; the builder stays a pure leaf.
    suppressed = load_manager_profile_suppressions(r["owner_id"] for r in rows)
    rows = [r for r in rows if r["owner_id"] not in suppressed]
    return replace_manager_profiles(league_id, rows, live_user=live_user)
