# Next — Fantasy Trade Finder

> **Purpose:** forward priority queue. 3–7 items, ordered, each with a one-line *why now*.
>
> **Read at:** session start, after CHANGELOG and HANDOFF. **Write at:** when something finishes or priorities shift.
>
> Companion files: [`OPEN_QUESTIONS.md`](OPEN_QUESTIONS.md) for items blocked on external input; [`CHANGELOG.md`](CHANGELOG.md) for what was done.

---

## Table of Contents
- [Priority Queue](#priority-queue)
- [2026-12-02 — Submitted to App Review with paid enforcement on: the 2027 price rise is owed, then the phone checks](#2026-12-02--submitted-to-app-review-with-paid-enforcement-on-the-2027-price-rise-is-owed-then-the-phone-checks)
- [2026-11-25 — Standings display rows (D-285): operator merge, TestFlight build, then the checklist](#2026-11-25--standings-display-rows-d-285-operator-merge-testflight-build-then-the-checklist)
- [2026-11-24 — League pass: merge the server branch, comp-pass test, then store products, legal copy and the client](#2026-11-24--league-pass-merge-the-server-branch-comp-pass-test-then-store-products-legal-copy-and-the-client)
- [2026-11-15 — Improve pages, Home playoff card, half sheet and Playoff targets ON (D-271): TestFlight 195, then the checklists](#2026-11-15--improve-pages-home-playoff-card-half-sheet-and-playoff-targets-on-d-271-testflight-195-then-the-checklists)
- [2026-11-14 — Playoff targets (D-264): operator choices, merge, TestFlight checklist, then the flag](#2026-11-14--playoff-targets-d-264-operator-choices-merge-testflight-checklist-then-the-flag)
- [2026-11-12 — Max PF moves (D-258): backtest gate, then the follow-ups](#2026-11-12--max-pf-moves-d-258-backtest-gate-then-the-follow-ups)
- [2026-11-11 — Projection model v5: TestFlight build and checklist, first v5 forecasts, then calibrate the SD](#2026-11-11--projection-model-v5-testflight-build-and-checklist-first-v5-forecasts-then-calibrate-the-sd)
- [2026-11-10 — Offer learnings and fast deck are on: device checklists, first production reads, then revision 4](#2026-11-10--offer-learnings-and-fast-deck-are-on-device-checklists-first-production-reads-then-revision-4)
- [2026-11-10 — Roster-first setup (#637, flag on): TestFlight build + checklist, MOD-M1 call](#2026-11-10--roster-first-setup-637-flag-on-testflight-build--checklist-mod-m1-call)
- [2026-11-02 — Web landing (Update 1): cut the ESPN/MFL panels' "or enter a league ID" and "no extra account needed" before web entry ever turns on](#2026-11-02--web-landing-update-1-cut-the-espnmfl-panels-or-enter-a-league-id-and-no-extra-account-needed-before-web-entry-ever-turns-on)
- [2026-11-01 — Shop send (#574 / #577): two Update 1 follow-ups](#2026-11-01--shop-send-574--577-two-update-1-follow-ups)

- [2026-11-03 — Body-size guards: one shared helper for /api/events and /api/feedback (follow-up to #490)](#2026-11-03--body-size-guards-one-shared-helper-for-apievents-and-apifeedback-follow-up-to-490)
- [2026-10-15 — Daily tick dies at the 120 s worker timeout every day: move its inline work off the request thread](#2026-10-15--daily-tick-dies-at-the-120-s-worker-timeout-every-day-move-its-inline-work-off-the-request-thread)
- [2026-10-12 — Usage Trends: run both TestFlight checklists on 1.21.2 (165), then the two design calls](#2026-10-12--usage-trends-run-both-testflight-checklists-on-1212-165-then-the-two-design-calls)
- [2026-10-10 — Home hub: run the TestFlight checklist on 1.20.0, then the two follow-ups](#2026-10-10--home-hub-run-the-testflight-checklist-on-1200-then-the-two-follow-ups)
- [2026-10-07 — Calibration: renew iOS signing, ship 1.18.0, collect grades, read Gate 2](#2026-10-07--calibration-renew-ios-signing-ship-1180-collect-grades-read-gate-2)
- [2026-09-08 — Feedback batch #422–#428: ship on go, run the checklist on 1.17.3, then the four follow-up candidates](#2026-09-08--feedback-batch-422428-ship-on-go-run-the-checklist-on-1173-then-the-four-follow-up-candidates)
- [2026-09-07 — Owner-only: ship the paged insert, restore budgets, then slim per-row evidence](#2026-09-07--owner-only-ship-the-paged-insert-restore-budgets-then-slim-per-row-evidence)
- [2026-09-07 — Team overhaul: PR review, operator D1/D9 confirmation, TestFlight checklist, then flag flip](#2026-09-07--team-overhaul-pr-review-operator-d1d9-confirmation-testflight-checklist-then-flag-flip)
- [2026-09-04 — Personal-market policy: answer Q-038, ship the branch, then Stage A telemetry](#2026-09-04--personal-market-policy-answer-q-038-ship-the-branch-then-stage-a-telemetry)
- [2026-09-03c — API audit fixes: merge the PR, then the held items (ping-then-init, web push, route hygiene)](#2026-09-03c--api-audit-fixes-merge-the-pr-then-the-held-items-ping-then-init-web-push-route-hygiene)
- [2026-09-03b — Web platform entry: merge PR #272, then the "Connect another league" modal follow-up](#2026-09-03b--web-platform-entry-merge-pr-272-then-the-connect-another-league-modal-follow-up)
- [2026-09-03 — After the #413 ship: the checklist that closes Q-037, then the G-8 avoid gap D-175 still has, then the impression gap](#2026-09-03--after-the-413-ship-the-checklist-that-closes-q-037-then-the-g-8-avoid-gap-d-175-still-has-then-the-impression-gap)
- [2026-09-02 — Web parity SHIPPED and live; the only remaining work needs an App Store/TestFlight URL](#2026-09-02--web-parity-shipped-and-live-the-only-remaining-work-needs-an-app-storetestflight-url)
- [2026-08-31 — Finder gap analysis: P0 likes-you tag on the merged landing, then the P1 batch](#2026-08-31--finder-gap-analysis-p0-likes-you-tag-on-the-merged-landing-then-the-p1-batch)
- [2026-08-30b — Second feedback batch (#409/#410/#411/#412): checklist + the G-063 sweep](#2026-08-30b--second-feedback-batch-409410411412-checklist--the-g-063-sweep)
- [2026-08-30 — Feedback batch #407/#406 SHIPPED; run the two checklists, then two small follow-ups](#2026-08-30--feedback-batch-407406-shipped-run-the-two-checklists-then-two-small-follow-ups)
- [2026-08-29 — Age-pref multiplier live: re-measure dispositions in ~2 weeks](#2026-08-29--age-pref-multiplier-live-re-measure-dispositions-in-2-weeks)
- [2026-08-24 — Quick Set `via` gap PR: operator confirm + merge, then the TestFlight check](#2026-08-24--quick-set-via-gap-pr-operator-confirm--merge-then-the-testflight-check)
- [2026-08-23 — Onboarding × calc tour merge: operator decisions, then Wave A](#2026-08-23--onboarding--calc-tour-merge-operator-decisions-then-wave-a)
- [2026-08-22 — Full sweep: merge the review PR, then the build, then the operator flips](#2026-08-22-full-sweep-merge-the-review-pr-then-the-build-then-the-operator-flips)
- [2026-08-22 — negmem: BUILT dark; rollout is two operator flips](#2026-08-22--negmem-built-dark-rollout-is-two-operator-flips)
- [2026-08-21 — Receipts: the P0 prod read, then grade dark, then the screen](#2026-08-21--receipts-the-p0-prod-read-then-grade-dark-then-the-screen)
- [2026-08-20 — Fit-challenger: operator decisions, then the W1 re-light](#2026-08-20--fit-challenger-operator-decisions-then-the-w1-re-light)
- [2026-08-20 — Team Review defect batch: TestFlight pass, merge, then the four planned reports](#2026-08-20--team-review-defect-batch-testflight-pass-merge-then-the-four-planned-reports)
- [2026-08-19 — #360/#361 + #362 built and green; blocked on two operator calls](#2026-08-19--360361--362-built-and-green-blocked-on-two-operator-calls)
- [2026-08-19 — likes-you gates: TestFlight pass, merge, then watch the volume](#2026-08-19--likes-you-gates-testflight-pass-merge-then-watch-the-volume)
- [2026-08-19 — Settings IA follow-ups (branch `feat/settings-ia-hub`)](#2026-08-19--settings-ia-follow-ups-branch-featsettings-ia-hub)
- [Queue cap status — the 7-item cap is blown; proposed drops](#queue-cap-status--the-7-item-cap-is-blown-proposed-drops)
- [2026-08-18b — Follow-on batch status (3/4/5 built; 6/7 resolved)](#2026-08-18b--follow-on-batch-status-345-built-67-resolved)
- [2026-08-18 — Bug-sweep follow-ons (B1–B5)](#2026-08-18--bug-sweep-follow-ons-b1b5)
- [2026-08-16 — Matchmaking engine follow-ons](#2026-08-16--matchmaking-engine-follow-ons)
- [2026-08-16 — Presentment-rules follow-ons (G6, D-062)](#2026-08-16--presentment-rules-follow-ons-g6-d-062)
- [2026-08-15 — Guided Onboarding v2 built dark; graduation + Phase 2 queued](#2026-08-15--guided-onboarding-v2-built-dark-graduation--phase-2-queued)
- [2026-08-15 — Open-access Phase A SHIPPED; B/C queued](#2026-08-15--open-access-phase-a-shipped-bc-queued)
- [2026-08-15 — Compressed-board engine fixes SHIPPED (PR #122)](#2026-08-15--compressed-board-engine-fixes-shipped-pr-122)
- [2026-08-15 — Co-owned roster follow-on](#2026-08-15--co-owned-roster-follow-on)
- [2026-08-14 — Year-in-Review capture follow-ons](#2026-08-14--year-in-review-capture-follow-ons)
- [2026-08-13 — Notification inbox follow-ons](#2026-08-13--notification-inbox-follow-ons)
- [2026-08-11 — P0 remediation status + deferrals](#2026-08-11--p0-remediation-status--deferrals)
- [2026-08-08 — Priority Queue](#2026-08-08--priority-queue)
- [Queue Hygiene Rules](#queue-hygiene-rules)

---

## Priority Queue

Launch handoff 2026-11-04; refreshed 2026-11-09 after the #629/#628 release (`b1440b7b` live). These seven items are active; older dated sections below are preserved history requiring retriage, not an authorization to run them.

1. **Run the physical-iPhone timing matrix on TestFlight 1.22.0 (183)**, which is in internal testing as of 2026-11-10 and built from `b1440b7b` code. *Why now:* the 200 ms gate is the open launch blocker. `all-entry` needs at least 40 samples from at least 2 physical iPhones per cohort: cold and warm, Wi-Fi and cellular, immediate taps after league or preference changes, targeted and pinned searches, every entry point, and the offline/paywall/verify/no-solution states. Read it with `scripts/qa/instant_trade_report.py --production --app-version 1.22.0 --client-build 183 --require-physical-iphone`, per [the acceptance doc](../qa/instant-trade-acceptance.md).
2. Resolve #584's KTC zero-weight pin decision; parser restoration and later blend activation remain separate operations.
3. Hold release-only #456 until 2026-11-18; supply/validate the store install destination at the intended release.
4. Complete platform proof/legacy-entry cleanup and installed-build checks before changing the landing flag; [runbook](../docs/runbook.md).
5. Complete store/provider/device and enforcement evidence before enabling subscriptions, referral, D1 or tips. Code presence is distinct from activation. Purchase restore still needs verification. **Subscriptions (2026-11-21, `feat/paid-launch`, not merged):** the code-side gaps are closed and the ordered turn-on, rollback and device checklist (purchase, trial, restore, lapse, refund, cross-device, delete) is [docs/plans/monetization-launch/paid-launch/turn-on-runbook.md](../docs/plans/monetization-launch/paid-launch/turn-on-runbook.md); the operator's open calls are its §A4–A7.
6. Address the separate board-history deletion race and wider private deck export filtering; scrub/reader merges do not prove these complete.
7. Review actual daily-tick deployment/health and remaining TestFlight checklists; historical outage reports below do not establish current production state.

**2026-12-02:** item 5 is overtaken for subscriptions. Paid enforcement is on and the app is in App Review; what is owed is in the 2026-12-02 section below.


## 2026-12-02 — Submitted to App Review with paid enforcement on: the 2027 price rise is owed, then the phone checks

Record: [docs/business/ops/2026-12-01-paid-launch-prep.md](../docs/business/ops/2026-12-01-paid-launch-prep.md). In order:

1. **Schedule the 2027-01-02 price rise again, once Apple approves the Pro plans.** *Why now:* it has a hard date. Fixing the Pro plans' prices for review removed the scheduled US rise on both ($34.99 a year, $6.99 a month, existing subscribers kept at $24.99 and $4.99), Apple's page cannot schedule one on a never-approved plan, and the app already tells people the price rises that day. Steps and figures: the record's "Owed" section. Confirm the figures with the owner.
2. **Sign in once with the review name on the live server** ([review-account runbook](../docs/plans/review-account/runbook.md), step 4). *Why now:* it is the first thing Apple's reviewer does, and nobody has reported doing it.
3. **Run the turn-on runbook's phone checks C1 to C15**, then B6a on the owner's word. *Why now:* paid enforcement is on and none has been run on a phone. Rollback is [the runbook's](../docs/plans/monetization-launch/paid-launch/turn-on-runbook.md) §R, step 1.
4. **Read Apple's review result** on the App Review page before saying anything about it. Release is manual, so approval does not release the app.

## 2026-11-25 — Standings display rows (D-285): operator merge, TestFlight build, then the checklist

Merged and built (TestFlight 1.22.0 (202)); the device checklist is what remains. Not queued above the seven active items. In order:

1. **~~Operator reviews and merges the PR~~ — DONE 2026-11-26** (PR #740, merged as `4f385af3`). *Why now:* nothing else is blocked on it, and no flag exists, so merging is the release decision for the next build.
2. **~~Cut the next TestFlight build~~ — DONE 2026-11-26** (1.22.0 (202) from `main` `28c0efb8`, EAS build `f2836374`, submitted). *Why:* the change is app-only; no server deploy changes anything.
3. **Run [the checklist](../docs/plans/standings-display-rows/testflight-checklist.md)** on build 202, after a weekly forecast, and log it in TEST_LEDGER. *Why:* it is the only runtime evidence (D-056); steps 19 and 20 cannot run until a doctored payload or the season's end.

Deferred by the operator (not queued): the Luck and Median what-if views (need completed weekly scores in the saved forecast), the web version.

## 2026-11-24 — League pass: merge the server branch, comp-pass test, then store products, legal copy and the client

Server and client are both built dark (`monetize.league_pass` off) on `feat/league-pass-server` and `feat/league-pass-client`; see [HANDOFF](HANDOFF.md) and `docs/plans/monetization/league-pass/`. Not queued above the seven active items. In order:

1. **Open the server PR and merge it** (operator's go-ahead). *Why now:* the client branch is stacked on it, and `main` conflicts with it again within hours in the living-memory files.
2. **Check Postgres before the merge reaches production:** the two partial unique indexes (`uq_league_passes_active_league`, `uq_league_passes_active_buyer`) and the seat ordering. *Why now:* the suite only runs on SQLite.
3. **Comp-pass test with real leagues** (PRD R39): turn the flag on with `LEAGUE_PASS_LEAGUE_ALLOWLIST` naming one or two leagues, comp them through `POST /api/admin/league-pass/comp`, and read `league_pass_coverage_used`. *Why now:* it shows whether covered members use Pro before any purchase is possible. The released app has no league pass code, so it still locks by account Pro on the device; this test reads server use only until a build carries the client.
4. **App Store Connect and RevenueCat** (operator): one product `ftf_league_annual` with a 1-month free-trial introductory offer, offering `league`, no IAP key needed. App Store Connect side reported done 2026-11-24 by the App Store Connect session (Apple id 6838943409, $99.99, USA only, level above the individual plans, state MISSING_METADATA: review screenshot and notes still owed). Multiseat purchases are OFF on the product (operator, 2026-11-25; the App Store Connect session read back "Not Allowed" after the change). RevenueCat reported done 2026-11-25 by the same session: product attached to `pro`, offering `league` with one package `$rc_annual`, `default` offering unchanged. Neither is verified from this branch; no purchase has been tested.
5. **Legal copy: done 2026-11-26** on branch `feat/league-pass-legal-copy` (legal R29.1-R29.63: 14 strings changed, 4 cover lines on the quote, billed price largest, Restore on the league pass screen, Terms §14.2 and new §14.12, Privacy P1-P4, effective dates November 26, 2026). Not merged. **Refund block (review §4.5): owner chose A on 2026-11-26.** Every refunded pass stays blocked from buying again; no server change; Terms §14.12(g) stands as written. Lift a block by hand when a buyer whose pass never attached emails. Review file (gitignored): `data/review/app-store-connect-2026-11-22/league-pass-legal-review-2026-11-26.md`.
6. **Decide the client's base** (operator): it must be combined with `feat/paid-launch` before a build, and Shop offers converted to `useProForLeague` there. Then the client PR, a TestFlight build, and the 24-step checklist in `evidence-client.md`.
7. **In the first sandbox purchases, check** the refund event shape, the upgrade event sequence, and that a buyer who used the individual free month is charged from day one (one introductory offer per subscription group).

Deferred: PRD R7 wording for Sleeper co-owners; a league name on `GET /api/league-pass`; Settings wording for a buyer who left their league; swipe's `impression_id` may name the user's own impression from another league (affects every user, not a pass bypass).

## 2026-11-15 — Improve pages, Home playoff card, half sheet and Playoff targets ON (D-271): TestFlight 195, then the checklists

PRs #689, #693 and #696 merged; `league.direction_pages`, `league.direction_card`, `league.direction_view_sheet` and `league.playoff_targets` turned on ([D-271](DECISIONS.md)). The sheet has three rows; the playoff row and page read "next forecast" until each league's next weekly run. Not queued above the seven active items. In order:

1. **TestFlight 1.22.0 (195), built from `83142801`** (built and uploaded to App Store Connect 2026-11-15: EAS build `a79831cb-021f-4711-aac7-db6be8c7dfd2`, submission `849bab07-c58d-49c7-8401-556e88ae9a4f`; Apple's processing and tester availability not confirmed). *Why now:* builds 194 and earlier have none of this code; the flags change nothing on them.
2. **After Tuesday's weekly forecast, run the checklists** on build 195: `docs/plans/league-projections/direction-pages/evidence.md` §4 and §9, read with §10, and `docs/plans/league-projections/playoff-targets/evidence.md` §3. Items that need the third sheet row or the playoff page (§9 items 8, 11, 12; §4 items 2, 7-9) need a forecast saved after the flag went on; the flag-off items now need a server flag change. Only runtime evidence the app side gets (D-056). Also read the job's added time in the production logs (`elapsed_ms` in the saved block).

Still deferred (D-270): the card's button row (cells A/B), `league.direction_both_middle`, the experiment definition.

## 2026-11-14 — Playoff targets (D-264): operator choices, merge, TestFlight checklist, then the flag

**2026-11-15:** merged as PR #689 and turned on ([D-271](DECISIONS.md), operator: "I want playoff targets on"); items 2 and 4 are done, item 1 was not answered one by one (the defaults ship), item 3 is in the D-271 section above.

Built dark on `feat/playoff-targets` (PR open, not merged). Flag `league.playoff_targets` is off. In order:

1. **Operator answers the choices in [scope.md](../docs/plans/league-projections/playoff-targets/scope.md) §0** (P1–P15, W1–W5). *Why now:* nothing should merge before they are seen. The two most likely to change: P2 (a row for a team at or above 50% implies its manager saved Rebuilding or Tanking; today the row does not name the outlook) and P4 (the number assumes nothing is given up).
2. **Review and merge the PR** with the flag off. Merging changes nothing a user sees.
3. **TestFlight build, then the checklist** in [evidence.md](../docs/plans/league-projections/playoff-targets/evidence.md) §3 on a test account with the flag on. This is the only runtime evidence the app side gets (D-056).
4. **Turn the flag on** (`config/features.json` + the three flag fixtures, or the reload route). Sections read "appear after the next update" until the next weekly forecast (Tuesday 09:30 ET).

Follow-ups, not built:
- ~~An operator re-run for forecasts saved without the block~~ Built 2026-11-16: `retry_missing_targets` (D-273, runbook).
- A backtest of the playoff-chance gain against real seasons (W3).
- Read the weekly job's real time once the flag is on (`elapsed_ms` in the saved block); the fixture figure is from a laptop.
- Auto-run of the trade search from the hand-off (W5), shared with Max PF moves' own follow-up.

## 2026-11-12 — Max PF moves (D-258): backtest gate, then the follow-ups

Built dark on `feat/max-pf-moves` (backend) and `feat/max-pf-moves-app` (app). Not queued above the seven active items; none of these is a launch blocker.

1. **~~Backtest before the flag goes on~~ — DONE 2026-11-12** (`docs/plans/league-projections/max-pf-trade-away/backtest/README.md`): the list is right (0.6% of listed players had no real drop over 5+ weeks), the shown drop is about a third too small (hindsight, not bench depth), threshold 5 stands. Operator, asked whether to add a caveat line before the build: "Build without it". TestFlight 1.22.0 (191) was cut from `90d8837c` with no caveat line. **Flag turned ON 2026-11-12 on the operator's word ("Flip the flag on too", [D-259](DECISIONS.md)).** Next: after Tuesday's weekly forecast, run the TestFlight checklist in `app-evidence.md` §5 on build 191 and confirm the weekly job's added time in the production logs. Open: whether a caveat line or a correction is wanted before the flag goes on; re-run the backtest on frozen pregame snapshots before any correction factor.
2. **D-240 pricing for leagues not on max PF order.** When a league answers `reverse_standings` or `lottery_or_other`, `_league_pick_projection` should return None (price generic). *Why:* today those picks are still priced from the max PF forecast (contract §7.3).
3. **Auto-run from "Find trades".** A new R1 `find_trades_tapped.source` (`maxpf_moves`) and opponent-less auto-run in TradesScreen. *Why:* v1 only prefills the canvas.
4. **If `calc.inline_home` is ever turned off:** the hand-off's prefill is ignored; add the ~8-line TradesScreen effect that calls `resetDeckForNewTargets()` when store pins change from outside (app-evidence.md §3). Not built.
5. **Website version** of the section (the old non-playoff picks tab is web-only today). *Why:* W2 left it out of v1.
6. **Reconcile `leagues.draft_order_rule`** (member-written) with the ESPN/MFL forecast design's operator-set rule when that design is built.
7. **v1.1 (D-261), built on `feat/max-pf-moves-show-all`, not merged:** every row listed, the "None of these changes your projected pick on its own." sentence, "Top 2 / Top 3 together" lines. After merge and a new TestFlight build: one `retry_missing_moves` call (every block's settings hash moved), then `app-evidence.md` §8.2 items 8–12. This also answers item 1's "the shown drop is too small" question only partly: combined lines show what two or three players together do.
8. **Hand-off for a combined line.** "Find trades for A and B" (two or three give pins). *Why:* v1.1 combined lines have no hand-off (contract §12).

## 2026-11-11 — Projection model v5: TestFlight build and checklist, first v5 forecasts, then calibrate the SD

*Why now:* the backend and web are live on merge; the app screens are not in build 184, and the SD is a provisional number.

1. Cut a TestFlight build and run the 10-step checklist in [`../docs/plans/league-projections/v5-scope.md`](../docs/plans/league-projections/v5-scope.md).
2. Read the first v5 forecasts in production (aggregates): how many leagues come back complete, incomplete, or stopped with `missing_weekly_projections`. One incomplete slot withholds the suggestion for a whole league; loosen the rule if that is most leagues.
3. Calibrate `model.score_sd` on real pregame snapshots once a few weeks of v5 runs exist (method in `docs/plans/league-projections/universal-sd/README.md`). Raise retention or copy the pairs out first: runs are kept 7 days.
4. Operator calls: an event for "suggestion shown / taken" (none exists); whether a team with only unsigned or position-less players should stop a league's run (it does today).

## 2026-11-10 — Offer learnings and fast deck are on: device checklists, first production reads, then revision 4

Not in the seven active items. Live since 2026-11-11T05:28Z (`13865d73`, #641 + #643); iOS 1.22.0 (184). [Release record](../docs/business/ops/2026-11-10-offer-learnings.md).

1. **Run the TestFlight checklists on build 184**: fast deck ([scope §3](../docs/plans/realtime-trade-engine/scope.md)) and each scope block in [offer-learnings](../docs/plans/offer-learnings/). *Why first:* nothing in this release has run on a device.
2. **Read the first production searches.** `fast deck: served cards=…` lines in Render's logs and `trades_generated.gen_ms` against the days before. *Why:* the fast deck went on without a shadow day; its agreement with the full engine is proven offline only.
3. **Watch the first private Sleeper reads** (`sleeper offers read league=…` lines; auth failures back off 24 h). *Why:* since D-227 (2026-11-11) every Send in Sleeper user's app-sent trades are followed without the switch, and the read has only run against fixtures.
4. **Read the revision 4 Calibration round** once testers grade (`GET /api/admin/grading/report?round_id=outlook-v2-v4-1&include_open=1`), then decide revision 4's selector and `trade.partner_activity`. models-eng review of pipeline 15 → 21 is still owed.
5. **Make revision 2 cheaper without changing results** (recommendation R2b). *Why:* family completion is more than half the exact evaluations, and bilateral-1 on the same requests takes 71 ms.
6. **Find the unordered iteration that makes the full engine vary between processes** (R0).
7. **Rules-first deck is on since 2026-11-11 (D-235):** read the first production jobs (`rules-first:` lines, fallbacks, guard warnings, the five-card floor), then decide the Match strength bar's future and whether opponent-scoped and intent requests should join. Throw-in muting (`docs/plans/filler-muting/design.md`) builds on this.

Detail: [recommendation](../docs/plans/realtime-trade-engine/recommendation.md) · [offer-learnings plan](../docs/plans/offer-learnings/plan.md).

## 2026-11-11 — Roster setup tier page (D-233): TestFlight checklist, then read the first saves

1. Run the 15-step checklist in [`../docs/plans/roster-first-trade-setup/scope-tier-rank.md`](../docs/plans/roster-first-trade-setup/scope-tier-rank.md) (build notes) on the first build that carries it.
2. Read `roster_setup_tiers_saved` against "giving too much value" passes once a few users have re-tiered (tracking addendum 2026-11-11).
3. Operator calls left open: placeable picks (needs engine work, PRD Q5); whether two players moved up together should both sit at the very bottom of an occupied tier.

## 2026-11-10 — Roster-first setup (#637, flag on): TestFlight build + checklist, MOD-M1 call

1. **MOD-M1:** pipeline 15 deployed after the Nov 10 freeze, so decide whether a re-run is owed or the frozen candidate `b1440b7b` stands (models-eng). The flag is now on, so pipeline 15 changes trades for any user who tags a player Move.
2. **TestFlight checklist:** 1.22.0 (184), uploaded 2026-11-11T05:35Z from `13865d73`, includes `9c252819` and so the setup screen (183 predates it). Run the 8-step checklist on 184 in [scope §3](../docs/plans/roster-first-trade-setup/scope.md). The flag was turned on 2026-11-10 before the checklist ran (operator call); if a step fails, roll back with the flag.
3. Follow-up candidates from the build review:
   - serve `picks_pool_cap` to the client (it is hard-coded to 6);
   - decide whether the first-pass push waits for an active guide-tour step;
   - add `trade_block` to the default-dark revision arms (`trade_gen_outlook_evidence.py`, `trade_gen_bilateral_candidate.py`);
   - the shop window and presentation-v2 passes don't trigger the setup.

## 2026-11-02 — Web landing (Update 1): cut the ESPN/MFL panels' "or enter a league ID" and "no extra account needed" before web entry ever turns on

1. **Cut the clauses, removal only** (head-eng, 11-02, from release-lead's #570 QA P3-5): `web/index.html` `#espn-or` ("or enter a league ID"), the MFL explainer's "…or enter a league ID — no extra account needed." and the MFL sign-in block's "or enter a league ID" divider. Match the app's #570 wording: "ESPN dynasty leagues are supported. Sign in to ESPN." · "MyFantasyLeague dynasty leagues are supported. Sign in to MFL." *Why not now:* nobody can see them. `#entry-espn` / `#entry-mfl` open only through `selectEntryPlatform`, which returns early while `WEB_PLATFORM_ENTRY = false` (`web/js/app.js`, pinned by `GATE-web-espn-mfl-off`). Even with it true, an ESPN/MFL pick goes to the "use the app" step, never the panel. *Why before Update 1:* both claims are false under #430/#421 (an ID alone is refused; some MFL paths go to Apple), and web parity with the app's tiles is the operator's preference.
2. **With it, the web tiles** (app parity with #570), and marketing's call on "We'll find your leagues" (`#espn-signin-hint`, and the app sheets' copy, pending via head-eng).
## 2026-11-01 — Shop send (#574 / #577): two Update 1 follow-ups

Product logged both on 2026-11-01 as fine for launch (release-lead's #577 QA, P3-3). The context is in [`docs/plans/shop-send-elo/scope.md`](../docs/plans/shop-send-elo/scope.md) and D-210.

1. **A sent package stays out of the sender's deck until the proposal resolves, or for at least 30 days.** Today a Shop send's `decision = "send"` row is decided only through the D-067 discovery keys' 7-day like window. The pre-#574 Shop like sat in Awaiting and was excluded by R4 for as long as it was live. *Why:* without this, a trade the user already sent on the platform can come back to their deck after a week.
2. **A later calculator ✓ of a package already sent adds no second Elo update.** `find_live_trade_like` reads likes only, so the queue route doesn't see the send row's shared `calcq_` id. The ✓ should still record its like and card, without the Elo. *Why:* head-product's "no double count" covers send then queue, not just queue then send.
3. **If analytics-lead wants "the event mirrors the row" on `calc_queue` too** (release-lead's #577 QA, pre-existing): the queue route (`server.py`, `queue_trade_for_opponent`) fires `trade_proposed` inside the same `try` as its swipe persist, so a raised `save_trade_swipes` drops the event although the like row is written. That's the opposite of the Shop send, which fires on the row. *Why:* it's analytics-lead's call whether `calc_queue` should match.

## 2026-11-03 — Body-size guards: one shared helper for /api/events and /api/feedback (follow-up to #490)

1. **Fold the two chunked-body guards into one helper.** #490 caps a chunked `POST /api/events` body with the same per-request `max_content_length` (cap + 1) pattern #360 added for `POST /api/feedback`, as a second copy. A shared helper keeps the next route from growing a third. *Why now:* not launch-blocking; do it after 11-18, when both are on main.
2. **If client-side props truncation is wanted, file it with analytics-lead.** No client truncates props today (#490 QA, 2026-11-03); the server drops an envelope whose props exceed 4,096 bytes. *Why now:* only if a real event starts nearing that.

---

## 2026-10-15 — Daily tick dies at the 120 s worker timeout every day: move its inline work off the request thread

1. **Fix the tick** ([runbook § Known outage](../docs/runbook.md)). Weekly replenishment (Wed–Sun) and, on the other days, an earlier inline step (most likely the re-engagement scan) run on the request thread past `--timeout 120`. The worker is killed every day about 13:33 UTC. The fix: run them on daemon threads, as the tick's other heavy steps already do, then confirm a `200` and an `extra.usage_refresh` key in the tick response. *Why now:* every later step has been silently dead since at least 2026-10-01, including the roster-snapshot sweep, receipts grading and the Usage Trends store, and the daily kill restarts the only worker. The operator chose to report rather than fix on 2026-10-15.
2. **Until then, weekly by hand:** `python3 scripts/refresh_usage_trends.py --remote` once Sleeper's state rolls to the next week. *Why now:* otherwise Usage Trends falls back to live fetches and misses stat corrections.

## 2026-10-12 — Usage Trends: run both TestFlight checklists on 1.21.2 (165), then the two design calls

1. **TestFlight checklists** on 1.21.2 (165): [scope §3](../docs/plans/usage-trends/scope.md) (12 steps) and [scope-order-toggle §3](../docs/plans/usage-trends/scope-order-toggle.md) (8 steps, the order toggle). *Why now:* the flag is already on in prod, and this is the only runtime evidence the screen gets (D-056).
2. **Confirm week 5 lands** in `usage_week_loads` on the first 13:30 UTC tick after Sleeper's state rolls to week 6. *Why now:* it is the first week the store picks up on its own schedule rather than by backfill.
3. **Operator calls:** a frozen player column in Raw stats, and extra filters (My team only, Big jumps only, NFL team, minimum usage). *Why now:* both were offered during the build and not decided.

## 2026-10-10 — Home hub: run the TestFlight checklist on 1.20.0, then the two follow-ups

Shipped in #319 ([D-202](DECISIONS.md)). `nav.home_hub` is on.

1. **The operator runs the 15-step checklist** in [scope §3](../docs/plans/home-engagement/scope.md) on 1.20.0. *Why now:* it is the only runtime evidence (D-056). The things to eyeball: the fold (Find a trade above it on a 6.1" phone), the Sell landing at the end of the list, and the banner.
2. **ESPN/MFL current standings** (scope F2): a small `GET /api/league/standings` that serves ESPN's already-parsed mTeam record plus one MFL `leagueStandings` read. *Why now:* those leagues show "Not available" on Home's Standings row.
3. **Decide F1:** League Summary's Season-outlook strip still runs the 10,000-sim outlook when the League tab opens. Should it move to the Standings page, as Home's did?

## 2026-10-07 — Calibration: renew iOS signing, ship 1.18.0, collect grades, read Gate 2

Shipped server-side in PR #312 ([D-196](DECISIONS.md), [D-197](DECISIONS.md)). 1.18.0 (159/160) is in TestFlight. 11 sessions pre-generated, incl. targeted ones (#313).

1. ~~Renew the iOS certificate and rebuild 1.18.0~~ **DONE 2026-10-07**: builds 159/160 in TestFlight.
2. ~~Merge #314, deploy, then target the ESPN league~~ **DONE 2026-10-08**: `4de823ad` live, ESPN 11896 session open (40 cards).
1a. **Round 3 readout (from 2026-10-15).** Filtered live engine vs value core v4 vs fit A/B, as Yes/No would-send rates per grader. Read with `report?since=2026-10-15`. Confirm `deck quality filters {…}` counts in Render logs look sane (no deck emptied). Run the 1.21.3 TestFlight checklist.
1b. **Operator decision: go live?** Recommendation (2026-10-14): keep today's engine as the default, with the breakup and redundancy filters applied to its output; run value core v3 and fit A as live experiment arms; add a per-engine outcome readout (like/send/accept) and a promotion rule. *Why now:* three graders cannot settle the engine question, so real usage has to.
2. **Read round 2 per grader.** As of 2026-10-10, 19 open v3 decks plus 3 finished v2 decks (operator ×2, gdubs10). Fit A leads for the operator (3.96) and trails for gdubs10 (3.22); today's engine is the steadiest across both. Read v3-only grades with `report?since=2026-10-10`.
2a. **Round 2 now carries four arms** (today's engine, value core v2, fit A, fit B) across 22 decks for 9 users (2026-10-09). Read with `report?since=2026-10-09T15:45:45`. The fit arms are thin (A 1–19, B 0–9 per deck); if they are too small to read, the lever is a near-mutual partner gain (D-200). Re-run `backend/eval/fit_scorecard_test.py` once round 2 has grades.
2b. **Round 2 (value-core-2) is live**: 12 decks rebuilt 2026-10-09. Read with `report?since=2026-10-09T15:45:45`. **Then** run the fit-scorecard test once the operator signs off on its v0 multipliers (plan doc: claude.ai/code/artifact/8886e24e-2cb7-482e-b263-dcf7b749c1f4). *Why now:* it decides whether fit-first generation replaces the enumerate-then-rank design.
3. **Get graders onto 1.18.0.** lofman was last seen on 1.16.11 and MangoPatti on 1.17.3. Bcork has never signed in. *Why now:* their decks are built, but the tab only exists on 1.18.0.
4. **Run the TestFlight checklist** (`docs/plans/blind-grading/code-walk-mobile.md` §9). *Why now:* the only runtime evidence mobile gets.
5. **Collect grades, then read Gate 2** (`GET /api/admin/grading/report`): does the value core grade ≥ today's engine? *Why now:* it decides whether `trade.value_core` turns on.
6. **Fix the weekly replenishment timeout** (spun-off task): gunicorn reaps the daily tick mid-pass, so it gets through about 1 pair/day. *Why now:* users late in the sort order never get a weekly deck.
7. **Re-freeze the bench leagues** (picks fix) and re-run the value-core bench. `read_league_inputs` must also read ESPN `source='user'` picks (#314 fixed only the grading path). *Why now:* the 2026-10-01 real-league numbers excluded picks.

## 2026-09-08 — Feedback batch #422–#428 SHIPPED: run the checklist on 1.17.3, then the follow-up candidates

1. ~~Ship the batch~~ **DONE 2026-09-08**: `1371d2e5` on main, Render live, iOS 1.17.3 (155) uploaded, items `fixed`.
2. **Run the [consolidated checklist](../docs/feedback/items/422-win-now-ffv3-unavailable/testflight-checklist.md)** on 1.17.3 — the batch's only runtime evidence.
3. **Decide the hero colour:** true red needs a Chalkline token (ADR-004/005); today it ships in ice via one constant (D-192).
4. Follow-up candidates surfaced by QA/planners, not built: Lakeview's Win Now refusal for `unknown_starter_availability` (three Questionable starters) and the `live_week_unsupported` window from week 1; DEF-slot wording in the Win Now sentence; crown credit when the other side is all firsts (D-190); search-job path stores only the refusal reason; first-year startup league has no linked example to verify D-189 live.

## 2026-09-07 — Owner-only: ship the paged insert, restore budgets, then slim per-row evidence

1. **Ship `claude/owner-only-impression-chunking` after PR #288 lands** (operator sequencing). Rebase on fresh `origin/main`, exact-head CI, squash-merge, verify Render LIVE on the merge sha. Fix + evidence: [G-072](GOTCHAS.md), [runbook row](../docs/runbook.md#common-failure-modes), `backend/tests/test_deck_impressions_paging.py`.
2. **Restore the stopgap budgets.** `python3 scripts/set_knob.py owner_pair_budget 4096` and `owner_total_budget 60000` (source `owner-only-oom-recovery-20260907`), then one real Find a Trade and confirm in Render logs a `bake-off run … roster=owner_v1` line with no `impression logging failed` after it. Until then decks are ~250 cards, not uncapped.
3. **Slim the per-row evidence** — separate PR, touches `docs/data-dictionary.md`. Every owner impression row repeats two run-wide blobs: `features_json.owner_generation` (~5 KB, identical across the deck) and the 309-key `config` block inside `owner_request` (~9 KB). Both already live once per run in `bakeoff_runs.config_json`. Keep per-card `valuation_json` and the per-card input projection; reference the run for the rest. Halves the write for the same evidence.
4. **Then the owner_v1 tuning recommendations** from the 2026-09-07 interview review, in order: rank by the weaker side's utility; give the fairness setting the R01 meaning (personal-loss allowance); stop counting age three times (market map is already `age_pref_value`-adjusted, then `_now_lean` in selection/utility, then `age_now_mult` in the lineup proxy); demote counterparties on pure consensus fallback; asymmetric middle-outlook weights; headliner-repeat demotion. Each is a scope block against `docs/plans/owner-engine-challenger/scope.md`.

## 2026-09-07 — Team overhaul: PR review, operator D1/D9 confirmation, TestFlight checklist, then flag flip

1. **Review and merge the branch** `claude/team-overhaul-scoping-ea1c72` (flag off, additive tables, propose route unchanged) — *why now:* the build is complete and green locally; CI on the PR is the pre-ship gate.
2. **Operator confirms D1 and D9** ([D-188](DECISIONS.md), [PRODUCT-SPEC §8](../docs/plans/team-overhaul/PRODUCT-SPEC.md)) — Sleeper-only sends with copy handoff elsewhere; Acquire card below Team review.
3. **Cut a TestFlight build and run the 10-item [device checklist](../docs/plans/team-overhaul/QA.md)**, especially step 8 (tied offers against Sleeper — `supports_conflicting_offer_race` is `unverified`).
4. Flip `overhaul.enabled` for the operator device first (tester allowlist pattern), then widen.
5. Separate feature, unchanged: **first come, first served — single sell asset** ([plan §Separate future feature](../docs/plans/team-overhaul/plan.md#separate-future-feature)).

## 2026-09-04 — Personal-market policy: answer Q-038, ship the branch, then Stage A telemetry

**Why now:** the 2026-09-04 prod read is the strongest engine finding in months — the personal-ranking signal is real (top-quartile mutual surplus liked 38.6% vs 15.5–25.9%) and **the final composite has ~zero correlation with likes**, so the engine computes the signal and then discards it. [D-180](DECISIONS.md)/[D-181](DECISIONS.md) are built and dark on `claude/fleeced-trade-engine-balance-c0c75d` (uncommitted; full suite green, 87 new tests, flag-off byte identity proved three ways). In order:

1. **Answer [Q-038](OPEN_QUESTIONS.md) — the one real product call.** The policy prices personal values raw (confidence-shrunk); the generators' own surplus gate prices them **marginal** when `trade.marginal_value` is on. They disagree systematically. Two-sided gain therefore gates **Conviction** rather than everything (a Core card is market-plausible on its own and is not re-litigated under a definition the generator does not use). Answerable from Stage-A shadow data — compare `valuation_json.mutual.personal_opportunity` against the card's own `mismatch_score` — so it does **not** block the merge, only the Stage-B flip.
2. **Commit, PR, merge.** One coherent change; CI green on the pushed sha. Nothing in it is user-visible while the flags are off.
3. **Stage A: turn on `trade.valuation_telemetry` only.** Run the [checklist](../docs/plans/personal-market-policy/testflight-checklist.md) first — it carries the brief's own **release blocker** (a successful controlled proposal that fails to produce an owned, non-stale impression-linked row). Bar to clear before Stage B: ≥99% of new divergence impressions carrying a parseable snapshot whose assets match `assets_json`, recomputed ratio within 0.001 of stored fairness, p95 generation latency up ≤5%. Watch `trade_policy.HEALTH.asset_mismatches` — non-zero there means a snapshot was built from a different package than the one served.
4. **Stage B is not authorized yet.** `trade.personal_market_policy_v1` needs Stage A's bar met **and** an operator-approved within-user crossover schedule. Randomize at the **deck-job** level; a deck must never mix variants, because composition is part of the treatment. Do not delete or pause a generator arm on the present sample — the three arms' 95% intervals fully overlap (n=33/74/47, five deciding users).
5. **Then the analysis actually becomes possible.** [two-user-funnel.md](../docs/plans/personal-market-policy/two-user-funnel.md) is the contract: nine distinguishable states, so "A liked and B did not" can no longer be read as a rejection without confirming B's exposure. Historically that was unavoidable — a mirror never served left no row at all.

## 2026-09-03c — API audit fixes: merge the PR, then the held items (ping-then-init, web push, route hygiene)

**Why now:** [`docs/reviews/2026-09-03-api-audit.md`](../docs/reviews/2026-09-03-api-audit.md) found ~26 Sleeper calls per app open and a stack of client-side re-fetches; findings 1, 2, 4, 5, 6, 7 (as poll-pause), 8, 9, 10 are built on `claude/api-audit-redundancies-9a6075` (D-178). In order:
1. ~~Merge the PR~~ **SHIPPED 2026-09-03** — `main` @ `c2775fe0`, Render live 16:33 UTC. Web half verified in prod (`/warm` = 25 bytes, deployed `app.js` has no raw-players call site). **Still owed:** open the app once and count `→ Sleeper GET` lines after `=== /api/session/init` in the Render log (expect ≤7); and the 5-step TestFlight check in the PR #273 body, which needs an EAS build cut after this merge.
2. **Finding 3 (held — operator question answered 2026-09-03):** ping-then-init on mobile would stop the daemon's league resync on every foreground, so rosters/trade block/picks would only refresh on cold start. If wanted anyway, the safer variant is server-side: daemon skips sub-syncs completed <15 min ago. Decide; not built.
3. **Finding 7 as real web push:** service worker + VAPID keys in Render + a subscriptions table + `pywebpush` — schema + dependency, so a scope block first. The 30 s poll now pauses on hidden tabs; that is the shipped fix.
4. **Route hygiene (audit §Removal candidates):** delete `POST /api/reset`, `GET /api/leagues`, `GET /api/skips`, `GET /api/players/<id>` (no caller anywhere) and the 10 dead mobile wrappers; alias `/api/tiers/dismiss` → `/api/trio/skip`; fold `/api/progress` and `/api/trades/matches`; fix `TestStagesScreen`'s call to the nonexistent `/api/test-users/templates`. Each is an `api-reference.md` row.
5. **Two things the build agents found in passing:** the web demo path writes its token to `sessionStorage` but `boot()` reads `localStorage` (demo session never adopted; flag is off in prod); `signOut` does not `queryClient.clear()` (stale league caches survive an account swap within `gcTime`). And the MFL `set_platform_future_picks` self-warming leak in the cron activity filter (D-178).
## 2026-09-03b — Web platform entry: merge PR #272, then the "Connect another league" modal follow-up

**Why now:** the web landing now offers ESPN/MFL entry ([D-177](DECISIONS.md), shipped 2026-09-03, `main` @ `ca5fac46`) but the in-app "Connect another league" modal (`web/index.html` `#connect-league-modal`, `app.js` `connectPastedLeague`, and the smart-start URL path) still answers an ESPN/MFL URL with "sync is on the roadmap" — now a false statement on a page that links those platforms at the door. In order: (1) confirm the Render deploy and run the scope §V3 prod check (4 steps); (2) wire the modal's ESPN/MFL branch to the same preview → team-claim rows the landing uses (under a live session it is the plain `/api/{espn,mfl}/link` preview/import — no mint), or delete the "roadmap" copy; (3) web still emits no `league_selected` (mobile sends it with `platform`) — a one-line add if the funnel needs the far side.

## 2026-09-03 — After the #413 ship: the checklist that closes Q-037, then the G-8 avoid gap D-175 still has, then the impression gap

**Why now:** #413 (D-176) is merged; every fielded build gets the server half on deploy, the alert copy rides v1.16.15. In order: (1) the **7-step #413 TestFlight checklist** — **TF-3 closes [Q-037](OPEN_QUESTIONS.md)** (Sleeper's field-1 semantics on an acquired pick; a failure is a one-line encoder flip). (2) **G-8 — the gap pass re-earns #360 avoid on receive-side equalizers on v3/v2** (`_gap_extra_ok` in `close_value_gap`'s v3/v2 callers never calls `avoid_ok`; consensus is filtered at pool construction; arm C has no #360 concept at all, organic path included). Found by this session's superseded #414 build (`docs/feedback/items/414-lopsided-one-for-one/`, test design `test_v3_gap_pass_never_uses_an_avoided_position_as_equalizer`); with D-175 live at 750/0.12/1 the pass fires far more often, so the gap is more reachable than before — dark only because `trade.avoid_positions` is false. One line per arm + the port of that test. (3) **Streamed-then-trimmed cards carry no impression** — the exact #414 swipe row had `impression_id: 'none'` (rendered from a streaming snapshot ~9 s before the final publish, then trimmed by the mutation stack); size with `SELECT count(*) FROM user_events WHERE event_type='match_swiped' AND props->>'impression_id'='none'` vs total; client-side fix on `status === 'complete'` (PRD Appendix A in the 414 folder). Also queued: `bakeoff_runner.py:247` interleave fallback inverted vs the seed; pin the mobile "never renders `picks[]` / never reads `detail`" rule with a body regex in `check-send-button-platform.js`.

## 2026-09-02 — Web parity SHIPPED and live; the only remaining work needs an App Store/TestFlight URL

**Why now:** shipped 2026-09-02 (PR #263 → `main` `1eb520bd`, live on Render, verified on the
live site). Phases 0-2 + P2-3 are done and the posture question is closed
([D-173](DECISIONS.md), B/Companion). What is left is **not engineering**:

1. **Supply a TestFlight or App Store URL.** The landing now has a feature section but **no
   app CTA**, because no such link exists anywhere in this repo. Waiver **W6** in
   [scope.md](../docs/plans/web-parity/scope.md) §6; the CTA's home in `web/index.html` is
   marked with a comment. Given TestFlight-only distribution, this is the single highest-value
   thing the site is missing — it is the whole point of P2-3, and it is one URL away.
2. **Current screenshots (W7).** `web/` has no image assets; `screens/` is frozen at
   2026-08-11, weeks behind the shipping build. D-056 left screen capture without a producer
   and that gap is now visible on the marketing surface.
3. **Rewrite the positioning copy** if the shipped draft is not the voice you want — it is
   honest and specific, but it is not final, and it is editable in place.
4. **D2 / D3** remain open, gating Phase 3 (which stops at 3a). D3 (bundle + minify) is the
   biggest perf lever left: 266 KB unminified `app.js` + 133 KB CSS at `no-cache`.
5. **Phase 4** is specced, unstarted. P4-1 needs a verified Search Console property for the
   prod domain — if none exists, creating it is a same-day task and data only accrues from then.

**Analytics seam:** web `app_opened` goes zero → non-zero at this deploy, and the `source`
column for web was wrong until it ([G-068](GOTCHAS.md)). Do not trend per-client splits across
2026-09-02.

## 2026-08-31 — Finder gap analysis: P0 likes-you tag on the merged landing, then the P1 batch

**P0 RESOLVED-BY-DESIGN 2026-08-31 ([D-171](DECISIONS.md), v1.16.14):** the operator's finder-results-push rulings made `TradeCard` the results surface again (Find a Trade pushes the classic deck; `calc.canvas_results` off), so the "They're interested" pill, top-pinning, `trade_card_viewed` (P1 item 3 / C4) and the end-of-deck tally render on the main flow with no re-homing work — C1/C4/C10 close together. The remaining P1 items (undo on Clear, canvas swap suggestions) stand.

**Why now:** [D-170](DECISIONS.md) removed the ✓'s validation gate so every like records and `calcq_` likes bypass the fairness/preference gates at injection — but the ruling ("any liked trade should surface with a tag") is only complete if the tag actually renders. **P0 — verify/fix:** with `calc.canvas_results` live the merged landing renders results in the canvas (`InLeagueCalculator`), not `TradeCard` — and the "They're interested" pill + likes-you top-pinning live in `TradeCard`. Trace `_inject_likes_you_cards_impl` output through the browse presentation; if the tag is dropped, add the liked-by-owner treatment to the browse tile. **Then the P1 batch** from [docs/reviews/2026-08-31-find-a-trade-gap-analysis.md](../docs/reviews/2026-08-31-find-a-trade-gap-analysis.md): undo on the merged Clear (destructive today, audit D7 pattern), per-asset swap suggestions on canvas rows, and a `trade_card_viewed` equivalent for browse tiles (the session-definition event never fires on the merged landing). P2/P3 rows stay in the doc, not here.

## 2026-08-30b — Second feedback batch (#409/#410/#411/#412): checklist + the G-063 sweep

**Why now:** #409 was a **100% production failure of the ✓ queue control since 2026-08-22** — shipped as v1.16.13. Two things are owed:

1. **Operator: the 14-step checklist** (`docs/feedback/items/410-found-trade-decline-position/testflight-checklist.md`). **Step 9** proves #409 (a ✓ actually queues — no other runtime evidence exists that the feature works at all). **Step 11b is a ruling request:** the #411 tag move squeezes team · age off top-tier rows (QA-B F-1, ~1.9pt residual); if that costs more than the name truncation it cured, reverting is chip-back-to-line-1 or a wrapping meta line.
2. **Sweep the rest of the G-063 defect class** — the caller-exclusion convention's 4th bite left three known siblings, each with the diagnosis already written in `docs/feedback/items/409-like-not-league-member/qa-2026-08-30.md`: `GET /api/trades/standing-offers` (`stale` permanently false, so an offer whose player was traded away still reads Active); the match-accept push showing a raw `acct_` id instead of a display name; and the **co-owner mirror gap** (a co-owner's queued package returns `queued: true` but is silently dropped by the injector, because the decision row is keyed on the account id while the opponent's members list carries the roster's primary `owner_id`). Also queued: PRD §6.6 F-2 (with `calc.merged_layout` OFF but `inline_home`/`canvas_results` ON, the stacked ghost `Clear trade` still corrupts the edit map **and** that state has no decline control), and wiring `test:mascot-ram` into `mobile/package.json`.

## 2026-08-30 — Feedback batch #407/#406 SHIPPED; run the two checklists, then two small follow-ups

**Why now:** both shipped in PR #250 → `main` @ `287aed09`, EAS build **140 / v1.16.12** auto-submitting (HANDOFF same date). **Operator: run the two TestFlight checklists on build 140** — #407 mini-PRD 6 steps, #406 PRD §E-4 8 steps — the only runtime evidence either item gets, and neither has been seen on a device. Then two small follow-ups: (1) wire `test:mascot-ram` into mobile/package.json — `tests/check-mascot-ram.js` has NEVER had an npm script, so it gates nothing (QA-A find, pre-existing since #186); (2) QA-B B-1: the merged host's canvas key remounts mid-search after a scoped→Anyone transition, wiping a hand-built give side when the sweep returns zero ideas — documented + E-4 step 8 probes it; fix is a host-key change, own small item.

## 2026-08-29 — Age-pref multiplier live: re-measure dispositions in ~2 weeks

**Why now:** D-167 shipped the age-preference consensus multiplier (u23 up/capped, 30+ down) off the [2026-08-29 disposition review](../docs/business/analytics/2026-08-29-trade-disposition-review.md). The claim it must earn: `value_giving` declines shrink and give-u23 / receive-30plus shapes stop dominating passes — without like-rate collapse from lost supply. Re-run the review's per-arm query set (windowed to post-ship serves only) once ~2 weeks of serve data accumulate; tune `age_pref_mult_*` / `age_pref_boost_cap` via `PUT /api/admin/config/<key>` from what it shows. Also verify post-deploy that the three knobs seeded into prod `model_config` (INSERT OR IGNORE runs at boot).

## 2026-08-24 — Quick Set `via` gap PR: operator confirm + merge, then the TestFlight check

1. ~~Operator: confirm + merge~~ **MERGED 2026-08-25** (PR #196, operator-confirmed) — [D-162](DECISIONS.md), [scope](../docs/plans/quickset-analytics-via/scope.md), [addendum](../docs/business/analytics/2026-08-24-quickset-via-gap.md). One mobile emitter change lighting up three dark server reads (`quickset_completed`, `tier_save.via`, point-of-use `ranking_method='quickset'`) + the semantics correction (per tagged commit, never per completed position).
2. **Now runnable — v1.16.6 / EAS build 132** (submitted 2026-08-25, the first binary that sends the tag): run the **TestFlight checklist** in [scope §3](../docs/plans/quickset-analytics-via/scope.md) and log in TEST_LEDGER. Expect `quickset_completed` + `tier_save.props.via="quickset"` for a real walk, and `via:"tiers"` with NO `quickset_completed` for a plain Tiers save. Seam: every prior row is structurally `'tiers'` — don't trend `rank_quickset` / `tier_save.via` splits across this release.

## 2026-08-23 — Onboarding × calc tour merge: operator decisions, then Wave A

1. **Operator: remaining [plan §4](../docs/plans/onboarding-tour-merge/plan.md) decisions** —
   1 and 6 are DECIDED ([D-158](DECISIONS.md) merged page, [D-157](DECISIONS.md) Clear button);
   still open: bridge-vs-full-spine (§4.2), auto-dispatch cost (§4.3), `growth.invite_join_link`
   (§4.4), multi-platform-landing timing (§4.5). D-158's two assumptions are CONFIRMED
   (2026-08-24). *Why now: Wave A and Wave B0 are both fully specified — each is one operator go
   from build.*
2. ~~Wave A~~ / ~~Wave B0~~ **SHIPPED 2026-08-24** (PRs #197/#199, EAS 1.16.4 build 130; B0
   dark behind `calc.inline_home`). Next build: **Wave B, the tour merge** — required BEFORE the
   flag lights (tour is off under it), and it must re-thread the park signals + outlook opener
   through the inline mount. Checklists H + I1 owed on 130 — also runnable on **132** (2026-08-25), which is the newer build testers will have.

## 2026-08-22 — Full sweep: merge the review PR, then the build, then the operator flips

1. **Rebase + PR `claude/trade-model-restrictiveness-7f3975`** (docs only; owns G-058 / Q-030 that the build cites). Then **PR `claude/full-sweep-0822-a1c3`** — CI green, `FTF_SKIP_SIM_GATE=1`. Merging lights nothing.
2. **Operator: run the [TestFlight checklist](../docs/plans/full-sweep/scope.md)** (§3, six steps, server-side flag) and log the numbers in TEST_LEDGER — that is what graduates `trade.full_sweep`.
3. **Knockout programme — R5/R1/R2/shape SHIPPED 2026-08-24 (D-159). `consensus_fit_weight` LIVE 2026-09-02 (D-172). `reason_below_market_frac` LIVE 0.15 and sweetener band + best-effort LIVE 750/0.12/1, 2026-09-02 (D-174/D-175).** Remaining, in order: (a) prod verification of D-172/D-174/D-175 per HANDOFF; (b) fix G-066 then read arm D's basis-split like/match rate — the "partner wins on value" question; (c) consensus-generator `seen` discard parity + decide reason-line coverage for injected cards; (d) divergence pool-fit at N≤2 with the junk-stuffing fix (prototype @ `60aa4572`); (e) `need_fit_score` shape fix (identically 0.5 on same-position swaps; one-sided saturation) before any weight change; (f) `tier_up` value floor ≈1490 + sink unranked below waivers (#363). Dropped: `need_gate_upgrade_margin` (measured inert). Audit `waiver_slot_cost` = 425 alongside (d).

## 2026-08-22 — negmem: BUILT dark; rollout is two operator flips

v1 is complete on `claude/vigilant-spence-8583f5` and lit nowhere ([D-147](DECISIONS.md),
[ADR-015](../docs/adr/adr-015-negmem-soft-prior-not-fourth-filter.md), CHANGELOG same date).
*Why now:* the remaining work is operator actions and a measurement window, not engineering.

1. **Merge the branch** when the operator wants it on main. Merging lights nothing — the
   ON-condition is flag **∧** allowlist, and both ship off/empty.
2. **Rollout, per [PRD](../docs/plans/negative-results-memory/PRD.md) §8.2 — at a bake-off
   ROUND BOUNDARY** (GR3; mid-round censors the window): add the operator's league to
   `config/negmem_leagues.json` → flip `trade.negmem` → ≥4-week arm-attributed read.
3. **The [TestFlight checklist](../docs/plans/negative-results-memory/testflight-checklist.md)
   is UNRUN** — the only runtime evidence this feature gets under D-056. Step 0 (the
   before-readout) has to happen *before* the flip or the baseline is gone.
4. **P2 gates, none of them started:** the RFPS baseline freeze + frozen-cohort artifact
   (`rfps-baseline-<date>.json`) must be committed at pre-registration, before the window
   opens; layer-2 tendency modeling stays behind the data-volume gate; and any future
   *persistence* of per-person profiles — which ruling D3(a) permits — carries its own scope
   block with the `delete_user_data` partner-keyed deletion path as a named requirement.
## 2026-08-21 — Receipts: the P0 prod read, then grade dark, then the screen

Built dark on `feat/receipts` (see CHANGELOG + TEST_LEDGER same date). Nothing is pushed.
*Why now:* the grading clock only starts once the flag is on, and every week dark is cohort
lost — the 56d window cannot mature before ~Oct 11 given the 2026-08-16 telemetry start.

1. **P0 prod counts** ([LLD §8](../docs/plans/receipts/LLD.md), read-only via
   `backend/tools/prod_analytics.py`): gradeable impressions + per-league histogram,
   pick-involvement share, snapshot gap rate since 2026-07-26, per-user×league counts. This is
   the A-1 gate; the local dev DB has zero impressions, so nothing about cohort size is known
   yet.
2. **Merge + flip `receipts.grading`**, then drain with `scripts/receipts_backfill.py`. The
   grader is inert until this happens.
3. **A-2 operator checkpoint** on `GET /api/admin/receipts/metrics` — the first real numbers.
   Pre-committed: a bad number changes **copy**, never the cohort, window or metric.
4. **TestFlight pass** ([testflight-checklist.md](../docs/plans/receipts/testflight-checklist.md),
   12 steps) — the only runtime evidence this feature gets — then flip `receipts.screen`.
5. **Three-way taxonomy reconciliation** still open (PLAN §7 Q-6): confirm sibling prefix
   claims with negmem + breaker now that `docs/plans/shared/trade-shape-taxonomy.md` v1.1.1 is
   on `main`.

## 2026-08-20 — Fit-challenger: operator decisions, then the W1 re-light

Built dark on `claude/trade-suggestions-review-69c9eb` (see HANDOFF + CHANGELOG same date).
*Why now:* the whole serving program is gated on operator calls, not engineering.

1. **Operator: work the [PRD-build decision register](../docs/plans/fit-challenger/PRD-build.md)** —
   9 items; K1 2-2/3-3 reading, `trade.outlook_direction` flip, R-8 rostering, ms bar are the
   live ones.
2. **Prod replay-board dry run** (league `1312140920132497408`, read-only) + baseline readout
   snapshot before any serving flip.
3. **W1 re-light** per [PLAN-v2 §5](../docs/plans/fit-challenger/PLAN-v2.md): screen round
   B+D+C, `bakeoff_group_size=0`, daily deck tripwires (investigate <22, revert <18 ×2 days).
4. Tester onboarding per [tester-protocol.md](../docs/plans/trade-engine-accuracy/tester-protocol.md)
   — boards ≥100 votes, declared outlooks; program goal ≥2 leagues with 3+ boards (gen_v2's
   re-entry condition).

*(Cap note: added while the 7-item cap is already blown — this is the current operative work;
the 2026-08-08/08-11 sections remain first in line to drop.)*
## 2026-08-20 — Team Review is shipped; what is owed is RUNTIME evidence, not code

All thirteen reports (#364–#376) are closed in code on `main` `25cc699`, builds 124/125.
*Why now:* four TestFlight checklists are unrun and one lit flag moves every deck.

1. **Operator: run the four checklists.** `364-team-review-fixes` (13 steps — **step 8**, the sell
   list holds players you are LOW on, is the whole of #367), plus `366-tier-ladder`,
   `369-plan-beat`, `372-window-composite`. Under [D-056](DECISIONS.md) this is the only runtime
   evidence any of it gets, and **#372 is in no build at all**.
2. **Watch `trade.position_tiers`.** Lit by operator call; it moves `position_needs`/`position_surplus`
   and therefore every deck, on evidence a green suite provably cannot supply. First suspect if deck
   composition looks off. Rollback: `false` + `POST /api/feature-flags/reload`.
3. **Run `scripts/deck_eval.py` on real leagues** — the evidence `position_tiers` was lit without,
   and the graduation criterion for `trade.outlook_composite` too.
4. **Decide the three dark flags** after the checklists: `trade.outlook_net_firsts`,
   `trades.window_from_odds`, `trade.outlook_composite`.
5. **Fix the test suite's blind spots.** Five dead tests surfaced today and every engine fixture is
   smaller than `_POS_TIER_MIN_POOL`, so the suite cannot see tier changes at all. A realistically
   sized shared fixture is worth more than the next feature.
6. **Still open, not from this batch:** #370 (repeat liked trades — needs a repro against
   `deck_impressions`, device vs account) and #367's consensus-vs-league toggle
   (`364-team-review-fixes/plan-remaining.md` §4).

---

## 2026-08-20 — Team Review defect batch: TestFlight pass, merge, then the four planned reports

Built and unmerged on **`claude/team-outlook-experience-27a7a1`** ([D-100](DECISIONS.md), [D-101](DECISIONS.md),
[scope](../docs/feedback/items/364-team-review-fixes/scope.md)). *Why now:* #367 is a live user-facing
defect on two surfaces — the app was telling users to sell the players the market **won't** pay for,
and offering their best buys under "Skip these."

1. **Operator: run the 13-step TestFlight checklist**
   ([checklist](../docs/feedback/items/364-team-review-fixes/testflight-checklist.md)). Only runtime
   evidence available under [D-056](DECISIONS.md). **Step 8** — the sell list holds players you are
   *lower* on than the league — is the whole change. Step 13 covers Trends, which moved with it.
2. ~~**Push + merge.**~~ **DONE 2026-08-20** — PR #152 merged `bc43b6f`, Render live on it, EAS build 124
   submitted to TestFlight. The payload half is serving now; the corrected copy needs build 124 to land.
3. **Know the rollback before you need it:** `trades.team_review` → `false` and `outlook.odds` → `false`
   are deploy-free, but **neither reverts #367** — `compute_consensus_gap` is ungated and shared, so
   that one is a code revert.
4. **Then the four planned reports**, in the order argued in
   [plan-remaining.md](../docs/feedback/items/364-team-review-fixes/plan-remaining.md): the #367
   consensus-vs-league toggle (smallest, finishes a half-shipped item) → **#370** repro (a live
   complaint, different surface) → **#365** net-firsts signal (needs two decisions first; it is a
   bright-line *engine* change) → **#366** re-tier, with Handcuff split out and gated on whether FTF
   ingests an NFL depth chart → #369 → #371 (decide alongside #365, not before it).

---
## 2026-08-19 — #360/#361 + #362 built and green; blocked on two operator calls

Built and unmerged on **`feat/jon-360-362`** (base `2a492b6`; backend `f488616`, mobile
`705ab2c`). Full pipeline: dual planning agents → contract docs → one backend agent → one
mobile agent as sole owner of `TradesScreen.tsx`. Evidence:
[TEST_LEDGER 2026-08-26](TEST_LEDGER.md) · [D-166](DECISIONS.md). Rebuilt on current
`origin/main` (`867c3baa`) 2026-08-26; all gates re-run green on the merged tree.

1. **~~Answer Q-032 / Q-033~~ — RESOLVED 2026-08-19.** *(Q-033 reversed 2026-11-12: the one-tap confirm now saves the outlook only, [D-256](DECISIONS.md).)* Operator ruled: **ship dark**
   (`trade.avoid_positions` `false`) and **keep the inherited behavior** (the one-tap outlook
   confirm goes on clearing all three position lists). Both features now merge with **nothing
   user-visible changing** — schema, routes and client code land inert behind two dark flags.

2. **Run both TestFlight checklists** on the next build, then light `trade.avoid_positions`.
   They are the only runtime evidence under [D-056](DECISIONS.md) and **both are unrun**. BOTH
   flags are now dark, so each checklist needs its flag lit on the test device first or it
   proves nothing. Lighting either one is a **four-file** flip — the key plus the three
   fixtures that mirror it ([G-062](GOTCHAS.md)) — and is deploy-free.
3. **[Q-031](OPEN_QUESTIONS.md) — the sleeper.** `trade_gen_v2` honors **no** positional
   preferences, so Chasing and Shopping are *already* broken there. Masked only because
   `bakeoff_serve_interleaved = 0.0` — a `model_config` knob, not a flag. One edit from a
   silent regression with nothing to audit.

## 2026-08-19 — likes-you gates: TestFlight pass, merge, then watch the volume

Built and unmerged on **`fix/likes-you-quality-gates`** ([D-096](DECISIONS.md),
[scope](../docs/plans/likes-you-quality-gates/scope.md)). *Why now:* it is a live user-facing defect —
115 of 198 served likes-you cards show the user paying, at deck position 1–3, measured in prod.

1. **Operator: run the 10-step TestFlight checklist + the 2-step rollback rehearsal**
   ([checklist](../docs/plans/likes-you-quality-gates/testflight-checklist.md)). Only runtime evidence
   available under [D-056](DECISIONS.md). Step 2 — *no LIKES YOU card's value bar tilts against you* —
   is the whole change.
2. **Push + merge**, then confirm the deploy. Nothing is pushed.
3. **Watch the surface volume for a week** on `deck_impressions.features_json` (`likes_you: true`):
   user-pays share must read **0**, and the count of likes-you impressions should fall to roughly 40%
   of its prior level, not to zero. If it does hit zero for real users, the lever is
   `likes_you_min_user_gain`, **not** the gate level — level 1 and level 2 scored identically on the
   measured population, so the floor is what bites, not R1.

---

## 2026-08-19 — Settings IA follow-ups (branch `feat/settings-ia-hub`)

Built and unmerged; `account.settings_hub` default OFF (see [`CHANGELOG.md`](CHANGELOG.md) 2026-08-19,
[D-079](DECISIONS.md)). In order:

1. **Fix the 5 red backend tests on `origin/main`.** *(unowned; blocks EVERY branch, not just this one)*
   CLAUDE.md's pre-ship gate requires green CI. `test_seed_ui_test_db.py::test_release_flags_mirror_features_json`
   (`trade.bakeoff` fixture drift from `ecdbcb3`), three in `test_suggestion_telemetry.py`, one in
   `test_trade_decision_idempotency.py` (re-posted swipe expects Elo 1502.0, gets 1500.0). Reproduce on a
   clean checkout before assuming they are environmental.
2. **Operator: run the plan §9 TestFlight checklist** *(next EAS build, `account.settings_hub` on for your
   device)* — [`../docs/plans/settings-ia-hub/plan.md`](../docs/plans/settings-ia-hub/plan.md) §9, 10 items.
   It is the **only** runtime evidence this change can get under [D-056](DECISIONS.md), and graduating the
   flag hangs on it. Item 1 (push-from-right, swipe-down no longer dismisses) is the one to look at hardest —
   that behaviour changed in **both** flag states and cannot be rolled back by the flag.
3. **Phase 4** *(after item 2 passes)* — graduate `account.settings_hub` to default true, delete the flat
   `SettingsScreen` branch (and with it the `prefsQuery.isLoading` full-screen gate still live at
   `SettingsScreen.tsx:745`), retire `account.settings_v2` and its long-dead legacy branch. Also settles the
   two doc updates still owed from the scope block: `living-memory/LLD.md` and `mobile/src/screens/CLAUDE.md`.

---

## 2026-08-19 — ESPN pick-assignment horizon becomes a user setting (backlog)

**Operator ruling, 2026-08-19** (closing [Q-022](OPEN_QUESTIONS.md)): *"The user should be able to
decide how many future draft pick years to set in the espn assignment. Not critical for now, backlog
item."* Neither answer the question offered — not Sleeper's derived rolling three, not the recorded
`current + 3` — the span is a **league setting the assigning member owns**, which fits rows that are
already `source='user'`.

- **One commit, three parts, or it breaks:** a per-league setting (default 4 classes so no existing
  league moves) → `database.seed_pick_grid` reading it instead of `_ASSIGNMENT_SEASONS_AHEAD`
  (`backend/server.py:12202`) → the assignment progress denominator (`backend/server.py:12447`)
  deriving from the same value. Split them and every league's progress reads wrong.
- **Do NOT point this at `draft_status.pick_horizon`.** That one is derived from platform truth;
  this one is a user declaration. They are deliberately separate — see Q-022.
- **Not blocking:** zero exposure today, no ESPN rows in `draft_picks` in prod.
- Added while the cap below was already blown; it is operator-directed and current, so it is logged
  rather than dropped — but it makes the paydown one item more overdue.

## 2026-08-19 — Slot-driven pick pricing (operator-ruled, queued behind D-090)

**Operator ruling** closing the direction half of [Q-023](OPEN_QUESTIONS.md): *"Slot should drive price
but we can push this live first and then solve for that."* Slot labels (D-090) ship now; pricing follows
as its own change.

- **Bright line — this is not a follow-up commit.** It moves 48 of 48 current-year pick values and 38 of
  48 tier badges on the operator's league, and tier colour is a five-client invariant. Own scope block,
  own evidence, own TestFlight pass.
- **Ship labels first on purpose:** so a wrong-looking value can be attributed to pricing rather than to
  labelling.
- **Decide before building (see Q-023):** all picks or only under the opt-in `trade.slot_pricing`
  mode · unknown-order leagues fall back to the Mid rung or are excluded · does the TIER band follow the
  slot, or only the trade value.
- Future seasons keep the Mid rung regardless — their order is genuinely unknowable.

## Queue cap status — the 7-item cap is blown; proposed drops

*(Noted 2026-08-19 rather than silently overflowing, per the hygiene rules below.)* This file carries
**14 dated sections and ~45 active items** against a stated cap of **7 items / 1.5KB**. The section above
was added anyway because it is current work, but the drift is real and nobody has been paying it down.

Proposed drops, in order of least controversy — someone with the context should confirm before deleting:

1. **Completed items still sitting here as checkmarks**, which the hygiene rules explicitly forbid:
   2026-08-18b item 3 (struck through, shipped in `e8ae476`) and 2026-08-15 guide-v2 item 4 (marked
   "DONE in this build"). Move the outcome to `CHANGELOG.md` and delete the lines.
2. **`2026-08-08 — Priority Queue`** and **`2026-08-11 — P0 remediation status + deferrals`** — the two
   oldest sections. Their resolved parts belong in `CHANGELOG.md`; anything genuinely still open should be
   restated as one item in a current section rather than kept as a status page.
3. **`2026-08-15 — Compressed-board engine fixes SHIPPED (PR #122)`** — shipped; what remains is a watch
   item ("eyeball the rescued cards"), which is one line, not a section.

---

## 2026-08-18b — Follow-on batch status (3/4/5 built; 6/7 resolved)

On `feat/sweep-followups-2026-08-18`, **not shipped**. Items 3, 4, 5 built; 6 and 7 researched and
fixed. What remains:

1. **Operator: ship decision for the follow-on branch** — full gates green (pytest 3191, tsc clean, 56 suites). Needs a merge + a TestFlight build for the client half.
2. **Operator: does `swipe_guard_blocked` count toward DAU/WAU?** It was deliberately left out of `NON_INTENT_EVENTS` (D-071). Reasoning is pinned by a test; one line to reverse if you disagree.
3. ~~**`/api/trades/generate` ignores `force_fresh` for in-flight jobs**~~ — **DONE**, shipped by the "Matchmaking model research agents" session in `e8ae476` (Phase 0 batch, on `main`). The obvious gate was not enough: there is **no cancellation mechanism in the job registry**, so gating the in-flight share on `force` alone orphans the running worker, which keeps going and still calls `_log_deck_signal_impressions` — impression rows for a deck no user is ever served, corrupting the corpus the three-model bake-off depends on. Shipped fix adds a supersede marker: the superseded worker finishes silently, publishing no snapshots and logging no impressions. Knob `force_supersedes_running` (default 1.0, kill 0.0).
4. **`/api/trade/evaluate`'s eveners hand-set `is_pick`** rather than deriving it from `trade_service.is_pick_asset`. Contract is correct today; rebinding it gives one derivation. Small.
5. **The web client still has B3's picks bug** (`web/index.html:635`, `web/js/app.js:3156/3184/3219`) — carried over, still open, now further diverged from mobile since mobile also gained the `is_pick` migration.
6. **Class-(b) re-fronting is untested** — a card can be re-fronted by the `sortedDeck` re-sort with neither `setDeckIdx` nor `setDeck([])`, so no current test can see it. `rerankRemaining` guards positions `≤ curIdx + 1`; the memo does not.
7. **Ledger hygiene: `D-039` is a duplicate on `main`** — "Tier-Board Share Routes…" and "ESPN Trade-Write…" share the ID. **Pre-existing**, not from this batch (the fresh `D-068` collision was fixed here by renumbering the later entry to `D-074`). Left alone deliberately: it is old enough that references may exist in shipped docs, so renumbering needs a reference sweep first. **Third collision in three days** — the grep-then-write rule can't see an unpushed sibling session, which is the actual root cause and worth solving properly (a reserved-range convention, or an ID lint in CI).
8. **Item 5's residuals, both accepted (D-073):** (a) the replay guard is read-then-write in one transaction, not a distributed lock — two simultaneous requests on separate workers could still both write; all 40 observed prod duplicates were sequential. (b) `record_trade_signal` is deliberately ungated, so a replay doubles the **in-memory** signal for the life of that session (~2 Elo points on the affected pair at `trade_k_pass = 4.0`). The persisted rows are correct, so it heals at the next `session_init`; pinned by a test so it stays a decision rather than drifting into a leak.

---

## 2026-08-18 — Bug-sweep follow-ons (B1–B5)

Five operator-reported bugs shipped (CHANGELOG 2026-08-18, D-068/069/070). What the sweep
deliberately did **not** do:

1. **Operator: on-device QA of the five fixes** *(next TestFlight build)* — the checklist is in `TEST_LEDGER.md` under this date. B1's scroll tracking and B2's chip placement have **no** automated behavioral coverage on device; both rest on structural tests plus review.
2. **The web client has B3's picks bug too** *(unfixed, now diverged from mobile)* — `web/index.html:635` renders a chip labeled "Picks"; `web/js/app.js:3156/3184/3219` filter roster-scoped pools that hold zero pick assets, so the tab is permanently empty with no empty state.
3. **`swipe_guard_blocked` analytics event** *(needs a taxonomy row)* — the B4 stall was invisible in every telemetry stream: a user could tap ✕ fifty times and produce zero events. Deferred because a new event crosses the CLAUDE.md bright line, not because it isn't worth having.
4. **`/api/trade/values` should emit `is_pick: true`** — five clients currently re-derive pick identity from the `team == "PICK"` magic string. Would have prevented both B3 and #222.
5. **Upsert or unique-constrain `trade_decisions`** *(G-049)* — `save_trade_decision` is a plain INSERT, so a duplicate pass double-counts `trade_k_pass`. D-068 narrowly widened the path to it.
6. **B1: layout-driven target movement is still unhandled** — a banner mounting shifts a spotlight target with **no scroll event**, reproducing the same stale-frame symptom. The pub/sub is named "targets moved" precisely so an `onLayout` notify can close this.
7. **Possible seventh guard-clear site** at `TradesScreen.tsx:3138` (Quick-Set regen) — safe today only because regenerated cards carry fresh uuids, which contradicts the comment at two sibling reset sites.

---

## 2026-08-15 — Guided Onboarding v2 built dark; graduation + Phase 2 queued

Phase 0+1 merged dark behind `onboarding.guide_v2: false` (see CHANGELOG + `docs/plans/guided-onboarding-v2/`).

1. **Operator: TestFlight checklist for guide-v2** *(next EAS build, flag on for your device)* — [`../docs/plans/guided-onboarding-v2/testflight-checklist.md`](../docs/plans/guided-onboarding-v2/testflight-checklist.md); graduation to default-true hangs on it.
2. **Phase 2 build after graduation:** N6.2 awaiting-send spotlight, N3 mutual-match walkthrough, N5/N7 spotlights, `trades.send-control.guide` per-instance registration, MFL/ESPN send-attempt events (retirement fails closed on those platforms until then).
3. **When `feat/premium-import-v1` merges:** N8's Upload arm becomes the premium chooser automatically; flip nothing, but re-run checklist walk A-4.
4. Item 4 below (s5.1 "1 new trades" copy nit) — **DONE in this build** (plural fix shipped in the script pass); drop it at next hygiene pass.

## 2026-08-15 — Open-access Phase A SHIPPED; B/C queued

Operator ratified **O-1…O-9** of [`../docs/business/product/2026-08-14-open-access-onboarding.md`](../docs/business/product/2026-08-14-open-access-onboarding.md); Phase A merged to `main` 2026-08-15 (PRs #131 → #132 → #129, tip `0d8d7bb`). Maestro retired entirely (D-056).

1. **Operator: TestFlight pass on the flipped first-run** *(next EAS build)* — the 5-step `s5.1` check in [`../docs/plans/open-access-phase-a-gates.md`](../docs/plans/open-access-phase-a-gates.md) § Manual TestFlight check; note an all-skip walk may honestly celebrate small N (engine stochasticity, see TEST_LEDGER).
2. **Operator: retire `onboarding_v2_rollout`** post-deploy — runbook § Retiring the onboarding experiment overlay (discover → snapshot → stop → decide → verify).
3. **Phase B build** (grading lane, new Elo inputs, `member_rankings` publish gate; coordinates the counterparty-basis clause G10 already appended to [`../docs/plans/audit-p1-remediation/PRD-p1-9.md`](../docs/plans/audit-p1-remediation/PRD-p1-9.md) §11) → eng-backend per plan §11. **Phase C** (platform door) after the notification batch.
4. Copy nit: `analystScript.ts` `s5_1` reads "1 new trades" at N=1 — newly reachable, one-line fix, fold into any mobile batch.

## 2026-08-15 — Compressed-board engine fixes SHIPPED (PR #122)

Shipped via [PR #122](https://github.com/mattmurf77/fantasy-trade-finder/pull/122)
(`main` @ `19d4174`), both flags live, deploy and post-deploy deck read verified
(see [`HANDOFF.md`](HANDOFF.md), [D-052](DECISIONS.md)). What's left is watching it.

1. **Eyeball the rescued cards in the app.** *(S — the real open item)* The zero-card cliff is gone in production and counts are verified, but **nobody has looked at a single rescued card**. MangoPatti and Bcork now show `basis:"consensus"` fair-value ideas; gdubs10 shows divergence cards. If any look silly, the kill switch is one `false` in `config/features.json`.
2. **Re-run the field probe on a second league.** *(S)* Every field number is from FFV3. The no-regression claim for healthy boards rests on a unit fixture, not on data from a league that isn't the one the bug was found in.
3. **[Q-017](OPEN_QUESTIONS.md) — quantile-matching the prune.** *(M, only if #1 says the consensus fallback isn't good enough)* A single scale factor can't undo a nonlinear compression, which is why MangoPatti and Bcork get consensus rather than divergence cards. Don't build it on speculation.

---

## 2026-08-15 — Co-owned roster follow-on

Co-owner support shipped ([ADR-012](../docs/adr/adr-012-co-owned-roster-identity.md)); one deliberate gap was left behind it.

1. **A co-owned team's board and outlook are invisible to its leaguemates.** *(S–M, product call first)* Two tables are keyed `(league_id, ACCOUNT user_id)` while leaguemates read them by the roster's `owner_id`: `member_rankings` (the team's board) and `league_preferences` (its declared outlook, read at [`server.py`](../backend/server.py) `load_league_preference(user_id=m.user_id, …)` under `trade_outlook_infer`). So a co-managed team reads as "no rankings, no declared outlook" to everyone else unless the **primary** owner uses FTF — its suggestions stay pure-consensus and its outlook falls back to roster-shape inference.
   Re-keying to the league identity is the obvious fix and is **wrong as stated for `member_rankings`**: the same table feeds cross-league Trends aggregation (`load_member_rankings(..., exclude_user_id="")`), so one person's board would be attributed to another person's Sleeper id in community data. `league_preferences` is a softer call but the same question. Decide whether a **team** board/outlook and an **account** board/outlook are the same object before any code moves. Today's behaviour is honest degradation, not corruption — which is why it shipped this way ([ADR-012](../docs/adr/adr-012-co-owned-roster-identity.md)).

## 2026-08-14 — Year-in-Review capture follow-ons

P0 capture is built on `feat/roster-history` (see [`HANDOFF.md`](HANDOFF.md)). In order:

1. **Gate 0 — the scheduler oracle.** *(operator, ½ day)* Run the `player_value_history` density query (plans README) against prod. It changes cron-migration urgency, never the capture design. Then, **one week post-ship**, the `source`-column liveness read (runbook § roster-snapshot monitoring) + its retirement rule.
2. **P1 — backfill audit + C3 hardening.** What did P0 miss before it landed? Sleeper transaction-log replay is the salvage tool (plan §2.3, a salvage not a plan). C5's cadence backstop is already covered by `league_board_history`.
3. **P2 — end-of-season fetchers (F1–F8).** Verify ESPN/MFL transaction-log retention BEFORE the recap design leans on it; degrade trade P&L to Sleeper-only rather than blocking the recap.
4. **P3 — recap compute + UI + the nine analytics events**, taxonomy addendum registered before any emitter, `wrapped_viewed` finally fires. Monetization call (free vs premium hook) is owed **before** P3 starts.

## 2026-08-16 — Matchmaking engine follow-ons

Phase 1 shipped dark 2026-08-16 (see [`HANDOFF.md`](HANDOFF.md) top entry). In order:

1. **Light `suggestion.telemetry`** *(S; it only collects — the learning loop is logging-gated and retroactively impossible)* then watch the ghost/organic ratio route for a week.
2. **Light `trade_gen.v2`** once telemetry accumulates accept/response stats for the EB prior; verify fixture-league behavior against prod boards first (its lighting checklist also owes the R2 pos-net port — [D-062](DECISIONS.md)).
3. **Mobile pyramid UI** from `mockups/trade-suggestion-redesign/` *(M-L; full gates — real Maestro flows, no waiver)*.

## 2026-08-16 — Presentment-rules follow-ons (G6, [D-062](DECISIONS.md))

1. **Prod-state deck-eval replay** *(S; operator-run — the build agent's environment was blocked from the prod DB)*: flag-OFF then flag-ON over the 9 corpus leagues with prod `DATABASE_URL`, `scripts/deck_eval.py` (now emits `presentment_audit` + `presentment_kills`) — confirms the R1/R2 bands on divergence decks and R4 on real like history (prd §2 bands; band miss = stop-and-report, prd's round-1 N8). *(2026-10-27: `deck_eval.py` no longer reads a DB or emits `presentment_audit`. It now runs the live first-deck path on a scratch SQLite with prod config passed as `--overrides` (MOD-M1), and refuses any other database, so this replay needs its own tool.)*
2. **Tune `pick_gap_frac`/`pick_gap_min_value` (R-12)** *(S; blocked on the above)*: zero R3-shaped candidates exist in every available corpus (local pick replay served only fair 1-for-1 player-for-pick swaps) — measure the pick-card kill rate on a prod-state divergence replay with `--with-picks`, then set/confirm the knobs. Until then R3 runs at unmeasured defaults (0.8 / 300) — the knob is the acknowledged lever.
3. **R5 user-board variant** *(M; named follow-up, not an oversight — D-062(3))*: re-judge the need gate on the user's raw board once comparison counts make it stable.

## 2026-08-13 — Notification inbox follow-ons

Phase 1 is built on `feat/notif-inbox-growth` and unmerged (see [`HANDOFF.md`](HANDOFF.md)). These are what comes after it, in order.

1. **Run one `npm run` step for the `check-*.js` suites in CI.** *(S, and overdue)* Seven structural suites — now including `check-notif-glyphs.js`, which guards a cross-client enum whose only failure mode is a silent grey bell — are `npm run`-only, so **none of them gates anything**. This has been noted in the ledger for three sessions running. `.github/workflows/ci.yml` already has a node job with `npm ci`.

2. **Post-deploy analytics probe for the three `notif_*` names.** *(S, blocks reading any of it)* Registration is unproven until each name round-trips through `POST /api/events` **with `X-Device-Id` set** — without the header the response is `{"accepted":0,...,"rejected":[{"reason":"no_identity"}]}`, which has `dropped == 0` and reads as a pass. Then leave `notif_inbox_opened` alone for 14 days: **the riskiest assumption in the whole exercise is that anyone opens the bell**, and it is completely unmeasured before this ships.

3. **Phase 2 — `referral_joined` push** (GD-5, `trade_matches` bucket, operator-only allowlist). Gated on the push rollout, not on phase 1.

4. **`counter_offer` has no emitter.** *(operator/product call)* The kind is plumbed end to end — bucket, both clients' glyphs, both clients' routing — and nothing in the backend ever fires it. Either a counter-offer feature is wanted, or the kind should be retired rather than left looking implemented.

5. **Roster-diff feasibility check for a re-rank prompt.** *(eng-backend, blocks GD-6)* Does league sync expose a usable roster diff? Phase-3 prompts wait on this **and** on item 2 showing the bell is used at all. A calendar-triggered re-rank is explicitly rejected — that is the `deck_replenished` mistake with a different noun.

6. **6 failing `test_rookie_scope.py` tests on `origin/main`.** *(unowned)* Pre-date this branch, verified by stashing. Nobody is tracking them.

---

## 2026-08-11 — P0 remediation status + deferrals

**Item 0 — the audit's nine launch blockers are settled.** Eight are **resolved** on `p0-remediation-2026-08-10` (commits 1-13); **P0-4 was withdrawn** by the operator before the build (the Mock Draft "dead end" was a stale config comment, not a dead end — see [`../docs/business/product/2026-08-09-mobile-ux-audit/06-resolutions.md`](../docs/business/product/2026-08-09-mobile-ux-audit/06-resolutions.md)). **P0-9 landed as test *preparation*, not the 32-tap first-session redesign** — the validation pass plus an operator runbook for the `trades_first_operator_test` experiment, in [`../docs/plans/audit-p0-remediation/prd-p0-8-9.md`](../docs/plans/audit-p0-remediation/prd-p0-8-9.md) §5 (summary in [`../docs/runbook.md`](../docs/runbook.md)). Running that first-session test is the operator's next move; the 32-tap question is still open and still wants pressure-testing before anyone acts on it.

**Deferred by this build, each with the evaluation on the record:**

0e. **Decide match accept/decline UX.** *(operator/product call)* — P0-6 option B. The route exists and web calls it; mobile has no accept/decline surface, so a matched user's only action is Send or Copy. Evaluation: [`lld-p0-6.md`](../docs/plans/audit-p0-remediation/lld-p0-6.md) §6.1. **The mobile `setMatchDisposition` wrapper was deleted; the route was deliberately kept** — deleting it would break the live web caller and the ELO consequences that ride it.

0f. **Add the `is_linked_platform_league` guard to `POST /api/sleeper/propose`.** *(backend, S)* — the client no longer offers Send on non-Sleeper leagues, but the route will still accept one and 400 late. Server-side is where the guarantee belongs. [`prd-p0-6.md`](../docs/plans/audit-p0-remediation/prd-p0-6.md) §6.2.

0g. **Fire `invite_shared` from the League tab's Invite module** (`LeagueScreen.tsx` `inviteLeaguemates`) — the name is registered now, but only the banner emits it, so **roughly half the invite volume is still unmeasured**.

0h. **SHIPPED 2026-08-14** (PR [#116](https://github.com/mattmurf77/fantasy-trade-finder/pull/116) → `main` @ `4733f78`, operator-confirmed bright-line change). Dropped-emitter backlog zeroed: 27 names registered as-shipped (+8 NON_INTENT rows), `quickset_completed` client emitter removed per the namespace-disjointness rule. Addendum: [`2026-08-13-dropped-emitter-backlog.md`](../docs/business/analytics/2026-08-13-dropped-emitter-backlog.md). Ship evidence in [`TEST_LEDGER.md`](TEST_LEDGER.md). [G-031]

0i. **Analytics prop gaps.** `source` is missing from `find_trades_tapped`'s server-side allowlist — generation-failure rate and retry uptake are unmeasurable until it is added (server side first). `unit` on `experiment_exposed` is registered but unemittable until `GET /api/feature-flags` returns `unit_type`. `FUNNEL_CRITICAL` and the mobile SDK mirror disagree on `app_opened_first` (in one, not the other, and in neither allowlist).

0k. **Derive mobile's three ladder-vocabulary copies from one constant, and give `tierForElo` its floor.** *(mobile, M — raised by P1-7, deliberately NOT built there)* Two facts, one item. (a) `mobile/src/utils/tierBands.ts` `tierForElo` ignores the `waivers` **1150 floor** that `backend/tier_config.json` and `RankingService.tier_for_elo` enforce, so a `no_value`-anchored player (Elo 1100) badges **FA** on mobile while the API answers `tier: null`. Fixing it makes `tierForElo` nullable and ripples into `autoBucket`/`autoBucketMixed` and `TiersScreen`'s zone model (its existing `unassigned` zone is the natural home). **P1-7's "no_value displays FA" decision leans on the current behaviour** — see [D-043](DECISIONS.md) — so this must be revisited together with it, not silently. (b) Mobile carries **three** copies of the ladder labels — `TIER_LABEL` (`tierBands.ts`), `TierBadge.tsx`, `chalkline/Badge.tsx`. They agree today and are not derived from one another; `anchorRows.ts` now shows the pattern to follow.

0j. **MFL / Fleaflicker harness profile.** No fixture profile covers them, so P0-6's non-Sleeper paths are proven by unit tests and one ESPN capture rather than by a flow. Waiver W2 in [`prd-p0-6.md`](../docs/plans/audit-p0-remediation/prd-p0-6.md).

---

## 2026-08-08 — Priority Queue

*(Refreshed during the living-memory revival pass; the 2026-06-10 queue was fully overtaken and lives in git history.)*

### Immediate

0. **Run the two Gate-C spikes.** *(sized, blocks S3)*
   *Why now:* device-auth **S0 shipped 2026-08-13** (FAAB fix, credential vault
   + legacy migration, Sentry credential-leak scrub; Maestro waived by the
   operator). The next stage, S3's GraphQL guard, is gated on two unanswered
   facts: **OI-9** the expo-updates evaluation memo (the PRD ordered it
   evaluated *first*, and nobody has), and **OI-12** whether Hermes provides
   `TextDecoder` — zero occurrences in `mobile/src`, and CI runs under node
   where it is a global, so every green build so far is non-evidence. If it is
   absent, the import-free rule forces a hand-written UTF-8 validating decoder
   *inside* the security control and S3 must be re-estimated at Gate C.
   Gates: [`../docs/plans/device-side-platform-auth-plan-2026-08-13.md`](../docs/plans/device-side-platform-auth-plan-2026-08-13.md) §8.

0a. **Verify #289 on the Dependables MFL league (62846).** *(5 minutes, live now)*
   *Why now:* it is the acceptance criterion the shipped batch never executed.
   Pass = franchise + player names; escalate = a high rate of `Player <mfl_id>`
   placeholders (stale player cache, not a code defect). The originally-proposed
   10% fallback bar was removed — real corpora measure 49%, so report the rate
   rather than gating on it. Detail in [`HANDOFF.md`](HANDOFF.md).

0b. **Run a mock draft in ffv3 and judge the board.** *(5 minutes, live now)*
   *Why now:* the engine shipped unflagged. If the top still reads wrong it is a
   **consensus values** question — Tate is the board's #2 rookie, so 4th is a
   two-slot fall — and belongs in a new item, not a reopened #290.

0c. **Decide the `feature_flags.py` `_load_from_env` hardening.** *(operator)*
   *Why now:* the patch is drafted and unapplied. It makes a malformed
   `FTF_FLAGS` fail loudly instead of silently returning `{}` — but `FTF_FLAGS`
   is a live Render kill-switch lever, so this turns a typo in a prod env var
   into a boot failure. Genuinely a blast-radius call, not a code-quality one.

0d. **Make the sim gate runnable end-to-end, or stop claiming it.** *(sized, not started)*
   *Why now:* the harness is honest for the first time (three flag-pin defects
   plus a bash-3.2 `$!` bug fixed and proven this session) — but the mock flow
   still cannot execute: `seed_ui_test_db.py` writes nothing for `mock_drafts`
   or draft status, and d1/d2/d3 target a league in no profile. Either fund the
   seeder work or drop the flows so the gap is visible instead of implied.

1. **Complete MFL client registration (form + cell-phone validation).** *(operator, external)*
   *Why now:* MFL send is **live and live-verified** — a real 2-for-2 proposal succeeded in
   prod 2026-08-12. Registration is the last pre-scale item: unregistered clients get MFL's
   tightest rate limits; registered ones get ~2.5x with a fixed `MFL_USER_AGENT`. Not urgent
   at one user, blocking before real volume. Still unexercised by any live call:
   `tradeResponse` and `pendingTrades` — `qa/verify-mfl-send.py` covers the revoke half.
2. **Make one real ESPN send from the app.** *(5 minutes, live now)*
   *Why now:* `espn.send` is ON and the write envelope is validated by negative probe
   (409 `TRAN_NOT_FOUND` for accept/decline; 409 `TRAN_INVALID_TRADE_TEAM_COUNT` for
   propose), but **no real ESPN send has been made from the app**. Three narrow unknowns
   need a real transaction: whether ESPN checks `teamId` is the true counterparty or derives
   it from SWID, whether `items` should be `[]` or omitted (persisted records disagree), and
   the success-response body the adapter parses. Treat the first real send as the confirming
   test, exactly as MFL's was. Requires build 103+.
3. **Resolve the two conflicting ESPN pick-assignment designs.** *(author/operator decision, not a merge)* — `teardown-remediation` reimplements a problem `origin/main` already shipped differently. Detail: [`HANDOFF.md`](HANDOFF.md).
4. **Execute the branch-triage verdicts.** *([`../docs/reviews/2026-08-08-branch-triage.md`](../docs/reviews/2026-08-08-branch-triage.md))* — 3 RECOVER are real gaps, 3 ASK need operator calls, 29 DELETEs pinned by worktrees.

### Near-term

5. **Decide `trade.finder_config_consolidated` (flag false).** +716 lines of `TradesScreen.tsx` sit uncommitted; docs already updated as though shipped.
6. **Graduate or kill `deck.value_model`.** The F8 replay harness runs nightly — the gate is checkable now. Now formalized as **P1-1 of [`../docs/plans/trade-relevance-engine/`](../docs/plans/trade-relevance-engine/)** (2026-08-14, HLD/LLD/PRDs shipped): the signed-off D4 criterion (pinned artifact, 21 counted nights, symmetric kill) + `train.value_model` flag split replace ad-hoc gate-reading; dev starts at PRD P0's B1, and the operator decision queue in `reconciliation-log.md` gates the rest.
7. ~~**Light `outlook.odds`**~~ — **DONE 2026-08-19 (operator override, [D-094](DECISIONS.md)).** The flag is `true` in `config/features.json`; the built-but-dark #169 layer (`f27c0f5`) goes live on the next merge to `main`. The Maestro flow this item owed is **waived by the operator** and was already void under D-056; the standing guard is `mobile/tests/check-outlook-bands.js` (7 assertions, all six sabotage cases proven red, gates CI via the `tests/check-*.js` glob). **What is lit and what is not:** playoff odds render as the three-band chip only; `title_pct` stays unrenderable at any week; `OUTLOOK_WEEK6_PERCENT_ENABLED` stays `false`. **Owed next:** the first TestFlight look at the lit surface — nobody has seen it on a device — and a decision on rendering `meta.priced_slot_coverage` on League Summary (Team Review specs the caption; League Summary still shows nothing, so IDP leagues read an offensive-core estimate as a whole-lineup one).

### Medium-term

8. **First public App Store release.** Checklist in `docs/business/ops/`; TestFlight-only through v1.11.0.
9. **Worktree/disk hygiene.** ~40+ worktrees (8.6 GB) already broke one EAS upload.

### Reserved

- **Browser-extension Chrome Web Store submission** — distribution strategy first (Q-008).
- **Mascot naming (Q-009)** — branding, no code dependency.
- **PR #91** (Depth tier color) — stale since 2026-07-04.

---

## Backlog — ranking-UI feedback (operator, 2026-08-18; not now)

**Tell the user when their votes can't do anything.** Two related gaps, both surfaced by the
override-pin work (see [`../docs/reviews/2026-08-18-valuation-age-audit.md`](../docs/reviews/2026-08-18-valuation-age-audit.md)
and D-069/D-070). Neither is urgent; both are the durable fix for the class of bug that
produced the Adams inversion.

1. **Analyst-driven "this vote can't move him" cue.** Under tier-bounded voting a player
   clamped at his tier floor cannot go lower — so a user who keeps passing on him gets no
   effect and no explanation. Surface it: *"You keep passing on X. He's at the bottom of
   his tier — re-tier him to move him lower."* Operator's framing: analyst-driven, reacting
   to a consistent pass pattern rather than a one-off.
2. **Show that a player is pinned at all.** Nothing on screen indicates a tier placement is
   constraining a player's value. The mechanism that let 17 down-votes do nothing is fixed;
   the *invisibility* that let it go unnoticed for weeks is not.

*Why it's backlog, not now:* the correctness bug is shipped-fixed (tier-bounded voting).
This is the affordance that stops it recurring silently — worth doing the next time anyone
is in the ranking UI, not as its own errand.

## Queue Hygiene Rules
- **Cap at 7 active items.** If you'd be adding an 8th, archive an old one or move it to "Reserved."
- **Each item has a clear *why now*.** Not a wish-list; an actionable next step.
- **Time-horizon labels** ("Immediate / Near-term / Medium-term") make commitment level explicit.
- **"Reserved" items have prerequisites** — note them.
- **After completing an item,** move it to [`CHANGELOG.md`](CHANGELOG.md) with the date and outcome; don't leave checkmarks here.
- **Queue caps at 1.5KB.** Delete superseded items outright (don't mark and keep them); trim any item's prose past ~3 lines while keeping its links.
