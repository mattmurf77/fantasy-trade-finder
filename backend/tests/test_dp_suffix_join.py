"""Suffix-agnostic DP↔Sleeper name join (2026-11).

The bug: the universal pool joined DynastyProcess rows to Sleeper players on
an exact normalised name, after a hand-written DP_TO_SLEEPER_NAME map had
stripped DP's generational suffixes ("james cook iii" -> "james cook").
Sleeper then started emitting suffixes in `full_name` ("James Cook III",
"Kyle Pitts Sr."), so the map stripped a suffix Sleeper carried and 46
valued players, Kenneth Walker III and James Cook III among them, dropped out
of the pool with no error.

The fix: `data_loader.match_dp_names` ignores a trailing suffix on BOTH sides
(dp_join_key), prefers an exact hit, stays position-strict (#127), and
leaves anything ambiguous unjoined. `server._warn_unjoined_top_dp` logs when
a top-N valued DP row joins nobody. No network: the DP CSV is served
through the FTF_DP_VALUES_FILE seam and KTC is stubbed out.
"""
import logging

import pytest

import backend.data_loader as dl
import backend.server as srv
from backend.data_loader import (_fetch_dynasty_process, dp_join_key,
                                 match_dp_names, seed_elo_for_players)
from backend.ranking_service import Player
from backend.server import build_universal_pool

_HEADER = "player,pos,team,age,value_1qb,value_2qb\n"


def _dp(monkeypatch, tmp_path, rows):
    """DP maps from a synthetic CSV through the real parse path."""
    path = tmp_path / "values-players.csv"
    path.write_text(_HEADER + "".join(f"{name},{pos},XX,25,{v},{v}\n" for name, pos, v in rows))
    monkeypatch.setenv("FTF_DP_VALUES_FILE", str(path))
    monkeypatch.setattr(dl, "_ktc_consensus", lambda: {})
    monkeypatch.setattr(dl, "_blend_config", lambda: (0.0, 1.0))
    monkeypatch.setattr(dl, "_compress_qb_1qb_values", lambda vals, pos: vals)
    return _fetch_dynasty_process(scoring="1qb_ppr")


def _sleeper(**players):
    """{id: (full_name, position)} -> Sleeper-cache slice."""
    return {pid: {"full_name": name, "position": pos, "team": "XX", "age": 25,
                  "years_exp": 2}
            for pid, (name, pos) in players.items()}


def _pool(dp, cache):
    elo, vals, pos = dp
    players, seeds = build_universal_pool(sleeper_cache=cache, dp_elo=elo, dp_vals=vals,
                                          all_db_players=[], dp_pos=pos)
    return {p.id: p for p in players if p.team != "PICK"}, seeds


# ── the key ──────────────────────────────────────────────────────────────────

def test_join_key_ignores_trailing_suffix_and_applies_aliases_only():
    assert dp_join_key("James Cook III") == dp_join_key("James Cook") == "james cook"
    assert dp_join_key("Kyle Pitts Sr.") == "kyle pitts"
    assert dp_join_key("Ken Walker III") == "kenneth walker"
    assert dp_join_key("Hollywood Brown") == "marquise brown"
    # Only a TRAILING suffix: a lone token, or a mid-name token, is kept.
    assert dp_join_key("V") == "v"
    # normalise_name itself is unchanged for its other callers.
    assert dl.normalise_name("James Cook III") == "james cook iii"


# ── the Walker case, both Sleeper forms ──────────────────────────────────────

@pytest.mark.parametrize("rb_name", ["Kenneth Walker", "Kenneth Walker III"])
def test_walker_rb_joins_in_either_form_and_wr_namesake_never_does(
        monkeypatch, tmp_path, rb_name):
    dp = _dp(monkeypatch, tmp_path, [("Kenneth Walker III", "RB", 6000)])
    pool, seeds = _pool(dp, _sleeper(**{"8151": (rb_name, "RB"),
                                        "4634": ("Kenneth Walker", "WR")}))
    walkers = [p for p in pool.values() if "Walker" in p.name]
    assert [(p.id, p.position) for p in walkers] == [("8151", "RB")]
    assert "4634" not in seeds
    assert seeds["8151"] == dp[0]["kenneth walker iii"]


