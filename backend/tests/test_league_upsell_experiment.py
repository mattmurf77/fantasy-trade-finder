"""League pass upsell experiment support (D-291).

docs/plans/monetization/league-pass-upsell/experiment-scope.md. Covers:
  * the `monetization` layer: reserved, seeded at boot beside six stored salts
    that stay unchanged, and free while every other layer holds a full-range
    running rollout;
  * the purchase metrics: `entitlement_granted` split by props.source, scored
    on EXPOSED units (an experiment_exposed row), SRM on that population,
    malformed props never counting and never raising;
  * existing metrics scoring exactly as before (numbers pinned);
  * `readout(metric=...)` and `?metric=` (verdict for the primary only);
  * the validation guard: an exposure-scored primary needs the same
    client_config.flags keys in every arm;
  * the test fixture spec (backend/tests/fixtures/experiments/; valid; exactly the four
    registered keys). It is not a planned experiment: by the owner's ruling of
    2026-12-01 the upsell pages are the default;
  * the identity trace end to end: flags route → /api/events → RevenueCat
    webhook → readout, on one id;
  * the limits of entitlement_granted as the purchase signal.

In-memory SQLite patched into db.engine, db.ro_engine and db.ingest_engine.
No network.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine, func, insert, select

import backend.analytics_ingest as ingest
import backend.analytics_stats as st
import backend.database as db
import backend.entitlements as entl
import backend.experiments as ex
import backend.feature_flags as ff
import backend.server as server

ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = ROOT / "backend/tests/fixtures/experiments/upsell_arms_test_fixture.json"
CRON = "synthetic-cron-secret"
UPSELL_KEYS = {"monetize.lp_upsell_plans", "monetize.lp_upsell_who",
               "monetize.lp_upsell_free", "monetize.lp_upsell_after"}
T0 = datetime(2026, 11, 1, tzinfo=timezone.utc)


def _iso(minutes: float) -> str:
    return (T0 + timedelta(minutes=minutes)).isoformat()


def _spec() -> dict:
    return json.loads(SPEC_PATH.read_text())


@pytest.fixture()
def engine(monkeypatch):
    eng = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    db.metadata.create_all(eng)
    monkeypatch.setattr(ff, "_flags_cache", {
        **ff.flags_dict(), "experiments.engine": True, "analytics.ingest": True})
    with patch.object(db, "engine", eng), patch.object(db, "ro_engine", eng), \
            patch.object(db, "ingest_engine", eng):
        db._seed_experiment_layers()
        ex.invalidate_cache()
        try:
            yield eng
        finally:
            ex.invalidate_cache()


def _exp(eng, key, variants, primary, *, status="stopped", layer="monetization",
         version=1, ended_at=None):
    with eng.begin() as c:
        c.execute(insert(db.experiments_table).values(
            key=key, version=version, layer=layer, status=status, unit_type="account",
            ended_at=ended_at,
            bucket_start=0, bucket_end=10000, targeting_json="{}",
            variants_json=json.dumps(variants), primary_metric=primary,
            guardrails_json="[]", exposure_surface="paywall", scope_json="{}",
            created_at=_iso(-60)))


def _assign(eng, key, unit, variant, minutes=0.0, version=1):
    with eng.begin() as c:
        c.execute(insert(db.experiment_assignments_table).values(
            unit_id=unit, experiment_key=key, version=version, variant=variant,
            assigned_at=_iso(minutes), context_json="{}"))


def _event(eng, user, event_type, minutes, props=None, raw=None):
    with eng.begin() as c:
        c.execute(insert(db.user_events_table).values(
            user_id=user, event_type=event_type, occurred_at=_iso(minutes),
            props=raw if raw is not None else (json.dumps(props) if props else None)))


def _exposed(eng, user, key, variant, minutes):
    _event(eng, user, "experiment_exposed", minutes,
           {"experiment": key, "variant": variant, "key": "monetize.lp_upsell_plans"})


def _granted(eng, user, source, minutes):
    _event(eng, user, "entitlement_granted", minutes,
           {"entitlement": "pro", "source": source, "expires_at": _iso(60 * 24 * 365)})


TWO_ARMS = [{"name": "control", "weight_bp": 5000}, {"name": "treat", "weight_bp": 5000}]


# ---------------------------------------------------------------------------
# The `monetization` layer
# ---------------------------------------------------------------------------

def test_monetization_layer_is_reserved_in_both_lists():
    assert ex.RESERVED_LAYERS == db.EXPERIMENT_LAYERS
    assert "monetization" in ex.RESERVED_LAYERS
    assert "monetization" in db.EXPERIMENT_LAYERS


def test_a_database_with_six_layers_gains_monetization_at_boot_and_keeps_its_salts():
    eng = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    db.metadata.create_all(eng)
    six = ("onboarding", "ranking", "trades_ui", "engine", "growth", "operator")
    stored = {layer: f"stored-salt-{layer}" for layer in six}
    with eng.begin() as c:
        for layer, salt in stored.items():
            c.execute(insert(db.experiment_layers_table).values(
                layer=layer, salt=salt, created_at="2026-11-25T00:00:00+00:00"))
    with patch.object(db, "engine", eng):
        db._seed_experiment_layers()
    with eng.connect() as c:
        rows = dict(c.execute(select(db.experiment_layers_table.c.layer,
                                     db.experiment_layers_table.c.salt)).fetchall())
    assert set(rows) == set(six) | {"monetization"}
    assert {k: rows[k] for k in six} == stored                    # untouched
    assert rows["monetization"] == db._layer_salt("monetization")


def _running_full_range(eng, key, layer, unit_type="account"):
    with eng.begin() as c:
        c.execute(insert(db.experiments_table).values(
            key=key, version=1, layer=layer, status="running", unit_type=unit_type,
            bucket_start=0, bucket_end=10000,
            targeting_json=json.dumps({"is_tester_allowlist": True}),
            variants_json=json.dumps([{"name": "control", "weight_bp": 0},
                                      {"name": "treatment", "weight_bp": 10000}]),
            primary_metric="activation_rate", guardrails_json="[]",
            exposure_surface="x", scope_json="{}", created_at=_iso(-60)))
    ex.invalidate_cache()


@pytest.fixture()
def client(engine, monkeypatch):
    monkeypatch.setattr(server, "_CRON_SECRET", CRON)
    server.app.config["TESTING"] = True
    return server.app.test_client()


def _post_and_launch(client, spec):
    cron = {"X-Cron-Secret": CRON}
    r = client.post("/api/admin/experiments", json=spec, headers=cron)
    assert r.status_code == 201, r.get_json()
    return client.post(f"/api/admin/experiments/{spec['key']}/transition", headers=cron,
                       json={"version": 1, "to": "running", "reason": "test"})


def test_upsell_spec_launches_in_monetization_beside_full_range_rollouts_everywhere_else(
        client, engine):
    others = {"ranking": "aggregate_tier_labels", "growth": "mascot_ram_rollout",
              "onboarding": "onboarding_v2_rollout", "engine": "timing_readout_rollout",
              "trades_ui": "trades_home_inline", "operator": "calibration_rollout"}
    assert set(others) | {"monetization"} == set(ex.RESERVED_LAYERS)
    for layer, key in others.items():
        _running_full_range(engine, key, layer,
                            unit_type="device" if layer == "onboarding" else "account")
    # The same spec in any other account layer collides.
    for layer in ("ranking", "growth", "engine", "trades_ui"):
        r = _post_and_launch(client, {**_spec(), "key": f"try_{layer}", "layer": layer})
        assert r.status_code == 400 and "layer_overlap" in r.get_json()["detail"], layer
    r = _post_and_launch(client, _spec())
    assert r.status_code == 200 and r.get_json()["status"] == "running", r.get_json()


# ---------------------------------------------------------------------------
# Existing metrics score exactly as before
# ---------------------------------------------------------------------------

def test_existing_metric_numbers_are_unchanged(engine):
    """Pinned on origin/main's readout (5be7aa73) with this same fixture: an
    assignment-scored metric ignores exposure and purchase rows entirely."""
    _exp(engine, "pin", [{"name": "A", "weight_bp": 5000}, {"name": "B", "weight_bp": 5000}],
         "wat")
    for i in range(25):
        _assign(engine, "pin", f"a{i}", "A")
        _assign(engine, "pin", f"b{i}", "B")
    for i in range(10):
        _event(engine, f"a{i}", "trade_proposed", 5)
    for i in range(10, 12):
        _event(engine, f"a{i}", "trade_proposed", -5)             # before assignment
    _event(engine, "a20", "app_opened", 5)                         # not a wat event
    for i in range(15):
        _event(engine, f"b{i}", "match_swiped", 5)
    for i in range(20):                                            # must not matter
        _exposed(engine, f"a{i}", "pin", "A", 1)
        _granted(engine, f"a{i}", "apple_iap", 2)

    ro = ex.readout("pin", 1)
    assert ro["arms"] == [{"variant": "A", "n": 25, "success": 10},
                          {"variant": "B", "n": 25, "success": 15}]
    z = st.two_proportion_z(10, 25, 15, 25, alpha=st.bonferroni(0.05, 1))
    assert ro["results"] == [{"variant": "B", **z}]
    assert ro["srm"] == st.srm_check([25, 25], [5000, 5000])
    assert ro["verdict"] == "no_winner" and ro["banner"] is None
    assert ro["exposure_note"].startswith("assignment used as exposure proxy")
    assert "exposure_variant_mismatch" not in ro


# ---------------------------------------------------------------------------
# Purchase metrics, scored on exposed units
# ---------------------------------------------------------------------------

def _purchase_world(eng, primary="league_pass_purchase_rate"):
    """control: 4 assigned, 2 exposed, 1 bought the league pass.
    treat: 4 assigned, 3 exposed; 1 league, 1 individual (apple_iap)."""
    _exp(eng, "up", TWO_ARMS, primary, status="running")
    for u in ("c1", "c2", "c3", "c4"):
        _assign(eng, "up", u, "control")
    for u in ("t1", "t2", "t3", "t4"):
        _assign(eng, "up", u, "treat")
    _exposed(eng, "c1", "up", "control", 1)
    _exposed(eng, "c2", "up", "control", 1)
    _granted(eng, "c1", "league_pass_iap", 2)
    _granted(eng, "c3", "league_pass_iap", 2)        # bought, never exposed
    for u in ("t1", "t2", "t3"):
        _exposed(eng, u, "up", "treat", 1)
    _granted(eng, "t1", "league_pass_iap", 2)
    _granted(eng, "t2", "apple_iap", 2)
    _granted(eng, "t3", "manual_grant", 2)           # not a purchase
    _granted(eng, "t4", "league_pass_iap", 2)        # never exposed


def test_league_pass_metric_counts_exposed_units_and_the_league_source_only(engine):
    _purchase_world(engine)
    ro = ex.readout("up", 1)
    assert ro["metric"] == "league_pass_purchase_rate"
    assert ro["arms"] == [{"variant": "control", "n": 2, "success": 1, "assigned": 4},
                          {"variant": "treat", "n": 3, "success": 1, "assigned": 4}]
    assert ro["exposure_note"].startswith("Population: units assigned")
    assert ro["exposure_variant_mismatch"] == 0


def test_pro_and_any_purchase_metrics_split_by_source(engine):
    _purchase_world(engine)
    pro = ex.readout("up", 1, metric="pro_purchase_rate")["arms"]
    assert [(a["n"], a["success"]) for a in pro] == [(2, 0), (3, 1)]
    anyp = ex.readout("up", 1, metric="purchase_rate")["arms"]
    assert [(a["n"], a["success"]) for a in anyp] == [(2, 1), (3, 2)]


@pytest.mark.parametrize("source", ["stripe", "trial", "manual_grant", "promo_referral"])
def test_sources_outside_the_store_never_count(engine, source):
    _exp(engine, "src", TWO_ARMS, "purchase_rate", status="running")
    _assign(engine, "src", "u1", "control")
    _exposed(engine, "u1", "src", "control", 1)
    _granted(engine, "u1", source, 2)
    assert ex.readout("src", 1)["arms"][0]["success"] == 0


@pytest.mark.parametrize("raw", [
    "not json", "[1, 2]", "null", "\"apple_iap\"", "{}",
    json.dumps({"source": None}), json.dumps({"source": ["apple_iap"]}),
    json.dumps({"source": {"x": 1}}), json.dumps({"source": 7}),
])
def test_malformed_purchase_props_never_count_and_never_raise(engine, raw):
    _exp(engine, "bad", TWO_ARMS, "purchase_rate", status="running")
    _assign(engine, "bad", "u1", "control")
    _exposed(engine, "u1", "bad", "control", 1)
    _event(engine, "u1", "entitlement_granted", 2, raw=raw)
    ro = ex.readout("bad", 1)
    assert ro["arms"][0] == {"variant": "control", "n": 1, "success": 0, "assigned": 1}


@pytest.mark.parametrize("raw", ["not json", "[1]", json.dumps({"experiment": ["bad"]})])
def test_malformed_exposure_props_never_count_and_never_raise(engine, raw):
    _exp(engine, "badx", TWO_ARMS, "purchase_rate", status="running")
    _assign(engine, "badx", "u1", "control")
    _event(engine, "u1", "experiment_exposed", 1, raw=raw)
    assert ex.readout("badx", 1)["arms"][0]["n"] == 0


def test_purchase_before_first_exposure_does_not_count(engine):
    _exp(engine, "ord", TWO_ARMS, "purchase_rate", status="running")
    _assign(engine, "ord", "u1", "control")
    _granted(engine, "u1", "league_pass_iap", 1)
    _exposed(engine, "u1", "ord", "control", 2)
    _exposed(engine, "u1", "ord", "control", 5)       # a later exposure moves nothing
    assert ex.readout("ord", 1)["arms"][0] == {
        "variant": "control", "n": 1, "success": 0, "assigned": 1}


def test_exposure_must_be_this_experiment_this_variant_and_after_this_assignment(engine):
    _exp(engine, "ver", TWO_ARMS, "purchase_rate", status="running")
    _assign(engine, "ver", "early", "control", minutes=10)
    _exposed(engine, "early", "ver", "control", 5)    # before this version's assignment
    _assign(engine, "ver", "other", "control")
    _exposed(engine, "other", "another_experiment", "control", 1)
    _assign(engine, "ver", "wrong", "control")
    _exposed(engine, "wrong", "ver", "treat", 1)      # variant disagrees with assignment
    for u in ("early", "other", "wrong"):
        _granted(engine, u, "apple_iap", 20)
    ro = ex.readout("ver", 1)
    assert ro["arms"][0] == {"variant": "control", "n": 0, "success": 0, "assigned": 3}
    assert ro["exposure_variant_mismatch"] == 1


def test_a_later_versions_exposures_stay_out_of_an_ended_version(engine):
    """v1 ended at minute 10; v2 runs under the same key. An exposure row carries no
    version, so v2-era rows must not enter v1's population or its mismatch count.
    Success stays open-ended: a purchase after v1 ended still counts for a unit
    exposed during v1."""
    _exp(engine, "rev", TWO_ARMS, "purchase_rate", ended_at=_iso(10))
    _exp(engine, "rev", TWO_ARMS, "purchase_rate", status="running", version=2)
    for u in ("same", "other", "during"):
        _assign(engine, "rev", u, "control", minutes=0, version=1)
    _assign(engine, "rev", "same", "control", minutes=20, version=2)
    _assign(engine, "rev", "other", "treat", minutes=20, version=2)
    _exposed(engine, "same", "rev", "control", 25)      # v2-era, same variant
    _exposed(engine, "other", "rev", "treat", 25)       # v2-era, other variant
    _exposed(engine, "during", "rev", "control", 5)     # during v1
    _exposed(engine, "during", "rev", "control", 10)    # at the end: still in
    _granted(engine, "during", "league_pass_iap", 30)   # after v1 ended
    _granted(engine, "same", "apple_iap", 30)
    ro = ex.readout("rev", 1)
    assert ro["arms"][0] == {"variant": "control", "n": 1, "success": 1, "assigned": 3}
    assert ro["exposure_variant_mismatch"] == 0
    assert "no later than its end" in ro["exposure_note"]
    assert "still counts" in ro["exposure_note"]


def test_review_seats_are_left_out_of_the_purchase_score(engine):
    """App Review seats are verified users and buy every product in the sandbox."""
    seat = "9100000000000000001"
    from backend.review_world import is_review_id
    assert is_review_id(seat)
    _exp(engine, "rev_seat", TWO_ARMS, "purchase_rate", status="running")
    for u in (seat, "u_real"):
        _assign(engine, "rev_seat", u, "control")
        _exposed(engine, u, "rev_seat", "control", 1)
        _granted(engine, u, "league_pass_iap", 2)
    ro = ex.readout("rev_seat", 1)
    assert ro["arms"][0] == {"variant": "control", "n": 1, "success": 1, "assigned": 1}
    assert "App Review seats are left out" in ro["exposure_note"]
    # Assignment-scored metrics still count every unit, as before.
    assert ex.readout("rev_seat", 1, metric="wat")["arms"][0]["n"] == 2


def test_an_arm_without_exposure_is_named_and_never_falls_back_to_assignment(engine):
    _exp(engine, "noexp", TWO_ARMS, "purchase_rate")           # stopped
    for i in range(30):
        _assign(engine, "noexp", f"c{i}", "control")
        _assign(engine, "noexp", f"t{i}", "treat")
        _exposed(engine, f"t{i}", "noexp", "treat", 1)
        _granted(engine, f"c{i}", "apple_iap", 2)
    ro = ex.readout("noexp", 1)
    assert ro["arms"][0] == {"variant": "control", "n": 0, "success": 0, "assigned": 30}
    assert ro["verdict"] is None
    assert "No exposed units for arm(s) control" in ro["banner"]
    assert ro["results"] == [{"variant": "treat", "error": "insufficient_or_dark"}]


def test_srm_runs_on_the_exposed_population(engine):
    """Assigned 120 vs 30 (an SRM on assignment) but exposed 30 vs 30: the
    population the test uses is balanced, so the verdict is not suppressed."""
    _exp(engine, "srm", TWO_ARMS, "purchase_rate")             # stopped
    for i in range(120):
        _assign(engine, "srm", f"c{i}", "control")
    for i in range(30):
        _assign(engine, "srm", f"t{i}", "treat")
        _exposed(engine, f"c{i}", "srm", "control", 1)
        _exposed(engine, f"t{i}", "srm", "treat", 1)
    for i in range(3):
        _granted(engine, f"c{i}", "apple_iap", 2)
    for i in range(20):
        _granted(engine, f"t{i}", "league_pass_iap", 2)
    ro = ex.readout("srm", 1)
    assert [a["n"] for a in ro["arms"]] == [30, 30]
    assert [a["assigned"] for a in ro["arms"]] == [120, 30]
    assert ro["srm"] == st.srm_check([30, 30], [5000, 5000]) and not ro["srm"]["red"]
    assert ro["banner"] is None and ro["verdict"] == "ship:treat"


def test_srm_red_on_the_exposed_population_suppresses_the_verdict(engine):
    _exp(engine, "srm2", TWO_ARMS, "purchase_rate")
    for i in range(100):
        _assign(engine, "srm2", f"c{i}", "control")
        _assign(engine, "srm2", f"t{i}", "treat")
        _exposed(engine, f"c{i}", "srm2", "control", 1)
        if i < 30:
            _exposed(engine, f"t{i}", "srm2", "treat", 1)
    ro = ex.readout("srm2", 1)
    assert ro["srm"]["red"] is True
    assert ro["verdict"] is None and ro["banner"].startswith("SRM detected")


# ---------------------------------------------------------------------------
# readout(metric=...) and ?metric=
# ---------------------------------------------------------------------------

def test_a_non_primary_metric_returns_numbers_without_a_verdict(engine):
    _exp(engine, "sec", TWO_ARMS, "league_pass_purchase_rate")   # stopped
    for i in range(30):
        _assign(engine, "sec", f"c{i}", "control")
        _assign(engine, "sec", f"t{i}", "treat")
        _exposed(engine, f"c{i}", "sec", "control", 1)
        _exposed(engine, f"t{i}", "sec", "treat", 1)
    for i in range(20):
        _granted(engine, f"t{i}", "apple_iap", 2)
    primary = ex.readout("sec", 1)
    assert primary["metric"] == "league_pass_purchase_rate"
    assert primary["verdict"] == "no_winner"
    other = ex.readout("sec", 1, metric="pro_purchase_rate")
    assert other["metric"] == "pro_purchase_rate"
    assert other["primary_metric"] == "league_pass_purchase_rate"
    assert [a["success"] for a in other["arms"]] == [0, 20]
    assert other["results"][0]["p_value"] < 0.001
    assert other["verdict"] is None
    assert "belongs to the primary metric (league_pass_purchase_rate)" in other["banner"]
    assert "below the minimum" not in other["banner"]            # n=60 is enough
    # An assignment-scored catalog metric works too.
    assert ex.readout("sec", 1, metric="wat")["metric"] == "wat"


def test_a_non_primary_metric_below_the_minimum_says_so(engine):
    _purchase_world(engine)                       # 5 exposed units across 2 arms
    ro = ex.readout("up", 1, metric="pro_purchase_rate")
    assert ro["verdict"] is None
    assert "belongs to the primary metric (league_pass_purchase_rate)" in ro["banner"]
    assert "n=5 across 2 arms is also below the minimum" in ro["banner"]


def test_unknown_metric_is_rejected(engine):
    _exp(engine, "unk", TWO_ARMS, "purchase_rate")
    with pytest.raises(ex.ExperimentError, match="metric_unknown"):
        ex.readout("unk", 1, metric="revenue")


def test_route_takes_metric_and_returns_the_400_shape_for_an_unknown_one(client, engine):
    _exp(engine, "rt", TWO_ARMS, "league_pass_purchase_rate", status="running")
    _assign(engine, "rt", "u1", "treat")
    _exposed(engine, "u1", "rt", "treat", 1)
    _granted(engine, "u1", "apple_iap", 2)
    cron = {"X-Cron-Secret": CRON}
    body = client.get("/api/admin/experiments/rt/readout?version=1", headers=cron).get_json()
    assert body["metric"] == "league_pass_purchase_rate"
    assert body["arms"][1]["success"] == 0
    r = client.get("/api/admin/experiments/rt/readout?metric=pro_purchase_rate", headers=cron)
    assert r.status_code == 200 and r.get_json()["arms"][1]["success"] == 1
    r = client.get("/api/admin/experiments/rt/readout?metric=revenue", headers=cron)
    assert r.status_code == 400
    assert r.get_json()["error"] == "experiment_invalid"
    assert r.get_json()["detail"].startswith("metric_unknown")


# ---------------------------------------------------------------------------
# Validation guard
# ---------------------------------------------------------------------------

def _flags(**on):
    return {"client_config": {"flags": {k: on.get(k.split(".")[1], False)
                                        for k in sorted(UPSELL_KEYS)}}}


def test_guard_accepts_the_same_flag_keys_in_every_arm():
    ex.validate_spec(_spec())


@pytest.mark.parametrize("metric", sorted(ex.EXPOSURE_SCORED_METRICS))
@pytest.mark.parametrize("control", [
    {},                                                    # no client_config
    {"client_config": {}},                                 # no flags
    {"client_config": {"flags": {}}},                      # empty flags
    {"client_config": {"flags": {"monetize.lp_upsell_plans": False}}},   # other key set
    {"client_config": "flags"},                            # not an object
])
def test_guard_refuses_an_arm_that_would_not_record_exposure(metric, control):
    spec = _spec()
    spec["primary_metric"] = metric
    spec["variants"][0] = {"name": "control", "weight_bp": 2000, **control}
    with pytest.raises(ex.ExperimentError, match="exposure_metric_requires_same_flag_keys"):
        ex.validate_spec(spec)


def test_guard_refuses_empty_flags_in_every_arm():
    """Every arm with `flags: {}` is one (empty) key set; still nothing records exposure."""
    spec = _spec()
    for v in spec["variants"]:
        v["client_config"] = {"flags": {}}
    with pytest.raises(ex.ExperimentError, match="exposure_metric_requires_same_flag_keys"):
        ex.validate_spec(spec)


def test_guard_applies_only_to_exposure_scored_primaries():
    spec = {**_spec(), "primary_metric": "activation_rate"}
    spec["variants"] = [{"name": "control", "weight_bp": 5000},
                        {"name": "treat", "weight_bp": 5000, **_flags(lp_upsell_who=True)}]
    ex.validate_spec(spec)


def test_guard_runs_at_create_through_the_route(client):
    spec = _spec()
    spec["variants"][0] = {"name": "control", "weight_bp": 2000}
    r = client.post("/api/admin/experiments", json=spec, headers={"X-Cron-Secret": CRON})
    assert r.status_code == 400
    assert "exposure_metric_requires_same_flag_keys" in r.get_json()["detail"]


# ---------------------------------------------------------------------------
# The test fixture spec
# ---------------------------------------------------------------------------

def test_fixture_spec_is_valid_and_names_exactly_the_four_registered_upsell_keys():
    spec = _spec()
    ex.validate_spec(spec)
    registered = {k for k in ff.FLAG_KEYS if k.startswith("monetize.lp_upsell_")}
    assert registered == UPSELL_KEYS
    assert spec["layer"] == "monetization" and spec["unit_type"] == "account"
    assert (spec["bucket_start"], spec["bucket_end"]) == (0, 10000)
    assert spec["primary_metric"] == "league_pass_purchase_rate"
    arms = {v["name"]: v for v in spec["variants"]}
    assert list(arms) == ["control", "plans", "who", "free", "after"]
    assert all(v["weight_bp"] == 2000 for v in arms.values())
    for name, v in arms.items():
        flags = v["client_config"]["flags"]
        assert set(flags) == UPSELL_KEYS
        on = {k for k, val in flags.items() if val is True}
        assert on == (set() if name == "control" else {f"monetize.lp_upsell_{name}"})
        assert all(isinstance(val, bool) for val in flags.values())
    assert spec["targeting"] == {"verified": True}        # no app_version, no platform
    assert {"paywall_viewed", "league_upsell_viewed", "league_upsell_chosen"} <= set(
        spec["scope"]["event_types"])


# ---------------------------------------------------------------------------
# Identity, end to end: flags route → /api/events → RevenueCat webhook → readout
# ---------------------------------------------------------------------------

BUYER = "880000000000000001"          # a verified Sleeper working key
TOKEN = "upsell-exp-buyer-tok"
DEVICE = "dev_upsell_exp_01"
IOS = {"X-Device": "iphone", "X-OS-Version": "18.1", "X-App-Version": "1.30.0"}


@pytest.fixture()
def world(client, engine, monkeypatch):
    monkeypatch.delenv("REVENUECAT_WEBHOOK_SECRET", raising=False)
    with engine.begin() as c:
        c.execute(insert(db.users_table).values(
            sleeper_user_id=BUYER, username="upsellbuyer", created_at=_iso(-600),
            verified_at=_iso(-600), verified_via="sleeper"))
    with server._sessions_lock:
        server._sessions[TOKEN] = {
            "user_id": BUYER, "league_user_id": BUYER, "verified": True,
            "league": SimpleNamespace(league_id="L1", platform="sleeper"),
            "players": [], "last_active": 0.0}
    with ingest._rate_lock:
        ingest._events_rate.clear()
    try:
        yield client
    finally:
        with server._sessions_lock:
            server._sessions.pop(TOKEN, None)
        with ingest._rate_lock:
            ingest._events_rate.clear()


def _rc_event(eid, etype, product, *, environment="PRODUCTION", period="TRIAL", **extra):
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    return {"event": {
        "id": eid, "type": etype, "app_user_id": BUYER, "original_app_user_id": BUYER,
        "aliases": [BUYER], "product_id": product, "entitlement_ids": ["pro"],
        "period_type": period, "purchased_at_ms": now_ms,
        "expiration_at_ms": now_ms + 31 * 24 * 3600 * 1000, "event_timestamp_ms": now_ms,
        "environment": environment, "store": "APP_STORE", "currency": "USD",
        "original_transaction_id": "2000000000000001", "transaction_id": eid, **extra}}


def _webhook(client, body):
    r = client.post("/api/billing/revenuecat/webhook", json=body)
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def _expose_through_the_app(client, variant):
    headers = {"X-Session-Token": TOKEN, "X-Device-Id": DEVICE, **IOS}
    events = [{"event_id": f"evt-upsell-exp-{i:04d}", "event_type": "experiment_exposed",
               "client_ts": datetime.now(timezone.utc).isoformat(), "screen": "Paywall",
               "props": {"experiment": "fixture_upsell_arms", "variant": variant, "key": k},
               "session_id": "sess-upsell-exp", "seq": i + 1}
              for i, k in enumerate(sorted(UPSELL_KEYS))]
    body = client.post("/api/events", headers=headers, json={"events": events}).get_json()
    assert body["accepted"] == 4 and body["dropped"] == 0, body


def test_identity_one_id_from_flags_to_exposure_to_purchase(world, engine):
    r = _post_and_launch(world, _spec())
    assert r.status_code == 200, r.get_json()
    flags = world.get("/api/feature-flags", headers={
        "X-Session-Token": TOKEN, "X-Device-Id": DEVICE, **IOS}).get_json()
    variant = flags["experiments"]["fixture_upsell_arms"]
    assert set(flags["configs"]["fixture_upsell_arms"]["flags"]) == UPSELL_KEYS
    _expose_through_the_app(world, variant)
    assert _webhook(world, _rc_event("rc-evt-1", "INITIAL_PURCHASE", "ftf_league_annual"))[
        "projected"] is True

    with engine.connect() as c:
        ids = {
            "assignment": c.execute(select(db.experiment_assignments_table.c.unit_id)).scalar(),
            "exposure": c.execute(select(db.user_events_table.c.user_id).where(
                db.user_events_table.c.event_type == "experiment_exposed")).scalar(),
            "purchase": c.execute(select(db.user_events_table.c.user_id).where(
                db.user_events_table.c.event_type == "entitlement_granted")).scalar(),
        }
    assert ids == {"assignment": BUYER, "exposure": BUYER, "purchase": BUYER}

    ro = ex.readout("fixture_upsell_arms", 1)
    arm = next(a for a in ro["arms"] if a["variant"] == variant)
    assert arm == {"variant": variant, "n": 1, "success": 1, "assigned": 1}
    assert ex.readout("fixture_upsell_arms", 1, metric="pro_purchase_rate")["arms"][
        [a["variant"] for a in ro["arms"]].index(variant)]["success"] == 0
    # The scope stamp reaches the paywall's events (targeting has no header attribute).
    assert ex.stamp_for_event(BUYER, "paywall_viewed", "Paywall") == {
        "fixture_upsell_arms": variant}


def test_an_unverified_session_records_exposure_under_the_device_so_it_never_counts(
        world, engine):
    """The ingest route keys an unverified session's events to device:<id>, so an
    account-unit assignment never pairs with them."""
    _post_and_launch(world, _spec())
    with server._sessions_lock:
        server._sessions[TOKEN]["verified"] = False
    variant = world.get("/api/feature-flags", headers={
        "X-Session-Token": TOKEN, "X-Device-Id": DEVICE, **IOS}).get_json()["experiments"][
        "fixture_upsell_arms"]
    _expose_through_the_app(world, variant)
    with engine.connect() as c:
        who = c.execute(select(db.user_events_table.c.user_id).where(
            db.user_events_table.c.event_type == "experiment_exposed")).scalars().all()
    assert set(who) == {f"device:{DEVICE}"}
    assert sum(a["n"] for a in ex.readout("fixture_upsell_arms", 1)["arms"]) == 0


def test_platform_targeting_would_silence_the_scope_stamp(engine):
    """Why the fixture has no `platform` (or app-version) predicate: the stamp
    resolves the unit without request headers (experiments.stamp_for_event)."""
    with engine.begin() as c:
        c.execute(insert(db.users_table).values(
            sleeper_user_id=BUYER, username="u", created_at=_iso(0), verified_at=_iso(0)))
    spec = {**_spec(), "targeting": {"verified": True, "platform": "ios"}}
    ex.create_experiment(spec)
    ex.transition(spec["key"], 1, "running")
    assert ex.variant_for(BUYER, spec["key"], {"platform": "ios"}) is not None
    assert ex.stamp_for_event(BUYER, "paywall_viewed", "Paywall") is None


# ---------------------------------------------------------------------------
# The limits of entitlement_granted as the purchase signal
# ---------------------------------------------------------------------------

def _grants(engine) -> list[dict]:
    with engine.connect() as c:
        rows = c.execute(select(db.user_events_table.c.props).where(
            db.user_events_table.c.event_type == "entitlement_granted")).scalars().all()
    return [json.loads(r) for r in rows]


def test_limit_a_resubscribe_to_a_product_held_before_fires_nothing(world, engine):
    _webhook(world, _rc_event("l1", "INITIAL_PURCHASE", "ftf_pro_annual"))
    _webhook(world, _rc_event("l2", "EXPIRATION", "ftf_pro_annual"))
    _webhook(world, _rc_event("l3", "INITIAL_PURCHASE", "ftf_pro_annual", period="NORMAL"))
    _webhook(world, _rc_event("l4", "RENEWAL", "ftf_pro_annual", period="NORMAL"))
    assert [g["source"] for g in _grants(engine)] == ["apple_iap"]


def test_limit_sandbox_purchases_fire_and_count(world, engine):
    _webhook(world, _rc_event("s1", "INITIAL_PURCHASE", "ftf_league_annual",
                              environment="SANDBOX"))
    assert [g["source"] for g in _grants(engine)] == ["league_pass_iap"]
    # A production purchase of the same product is its own lane: a second grant.
    _webhook(world, _rc_event("s2", "INITIAL_PURCHASE", "ftf_league_annual"))
    assert [g["source"] for g in _grants(engine)] == ["league_pass_iap", "league_pass_iap"]


def test_limit_a_free_month_start_fires(world, engine):
    _webhook(world, _rc_event("f1", "INITIAL_PURCHASE", "ftf_pro_monthly", period="TRIAL"))
    assert [g["source"] for g in _grants(engine)] == ["apple_iap"]


def test_an_upgrade_from_pro_to_the_league_pass_fires_a_league_grant(world, engine):
    """Page D's path: individual plan bought, then upgraded in the same group."""
    _webhook(world, _rc_event("u1", "INITIAL_PURCHASE", "ftf_pro_annual"))
    _webhook(world, _rc_event("u2", "PRODUCT_CHANGE", "ftf_pro_annual",
                              new_product_id="ftf_league_annual"))
    assert [g["source"] for g in _grants(engine)] == ["apple_iap", "league_pass_iap"]


def test_tips_grant_nothing(world, engine):
    _webhook(world, _rc_event("tip1", "NON_RENEWING_PURCHASE", "ftf_tip_199"))
    assert _grants(engine) == []
    with engine.connect() as c:
        assert c.execute(select(func.count()).select_from(
            db.subscription_events_table)).scalar() == 1
