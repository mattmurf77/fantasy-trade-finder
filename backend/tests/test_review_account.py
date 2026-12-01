"""App Review account — the made-up Sleeper league (backend/review_world.py).

Plan: docs/plans/review-account/ (scope.md, runbook.md).

What this pins:
  * gate closed: review-world ids and configured names are answered locally
    with exactly the shapes real Sleeper gives for ids that don't exist, and
    every other sign-in is untouched (one ordinary Sleeper read);
  * gate open: typed name -> league list -> rosters/users -> session init is
    served entirely by the server, the seat session is verified AT SIGN-IN
    (session/init refuses unverified sessions), user_verified is true (so the
    app's Apple save prompt stays off on its own), managers are never stamped;
  * switching off / rotating a name ends live and durable sessions;
  * delete account, then sign in again, works;
  * Apple provider auth refuses a review session and a review-bound restore;
  * the Sleeper bypass readers and GraphQL never send a review id;
  * the season math: records = matchups, past weeks never change;
  * shape-based exclusions (database helpers, analytics, grants, cohorts,
    calibration, projections).

EGRESS: every test runs under `no_real_network` AND an urllib recorder that
fails the test on any outbound URL or body naming a review-world id or a
configured sign-in name.
"""
import json
import time
import urllib.error
import urllib.request
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.pool import StaticPool

import backend.database as db
import backend.review_world as rw
import backend.server as server

pytestmark = pytest.mark.usefixtures("no_real_network")

NAME = "review.test7k2m"
SPARE = "spare.test9q4x"
API = "https://api.sleeper.app/v1"
LID = rw.LEAGUE_ID
STATE_WEEK = 12
CRON = "test-cron-secret-not-real"
HANDLE = "redzonerally"


# ── egress recorder ────────────────────────────────────────────────────────

class _Egress(list):
    def naming_review(self):
        return [e for e in self if rw._ID_IN_TEXT.search(e) or NAME in e or SPARE in e]


@pytest.fixture()
def egress(monkeypatch):
    """Record every urllib request (URL + body) and refuse it."""
    seen = _Egress()

    def _record(req, *a, **k):
        url = req if isinstance(req, str) else req.full_url
        data = b"" if isinstance(req, str) else (req.data or b"")
        seen.append(f"{url} {data.decode('utf-8', 'replace')}")
        raise urllib.error.URLError("egress refused in test")

    monkeypatch.setattr(urllib.request, "urlopen", _record)
    monkeypatch.setattr(urllib.request.OpenerDirector, "open",
                        lambda self, req, *a, **k: _record(req))
    yield seen
    assert not seen.naming_review(), seen.naming_review()


@pytest.fixture()
def gate(monkeypatch):
    """Flags + env + a fixed NFL state; returns a setter for the flag set."""
    flags = {"dev.review_account", "auth.persistent_sessions", "auth.accounts"}
    monkeypatch.setattr(server, "is_enabled", lambda k: k in flags)
    monkeypatch.setenv(rw.ENV_VAR, NAME)
    monkeypatch.setenv(rw.KEY_ENV, CRON)
    monkeypatch.setattr(rw, "_state_reader",
                        lambda: {"season": "2026", "season_type": "regular", "week": STATE_WEEK})
    monkeypatch.setattr(rw, "_state_cache", None)
    yield flags
    rw._state_cache = None


