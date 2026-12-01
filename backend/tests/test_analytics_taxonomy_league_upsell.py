"""League pass upsell pages (D-290, flags `monetize.lp_upsell_*`, on by default since D-292)
— taxonomy registration.

Two new client events, registered in the SAME commit as their emitters
(mobile/src/screens/PaywallScreen.tsx and LeagueUpsellScreen.tsx):
`league_upsell_viewed {page, source}` and `league_upsell_chosen {page,
choice}`. Both NON_INTENT. The ingest allowlist is default-deny behind a
200 (an unregistered prop is stripped while `dropped` stays 0), so each row
must be exact. The paywall_purchase_* rows keep their shapes: the upsell
pages ride the existing `source` prop. Same harness as
test_analytics_taxonomy_paywall.py.
"""
import json
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine, select

import backend.analytics_ingest as ingest
import backend.database as db_module
import backend.server as server
from backend.database import metadata, user_events_table


_VIEWED = {"page": "who", "source": "gate"}
_CHOSEN = {"page": "free", "choice": "league"}


def test_rows_are_exact():
    import backend.analytics_taxonomy as tax
    assert tax.CLIENT_EVENT_PROPS["league_upsell_viewed"] == frozenset(_VIEWED)
    assert tax.CLIENT_EVENT_PROPS["league_upsell_chosen"] == frozenset(_CHOSEN)


def test_allowlisted_and_non_intent():
    import backend.analytics_queries as q
    import backend.analytics_taxonomy as tax
    for e in ("league_upsell_viewed", "league_upsell_chosen"):
        assert e in tax.ALLOWED_CLIENT_EVENTS
        assert e not in tax._SERVER_AUTHORITATIVE
        assert e in q.NON_INTENT_EVENTS
        assert e not in q.INTENT_EVENTS


def test_purchase_rows_keep_their_shape_and_document_the_upsell_sources():
    import backend.analytics_taxonomy as tax
    assert tax.CLIENT_EVENT_PROPS["paywall_purchase_initiated"] == frozenset({"product_id", "source"})
    assert tax.CLIENT_EVENT_PROPS["paywall_purchase_completed"] == frozenset({"product_id", "source"})
    src = open(tax.__file__, encoding="utf-8").read()
    assert "upsell_plans | upsell_who | upsell_free |" in src


USER = "taxonomy_upsell_test"
TOKEN = "tax-upsell-token"
DEVICE = "dev_upsell01"


@pytest.fixture()
def harness():
    engine = create_engine("sqlite:///:memory:",
                           connect_args={"check_same_thread": False})
    metadata.create_all(engine)
    server.app.config["TESTING"] = True
    client = server.app.test_client()
    with patch.object(db_module, "engine", engine), \
         patch.object(db_module, "ingest_engine", engine), \
         patch.object(ingest, "is_enabled",
                      lambda k: k == "analytics.ingest"):
        with server._sessions_lock:
            server._sessions[TOKEN] = {"user_id": USER, "last_active": 0.0}
        with ingest._rate_lock:
            ingest._events_rate.clear()
        try:
            yield client, engine
        finally:
            with server._sessions_lock:
                server._sessions.pop(TOKEN, None)
            with ingest._rate_lock:
                ingest._events_rate.clear()


def test_both_events_land_with_their_props(harness):
    client, engine = harness
    events = [
        {"event_id": "evtup-0001", "event_type": "league_upsell_viewed",
         "client_ts": "2026-11-30T12:00:00Z", "screen": "LeagueUpsell",
         "props": _VIEWED, "session_id": "sess-up-0001", "seq": 1},
        {"event_id": "evtup-0002", "event_type": "league_upsell_chosen",
         "client_ts": "2026-11-30T12:00:01Z", "screen": "LeagueUpsell",
         "props": _CHOSEN, "session_id": "sess-up-0001", "seq": 2},
    ]
    body = client.post(
        "/api/events",
        headers={"Content-Type": "application/json", "X-Device-Id": DEVICE},
        data=json.dumps({"events": events}),
    ).get_json()
    assert body["accepted"] == 2 and body["dropped"] == 0
    with engine.begin() as conn:
        rows = conn.execute(select(user_events_table)).fetchall()
    landed = {r._mapping["event_type"]: {k: v for k, v in json.loads(r._mapping["props"]).items()
                                         if k not in {"seq", "ts_suspect"}} for r in rows}
    assert landed == {"league_upsell_viewed": _VIEWED, "league_upsell_chosen": _CHOSEN}