# ── players the stale map dropped, and the shapes that already worked ───────

_CASES = [
    # (DP name, Sleeper full_name, position) — which side carries the suffix
    ("Brian Thomas Jr", "Brian Thomas Jr.", "WR"),      # both; was in the map -> dropped
    ("Kyle Pitts Sr", "Kyle Pitts Sr.", "TE"),          # both; was in the map -> dropped
    ("James Cook III", "James Cook III", "RB"),         # both; was in the map -> dropped
    ("Montrell Johnson Jr", "Montrell Johnson", "RB"),  # DP only, no map entry -> dropped
    ("KC Concepcion Jr", "KC Concepcion Jr.", "WR"),    # both, no map entry -> worked
    ("Patrick Mahomes II", "Patrick Mahomes", "QB"),    # DP only, in the map -> worked
    ("Hollywood Brown", "Marquise Brown", "WR"),        # alias
]


@pytest.mark.parametrize("dp_name,sleeper_name,pos", _CASES)
def test_suffix_shapes_join(monkeypatch, tmp_path, dp_name, sleeper_name, pos):
    dp = _dp(monkeypatch, tmp_path, [(dp_name, pos, 4000)])
    pool, seeds = _pool(dp, _sleeper(**{"100": (sleeper_name, pos)}))
    assert list(pool) == ["100"]
    assert seeds["100"] == dp[0][dl.normalise_name(dp_name)]


@pytest.mark.parametrize("dp_name,sleeper_name,pos", _CASES)
def test_seed_elo_for_players_uses_the_same_join(monkeypatch, tmp_path, dp_name,
                                                 sleeper_name, pos):
    elo, _, pos_map = _dp(monkeypatch, tmp_path, [(dp_name, pos, 4000)])
    p = Player(id="100", name=sleeper_name, position=pos, team="XX", age=25)
    other = Player(id="200", name=sleeper_name, position="DEF" if pos != "DEF" else "K",
                   team="XX", age=25)
    seeded = seed_elo_for_players([p, other], elo, pos_map=pos_map)
    assert seeded["100"] == elo[dl.normalise_name(dp_name)]
    assert seeded["200"] == 1500.0


def test_position_check_still_rejects_cross_position_after_stripping(monkeypatch, tmp_path):
    dp = _dp(monkeypatch, tmp_path, [("Marvin Harrison Jr", "WR", 7000)])
    pool, _ = _pool(dp, _sleeper(**{"1": ("Marvin Harrison", "TE")}))
    assert pool == {}


# ── father / son and exclusions ──────────────────────────────────────────────

_GORES = {"232": ("Frank Gore", "RB"), "11573": ("Frank Gore Jr.", "RB")}


def test_excluded_dp_row_never_reenters_under_the_stripped_key(monkeypatch, tmp_path):
    """DP's "Frank Gore Jr" is in DP_EXCLUDED. With suffixes ignored it would
    share "frank gore" with the father; it must stay out and hand its value
    to neither Sleeper Gore."""
    assert "frank gore jr" in dl.DP_EXCLUDED
    dp = _dp(monkeypatch, tmp_path, [("Frank Gore Jr", "RB", 900)])
    assert "frank gore jr" not in dp[1]
    pool, seeds = _pool(dp, _sleeper(**_GORES))
    assert pool == {} and "232" not in seeds and "11573" not in seeds


def test_father_son_exact_match_wins_and_the_namesake_gets_nothing(monkeypatch, tmp_path):
    dp = _dp(monkeypatch, tmp_path, [("Frank Gore", "RB", 900)])
    pool, _ = _pool(dp, _sleeper(**_GORES))
    assert list(pool) == ["232"]


def test_ambiguous_stripped_match_joins_nobody():
    """No exact hit and two Sleeper players at the position share the key:
    neither is guessed."""
    matches, ambiguous = match_dp_names(
        [("1", "Sam Smith Jr.", "WR"), ("2", "Sam Smith Sr.", "WR")],
        ["sam smith"], {"sam smith": "WR"})
    assert matches == {}
    assert ambiguous == [(["sam smith"], ["1", "2"])]


