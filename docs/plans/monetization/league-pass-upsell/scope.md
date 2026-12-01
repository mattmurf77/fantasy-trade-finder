# Feature Scope — League pass upsell test pages (A, B, C, D)

**Date:** 2026-11-30
**Entry point:** direct ask. The owner approved four drawn pages on 2026-11-30 and said "Build it". The drawings and the owner's notes are outside the repo: `data/review/league-pass-upsell-2026-11-29/` (README, `pages/*.png`, `src/pages.html`).
**Builder:** builder subagent on `feat/league-pass-upsell-test`; the reviewing session made the rulings recorded in D-290.
**Operator sign-off on waivers:** not needed (no waivers). The open items before production use are listed in D-290.

Four tests of ways to sell the league pass (`ftf_league_annual`, one buyer covers their league) to people buying Fleeced Pro, each behind its own flag, default off. With every flag off the app is unchanged: no request, no layout change, no added await (pinned by `mobile/tests/check-league-upsell.js` sections 3c, 5a and 5b).

| Page | Flag | Where | What |
|---|---|---|---|
| A · Three plans | `monetize.lp_upsell_plans` | the paywall itself, every view | One centred group: the source's lines, `mon.pay.value`, four bullets, Pro Annual / Pro Monthly / Fleeced League Pass rows, the free-month line (StoreKit-confirmed only), one button, the four links. League row → "Continue" → the league pass page |
| B · Who's it for? | `monetize.lp_upsell_who` | after the paywall's purchase tap, once per user | Just me (the selected plan's price) / My league (the pass's yearly price), the free-month line for the selected row (confirmed only), Continue |
| C · A free month | `monetize.lp_upsell_free` | same moment, once per user, ONLY when StoreKit confirms the league product's free month for this Apple ID | "You have a month free." / "Why not bring the whole squad?", the reason, Your Pro plan · Included, After the free month · price/year, See the league pass, Continue with {plan} |
| D · After the purchase | `monetize.lp_upsell_after` | after an individual Pro purchase, once per user; after the Founding GMs welcome when that shows | "Bring the whole squad?", the reason, Your Pro plan · Included, Price · price/year, See the league pass, Back to my trades |

Every page leads to today's `LeaguePassScreen`, which opens on "Choose a league"; the purchase, its terms and its wording are unchanged. No purchase happens on B, C or D.

**Gate** (`mobile/src/utils/leagueUpsell.ts` `upsellBaseOpen`): `monetize.paywall` and `monetize.league_pass` on; a verified session (never unverified, demo or unknown); the server config's `league_pass` block; loaded entitlements; no league product held (`league_pass_iap`, or a live pass as buyer); at least one league; not every league already covered by a live pass. **Precedence:** at most one upsell page per paywall visit. A wins and suppresses the rest; at the tap C (when confirmed), else B; D only when no page showed in the visit. **Once per user:** `ftf_lp_upsell_<page>_shown_<user_id>`, claimed before showing, kept across sign-out by the account reset.

**What only the server knows.** A league pick on the league pass page can still be refused: `league_not_allowed` (the env var `LEAGUE_PASS_LEAGUE_ALLOWLIST`), `refund_blocked`, `not_member` for a league the session lists but the server does not, or `already_covered` by a pass that does not cover this user. That is today's behaviour of the league pass page, which says so in its own words; this change adds no allow-list code.

---

## 1. Analytics scope

