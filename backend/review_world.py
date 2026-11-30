"""
review_world.py — the App Review sign-in: a made-up Sleeper league served by us.

Plan: docs/plans/review-account/ (scope.md, runbook.md). A leaf: imports only
the standard library; server.py wires the flag reader and the NFL-state reader
in at import (`configure`).

WHAT IT IS. App Review types a sign-in name into the app's normal "Sleeper
username" field. When the gate is open and the name is configured, the server
answers every Sleeper read for that name, its user id and its league from this
module: a 12-team superflex TE-premium dynasty league ("Gridiron Dynasty
League", the league the App Store screenshots show). The session is stamped
verified at sign-in (server.extension_auth), so session init, purchases and
account deletion work like any verified account.

IDENTITY IS A PURE FUNCTION OF THE ID. Every review-world id is a 19-digit
string starting `91` (`is_review_id`), a range Sleeper will not issue for
decades (its ids are near 1.3e18; these are 9.1e18, still below the signed
64-bit limit):
  * the twelve league managers: `911` + 16 digits (constant, never a session);
  * the league: `919` + 16 digits (constant);
  * a reviewer seat: `910` + 16 decimal digits of HMAC-SHA256 keyed by the
    server secret CRON_SECRET over a domain prefix and the sign-in name.
THE REPOSITORY IS PUBLIC, and so is the league (its rosters and users are
readable by anyone who knows its id), so a seat id is public. It cannot be
turned back into the name without the server secret, and the name is never
served: a seat's user object carries its team's handle, and only a typed
configured NAME signs in (a review id typed as the username is "not found").
Changing a name, or the secret, gives a fresh, never-entitled id.
Exclusions (analytics, crons, grants, eval) test the shape alone.

GATE. Open only when the flag `dev.review_account` is on AND env
`REVIEW_ACCOUNT_NAMES` lists at least one valid name AND CRON_SECRET is set. Names: lowercase letters
and digits with at least one dot, 12 to 40 characters (`NAME_RE`); a Sleeper
username has no dot, so a name can never shadow a real user. At most
`MAX_SEATS` names are used, in the order listed: seat 1 plays roster 1 (Red
Zone Rally), seat 2 roster 2 (Hail Mary Tuesday). A seat with no name is owned
by its constant manager.

NOTHING LEAVES THE SERVER. `handles(url)` is True for any Sleeper URL whose
path names a review-world id or a configured name, gate open or not, and
`answer(url)` serves it locally: the league when the gate is open, otherwise
exactly what real Sleeper returns for an id that does not exist (`_NOTHING`,
observed 2026-11-29). `text_names_review` guards request bodies.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import random
import re
import threading
import time
import urllib.error
import urllib.parse
from datetime import date, datetime, timezone
from pathlib import Path

log = logging.getLogger("trade_finder")

FLAG = "dev.review_account"
ENV_VAR = "REVIEW_ACCOUNT_NAMES"
MAX_SEATS = 2
VERIFIED_VIA = "review"
SEASON = "2026"
REGULAR_WEEKS = 14          # playoffs from week 15
LAST_NFL_WEEK = 18

NAME_RE = re.compile(r"^[a-z0-9]+(?:\.[a-z0-9]+)+$")
NAME_MIN, NAME_MAX = 12, 40
ID_RE = re.compile(r"^91\d{17}$")
_ID_IN_TEXT = re.compile(r"(?<!\d)91\d{17}(?!\d)")
#: SQL LIKE pattern matching exactly the review-world id shape ('_' is the
#: one-character wildcard): 91 followed by 17 characters.
SQL_LIKE = "91" + "_" * 17

LEAGUE_ID = "919" + f"{101:016d}"
SEAT_PREFIX, MANAGER_PREFIX = "910", "911"

_DATA = Path(__file__).resolve().parent / "review_world_data" / "world.json"
_world_cache: dict | None = None


def manager_id(index: int) -> str:
    return MANAGER_PREFIX + f"{int(index):016d}"


#: The server secret that keys seat ids. The repository is public, so a seat
#: id must not be computable from the name alone (an 8-character random part
#: could be recovered offline from a public seat id). Production already
#: requires CRON_SECRET; changing it changes every seat id.
KEY_ENV = "CRON_SECRET"
_SEAT_DOMAIN = b"fleeced-review-seat-v1\x00"


def _seat_key() -> bytes:
    return (os.environ.get(KEY_ENV, "") or "").encode("utf-8")


def seat_id(name: str) -> str | None:
    """`910` + 16 decimal digits of HMAC-SHA256(server secret, domain || name).
    None when the secret is unset (the gate is then closed)."""
    key = _seat_key()
    if not key:
        return None
    mac = hmac.new(key, _SEAT_DOMAIN + name.encode("utf-8"), hashlib.sha256).hexdigest()
    return SEAT_PREFIX + f"{int(mac, 16) % 10 ** 16:016d}"


def is_review_id(value) -> bool:
    return bool(ID_RE.match(str(value or "")))


def text_names_review(text) -> bool:
    """Does free text (a URL, a request body) carry a review id or a
    configured sign-in name? For outbound guards only."""
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode("utf-8", "replace")
    s = str(text or "")
    if _ID_IN_TEXT.search(s):
        return True
    low = s.lower()
    return any(n in low for n in configured_names())


# ── wiring (server.py calls configure at import) ───────────────────────────

_flag_reader = None
_state_reader = None


def configure(*, flag_reader=None, state_reader=None) -> None:
    """`flag_reader(key) -> bool`: server.py's (monkeypatchable) is_enabled.
    `state_reader() -> dict`: Sleeper's real `state/nfl`, read through
    server._sleeper_get (it names no review id)."""
    global _flag_reader, _state_reader
    if flag_reader is not None:
        _flag_reader = flag_reader
    if state_reader is not None:
        _state_reader = state_reader


def _flag_on() -> bool:
    reader = _flag_reader
    if reader is None:
        from .feature_flags import is_enabled as reader
    try:
        return bool(reader(FLAG))
    except Exception:
        return False


# ── gate ───────────────────────────────────────────────────────────────────

_names_cache: tuple[str, tuple[str, ...]] = ("", ())
_warned: set = set()


def valid_name(name) -> bool:
    n = str(name or "")
    return NAME_MIN <= len(n) <= NAME_MAX and bool(NAME_RE.match(n))


def configured_names() -> tuple[str, ...]:
    """The usable names from the env var, in order, at most MAX_SEATS. A name
    that fails the rule is ignored with one logged warning (never its text)."""
    global _names_cache
    raw = os.environ.get(ENV_VAR, "") or ""
    if raw == _names_cache[0]:
        return _names_cache[1]
    names: list[str] = []
    for i, part in enumerate(raw.split(",")):
        n = part.strip().lower()
        if not n:
            continue
        if not valid_name(n):
            if (raw, i) not in _warned:
                _warned.add((raw, i))
                log.warning("review account: entry %d of %s ignored (needs lowercase "
                            "letters/digits with a dot, %d-%d chars)", i + 1, ENV_VAR,
                            NAME_MIN, NAME_MAX)
            continue
        if n not in names:
            names.append(n)
    if len(names) > MAX_SEATS:
        log.warning("review account: %s lists %d names; only the first %d are used",
                    ENV_VAR, len(names), MAX_SEATS)
        names = names[:MAX_SEATS]
    _names_cache = (raw, tuple(names))
    return _names_cache[1]


_key_warned = False


def enabled() -> bool:
    global _key_warned
    if not configured_names() or not _flag_on():
        return False
    if not _seat_key():
        if not _key_warned:
            _key_warned = True
            log.warning("review account: %s is unset, so the gate stays closed", KEY_ENV)
        return False
    return True


def seats() -> list[tuple[int, str, str]]:
    """[(seat number, name, seat id)] while the gate is open, else []."""
    if not enabled():
        return []
    return [(i + 1, n, seat_id(n)) for i, n in enumerate(configured_names())]


def is_configured_name(name) -> bool:
    return seat_for_name(name) is not None


def seat_for_name(name) -> str | None:
    n = str(name or "").strip().lower()
    for _, sname, sid in seats():
        if sname == n:
            return sid
    return None


def is_configured_seat(user_id) -> bool:
    """THE predicate for the verified stamp: a seat of a configured name with
    the gate open. Never true for a manager id or any other id."""
    uid = str(user_id or "")
    return uid.startswith(SEAT_PREFIX) and any(sid == uid for _, _, sid in seats())


# ── NFL week ───────────────────────────────────────────────────────────────

_SEASON_START = date(2026, 9, 9)     # Sleeper's season_start_date for 2026
_STATE_TTL_S = 600.0
_state_lock = threading.Lock()
_state_cache: tuple[float, dict] | None = None


def calendar_state(today: date | None = None) -> dict:
    """Fallback when Sleeper's state can't be read: week from the calendar."""
    today = today or datetime.now(timezone.utc).date()
    week = (today - _SEASON_START).days // 7 + 1
    if week < 1:
        return {"season": SEASON, "season_type": "pre", "week": 0}
    if week > LAST_NFL_WEEK:
        return {"season": SEASON, "season_type": "post", "week": LAST_NFL_WEEK}
    return {"season": SEASON, "season_type": "regular", "week": week}


def nfl_state() -> dict:
    global _state_cache
    now = time.monotonic()
    with _state_lock:
        if _state_cache and now - _state_cache[0] < _STATE_TTL_S:
            return _state_cache[1]
    state = None
    if _state_reader is not None:
        try:
            got = _state_reader()
            if isinstance(got, dict) and got.get("season"):
                state = got
        except Exception as e:
            log.info("review account: state/nfl unavailable (%s), using the calendar",
                     type(e).__name__)
    state = state or calendar_state()
    with _state_lock:
        _state_cache = (now, state)
    return state


def live_week(state: dict | None = None) -> int:
    """The first unplayed NFL week for the 2026 league: 1..18 in season,
    19 once the 2026 regular season is over, 1 before it starts."""
    state = state or nfl_state()
    try:
        season, week = int(state.get("season") or 0), int(state.get("week") or 0)
    except (TypeError, ValueError):
        return live_week(calendar_state())
    kind = state.get("season_type")
    if season > int(SEASON) or (season == int(SEASON) and kind in ("post", "off")):
        return LAST_NFL_WEEK + 1
    if season < int(SEASON) or kind == "pre":
        return 1
    return min(max(week, 1), LAST_NFL_WEEK)


# ── the league ─────────────────────────────────────────────────────────────

def _world() -> dict:
    global _world_cache
    if _world_cache is None:
        _world_cache = json.loads(_DATA.read_text())
    return _world_cache


def _owners() -> dict[int, str]:
    """manager index -> owner user id (a seat id where a name is configured)."""
    owners = {m["index"]: manager_id(m["index"]) for m in _world()["managers"]}
    for number, _, sid in seats():
        owners[number] = sid
    return owners


def _manager(index: int) -> dict:
    return next(m for m in _world()["managers"] if m["index"] == index)


def _user_obj(uid: str) -> dict | None:
    for number, _, sid in seats():
        if sid == uid:
            # The sign-in name is never shown to anyone: the league and the
            # user lookups are public (anyone who knows the league id can read
            # them), so a seat carries its team's handle, like a manager.
            m = _manager(number)
            return {"user_id": sid, "username": m["handle"], "display_name": m["handle"],
                    "avatar": None, "is_bot": False}
    for m in _world()["managers"]:
        if manager_id(m["index"]) == uid:
            return {"user_id": uid, "username": m["handle"], "display_name": m["handle"],
                    "avatar": None, "is_bot": False}
    return None


def _rounds(rids: list[int]) -> list[list[tuple[int, int]]]:
    """Circle-method round robin (11 rounds for 12 teams), as the screenshot
    world's post_seed.py builds it."""
    rounds, ring = [], rids[:]
    for _ in range(len(rids) - 1):
        rounds.append([(ring[i], ring[-1 - i]) for i in range(len(ring) // 2)])
        ring = [ring[0], ring[-1]] + ring[1:-1]
    return rounds


def _team_week(week: int, roster: dict, mean: float) -> dict:
    """One roster's score for one played week. Seeded by (week, roster) only,
    so a week's numbers never change as the live week moves on."""
    rng = random.Random(f"review-world|{week}|{roster['roster_id']}")
    cents = int(round(max(55.0, rng.gauss(mean, 17.0)) * 100))
    starters = list(roster["starters"])
    share = [rng.random() + 0.2 for _ in starters]
    pts = [int(cents * s / sum(share)) for s in share]
    if pts:
        pts[0] += cents - sum(pts)
    bench = {p: rng.randint(0, 1800) for p in roster["players"] if p not in starters}
    bonus = rng.randint(800, 2600)                     # max PF >= actual
    return {"cents": cents, "starters_points": [v / 100 for v in pts],
            "players_points": {**{p: v / 100 for p, v in zip(starters, pts)},
                               **{p: v / 100 for p, v in bench.items()}},
            "ppts": cents + bonus}


def _season(lw: int) -> tuple[dict, dict]:
    """(matchups by week 1..14, totals by roster_id) for live week `lw`."""
    rosters = _world()["rosters"]
    by_rid = {r["roster_id"]: r for r in rosters}
    means = {m["index"]: m["mean"] for m in _world()["managers"]}
    rids = sorted(by_rid)
    rounds = _rounds(rids)
    totals = {rid: {"w": 0, "l": 0, "t": 0, "pf": 0, "pa": 0, "ppts": 0} for rid in rids}
    weeks: dict[int, list] = {}
    for week in range(1, REGULAR_WEEKS + 1):
        played = week < lw
        scores = {rid: _team_week(week, by_rid[rid], means[by_rid[rid]["manager"]])
                  for rid in rids} if played else {}
        rows = []
        for mid, (a, b) in enumerate(rounds[(week - 1) % len(rounds)], start=1):
            for rid in (a, b):
                r = by_rid[rid]
                s = scores.get(rid)
                rows.append({
                    "roster_id": rid, "matchup_id": mid,
                    "points": (s["cents"] / 100) if s else 0,
                    "custom_points": None, "players": list(r["players"]),
                    "starters": list(r["starters"]),
                    "starters_points": s["starters_points"] if s else [0] * len(r["starters"]),
                    "players_points": s["players_points"] if s else {p: 0 for p in r["players"]},
                })
            if played:
                ca, cb = scores[a]["cents"], scores[b]["cents"]
                if ca == cb:
                    totals[a]["t"] += 1
                    totals[b]["t"] += 1
                else:
                    win, lose = (a, b) if ca > cb else (b, a)
                    totals[win]["w"] += 1
                    totals[lose]["l"] += 1
                totals[a]["pa"] += cb
                totals[b]["pa"] += ca
        for rid, s in scores.items():
            totals[rid]["pf"] += s["cents"]
            totals[rid]["ppts"] += s["ppts"]
        weeks[week] = sorted(rows, key=lambda x: x["roster_id"])
    return weeks, totals


def league_meta(lw: int | None = None) -> dict:
    lw = live_week() if lw is None else lw
    base = _world()["league"]
    settings = {**base["settings"], "leg": min(lw, LAST_NFL_WEEK),
                "last_scored_leg": min(lw - 1, LAST_NFL_WEEK)}
    return {**json.loads(json.dumps(base)), "league_id": LEAGUE_ID,
            "status": "complete" if lw > LAST_NFL_WEEK else "in_season",
            "season_type": "regular", "settings": settings}


def rosters(lw: int | None = None) -> list[dict]:
    lw = live_week() if lw is None else lw
    _, totals = _season(lw)
    owners = _owners()
    out = []
    for r in _world()["rosters"]:
        t = totals[r["roster_id"]]
        out.append({
            "league_id": LEAGUE_ID, "roster_id": r["roster_id"],
            "owner_id": owners[r["manager"]], "co_owners": None, "metadata": {},
            "players": list(r["players"]), "starters": list(r["starters"]),
            "reserve": list(r["reserve"]), "taxi": list(r["taxi"]),
            "settings": {"wins": t["w"], "losses": t["l"], "ties": t["t"],
                         "fpts": t["pf"] // 100, "fpts_decimal": t["pf"] % 100,
                         "fpts_against": t["pa"] // 100, "fpts_against_decimal": t["pa"] % 100,
                         "ppts": t["ppts"] // 100, "ppts_decimal": t["ppts"] % 100,
                         "waiver_position": r["roster_id"], "waiver_budget_used": 0,
                         "total_moves": 0},
        })
    return out


def league_users() -> list[dict]:
    owners = _owners()
    out = []
    for m in _world()["managers"]:
        u = _user_obj(owners[m["index"]])
        out.append({**u, "league_id": LEAGUE_ID, "is_owner": m["index"] == 1,
                    "metadata": {"team_name": m["team_name"]}})
    return out


def matchups(week: int, lw: int | None = None) -> list[dict]:
    lw = live_week() if lw is None else lw
    if not 1 <= week <= REGULAR_WEEKS:
        return []
    weeks, _ = _season(lw)
    return weeks[week]


# ── URL answers ────────────────────────────────────────────────────────────

class _NotFound:
    """Sleeper answers 404 with a JSON `null` body."""


NOT_FOUND = _NotFound()

# What real Sleeper returns for ids that do not exist (probed 2026-11-29).
_NOTHING = {
    "user": None, "user.leagues": [],
    "league": NOT_FOUND, "league.rosters": NOT_FOUND, "league.users": [],
    "league.matchups": NOT_FOUND, "league.traded_picks": [], "league.drafts": [],
    "league.transactions": [], "league.winners_bracket": NOT_FOUND,
    "league.losers_bracket": NOT_FOUND,
}


def _segments(url: str) -> list[str] | None:
    if "api.sleeper.app/v1/" not in str(url):
        return None
    path = urllib.parse.urlsplit(str(url)).path
    rel = path.split("/v1/", 1)[1] if "/v1/" in path else ""
    return [urllib.parse.unquote(s) for s in rel.split("/") if s]


def handles(url) -> bool:
    """Must this Sleeper REST URL be answered here? True when a path segment
    is a review-world id, or the user segment is a configured sign-in name
    (gate open or not). Cheap pre-filter first."""
    s = str(url or "")
    if "91" not in s and not configured_names():
        return False
    segs = _segments(s)
    if not segs:
        return False
    if any(is_review_id(seg) for seg in segs):
        return True
    return len(segs) >= 2 and segs[0] == "user" and segs[1].lower() in configured_names()


def _kind(segs: list[str]) -> str:
    if segs[0] == "user":
        return "user.leagues" if "leagues" in segs[2:] else "user"
    if segs[0] == "league":
        return "league" + (f".{segs[2]}" if len(segs) > 2 else "")
    return segs[0]


def _local(segs: list[str]):
    """The open-gate answer, or None for "nothing there"."""
    head = segs[0]
    if head == "user":
        uid = seat_for_name(segs[1]) if not is_review_id(segs[1]) else segs[1]
        if uid is None:
            return None
        user = _user_obj(uid)
        if user is None:
            return None
        if len(segs) == 2:
            return user
        if segs[2:4] == ["leagues", "nfl"] and segs[4:] == [SEASON]:
            member = uid in _owners().values()
            return [league_meta()] if member else []
        return None
    if head == "league" and len(segs) >= 2 and segs[1] == LEAGUE_ID:
        rest = segs[2:]
        if not rest:
            return league_meta()
        if rest == ["rosters"]:
            return rosters()
        if rest == ["users"]:
            return league_users()
        if rest == ["traded_picks"]:
            return json.loads(json.dumps(_world()["traded_picks"]))
        if rest == ["drafts"]:
            return []
        if len(rest) == 2 and rest[0] == "matchups" and rest[1].isdigit():
            return matchups(int(rest[1]))
        if len(rest) == 2 and rest[0] == "transactions" and rest[1].isdigit():
            return []
    return None


def answer(url):
    """Serve a URL `handles` accepted. Returns the JSON value, or raises
    urllib.error.HTTPError(404) where Sleeper itself would. Never the network."""
    segs = _segments(url) or ["?"]
    data = _local(segs) if enabled() else None
    if data is None:
        data = _NOTHING.get(_kind(segs), NOT_FOUND)
    if data is NOT_FOUND:
        raise urllib.error.HTTPError(str(url), 404, "Not Found", None, None)
    return data