@pytest.fixture()
def world(monkeypatch, egress, gate):
    engine = create_engine("sqlite://", poolclass=StaticPool,
                           connect_args={"check_same_thread": False})
    db.metadata.create_all(engine)
    monkeypatch.setattr(db, "engine", engine)

    from backend.ranking_service import Player
    pids = sorted({p for r in rw._world()["rosters"] for p in r["players"]})
    pos = ["QB", "RB", "WR", "TE"]
    pool = [Player(p, f"Player {p}", pos[i % 4], "AAA", 25, 1) for i, p in enumerate(pids)]
    seed = {p.id: 1500.0 + (i % 40) * 10 for i, p in enumerate(pool)}
    pools = {"1qb_ppr": {"players": pool, "seed": seed}, "sf_tep": {"players": pool, "seed": seed}}
    monkeypatch.setattr(server, "_load_sleeper_cache", lambda: {})
    monkeypatch.setattr(server, "_ensure_universal_pools", lambda: None)
    monkeypatch.setattr(server, "g_universal_by_format", pools)
    monkeypatch.setattr(server, "g_universal_players", pool)
    monkeypatch.setattr(server, "g_players", pool, raising=False)
    monkeypatch.setattr(server, "_kickoff_trade_job", MagicMock())
    sends = []
    monkeypatch.setattr(server, "_send_expo_push", lambda msgs: sends.append(msgs))

    real_thread = server.threading.Thread

    class _Inline(real_thread):
        def start(self):
            if self.name == "session-init-bg-writes":
                self.run()
                return
            super().start()

    monkeypatch.setattr(server.threading, "Thread", _Inline)
    server.app.config["TESTING"] = True
    try:
        yield {"client": server.app.test_client(), "engine": engine, "egress": egress,
               "flags": gate, "sends": sends}
    finally:
        with server._sessions_lock:
            for t in [t for t, s in server._sessions.items() if rw.is_review_id(s.get("user_id"))]:
                server._sessions.pop(t, None)
        engine.dispose()


def _signin(w, name=NAME):
    return w["client"].post("/api/extension/auth", json={"username": name})


def _enter(w, tok, uid):
    c = w["client"]
    leagues = c.get(f"/api/sleeper/leagues/{uid}").get_json()
    rosters = c.get(f"/api/sleeper/rosters/{LID}").get_json()
    users = c.get(f"/api/sleeper/league_users/{LID}").get_json()
    mine = next(r for r in rosters if r["owner_id"] == uid)
    init = c.post("/api/session/init", headers={"X-Session-Token": tok}, json={
        "user_id": uid, "league_id": LID, "league_name": leagues[0]["name"],
        "user_player_ids": mine["players"], "opponent_rosters": []})
    return leagues, rosters, users, init


# ── gate closed ────────────────────────────────────────────────────────────

NOTHING = [
    (f"user/{NAME}", None), (f"user/{rw.manager_id(1)}", None),
    ("user/9100000000000000042/leagues/nfl/2026", []),
    (f"league/{LID}", 404), (f"league/{LID}/rosters", 404), (f"league/{LID}/users", []),
    (f"league/{LID}/matchups/3", 404), (f"league/{LID}/traded_picks", []),
    (f"league/{LID}/drafts", []), (f"league/{LID}/transactions/1", []),
    (f"league/{LID}/winners_bracket", 404), (f"draft/{rw.LEAGUE_ID}", 404),
]


@pytest.mark.parametrize("path,shape", NOTHING)
def test_gate_closed_answers_sleepers_nothing_shapes_locally(gate, egress, path, shape):
    gate.discard("dev.review_account")
    if shape == 404:
        with pytest.raises(urllib.error.HTTPError) as e:
            server._sleeper_get(f"{API}/{path}")
        assert e.value.code == 404
    else:
        assert server._sleeper_get(f"{API}/{path}") == shape
    assert list(egress) == []


def test_gate_closed_without_env_is_todays_sign_in(world, monkeypatch):
    """No names configured, flag off: a dotted name is an ordinary Sleeper
    lookup, exactly as today (here the network is refused -> 502)."""
    world["flags"].discard("dev.review_account")
    monkeypatch.delenv(rw.ENV_VAR)
    r = world["client"].post("/api/extension/auth", json={"username": "some.other.name"})
    assert r.status_code == 502
    assert [e.split(" ")[0] for e in world["egress"]] == [f"{API}/user/some.other.name"]


def test_gate_closed_configured_name_is_user_not_found(world):
    world["flags"].discard("dev.review_account")
    r = _signin(world)
    assert r.status_code == 404 and r.get_json()["error"] == "user_not_found"
    assert list(world["egress"]) == []


# ── gate open: the whole path ──────────────────────────────────────────────

