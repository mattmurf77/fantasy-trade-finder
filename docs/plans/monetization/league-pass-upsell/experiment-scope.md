# Feature Scope — League pass upsell experiment: the layer, the purchase metrics, the draft spec

**Date:** 2026-11-30
**Entry point:** direct ask. The "Next change" section of [scope.md](scope.md) and D-290 open item 6.
**Builder:** builder subagent on `feat/league-pass-upsell-experiment`; the reviewing session reviews and merges. Decision: D-291.
**Operator sign-off on waivers:** not needed. One section is waived (the TestFlight checklist, §3) because the change is backend only; the reason is given there.

The experiment tool can now hold the upsell test and score purchases. Nothing in this change creates or launches an experiment, and no flag changes value.

| Piece | Where | What |
|---|---|---|
| Layer `monetization` | `experiments.RESERVED_LAYERS`, `database.EXPERIMENT_LAYERS` | A seventh reserved layer. Its salt is seeded at boot by `_seed_experiment_layers` (insert-if-missing; the six stored salts are untouched). No targeting rule of its own. |
| Purchase metrics | `experiments.METRIC_CATALOG`, `_PURCHASE_SOURCES` | `pro_purchase_rate`, `league_pass_purchase_rate`, `purchase_rate`: an `entitlement_granted` row whose `props.source` is in the metric's set. |
| Exposed population | `experiments._exposed_success`, `readout` | These three are scored on exposed units (below). Every other metric scores exactly as before. |
| Validation guard | `experiments.validate_spec` | `exposure_metric_requires_same_flag_keys`: a purchase-metric primary needs the same non-empty `client_config.flags` key set in every arm, control included. Runs at create, revise and launch. |
| Any metric | `readout(key, version, metric=None)`, `GET …/readout?metric=` | Default the primary. Unknown → 400 `metric_unknown` (the existing shape). A non-primary metric gets numbers, `verdict: null` and a `banner` saying why, which also says so when the population is below the minimum. |
| Draft spec | [experiment-spec.json](experiment-spec.json) | Ready to post. Not posted. |

## The purchase metrics

| Metric | Counts `props.source` | Why |
|---|---|---|
| `league_pass_purchase_rate` | `league_pass_iap` | `_product_mapping` gives every `ftf_league_*` product this source (`backend/entitlements.py:457`). An upgrade from Pro into the pass projects onto the league product (`_effective_product`, `:466`) and fires this grant (tested). |
| `pro_purchase_rate` | `apple_iap`, `founder_iap`, `season_pass_iap` | The App Store individual sources. The paywall sells only `ftf_pro_monthly` and `ftf_pro_annual` (`server._PAYWALL_PRODUCTS`), which map to `apple_iap` (`entitlements.py:459`). `founder_iap` and `season_pass_iap` have no product in the app today, so they add nothing now; they are individual App Store plans, so they would count if sold. |
| `purchase_rate` | either set | A unit counts once however many grants it has. |

Never counted:

- `stripe`: the web checkout's source (`entitlements.py:772`). It cannot come from the iOS paywall, and web sign-in was cut on 2026-11-25.
- `trial`: a valid source with no writer in the code (`git grep` finds no `grant(..., source="trial")`). An App Store free month arrives as an `INITIAL_PURCHASE` of the real product and is granted as `apple_iap` or `league_pass_iap`.
- `manual_grant`, `promo_*`, `rankset_purchase`: not purchases on the paywall.
- Tips (`ftf_tip_*`): grant nothing (`is_tip_product`; tested).

`props` is parsed in Python (`_parse_props`), so SQLite and Postgres behave the same. Props that are not a JSON object, or a `source` that is not a string, never count and never raise (tested on nine malformed forms).

## Scored on exposed units