def test_contradicting_suffixes_never_join():
    matches, _ = match_dp_names([("1", "Sam Smith Sr.", "WR")],
                                ["sam smith jr"], {"sam smith jr": "WR"})
    assert matches == {}


def test_previous_exact_matches_are_unchanged():
    """Every Sleeper player with an exact name+position hit joins, as before,
    including exact duplicates the old join also let through."""
    matches, _ = match_dp_names(
        [("1", "Kyle Williams", "WR"), ("2", "Kyle Williams", "WR"),
         ("3", "Kyle Williams", "QB")],
        ["kyle williams"], {"kyle williams": "WR"})
    assert matches == {"1": "kyle williams", "2": "kyle williams"}


# ── KTC blend uses the same join ─────────────────────────────────────────────

def test_ktc_rows_match_dp_rows_suffix_agnostically_and_position_strict():
    ktc = {"james cook": {"pos": "RB", "values": {"1qb_ppr": 5000.0}},
           "kenneth walker": {"pos": "WR", "values": {"1qb_ppr": 100.0}},
           "bijan robinson": {"pos": "RB", "values": {"1qb_ppr": 9000.0}}}
    value_map = {"james cook iii": 6000.0, "kenneth walker iii": 6500.0,
                 "bijan robinson": 9500.0}
    pos_map = {"james cook iii": "RB", "kenneth walker iii": "RB",
               "bijan robinson": "RB"}
    matched = dict(dl._match_ktc_rows("1qb_ppr", ktc, value_map, pos_map))
    assert matched == {"james cook iii": 5000.0, "bijan robinson": 9000.0}


# ── the silent-failure guard ────────────────────────────────────────────────

def _gap_records(caplog):
    return [r.getMessage() for r in caplog.records if "DP-JOIN-GAP" in r.getMessage()]


def test_guard_names_a_top_row_that_did_not_join(monkeypatch, tmp_path, caplog):
    dp = _dp(monkeypatch, tmp_path, [("Bijan Robinson", "RB", 9000),
                                     ("Nobody Known", "WR", 8000)])
    with caplog.at_level(logging.WARNING, logger="trade_finder"):
        _pool(dp, _sleeper(**{"1": ("Bijan Robinson", "RB")}))
    msgs = _gap_records(caplog)
    assert len(msgs) == 1
    assert "nobody known" in msgs[0] and "bijan robinson" not in msgs[0]


def test_guard_is_silent_when_everything_joins(monkeypatch, tmp_path, caplog):
    dp = _dp(monkeypatch, tmp_path, [("Bijan Robinson", "RB", 9000),
                                     ("James Cook III", "RB", 7000)])
    with caplog.at_level(logging.WARNING, logger="trade_finder"):
        _pool(dp, _sleeper(**{"1": ("Bijan Robinson", "RB"), "2": ("James Cook III", "RB")}))
    assert _gap_records(caplog) == []


def test_guard_ignores_excluded_rows(monkeypatch, tmp_path, caplog):
    dp = _dp(monkeypatch, tmp_path, [("Bijan Robinson", "RB", 9000),
                                     ("Frank Gore Jr", "RB", 8000)])
    with caplog.at_level(logging.WARNING, logger="trade_finder"):
        _pool(dp, _sleeper(**{"1": ("Bijan Robinson", "RB")}))
    assert _gap_records(caplog) == []
    # Even if an excluded name reaches the guard directly, it is not a failure.
    assert srv._warn_unjoined_top_dp({"frank gore jr": 8000.0}, set()) == []


def test_guard_only_looks_at_the_top_n(monkeypatch):
    monkeypatch.setattr(srv, "DP_JOIN_GUARD_TOP_N", 1)
    assert srv._warn_unjoined_top_dp({"a": 9.0, "b": 8.0}, {"a"}) == []
    assert srv._warn_unjoined_top_dp({"a": 9.0, "b": 8.0}, {"b"}) == ["a"]