def test_full_path_is_served_locally_and_verified_at_sign_in(world):
    r = _signin(world)
    assert r.status_code == 200, r.get_json()
    body = r.get_json()
    uid, tok = body["user_id"], body["session_token"]
    assert uid == rw.seat_id(NAME) and len(uid) == 19 and uid.startswith("910")
    assert body["username"] == NAME and body["display_name"] == "redzonerally"
    assert [lg["league_id"] for lg in body["leagues"]] == [LID]
    sess = server._get_session(tok)
    assert sess["verified"] is True and sess["verified_via"] == rw.VERIFIED_VIA

    leagues, rosters, users, init = _enter(world, tok, uid)
    assert [lg["league_id"] for lg in leagues] == [LID] and leagues[0]["platform"] == "sleeper"
    assert len(rosters) == 12 and all(r["owner_id"] for r in rosters)
    assert next(u for u in users if u["user_id"] == uid)["metadata"]["team_name"] == "Red Zone Rally"
    assert init.status_code == 200, init.get_json()
    v = init.get_json()["verification"]
    # user_verified true: the app's Apple save prompt (appleAskEligible) stays off.
    assert v["session_verified"] is True and v["user_verified"] is True
    assert v["verified_via"] == rw.VERIFIED_VIA
    assert init.get_json()["opponents"] == 11
    ping = world["client"].get("/api/session/ping", headers={"X-Session-Token": tok}).get_json()
    assert ping["verification"]["session_verified"] is True

    with world["engine"].connect() as conn:
        row = conn.execute(select(db.users_table).where(
            db.users_table.c.sleeper_user_id == uid)).mappings().one()
        # The users row carries the team's handle, never the sign-in name.
        assert row["verified_via"] == rw.VERIFIED_VIA and row["username"] == HANDLE
        persisted = conn.execute(select(db.sessions_table.c.user_id)).scalars().all()
        assert persisted == [uid]
        members = conn.execute(select(db.league_members_table.c.user_id).where(
            db.league_members_table.c.league_id == LID)).scalars().all()
        # Only the seat has a users row; the managers are league members only.
        users_rows = conn.execute(select(db.users_table.c.sleeper_user_id)).scalars().all()
    assert len(members) == 12 and users_rows == [uid]
    assert world["sends"] == []
    assert list(world["egress"]) == [], list(world["egress"])


def test_a_manager_or_an_unconfigured_name_is_never_verified(world):
    # A manager id can't sign in by name, and a session for one is fenced.
    for i in range(1, 13):
        assert not rw.is_configured_seat(rw.manager_id(i))
    with server._sessions_lock:
        server._sessions["mgr-token"] = {"user_id": rw.manager_id(3), "verified": True}
    assert server._get_session("mgr-token") is None
    # A valid-shaped name that isn't configured is an ordinary Sleeper lookup.
    r = world["client"].post("/api/extension/auth", json={"username": "not.configured1"})
    assert r.status_code == 502
    assert [e.split(" ")[0] for e in world["egress"]] == [f"{API}/user/not.configured1"]
    world["egress"].clear()


def test_spare_seat_plays_roster_two(world, monkeypatch):
    monkeypatch.setenv(rw.ENV_VAR, f"{NAME},{SPARE},third.name0001")
    assert [s[1] for s in rw.seats()] == [NAME, SPARE]          # at most 2
    body = _signin(world, SPARE).get_json()
    rosters = server._sleeper_get(f"{API}/league/{LID}/rosters")
    assert next(r for r in rosters if r["roster_id"] == 2)["owner_id"] == body["user_id"]
    assert body["display_name"] == "hailmarytuesday"
    assert server._get_session(body["session_token"])["verified"] is True


