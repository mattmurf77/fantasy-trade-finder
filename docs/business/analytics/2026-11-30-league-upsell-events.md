# Tracking-plan addendum — League pass upsell test pages

**Date:** 2026-11-30 · **Status:** registered on `feat/league-pass-upsell-test` in the same commit as the app's emitters; the pages are behind flags `monetize.lp_upsell_plans | _who | _free | _after`, all off, so nothing fires yet. **Update 2026-12-01 (D-292):** the four flags are on by default, so these events fire for every paywall view that passes the shared gate. `source` rules unchanged.
**Parent:** [2026-07-17-tracking-plan-v2.md](2026-07-17-tracking-plan-v2.md)
**Origin:** [../../plans/monetization/league-pass-upsell/scope.md](../../plans/monetization/league-pass-upsell/scope.md) · D-290
**Registries touched:** `backend/analytics_taxonomy.py` (`ALLOWED_CLIENT_EVENTS`, `CLIENT_EVENT_PROPS`, and the `paywall_*` `source` comment) and `backend/analytics_queries.py` (`NON_INTENT_EVENTS`). **Not** `FUNNEL_CRITICAL`, **not** `SERVER_FIRED_EVENTS`. Pinned by `backend/tests/test_analytics_taxonomy_league_upsell.py` and `mobile/tests/check-league-upsell.js` (section 6).

Mobile only. No price, currency, product price, league id or league name in any prop. `page` names the four test pages: `plans` (A, the paywall with three plan rows), `who` (B), `free` (C), `after` (D).

## The events

| Event | Class | Fires when | Props (allowed values) |
|---|---|---|---|
| `league_upsell_viewed` (new) | **non-intent** (an impression the user did not ask for, the `paywall_viewed` class) | page A renders on the paywall (once per paywall view); a step page B, C or D appears | `page` ∈ `plans` \| `who` \| `free` \| `after`; `source` = the paywall's entry point (the closed `paywall_viewed` `source` set) |
| `league_upsell_chosen` (new) | **non-intent** (a choice inside the purchase funnel, measured against the server's grant row like the `paywall_*` echoes) | a page's choice: B / C Continue, See the league pass, Continue with the plan, the close control or a swipe-down; A's button; D's two buttons and its close | `page` as above; `choice` ∈ `pro` \| `league` \| `close` |
| `paywall_purchase_initiated` / `_completed` / `_failed` (existing) | non-intent | unchanged | `source` gains `upsell_plans` \| `upsell_who` \| `upsell_free` \| `upsell_after` when an upsell page led to the purchase: LeaguePass opened from a page, or the paywall's own purchase resumed from B or C. Otherwise the paywall's entry point, as today |

## Questions they answer

- Per page, how many paywall viewers saw it and what they chose (`league_upsell_viewed` → `league_upsell_chosen` by `page`, `choice`).
- Which page led to a league pass or a Pro purchase (`paywall_purchase_completed` by `source`), reconciled against the server's `entitlement_granted` and `league_pass_bound`.
- How the paywall was opened for a purchase a page led to (`league_upsell_viewed.source` in the same session).
- Arm comparison in a future experiment: `experiment_exposed` fires when the paywall reads the flags (every arm, at paywall view), the right denominator for comparing arms. The experiment itself, its layer and its purchase metrics are the next change (scope §Next).
