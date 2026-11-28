# Feature Scope — Win Now says why projections are unavailable (D-288)

**Date:** 2026-11-28
**Entry point:** direct ask (the owner): the Win Now screen's one generic line ("Projections aren’t available for this league yet.") makes a working feature look broken; ruling "yes, show the server's specific reason".
**Builder:** builder subagent, branch `fix/win-now-specific-reasons`
**Operator sign-off on waivers:** not needed (waivers below are "nothing to add")

---

## What changes

`WinNowScreen`'s `win-now.unavailable` line now prints `winNowUnavailableLine(baseline.reason, NO_FORECAST_LINE)` (`mobile/src/utils/winNow.ts`). The server already sends the code: `/api/league/season-projections` answers 200 `{status: 'unavailable', reason, message}` (`backend/win_now_api.py` `unavailable`), and `loadSeasonProjections` hands the body to the screen as `baseline`. Known codes get one short line; any other code, or none, keeps the Standings line. Mobile only; no server, flag, paywall or web change. Same testID, same layout; the line has no clamp and wraps.

| Server code (`backend/win_now_service.py`) | Why the server raises it | Line |
|---|---|---|
| `postseason_in_progress_unsupported` (`load_league`) | every team's settled games >= `playoff_week_start - 1` | The regular season is over. Win Now returns next season. |
| `live_week_unsupported` (`load_league`, `load_bundle` x2) | next week's matchups have points, or a forecast game date / kickoff in the horizon is at or before now (date-only dates count from midnight UTC) | Win Now is paused for this week’s games. Check back once results are final. |
| `standings_not_final` (`load_league`) | teams' settled game counts differ, or do not divide by the median-match decisions | This week’s results aren’t final yet. Check back once they are. |
| `season_not_active` (`load_league`) | league status is not `in_season` | This league’s season isn’t underway. |
| `platform_unsupported` (`load_league`) | not a Sleeper league | Win Now works with Sleeper leagues only. |
| `best_ball_unsupported` (`load_league`) | best ball setting on | Win Now doesn’t support best ball leagues. |
| `custom_start_week_unsupported` (`load_league`) | `start_week` is not 1 | Win Now doesn’t support leagues that start after week 1. |
| `multiweek_playoffs_unsupported` (`load_league`) | `playoff_round_type` is not 0 | Win Now doesn’t support playoff rounds longer than one week. |
| `unsupported_roster_slots` (`load_league`) | a starting slot outside QB/RB/WR/TE/flex types, or more than 12 starters | Win Now can’t model this league’s starting lineup. |

Not mapped (fallback line): `source_unavailable`, `league_unavailable`, `league_membership_unavailable`, `missing_scoring_settings`, `ambiguous_roster_ownership`, `incomplete_schedule`, `schedule_format_unsupported`, `game_start_cutoff_unavailable`, `stale_forecasts`, the forecast feed's first reason (`missing_forecast_week:<w>`, `projection_fetch_failed:<w>`, …, `season_forecasts.py`) and the simulator's first reason (`season_simulator._validate`). These are data or source faults with no truthful one-line user action. `feature_disabled` is a 404, not this path. `build_context`'s codes (`trade_review_delay_unsupported`, `pick_ownership_unavailable`) are swallowed on this route.

"Reopens" is not promised for `live_week_unsupported`: in the last regular-season week, once results are final the next answer is `postseason_in_progress_unsupported`, so "Check back" is the true wording. "Games are in progress" is not said either: the date-only cutoff starts at midnight UTC of the first game date, before kickoff.

## 1. Analytics scope

- [x] **(c) WAIVED — no analytics needed because:** copy change on an existing line; no new action or event.

## 2. Schema & flag scope

- Tables / columns: none. Flags: none. Env vars: none. Rollback: revert the PR (mobile only; ships with the next build).

## 3. Evidence scope

- [x] **Structural guard:** `mobile/tests/check-win-now-unavailable-reasons.js` (`npm run test:win-now-unavailable-reasons`). Executes `winNowUnavailableLine` over every mapped code, unknown / prefixed / inherited / missing codes; copy rules (no em or en dash, one line, <= 90 chars, <= 2 sentences, no raw code text); the screen renders the helper with `NO_FORECAST_LINE` fallback under the one `win-now.unavailable` node, unclamped; every mapped code is still raised in `backend/win_now_service.py`; the route still sends `reason`. Re-specced: `check-deck-flow-polish.js` 3a; `check-win-now-recovery.js`'s `../utils/winNow` stub gains the helper.
- [x] **Unit tests:** none (no backend change).
- [x] **Code-walk proof:** `win_now_api.py` `unavailable()` → `{status, reason, message}`; `useSession.loadSeasonProjections` returns the body; `WinNowScreen.tsx:252` renders `winNowUnavailableLine(baseline.reason, NO_FORECAST_LINE)`.
- [x] **Width:** `s.body` is 14 pt / 21 pt line height inside the ScrollView's `space.lg` padding, no `numberOfLines`; the longest line (77 chars) wraps to two lines at 375 / 390 / 393 pt. Not seen on a device.
- [x] **Manual TestFlight checklist:**
  1. A Sleeper league after its regular season: Win Now shows "The regular season is over. Win Now returns next season."
  2. A league between Thursday's first game and the week's final results: "Win Now is paused for this week’s games. Check back once results are final."
  3. A league whose week is final (Tuesday after results post): projected standings show, no unavailable line.
  4. At 375 pt, each line wraps fully, nothing ends in "…".
- `testID`s added/renamed: none.

## 4. Docs scope

| Doc | Updated? | Section / reason n/a |
|---|---|---|
| `docs/api-reference.md` | n/a | no route or contract change |
| `living-memory/LLD.md` | n/a | no convention shift |
| `docs/architecture.md` / `living-memory/HLD.md` | n/a | no wiring change |
| `docs/cross-client-invariants.md` | n/a | web Win Now not changed; no shared encoding |
| `DECISIONS.md` | updated | D-288 |
| `mobile/tests/README.md` | updated | Deck polish row |

## 5. Ship gate declaration

- **CI green:** expected on the pushed sha; locally `tsc --noEmit` clean, all 213 `mobile/tests/check-*.js` exit 0, testid-lint OK.
- **Evidence recorded:** `living-memory/TEST_LEDGER.md` 2026-11-28 entry.
- Express lane declared by the operator? no