def test_switching_off_or_rotating_ends_sessions(world, monkeypatch):
    body = _signin(world).get_json()
    tok = body["session_token"]
    assert server._get_session(tok) is not None
    monkeypatch.setenv(rw.ENV_VAR, "rotated.name0001")
    assert server._get_session(tok) is None                      # live session gone
    with world["engine"].connect() as conn:
        assert conn.execute(select(db.sessions_table)).all() == []   # durable row too
    # A durable row left for the old seat is never restored.
    monkeypatch.setenv(rw.ENV_VAR, NAME)
    body = _signin(world).get_json()
    tok2 = body["session_token"]
    with server._sessions_lock:
        server._sessions.pop(tok2)                               # as after a restart
    world["flags"].discard("dev.review_account")
    assert server._get_session(tok2) is None
    world["flags"].add("dev.review_account")
    assert server._get_session(tok2) is None                     # row was deleted
    # The sweep evicts too.
    tok3 = _signin(world).get_json()["session_token"]
    monkeypatch.setenv(rw.ENV_VAR, "")
    assert server._rw_evict_closed_sessions() == 1
    with server._sessions_lock:
        assert tok3 not in server._sessions


def test_delete_account_then_sign_in_again(world):
    body = _signin(world).get_json()
    uid, tok = body["user_id"], body["session_token"]
    assert _enter(world, tok, uid)[3].status_code == 200
    r = world["client"].delete("/api/account", headers={"X-Session-Token": tok})
    assert r.status_code == 200, r.get_json()
    assert server._get_session(tok) is None
    with world["engine"].connect() as conn:
        assert conn.execute(select(db.users_table).where(
            db.users_table.c.sleeper_user_id == uid)).first() is None
    body2 = _signin(world).get_json()
    assert body2["user_id"] == uid
    init = _enter(world, body2["session_token"], uid)[3]
    assert init.status_code == 200 and init.get_json()["verification"]["session_verified"]


def test_apple_refuses_a_review_session(world, monkeypatch):
    tok = _signin(world).get_json()["session_token"]
    monkeypatch.setattr(server, "_test_mode_identity", lambda t: {"sub": "apple-sub-1"})
    r = world["client"].post("/api/auth/apple", headers={"X-Session-Token": tok},
                             json={"identity_token": "x"})
    assert r.status_code == 403
    assert r.get_json() == {"error": "review_account", "message":
                            "This sample account can't be linked to Apple. "
                            "Sign out to use Sign in with Apple."}
    with world["engine"].connect() as conn:
        assert conn.execute(select(db.accounts_table)).all() == []   # nothing created
    assert server._get_session(tok)["verified_via"] == rw.VERIFIED_VIA


def test_apple_refuses_a_restore_onto_a_review_id(world, monkeypatch):
    import backend.accounts as accounts
    acct = accounts.find_or_create_account("apple", "apple-sub-2")
    accounts.bind_sleeper_user(acct["account_id"], rw.seat_id(NAME))
    monkeypatch.setattr(server, "_test_mode_identity", lambda t: {"sub": "apple-sub-2"})
    r = world["client"].post("/api/auth/apple", json={"identity_token": "x"})
    assert r.status_code == 403 and r.get_json()["error"] == "review_account"


def test_send_stays_sleeper_not_linked(world, monkeypatch):
    """No simulated send: a review seat has no Sleeper credential, so the
    send core answers today's 409 sleeper_not_linked before any call."""
    world["flags"].add("trade.send_in_sleeper")
    body = _signin(world).get_json()
    uid, tok = body["user_id"], body["session_token"]
    _enter(world, tok, uid)
    payload, status = server._sleeper_propose_core(
        server._get_session(tok), league_id=LID, their_user_id=rw.manager_id(2),
        give_ids=["4984"], receive_ids=[], proposal_event_id="pe-1", source="deck")
    assert (status, payload.get("error")) == (409, "sleeper_not_linked"), payload


# ── bypass readers and GraphQL ─────────────────────────────────────────────