- **Population** of an arm: its assigned units (this key and version) that have an `experiment_exposed` row whose `props.experiment` is this key and whose `props.variant` is the unit's assigned variant, at or after the unit's assignment and, once the version has ended, no later than its `ended_at` (written on the move to `stopped`). The row carries no version, so without that bound a later version's exposures under the same key would join an earlier version's population or its mismatch count. The response still gives `assigned` per arm.
- **App Review seats** (`review_world.is_review_id`) are left out of `assigned` and `n` for these metrics. The review account is a verified user (`server.py:35567` writes `users.verified_at`), so it is assigned like anyone, and App Review buys each product in the sandbox, which is what these metrics count. Its assignment and flag delivery are unchanged; assignment-scored metrics still count it.
- **Success:** an `entitlement_granted` row with a matching source at or after that unit's first exposure. The success window has no end: a purchase after the version ended, by a unit exposed during it, still counts.
- **Reads:** the assignments, then each of the two event types once (from a coarse time floor), matched in Python. No query per unit.
- **SRM** runs on the population the test uses (exposed counts), and SRM red suppresses the verdict as before.
- **No fallback to assignment.** An arm with no exposed units is named in `banner` ("No exposed units for arm(s) …") and the verdict is suppressed.
- **Variant mismatch:** an exposure row whose variant disagrees with the unit's assignment is left out and counted in `exposure_variant_mismatch` (rows, not units). It should be 0. A non-zero count means data from another version or a client bug.
- Existing metrics: unchanged numbers, pinned by `test_existing_metric_numbers_are_unchanged` (the same test passes on the merge base's `experiments.py`).

Why exposure and not assignment: assignment happens when any signed-in app fetches flags, so most assigned units never open the paywall. Counting them dilutes every arm, and the readout could not tell a dead test from a working one.

## The draft spec

[experiment-spec.json](experiment-spec.json), next to this scope. Precedent: experiment specs live in their feature's plan folder (`docs/plans/ram-mascot/experiment.md` §3-4, `docs/plans/blind-grading/lld.md` §8.2). It is a JSON file, not a block inside a page, so it can be posted as is (`curl … -d @experiment-spec.json`) and a test can load it (`test_draft_spec_is_valid_and_names_exactly_the_four_registered_upsell_keys`).

- Key `league_pass_upsell`, layer `monetization`, account unit, buckets `[0, 10000)`.
- Five arms of 2000 bp: `control` (all four flags false), `plans`, `who`, `free`, `after` (one flag true each). Every arm lists all four keys.
- Primary `league_pass_purchase_rate` (the owner can change it; it is a draft). `guardrails` lists `pro_purchase_rate` and `purchase_rate` (read them with `?metric=`); the five PFO guardrails are added on create.
- `scope.event_types`: `paywall_viewed`, `paywall_purchase_initiated`, `paywall_purchase_completed`, `paywall_purchase_failed`, `paywall_restore`, `league_upsell_viewed`, `league_upsell_chosen`. The stamp applies only to client events through `/api/events` (`analytics_ingest.py:557`); server events such as `entitlement_granted` and `league_pass_*` are never stamped, which is why the readout joins on assignment and exposure instead.
- **Targeting `{"verified": true}`.** The scope's `platform: ios` is left out, for two reasons:
  1. The stamp resolves the unit with no request headers (`experiments.stamp_for_event` → `resolve_for_unit(user_id, None)`, `experiments.py:414`), so a `platform` predicate never matches there and the stamp is silently empty (`test_platform_targeting_would_silence_the_scope_stamp`).
  2. It adds nothing to the score: only the iOS paywall writes these exposures, and the population is exposed units.
- **No app-version floor.** That is a launch-time field (the build with the pages does not exist yet). It is not needed for the score either: an older build never reads the four keys, so it writes no exposure and its users fall out of every arm alike. Adding `app_version_gte` at launch would silence the stamp in the same way as `platform`.

**Is `verified` the gate's "verified session"?** Not exactly, but the exposed population is the same.

- `verified` in targeting is `users.verified_at` set (`experiments.py:267`): someone once proved control of this id. `accounts.mark_user_verified` writes it each time a session is verified (Sleeper, Apple, Google, account-only `acct_` keys).
- The gate needs this session to be verified (`mobile/src/utils/leagueUpsell.ts:98`, from the server's `session_verified`, `state/subscriptionSession.ts:39-45`).
- The gap: an unverified, username-only session can name a verified user's id (`server.py:3080-3092`: unverified sessions exist, they just cannot read or write private state). The flags route assigns it on the account unit anyway (`server.py:37051-37053`; it does not check `verified`). But `/api/events` keys an unverified session's events to `device:<id>` (`server.py:17694-17696`, `analytics_ingest.py:435`), so its exposures never pair with the account assignment (tested). The gate is shut for that session too.
- So `verified: true` keeps never-verified accounts out of the assignment table, and the exposed population is verified sessions only. Kept.

## Traces

### 1. Identity: one id from flags to exposure to purchase

**Verified by running code** (`test_identity_one_id_from_flags_to_exposure_to_purchase`): with the draft spec launched through the admin routes, a verified session's `GET /api/feature-flags` assigns the session's `user_id`; `experiment_exposed` posted to `/api/events` with that token lands under the same id; a RevenueCat `INITIAL_PURCHASE` of `ftf_league_annual` posted to `/api/billing/revenuecat/webhook` (`app_user_id` and `aliases` = that id, `environment: PRODUCTION`, `period_type: TRIAL`) grants under the same id; the readout shows `n=1, success=1` in that arm for `league_pass_purchase_rate` and `success=0` for `pro_purchase_rate`.

**Read, not run (the app side):**

- Flags route account unit = `_sessions[token]["user_id"]` (`backend/server.py:37051-37053`).
- Events route user = the same session's `user_id` when verified (`server.py:17694-17696`).
- RevenueCat's `appUserID` is the session working key: `purchasesIdentityTarget` returns `s.user.user_id` for a verified session (`mobile/src/state/subscriptionSession.ts:52`), and `initPurchases` configures or logs in with it (`mobile/src/api/purchases.ts:223`, `:235`). The paywall purchases with that id (`PaywallScreen.tsx:460`).
- The webhook passes `app_user_id` and `aliases` (`server.py:44579-44585`); `resolve_rc_identity` takes the first known working key, `app_user_id` first (`entitlements.py:167`, `:595`); `grant()` records `entitlement_granted` under it (`entitlements.py:377`).

Conclusion: the ids match. The scoring works.

### 2. Timing: when a signed-in app first gets account overlays

**Read, not run:**

- At cold start the app fetches flags once, detached (`mobile/App.tsx:187`), through `api.get`, which sends the stored session token (`mobile/src/api/client.ts:765`). So a user signed in from an earlier launch gets account overlays on that fetch.
- There is no flag fetch on sign-in: `revalidateFlags` is called only from `App.tsx` and `state/testProfile.ts` (`git grep`). Someone who signs in during a launch gets account overlays at the next cold start, or at a foreground resume 30 minutes after the last fetch (`App.tsx:254`, `state/useFeatureFlags.ts:49`, `:244`).
- The flags and events routes read `_sessions` from memory only (`server.py:2821`, "analytics-only best-effort lookups stay memory-only"). Right after a deploy the boot flag fetch can reach the server before `revalidateSession` restores the session, and then gets no account overlay that launch.
- Exposure: `useFlag` calls `noteFlagConsumed`, which emits only for a key with provenance from the last successful fetch (`useFeatureFlags.ts:260-263`, `api/flags.ts:93`, `:99`), once per key per JS session.
- Exposure lands before the purchase: the event queue flushes every 10 s and when the app goes `inactive` or `background` (`mobile/src/api/events.ts:152`, `:155`). Apple's purchase sheet makes the app inactive, so the exposure is sent as the sheet opens. A failed send (offline, backoff) can land it after the grant; that purchase is then not counted.

Conclusion: the scoring works. A user whose app has no account overlay that launch sees today's paywall (flags off) and writes no exposure, so they fall out of every arm alike: smaller samples, no bias between arms.

### 3. The limits of `entitlement_granted` as the purchase signal

**Verified by running code** (through the webhook route, `test_limit_*` and two more tests):

| Claim | Holds? | Where |
|---|---|---|
| Fires only on a user's first grant of a product per lane; a re-subscribe to the same product updates the row and fires nothing | **Yes.** `INITIAL_PURCHASE`, `EXPIRATION`, a second `INITIAL_PURCHASE`, `RENEWAL` of `ftf_pro_annual` → one grant | `entitlements.py:790` (update) and `:797` (grant only when no row) |
| Fires for sandbox purchases too | **Yes.** A sandbox purchase grants in the sandbox lane; a later production purchase of the same product grants again in its own lane | `_is_sandbox` `:541`, `_lane` |
| A free-month start counts | **Yes.** `INITIAL_PURCHASE` with `period_type: TRIAL` grants `apple_iap` | `:797` |
| (added) An upgrade from Pro to the league pass counts as a league purchase | **Yes.** `PRODUCT_CHANGE` with `new_product_id: ftf_league_annual` grants `league_pass_iap` | `_effective_product` `:466` |
| (added) Tips count as nothing | **Yes.** No grant | `is_tip_product` |

Consequences for reading the results: a lapsed subscriber who buys the same product again is not counted (so the metric is "first purchase of this product"); a TestFlight tester in the experiment adds sandbox purchases to their arm, and nothing on the event marks them (its props are exactly the three; the ledger's `subscription_events.payload.environment` does); a free-month start is a start, not a payment, and a cancellation in the free month is not seen. These are in the readout's `exposure_note` too.

The league pass covers a whole league, and the test assigns users, not leagues. A pass bought in one arm takes that buyer's league mates out of the market in every arm. At small numbers this cannot be measured, so only large differences mean anything.

## Before launch (not part of this change)

1. The upsell gate needs `monetize.paywall` and `monetize.league_pass` on (`utils/leagueUpsell.ts:97`); the spec does not overlay them. Their defaults in `config/features.json` are false, but production can set flags through `FTF_FLAGS`, so the live values are whatever `GET /api/feature-flags` reports. Read it before launch.
2. The App Review account is a verified user, so it is assigned to an arm like anyone else, and a reviewer has a four-in-five chance of seeing a test page. Its purchases are left out of the score. Whether a reviewer should see a test page is the owner's call at launch.
3. The D-290 open items 1-5 (wording review, page A's disclosure, R30, page C's "free", page D after the welcome).
4. A build that ships the pages, and its version as `app_version_gte` if the owner wants a floor (it silences the stamp; see above).
5. Post the spec (`POST /api/admin/experiments`), then launch (`/transition` to `running`). Read with `GET …/readout` and `?metric=pro_purchase_rate`, `?metric=purchase_rate`.
6. The `monetization` salt is derived at the first boot that sees the layer, from `EXPERIMENT_SALT_KEY` if it is set then (`database._layer_salt`). `reseed-layers` cannot change it later, because other layers already hold assignments. Whether the key is set on Render was not checked (production is not read in this change).

---

## 1. Analytics scope

- [x] **(b) Existing events cover it.** `experiment_exposed` (client, registered, props `experiment`, `variant`, `key`) says who saw the paywall in which arm; `entitlement_granted` (server, props `entitlement`, `source`, `expires_at`) says who bought what. No new event, no taxonomy change.

## 2. Schema & flag scope

- New/changed tables or columns: none. `experiment_layers` gains one seeded row (`monetization`) at boot through the existing `_seed_experiment_layers()`; no migration. `docs/data-dictionary.md` names the layer.
- New/changed feature flags: none. No flag changes value.
- New env vars / `model_config` keys: none. Rollback: revert; an experiment in the layer can be stopped through the admin route.

## 3. Evidence scope

- [ ] **Structural guard:** n/a, no mobile change.
- [x] **Unit tests:** `backend/tests/test_league_upsell_experiment.py` (61 tests): the layer (both lists, the boot seed beside six stored salts, launch beside full-range rollouts in all six other layers); the metrics and the exposed population; malformed props; ordering; version and variant matching, including a later version's exposures kept out of an ended one; App Review seats left out; SRM on the exposed population; no-exposure arms; the existing-metric pin; `?metric=` (and its below-minimum line); the guard (including `flags: {}` in every arm); the draft spec; the identity trace end to end; the `entitlement_granted` limits.
- [x] **Code-walk proof:** the three traces above.
- [ ] **Manual TestFlight checklist — WAIVED:** backend only; nothing is launched. The launch steps are listed above for the operator.
- `testID`s added/renamed: none.

## 4. Docs scope

| Doc | Updated? | Section / reason n/a |
|---|---|---|
| `docs/api-reference.md` | updated | Experiments rows: the `monetization` layer, the new 400, `?metric=`, the purchase metrics and their response fields |
| `living-memory/LLD.md` | n/a | no schema, route or invariant convention changed; the readout keeps its route and gains an optional parameter |
| `docs/architecture.md` | n/a | no module or data flow added; the readout reads two existing event types |
| `living-memory/HLD.md` | n/a | no new module, client or major flow |
| `docs/cross-client-invariants.md` | n/a | no shared constant or enum added; the SKU-to-source table (Monetization) already lists the sources |
| `docs/glossary.md` | updated | "Exposure-scored metric" |
| `DECISIONS.md` | updated | D-291 |
| `docs/data-dictionary.md` | updated | `experiment_layers` |
| `docs/plans/analytics-platform/lld.md`, `prd.md`, `docs/business/analytics/2026-07-17-experimentation-framework.md`, `.claude/skills/an-experiment/SKILL.md` | updated | the layer list; the lld's error list and readout row |
| [scope.md](scope.md) | updated | "Next change" points here |

## 5. Ship gate declaration

- **CI green:** backend tests (this change touches no mobile code).
- **Evidence recorded:** `living-memory/TEST_LEDGER.md` (2026-11-30, upsell experiment entry).
- **TestFlight verification:** none for this change.
- Express lane declared: no.