- [x] **(a) New events specced** (addendum `docs/business/analytics/2026-11-30-league-upsell-events.md`; registered with the emitters; both NON_INTENT):

  | Event | Properties | Fires when | Client |
  |---|---|---|---|
  | `league_upsell_viewed` | `page` (plans \| who \| free \| after), `source` (the paywall's entry point) | A renders (once per paywall mount); B, C or D appears | iOS |
  | `league_upsell_chosen` | `page`, `choice` (pro \| league \| close) | a choice on a page (a swipe-down or close counts as close) | iOS |
  | `paywall_purchase_*` (existing) | `source` gains `upsell_plans \| upsell_who \| upsell_free \| upsell_after` | a purchase an upsell page led to | iOS |

  Not stored beyond `user_events`; no data-dictionary change.

## 2. Schema & flag scope

- New/changed tables or columns: none.
- New flags (default false, client-only): `monetize.lp_upsell_plans`, `monetize.lp_upsell_who`, `monetize.lp_upsell_free`, `monetize.lp_upsell_after`, in `backend/feature_flags.py` `FLAG_KEYS`, `config/features.json`, the five flag fixtures that carry `monetize.league_pass` (`release.json` is the exact mirror; `profiles-on` and `onboarding-v2` must match its key set), `test_entitlements.py`, and `docs/config-reference.md`. Not baked into `LAUNCHED_FLAG_DEFAULTS`. Graduation: the D-290 open items, then an experiment (below).
- New env vars / `model_config` keys: none. Rollback lever: each flag (hot-reloadable; the screens self-guard and close).

## 3. Evidence scope

- [x] **Structural guard:** `mobile/tests/check-league-upsell.js` (`npm run test:league-upsell`). Executes the gate, precedence, league row and keys; the claims and the hand-off; page B, C, D and A's views under a fake React (rows, radio state, the free line only on `=== true`, no "free" in the paid state, D never says free). Pins the flags-off paywall (no await, no request, three paywall queries), no purchase/restore in the step screen, no price literals, the self-guards, the route registration, testIDs, the copy verbatim and its header, the flag registration, the events, A's omissions by D-290, and the text fit at 375/390/393 pt (advance widths measured from the app's own fonts). Existing checks updated: `check-paywall-gate` (stubs the new import with the flags off; 9d accepts the welcome's optional `then` and the D branch), `check-monetization-cut-features` (scans the two new files). `check-paywall` 12 and `check-league-pass` 9d (R30) are unchanged and still pass on the control paywall.
- [x] **Unit tests:** `backend/tests/test_analytics_taxonomy_league_upsell.py` (rows exact, allowlisted, NON_INTENT, events land through ingest); `test_entitlements.py` (flags dark).
- [x] **Code-walk proof** (`mobile/src`):
  1. Flags off: `state/leagueUpsell.ts:67` `base = anyFlag && …` is false, so both queries (`:83`, `:91`) stay disabled; `threePlans` false so `PaywallScreen.tsx:748` renders today's layout; `preOrder` is `[]` so `PaywallScreen.tsx:406` skips the step with no await; `afterStepAllowed` false so `:472` short-circuits before any storage read and `:482` spreads nothing.
  2. B / C: tap → `:399` unverified check (unchanged first statement) → `:406` claim (only with a league price: `utils/leagueUpsell.prePurchaseOrder`) → `:415` `runUpsellStep` opens `LeagueUpsell` → the step records the choice and closes → its unmount (the START of the native dismissal: a `goBack()` POP removes the route from state at once, `NativeStackView` renders only `state.routes`, `RNSScreenStack.mm` then animates the view out) tells the paywall the choice (a 'pro' choice shows the button busy) and hands it over `STEP_DISMISS_MS` (450 ms, the `verifyFirst` convention) later → `PaywallScreen.tsx:424` league → LeaguePass; close → return; pro → `:430` re-checks the session → `:446` `paywall_purchase_initiated` with `source: upsell_*` → `:447` today's no-package check → identity → `purchasePackage`.
  3. D: purchase completed → `:472` claim → club window open: `:482` `then` on FounderWelcome → `FounderWelcomeScreen.tsx:121` replaces itself with D; otherwise `PaywallScreen.tsx:487` replaces the paywall with D → `LeagueUpsellScreen.tsx:253` "See the league pass" replaces D with LeaguePass.
  4. A: `PaywallScreen.tsx:748` renders `components/PaywallThreePlans`; the league row's button → LeaguePass `{source: upsell_plans}`; a Pro row → the same `onPurchase` (no B/C: `preOrder` is empty with A on).
- [x] **Manual TestFlight checklist** (sandbox Apple ID, flags on through `FTF_FLAGS` or an experiment overlay, `monetize.paywall` + `monetize.league_pass` on):
  1. All four flags off: the paywall is today's (Founding GMs block in December, disclosure above the button, the league pass link at the bottom); one tap opens Apple's sheet.
  2. A on: three rows, Pro Annual selected; with a fresh sandbox Apple ID "1 month free, then <price>/year" under the rows and "Start 1-month trial"; select the league row → its own free line, the button reads "Continue" → the league pass page on "Choose a league". No billing sentence, no Founding GMs block.
  3. B on: tap Subscribe/Start trial → "Who's it for?" with Just me selected and the plan's price; "Continue" → Apple's sheet for that plan with no second tap. Second tap on a later paywall → no B.
  4. B on: My league + Continue → the league pass page. Close → the paywall, nothing bought.
  5. C on with a sandbox Apple ID that never used a free month in the group: tap → C; "Continue with Fleeced Pro Annual" → Apple's sheet. With an Apple ID that used the month → no C (B if on).
  6. D on, in the club window: complete a sandbox purchase → "Welcome, Founding GM." → Back to my trades → D → See the league pass → the league pass page (its quote says the plan is replaced). Outside the window: purchase → D directly. Second purchase on the same user → no D.
  7. Sign out and back in as the same user: B/C/D do not show again; a second account sees them.
  8. A purchase from each page: `paywall_purchase_completed` carries `upsell_*`; `league_upsell_viewed` / `_chosen` arrive in `user_events`.
  9. Large Dynamic Type: every page scrolls; rows wrap the title, never clip the price.
- `testID`s added: `league-upsell-screen`, `league-upsell.close`, `.title`, `.who.me`, `.who.league`, `.free-line`, `.continue`, `.price-row`, `.see-league-pass`, `.continue-pro`, `.back`; page A reuses the paywall's ids plus `paywall-three-plans`, `paywall-three-plans-free-line`. `scripts/testid-lint.sh` passes.

**Simulator.** The simulator build has no RevenueCat key: A shows its paid state with the config's prices, B shows after the tap (it sits before the no-package check) and "Just me" ends in "Purchases aren't available on this build yet"; C and D cannot be reached. A fixture preview patch, kept outside the repo (`data/review/league-pass-upsell-2026-11-29/sim-preview/`), mounts the views with fixture facts for a test-only build. Real prices, intro eligibility, Apple's sheet, the webhook, the welcome-then-D order and the upgrade's proration are TestFlight-only.

## 4. Docs scope

| Doc | Updated? | Section / reason n/a |
|---|---|---|
| `docs/api-reference.md` | n/a | no route added or changed |
| `living-memory/LLD.md` | n/a | no schema, route or invariant convention changed |
| `docs/architecture.md` | n/a | client-only; no backend module or data flow |
| `living-memory/HLD.md` | n/a | no new module, client or major flow |
| `docs/cross-client-invariants.md` | updated | Monetization: the once-per-user keys and the `upsell_*` sources |
| `docs/glossary.md` | updated | "League pass upsell" |
| `DECISIONS.md` | updated | D-290 |
| `docs/config-reference.md` | updated | the four flags |
| League pass PRD R30 | updated | dated note: the page-A exception |
| `mobile/src/*/CLAUDE.md`, `mobile/tests/README.md` | updated | the new screen, component, state module, util and check |

## 5. Ship gate declaration

- **CI green:** backend tests, mobile typecheck, testid lint.
- **Evidence recorded:** `living-memory/TEST_LEDGER.md` (2026-11-30 entry).
- **TestFlight verification:** the §3 checklist, by the operator, before any flag goes on for real users.
- Express lane declared: no.

## Next change (not in this one): the experiment

**Done 2026-11-30 (D-291):** [experiment-scope.md](experiment-scope.md) adds the `monetization` layer, the purchase metrics scored on exposed units, `?metric=` on the readout, and a ready-to-post draft spec ([experiment-spec.json](experiment-spec.json)). Departures from the sketch below: targeting is `{verified: true}` only (a `platform` predicate silences the variant stamp), and there is no app-version floor in the draft (a launch-time field). Nothing is created or launched. The original note:

Comparing control / A / B / C / D needs: a new reserved experiment layer (every product layer holds a full-range rollout; `experiments.RESERVED_LAYERS`, `database.EXPERIMENT_LAYERS` and the equality test in `test_calibration_tester_overlay.py`), and purchase metrics in `METRIC_CATALOG` / `_METRIC_EVENTS` (`entitlement_granted` cannot be split by product without a props filter; the readout counts assignment, not exposure, so it is diluted by every app user). A spec would be: account unit, targeting `{verified: true, platform: ios}`, five arms of 2000 bp (control with all four flags false, then one flag true each), each arm's `client_config.flags` listing all four keys so control records exposure too. Until then, read results by `source` on `paywall_purchase_*` and the two new events, joined to `experiment_exposed`.