def test_bypass_readers_never_reach_sleeper(world):
    import backend.sleeper_trades_service as sts
    import backend.suggestion_telemetry as st
    import backend.trade_block_service as tbs
    from backend import sleeper_write as sw
    assert sts.fetch_week_transactions(LID, 3) == []
    assert tbs.fetch_league_players(LID) == []
    assert len(tbs._fetch_rosters(LID)) == 12
    assert len(st.fetch_league_roster_map(LID)) == 12
    with pytest.raises(sw.SleeperWriteError):
        sw._post_graphql_data("propose_trade", "tok", {"variables": {"league_id": LID}})
    world["flags"].discard("dev.review_account")
    with pytest.raises(urllib.error.HTTPError):
        tbs._fetch_rosters(LID)
    assert sts.fetch_week_transactions(LID, 3) == []
    assert list(world["egress"]) == []


def test_answer_comes_before_the_429_circuit(world):
    from backend import sleeper_http
    sleeper_http.record_429("600")
    try:
        assert server._sleeper_get(f"{API}/league/{LID}")["league_id"] == LID
    finally:
        sleeper_http.reset()


# ── season math ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("lw", [1, 2, 9, 12, 15, 18, 19])
def test_records_equal_the_matchups(gate, lw):
    rosters = rw.rosters(lw)
    rec = {r["roster_id"]: [0, 0, 0, 0, 0] for r in rosters}      # w l t pf pa (cents)
    for week in range(1, min(lw - 1, rw.REGULAR_WEEKS) + 1):
        rows = rw.matchups(week, lw)
        by = {}
        for row in rows:
            by.setdefault(row["matchup_id"], []).append(row)
        for a, b in by.values():
            pa, pb = round(a["points"] * 100), round(b["points"] * 100)
            assert round(sum(a["starters_points"]) * 100) == pa
            i = 0 if pa > pb else 1 if pa < pb else 2
            rec[a["roster_id"]][i] += 1
            rec[b["roster_id"]][[1, 0, 2][i]] += 1
            rec[a["roster_id"]][3] += pa
            rec[b["roster_id"]][3] += pb
            rec[a["roster_id"]][4] += pb
            rec[b["roster_id"]][4] += pa
    for r in rosters:
        s, want = r["settings"], rec[r["roster_id"]]
        assert [s["wins"], s["losses"], s["ties"]] == want[:3]
        assert s["fpts"] * 100 + s["fpts_decimal"] == want[3]
        assert s["fpts_against"] * 100 + s["fpts_against_decimal"] == want[4]
        assert s["ppts"] * 100 + s["ppts_decimal"] >= want[3]
    unplayed = [w for w in range(1, rw.REGULAR_WEEKS + 1) if w >= lw]
    assert all(row["points"] == 0 for w in unplayed for row in rw.matchups(w, lw))
    meta = rw.league_meta(lw)
    assert meta["status"] == ("complete" if lw > 18 else "in_season")
    assert meta["settings"]["playoff_week_start"] == 15


def test_a_played_week_never_changes_as_the_season_moves(gate):
    assert rw.matchups(3, 5) == rw.matchups(3, 12) == rw.matchups(3, 19)


@pytest.mark.parametrize("state,lw", [
    ({"season": "2026", "season_type": "regular", "week": 12}, 12),
    ({"season": "2026", "season_type": "pre", "week": 0}, 1),
    ({"season": "2026", "season_type": "post", "week": 18}, 19),
    ({"season": "2027", "season_type": "off", "week": 0}, 19),
    ({"season": "2026", "season_type": "regular", "week": 30}, 18),
])
def test_live_week(state, lw):
    assert rw.live_week(state) == lw


def test_calendar_fallback():
    from datetime import date
    assert rw.calendar_state(date(2026, 11, 29))["week"] == 12
    assert rw.calendar_state(date(2026, 8, 1))["season_type"] == "pre"


# ── names and ids ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("name,ok", [
    ("review.test7k2m", True), ("a.b", False), ("nodotsatall12", False),
    ("Upper.case1234", False), ("with-dash.12345", False), ("x" * 39 + ".y", False),
    ("ends.with.dot.", False), ("twelve.chars", True),
])
def test_name_rule(name, ok):
    assert rw.valid_name(name) is ok


