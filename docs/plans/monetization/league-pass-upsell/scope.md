# Feature Scope — League pass upsell pages (A, B, C, D)

**Date:** 2026-11-30 (built as four tests, D-290); 2026-12-01 (made the default, D-292); 2026-12-01 (the Founder price rows on page A, D-293)
**Entry point:** direct ask. The owner approved four drawn pages on 2026-11-30 and said "Build it". On 2026-12-01 the owner ruled that the pages are the baseline subscription experience, so the upsell is the default behaviour. Later on 2026-12-01 the owner wrote "Add founder pricing content for page A" (D-293). The drawings and the owner's notes are outside the repo: `data/review/league-pass-upsell-2026-11-29/` (README, `pages/*.png`, `src/pages.html`).
**Builder:** builder subagents on `feat/league-pass-upsell-test` (D-290), `feat/league-pass-upsell-default` (D-292) and `feat/page-a-founder-pricing` (D-293); the reviewing session made the rulings recorded in each decision.
**Operator sign-off on waivers:** not needed (no waivers). D-290's open items are carried into D-292, still open, and reported to the owner by the reviewing session.

Four pages that sell the league pass (`ftf_league_annual`, one buyer covers their league) to people buying Fleeced Pro. They are the baseline, not tests: all four flags are on by default, in `config/features.json` and in the app's baked first-paint defaults. Each flag is still its page's off switch: a server `false` turns that page off on the next flag fetch. With all four off, or for a session that fails the shared gate, the app shows the old paywall, unchanged: no request, no layout change, no added await (pinned by `mobile/tests/check-league-upsell.js` sections 3c, 5a, 5b and 8g).