def test_seat_id_is_keyed_by_the_server_secret(monkeypatch):
    monkeypatch.setenv(rw.KEY_ENV, "key-one")
    a = rw.seat_id(NAME)
    monkeypatch.setenv(rw.KEY_ENV, "key-two")
    b = rw.seat_id(NAME)
    assert a != b and a.startswith("910") and b.startswith("910")
    import hashlib
    unkeyed = int(hashlib.sha256(NAME.encode()).hexdigest(), 16) % 10 ** 16
    assert a != "910" + f"{unkeyed:016d}"          # not the public SHA-256 of the name
    monkeypatch.delenv(rw.KEY_ENV)
    assert rw.seat_id(NAME) is None


def test_gate_is_closed_without_the_server_secret(gate, monkeypatch):
    assert rw.enabled()
    monkeypatch.delenv(rw.KEY_ENV)
    assert not rw.enabled() and rw.seats() == []


def test_ids_are_19_digits_below_int64_and_disjoint(gate):
    ids = [rw.seat_id(NAME), rw.seat_id(SPARE), rw.LEAGUE_ID] + [rw.manager_id(i) for i in range(1, 13)]
    assert all(len(i) == 19 and i.isdigit() and int(i) < 2 ** 63 and rw.is_review_id(i) for i in ids)
    assert len(set(ids)) == len(ids)
    assert rw.seat_id(NAME) == rw.seat_id(NAME) != rw.seat_id(NAME + "x")
    assert not rw.is_review_id("1181674778942836736") and not rw.is_review_id("910000000000000001")


# ── exclusions by shape ────────────────────────────────────────────────────

def test_database_helpers_exclude_review_ids(world):
    with world["engine"].begin() as conn:
        for uid in (rw.seat_id(NAME), "460238423161040896", "qa_x"):
            conn.execute(db.users_table.insert().values(sleeper_user_id=uid))
        got = conn.execute(select(db.users_table.c.sleeper_user_id).where(
            db._not_test_user(db.users_table.c.sleeper_user_id))).scalars().all()
        assert got == ["460238423161040896"]
        conn.execute(db.leagues_table.insert().values(sleeper_league_id=LID, user_id="x", name="n"))
        conn.execute(db.leagues_table.insert().values(sleeper_league_id="123", user_id="x", name="n"))
        got = conn.execute(select(db.leagues_table.c.sleeper_league_id).where(
            db._not_test_league(db.leagues_table.c.sleeper_league_id))).scalars().all()
        assert got == ["123"]


def test_analytics_device_exclusion_drops_review_ids(world):
    from sqlalchemy import text
    from backend import analytics_queries as aq
    with world["engine"].begin() as conn:
        for uid in (rw.seat_id(NAME), "460238423161040896", "qa_x"):
            conn.execute(db.user_events_table.insert().values(
                user_id=uid, event_type="app_open", occurred_at="2026-11-20T00:00:00+00:00"))
        sql, params = aq.device_exclusion(alias="ue", start_day="2026-11-01", end_day="2026-11-30")
        got = conn.execute(text(f"SELECT ue.user_id FROM user_events ue WHERE {sql}"),
                           params).scalars().all()
    assert got == ["460238423161040896"]


def test_grant_scripts_skip_review_ids(world, monkeypatch):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(server.__file__).resolve().parents[1] / "scripts"))
    import grant_lifetime_pro_existing_users as g
    with world["engine"].begin() as conn:
        conn.execute(db.users_table.insert().values(sleeper_user_id=rw.seat_id(NAME),
                                                    created_at="2026-11-01T00:00:00+00:00"))
        conn.execute(db.users_table.insert().values(sleeper_user_id="460238423161040896",
                                                    created_at="2026-11-01T00:00:00+00:00"))
    out = g.discover(None)
    assert out["people"] == {"460238423161040896"} and out["counts"]["review_account"] == 1
    import grant_pro_to_users as gp
    by_key, _, missing = gp.resolve([rw.seat_id(NAME)])
    assert by_key == {} and missing == [rw.seat_id(NAME)]


def test_cohort_and_calibration_skip_review_ids(gate):
    from backend import outlook_calibration as oc
    from backend import prepared_trade_cohort as ptc
    assert ptc._REVIEW_ID.match(rw.seat_id(NAME))
    targets = [{"user_id": rw.seat_id(NAME), "league_id": LID},
               {"user_id": "460238423161040896", "league_id": "123"}]
    assert oc._without_review(targets) == targets[1:]


def test_projection_target_is_due_at_once_and_skipped_when_off(world, monkeypatch):
    from backend.league_projections import batch
    monkeypatch.setattr(batch, "is_enabled", lambda k: k == "league.projections")
    seat = rw.seat_id(NAME)
    db.upsert_user(seat)
    db.upsert_user("460238423161040896")
    batch.register(seat, LID, seat, 2026)
    batch.register("460238423161040896", "123", "460238423161040896", 2026)
    t = db.league_projection_targets_table
    with world["engine"].connect() as conn:
        due = dict(conn.execute(select(t.c.user_id, t.c.next_due_at)).tuples().all())
    assert due[seat] <= batch.utc_now() < due["460238423161040896"]
    world["flags"].discard("dev.review_account")
    batch.register(rw.seat_id("other.name0001"), LID, "x", 2026)
    with world["engine"].connect() as conn:
        assert conn.execute(select(t)).all().__len__() == 2


# ── the forecast capture accepts the league ────────────────────────────────

def test_forecast_capture_accepts_the_league_when_the_season_is_complete(gate, egress, monkeypatch):
    """Week 15 (regular season over): the capture reads state, league,
    rosters and matchups 1..14 through the real _sleeper_get and its
    standings-equal-matchups check passes. Mid-season captures also need the
    live NFL feeds, which are not review-world URLs."""
    from backend.league_projections import batch, provider
    from backend.league_projections.simulation import config
    monkeypatch.setattr(rw, "_state_reader",
                        lambda: {"season": "2026", "season_type": "regular", "week": 15})
    monkeypatch.setattr(rw, "_state_cache", None)

    def fetch(url, timeout=15):
        if url.endswith("/v1/state/nfl"):
            return {"season": "2026", "season_type": "regular", "week": 15}
        return server._sleeper_get(url)

    cfg = config({**batch.settings()["model"], "draft_season": 2027})
    seat = rw.seat_id(NAME)
    snap = provider.capture(LID, seat, cfg, fetch, viewer_user_id=seat)
    teams = snap["teams"] if "teams" in snap else snap["league"]["teams"]
    assert len(teams) == 12
    assert sum(t["wins"] + t["losses"] + t["ties"] for t in teams) == 12 * 14
    assert list(egress) == []


# ── the background paths: session-init daemon, ticks, daily steps ──────────

def test_daemon_and_crons_never_send_a_review_id(world, monkeypatch):
    """Every Sleeper-reading background path on, the session-init daemon run
    inline, then the realtime and hourly ticks and every daily-tick step run
    in-process. The egress fixture fails the test on any outbound request
    naming a review id or the sign-in name; other (global NFL) reads are
    refused by the recorder and swallowed by their callers."""
    from datetime import datetime, timezone
    world["flags"].update({"sleeper.trade_block", "market.roster_history", "picks.owned_sync",
                           "market.trade_capture", "market.manager_profiles",
                           "trade.outcome_tracking", "league.projections",
                           "league.projections_provider_approved", "notif.digest"})
    body = _signin(world).get_json()
    uid, tok = body["user_id"], body["session_token"]
    assert _enter(world, tok, uid)[3].status_code == 200
    c = world["client"]
    for path in ("/api/cron/realtime-tick", "/api/cron/hourly-tick"):
        assert c.post(path, headers={"X-Cron-Secret": CRON}).status_code == 200
    now = datetime.now(timezone.utc)
    ran = []
    for step in server._daily_tick_steps():
        try:
            step.fn(now)
            ran.append(step.key)
        except Exception:
            ran.append(step.key + "!")
    assert ran
    assert not world["egress"].naming_review()


# ── round 2: only the NAME signs in, and the name is never served ──────────