| Page | Flag (default) | Where | What |
|---|---|---|---|
| A · Three plans | `monetize.lp_upsell_plans` (on) | the paywall itself, every view | One centred group: the source's lines, `mon.pay.value`, four bullets, Pro Annual / Pro Monthly / Fleeced League Pass rows, in the club window the Founder price comparison as two rows for the selected Pro plan (D-293), the free-month line (StoreKit-confirmed only), one button, the four links. League row → "Continue" → the league pass page, with no B or C |
| B · Who's it for? | `monetize.lp_upsell_who` (on) | at the tap on a Pro plan (page A's or the old paywall's), once per user | Just me (the selected plan's price) / My league (the pass's yearly price), the free-month line for the selected row (confirmed only), Continue |
| C · A free month | `monetize.lp_upsell_free` (on) | same moment, once per user, ONLY when StoreKit confirms the league product's free month for this Apple ID | "You have a month free." / "Why not bring the whole squad?", the reason, Your Pro plan · Included, After the free month · price/year, See the league pass, Continue with {plan} |
| D · After the purchase | `monetize.lp_upsell_after` (on) | after an individual Pro purchase, once per user, unless B or C showed in that paywall visit; after the Founding GMs welcome when that shows | "Bring the whole squad?", the reason, Your Pro plan · Included, Price · price/year, See the league pass, Back to my trades |

Every page leads to today's `LeaguePassScreen`, which opens on "Choose a league"; the purchase, its terms and its wording are unchanged. No purchase happens on B, C or D.

**Gate** (`mobile/src/utils/leagueUpsell.ts` `upsellBaseOpen`): `monetize.paywall` and `monetize.league_pass` on; a verified session (never unverified, demo or unknown); the server config's `league_pass` block; loaded entitlements; no league product held (`league_pass_iap`, or a live pass as buyer); at least one league; not every league already covered by a live pass. A session that fails the gate gets the old paywall.

**Precedence (D-292).** Each page shows where it was drawn. Page A shuts out none of the others.
- A is the paywall whenever its flag is on and the gate is open.
- At the tap on a Pro plan: C when due, else B when due. "Due" means its flag, once per user, a league price to show, and for C StoreKit's confirmation. With no league price, no page is claimed and the tap goes straight to Apple's sheet.
- D after an individual Pro purchase, once per user, only when B or C did not show in that paywall visit. This stops the same question being asked twice within seconds, the second time after the free month is used up.
- A's league row goes straight to the league pass page, with no B or C.

**Once per user:** `ftf_lp_upsell_<page>_shown_<user_id>`, claimed before showing, kept across sign-out by the account reset.

**Purchase `source`** (`paywall_purchase_initiated` / `_completed`; unchanged by D-292):
- The paywall's own purchase after B or C: `upsell_who` or `upsell_free`.
- A Pro purchase straight from page A, with no step page: the paywall's entry point (for example `settings`), as on the old paywall. Not `upsell_plans`.
- The league pass page opened from A's league row, B, C or D: `upsell_plans`, `upsell_who`, `upsell_free` or `upsell_after` (its `source` param).

**The launch offer on the default paywall (D-293).** During the club window page A shows the Founder price comparison as two label/value rows under the plan rows: "Founder price" with the selected Pro plan's price, and "New subscribers from {date}" with the scheduled price, dim and struck through. It is the old paywall's comparison: the same value (`founderPair` in `screens/PaywallScreen.tsx`), the same conditions (the club window, before the cut-off, a scheduled price from `founderComparison`), the same words and spoken label (`copy/monetization.ts` `FOUNDER_PRICE_LABEL`, `newSubscribersLabel`, `founderComparisonA11y`). The rows follow the selected Pro plan; with the league row selected, outside the window or with no comparison there are no rows. Page A still has no Founding GMs block (the tag, "Join the Founding GMs." and its four lines; `check-league-upsell` 7b, 7d). The old paywall shows both, unchanged. So page A shows the price comparison without the two lines that say the price is kept while the subscription stays active and may be lost on a plan switch or lapse; D-293 records where else the app says them, and that this is open. The Founder price itself (the price charged during the window) and the Founding GMs welcome after a purchase (`PaywallScreen.tsx:491`) are unchanged.

**What only the server knows.** A league pick on the league pass page can still be refused: `league_not_allowed` (the env var `LEAGUE_PASS_LEAGUE_ALLOWLIST`), `refund_blocked`, `not_member` for a league the session lists but the server does not, or `already_covered` by a pass that does not cover this user. That is today's behaviour of the league pass page, which says so in its own words; this change adds no allow-list code.

---

## 1. Analytics scope

- [x] **(a) New events specced** (addendum `docs/business/analytics/2026-11-30-league-upsell-events.md`; registered with the emitters; both NON_INTENT):

  | Event | Properties | Fires when | Client |
  |---|---|---|---|
  | `league_upsell_viewed` | `page` (plans \| who \| free \| after), `source` (the paywall's entry point) | A renders (once per paywall mount); B, C or D appears | iOS |
  | `league_upsell_chosen` | `page`, `choice` (pro \| league \| close) | a choice on a page (a swipe-down or close counts as close) | iOS |
  | `paywall_purchase_*` (existing) | `source` gains `upsell_who \| upsell_free` (after B or C); the league pass page's purchases carry `upsell_plans \| upsell_who \| upsell_free \| upsell_after` | a purchase an upsell page led to (see "Purchase `source`" above) | iOS |

  Not stored beyond `user_events`; no data-dictionary change. D-292 adds no event and changes no property. With the flags on by default, these events now fire for every paywall view that passes the gate.

## 2. Schema & flag scope

- New/changed tables or columns: none.
- Flags (client-only): `monetize.lp_upsell_plans`, `monetize.lp_upsell_who`, `monetize.lp_upsell_free`, `monetize.lp_upsell_after`, in `backend/feature_flags.py` `FLAG_KEYS` (code default false, like every flag there), **true** in `config/features.json` and in the five flag fixtures that carry `monetize.league_pass` (`release.json` is the exact mirror), **true** in the app's `LAUNCHED_FLAG_DEFAULTS` (same value as `config/features.json`, pinned by `check-league-upsell` 2c), and documented in `docs/config-reference.md`. The pages still need `monetize.paywall` and `monetize.league_pass`, which are off in `config/features.json` today.
- New env vars / `model_config` keys: none. Rollback lever: each flag (hot-reloadable; a server `false` reaches a client at its next flag fetch, and the step screen self-guards and closes).

## 3. Evidence scope

- [x] **Structural guard:** `mobile/tests/check-league-upsell.js` (`npm run test:league-upsell`). Executes the gate, precedence, league row and keys; the claims and the hand-off; page B, C, D and A's views under a fake React. Section 8 mounts the real `PaywallScreen` with the real `state/leagueUpsell` under a small fake React (hooks keep state across renders) and taps through the default flow: A then B (bought with no second tap, `upsell_who`, no D), A then C (`upsell_free`, no D), A then D (entry source; once per user), the welcome then D (`then`), no D in a visit where B showed and was closed, A's league row straight to the league pass page (`upsell_plans`, nothing claimed), B's "My league" (`upsell_who`), each flag alone switched off, and the old paywall with the flags off or the gate closed (no upsell request, no claim). Section 2c pins all four flags true in `config/features.json` and the fixtures, baked into `LAUNCHED_FLAG_DEFAULTS` with the same value, and the store rules that let a cached or server `false` win. Unchanged pins: no purchase or restore in the step screen, no price literals, the self-guards, the route registration, testIDs, the copy verbatim, the events, A's omissions by D-290, and the text fit at 375/390/393 pt. D-293: 7b now pins that A has no Founding GMs block and takes the comparison only as the paywall passes it (null for the league row); 7c2 fits the two rows at 375/390/393/402 pt; 7d renders them (order, hairlines, the struck-through scheduled price, no data-lg value, one accessible element with the old paywall's label, nothing with no pair); 7e pins one source for the labels, the spoken label and the date; 8h executes the conditions on the real paywall (window open with Annual, then Monthly; the league row; window closed; past the cut-off; no scheduled price; no StoreKit USD price) and compares with the old paywall's pair. `check-paywall-gate` stubs the upsell import with the flags off (comment updated: that is the old paywall a session still gets with the flags off or the gate closed). `check-paywall` 12 and `check-league-pass` 9d (R30) are unchanged and still pass on the old paywall.
- [x] **Unit tests:** `backend/tests/test_analytics_taxonomy_league_upsell.py` (unchanged); `test_entitlements.py` (the code defaults stay false; comment says `config/features.json` turns these four on); `test_seed_ui_test_db.test_release_flags_mirror_features_json` (the release fixture equals `config/features.json`).
- [x] **Code-walk proof** (`mobile/src`, D-292):
  1. Defaults: `state/useFeatureFlags.ts:190-193` bake the four flags true, so a first or offline boot paints page A, not the old paywall. `state/leagueUpsell.ts:67-68` `base = anyFlag && upsellBaseOpen(...)`; with the gate open both StoreKit reads run (`:84`, `:92`); `:95` the league free month only on `=== true`.
  2. A: `screens/PaywallScreen.tsx:770` renders `components/PaywallThreePlans`; the rows at `:773-780` (title from `PLAN_TITLE` / `LEAGUE_PLAN_TITLE`, length and price from `pricePerPeriod`, `copy/monetization.ts:267-290`).
  3. Tap on a Pro row: `PaywallScreen.tsx:806` `onCta` → `:813` `onPurchase()` → `:411` unverified check → `:419` `upsell.preOrder` is non-empty with A on (`utils/leagueUpsell.ts:129-132`, no page-A exclusion since D-292) → `:422` claim (C first when confirmed, else B) → `:424` `upsellShown` → `:428` `runUpsellStep` opens `LeagueUpsell` → the step records the choice and closes (`LeagueUpsellScreen.tsx:258`, `:231`) → the choice arrives 450 ms after its unmount → `:437` league → LeaguePass with that page's source; close → return; pro → `:443` session re-check → `:448` `purchaseSource = upsell_who | upsell_free` → `:459` initiated → `:460` no-package check → `:473` `purchasePackage` → `:479` completed.
  4. D: `:485` `afterStepAllowed(base, flags, upsellShown, price)` (`utils/leagueUpsell.ts:145`, no page-A exclusion; false after B or C in this visit) → claim → `:491` club window and welcome: `FounderWelcome` with `then` → `FounderWelcomeScreen.tsx:121` replaces itself with D; else `PaywallScreen.tsx:500` replaces the paywall with D → `LeagueUpsellScreen.tsx:254` "See the league pass" replaces D with LeaguePass (`upsell_after`).
  5. A's league row: `PaywallScreen.tsx:806-810` → LeaguePass `{source: upsell_plans}` without calling `onPurchase`, so no B or C and no claim.
  6. A's Founder rows (D-293): `PaywallScreen.tsx:573` `clubOpen` (club window and not past the cut-off) → `:574-576` `nextPrice` from `founderComparison` for the selected plan → `:577-579` `nextDate`, the one date format → `:582-588` `founderPair` → the old paywall reads it at `:660-678`; page A gets `founderPair={leagueOn ? null : founderPair}` at `:803` → `components/PaywallThreePlans.tsx:173-188` renders the two rows with the labels from `copy/monetization.ts:368-376`.
- [x] **Manual TestFlight checklist** (the only runtime evidence; sandbox Apple IDs; `monetize.paywall` + `monetize.league_pass` on for the build's server; the four upsell flags left at their defaults unless a step says otherwise; a verified account in at least one league with no pass):
  1. Fresh install, sign in, open the paywall from Settings. Page A shows at once (three rows: Fleeced Pro Annual, Fleeced Pro Monthly, Fleeced League Pass "Your whole league"), with no frame of the old paywall first. No billing sentence and no Founding GMs block (no "FOUNDING GM" tag, no "Join the Founding GMs."). After the club window (the server's `closes_at`): no "Founder price" rows either.
  1b. In the club window (D-293), with the US App Store and a Founder-priced package: under the plan rows, two rows with a hairline above each. "Founder price" with the Pro Annual price (for example `$24.99/year`) on the right; "New subscribers from {date}" with the scheduled price (for example `$34.99/year`), dim and struck through. Both read the same as the old paywall's pair. Select Pro Monthly: both values change to the monthly prices. Select the league row: both rows go, with no gap left. Back to Pro Annual: they return. The plan rows' prices stay the largest price text. VoiceOver reads the pair as one element: "Founder price: $24.99/year. New subscribers from {date}: $34.99/year." Check at the default text size on a 375, 390 or 393 and a 402 pt wide phone: no label or price is cut off.
  2. With a sandbox Apple ID that has never had a free month in the Pro group: "1 month free, then <price>/year" under the rows with Pro Annual selected, button "Start 1-month trial". Select Pro Monthly: the line follows the selected row. Select the league row: its own free line only if that Apple ID is eligible for the league product; button "Continue".
  3. Default flow, Apple ID NOT eligible for the league product's free month: tap the button on Pro Annual → "Who's it for?" (B) with Just me selected and the Pro Annual price. Tap Continue → Apple's purchase sheet for Pro Annual opens by itself, with no second tap on the paywall. Complete it. The paywall closes; no "Bring the whole squad?" (D) follows. (Outside the club window; in December see step 7.)
  4. Default flow, a fresh Apple ID eligible for the league product's free month, and a fresh app user: tap Pro Annual → "You have a month free." (C), not B. "Continue with Fleeced Pro Annual" → Apple's sheet for Pro Annual opens by itself. Complete it; no D follows.
  5. B again, fresh user: "My league" + Continue → the league pass page on "Choose a league"; nothing bought. Close B instead → back on page A, nothing bought; tap the button again → no B (once per user), Apple's sheet opens; complete it → no D (B showed in this visit).
  6. A then D: a fresh user and an Apple ID not eligible for the league free month. Open the paywall, tap → B, close B, close the paywall. Reopen the paywall (a new visit): tap → no B, Apple's sheet; complete it → D "Bring the whole squad?" replaces the paywall. "See the league pass" → the league pass page (its quote says the plan is replaced).
  7. In the club window (until the server's `closes_at`): a step-6 style purchase → "Welcome, Founding GM." first → "Back to my trades" → D → See the league pass. Welcome, then D, in that order; never D first.
  8. A's league row: select it, Continue → the league pass page directly; no B or C at any point.
  9. Each off switch, via the server flag (one at a time, then reopen the app so it fetches): `monetize.lp_upsell_plans` false → the old paywall (disclosure above the button, Founding GMs block in December, the league pass link at the bottom) and B still appears at its tap for a fresh user. `_who` false → no B. `_free` false with an eligible Apple ID → B, not C. `_after` false → no D. All four false → the old paywall, one tap opens Apple's sheet.
  10. A user with a live league pass as buyer, or whose every league is covered, or with no league: the old paywall, no B/C/D.
  11. Sign out and back in as the same user: B/C/D do not show again; a second account sees them.
  12. Analytics, in `user_events`: step 3's purchase carries `source` `upsell_who`; step 4's `upsell_free`; step 6's the entry point (`settings`); `league_upsell_viewed` / `_chosen` arrive with `page` set.
  13. Large Dynamic Type: every page scrolls; rows wrap the title, never clip the price. Page A's Founder rows (club window): a long label wraps, the value is never clipped.
- `testID`s: unchanged. `scripts/testid-lint.sh` passes.

**Simulator.** The simulator build has no RevenueCat key: A shows its paid state with the config's prices, B shows after the tap (it sits before the no-package check) and "Just me" ends in "Purchases aren't available on this build yet"; C and D cannot be reached. Real prices, intro eligibility, Apple's sheet, the webhook, the welcome-then-D order and the upgrade's proration are TestFlight-only.

## 4. Docs scope

| Doc | Updated? | Section / reason n/a |
|---|---|---|
| `docs/api-reference.md` | n/a | no route added or changed |
| `living-memory/LLD.md` | n/a | no schema, route or invariant convention changed |
| `docs/architecture.md` | n/a | client-only; no backend module or data flow |
| `living-memory/HLD.md` | n/a | no new module, client or major flow |
| `docs/cross-client-invariants.md` | updated | Monetization: the pages on by default; the `source` rules spelled out |
| `docs/glossary.md` | updated | "League pass upsell": the baseline, precedence |
| `DECISIONS.md` | updated | D-290; D-292; D-293 |
| `docs/config-reference.md` | updated | the four flags, default true, precedence |
| League pass PRD R30 | updated | dated note: page A is now the default paywall |
| Analytics addendum | updated | status: the events fire by default |
| `mobile/src/*/CLAUDE.md`, `mobile/tests/README.md` | updated | no longer dark; precedence; section 8 |

## 5. Ship gate declaration

- **CI green:** backend tests, mobile typecheck, testid lint.
- **Evidence recorded:** `living-memory/TEST_LEDGER.md` (2026-11-30 and 2026-12-01 entries, including D-293's).
- **TestFlight verification:** the §3 checklist, by the operator. The pages reach users through a build that contains them. The gate also needs `monetize.paywall` and `monetize.league_pass` on: `config/features.json` holds only their defaults (false), production can set flags through `FTF_FLAGS`, and the live values are whatever `GET /api/feature-flags` reports.
- **Page A and Apple's subscription terms** (the reviewing session read Apple's Schedule 2, updated 2026-10-13, on 2026-12-01): section 3.8(b) asks the app to show each subscription's title, length and price, and to link the Privacy Policy and Terms of Use; it does not ask for a sentence about renewal or cancelling. Section 3.10 leaves consumer law to the developer, and App Review guideline 3.1.2(c) adds that the app must say what the user gets for the price. Page A shows each row's title (`components/PaywallThreePlans.tsx:162`) and its price with its length (`:166`, the `/year` or `/month` suffix from `copy/monetization.ts:277-290`; rows built at `screens/PaywallScreen.tsx:773-780`), what Pro gives (the four bullets), and the Terms and Privacy links (`PaywallThreePlans.tsx:218-237`, wired at `PaywallScreen.tsx:824-825`). Whether consumer law needs the renewal sentence stays open, with the wording's legal review (D-292 items 1 and 2).
- **Open before real users see these pages:** the items carried in D-292 (wording review; page A's billing sentence under consumer law; R30; page C's "free"; page D after the welcome). D-292 records them as open; it waives none. D-293 adds one: page A shows the Founder price comparison without the keep and lapse lines.
- **Server setting to check before launch:** if `LEAGUE_PASS_LEAGUE_ALLOWLIST` is set, only the listed leagues can buy a pass, and a league picked from these pages can be refused (`league_not_allowed`). Unset or empty means no restriction (`backend/league_pass.py`). The owner sets it.
- Express lane declared: no.

## The experiment (D-290's "next change")

The owner's 2026-12-01 ruling removes the no-upsell group: the pages are the default, so the planned comparison of control / A / B / C / D will not run. The tool support that test needed was built (D-291, [experiment-scope.md](experiment-scope.md)): the `monetization` layer, the purchase metrics scored on exposed units and `?metric=` on the readout. It is kept for any later paywall test. Nothing is created or launched. Until a test runs, read results by `source` on `paywall_purchase_*` and the two upsell events. The original note, kept as history:

Comparing control / A / B / C / D needs: a new reserved experiment layer (every product layer holds a full-range rollout; `experiments.RESERVED_LAYERS`, `database.EXPERIMENT_LAYERS` and the equality test in `test_calibration_tester_overlay.py`), and purchase metrics in `METRIC_CATALOG` / `_METRIC_EVENTS` (`entitlement_granted` cannot be split by product without a props filter; the readout counts assignment, not exposure, so it is diluted by every app user). A spec would be: account unit, targeting `{verified: true, platform: ios}`, five arms of 2000 bp (control with all four flags false, then one flag true each), each arm's `client_config.flags` listing all four keys so control records exposure too. Until then, read results by `source` on `paywall_purchase_*` and the two new events, joined to `experiment_exposed`.