def _verified_by(world, typed):
    r = world["client"].post("/api/extension/auth", json={"username": typed})
    body = r.get_json() or {}
    sess = server._get_session(body.get("session_token") or "")
    return r.status_code, body, sess


def test_seat_id_typed_as_username_is_not_found(world):
    """The public league gives away the seat id (roster 1's owner). Typing it
    as the username must give no session at all."""
    rosters = world["client"].get(f"/api/sleeper/rosters/{LID}").get_json()
    seat = next(r["owner_id"] for r in rosters if r["roster_id"] == 1)
    assert seat == rw.seat_id(NAME)
    status, body, sess = _verified_by(world, seat)
    assert (status, body.get("error"), sess) == (404, "user_not_found", None)


def test_manager_id_typed_as_username_is_not_found(world):
    status, body, sess = _verified_by(world, rw.manager_id(3))
    assert (status, body.get("error"), sess) == (404, "user_not_found", None)


def test_old_rotated_seat_id_typed_as_username_is_not_found(world, monkeypatch):
    old = rw.seat_id(NAME)
    monkeypatch.setenv(rw.ENV_VAR, "rotated.name0001")
    status, body, sess = _verified_by(world, old)
    assert (status, sess) == (404, None)
    # and the new name works, as a different seat
    status, body, sess = _verified_by(world, "rotated.name0001")
    assert status == 200 and sess["verified"] and body["user_id"] != old


def test_sign_in_response_keeps_the_typed_name_but_the_session_does_not(world):
    status, body, sess = _verified_by(world, NAME)
    assert status == 200
    assert body["username"] == NAME                    # the app saves this
    assert sess["username"] == HANDLE                  # session + users row: the handle


def test_link_sleeper_refusal_has_its_own_message(world):
    world["flags"].add("auth.accounts")
    with server._sessions_lock:
        server._sessions["acct-tok"] = {"user_id": "acct_abc", "account_id": "abc",
                                        "verified": True, "last_active": time.time()}
    try:
        r = world["client"].post("/api/account/link-sleeper", headers={"X-Session-Token": "acct-tok"},
                                 json={"username": NAME})
    finally:
        with server._sessions_lock:
            server._sessions.pop("acct-tok", None)
    assert r.status_code == 403
    assert r.get_json() == {"error": "review_account", "message":
                            "This sample account can't be linked. Sign out and enter it on the first screen."}


def test_no_sessionless_route_serves_the_sign_in_name(world, monkeypatch):
    """Both seats signed in and in the league (so every DB row exists), then
    every GET route with no session: the path-parameter routes with the league
    id, seat ids, manager ids and handles, and every parameterless route with
    those values as query parameters. The configured names appear in none."""
    monkeypatch.setenv(rw.ENV_VAR, f"{NAME},{SPARE}")
    for name in (NAME, SPARE):
        body = _signin(world, name).get_json()
        assert _enter(world, body["session_token"], body["user_id"])[3].status_code == 200
    seats = [rw.seat_id(NAME), rw.seat_id(SPARE)]
    values = {
        "league_id": [LID],
        "user_id": seats + [rw.manager_id(1), rw.manager_id(5)],
        "username": seats + [HANDLE, "hailmarytuesday", rw.manager_id(5)],
        "pos": ["RB"], "cta": ["sleeper"],
    }
    c = world["client"]
    calls = 0
    import itertools
    for rule in server.app.url_map.iter_rules():
        if "GET" not in rule.methods or rule.rule.startswith("/static"):
            continue
        args = sorted(rule.arguments)
        if args and not set(args) <= set(values):
            continue
        combos = itertools.product(*[values[a] for a in args]) if args else [()]
        for combo in combos:
            path = rule.rule
            for a, v in zip(args, combo):
                path = path.replace(f"<path:{a}>", v).replace(f"<{a}>", v)
            if not args:
                path += f"?league_id={LID}&user_id={seats[0]}&username={HANDLE}"
            r = c.get(path)
            calls += 1
            text = r.get_data(as_text=True)
            assert NAME not in text and SPARE not in text, (path, r.status_code)
    assert calls > 100
