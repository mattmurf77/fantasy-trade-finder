# Cross-Client Invariants

Things that **must** stay in sync across backend, web, mobile, and the extension. Drift here = clients disagree silently. Update *all* listed locations together.

Owner generation identities are `owner_v1` and `owner_v2_bilateral`. Native
`TradesScreen` must honor server recommendation rank for both when selecting the
featured idea; do not substitute largest market gain. Wire normalizers retain
`model_arm`, `generator_version` and ordering fields, never private counterparty
boards or suitability evidence. New-arm native compatibility begins with 1.17.4.

---

## Current-only trade delivery protocol (2026-11-05)

Backend `server.py`, web model kickoff/status consumers and mobile
`api/trades.ts` share these exact names:

| Wire name | Required meaning |
|---|---|
| `X-FTF-Current-Only: 1` | Opt into current-input validation; auth/entitlements still decide access. |
| `current_validated: true` | Explicit protocol acknowledgement; required before adopting any nonempty model page. Empty pending responses can acknowledge the protocol without supplying recommendations. |
| `ranked_prefix_ready: true` | A nonempty current `running` response is the exact durably published, fully ranked owner prefix. A current `complete` response needs no prefix marker. |
| `409`, `error: trade_snapshot_changed` | Discard obsolete held supply and use the existing bounded fresh-generate recovery; never display the refused page. |

Strict clients withhold other running cards and keep their next visible cursor at
the first unseen card. Old servers ignoring the header cannot satisfy the explicit
acknowledgement. Device blobs without the new protocol proof do not qualify. P2
requests retain `job_id` with `deck` for established page-store-off fallback.
Organic deferred evidence cannot claim a committed prefix. No recommendation cap,
rank policy, owner data disclosure or price changes follow from these fields.

## Tier keys, labels & color tokens

**Owner contracts (D-185, 2026-09-05):** trade/disposition feedback can reorder within a player's tier but cannot cross it, even cumulatively or after persisted replay. Ranking-service replay fixes the tier bounds after deliberate ranking actions and before the full indirect-feedback sequence. Explicit ranking workflows have equal authority; absent input is not an opinion. Personal tiers define requested Tier up / Same value direction; market value still prices package companions. None of this changes the tier enum, colors or API label vocabulary, and Elo remains internal. These contracts do not authorize new counterparty tier disclosure. Search continuity implementation scope is [owner-contracts](plans/owner-contracts/scope.md).

**The tier taxonomy is the 8-tier pick-value ladder (2026-07-12, feedback #117/#118; supersedes the 2026-07-11 six):** tier keys/labels read directly in draft-pick terms — a tier says what a player in it is worth in the Pick Anchor wizard's vocabulary. The 2026-07-11 keys `firsts_2plus` and `bench` are retired (`firsts_2` and `waivers` replace them; `apply_tiers` no-ops unknown keys so stale clients sending old keys degrade safely, and `users.tier_overrides` stores raw Elo so saved boards re-bucket automatically). Keys are cross-client enums (sent verbatim in `/api/tiers/save`, served by `/api/tier-config`, `/api/extension/rankings`, `/api/anchor/save`, profile tier snapshots, `GET /api/league/power-rankings` `roster[].tier`, and — since #323 — the mock-draft payload's `picks[].tier`/`my_picks[].tier`: server-computed via `RankingService.tier_for_elo` over the consensus Elo always, `null` ⇒ the client shows NO tier — clients map the key through `TIER_LABEL`/`TierBadge` and never derive a tier themselves).

Color rule unchanged (re-canonicalized 2026-07-10 to de-collide from position colors): **tier hues must not share a hue with any position color.** Tiers are the *bright* family (Tailwind 400-level), positions the *deeper* family (500-level). Lighter same-hue accents (300/200-level borders and text on tinted dark backgrounds, as in the extension badge and web tier legend) are allowed per client, but the base identity color and rgba() tint bases must be these values. (The two hues added for the #117 top tiers: red-400 is a distinct hue family from the semantic `--neg` red-500 by the same bright-vs-deep rule that separates tier gold `#fbbf24` from `--warn` amber-500; fuchsia-400 is magenta, distinct from TE purple-500 and from tier pink `#f472b6`.)

| Tier key | Label | Color | Canonical hex | rgba tint base | Elo band [min, max] |
|---|---|---|---|---|---|
| `firsts_4plus` | 4+ 1sts | red | `#f87171` | `248,113,113` | [1927, 1972] |
| `firsts_3` | 3 1sts | fuchsia | `#e879f9` | `232,121,249` | [1869, 1922] |
| `firsts_2` | 2 1sts | gold | `#fbbf24` | `251,191,36` | [1788, 1864] |
| `first_1` | 1 1st | teal | `#2dd4bf` | `45,212,191` | [1580, 1785] |
| `second` | 2nd | sky | `#38bdf8` | `56,189,248` | [1370, 1575] |
| `third` | 3rd | pink | `#f472b6` | `244,114,182` | [1280, 1365] |
| `fourth` | 4th | lime | `#a3e635` | `163,230,53` | [1220, 1275] |
| `waivers` | FA | gray | `#7a7f96` | `122,127,150` | [1150, 1215] |

The `waivers` display label was renamed **"Waivers" → "FA"** on 2026-07-17 (label-only; the key, hex, and band are unchanged).

**Locations (colors + labels):** `mobile/src/theme/colors.ts` (`colors.tier`), `mobile/src/components/TierBadge.tsx` + `chalkline/Badge.tsx` (`TierChalkBadge`) label maps, `mobile/src/utils/tierBands.ts` (`TIERS`/`TIER_LABEL`), `web/positional-tiers.html` (inline CSS: tier-row accents, tier-assign buttons, legend swatches; JS `TIERS`/`TIER_LABELS_SHORT`), `web/profile.html` (inline `:root` vars + `TIER_ORDER`/`TIER_LABELS`), `web/style-guide.html` (badge swatches), `extension/content.css` (`.ftf-badge.ftf-tier-*`) + `extension/content.js` (`TIER_LABELS`), `backend/og_image.py` (`TIER_ORDER`/`TIER_LABELS`/`TIER_TINTS`).

Note: `web/css/styles.css` has a separate 4-level *dynasty value* badge set (`.tier-elite/.tier-high/.tier-mid/.tier-depth`) — a different taxonomy, not these tokens. Likewise `trade_service.analyze_roster_strengths`' `tier_depth` profile bins (`elite/starter/bench`, KTC-value thresholds) and the `tier_mult_*` `model_config` keys are backend-internal engine taxonomies that merely reuse the old words — they are NOT the tier enum and were deliberately left untouched by the 2026-07-11/12 ladder migrations. **That `tier_depth` taxonomy gained a wire alias and a second band mode on 2026-08-20 (#366) — see "Roster-profile depth bins" below.** `extension/popup.css` contains no tier colors. Rank-medal accents (web `.ranked-1/2/3`, mobile `PlayerCard` rank styles) use the gold/silver/neutral medal tokens, not tier tokens.

---

## Tier band Elo cutoffs

The Elo ranges that map a player into a tier. Single source of truth is `backend/tier_config.json`, served to clients via `GET /api/tier-config`; bucketing is a top-down walk assigning the first tier whose `min <= elo`.

**Banding rule (8-tier pick-value ladder, 2026-07-12):** each tier's floor is a rung of the anchor/pick Elo ladder (`GENERIC_PICK_SEEDS` + the multi-first anchor Elos — see "Pick anchor keys" below): `firsts_4plus` ≥ 1927 (just under `value_to_elo(4 × Mid 1st)` = 1927.3; its max 1972 sits just under the 5-firsts rung), `firsts_3` ≥ 1869 (just under `value_to_elo(3 × Mid 1st)` = 1869.7), `firsts_2` ≥ 1788 (just under `value_to_elo(2 × Mid 1st)` = 1788.6), `first_1` ≥ 1580 (Late 1st seed — "worth a pick in round 1"), `second` ≥ 1370 (Late 2nd), `third` ≥ 1280 (Late 3rd, max 1365), `fourth` ≥ 1220 (Late 4th), `waivers` = below 4th-round value down to 1150 (below 1150 = unranked; keeps the `no_value` anchor at Elo 1100 below every band). Because pick value is position-uniform by design, the bands are **identical across positions AND scoring formats** — the JSON keeps its per-(format, position) shape so consumers don't change, but every cell holds the same eight bands. Occupancy differs per position/format because the seed Elos differ (`data_loader.seed_elo_for_value` — the #117 recalibration: DP values map affinely onto the trade-value scale, DP 0 → Elo 1200 and DP 10000 → the 4-firsts rung ≈ 1927.3, so the OVERALL top consensus assets read ≈ 3–4 firsts and reach the top two tiers, while e.g. 1QB QBs still rarely clear a 1st — that asymmetry is the point; empty-by-default top tiers for weak positions are expected, user anchors/rankings can populate them). Occupancy + the "every anchor rung lands in the tier that carries its name" invariant are pinned by `backend/tests/test_tier_occupancy.py` against a checked-in consensus snapshot. A related invariant: `apply_reorder` (manual ranks) is a pure permutation of existing Elo values, so reorders never change tier occupancy.

**Round-2 amendment (D-084, 2026-08-19).** The `second` floor moved **1400 → 1370** and `third`'s max **1395 → 1365**, because the round-2 rungs of `GENERIC_PICK_SEEDS` were deflated **1520/1460/1400 → 1470/1400/1370**. Rationale in [docs/reviews/2026-08-19-ktc-pick-value-comparison.md](reviews/2026-08-19-ktc-pick-value-comparison.md): measured on the only scale-free basis (what player rank a pick is worth), our Mid 1st priced exactly at market (rank 65 vs a market median of 66.5) while our Mid 2nd sat at rank 119 against a median of 140.5 — 22 ranks too generous, with KeepTradeCut, FantasyCalc and DynastyProcess all agreeing once their incomparable value scales are neutralised. **The two edits are inseparable**: the Late rung of a round *is* that round's tier floor, so a seed move without the band move (or vice versa) breaks the ladder's meaning. Rounds 1, 3 and 4 were **not** touched — round 1 prices correctly, and the 3rd/4th divergence is `seed_elo_for_value` floor compression rather than a seed error (Q-019). Effect on boards: 2–5 players per (format, position) move up from `third` into `second`; `second` peaks at 32 against its ceiling of 35, pinned by `test_tier_occupancy.py`. Ordering still holds — the new Late 2nd (1370) sits above the Early 3rd seed (1360), margin narrowed from 40 Elo to 10. **These seeds are intentionally NOT config-driven**; the revert is a revert of the D-084 commit plus a redeploy (see the module note in `backend/pick_values.py`).

Saved boards need no data migration when bands change: `users.tier_overrides` stores raw Elo per player, so overrides re-bucket through the new walk on read.

**Two value↔Elo maps exist, and picking the wrong inverse is a recurring defect class (D-088, 2026-08-19).** Nothing may be band-walked until it is on the tier-band Elo scale, and there are **two** different maps onto that scale. Feeding a number to the wrong one is the #263 bug class, and it has now shipped twice.

| The number you hold | Scale | Invert it with | Never with |
|---|---|---|---|
| `draft_picks.pool_value`, `pick_pool_value(...)`, any `/api/trade/evaluate` `value`, `total_value`, evener `value` | **engine value** (`elo_to_value` units — `1000·e^{0.005(elo−1500)}`, floor ≈ 223) | `trade_service.value_to_elo` | `seed_elo_for_value` |
| DynastyProcess `value_1qb` / `value_2qb`, `files/values.csv` `pos == "PICK"` rows, anything read off a DP CSV | **DP consensus** (raw 0–10000) | `data_loader.seed_elo_for_value` | `value_to_elo` |

The two maps agree at **exactly one point, Elo 1548.0**, and diverge in both directions — so a mistake is silent near a mid-1st and grows the cheaper the asset. Using `seed_elo_for_value` on an engine value inflates: a Mid 3rd (Elo 1320) reads 1383.5, a Mid 4th (1240) reads 1339.3, a Late 4th (1220) reads 1329.5. That is what made a current-year 3rd badge `second` on `GET /api/league/picks` after D-084 moved the `second` floor to 1370. Full derivation: [docs/reviews/2026-08-19-pick-badge-scale.md](reviews/2026-08-19-pick-badge-scale.md).

**The invariant to test against, in either direction:** a CURRENT-year pick of round R **priced on the LADDER** must badge exactly where `GENERIC_PICK_SEEDS[(R, "Mid")]` sits, because `tier_config.json`'s `_calibration` *defines* the band floors as those rungs. That is a property of `pick_pool_value` and D-148 did not touch it — but since D-148 the surfaces serve the MARKET price, so the identity is pinned at the function level and the route is pinned against the canonical band walk over whatever it served: `backend/tests/test_league_picks_tier.py::test_the_d088_inverse_identity_is_still_the_one_this_route_uses`.

**Clients never re-derive a tier from a value.** Every tier on the wire is server-computed through `RankingService.tier_for_elo`; the mirrors below exist only as pre-fetch fallbacks for the *bands*, never as a place to redo this conversion.

Since #313, `1qb_ppr` QB **seed values** are compressed so no quarterback seeds above the `first_1` band (`qb_1qb_cap_elo`, default 1785). The **bands themselves are unchanged and remain position- and format-uniform** — the cap is applied in value space at pool build, so every client's tier walk (`mobile/src/utils/tierBands.ts`, the extension badge, `RankingService.tier_for_elo`) stays a single shared ladder with no per-position fork.

**Locations:** `backend/tier_config.json` (canonical), `backend/ranking_service.py` (`ORDERED_TIERS` / `tier_bands_for` / `tier_for_elo` / `apply_tiers`), `mobile/src/utils/tierBands.ts` (offline fallback mirror — keep in sync), `web/positional-tiers.html` (fallback `TIER_CONFIG` mirror), `web/js/app.js` (`_eloToTierLabel` floor mirror), `extension` badge (consumes the backend walk).

---

## Roster-profile depth bins (`tier_depth`) — #366, 2026-08-20

**This is NOT the tier enum above.** It is `trade_service.analyze_roster_strengths`' own
three-bin roster profile, and the two taxonomies merely reuse two of the same English words.
Nothing here maps to a tier key, a tier color, or an Elo band, and no client may render a
`tier_depth` bin with a `TierBadge`.

The bins are a **disjoint partition** — every counted player lands in exactly one. Nothing
non-disjoint may be added to `tier_depth[pos]` (which is why the handcuff overlay below is a
separate top-level key).

### Wire keys, and the `bench` → `replacement` alias

| Wire key | Present when | Meaning |
|---|---|---|
| `elite` / `starter` / `bench` | **always**, at every flag setting | the three bins as they have always shipped |
| `replacement` | only when `trade.position_tiers` is ON | **an alias of `bench` — identical count**, carrying the word feedback #366 asked for |

`bench` was **not renamed**, deliberately. A rename would have broken every client older than
this change, including the shipped TestFlight build; both keys ship instead. **Clients read
`replacement ?? bench`** — reading `replacement` alone renders a hole against a flag-off
backend, and that pair is pinned by `mobile/tests/check-team-review-depth.js`. The user-facing
LABEL is "Replacement" at all times; the word "bench" is never shown.

### The two band modes, and `tier_basis`

| Mode | When | Cut on |
|---|---|---|
| `absolute` (legacy) | `trade.position_tiers` OFF, **or** the pool is too thin at that position | `dynasty_value`: elite ≥ 4000, starter ≥ 1500, bench ≥ 500 |
| `position_relative` | flag ON and the pool is real | rank **within the position** |

The absolute cuts are position-blind and are really a cut on Sleeper's **overall
`search_rank`** — `dynasty_value(p) = ktc_max·e^(−ktc_k·(search_rank−1))` is monotone in it, so
4000/1500/500 mean "overall ≤ 73 / ≤ 151 / ≤ 238". Against the live pool that admits 33 elite
RBs, 33 elite WRs, 17 elite QBs and **7** elite TEs: one word, four meanings. That is the
defect #366 reported.

The positional cuts, derived from what a 12-team league starts (1 QB, 2 RB, 2 WR, 1 TE;
superflex starts 2 QB) — **canonical in `trade_service._POS_TIER_CUTS`; clients never
re-derive them:**

| Band | Definition | QB (1QB) · TE | RB · WR · QB (superflex) |
|---|---|---|---|
| Elite | top **half** of the league's starting demand | ≤ 6 | ≤ 12 |
| Starter | inside **1.5×** the demand | ≤ 18 | ≤ 36 |
| Replacement | inside **2.5×** | ≤ 32 | ≤ 60 |

Below `_POS_TIER_MIN_POOL` (40) ranked players at a position, positional rank is meaningless
and that position falls back to the absolute cuts. The mode is **reported, never inferred**:
`depth.tier_basis` is `{pos: "position_relative" | "absolute"}`. Real Sleeper pools carry
313 QB / 568 RB / 1134 WR / 516 TE, so production always bands relatively.

**`trade.position_tiers` is not a display flag.** `analyze_roster_strengths` also produces
`position_needs` / `position_surplus`, consumed by `trade_gen_v2` (`:930`, `:980`) and
`trade_service` (`:3413`, `:3440`, `:4096`, `:4172`, `:4259`) — flipping it ON changes every
deck for every user. OFF, the profile is byte-identical to pre-#366
(`backend/tests/test_position_tiers.py`).

### `handcuff_rb` — the RB2 overlay (flag `trade.rb_handcuff`)

`depth.handcuff_rb` counts the caller's RBs who are the **RB2 on their NFL depth chart**:
`position == "RB"` ∧ `depth_chart_position == "RB"` ∧ `depth_chart_order == 2`, read from
Sleeper's own dump (`players.depth_chart_*`, `database.py:970-971`, re-synced every 24 h).
It is an **overlay, not a fourth bin** — an RB2 is also Elite, Starter or Replacement — so it
never appears inside `tier_depth[pos]`.

**ABSENT when the flag is off — never `0`, never `null`.** "We did not look" and "you own
none" are different claims, and the client must render them differently: it gates on key
presence and must never write `handcuff_rb ?? 0`. Coverage is partial by design (≈149 of 603
RBs sit on a chart at all); the rest are camp bodies and free agents, correctly nobody's
handcuff. The label states the fact — *"RB2 on his NFL depth chart"* — and makes no usage or
value claim, because a committee back can hold order 2.

**Locations:** `backend/trade_service.py` (`_POS_TIER_CUTS`, `_POS_TIER_CUTS_SF_QB`,
`_POS_TIER_MIN_POOL`, `_bin_player`, `_bin_player_relative`, `_is_handcuff`,
`analyze_roster_strengths` — canonical), `backend/team_review.py` (`_depth`, pass-through
only), `mobile/src/api/teamReview.ts` (`TeamReviewDepth`),
`mobile/src/screens/TeamReviewScreen.tsx` (`Depth`),
`backend/tests/test_position_tiers.py` + `mobile/tests/check-team-review-depth.js` (guards).
No web or extension surface consumes `tier_depth` — checked 2026-08-20 by
`git grep -n "tier_depth"`; `web/css/styles.css`'s `.tier-depth` class is an unrelated
dynasty-value badge, not this taxonomy.

---

## K-factors

Authoritative defaults live in `model_config` (`elo_k`, `trade_k_like`, `trade_k_pass`, `trade_k_accept`, `trade_k_decline_net`). Code reads them at runtime — don't hardcode.

| Decision | Default K |
|---|---|
| Rank (3-player) | 32 |
| Trade like | 8 |
| Trade pass | 4 |
| Trade accept | 20 |
| Trade decline (per pair) | 12 + the K that pair's like was stored with, so the net is −12 at any like K (BL-004; `trade_k_decline_net`) |

**Trade like / pass are not the final K.** Since fit-congruence weighting they are scaled at the swipe site by `fit_k_explained_mult` (0.4) or `fit_k_defying_mult` (1.0) depending on whether the swipe agrees with the user's window — so a deck pass can land at 1.6 rather than 4. The *displayed* defaults above are still the baselines; any client that shows a "signal strength" must not claim the pass K is flat. The multiplier is applied identically to the in-memory update and the persisted `swipe_decisions.k_factor` (the replay source). See [config-reference.md § Fit-congruence signal weighting](config-reference.md#fit-congruence-signal-weighting-no-flag-trade_service_default_cfg-db-seeded).

**Locations:** `backend/ranking_service.py`, `backend/trade_service.py`. If you change the defaults in `_MODEL_CONFIG_DEFAULTS`, also update [config-reference.md](config-reference.md) and any client display.

---

## Scoring format strings

Allowed values: `'1qb_ppr'`, `'sf_tep'`. Null in legacy rows is treated as `'1qb_ppr'`.

**Detection collapse convention (two buckets only):** Superflex **or** TE Premium → `'sf_tep'`; otherwise `'1qb_ppr'`. SF is the dominant value-driver, and a TEP-only league is still closer to the sf_tep board than to plain 1QB PPR. Implementations: Sleeper `server._detect_scoring_format_from_meta` (`SUPER_FLEX` slot / QB count ≥ 2; `bonus_rec_te > 0`) and MFL `mfl_service.detect_scoring_format` (#201: max startable QBs ≥ 2 from the `league` export's lineup config; TE per-reception points > WR's from the `rules` export). Any new platform detector must use the same collapse.

**Locations:** `backend/database.py` (defaults), `backend/data_loader.py`, `backend/server.py`, `backend/mfl_service.py` (detection), `mobile/src/api/league.ts`, `web/js/app.js`. Tables affected: `swipe_decisions`, `member_rankings`, `elo_history`, `user_player_skips`, `leagues.default_scoring`.

---

## Verified-via strings (account-auth P1/P2)

`users.verified_via` / session `verified_via` / `GET /api/account`: `'sleeper'`, `'apple'`, `'google'`, `'mfl_login'`, `'espn'`. NULL = never verified. `'mfl_login'` = an MFL login (`/api/mfl/auth-link`, or the MFL sign-in at `POST /api/entry/platform`); `'espn'` = the ESPN cookie-pair sign-in at `POST /api/entry/platform` (platform sign-in, 2026-10-26; its mint response also carries `verified_via`). Identity-provider strings double as `linked_identities.provider` values (`'apple'`, `'google'`, plus `'espn'` / `'mfl'` for platform sign-in — note the MFL identity provider is `'mfl'` while its `verified_via` is `'mfl_login'`).

**Locations:** `backend/accounts.py` (`PROVIDERS` = Apple/Google only; `PLATFORM_PROVIDERS` = ESPN/MFL), `backend/server.py` (auth routes, `_PLATFORM_SIGNIN_VERIFIED_VIA`), `mobile/src/api/auth.ts` (`AccountInfo` / `AccountAuthResponse` types).

---

## Decision type strings

`swipe_decisions.decision_type`: `'rank'`, `'trade'`. Hard-coded — search both before renaming.

---

## Trade-queue refusal reasons (`POST /api/trades/queue`)

The merged calculator's ✓ cell ("queue this trade for the other manager")
answers `{queued: false, reason}` when the counterparty's own preferences mean
the like would never surface in their deck. **`reason` is a closed,
low-cardinality enum and every client switches on it**, so a value added
server-side without the clients falls through to a generic "couldn't queue
that" line — the exact dishonest state the cell was left disabled to avoid
(#384, Q-029, [D-152]).

| `reason` | What refused it | Mirror-time source |
|---|---|---|
| `likes_you_off` | the mirror surface itself is dark — flag `trade.likes_you` off, or the demo league | `server._likes_you_enabled()`; `league_id != "league_demo"` guard on the injector call |
| `not_league_member` | the caller or the named counterparty is not in this league (includes queueing against yourself) | `members_by_id.get(...)` / `opp.user_id == user_id` |
| `assets_not_on_roster` | a side is no longer on the roster it must come from — includes an owned pick outside `picks_pool_cap`, which is never injected and so can never mirror | `set(their_give) <= set(opp.roster)`, `set(their_recv) <= user_roster_set` |
| `opponent_untouchable` | THEY marked a player you are asking for untouchable (#95) | `untouchable_ids & their_recv` |
| `opponent_not_interested` | THEY marked a player you are offering not-interested (#163) | `not_interested_ids & their_give` |
| `fails_fairness_floor` | the D-096 quality ladder refuses it **from their side** — the user-gain floor, directional `overpay_ok`, or `filler_ok` | `_likes_you_user_delta` / `_likes_you_package_delta` / `_likes_you_presentment_ok` |

Locations to change together:

- `backend/server.py` — `CALC_QUEUE_REASONS` (the tuple is asserted verbatim by `backend/tests/test_calc_trade_queue.py::test_the_refusal_enum_is_closed`) and `_calc_queue_mirror_reason`, whose branches are a line-for-line re-read of `_inject_likes_you_cards_impl`'s own `continue`s.
- `mobile/src/api/trades.ts` — the `CalcQueueReason` union.
- `mobile/src/screens/TradeCalculatorScreen.tsx` — `queueRefusalLine`, one toast line per value (`mobile/tests/check-calc-merged-behavior.js` 18f/18g fails on a missing case).

Web and the extension have neither the calculator nor the deck, so there is
nothing to mirror there today. `detail` is **not** part of the contract: it is
diagnostic free text (it can name player ids), no client switches on it, and it
is never an analytics property.

The client event `calc_trade_queued {queued, reason?}` carries the same six
values plus a client-only `error` for a request that never got an answer.

---

## Notification type strings

`notifications.type` (the in-app bell inbox) — **eleven values, and the failure mode is silent:**

| Value | Written by | Mobile glyph | Tap target |
|---|---|---|---|
| `trade_match` | match creation | `match` / ice | Matches |
| `trade_accepted` | match disposition | `check` / pos | Matches |
| `trade_declined` | match disposition | `x` / neg | Matches |
| `referral_joined` | session_init, first session with `invited_by` | `plus` / **flare** | League |
| `referral_activated` | referral ledger activation (FR-17/FR-19): the invitee's first stage-7 event within 14 d of `joined_at`, `growth.referral_ledger` on; inbox only (push is Phase 2) | `trade` / **flare** | Trades |
| `league_member_joined` | session_init peer fanout, **coalesced 1/league/day** | `plus` / ice | League |
| `league_member_unlocked_trades` | first board unlock | `rank` / ice | League |
| `match_expiring` | 15-min cron | `match` / warn | Matches |
| `deck_replenished` | weekly replenish job | `trade` / ice | Trades |
| `counter_offer` | **no emitter today** — mapped so it renders correctly if the kind ever ships | `swap` / ice | Matches |
| `espn_reconnect` | weekly roster sweep hitting an expired/missing stored ESPN cookie (ADR-011/YR-8) — once per credential-expiry episode, keyed on `verified_at` | `reload` / warn | League |

**Four independent consumers, no shared source.** Adding a value without updating all four produces no error, no warning and no log line — just an anonymous grey bell with a dead tap that nobody notices until someone reads the code:

| Client | Glyph | Tap |
|---|---|---|
| mobile | `ROW_GLYPHS` (`mobile/src/components/TopBar.tsx`) | `V2_*_KINDS` (`mobile/src/utils/deepLinks.ts`) |
| web | `notifTypeIcon` (`web/js/app.js`) | `clickNotif` (`web/js/app.js`) |

Pinned by `mobile/tests/check-notif-glyphs.js`, which reads all four from the real files. **Run it after touching any of them.**

⚠ **Inbox types are not push kinds.** The DB writes `trade_accepted` / `trade_declined`; the paired *pushes* are `match_accepted` / (none). Listing only the push kind in a client table is how two of the four original types shipped with a glyph and a dead tap (fixed 2026-08-13). `mobile/src/hooks/usePushNotifications.ts` handles push kinds; the inbox renderers handle these.

**An inbox row is not a push.** `_send_typed_push` has never written one. Rows are written beside a push at the call site, deliberately outside the dispatcher's prefs → bucket → cap → quiet-hours gates, all of which are statements about *interrupting* the user rather than about what belongs in a list they chose to open. `deck_replenished` is the proof: its push reaches zero users (reengagement bucket + `notif.reengagement_default_off`), and its row reaches everyone.

## Notification kinds vs. preference buckets

`notification_events_log.kind` is granular (e.g. `new_match`, `winback_dormant`, week-stamped digest kinds). Each kind maps to one of three user-facing **buckets** controlled by `notification_prefs`:

| Bucket | Toggle column | Includes kinds like… |
|---|---|---|
| `trade_matches` | `notification_prefs.trade_matches` | `new_match`, match dispositions |
| `weekly_digest` | `notification_prefs.weekly_digest` | weekly summary kinds |
| `reengagement` | `notification_prefs.reengagement` | `winback_dormant`, `deck_replenished` (F10 weekly fresh-deck push — deliberately in this bucket so `notif.reengagement_default_off` applies), similar |

Mapping lives in `get_pref_bucket()` in `backend/server.py`. **Add a new kind in two places:** the dispatcher (so it routes correctly) and `notification_events_log` consumers that filter by kind.

---

## Match bucket labels & semantics (feedback #91)

Every currently displayed match or actionable one-sided like sits in exactly **one** of two buckets, everywhere they're counted or listed. A resolved/withdrawn one-sided like may belong to neither:

| Bucket | `/api/league/summary` key | Definition | Sub/definition copy |
|---|---|---|---|
| Mutual matches | `matches_mutual` | Non-dismissed `trade_matches` rows involving the caller, **any** disposition status | `Liked by both sides` |
| Awaiting them | `matches_awaiting` | Caller's actionable one-sided likes not yet matured into a match (repeat likes of the same trade deduped; older source likes resolved by exact own/recipient passes or withdrawal do not reappear when discovery cooldown expires) | `Your like, waiting on theirs` |

A trade leaves "Awaiting them" and becomes a mutual match the moment the `trade_matches` row is created; disposition status never moves a match between buckets (see `backend/tests/test_league_summary_buckets.py`). The League tab's two Matches tiles must always equal the Matches screen's two segments. Casing follows each client's local convention (mobile sentence case "Mutual matches" / "Awaiting them"; web title-cases summary-card labels), but the wording and sub copy are shared.

The legacy `matches_pending` / `matches_accepted` keys (status-split, dismissal-blind) are still emitted for pre-1.4 clients — **do not read them in new UI.**

**Locations:** `backend/server.py` (`/api/league/summary`), `mobile/src/screens/LeagueScreen.tsx` + `mobile/src/screens/MatchesScreen.tsx`, `web/js/app.js` (`renderLeagueSummary`).

---

## Trade-card copy strings (v2 engine UI)

Shared user-facing strings rendered by both mobile and web — must stay character-identical:

| String | Shown when |
|---|---|
| `They're interested` (preceded by the Chalkline `eye` icon, not an emoji — changed from `👀 They're interested` 2026-07-02, ADR-004) | card has `likes_you: true` (likes-you pill) |
| `Fair-value idea` | card has `basis: "consensus"` (consensus label/tag) — names the PRICING BASIS, unconditional |
| the consensus-card explainer, **two states** — see § Consensus balance claim below | card has `basis: "consensus"` (mobile body text; web `title` tooltip on the tag) |
| `+ {player name} added to balance the deal` | card has a `sweetener` (Tier 3) — name interpolated from the referenced player |

**Locations:** `mobile/src/components/TradeCard.tsx`, `web/js/app.js` (search "likes-you-pill" / "consensus-tag" / "trade-sweetener").

## Counterparty-breaker objection codes — **deliberately NOT a cross-client invariant in v1** (2026-08-21, flags `trade.breaker` / `trade.breaker_narrative`)

Recorded here so the absence is a decision on the record rather than an omission. The breaker's objection-code enum (`fit_outlook`, `fit_new_weakness`, `fit_duplicate`, `value_giving`, `other_player_keep`, `roster_crunch` — see [glossary](glossary.md) and [data-dictionary § `deck_impressions`](data-dictionary.md#deck_impressions)) is a **server-internal** vocabulary in v1 and imposes **no client obligation**:

- The one user-visible artefact is the **hesitation line**, a complete sentence composed on the server (`trade_narrative.hesitation_line`, template version `brt-1`). It arrives as `breaker.sentence` and is rendered **verbatim**. Clients contribute no copy of their own — not even the "Their likely hesitation:" lead-in, which lives inside the sentence.
- **No client may switch on `breaker.code`**, map it to a label, or derive an icon, colour or ordering from it. `code` and `severity` ride the payload for inspectability and debugging only. `mobile/tests/check-breaker-card.js` asserts the mobile element reads only `sentence` — a client that starts branching on codes turns a server-internal enum into a wire contract, and that is precisely the change this row exists to make deliberate.
- **Payload presence IS the gate.** The server serializes the `breaker` object only for a card that actually narrated, so the client re-checks no flag and needs no knowledge of the dark-stamp window. Web and the extension render nothing at all in v1 and ignore the key; that is parity by omission, not drift.
- The full objection vector and `breaker_shadow` **never** leave the server (`features_json` only).

**When this row must change:** the moment any client branches on a code — a per-code icon, a filter chip, an "objections" detail sheet, or client-composed copy. At that point the enum becomes a real cross-client contract and gets a proper table here (keys, exact labels, and the rule that an unknown code degrades silently rather than rendering raw). Product outcome 1 (filter/demote the deck on a breaker verdict) is v2 and would arrive with its own scope block.

## Consensus balance claim — the 0.75 bar (D-097, 2026-08-19)

**The bar does not follow the deck window (D-266, 2026-11-14).** Flag `trade.fairness_window_v2` can lower the default threshold the app *generates* at (`fairness_on_threshold`, 0.55–0.75). `FAIRNESS_ON_THRESHOLD`, `NORMAL_LOW`, `CONSENSUS_BALANCED_MIN` and web `FAIRNESS_BALANCED_MIN` stay **0.75** with the flag in either state: a card admitted at 0.68 is shown, but it is not called balanced.

**The app may not call a trade balanced below its own definition of balanced.** Until 2026-08-19 the consensus explainer asserted `…this is a balanced trade by consensus value.` gated on `basis === 'consensus'` **alone**, with no fairness check. The app's bar for balanced is **0.75**, but the mobile fairness default flipped OFF on 2026-08-17 so the live generation floor is **0.50** and cards ship down to 0.501. Measured read-only against prod `deck_impressions` on 2026-08-19: **805 of 7,293 served consensus cards (11.0%)** carried that sentence while below the bar (band `[0.501, 0.75)`; p10 0.7302, p50 0.8590, min 0.5010, and 7,293/7,293 carried a non-NULL `fairness_score`).

**The claim is REMOVED, not replaced.** Below the bar the sub-line truncates to its true half and stops. Two character-identical strings on both clients, keyed on `fairness_score`:

| `fairness_score` | String |
|---|---|
| `>= 0.75` | `This league-mate hasn't ranked players yet — this is a balanced trade by consensus value.` |
| `< 0.75`, or absent / non-finite | `This league-mate hasn't ranked players yet.` |

Three rules that are not negotiable:

- **No replacement prose below the bar** (operator, 2026-08-19). The card already renders `TradeValueBar` with `give_value` / `receive_value` / `favors` / `gap` — direction *and* magnitude are on screen from the component whose own comment calls it the universal value verdict. A sentence about value here would restate the bar. This also settles the directional-wording question ("leans your way" / "leans theirs"): it is duplication, and on web it would additionally require plumbing `give_value` / `receive_value` into `web/js/app.js`, which has neither today. **Do not re-open it.**
- **The explanation half is never dropped.** `This league-mate hasn't ranked players yet` is the one thing on the card that says *why this is a fair-value idea rather than a divergence card*. Nothing else conveys it, so the fix truncates — it does not hide the line.
- **Fail-safe direction is DOWN.** Unknown fairness renders the truncated string, never the balanced claim. Both clients compute `balanced` as a single conjunct (`typeof === 'number' && Number.isFinite(…) && … >= 0.75`), so this is structural rather than merely tested. `Number.isFinite`, **not** the coercing global `isFinite` — `isFinite('0.9')` is `true` and a stringified payload would then compare as a string.

**The 0.75 threshold is a constant, not a server knob** — matching the two constants it mirrors. It is the *definition* of balanced, deliberately **not** the generation floor (which is 0.50 today and moves with the fairness toggle). Four spellings of the same number, all pinned to each other by `mobile/tests/check-consensus-balance-claim.js` §2:

| Spelling | Location |
|---|---|
| `NORMAL_LOW` | `mobile/src/utils/tradePresentation.ts` (canonical for mobile) |
| `FAIRNESS_ON_THRESHOLD` | `mobile/src/api/tradePregen.ts` (the `fairness_threshold` sent to the generator in balanced mode) |
| `CONSENSUS_BALANCED_MIN` | `mobile/src/utils/consensusNote.ts` — **re-exports** `NORMAL_LOW`, never redeclares it |
| `FAIRNESS_BALANCED_MIN` | `web/js/app.js` — the one unavoidable literal (vanilla JS, no import from TS) |

**Locations to update together:** `mobile/src/utils/consensusNote.ts` (the only place the copy is authored), `mobile/src/components/TradeCard.tsx` (renders `note.label` / `note.body`), `web/js/app.js` (`consensus-tag` tooltip + `FAIRNESS_BALANCED_MIN`), and this table. Guard: `npm run test:consensus-balance-claim` in `mobile/` — §3 **reconstructs both web strings from web source and compares them byte for byte** against the mobile module's output, so it catches wording drift, not just a missing gate.

## Fairness meter semantics

`fairness_score` is serialized as a float in `[0, 1]` on every trade card (consensus package-value ratio, lesser/greater). The **web** still renders it as a percent: `Math.round(fairness * 100)` driving a 0–100% meter (do **not** rescale server-side). **Mobile (1.10.0+) no longer renders `fairness_score`** on the deck — it renders the pick-denominated value bar (below) instead. `fairness_score` stays serialized (web meter + `trade_narrative` still read it).

**Locations:** `backend/server.py` (`trade_card_to_dict`), `web/js/app.js` fairness meter.

> **Known scale bug — [G-070](../living-memory/GOTCHAS.md) (found 2026-09-04, not fixed).** A likes-you **synthesized** card (`likes_you` true, `basis` `consensus`, `mismatch_score` 0.0) computes `fairness_score` from **summed raw Elo**, not from `package_value_v2` in value space like every other path. Elo is a log scale, so the ratio compresses toward 1.0 — an observed card read `0.851` against its own `give_value`/`receive_value` of 704.7 / 2459.6 (true ratio **0.29**). The card's value bar is correct; only this scalar is on the wrong scale. Exclude that class from any `fairness_score` aggregate, or read `deck_impressions.valuation_json.market.ratio`, which is one scale on all paths.

## Personal-market policy enum strings — **reserved, not yet on the wire** (2026-09-04)

Scope block: [personal-market-policy](plans/personal-market-policy/scope.md). Both flags (`trade.valuation_telemetry`, `trade.personal_market_policy_v1`) default OFF, and **no card payload carries any of these fields yet** — the Phase 3 client contract is specified here so the strings are fixed before a client ships against them, exactly as the breaker's objection codes were held back in v1.

| Field | Values | Meaning |
|---|---|---|
| `market_fairness` | float `[0, 1]` | The consensus market ratio the card actually cleared. **Not** `fairness_score` under a new name: it is the point ratio the hard floor was applied to, with no range-overlap rescue. |
| `value_basis` | `two_board` \| `one_board` \| `consensus` | What the card's personal math rests on. `two_board` is the only value that may be described as a mutual win. |
| `confidence_band` | `high` \| `medium` \| `low` | Which band the **weaker** of the two boards falls in (`policy_confidence_band_high` 0.66 / `policy_confidence_band_med` 0.33). Privacy-safe by construction: it reveals no counterparty value, ranking position or comparison count. |
| `opportunity_label` | `core` \| `conviction` | The deck lane. A `conviction` card must visibly state that it involves a market premium; it must never expose the opponent's precise values. |

**Server-side only, never serialized:** `policy_variant` (`legacy` / `personal_market_v1`), `trade_concept_id`, `source_like_impression_id`. The last is another user's impression id and must not reach a client.

**The banned copy** is "fairness is off". The explore control does **not** disable the guardrail — it permits qualified conviction cards down to their dynamic floor, never to 0.50 and never below `market_floor_absolute`. A label such as "Explore ranking edges" describes the behaviour; "fairness off" describes something the engine will not do.

**Locations (when Phase 3 ships):** `backend/trade_policy.PolicyResult.client_payload`, `backend/server.py` (`trade_card_to_dict`), `mobile/src/components/` trade card.

## Trade value-verdict shape (`favors` + `gap`) — the value bar

The pick-denominated **TradeValueBar** (feedback #157) is the universal trade verdict — it replaces the mobile deck's 0–1 fairness meter. It reads four fields that BOTH `POST /api/trade/evaluate` and every deck card (`/api/trades`, `/api/trades/status`, `/api/trades/liked`) now carry, built by the single shared helper `_value_verdict_payload` in `backend/server.py`:

- `favors`: enum **`give` | `receive` | `even`** — who the value leans to (`receive` = the caller/you win). `even` is set when the package point ratio ≥ 0.95. (`/api/trade/evaluate` may also return `favors: null` on a one-sided read; deck cards always have both sides.)
- `give_value` / `receive_value`: consensus package values (value space, `elo_to_value` over the seed) — the SAME numbers the calculator shows for the same players.
- `gap`: `{value, add_to: give|receive|null, firsts, pick_equivalent}` — the consensus delta in generic-pick terms; `add_to` is the LIGHTER side needing the sweetener. `null` only when one-sided; on an exactly-even trade `gap.value` is 0 and `pick_equivalent` is `null`.

Deck cards **omit** all four when rebuilt from client echo (server-restart FB-46 path); clients gate the bar on `give_value`/`receive_value` being present.

**The B2 rule: when the bar reads Even** (Product P112, 11-02; the app and the share image together, from the 11-06 binary). The bar reads **Even**, with the centred nub, the even wording and no lean, when `favors` is `even` or absent, **or** when `pick_equivalent` is null and `|gap.firsts|` < 1. That last case is the server's negligible floor: under half the smallest generic pick, 0.058 firsts today. A null pick above that range (over 1.25 of the largest pick) is "≈ N mid 1sts", always ≥ 1 first. A lean with a pick label leans, however small.
- **App:** `TradeValueBar.tsx` `valueBarIsEven`, also used by the deck card's VoiceOver summary (`TradesScreen.tsx` `tradeA11ySummary`), pinned by `mobile/tests/check-value-bar-b2.js`.
- **Share image:** the same rule (#564, league-eng); there B3 is "About even in value".
- **Update both together.**

**The ±2nd landmark** sits at the Mid 2nd / Mid 1st value ratio over `GENERIC_PICK_SEEDS` (`elo_to_value`). That's **0.287** today: mobile `TradeValueBar.tsx` `SECOND_IN_FIRSTS`, and the web landing miniature's 35.65% / 64.35% (`web/css/styles.css` `.lp-market-*`). The share card's bar computes the same ratio server-side (#564). `backend/tests/test_value_bar_scale.py` pins the app constant to the seeds; it had drifted to 0.57, which put a fill reading "≈ a Late 1st" on the "2nd" tick.

**Locations to update together:** `backend/server.py` (`_value_verdict_payload`, `trade_evaluate_route`, `trade_card_to_dict`, `_consensus_pricing` / `_consensus_verdict` (shared by evaluate and the share card), `_share_value_snapshot` (at share time), `_value_bar_from_snapshot` (at view, which never prices)), the card-construction sites in `backend/trade_service.py` + `backend/trade_optimizer.py` (stamp `give_value`/`receive_value`), `backend/database.py` (`trade_share_tokens.value_snapshot`, `shared_packages.value_snapshot`; see `docs/data-dictionary.md`), `backend/og_image.py` (`_draw_value_bar`, `value_bar_label`, `valid_second_in_firsts`, `SEMANTIC_POS` / `SEMANTIC_WARN` / `ICE_BASE` = the app's pos/warn/ice fill mapping), `mobile/src/components/TradeValueBar.tsx` + `TradeCard.tsx`, `mobile/src/api/trades.ts` + `mobile/src/api/calc.ts` + `mobile/src/shared/types.ts`.

The og share card draws this verdict with side-neutral words (marketing addendum 14) from a stored share-time snapshot. Its ±2nd ticks come from the snapshot's required `second_in_firsts`, with no default fraction; a snapshot without one draws no bar.

---

## Playoff outlook bands (#169, flag `outlook.odds`)

The **only** permitted rendering of `GET /api/league/outlook`'s `teams[].odds.playoff_pct`. The band is a data encoding by the same rule that governs tier colors — a client must read these keys, thresholds and colors, never re-derive them.

| Band key | Label | Threshold on `playoff_pct` (0..1) | Color token | Canonical hex |
|---|---|---|---|---|
| `likely` | Likely | `>= 0.65` | semantic `pos` | `#22C55E` |
| `tossup` | Toss-up | `>= 0.35` and `< 0.65` | semantic `warn` | `#F59E0B` |
| `unlikely` | Unlikely | `< 0.35` | semantic `neg` | `#EF4444` |

Bucketing is a top-down walk (first band whose floor the value clears), so the boundaries belong to the higher band: exactly `0.65` is `likely`, exactly `0.35` is `tossup`. Colors are the pos/warn/neg **semantic** tokens, not tier or position hexes; the label always ships next to the color (color alone fails a color-blind read).

**Why bands and not percentages** ([`docs/feedback/items/169-outlook-league-summary/calibration-combined-2026-08-10.md`](feedback/items/169-outlook-league-summary/calibration-combined-2026-08-10.md) §7): the engine is over-confident at the extremes — a 95% preseason call realizes 78% — and the preseason skill lower CI bound is +2.9%. Three bands are the finest granularity that evidence supports (≥0.65 buckets realize 0.60–0.78; ≤0.35 buckets realize 0.0–0.5). Two rules travel with the thresholds and are part of the invariant:

- **`meta.beta` is the two-state switch.** It clears at `completed_weeks >= 6`. Weeks 0–5 (beta true): bands and row order only, **no win-loss numbers** — a projected record is the same false-precision point estimate as a percentage in a different unit. Week 6+ (beta false): rows may add current + projected records.
- **`odds.title_pct` is unrenderable at any week, in any form.** Not a calibration judgement — an absence of skill (CI spans zero; 3 of 6 backtested league-seasons lose to a constant). It is served but never shown, banded or numeric.

A **playoff** percentage rounded to the nearest 5%, from week 6 only, is the one documented alternative to the band chip — an operator risk call on pooled (not week-stratified) calibration, not a validated result. It ships **off** (`OUTLOOK_WEEK6_PERCENT_ENABLED` in `LeagueSummaryScreen.tsx`); the 5% rounding is load-bearing if it is ever turned on.

Row **order** is a sibling encoding: a surface presenting the rows as projected standings sorts by `odds.projected_seed` ascending (ties → `playoff_pct` desc → `roster_id` asc). The payload's own ordering is by `playoff_pct`, which is nearly but not exactly the standings order.

**Locations to update together:** `mobile/src/screens/LeagueSummaryScreen.tsx` (`PLAYOFF_BAND_LIKELY_MIN` / `PLAYOFF_BAND_UNLIKELY_MAX` / `PLAYOFF_BAND_LABEL` / `PLAYOFF_BAND_COLOR` / `playoffBand`), `mobile/src/theme/chalkline.ts` (`semantic`), `mobile/src/api/league.ts` (the `odds` field notes), and — when web parity lands — `web/league-rankings.html`. Backend serves raw fractions and must stay band-agnostic.

---

## Playoff band → inferred window (#371, flag `trades.window_from_odds`, D-111)

A second, narrower encoding riding the same bands as the section above. When `trades.window_from_odds` is on and the league qualifies, the Team Review window beat's verdict is derived from the band — and the derivation is **server-side**. A client renders `window.odds.implied`; it must never map a band to a window itself, for the same reason it must never map a percentage to a band.

| `standing.outlook.band` | `window.odds.implied` |
|---|---|
| `likely` | `contender` |
| `tossup` | `not_sure` |
| `unlikely` | `rebuilder` |

Three rules travel with the map and are part of the invariant:

- **The extremes are unreachable.** `championship` and `jets` never appear, exactly as `infer_team_outlook` refuses them: a simulated 71 % does not justify α = 1.00, and those two stay reserved for self-declaration (see § Team outlook modes).
- **An unmapped band is `null`, never a silent `not_sure`.** If `playoff_band` ever gains a fourth value, the server returns `implied: null` and falls back to the roster heuristic with `odds_reason: "odds_unavailable"`. A client that defaults an unknown band to a window would invent an opinion.
- **`window.source` is the authority on which model spoke**, and `window.roster_inferred` always carries the roster heuristic's own verdict. Both ship together so the two definitions of "contender" are visible at once rather than one silently replacing the other. A client must not infer the source from whether `odds` is present — the band is also shipped when it was **refused** (preseason).

**Locations to update together:** `backend/team_review.py` (`WINDOW_FROM_BAND`, `resolve_window_from_odds`), `mobile/src/api/teamReview.ts` (`TeamReviewWindow.odds` / `.source` / `.odds_reason`), `mobile/src/screens/TeamReviewScreen.tsx` (the `Window` beat). Backend owns the mapping; no client holds a copy.

---

## Playoff chance → suggested outlook (flag `league.projection_outlook`, D-230)

A separate encoding from the two sections above. It reads the saved weekly projection (`league_projections`, model v6 since 2026-11-11: an open starting slot takes the best projected free agent or 0, so only a played starter with no recorded score makes a forecast incomplete), not the three-band `outlook.odds` simulator, and it can suggest all four outlooks.

| Playoff chance (unrounded) | `recommended_outlook` |
|---|---|
| 0 up to and including 15% | `jets` (Tanking) |
| over 15% up to and including 45% | `rebuilder` |
| over 45% up to and including 75% | `contender` |
| over 75% | `championship` (All-in) |

- **The server classifies; a client never does.** The block is `outlook_recommendation` on `GET /api/leagues/{id}/projection-runs/latest` and `window.projection` on `GET /api/league/team-review`. Clients render `recommended_outlook`, `suggestion` and `explanation` as given and round only the number they display. Comparing a rounded percentage would move teams across the 45% line.
- **45% is fixed; 15% and 75% are configuration** (`config/league_projections.json` → `outlook_recommendation`). Exactly 45% is Rebuilding; anything above it is Contender or All-in.
- **A suggestion exists only for a current, complete, current-model forecast** (`status: "available"`). Otherwise `status: "unavailable"` with a `reason`, and a client shows no prompt.
- **It suggests, it never sets.** A prompt appears only when `differs` is true, opens the existing outlook selector with the suggestion marked, and the saved outlook changes only when the user chooses. No client may write `team_outlook` from this block on its own.
- **Precedence where an outlook is suggested:** the saved outlook, then this suggestion when available, then the roster-shape reads above. In Team Review an available suggestion sets `window.inferred` and `window.source = "projection"`; `window.roster_inferred` still carries the roster verdict.
- **The number beside a suggestion is the saved projection's `playoff_probability`**, which Home and Projected standings already show as a percentage. The bands-only rule in § Playoff outlook bands governs `GET /api/league/outlook` and still holds wherever that simulator's number appears. Team Review shows the saved forecast's percentage in two places: the suggestion line on the window beat, and (2026-11-12) the standing beat's `standing.playoff_chance`, which replaced that beat's `outlook.odds` band so one review cannot contradict itself. Both read `playoff_probability`, one decimal, like Home (`check-team-review.js` 12e, 14).
- **Labels are each client's existing outlook names** (`OutlookBiasReceipt` on mobile, `OUTLOOK_META` on web). The server's sentences never name a band. Team Review has no outlook table of its own: it reads `OUTLOOK_DISPLAY_NAME` (All-in, Contending, Rebuilding, Tanking, Not sure; `check-team-review.js` 15a).

**Locations to update together:** `backend/league_projections/recommendation.py` (`REBUILDING_MAX`, `classify`, `SUGGESTIONS`), `config/league_projections.json`, `backend/team_review.py` (`resolve_window_precedence`), `mobile/src/utils/homePlayoffBanner.ts`, `mobile/src/components/home/HomePlayoffBanner.tsx`, `mobile/src/screens/TeamReviewScreen.tsx`, `web/js/league-projections.js`.

---

## Net first-round capital — `provenance` and `applied` (#365, flag `trade.outlook_net_firsts`, D-110)

`window.signals.firsts` carries the net-first-round-pick signal. Two of its fields are cross-client contracts rather than data, because both encode *absence of knowledge*, and absence of knowledge is exactly what a client is most likely to render as a confident zero.

| `provenance` | Meaning | May the client show a number as a signal? |
|---|---|---|
| `observed` | at least one round-1 pick in this league sits under an owner other than its original | yes |
| `none_traded` | round-1 rows exist, but none is recorded as having moved — **either** nobody has traded a first **or** the trade history predates capture, and the two are indistinguishable from the data | no — state both possibilities |
| `absent` | no round-1 rows for this league at all (ESPN without asserted picks, an MFL crosswalk gap, demo, unsynced) | no — state that there are no records |

- **`applied` is read, never derived.** It says whether the term actually entered `score`. It is *not* recoverable from `provenance` (the weight knob may be 0) and it is *not* recoverable from `net_share == 0` (a genuine net of zero is a real, scored signal). A client that infers it will eventually disagree with the score it is printing.
- **The counts are shown even when the term is refused.** `held` / `own_total` / `traded_away` / `acquired` are facts about the league; only their *interpretation* is withheld.
- **A NULL original owner is not a trade.** The server reads an un-attributable row as "never moved" rather than inventing a counterparty; no client should apply a different rule to any pick provenance it renders.

**Locations to update together:** `backend/trade_service.py` (`first_round_signal`), `backend/server.py` (`_first_round_ledgers`), `mobile/src/api/teamReview.ts` (`FirstsProvenance`), `mobile/src/screens/TeamReviewScreen.tsx` (the `Window` beat's firsts card).

---

## Composite window signals — `provenance`, `applied`, and the fourth refusal (#372, flag `trade.outlook_composite`, D-140)

`window.signals.starters` and `window.signals.playoff` carry the two signals #372 added. They follow the same contract as `signals.firsts` above and for the same reason: both encode *absence of knowledge*, and absence of knowledge is what a client is most likely to render as a confident zero.

| `starters.provenance` | Meaning | May the client show the index as a signal? |
|---|---|---|
| `observed` | a lineup template was known and the league has priced starter value | yes |
| `lineup_unknown` | `starters` is `None` — the platform exposes no `roster_positions` equivalent and no template was found, so there is no "starting lineup" to value | no — say we could not read it |
| `absent` | a template existed but the league's total starter value is zero (unsynced, demo) | no — say there is nothing to compare against |

| `playoff.provenance` | Meaning | May the client show the term as a signal? |
|---|---|---|
| `observed` | the band was admitted and scored | yes |
| `preseason` | a band exists and was **deliberately not used** — `completed_weeks == 0` is the simulator's weakest window (D-094) | no — show the band, state the refusal |
| `odds_unavailable` | no band at all: non-Sleeper, `outlook.odds` off, or the sim failed | no |
| `odds_disabled` | `trades.window_from_odds` is off, so we never asked | no |

- **`odds_disabled` is a fourth value and is NOT `odds_unavailable`.** "We did not ask" and "we asked and got nothing" are different claims and the card says which. It deliberately does **not** enter `window.odds_reason`'s vocabulary (`preseason` \| `odds_unavailable`), which keeps #371's field contract intact — `signals.playoff.provenance` carries this one.
- **`applied` is read, never derived**, exactly as for `firsts` — and here the trap is sharper: an exactly average starting lineup and a lineup we could not read **both index at 0**, and a genuinely even playoff team and a refused band both index at 0. Only `applied` separates them. Pinned by `test_an_unapplied_starter_signal_with_a_LOUD_index_still_scores_nothing` and `test_a_refused_playoff_term_is_absent_from_the_score_not_a_zero`, both of which hand the function a refused block with a **loud** index precisely because a test built on the helper's own (zeroed) output cannot tell a working guard from a lucky number.
- **Render `starters.index_raw`, score `starters.index`.** `index` is `index_raw` clamped to `model.starter_index_cap`, and **the cap binds on real rosters** — the FFV3 caller measures +0.82 and is scored at +0.50. A card printing `index` would tell him his starters are 50 % above the league mean when they are 82 % above: the model's number stated as the team's. Show the measurement, and name the cap only when the two differ.
- **`starters.index` is `share × num_teams − 1`, not `share − 1/num_teams`.** Same centring, rescaled so the number does not depend on league size: 0.0 is an exactly average starting lineup and +0.30 is 30 % above the league mean in a 10-team league and in a 14-team league alike. That independence is what lets one weight be correct everywhere. A client renders it; it never re-derives it from `share`.
- **`playoff.center` is shipped, not restated.** It is the midpoint of the `tossup` band (see § Playoff band above), and a client that hardcodes 0.5 drifts the day the band cuts move — the D-101 defect exactly.
- **`window.model`'s three existing weights are RE-STATED at their composite values** when `model.composite` is `true`. Under the composite `w_vet_share` is `0.40`, not `1.00`. A client that reads them is always right; one that hardcodes either value prints arithmetic that does not add up to the total beside it.
- **`window.source: "composite"` means the band was scored, not obeyed**, so `inferred == roster_inferred`. When `trade.outlook_composite` and `trades.window_from_odds` are both on, the composite **suppresses** the band→window replacement (`team_review.resolve_window_precedence`): a signal drives once or not at all.

**Locations to update together:** `backend/trade_service.py` (`starter_value_signal`, `playoff_odds_signal`, `infer_team_outlook`), `backend/team_review.py` (`resolve_window_precedence`, `_window`), `backend/server.py` (the team-review route's window wiring), `mobile/src/api/teamReview.ts` (`StarterProvenance`, `PlayoffProvenance`, `TeamReviewWindow`), `mobile/src/screens/TeamReviewScreen.tsx` (the `Window` beat).

---

## Consensus-gap direction — which list is the sell list (#367, D-100, 2026-08-20)

`GET /api/trends/consensus-gap` has **three consumers** — mobile Trends
(`TrendsScreen.tsx`), the web Trends panel (`web/js/app.js`), and
`GET /api/league/team-review`'s `divergence` beat — so the sign convention is a
cross-client encoding, not an implementation detail. It shipped inverted on one
side and is pinned here so it cannot drift back.

| List | Roster test | Comparison | Sign | Means |
|---|---|---|---|---|
| `easiest_sells` | **on** the caller's roster | league **community mean** elo | `gap = community_elo − user_elo > 0` | the market rates him above your board — selling captures the surplus |
| `easiest_buys` | **not** on the caller's roster | the **owner's** own elo | `gap = user_elo − owner_elo > 0` | you rate him above the man who has him — buying captures the discount |

**Both sides ship `gap` and `rank_gap` as POSITIVE edge magnitudes.** Clients render
`+{gap}` on both lists; a client must never infer the direction from the sign.

**The buys side compares against the OWNER, the sells side against the COMMUNITY.**
That asymmetry is deliberate — you buy from one specific person, but you sell into a
market — and it is why `easiest_buys` was correct while `easiest_sells` was not.

**Team Review field mapping** (`divergence`), which follows from the table above and
was shipped crossed:

- `higher_than_market` ← `easiest_buys` — you are higher than the market, he is not yours → **buy**
- `lower_than_market` ← `easiest_sells` — the market is higher than you, he is yours → **sell**

The consensus-seed fallback ladder obeys the same rule (`gap > 0 and not on roster`
→ buy; `gap < 0 and on roster` → sell, magnitude negated). Before D-100 the two
ladders disagreed about what the same field meant.

**Copy rule.** A client may not describe a sell list as "players you rate highly" or a
buy list as something to skip. The shipped defect was exactly this: the buy list sat
under *"Skip these — you'd be buying at a price you don't believe."*

## Deck disposition (Pass / Like) (#169)

The trade deck's disposition control pair is named **Pass / Like** — operator
decision ([`feedback/items/169-outlook-league-summary/operator-frame-decisions-2026-08-11.md`](feedback/items/169-outlook-league-summary/operator-frame-decisions-2026-08-11.md) §7 Q2).
No client introduces "Accept/Decline", "Send offer", or any third vocabulary
for this control, **in any string surface**: visible copy, testIDs, *and*
accessibility/VoiceOver labels (the pre-#169 "Accept this trade" labels were
renamed for exactly this rule).

- **testIDs:** `trades.pass-btn` / `trades.like-btn` — the cross-client names
  for the pair; Maestro flows and any future client bind to these.
- **Card ordering rule (operator, same decision record §3/§8):** the
  disposition pair sits **directly beneath the player tile section** inside
  the deck card; `TradeValueBar` sits below the pair; **any future card
  outlook/odds block mounts below `TradeValueBar`** ("value bar above the
  playoff outlook" — vacuous while no card odds block exists, binding on
  whoever designs the deferred week-6+ treatment).
- "Send in Sleeper" is a separate action (proposal transport), not a
  disposition — it keeps its own naming and placement outside this rule.

**Locations to update together:** `mobile/src/components/TradeCard.tsx`
(disposition row + a11y strings), `mobile/src/screens/TradesScreen.tsx`
(`SwipableTopCard` a11y actions), `mobile/.maestro/flows/smoke/06-trades-deck.yaml`
+ `mobile/.maestro/capture/onboarding-tour@fresh.yaml` (the flows that tap
the pair), and any future web/extension deck surface.

---

## Swipe surface enum (`POST /api/trades/swipe` `surface`) — propose-label spine, 2026-08-29

Which surface produced a like/pass disposition, recorded into the
server-fired `trade_proposed` / `match_swiped` props as `source`
(scope: [`docs/plans/three-model-bakeoff/scope-propose-label.md`](plans/three-model-bakeoff/scope-propose-label.md)).

Canonical client-declared set: `deck` · `browse` · `today` · `shop`.

- The server validates against `server._SWIPE_SURFACES`; absent or unknown
  records **null** — never a raw passthrough (the NULL-`platform` lesson:
  null means "old client", a forged string means nothing).
- `calculator` is a **server-stamped** fifth member, written only by
  `POST /api/trades/queue`'s emitter — clients never send it on the swipe
  body.
- `shop` is also **server-stamped** on the `trade_proposed` a Shop send's
  Elo half fires (#531, D-210). The propose routes write it when the
  propose body carries `source: "shop"`, which the three mobile send routers
  set only for `surface === 'shop'`. It is the same value as the Shop ✕'s
  swipe, so `props.source = 'shop'` now covers both Shop dispositions.
- Mobile senders: `TradesScreen`'s swipe mutation (`deck` — the whole
  advance() spine, including merged-canvas cell dispositions),
  `usePresentationSignals.dispatch` (`today` / `browse` by mounted screen),
  `ShopOffersBody` (`shop`).
- Analytics `user_events.screen` remains the client-fired attribution
  column; this enum exists because these two events are server-fired and
  never carry `screen`.

**Locations to update together:** `backend/server.py` (`_SWIPE_SURFACES`),
`backend/analytics_taxonomy.py` (props comment), `mobile/src/api/trades.ts`
(`SwipeSurface`), and any future web/extension swipe surface.

---

## Team outlook modes

Canonical set: `championship`, `contender`, `rebuilder`, `jets`, `not_sure`.

**Locations to update together:** `backend/trade_service.py`, `backend/database.py` (`league_preferences.team_outlook` validation), `mobile/src/screens/LeagueScreen.tsx` + `mobile/src/components/OutlookSheet.tsx`, `web/js/app.js` outlook picker, `model_config` rows storing outlook multipliers.

---

## Fit block ranks and outlook tags (WS4b, flag `trade.fit_first_copy`)

The trade card's fit block (`fit_block`, template `fit-2`) shows numbers and words other screens also show, so the rules below must hold on every surface:

- **Rank content is flag-gated (`trade.fit_position_ranks`, default off, 2026-11-11).** Operator feedback on TestFlight 186: the position-rank content is disorienting above the card and adds little beside the starting-lineup change below the value bar. Off (shipped): the block states no league rank. Every team carries `ranks: []` and `positions: []`; only reason leads (`plan_*`, `need.*`) are emitted, never `holds.*` / `shifts.*` / `flat.*` / `none.*`; a team without a reason lead is left out, its tag with it (apps 184-186 drop a team with no lead, `trades.ts` normalizer); the block is absent when neither team has one. That shape is one apps 184-186 already rendered (a team whose ranks could not be stated): tag + lead, no Before / After header, no rank text. The block's label row still reads "League rank · position value" on those builds (a literal there); from the next build it reads "Team fit" whenever no team carries `ranks` or `positions` rows, and the rank label otherwise (`TradeCard.tsx` `fitRanked`). The flag is read once per trade job (`server._fit_league_context`), which skips the position-value walk when it is off. On: everything below, byte-identical to before the flag (`test_fit_block_no_ranks.py`). The rank rules below describe the flag-on block.

- **League position rank.** A team's rank at QB/RB/WR/TE = 1 + the number of teams in the league whose summed **consensus** position value (`power_rankings.compute_power_rankings` → `teams[].positions[P].value`) is strictly greater. Tied teams share a rank. This is League rankings' drill-in chip (`LeagueSummaryScreen.tsx` `teamPosRank`). Home's position tiles (`utils/positionSplit.ts`) and Team Review (`team_review._pos_share`) rank the same values but break an exact tie by list order, so on an exact tie they can show one place lower; on every other input all four agree. Never the personal basis. Picks have no position rank.
- **The block's extra rules.** A rank move is shown as a move (in `ranks` and the lead; the rank table below shows every touched position regardless) only when the position's value changes by at least `FIT_RANK_MIN_MOVE` (5%) of the league median there (`server._position_medians`) and the rank itself changes; no ranks at all with fewer than `FIT_RANK_MIN_TEAMS` (3) teams whose players carry value. The "after" rank re-ranks the two teams' moved values against everyone else's unchanged ones. Proven equal to `compute_power_rankings` on the post-trade rosters by `test_fit_block_v3.py::test_ranks_equal_power_rankings_before_and_after_on_random_leagues`.
- **Rank text.** Ordinals, `"<POS> <before> → <after>"`, moves joined by `" · "`, in IBM Plex Mono. Direction is carried by the arrow and the numbers, never by colour. (`TradeCard.tsx` `fitRankOrdinal` / `fitRanksText`.)
- **Rank table (2026-11-11).** Each team also carries `positions`: every ranked position the trade touches for that team (a non-pick asset at QB/RB/WR/TE moving in or out), with its true rank before and after (before = after when it holds), in QB, RB, WR, TE order. That includes a rank move under the noise bar (operator, 2026-11-11: show it): the bar now governs only `ranks` and the lead, so such a team can carry a `flat.*` lead ("Little change in league rank") with an empty `ranks` above a table row such as "WR 6th 7th", and `positions` never decides whether the block is shown. When a team's `positions` is non-empty the app shows a before/after table in its place (one Before / After header for the block; per row the position, the rank before, the rank after, as ordinals in Plex Mono tabular, fixed left-aligned cells; no colour for direction) and hides a `holds.*` / `shifts.*` lead, which only restates the table; `plan_*` / `need.*` leads stay. Absent or empty `positions` (an older server, or no ranked position touched): lead + rank text as above. `v`, `lead`, `ranks` and `tag` are unchanged, so builds that predate the table render as before. (`TradeCard.tsx` `FitRankRows` / `fitLeadShown`.)
- **Outlook tag vocabulary.** `source: "declared"` (the viewer only): `championship` "All-in", `contender` "Contending", `rebuilder` "Rebuilding", `jets` "Tanking" — the app's declared-outlook names (`OutlookBiasReceipt.tsx` `OUTLOOK_DISPLAY_NAME`). `source: "roster"` (the other team always; the viewer when undeclared): `contender` "Looks contending", `rebuilder` "Looks rebuilding" — Team Review's league-mate words ("Contending teams" / "Rebuilding teams") with the deck receipt's "look" marker for an inferred outlook. A projection read (the other team only, flag `trade.partner_outlook_projection`) is sent as `source: "roster"` with the same two words, "Looks contending" / "Looks rebuilding", when that league-mate's read came from their playoff chance in the viewer's saved forecast (see "Assumed outlook of a league-mate" below). `not_sure` and no read: no tag. A league-mate's declared outlook is never a tag. Clients must accept all three `source` values; `mobile/src/api/trades.ts` (the fit block parser) and `mobile/src/shared/types.ts` (`FitBlockTeam.tag.source`) accept only `declared` | `roster` as of 2026-11-12 and drop any other tag.
- **Assumed outlook of a league-mate** (flag `trade.partner_outlook_projection`, `backend/partner_outlook.py`). Precedence per league-mate: their saved outlook (`declared`) → their playoff probability in the viewer's saved weekly forecast (`projection`), when that forecast passes `league_projections.recommendation.unusable_reason` (current, complete, current model) and their Sleeper roster maps to exactly one forecast team under `sleeper_roster.owns_roster` → the roster read (`roster`). Projection bands, two only, on the unrounded probability: at or below 45% (`recommendation.REBUILDING_MAX`) `rebuilder`, above `contender`; never `jets` or `championship` for a league-mate. The trade engine's partner input, this tag and Team Review's partner groups all read it; the tag and Team Review never show a saved outlook, so a declared league-mate shows the roster read there. **On the wire the tag's `source` stays `roster` for a projection read** (`trade_narrative.FIT_TAG_WIRE_SOURCE`): installed app builds keep a tag only for `declared` or `roster`, and the words are the same; the true source is recorded in the request evidence (`outlook_source`) and the owner proof (`outlook_read`).
- **Ranks inside a lead.** A lead with no supported reason states ranks in words ("RB stays 4th, WR stays 9th"); the server writes those ordinals itself (`trade_narrative._fit_ordinal`), by the same rule as `fitRankOrdinal`. Change one, change both.
- Clients render the server's `text` and numbers verbatim and never switch on `code`, with one exception: the code's family (`holds.` / `shifts.`) decides whether a lead hides above the rank table (`fitLeadShown`).

**Locations to update together:** `backend/trade_narrative.py` (`FIT_TAGS`, `FIT_RANK_MIN_MOVE`, `FIT_RANK_MIN_TEAMS`, `_fit_rank_rows`), `backend/server.py` (`_fit_league_context`, `_power_value_inputs`, `_position_medians`), `backend/power_rankings.py`, `mobile/src/components/TradeCard.tsx`, `mobile/src/components/OutlookBiasReceipt.tsx` (`OUTLOOK_DISPLAY_NAME`), `mobile/src/screens/LeagueSummaryScreen.tsx` (`teamPosRank`), `mobile/src/screens/TeamReviewScreen.tsx` (partners beat), `backend/partner_outlook.py` (the assumed-outlook precedence and bands), `mobile/src/api/trades.ts` (the tag `source` allowlist). Web and the extension do not render the block.

---

## Win-now season signal (`season_block`, flag `trade.season_signal`)

The card's `season_block` (version `"season-1"`) and revision 5's You-side fit-block leads are composed on the server from the frozen proof (`trade_narrative.season_block`, `SEASON_TEMPLATES`, `SEASON_FIT_TEMPLATES`). Clients print `line`, `labels[].text` and `conflict.text` verbatim and never re-derive a label, a number or a sentence:

- **Version.** Clients accept exactly `v === "season-1"` and drop the whole block otherwise (and on any malformed field).
- **Label strings.** `label` → `text`: `win_now` "Win-now piece", `cornerstone` "Cornerstone", `rebuild` "Rebuild piece" (`trade_narrative.SEASON_LABELS`). `depth` and no label print nothing; picks and unprojected players are never labelled. The printed label is the label revision 5's plan fit read (`season-labels-1`).
- **Conflict codes.** `conflict.board.above`, `conflict.board.below`, `conflict.target`, `conflict.position`, `conflict.trade_block`, `conflict.trade_away` (`SEASON_TEMPLATES`); fit-block lead codes `conflict.you`, `conflict_plan.you`, `season_win_now.you`, `season_starter.you`, `season_shed.you`. Clients switch on none of them.
- **Plan names in copy.** `championship` "All-in", `contender` "Contending", `rebuilder` "Rebuilding", `jets` "Tanking" (the outlook tag vocabulary above); "Rebuild-leaning" for a roster read in `season_shed.you`.
- **Hidden on an edited card**, as the fit block is.

**Locations to update together:** `backend/trade_narrative.py` (`SEASON_*`), `backend/season_value.py` (labels, thresholds), `mobile/src/api/trades.ts` (normalizer), `mobile/src/components/TradeCard.tsx`, `mobile/tests/check-season-signal.js`, `docs/api-reference.md` (`season_block`).


## Founders' review labels (`/api/founder/labels`, flag `founder.review`)

The founder-only label review page ([design](plans/founder-review/design.md)) shares one vocabulary and one band order between the server and the app.

- **Override vocabulary.** `cornerstone`, `win_now`, `rebuild`, `depth` — `season_value.OVERRIDE_LABELS` = `founder_review.LABELS` = mobile `utils/founderReview.LABELS`. Display names as the card's: "Cornerstone", "Win-now piece", "Rebuild piece", "Depth"; "No label" for the fifth band.
- **Band order.** `cornerstone`, `win_now`, `rebuild`, `depth`, `none` — `founder_review.BANDS` = mobile `BANDS`; the read route serves it as `bands`.
- **Scopes.** `all` (RB / WR / TE), `superflex`, `single_qb` (QB) — `season_value.OVERRIDE_SCOPES`. Server-side only: the client never sends a scope; it shows `qb_scope` as "QB labels · Superflex leagues" / "QB labels · 1-QB leagues". Superflex = a `SUPER_FLEX` slot or two or more `QB` slots (`season_value.is_superflex`, also `server._detect_scoring_format_from_meta`'s QB leg).
- **Moves (amended 2026-11-12).** Any of the four labels for any player on the page: a starter may be Rebuild or Depth, a bench player Cornerstone or Win-now, a borderline or unprojected player any label, and a mixed selection moves together (`utils/founderReview.targetsFor`: all four once anyone is selected). The stored label is the label the engine uses (`season_value.overridden_label`); `startable` never moves. "Back to the engine" is the engine's label, or the No label band for a player the engine leaves unlabelled; saving it clears the override. The server still sends `movable_to` (now always all four) on every row because builds up to 1.22.0 (187) enable their chips from it; the current client does not read it. `summary.corrections[].from` / `.to` is `"none"` for an unlabelled side.

**Locations to update together:** `backend/season_value.py` (`OVERRIDE_LABELS`, `OVERRIDE_SCOPES`, `is_superflex`), `backend/founder_review.py` (`LABELS`, `BANDS`, `movable_to` on each row), `mobile/src/utils/founderReview.ts`, `mobile/tests/check-founder-review.js` (§2 compares them).

---

## Owner trial metadata and ordering

Owner trial metadata is additive to the existing card/idea shapes:
`model_arm`, `generator_version`, `impression_id`,
`preserve_server_order: true`, `selection_coverage` (`full`/`partial`),
`selection_notice`, and a nonnegative integer `recommendation_rank`.
Normalizers must whitelist these public fields, not forward raw server objects
or private owner evidence. Preserve them through `ideaToCard`.

`preserve_server_order` applies to the **whole serving trial**, including
controls: client fairness-off sorting and session reranking may not compare
different models' local scores. Owner featured ideas use the server's global
recommendation rank, not the largest signed market gain. Legacy ordering stays
unchanged absent the marker. More Offers carries the current fairness threshold
in navigation, both requests and both cache keys; old callers default to 0.50.

Selected views require active screen, foreground app and at least 500 ms of
continuous visible exposure. Exact package/impression identity binds dwell and
responses; an edited calculator package cannot borrow the original impression.
Delayed Shop passes retain the tapped card's signal through the Undo interval.
Updates must keep `server.py`, mobile API/shared types, `ideaToCard`, selected
exposure helpers, Shop/Featured and TradesScreen consistent. Executable guards:
`check-owner-offer-signals.js` and `check-owner-trial-order.js`.

## Trade-card lane enum (phase 2, 2026-07-17)

Canonical set: `window`, `value` — the optional `lane` field on trade cards (flag `trade.lanes`; absent when the user has no declared/seeded window). `window` = the trade moves roster composition toward the user's contend/rebuild window; `value` = pure value play. Classified by `trade_service.classify_lane`; also logged in swipe `user_events` props for A/B joins.

**Display labels (#256, 2026-08-08):** `window` renders as **"Team-fit moves"** (web card chip `TEAM-FIT MOVE`), `value` as **"Value moves"** (`VALUE MOVE`). "Window" was the engine's word and read as jargon to testers; the label is presentation-only and must stay in sync across clients — the enum values and the `lane-chip--window` / `lane-chip--value` class names are unchanged. Deliberately not "Win-now moves": the `window` lane is win-now for a contender and youth+picks for a rebuilder.

**Locations to update together:** `backend/trade_service.py` (`classify_lane`, `_LANE_SIGN`), `backend/server.py` (`trade_card_to_dict` + swipe event props), `mobile/src/shared/types.ts` + `mobile/src/screens/TradesScreen.tsx` (lane filter), `web/index.html` (lane filter buttons), `web/js/app.js` `renderTrades` (`lane-chip--window` / `lane-chip--value` chips).

---

## Stud-tax mode strings (#214/#215)

Canonical set: `market` (retuned default — NULL/unknown stored values read as market), `heavy` (pre-#214 legacy adjustment math, byte-identical), `off` (no crown premium / package-depth discount; naive sums stand). Stored per user (`users.stud_tax_mode`), served by `GET/PUT /api/settings/stud-tax`, echoed by `POST /api/trade/evaluate` as `stud_tax_mode`.

**Locations to update together:** `backend/trade_service.py` (`STUD_TAX_MODES` / `STUD_TAX_DEFAULT`), `backend/database.py` (`STUD_TAX_MODES` validation + `get/set_stud_tax_mode`), `backend/server.py` (`/api/settings/stud-tax` whitelist), `mobile/src/api/calc.ts` (`StudTaxMode` union), `mobile/src/screens/SettingsScreen.tsx` (`STUD_TAX_OPTIONS` segmented control), `mobile/src/components/AdjustmentsDisclosure.tsx` (the `'off'` note).

---

## Ranking method strings

`users.ranking_method`: null, `'trio'`, `'manual'`, `'tiers'`, `'anchor'` (added 2026-07-10 with the Pick Anchor wizard + rank-home chooser), `'quickset'` (added 2026-07-12, #119 — the guided tier quick-set walk promoted to a first-class method; unlocks like `'tiers'` since it writes through `/api/tiers/save`).

**Locations:** `backend/server.py` (`/api/ranking-method` whitelist), `mobile/src/api/rankings.ts` (`setRankingMethod` union), `mobile/src/state/useSession.ts` (`RankMethodPref` — the device-local launch-routing preference), `mobile/src/navigation/TabNav.tsx` (`PREF_ROUTE` map), `mobile/src/screens/RankHomeScreen.tsx` + `mobile/src/components/SteerSlider.tsx` (the two pickers). Add a method in all of these together.

**The CONTRACT shifted on 2026-08-11 (P0-1); the string set did not.** It used to mean *"the chooser recorded the user's stated preference"*. It now means *"written at the point of USE, first-use wins"* — four save routes record it as a side effect of a successful save (`/api/tiers/save`, `/api/rank3`, `/api/rankings/reorder`, `/api/anchor/save`), and `'anchor'` is the single upgradable value (a completeness-marking tiers/quickset save may overwrite it, because `'anchor'` can never satisfy an unlock branch). Subset boards — rookie-scope tier saves, `via:'rookie_ranks'`, `via:'draft_room'` — write nothing. **This belongs here and not only in the backend docs because the value is read by two clients:** the unlock ladder in `get_rankings_progress` branches on it, and `web/js/app.js:866` reads it for truthiness. A pre-fix cohort was backfilled to `'quickset'` — see [data-dictionary § users](data-dictionary.md#users). Full rationale: [api-reference § Progress / method](api-reference.md#progress--method).

---

## `no_league` — the account-only league sentinel

`no_league` is a **shared constant**, not a league id. The backend emits it as the session's league when an authenticated account has no bound league source (`backend/server.py` `ACCOUNT_NO_LEAGUE_ID = "no_league"`, plus the two `"reason": "no_league"` responses); mobile consumes it as `NO_LEAGUE_ID` in `mobile/src/state/useSession.ts` and as the routing predicate in `mobile/src/navigation/RootNav.tsx`. It has been on the wire since account-only sign-in shipped and was documented nowhere until P0-5.

**Rules:**

- **Routing keys off the SENTINEL, never off a user flag.** Post-auth destination is decided by "is the pinned league the sentinel", not by `user.account_only` — a user who has since linked ESPN/MFL/Fleaflicker is no longer stranded and must not be re-routed. Keying off the flag would send them back to the picker forever.
- It is **never** passed to a platform API. A `GET /api/sleeper/leagues/acct_<id>`-style fetch on an account-only session proxies a synthetic id upstream: 503 `sleeper_unavailable` under the hermetic harness, `null` live (rendering as "No 2026 NFL leagues found"). See `GOTCHAS.md` G-032.
- A screen that receives it must render a **companion state**, not an empty list.

**Locations to change together:** `backend/server.py` (`ACCOUNT_NO_LEAGUE_ID`), `mobile/src/state/useSession.ts` (`NO_LEAGUE_ID`), `mobile/src/navigation/RootNav.tsx` (the relaunch predicate), `mobile/src/screens/LeaguePickerScreen.tsx` (the companion state).

---

## Sleeper roster ownership — the co-owner predicate

Sleeper rosters carry an optional `co_owners` array beside `owner_id`. **One
predicate, three implementations, and they must not drift:**

```
a roster belongs to a user  iff  user_id == owner_id  OR  user_id ∈ co_owners
```

**Locations to change together:** `backend/sleeper_roster.py` (`owns_roster` —
the reference), `mobile/src/api/sleeper.ts` (`ownsRoster`), `web/js/app.js`
(`ownsRoster`). The extension does no roster resolution.

**Rules:**

- **A co-owner is an alias, not a team.** The roster's primary `owner_id` is the
  canonical **league identity** — the key `league_members` rows carry and the id
  every "is this my team?" comparison uses. See
  [glossary § League identity](glossary.md) and [ADR-012](adr/adr-012-co-owned-roster-identity.md).
- **Exclude your own roster by `roster_id`, never by comparing owner ids.**
  `owner_id !== user_id` is true for a roster you *co-own*, which is how a
  co-manager's own team ended up in `opponent_rosters` as a trade partner.
- **An empty/None user id never matches.** An ownerless roster (`owner_id: null`
  after a manager leaves) must not resolve to a caller with no id.
- **Co-owner ids are compared as strings**, like `owner_id` everywhere else.
- **Sleeper only.** ESPN / MFL / Fleaflicker have no co-owner concept; their
  session-init builders omit `league_user_id` entirely and the backend defaults
  it to the caller.

---

## Invite URL format — a two-client contract

The invite URL is emitted by mobile (`mobile/src/components/InviteLeaguematesBanner.tsx` `buildInviteUrl`, called only from `shareInvite`) and parsed by **both** web (`web/js/app.js` `captureReferralFromUrl()`) and mobile (`mobile/src/utils/deepLinks.ts`). Two forms are accepted:

| Form | Emitted when | Parsed |
|---|---|---|
| `/?league=<league_id>&ref=<username>` | `growth.invite_join_link` **off** (today's default) | **Forever, by both clients** |
| `/app/league/join/<league_id>?ref=<username>` | `growth.invite_join_link` **on** | Web → server 302 back into form 1; mobile → Universal Link, AASA `/app/league/join/*` |

**The legacy form is parsed forever and is not deprecated.** Links already shared live in group chats, screenshots and pinned messages indefinitely; a parser removal would silently break every one of them. `ref` is optional in both forms (mobile omits it when the username is unknown — FB #239), which is why the AASA `components` matcher must match on `league` alone.

**Ordering rule:** the reader, the mobile route, the server 302 and the AASA claim are all **unflagged and ship first**; only the emitter is flagged. Apple's AASA CDN cache (~24 h) makes the reverse order actively worse than shipping nothing. See [config-reference § `growth.invite_join_link`](config-reference.md#flags-p0-remediation-2026-08-11-mobile-ux-audit-plans).

**Ledger forms (referral loop, PRD §7.2).** With `growth.referral_ledger` on, `shareInvite` mints an invite id (`POST /api/invite/token`, 2 s deadline) and the link carries `t` and **never `ref`**. A failed mint drops `t` and still omits `ref`. Flag off, the two forms above are emitted byte for byte:

| `growth.referral_ledger` | `growth.invite_join_link` | Mint | Emitted URL |
|---|---|---|---|
| on | off | ok | `/?league=<league_id>&t=<invite_id>` |
| on | off | failed | `/?league=<league_id>` |
| on | on | ok | `/app/league/join/<league_id>?t=<invite_id>` |
| on | on | failed | `/app/league/join/<league_id>` |

The AASA claims already match all four (path `/app/league/join/*`; the legacy matcher keys on `league` alone). Mobile reads `t` from both forms (`deepLinks.ts` `handleDeepLink`, `LeagueJoinScreen.tsx`); the web and server readers land with FR-9 and D-1. Both clients keep parsing `ref` forever (D-028). Pinned by `mobile/tests/check-invite-links.js`.

---

## Invite id `t` — the shape rule

The public invite id minted per share (PRD §7.1). The shape is **`^[A-Za-z0-9_-]{8,64}$`** (`INVITE_ID_RE`); the server mints 12 URL-safe characters (`secrets.token_urlsafe(9)`, 72 bits). A value outside the shape is ignored, never stored or forwarded.

| Where | Name |
|---|---|
| Links | `t` |
| API bodies and event props | `invite_id` |
| Mobile invite intent (`useSession`, 14-day TTL) | `inviteId` |
| Web localStorage | `ftf_invite_id` |

**One copy per client.** Mobile: `mobile/src/utils/inviteId.ts` (`INVITE_ID_RE`, `isInviteId`), the only definition in `mobile/src` (pinned by `mobile/tests/check-invite-links.js`). The server and web copies land with D-1 and FR-9.

**It is an identifier, not a credential (analytics addendum C3).** It names an invite and grants no access; it must never become an auth or session credential, and no event prop key carrying it may contain `token` (ingest drops such keys silently, C1). `backend/analytics_ingest.py` `_EVENT_ID_RE` happens to use the same pattern for event ids; the two are unrelated.

**Locations to change together:** `mobile/src/utils/inviteId.ts`, the server's join-route and session-init validation (D-1), web `captureReferralFromUrl()` (FR-9).

---

## Position color tokens (segmented progress bar)

| Position | Color | Canonical hex |
|---|---|---|
| QB | orange | `#f97316` |
| RB | green | `#22c55e` |
| WR | blue | `#3b82f6` |
| TE | purple | `#a855f7` |

**Locations:** `mobile/src/theme/colors.ts` (`colors.position`), `mobile/src/components/PositionChip.tsx` (rgba tint bases), `web/profile.html` (`--qb`…`--te`), `backend/og_image.py` (`POS_COLORS`, the share/unfurl card chips, which use an ink-0 label for contrast; aligned 2026-10-31, #511), plus any progress-bar component. Tier colors must not reuse these hues (see Tier color tokens above).

**Draft capital is NOT a position, and never takes a position hex (#14 FR1, reaffirmed #293/#294 2026-08-10).** Wherever a chart or bar decomposes a roster's value, the owned-pick group renders in a **neutral ink/chalk tone** — never orange/green/blue/purple — because a position hex would assert that picks are a fifth position. Mobile uses `chalk.faint` for the live segment and `ink.ink3` for its grayed-out (drill-in defocus) state (`mobile/src/screens/LeagueSummaryScreen.tsx`: `PICKS_COLOR`, `GRAY_SEGMENT.PICKS`); web's `league-rankings.html` picks segment follows the same rule. The group's label is **"Picks"** in legends and filter pills and **"Draft capital"** as a section header. Pick value is **subset- and filter-independent**: a client that offers starters/bench or position views must include the team's full `picks.value` in every one of them, so the two subsets deliberately do **not** partition the total.

**Dashed-ice tick = other-board marker (#248, 2026-08-05):** in any chart that draws bars from one value basis, a *dashed ice hairline* (ice `#56D9EC`, dashed, with an end-cap dot) overlaid on a bar marks where the **other** basis (consensus vs. the caller's board) places that entity on the *same* scale as the bars. It is a data encoding, not a decoration — do not reuse a dashed ice line over bars for anything else, and don't render the other-board marker in any other style. (The league-average line stays a dashed *chalk-dim* hairline — a different encoding, deliberately a different color.) First consumer: `mobile/src/screens/LeagueSummaryScreen.tsx` (`consTick`).

**Same-view rule for the other-board marker (#208, 2026-08-08):** the marker and
any rank-delta indicator derived from it must be computed under **exactly the
filters the bars are drawn under** (subset, position selection, basis) — a
filtered bar may never be shown beside an unfiltered tick — and the marker must
**not render at all in a view where the two bases hold identical values**. Both
halves matter: the first keeps the comparison honest, the second keeps the chart
from asserting a comparison the current view doesn't contain (a tick drawn
exactly on its own bar top, with a "rank 3/12 · rank 3/12" caption beside it).
"Identical in this view", not "identical overall" — a caller who has re-ranked
only RBs has two genuinely different boards, and the marker must still disappear
when they filter to QB. Any rank printed for the other basis is denominated by
**that basis' own entity count**, never the bars'.

---

## Pick identity on the wire — `is_pick` is authoritative, the magic string is legacy compat

**A client must never decide what is a draft pick by looking at `position` or `team`.** It reads the server's explicit flag. This section is the single statement of that rule and the register of every place it is mirrored.

**Why the inference was ever needed.** `build_universal_pool` (`backend/server.py`) stamps the 12 generic pick rungs with a **FAKE player position** — `_PICK_POS = {1:"RB", 2:"WR", 3:"TE", 4:"QB"}` — deliberately, so draft capital distributes across the trio/rank position tabs and gets ranked against players. That fake position is **load-bearing and is not changing**: it feeds tab distribution across five clients and the tier-occupancy tests. It also means a rung is *not* `position == "PICK"`; historically it was identifiable only by `team == "PICK"`.

**The canonical predicate** is `trade_service.is_pick_asset` (`backend/trade_service.py`): `position == "PICK" OR team == "PICK"`. Both arms are required — owned-pick pseudo-players (`server._owned_pick_assets`) carry `position == "PICK"`, the generic rungs carry only `team == "PICK"`. Every backend site that needs pick-ness calls this function; nothing re-implements it.

**The wire contract (B3 follow-up, 2026-08-18).** `GET /api/trade/values` serializes `is_pick` (bool, always present) directly from that predicate. It is **additive**: `_PICK_POS`, `position` and `team` are unchanged, so a client that has not migrated sees a byte-identical row apart from the new key.

| Rule | |
|---|---|
| **Authoritative** | the server-supplied boolean (`is_pick` on the wire) |
| **Legacy compat — keep, do not delete** | `position === 'PICK' \|\| team === 'PICK'` — the fallback for servers older than 2026-08-18, for responses served from the endpoint's `stale-while-revalidate` cache from before the deploy, and for pick shapes that never come from this endpoint at all (owned league picks built client-side from `/api/league/picks`; the demo calculator's mock picks) |
| **Only an EXPLICIT boolean wins** | a mapper wired against an older server hands over `undefined`; reading that as `false` re-creates the bug. Guard with `typeof … === 'boolean'`, never bare truthiness |
| **Never** | re-derive pick-ness from a name, a label, a round number, or `position` alone |

**Two shipped bugs are why this is registered here** rather than left to each client: feedback **#222** (picks leaking into the free-agent list) and the **2026-08-18 B3 sweep** (the calculator's PICK filter matched nothing — the rungs are typed RB/WR/TE/QB — while the RB/WR/TE/QB chips wrongly listed picks). Both were a client re-deriving identity the backend already knew.

**Mirror locations — every client re-derivation of pick identity.** This list did not exist before 2026-08-18, which is why the drift went uncaught. Add a row when you add a re-derivation; the goal is for every row to become "reads the server field".

| Location | Predicate | Status |
|---|---|---|
| `backend/trade_service.py` `is_pick_asset` | `position == "PICK" or team == "PICK"` | **canonical — the single source** |
| `backend/server.py` `trade_calc_values_route` | serializes `is_pick` from the canonical predicate | serves the flag |
| `backend/trade_service.py` `_pos_for_avoid` (#360) | resolves pick-ness via the canonical `is_pick_asset` **before** reading `position`, returning `"PICK"` | **reads the canonical predicate** — registered anyway, because this register exists precisely because unregistered re-derivations drifted before (#222, the 2026-08-18 B3 sweep). Note the deliberate asymmetry it creates: `_positions_ok` (the Chasing/Shopping gate, duplicated at `trade_optimizer.py` and `trade_service.py`) reads raw `position` and so treats a generic 4th-round rung as a QB; Avoiding does not. Fixing the two neighbours is a behavior change to shipped features nobody asked for and is out of scope — record, do not repair |
| `mobile/src/components/PlayerPickerModal.tsx` `isPickAsset` | server field, falling back to `pos`/`nflTeam` | **migrated** (2026-08-18) — pinned by `mobile/tests/check-picker-server-pick-flag.js` + `check-picker-pick-filter.js` |
| `mobile/src/screens/TradesScreen.tsx` `isPickAsset` (~:249) | `position === 'PICK' \|\| pick_value != null` | not migrated — different payload (`/api/trades`), uses `pick_value` |
| `mobile/src/utils/sessionRerank.ts` (~:109) | `position === 'PICK' \|\| pick_value > 0` | not migrated — ranking payload |
| `mobile/src/components/InLeagueCalculator.tsx` (~:548, :873) | `pos === 'PICK'` | not migrated — operates on client-built owned picks |
| `mobile/src/screens/TradeCalculatorScreen.tsx` (~:405) | `pos === 'PICK'` | not migrated |
| `web/js/app.js` (~:1746) | `pick_value != null` | not migrated — `/api/rankings` payload |

**Client mapper contract for the mobile calculator.** `CalcValueRow.is_pick` (`mobile/src/api/calc.ts`) maps to `CalcPlayer.isPick?: boolean` — a **separate field from** the demo-only `CalcPlayer.pick?: true`, which is set by the mock board and asserts nothing about the server. Mappers forward the server value verbatim or omit the key; they never synthesize it.

**Backend pin:** `backend/tests/test_trade_values_is_pick.py` (the flag follows the canonical predicate, is true for all 12 rungs and for owned picks, false for players including free agents, and no pre-existing field moved).

---

## Pick horizon — which draft years exist (#355, flag `picks.league_horizon`)

**No client may assume a league carries `current_season + 3` draft classes, or hardcode a year range for picks at all.** Which pick-years exist is *league state*, derived on the backend and expressed only by the rows the server actually returns.

**The rule.** A league carries exactly **`PICK_HORIZON_CLASSES` = 3 consecutive rookie classes, anchored to the first class that has not yet been drafted** (`backend/draft_status.py` `pick_horizon`). The window **rolls**: it is not an offset from the current season.

| League state | Classes carried | 2029? |
|---|---|---|
| 2026 season, rookie draft `pre_draft` / not yet held | 2026, 2027, 2028 | **no — phantom** |
| 2026 season, rookie draft `complete` | 2027, 2028, 2029 | **yes — real** |

Verified live against every prod league on 2026-08-19 ([evidence](feedback/items/355-phantom-pick-years/evidence.md)), including a positive reading — a post-draft league that genuinely holds 2029 traded picks — so both ends of the rule are pinned rather than inferred from an absence.

| Rule | |
|---|---|
| **Authoritative** | the set of pick rows the server returns (`GET /api/league/picks`, the deck payload). A client renders the years it is given |
| **Enforced** | where the grid is **WRITTEN** (`database.sync_draft_picks`), never at presentation — a pick outside the horizon that reached the candidate pool would still consume generation work and distort every score computed over that pool |
| **Widening** | a season the platform itself reports a traded pick for is existence proof and extends the window, bounded by `PICK_HORIZON_MAX_CLASSES` |
| **Unknown horizon** | degrades to the **narrowest plausible** window (reads as pre-draft), never to "no picks" — picks appear in ~55% of served cards |
| **Never** | a client-side year list, a `season <= currentYear + 3` filter, or a UI that assumes four classes |

**Per platform.** Sleeper derives the horizon as above from data already fetched (league meta + drafts + traded picks — no new network call). **MFL** enumerates the real `futureDraftPicks` export and has no phantom exposure. **ESPN** has no platform pick source at all; its picks come only from the manual assignment grid, which is `current_season + 3` by recorded operator decision and is deliberately **not** covered by this rule — see [Q-022](../living-memory/OPEN_QUESTIONS.md).

**Backend pin:** `backend/tests/test_pick_horizon.py`.

---

## Device-held first page — max age and key (200 ms path, C)

The mobile app keeps the next unseen cards of the last validated organic deck on the phone, so a Find a trade tap can render a card with no network wait (PRD #339 §10.1 approach B, AC-L1's P32 clause). The pushed deck then revalidates it with the tap's own page-1 request, and that response is authoritative.

| Constant | Value | Must match |
|---|---|---|
| `DEVICE_PAGE_MAX_AGE_S` | **300** | PRD #339 §5.1's viewer-roster bound (≤ 5 min since last confirmed). A device page renders at the tap only if `now − validated_at ≤ 300 s` on the device clock (a clock that went backwards reads as stale). Change the bound and this constant together |
| Request scope | `organic:f=<fairness_threshold, 2 dp>` | P1's page scope (#368): the organic default search only — no pins, no opponent, no intent, no `force`, never `league_demo` — keyed only when a finite threshold in 0..1 is exactly representable at two decimal places; never round a more precise request into another scope. Unknown filters or malformed pin modes never read an organic device page. Any other request never reads a device page |
| Storage key | `ftf_trade_device_page_v2:<user_id>:<league_id>:<scoring_format>` | One page per key; a league or format switch reads another key. Version 2 requires current-input acknowledgement; version 1 is not reused |
| Refresh throttle | 60 s per key | Trades focus and app foreground only, never on the tap |
| Revalidation "Updating" max | 10 s | Then the refresh-failed line (PRD §5.4 shared constraint 4) |

A page is kept only from a complete, non-error, non-"updating" response carrying P2's `deck_id`. It is discarded on the client's own rankings or preference writes (every route that calls `_invalidate_trade_jobs` for one: `/api/rank3`, `/api/tiers/save`, `/api/tiers/copy-from-format`, `/api/anchor/save`, `/api/rankings/reorder`, `/api/rankings/import-apply`, `/api/league/preferences`, `/api/league/asset-prefs`), on a scoring-format switch (`/api/scoring/switch`: the organic request names no format, so a page refreshed during the switch could hold the other format's cards), on a free-agent move (`/api/league/free-agents/move`, D1 K-F5: a completed move changes the roster, and the server saves it before answering, so the next search drops the player it dropped), on sign-out and account switch, and on any server answer for its key that can't be kept. A save of cards validated before the last such discard is refused, and a deck on screen writes back only under the key it was validated for, so a league or format switch never receives another key's cards. A route added to that server list joins `RANKING_WRITE_PATHS`.

**Locations:** `mobile/src/utils/devicePage.ts` (the constants, `devicePageScope`, `RANKING_WRITE_PATHS`, `FA_MOVE_PATH`, pinned equal to `mobile/src/api/faMove.ts`'s), `mobile/src/state/devicePageStore.ts`, P1's page scope in `backend/server.py` (#368) + the `_invalidate_trade_jobs` call sites, `mobile/tests/check-device-first-page.js`.

---

## Free-agent moves — capability enums, consent versions, codes (D1, 2026-11-01)

The 11-06 binary is built against [contract.md](plans/sleeper-fa-write/contract.md) and can't change after it ships, so these strings are fixed. The client reads **no flag**; it renders from the server's `move` capability on `GET /api/league/free-agents`.

| What | Values | Notes |
|---|---|---|
| `move.mode` | `submit` \| `handoff` \| `unsupported` | `move` absent, or any other `mode` → the client's legacy routing. The server never sends `submit` with `league_platform: null` |
| `move.league_platform` | `sleeper` \| `mfl` \| `espn` \| `null` | The league row's platform; Fleaflicker and local leagues are `null` (and `unsupported`) |
| `move.connect` | `ok` \| `not_linked` \| `expired` \| `unverified` \| `other_account` | Unknown values → the plain connect step, never Ready |
| `free_agents[i].move_kind` | `add` \| `claim` \| `null` | `null` = the server can't tell (always, until the capture answers Q8); the CTA then names an add |
| `free_agents[i].move_mode` | `handoff` (optional) | Per-row override, with `move_line` |
| Consent `copy_version` | `sleeper-roster-moves-v1` (now) \| `sleeper-roster-moves-v2` (required before claims, R15.8 D5) | Texts live **only** on the server (`backend/fa_move_copy.py`, hash-pinned); the client echoes `{copy_version, locale}` back. A wording change is a new version. Locale `en-US` |
| Move request `attempt_id` | opaque, 8–64 of `[A-Za-z0-9._-]` | UUID-shaped from the client (may be `Math.random`), never parsed as a UUID; idempotency is per (user, `attempt_id`) |
| Move request `surface` (optional) | `free_agents` \| `usage_trends` | The sheet's host; recorded on `fa_move_consent_recorded.surface`; any other value → the key is absent (never null) |
| Claim copy forms | `waiver_line` (with a drop) / `waiver_line_no_drop`; `bid_line` only when the claim has a bid; `cta_claim[_drop]` (with `{bid}`) / `cta_claim[_drop]_no_bid` | R15.1's line in its four forms, so no slot names a missing half |
| Consent block `reason` (optional) | `first` \| `lapsed` \| `version` \| `withdrawn` | Sent when the server knows it; absent → the client infers it |
| Copy templates | `{add}` `{drop}` `{bid}` `{league}` `{date}` `{name}` `{cta}` | The client fills them. `{bid}` is filled **with** its dollar sign (`$7`), so server templates never write `$`; `{date}` is a short date, no time |
| Response `status` / `result` | `complete` \| `pending`; `accepted` \| `partial` | `pending` is a claim: never "added" |
| Error codes | contract §4; platform codes are `{platform}_<suffix>` | The client maps by **suffix** (`not_linked`, `expired`, `rejected`, `unconfigured`, `write_failed`, `outcome_unknown`), so MFL and ESPN need no build. `kind` on `{p}_write_failed` is `network` \| `roster_read` (state 11, not sent) or absent (10f, the platform refused) |
| Timing | server worst case **76 s**; client timeout (76 + 15) × 1000 = 91 000 ms | 30 s preflight budget + the write path's timeouts ≤ 46 s, pinned by `test_fa_move_route.py::test_worst_case_is_a_pinned_sum` |

**Locations:** `backend/server.py` (`_fa_move_capability`, `_fa_move_core`, `platform_write_consent_route`, `FA_MOVE_SERVER_WORST_CASE_S`), `backend/fa_move_copy.py`, `backend/sleeper_write.py` (`FA_MOVE_WRITE_TIMEOUTS_S`); the claim-sheet client (11-06 binary, `faMoveGate` and the move API module).

---

## Progress gating thresholds

Minimum rank decisions per position before Trade Finder unlocks. Tracked per scoring format; result lands in `users.unlocked_formats`.

| Position | Threshold |
|---|---|
| QB | 10 |
| RB | 10 |
| WR | 10 |
| TE | 10 |

**Locations:** `backend/server.py` gating logic, each client's progress bar.

---

## Wrapped event types

`wrapped_events.event_type`: `swipe`, `trade_match`, `trade_accepted`, `trade_declined`, `tier_save`, `ranking_reorder`, `league_sync`.

---

## Trade disposition control names

The two deck controls are named **Pass** and **Like** (operator decision, 2026-08-11, taken on the #169 thread and reaffirmed for #298 — it is the same control). Not "Accept/Decline", not "Send offer". Every client uses this vocabulary in copy, in accessibility labels and in analytics:

| Concept | testID | a11y label | Glyph / colour |
|---|---|---|---|
| Pass | `trades.pass-btn` | "Pass on this trade" | `x`, `semantic.neg` |
| Like | `trades.like-btn` | "Accept this trade" | `check`, `semantic.pos` |
| Third option | — | "Queue this trade" | `plus` / `check` when queued |

Swipe right = Like, swipe left = Pass; the hint string is "Swipe right to like · Swipe left to pass". The VoiceOver custom actions on the top card mirror the two buttons exactly and share their `advance()` handler — a change to one is a change to all three, and any surface that shows a trade card must carry all three or none.

Since #169 the controls live in `TradeCard.tsx`, wired through a `disposition` prop that the host threads down; `TradesScreen` maps them to `advance('pass'|'like')`. A card mounted without that prop renders **no** disposition row at all, which is invisible to `tsc` — `mobile/tests/check-single-pin-actions.js` pins the whole chain, not the co-location.

**The a11y-label asymmetry is intentional and pre-existing:** the Like button's label is "Accept this trade" while its visible name is "Like". Do not "fix" one without the other — `docs/design/components.md` and the Maestro flows both depend on the current strings.

## Pass-reason codes (`trade_pass_reasons.reason` / `.detail`)

Closed enums, validated by `POST /api/trades/pass-reason` against `database.PASS_REASON_LAYER1` / `PASS_REASON_LAYER2`; mirrored by `mobile/src/api/declineReasons.ts` (`Layer1Code`, `Layer2Code`).

- `reason`: `value` | `fit` | `other`.
- `detail`: `value_giving` | `value_getting` | `value_other` | `fit_outlook` | `fit_new_weakness` | `fit_duplicate` | `fit_other` | `other_player_keep` | `other_player_avoid` | `other_picks_keep` | `other_waiting` | `other_text`. A detail's parent is its prefix.
- `other_picks_keep` and `other_waiting` (2026-11-10, WS3) are **cadence-only**: the server accepts them only while `trade.pass_reason_cadence` is on (`database.PASS_REASON_CADENCE_ONLY`).
- Elo: only `value_giving` writes the pass signal (`ranking_service.PASS_REASON_ELO_KEEP`, an allow-list).
- The cadence chips (`mobile/src/utils/passReasonCadence.ts` `PASS_REASON_CHIPS`) map the operator's phrases: Not moving that player → `other_player_keep`; Keeping my picks → `other_picks_keep`; Wrong direction for my team → `fit_outlook`; Don't rate what I'd get → `other_player_avoid`; Waiting on something → `other_waiting`; Value too low → `value_giving`. Pinned both sides (`test_pass_reason_cadence.py`, `check-pass-reason-cadence.js`).

## user_events taxonomy

See [data-dictionary.md](data-dictionary.md#user_events). When adding a new event_type, add it to that list and to any client that emits it.

---

## Client analytics event contract (`POST /api/events`, flag `analytics.client_events`)

Tracking plan v2 ([spec](business/analytics/2026-07-17-tracking-plan-v2.md) §S2/§S3) — the envelope shape and event names are shared verbatim by every client SDK (mobile `mobile/src/api/events.ts`, web `web/js/events.js` (`window.FTFTrack`), extension `extension/background.js` `emitAnalyticsEvent`) and the backend allowlist (`backend/analytics_taxonomy.py:ALLOWED_CLIENT_EVENTS` + `CLIENT_EVENT_PROPS`). Changing either side alone breaks ingestion silently (unknown types/props are dropped). All three clients emit the versioned `{v:1, events:[…]}` queue shape and gate on `analytics.client_events` (default-dark); the extension emits only the taxonomy-legal `app_opened`/`signin_succeeded` (richer extension events need a tracking-plan addendum).

**Envelope** (per event, batched ≤50):

```
{ event_id, event_type, client_ts, screen, props, session_id, seq }
```

- `event_id`: 8–64 chars `^[A-Za-z0-9_-]+$`, the idempotency/dedup key.
- `session_id`: 8–64 chars; rotated after 30 min inactivity or cold start.
- `seq`: **per-session monotonic integer from 1**, reset on session rotation — the signal that makes event loss measurable (gap analysis per `device_id`×`session_id`). Adding an event without `seq` breaks that.
- Identity: `X-Device-Id` header (body `device_id` accepted for v0 binaries). Server stamps `occurred_at`, device headers, `source`. Per-event props are filtered to that event's allowed keys, then PII-scrubbed server-side (§S4/FR-47) — clients must not send tokens/emails/etc.

**Client persistence:** the mobile SDK's offline queue lives at AsyncStorage key `ftf.events.queue.v1`, shape `{v:1, events:[…]}`. Any other shape (the pre-P1 plain array, corruption) is discarded on read, never crashed on. Web/extension SDKs (when built) must use the same envelope + a per-origin equivalent.

**Allowed client event names** (default-deny; additions require a tracking-plan addendum first, then both the allowlist and the emitting client):

- Lifecycle/nav: `app_opened`, `app_backgrounded`, `screen_viewed`, `client_error`
- Pre-auth funnel: `signin_attempted`, `signin_succeeded`, `signin_failed`, `league_selected`, `demo_entered`
- Ranking: `rank_method_selected`
- Trades: `find_trades_tapped`, `trade_card_viewed`, `trade_flagged`, `match_opened`. **`find_trades_tapped` and `trade_card_viewed` both carry `mode` ∈ `single_pin` | `deck`** (#298, 2026-08-11) — the pinned-surface discriminator; a `find_trades_tapped{mode:single_pin}` with no following `trade_card_viewed{mode:single_pin}` is #298 reappearing. `find_trades_tapped` also carries `source` ∈ `prefs_changed_strip` | `deck_error_retry` | absent, which the client had been sending since #257 into an empty prop registry that popped it on every row.
- **Feedback #297/#299/#302 batch (2026-08-11 — [addendum](feedback/items/297-lineup-impact-single-pin/analytics.md)); mobile only:**
  - Calculator: `lineup_impact_unavailable` — the honest-empty "Starting lineup" row impression. `platform` is the **LEAGUE** platform (`sleeper` | `espn` | `mfl` | `fleaflicker` | `unknown`), read from the session league cache. **Never inferred from the league id's shape: ESPN and MFL league ids CAN be numeric** (MFL `990062846` is live in this project's DB), so an `isdigit()` read labels them `sleeper`. `_sleeper_lineup_slots`' docstring implies otherwise and is wrong — those leagues fail at the meta-fetch gate, not the digit gate.
  - League drill-in: `league_team_closed` — the EXIT half. The ENTER half is **`league_team_opened` (P0-7), reused unchanged**; there is deliberately **no** `league_team_focused` / `league_team_unfocused` pair, because two events for one interaction on this screen is the two-sources-of-truth bug #208/#248/#293 are a catalog of. `via` is a closed 5-value enum, one per exit control: **`header_back` | `in_card_link` | `tab_retap` | `refocus`**, plus **`hardware_back` — REGISTERED BUT RESERVED, with no emitter.** #302's Android `BackHandler` was built and then **withdrawn before ship** (operator, 2026-08-11): it could not be exercised on any Android device or emulator and the release is iOS-only, so it would have shipped unverified code down a path no tester can reach. The name stays in the taxonomy on purpose so re-enabling is one `useEffect`, not a taxonomy migration (the `sleeper_send_*` precedent, [D-031](../living-memory/DECISIONS.md)). Both halves are pinned — the value stays allowed, and nothing emits it — by `mobile/tests/check-analytics-297-302.js` and `mobile/tests/check-league-drill-in.js`. Adding an exit control means adding a value here **and** a `closeTeam('<via>')` call — the screen's single choke point, pinned by `mobile/tests/check-analytics-297-302.js`. A `league_team_opened` with no matching close is "abandoned by navigating away", measured by absence on purpose.
- Engagement: `push_opened`
- Onboarding plan ([plan](plans/onboarding-conversion/plan.md)): `apple_prompt_shown`, `apple_prompt_accepted`, `apple_prompt_declined`, `apple_prompt_dismissed`, `quickset_prompt_shown`, `quickset_prompt_accepted`, `quickset_prompt_snoozed`, `trade_card_shared`, `coach_mark_shown`, `coach_mark_dismissed`, `celebration_shown`, `deck_exhausted_viewed`
- **P0 remediation batch (2026-08-11 — [addendum](business/analytics/2026-08-11-p0-7-addendum.md)); mobile only:**
  - Navigation + League: `tab_selected`, `league_view`, `league_basis_changed`, `league_subset_changed`, `league_team_opened`, `league_home_action_tapped`
  - Send in Sleeper: `sleeper_send_attempted`, `sleeper_send_failed` — **client-fired.** The success leg `sleeper_send_succeeded` is **server**-fired on `POST /api/trades/propose` and is therefore NOT in this list (the two namespaces are disjoint by an import-time assertion in `analytics_taxonomy.py`)
  - Invite loop: `invite_shared`, `invite_link_opened`, `invite_league_pinned`, `invite_pin_failed`. `invite_shared` is **not new** — it had been fired by `InviteLeaguematesBanner.tsx` since it shipped and dropped every time; registering it is a bug fix
  - Experiments: `experiment_exposed` (exposure, not assignment)
  - Quick Set funnel: `quickset_step_advanced`, `quickset_abandoned`
  - Deck: `deck_regenerated`
- **Dropped-emitter backlog batch (2026-08-13 — [addendum](business/analytics/2026-08-13-dropped-emitter-backlog.md)); mobile only.** 27 long-shipped emitters registered as-is (props mirror what the clients send today); this zeroes the G-031 backlog below:
  - Prompt arbiter + primers (S4 PRD-04): `prompt_shown`, `apple_banner_dismissed`, `push_primer_shown`, `push_primer_accepted`, `push_primer_dismissed`
  - Help surface (S4 PRD-01): `help_opened`, `help_read_more_tapped`
  - Player context menu (S3 PRD-02): `player_menu_opened`
  - Undo family (S3 PRD-03): `calc_clear_undone`, `match_dismiss_undone`, `suppression_undo_tapped`
  - Trades card actions + pin lifecycle: `deck_summary_viewed`, `demo_bridge_tapped`, `trade_asset_removed`, `trade_edit_in_calculator_tapped`, `trade_keep_side_tapped`, `trade_pin_cleared`, `trade_swap_suggest_opened`, `untouchable_toggled`
  - Trios: `trio_entry_tapped`, `trio_session_started`
  - Settings: `notif_denied_settings_shown`, `notif_denied_settings_tapped`, `pick_pricing_mode_changed`, `stud_tax_mode_changed`, `guide_tour_reenabled`
  - Growth: `rating_prompt_requested`
  - **`quickset_completed` is NOT among them, on purpose:** the name is server-fired and the namespaces are disjoint by an import-time assert, so the colliding client emitter in `QuickSetTiersScreen.tsx` was **deleted** (its `onboarding` prop is recorded as accepted loss in the addendum), never registered and never aliased. **Semantics correction (2026-08-24 — [addendum](business/analytics/2026-08-24-quickset-via-gap.md)):** the server row fires per `via:'quickset'`-tagged tier COMMIT, not per completed position, and no client sent that tag until the 2026-08-24 mobile fix — the row was dark for every production Quick Set walk, and a walk that tap-accepts consensus commits nothing and stays server-invisible. The per-position completion read is `quickset_step_advanced` with `tier_index == tier_count - 1`.

- **#384 merged calculator + finder batch (2026-08-22 — [addendum](business/analytics/2026-08-22-384-calc-finder-addendum.md)); mobile only:**
  - Calculator tour (screen `TradeCalculator`): `calc_tour_started` (`source` ∈ **`auto` | `show_me_around`**), `calc_tour_ended` (`reason` ∈ **`finished` | `abandoned`**, `beats_shown`), `calc_tour_beat_missing` (`beat` = a script beat id `n10`…`n24`, owned by `mobile/src/components/analystScript.ts`). All three had **live emitters and no registration** since W4 shipped — every one was counted-and-dropped behind a 200.
  - Calculator interactions: `calc_mode_switched` (`mode` ∈ **`live` | `league`**), `calc_include_players_toggled` (`on` = the RESULTING state), `calc_asset_added` (`side` ∈ **`give` | `receive`**), `calc_cleared` (`mode`), `calc_find_a_trade_tapped` (`include_players`, `give_count`, `receive_count`, `has_partner`). **`calc_find_a_trade_tapped` is NOT `find_trades_tapped`** — the latter fires only from `TradesScreen`'s own controls, and the calculator's control navigates to `TradesHome` without `TradesScreen` firing on mount, so one tap is still one event. The props are the calculator's state and would hollow out the deck emitter's two-prop row. `calc_trade_queued` (`queued` bool; `reason` present ONLY on `queued: false` — the six `POST /api/trades/queue` refusal codes above plus the client-only `error` for a request that never got an answer) is the ✓ cell's outcome, one event per tap on both outcomes.
  - Deck (screen `Trades`): `deck_back_to_calculator`, `deck_unpin_retry` (both `pin_count`); the #384-local pass **overlay** pair `trade_pass_overlay_opened` (no props, on purpose) / `trade_pass_overlay_dismissed` (`banked` — a BOOLEAN, never the reason code and never the free text). The overlay presentation is local to this page: the shipped deck keeps `DeclineReasonPanel`'s inline tiles, and `trade_pass_layer1` / `trade_pass_layer2` remain the reason capture on both.
- **Pass-reason cadence (2026-11-10, WS3, flag `trade.pass_reason_cadence`); mobile only, screen `Trades`:** `pass_reason_prompt_shown` (`trade_id`, `consecutive_passes` int) when the why-pass frame opens (the asking card's ✕ tap — since 2026-11-11; before, when the chip row mounted with the card), and `pass_reason_prompt_dismissed` (`trade_id`) on any no-reason exit from the frame (**Just pass**, the close button, scrim tap, VoiceOver escape, Android back) — both **non-intent** (exposure / dismissal). A chip answer fires the existing `trade_pass_layer1` **and** `trade_pass_layer2` (`has_free_text: false`).
  - Prompt arbiter: `prompt_deferred` (`surface` = the `InterruptSurface` enum, identical to `prompt_shown.surface`; `blocked_by` = the literal **`tour`** for a calc-tour hold, else the holding surface). **Registration of a live emitter, not a new signal** — `useInterruptCoordinator.ts` has fired it since the arbiter shipped while only its granted twin `prompt_shown` was registered.

**Canonical send names + the `surface` enum.** The reserved names are `sleeper_send_attempted` / `sleeper_send_failed` / `sleeper_send_succeeded` — **not** `send_in_sleeper_*`. `analytics_queries` reserved this exact trio in 2026-07-17 and `FUNNEL_STAGES` stage 8 + `FEATURE_VERTICALS["send_in_sleeper"]` already reference the succeeded name, so the reserved spelling lights those up without a query edit. The two client-fired ones, `sleeper_send_attempted` and `sleeper_send_failed`, carry `surface` ∈ **`deck` | `match` | `awaiting` | `calculator` | `shop`**: the five `SendInSleeperButton` mounts (`shop` = the ShopAsset tile, granted by analytics-lead 2026-11-01 for #531; no new event or prop, no series break). The server-fired `sleeper_send_succeeded` carries **no** `surface` (its props are `give_n`, `receive_n`, `pick_n`, `from_deck` and `transaction_id`), so a per-surface success rate can't be read from its props. Read confirmed sends by surface from `trade_proposals.source` instead (`shop` once the propose routes accept it). Canonical definition: `SendSurface` / `SEND_SURFACES` in `mobile/src/utils/tradeText.ts`; mirrored in `CLIENT_EVENT_PROPS`. **`awaiting` is the Matches non-match send row — it is NOT `suggested`.** Adding a mount means adding a value in both places.

**`sleeper_send_failed.error_code` is a closed 20-value enum** (17 server codes of `POST /api/trades/propose` ∪ three client-only values; #413 added the two `sleeper_pick_*` codes on 2026-09-02, 15 → 17; #428 added `sleeper_pick_untradable` on 2026-09-08, 17 → 18; I-2 #411 added `asset_not_owned` and `counterparty_asset_not_owned` on 2026-10-26, 18 → 20): `test_mode_propose_disabled` · `feature_disabled` · `no_user` · `verification_required` · `bad_request` · `sleeper_not_linked` · `sleeper_unconfigured` · `sleeper_expired` · `roster_not_found` · `opponent_roster_not_found` · `sleeper_rejected` · `sleeper_write_failed` · `sleeper_pick_unmapped` · `sleeper_pick_untradable` · `sleeper_pick_not_owned` · `asset_not_owned` · `counterparty_asset_not_owned` · `network` · `timeout` · `unknown`. `kind` on a `sleeper_write_failed` is `SleeperWriteError.kind`, or `roster_read` when I-2's R3 refused the send because the live rosters read failed (nothing was sent). The client reads `body.error` verbatim, so a new server code is a taxonomy change: update this list, `backend/analytics_taxonomy.py`'s `sleeper_send_failed` comment, `SendInSleeperButton.tsx`'s comment and the P0-7 addendum together. **`POST /api/trades/validate` warning `code` vocabulary** (both platforms share the field): `league_archived` · `player_moved` · `roster_limit` · `roster_not_found` · `asset_unmapped` · `pick_untradable` · `pick_moved` — `asset_unmapped` / `pick_moved` reach the Sleeper branch since #413 (they were MFL-only before); `pick_untradable` (#428, Sleeper-only) is the advisory mirror of 422 `sleeper_pick_untradable`; `severity` ∈ `blocking` | `warning`.

**`celebration_shown`, never `celebration_fired`.** The registered name has always been `celebration_shown`; the client emitted `celebration_fired` and every one of those events was dropped. Fixed 2026-08-11 by **renaming the client**, deliberately **without an alias** — an alias would make the taxonomy the place typos go to live.

**INTENT is a deny-list, so taxonomy growth is intent-by-default.** Impression-, navigation- and outcome-class names MUST also be added to `analytics_queries.NON_INTENT_EVENTS` in the same commit, or DAU/WAU step-change on ship day and every retention and churn series breaks at that seam — silently and permanently. `tab_selected`, `league_view`, `experiment_exposed` and `quickset_abandoned` are classified **non-intent** for exactly this reason (a tab tap and a League mount would otherwise make DAU ≈ app-open count). `quickset_step_advanced` stays **intent** — it is real ranking intent. Seam date recorded in the addendum. `lineup_impact_unavailable` (impression) and `league_team_closed` (terminator/dismissal, like `quickset_abandoned`) are classified **non-intent** for the same reason, added in the same commit as their allowlist entries. `league_team_opened` **stays intent** — the enter half is the value moment and already counts the user once, so admitting its terminator too would only ever add user-days where the opener was lost to queue overflow. The 2026-08-13 backlog batch classifies eight of its 27 names non-intent (`prompt_shown`, `push_primer_shown`, `notif_denied_settings_shown`, `apple_banner_dismissed`, `push_primer_dismissed`, `deck_summary_viewed`, `trio_session_started` — fires on mount — and `rating_prompt_requested` — a StoreKit request the OS may never honor); the other 19 are real user decisions and stay intent, which widens INTENT coverage at that seam (recorded in the addendum). The 2026-08-22 #384 batch classifies six of its 13 names non-intent — `calc_tour_started` (the tour **auto-starts on landing**, so it is a mount counter for a primary surface; admitting it would make DAU ≈ calculator-visit count), `calc_tour_ended` (terminator), `calc_tour_beat_missing` (script-defect diagnostic), `trade_pass_overlay_opened` (exposure — the decision is `trade_pass_layer1`/`_layer2`), `trade_pass_overlay_dismissed` (dismissal) and `prompt_deferred` (a system refusal, the `guide_step_suppressed` peer, matching its already-non-intent twin `prompt_shown`); the other seven — the two calculator toggles, `calc_asset_added`, `calc_cleared`, `calc_find_a_trade_tapped`, `deck_back_to_calculator`, `deck_unpin_retry` — are real user decisions and stay intent. `calc_trade_queued` (added 2026-08-22, W6-A) joins them as **intent**: the tap IS the user's decision to offer the trade — the `sleeper_send_attempted` class, not `prompt_deferred` — and it is unreachable without a filled canvas, so `calc_asset_added` has already counted the user-day.

**Web (`web/js/events.js`) and the extension (`extension/background.js`) fire NONE of the P0-batch names.** That omission is deliberate — these are mobile surfaces — and is stated here so a future reader reads it as a decision, not as drift.

> ⚠️ **Default-deny is silent.** A client `track()` name absent from `analytics_taxonomy.py` is counted and dropped behind a **200**: no client error, no server error, a plausible dashboard with no rows. A 2026-08-11 sweep found **33 of 73** emitted mobile names unregistered; the P0 batch fixed three (`invite_shared`, `deck_regenerated`, and `celebration_fired` by rename), and the **2026-08-13 dropped-emitter backlog batch cleared the rest** (27 registered, 1 colliding client emitter deleted) — the known backlog is now **0**. Register the name *before* shipping the emitter. See `GOTCHAS.md` G-031.

Sign-in requests may carry `device_id` (body) or `X-Device-Id` (header) on `/api/extension/auth`, `/api/auth/apple`, `/api/auth/google`, `/api/session/demo` — the backend stitches device→identity in `identity_links`.

---

## Device platform / source enums

- `device_tokens.platform`: `ios`, `android`
- `user_events.device_type`: `iphone`, `ipad`, `macos`, `web`, `extension`
- `user_events.source`: client-declared `mobile`, `web`, `extension` (the only values `POST /api/events` accepts, by `X-Source` header or body `source`); server-written `api`, `server`, `calc_queue`; NULL when no client identified itself (G-068, 2026-10-31). Web must declare `source: "web"` in the body as well as the header, because its `sendBeacon` flush can't set headers.

**`user_events.device_type` beyond the list above** (G-068, 2026-10-31): mobile also sends `android`, and the value is **NULL** when no client identified itself, never another client's name. The server-written overhaul and Win Now rows resolve it in `backend/client_device.py`: `X-Device`, else `X-Source` `web`/`extension`, else NULL. The server never guesses `web`, so **the web's `apiFetch` (`web/js/app.js`) declares `X-Source: web` on every call** (the web app sends no `X-Device`). Pinned by `HYG-apifetch-declares-source` in `qa/web/check_web_structure.py`.

---

## League platform enum

`leagues.platform`: `sleeper` (NULL reads as `sleeper`) | `espn` (flag `espn.link`) | `mfl` (flag `mfl.link`) | `fleaflicker` (flag `fleaflicker.link`). Served on `/api/leagues`, `GET /api/{espn,mfl,fleaflicker}/leagues`, and `/api/sleeper/leagues/<user_id>` league objects; mobile types it as `LeagueSummary.platform` (`mobile/src/shared/types.ts`) and branches session-init roster sourcing on it (`api/auth.ts` → `api/espn.ts` / `api/platformLink.ts`). UI rule: imported platforms render as a small **text badge** (chalkline `Badge`, no logos — App-Store/trademark posture): `espn`→**"ESPN"**, `mfl`→**"MFL"**, `fleaflicker`→**"FLEA"** (map `PLATFORM_BADGE` in `LeaguePickerScreen`). A `mfl`/`fleaflicker`/`sleeper` value can also come back from `/api/league/parse-url` (parse-only, unpersisted) — the badge/enum rule is the same.

---

## Asset preference list types

`asset_preferences.list_type` vocabulary, defined in `backend/database.py:ASSET_PREF_LISTS` and sent verbatim by clients in the POST `/api/league/asset-prefs` body (`list` field — `mobile/src/api/league.ts:setAssetPref`):

- `untouchable` — never offer this player FROM the owner's roster in generated trades (feedback #95; roster setup's Keep). On the owner-family engines this binds every manager's marks, not only the viewer's: with `owner_untouchable_hard` 1 (default) no generated card sends the viewer's untouchable or asks for a league-mate's, except the viewer's own explicit give pin; at 0 those engines use the premium-return rule. Hand-queued likes (`calcq_`, D-170) are exempt. A league-mate's mark never reaches any payload
- `target` — bias suggestions toward acquiring this player
- `not_interested` — never offer this player TO the owner in generated trades (#163 — receive-side hard filter, all gen paths incl. v3 sweeteners and likes-you injections; the give side is untouched, so the owner can still trade the player away)
- `trade_block` — the owner is willing to MOVE this player (D-212, roster-first setup's "Move" state; the give-side twin of `target`). A **soft** bonus, never an "only offer these" filter, read by the owner-v1 and bilateral constructors only, and only when `trades.roster_setup` is on; legacy v2/v3 and likes-you ignore it. Players and owned pick ids both carry it. The roster-setup screen writes only `trade_block` \| `untouchable` \| `none` (Move / Keep / no opinion)
- `none` — POST-body-only sentinel meaning "remove the tag" (never stored)

A player holds at most one tag per (user, league) — single membership spans all four stored types, so Move ↔ Keep ↔ none needs no client reconciliation. The GET/POST response keys are `untouchables`, `targets`, `not_interested`, `trade_block` (both loaders, both flag states; mobile `AssetPrefs` in `mobile/src/api/league.ts`). The `list_type` value also rides the server events `asset_pref_added`/`asset_pref_removed`. If you add a list type, update `ASSET_PREF_LISTS`, both loaders' key maps, the mobile union type, and this list.

---

## Pick anchor keys

The pick-anchor wizard's answer vocabulary (2026-07-10), defined in `backend/server.py:VALID_ANCHORS` and sent verbatim by mobile (`mobile/src/api/rankings.ts:AnchorKey`; the rung grid lives in `mobile/src/utils/anchorRows.ts` — extracted from `PickAnchorScreen` by draft-extensions W1 when the Draft Room's `AnchorSheet` became a second host, so a rung can never diverge between the two surfaces):

| Key | Button label | Landing tier (default scale) | Pins to |
|---|---|---|---|
| `4_firsts` | 4+ 1sts | `firsts_4plus` | value_to_elo(4 × value(Mid 1st)) ≈ Elo 1927 |
| `3_firsts` | 3 1sts | `firsts_3` | value_to_elo(3 × value(Mid 1st)) ≈ Elo 1870 |
| `2_firsts` | 2 1sts | `firsts_2` | value_to_elo(2 × value(Mid 1st)) ≈ Elo 1789 |
| `1_first` | 1 1st | `first_1` | Mid 1st seed (Elo 1650) |
| `1_second` | 2nd | `second` | Mid 2nd seed (Elo 1400) |
| `1_third` | 3rd | `third` | Mid 3rd seed (Elo 1320) |
| `1_fourth` | 4th | `fourth` | Mid 4th seed (Elo 1240) |
| `no_value` | FA | *(none — `tier: null`)* | Elo 1100 — below every band → unranked |

**Button labels are DERIVED from `TIER_LABEL`, never authored (audit A-16 / P1-7, 2026-08-11).** The "Button label" column above is the *output* of `anchorLabel()` in `mobile/src/utils/anchorRows.ts`, which maps each key to its landing tier through `ANCHOR_TIER` and reads the tier's label. It is documentation of a derivation, not a second source of truth — **editing it does not change the app**, and re-authoring the strings in code re-creates the defect it fixed. Until P1-7 the grid carried its own hand-typed strings and **five of the eight had drifted** from the tier the answer lands in (`4 1sts`/`4+ 1sts`, `1 2nd`/`2nd`, `1 3rd`/`3rd`, `1 4th`/`4th`, `No value`/`FA`), so a user tapped "1 2nd" and read back "2nd" inside a single interaction. `mobile/tests/check-anchor-labels.js` (`npm run test:anchor-labels`) fails the build on any re-authored label, on a rung mapped to a non-existent tier, and on either host re-implementing the null-tier fallback. The landing-tier column holds **at the default anchor scale only** — see the per-user scale note below.

**`no_value`: display tier vs pin Elo.** The server pins `no_value` at Elo **1100**, which is below the `waivers` floor of **1150**, so `RankingService.tier_for_elo` returns `None` and `POST /api/anchor/save` answers **`tier: null`**. Mobile's `tierForElo` (`mobile/src/utils/tierBands.ts`) has **no lower floor** — anything under `fourth` returns `'waivers'` — so the same player wears an **FA** badge on the Tiers board. The wizard's button and its confirmation line both display **FA** (one constant, `BELOW_LADDER_LABEL = TIER_LABEL.waivers`) so they agree with that badge, while `ANCHOR_TIER['no_value']` stays **`null`** so the code never asserts that `no_value` *is* `waivers`. **The mobile/backend banding gap is a known pre-existing issue**, not something P1-7 introduced: if mobile is ever made to honour the 1150 floor, `no_value` players become tier-less and this display promise must be revisited.

**Anchor `via` (draft-extensions W1, 2026-08-06) — a SEPARATE whitelist from the tiers-save one.** `POST /api/anchor/save` accepts an optional `via` (alias `surface`) ∈ `{anchors, draft_room}` (`backend/server.py:_ANCHOR_VIA`; mobile `AnchorVia` in `mobile/src/api/rankings.ts`). It is **request-only** — it rides `anchor_answered`'s event props and the response is byte-unchanged — and an unrecognised value **falls back to `anchors`**, never 400s. It is deliberately not the `POST /api/tiers/save` `via` whitelist: that one gates the merged-band path, which the Draft Room's actions must never reach (pinned by `backend/tests/test_draft_extensions_w1.py`). Omitting `via` sends the pre-W1 body exactly.

Anchor values are position-uniform on purpose (uniform valuation across position groups); tier assignment falls out of the per-position/format band walk. The Elo seeds come from `GENERIC_PICK_SEEDS` (`backend/pick_values.py` since #158 — re-exported by `backend/server.py`, so `server.GENERIC_PICK_SEEDS` still resolves) — if those seeds or the anchor set change, update the backend constant, the mobile union type + button rows, and this table. The ≈-Elo values above assume the default `elo_value_*` config (base 1000, ref 1500, k 0.005).

**Owned-pick `pool_value` (#158) — clients MUST NOT recompute it differently.** An owned draft pick's calculator/suggestion value is server-authoritative: `pool_value = pick_pool_value(round, years_out)` = `elo_to_value(GENERIC_PICK_SEEDS[(round,"Mid")]) × 0.85^years_out` (the round's **Mid** seed, year-discounted 15%/yr in value space; deep rounds clamp to the (4,"Mid") seed). At `years_out=0` a league pick equals its generic "Mid <round>" pool twin exactly. **Since D-148 (2026-08-21) that formula is the FLOOR, not the served number.** `pool_value` is still what the sync writes and still what the column holds, but every surface serves `priced_pool_value` over it — the pick's own slot price, else the round curve, else this ladder value. The client-facing rule is unchanged and now matters more: this is the **only** value clients render for owned picks — they read `pool_value` off `GET /api/league/picks`, never derive it, and must not assume it equals `pick_pool_value(round, years_out)` (it usually does not). Single source: `backend/pick_values.py::pick_pool_value` (shared by the calculator, the suggestion-pool injection, and #157). The legacy `draft_picks.pick_value` (0–100 round-tier scale, mid-1st 67.5) is a **different** number used only for pick-**share** ratios — not a client-facing value.

**`notice.code` is an OPEN set; `state` / `kind` / `order_confidence` are CLOSED (draft-extensions W3 M-B, 2026-08-08).** `GET /api/draft/board`'s three state enums are closed vocabularies a client may switch on exhaustively — `state` ∈ `upcoming|live|complete|unavailable`, `kind` ∈ `rookie|startup|unknown`, `order_confidence` ∈ `assigned|unset|unknown` — and **no wave may add a member**. `notice.code` is deliberately the opposite: an open set carrying a server-authored `message`, so a client that does not recognise a code renders `notice.message` verbatim. That is the whole reason W3's new ESPN state ships as `notice.code = "picks_not_assigned"` on an `unavailable` board rather than as a new `state`: an old binary renders the message and behaves correctly, and `schema` stays `1`. Any future state should ride `notice.code` the same way. Codes so far: `order_not_set`, `startup_draft`, `platform_unsupported`, `class_not_loaded`, `mfl_reconnect`, `picks_not_assigned`.

**Asserted pick ownership prices IDENTICALLY to platform ownership, and provenance is server-authoritative (W3 M-A, [ADR-010](adr/adr-010-user-asserted-pick-ownership.md)).** A `draft_picks` row with `source = 'user'` is priced by the SAME shipped functions as every other row — `pick_pool_value(round, years_out, format)` for `pool_value`, `compute_pick_value` for the legacy pick-share scale — because no user may ever enter a value (the assignment routes 400 `values_not_accepted` on any value field). Clients therefore never treat an asserted pick as a different KIND of asset; they read `pool_value`/`priced_pool_value` exactly as they do today. What they MUST surface is the `source` field: an asserted pick is member-entered and unverified with the platform. Contested and orphaned slots are withheld from every priced payload by a **row filter**, never by a nulled `pool_value` — `server._power_picks_by_owner` re-derives a price from NULL, so nulling would silently re-price the very row the rule withholds.

**The member-entered marker is ONE STRING, and it is inescapable on priced surfaces (W3 M-C, D17).** Every client renders exactly `Member-entered — not verified with ESPN` — em dash, sentence case, no abbreviation, no per-surface variant — beside the PRICE of any pick whose `source` is `'user'`, together with a one-action correction that deep-links the league's assignment grid at `{leagueId, season, focusPickId}`. Provenance that varies by surface teaches users the marker is decorative, which is why the string is registered here rather than authored per client. Gated by `picks.assign_tradeable`: with the flag off no client shows the marker and no priced surface changes. Mobile's single source is `mobile/src/components/MemberEnteredMarker.tsx` (`MEMBER_ENTERED_COPY`), which self-gates on the flag AND on `source === 'user'` so hosts render it unconditionally; the five priced surfaces are the trade-away picker, the swap-suggestions sheet, the evener chip, the calculator pick rows and the power-rankings draft-capital group, structurally pinned by `mobile/tests/check-member-entered-marker.js`. The label is a **separate field from** `_owned_pick_label` — the display string ("2027 1st") is shared with Sleeper/MFL leagues and must never be rewritten to carry provenance.

**Generic pick-rung labels are a SERVED STRING — clients MUST NOT parse them (#207).** The 12 rungs keep their stable, league-agnostic ids (`generic_pick_{round}_{early|mid|late}`) forever, but their **display label is resolved per league at serialization time**: `GET /api/rankings` and `GET /api/trio` serve `"2026 Early 1st"` when the session league's rookie draft hasn't happened and `"2027 Early 1st"` once it has (flag `picks.rank_year_labels`; off ⇒ the year-less `"Early 1st Round Pick"` form). Two teams' boards can therefore show different year text for the SAME rung id — which is correct: a shared board values "an early 1st", and which year that maps to depends on the league you are looking through. Consequences for clients: **key off `id`, never the name**; render `name` verbatim; do not regex a year, a round or `"Round Pick"` out of it; and do not cache a label across leagues. (`mobile/src/components/TradeValueBar.tsx`'s `/\s*Round Pick$/` strip is fine — it operates on `/api/trade/evaluate`'s `gap.pick_equivalent.label`, which is league-agnostic and deliberately NOT relabelled.) The matching `pick_value` is `years_out`-discounted the same way `pool_value` is, so a relabelled 2027 rung prices like the owned 2027 pick of that round; `elo`, `rank` and pool membership never change.

**#185 corollary (backend invariant):** the v2/v3 suggestion engine prices assets through **Elo maps** (consensus `seed_elo` + each member's board), not through `dynasty_value` — an id absent from a map silently defaults to Elo 1500 (~value 1000). Any code that puts a pick pseudo-asset in front of the engine MUST also prime those maps with the pick's bridged Elo (`server._pick_asset_elos`: `1200 + 6·pick_value` = `value_to_elo(pool_value)`; wired in `server._inject_owned_picks`). Skipping the priming reproduces feedback #185: every pick prices identically and reads "fair" against any mid-value player.

**Per-user pick-value scale does NOT change this enum** (1.5.4 #111, re-derived 2026-07-12 for the #117 8-tier ladder): `/api/anchor/scale` lets a user declare "a top-tier asset = N firsts" (N ∈ 2/3/4, default **4** = the table above, persisted in `users.anchor_scale`; the #117 seed recalibration puts the consensus top asset at the 4-firsts rung, so N = 4 is now the neutral scale — `ANCHOR_TOP_TIER_FIRSTS_DEFAULT`). A non-default N re-spaces only the three multi-first rows' target Elos for THAT user's saves (`m firsts → value(Mid 1st) × m^(log 4 / log N)`; the user's own N-firsts answer pins to the default top-tier Elo ≈ 1927). The keys, button labels, single-pick rows, `no_value`, the generic pick assets in the pool, the calculator's `gap` firsts unit (`/api/trade/evaluate` is public/sessionless), and the tier-ladder band floors all stay consensus-denominated per this table. A scaled user's own top-tier answer (m = N) pins to Elo ≈ 1927 → `firsts_4plus`; their intermediate multi-first answers re-space upward (N < 4 users believe firsts are expensive) and may land above the tier carrying their name — by design (on that user's scale those packages ARE worth more). Existing `users.anchor_scale` rows keep their semantics — the statement "top asset = N firsts" is interpreted by the same formula, only the neutral point moved from 2 to 4.

**Tier labels ARE pick terms** (2026-07-11, supersedes the 1.5.4 #103 display-sublabel approach): the tier ladder itself is denominated in this table's vocabulary — every anchor answer lands in the tier that carries its name at the default scale (`4_firsts` → `firsts_4plus`, `3_firsts` → `firsts_3`, `2_firsts` → `firsts_2`, `1_first` → `first_1`, …, `no_value` → unranked). `mobile/src/utils/pickTerms.ts` (the #103 sublabel helper) was removed. If `GENERIC_PICK_SEEDS` or the anchor multiples change, recalibrate `backend/tier_config.json` (and its mirrors) **and** the consensus seed map (`data_loader.seed_elo_for_value`, whose ceiling anchor is 4 × Mid 1st) alongside the locations above so the name↔rung invariant holds (`test_tier_occupancy.py::test_anchor_rungs_land_in_matching_tiers`).

---

## Asserted-pick provenance: the `source` enum and its ONE label (W3 M-C)

Registered here **before** any client renders it, because three clients must not paraphrase it differently. Flag `picks.assign_tradeable` ([ADR-010](adr/adr-010-user-asserted-pick-ownership.md), plan §6.4 + operator decision 4).

**The enum — CLOSED, exactly two members, never null:**

| `source` | Meaning |
|---|---|
| `"platform"` | the pick's ownership came from the platform (Sleeper / MFL sync). **A NULL `draft_picks.source` column serializes as `"platform"`** — every pre-W3 row is NULL, so clients never see one. |
| `"user"` | ownership was **asserted by a league member** through the pick-assignment grid. Never verified against a platform, because ESPN has no draft object to verify against — now or ever. |

**The label — EXACT COPY, on every priced surface, no abbreviation and no rewording:**

> **Member-entered — not verified with ESPN**

Every place it appears carries a **one-action correction** that deep-links to the assignment screen with `{leagueId, season, focusPickId}` — which is why payloads that did not already carry them ship `season` (and `pick_id`, on power-rankings items) alongside `source`.

**Where it rides** (flag on; **absent entirely** with the flag off, which is what keeps every payload byte-identical):

| Payload | Entry |
|---|---|
| `GET /api/league/picks` | every row in `my_picks` / `all_picks` |
| `POST /api/trade/evaluate` | every `per_player` entry whose id is a league pick (+ `season`). A player entry carries none — it is not a pick |
| `POST /api/trade/evaluate` → `eveners[]` | every pick item (+ `season`); a 2-piece combo containing a member-entered pick carries `source: "user"` so the badge cannot vanish inside a bundle |
| `GET /api/league/power-rankings` | every `picks.items[]` entry (+ `pick_id`, `season`) |

**Rules for clients:**

1. **Do not infer provenance from anything else** — not the league's platform, not the `pick_id` shape, not the absence of a `synced_at`. Read `source`.
2. **Do not treat an asserted pick as a different KIND of asset.** It is priced by the identical shipped functions (`pick_pool_value` / `priced_pool_value`) because no user can ever enter a value. Only the label differs.
3. **A contested or orphaned slot never appears on a priced payload at all** — it is withheld by a row filter server-side. Clients must not reconstruct it; the one place it is visible is `GET /api/league/pick-assignments`, the screen where it gets fixed.
4. **`picks_supported` is a data test, not a platform test** (`platform != "espn" or the league has assigned rows`), so an ESPN league can now report `true`. Do not re-derive it from the platform string.

## Draft-pick slot values are DISPLAY ONLY — they are not the ladder

**`order[].slot_value` on `GET /api/draft/board` is a second, independent pricing of draft picks, and nothing values an asset with it** (rookie-draft M6, flag `picks.slot_values`, default off).

It comes from DynastyProcess's *combined* `files/values.csv` — the `pos == "PICK"` rows, which price individual slots (`"2026 Pick 1.01"` … `"2026 Pick 5.12"`) plus the future-year rungs — mapped into seed-Elo space through the same `data_loader.seed_elo_for_value` the player seeds use, so the number is directly comparable to a player's Elo *on screen*. That is the whole of its contract.

**What it is NOT.** It is not `GENERIC_PICK_SEEDS`, not `pick_pool_value`, and not a tier-band floor. **Amended by M6b (2026-08-06), then widened by D-146 (2026-08-21):** it reaches the trade engine, the suggestion pool and `/api/trade/evaluate` for **every user, unconditionally** — but still only through the one named seam `pick_values.priced_pool_value`, and still only for OWNED picks. There is no longer a per-user mode or a flag in front of it. It still never reaches an anchor, the ranking pool or a tier band. The two scales genuinely disagree: DP's current-year slot curve is far steeper than our shipped ladder — **1.01 ≈ Elo 1817 against "Early 1st" 1720, and 1.12 ≈ 1461 against "Late 1st" 1580** (1QB, 2026-08-06 snapshot). A client that renders a slot value next to a ladder value must label which is which.

**The two prices of a pick, and which is which (M6b, settled by D-146).** Two engine-visible prices exist in code; only one is reachable:

| mode | source | who sees it |
|---|---|---|
| `market_slots` (**the price**) | `pick_values.market_pick_pool_value` — DP's published curve for the pick's **absolute** season+round | **everyone, unconditionally** since 2026-08-21 |
| `tier_ladder` | `pick_values.pick_pool_value` — the shipped ladder's **Mid** rung of the round, `YEAR_DISCOUNT ** years_out` | nobody. Reachable only by an explicit `pick_pricing_override` from a bake-off harness or a test |

The ladder is **still what `draft_picks.pool_value` stores** — the sync path writes it and the market price is applied at read time, never written back.

**ONE PRICE, EVERY SURFACE (D-148, 2026-08-21 — Q-026 CLOSED).** build-m6b deviation D-7 had left `_power_picks_by_owner` (Power Rankings) and `GET /api/league/picks` serving the stored value while the engine priced per slot; live, that quoted a 2026 1.01 at **2117.0** on one screen and **4867.1** on another. On the operator's ruling (*"I want the league values to reflect the same pick values"*) every surface that displays or aggregates an owned pick's value now calls **one** helper — `server._priced_pick_value`, which is `priced_pool_value` under the slot resolution below. Five call sites, no sixth: `_roster_eveners`, `_trade_evaluate_impl`, `get_league_picks`, `_owned_pick_assets`, `_power_picks_by_owner`, pinned bidirectionally by an AST guard (`backend/tests/test_league_pick_value_alignment.py`). **Clients must not re-derive a pick's price from anything else** — read the served number.

Two readers are deliberately NOT on the waterfall and are not defects: the sync path, which WRITES the ladder into `pool_value` (that is step 3, the whole safety net when DP is unreachable), and the pick-SHARE ratios (`_user_pick_share` and the trade job's opponent shares), which sum the legacy `pick_value` column into a 0-1 ratio for the contend/rebuild classifier and are not client-facing — so that classifier still weights every first alike. Awaiting an operator call ([scope §6 waiver 3](plans/league-pick-value-alignment/scope.md)).

**Known open divergence — non-12-team leagues (Q-027).** DP publishes one 12-team curve. The Draft Room board maps a smaller league onto it by percentile within the round (`draft_board_service._basis_slot`), while `market_pick_slot_value` looks the slot number up literally. A 10-team league's last first is therefore **displayed** as the 1.12 (820.8) and **priced** as the 1.10 (1069.8); a 14-team league's 1.13/1.14 have no DP row at all and fall to the round curve, so they price ABOVE that league's 1.12. 12-team leagues agree exactly, asserted slot by slot. Pinned, not fixed.

**PER-SLOT where the order is known; round-level where it is not.** The price of an owned pick is a three-step waterfall in `pick_values.priced_pool_value`:

| step | source | when |
|---|---|---|
| 1 | `market_pick_slot_value(season, round, slot)` — DP's row for that exact slot | D-090 resolved a real slot (current season, published order) |
| 2 | `market_pick_pool_value(season, round)` — the mid-tercile round curve | no slot: **every future-year pick** (DP publishes per-slot rows only for the current class), unsupported platform, unpublished or unresolvable order, or `picks.slot_labels` off |
| 2b | step 2's price × `(1 + w·(ratio − 1))` — the ORIGINAL team's projected slot distribution over DP's per-slot curve | flag `picks.projected_slot_value`: a next-draft round-1 pick in a Sleeper league with a usable saved forecast (`server._league_pick_projection`). A slot D-090 resolved without a DP row prices as a point mass on that slot. See [Projected slot value](#projected-slot-value) |
| 3 | the stored ladder `pool_value` | DP unreachable, or a season it neither publishes nor extrapolates to |

The slot is **resolved once per league** (`server._league_slot_order` → `pick_slots.slot_for`) and passed in; it is never resolved inside the pricing function, which runs per pick. The SAME resolution drives the label, so a card cannot say "2026 1.03" while charging for a generic first.

**The spread is the whole point, and it is large.** 1QB, 2026 round 1, against the snapshot: **1.01 = 4867.1, 1.05 = 2343.2, 1.12 = 820.8**, versus one round price of 1859.5 and one ladder rung of 2117.0. A 1.01 is **5.9x** a 1.12 and **2.30x** the ladder rung every 2026 first used to be charged at. Superflex is dearer again (1.01 = 6181.1).

**⚠️ `picks.slot_labels` is now a PRICING flag, not just a display flag.** `_league_slot_order` returns `None` when it is off, so turning it off drops every pick back to step 2. That coupling is deliberate and is the only deploy-free lever over per-slot pricing — see `docs/plans/slot-pricing-unconditional/scope.md` §6.

**The 12 generic pick rungs are byte-identical in BOTH modes, always.** They are rankable pool assets whose seed Elo anchors the tier bands in the table above, and those bands are absolute Elo mirrored across five clients — so repricing a rung would repaint tier colours on every client. `GENERIC_PICK_SEEDS` is not a function of `pick_pricing_mode` and must never become one.

**Owned-pick tier BADGES do move; the BANDS do not.** A badge reflects the value a pick is SERVED at (D-320-2), and D-146 moved that value, so a badge computed from the market price may land in a different band than one computed from the ladder. No band edge and no colour changed. Because of Q-026 above, the same pick can currently badge from the market number inside a trade card and from the ladder number on the Power Rankings screen.

**The unknown-slot basis.** An owned `draft_picks` row carries `(season, round)` and no slot. Under `market_slots` a round maps to the **value-space mean of that round's middle tercile** (slots 5–8 of a 12-team round) — DP's own definition of a "Mid" rung, and the market analogue of the ladder's Mid rung. It lives in ONE place, `pick_values.UNKNOWN_SLOT_BASIS` / `_basis_slots`. Seasons past DP's ~3-year horizon extrapolate from the deepest published season with the shipped `YEAR_DISCOUNT`.

**The measured direction depends on the SLOT, and since D-146 it is what every user gets.** For a pick whose order is unknown — the round curve, step 2 — it is deflation throughout (below). For a pick with a resolved slot it cuts both ways: the top third of round 1 inflates hard (a 1.01 more than doubles, 2117.0 → 4867.1) and the bottom two thirds deflate hard (a 1.12 falls to 820.8). Rounds 2–4 deflate at almost every slot. The round-curve figures below therefore describe the FALLBACK, which is what every future-year pick still gets: The plan's premise (a steeper DP curve inflates pick values) is wrong for owned picks: in 1QB every representative owned pick got CHEAPER — a 2026 1st **−12.2 %** (2117.0 → 1859.5), a 2028 1st **−40.3 %** (2117.0 → 1263.0), a 2026 2nd **−28.4 %** — because the 1.01 premium only attaches to the literal 1.01 slot, which a round-priced pick never receives. Deep-future 4ths are the one inversion: **+16.6 %**, which is why `_owned_pick_assets` caps AFTER pricing. Superflex is far closer to parity at round 1 and still ~35–42 % down at round 2. Read any future calibration for 2nd/3rd-round package deflation first (numbers: `docs/plans/rookie-draft/build-m6b.md`).

**Approximation marker.** DP publishes ONE slot curve and it is a **12-team** curve. A 12-team league is priced exactly and the payload carries **no** `slot_value_approx` key; any other league size is mapped onto the 12-team curve by within-round percentile with both ends anchored (slot 1 → `x.01`, slot T → `x.12`) and the payload carries `slot_value_approx: true`. Clients must label an approximated axis.

**Omit-when-absent.** With the flag off, the read failed, the order unresolved (`slot: null`), or the round/season unpublished by DP, the `slot_value` key is **absent entirely** — never `null`, never `0`. A null would render as "this pick is worthless".

**Locations:** `backend/data_loader.py` (`PICK_VALUES_URL`, `load_pick_slot_values`, `pick_slot_label`) · `backend/draft_board_service.py` (`_annotate_slot_values`, `_basis_slot`, `SLOT_VALUE_BASIS_TEAMS`) · flag `picks.slot_values` in `backend/feature_flags.py` · test seam `FTF_DP_PICK_VALUES_FILE` ([config-reference](config-reference.md)). M6b + D-146: `backend/pick_values.py` (`market_pick_slot_value`, `market_pick_pool_value`, `priced_pool_value`, `UNKNOWN_SLOT_BASIS`, `PICK_PRICING_MODES`) · `backend/pick_slots.py` (`slot_for` — D-090's resolver, now load-bearing for PRICE as well as label) · `backend/trade_service.py` (`pick_pricing_override`, `pick_pricing_mode_for_user` — now a constant) · `backend/server.py` (`_owned_pick_assets`, `_inject_owned_picks`, `/api/trade/evaluate`, and the RETIRED `/api/settings/pick-pricing`) · `users.pick_pricing_mode` (dead data, kept) · flag `trade.slot_pricing` (retired, never read).

Tests: `backend/tests/test_slot_values.py` (T-M6-01/02/03, including a per-module assertion that `trade_service`, `trade_optimizer` and `ranking_service` never read the map, and that `pick_values` reads it ONLY from `market_pick_pool_value`) and `backend/tests/test_pick_pricing_m6b.py` (T-M6B-01 the ladder axis reads no DP, T-M6B-02 **the flag and the stored column are no longer read at all**, T-M6B-03 read-time-only, T-M6B-04 the ladder is unchanged in both modes, T-M6B-05 a resolved 1.01 outprices a 1.05 outprices a 1.12, with siblings pinning the unresolved-order and future-year fallbacks to the round curve).

---

## Rookie predicate

**There is exactly ONE test for "is this player in season N's rookie class".** Anything that scopes, filters, counts or labels rookies — server, client, script or report — resolves to it:

> `rookie_year == str(season)` when Sleeper carried a plausible 4-digit class year; **otherwise** the proxy `years_exp == 0 AND team IS NOT NULL AND team != ''`.

`metadata.rookie_year` is the exact "class of YYYY" field. `years_exp` counts *accrued* seasons, so it is **not** a class field (a 2023 UDFA who spent two years on practice squads reads `years_exp == 1`); it is only the fallback for rows whose class year Sleeper never carried. The `team` requirement on the proxy is what drops the teamless pre-NFL-draft prospect tail that would otherwise read as rookies every January.

**Two consequences worth stating out loud:**

- **The proxy branch is season-independent.** A row with no class year matches *every* season by construction. Anything that must answer "has next season's class loaded yet?" needs the EXACT test only — that is `database.count_rookie_class_rows(season)` (the M0 class-load monitor), never this predicate.
- **`database.load_rookies()` / `GET /api/rookies` were a THIRD, looser rule** (`years_exp == 0 OR years_exp IS NULL`, no `team` requirement, no `rookie_year` test) that swept in the whole teamless prospect tail plus every unclassifiable camp body — 157 phantom "rookies" against the April-2026 dev cache, 2 of them with a team. They were rebased onto this predicate in rookie-draft M0 and are retired entirely in M4.

**Locations:** `backend/draft_status.py:is_rookie_row` (the decision, pure) · `backend/database.py:load_rookie_player_ids` (the indexed SQL mirror — THE callable) · `backend/server.py:_rookie_player_ids` (memoised per `(season, pool_generation())`) · `backend/database.py:load_rookies` (rebased; retired in M4) · `backend/database.py:count_rookie_class_rows` (exact-only, class-load monitor). Tests: `backend/tests/test_players_refresh.py::test_load_rookie_player_ids_mirrors_is_rookie_row` pins the two implementations against the full `rookie_year` × `years_exp` × `team` matrix.

**Freshness is part of the predicate.** It reads `players` rows written by `sync_players` from the Sleeper bulk cache, and a class only exists in that dump from ~late April. A stale cache therefore does not return "no rookies" — it returns *last* year's answer, or a teamless prospect list. `POST /api/cron/players-refresh` (M0) is what keeps it true; outside prod, `server._rookie_scope_allowed()` refuses rookie-scoped reads off a cache older than 7 days.

---

## Trade side order — give-left / get-right, everywhere (#209/#216; violation class #312)

What the user sends renders left/first; what they get renders right/second, on every
surface showing both sides: deck cards, the player board's TRADE AWAY/TRADE FOR
columns, idea rows (give → swap glyph → receive), the featured window, the DNA
sheet's target chips AND add buttons, and the clipboard text ("I send:" before
"I get:", `tradeText.ts`). Pinned by `mobile/tests/check-dna-side-order.js`.

**Send-availability copy (#309):** `NO_SEND_REASON` never claims "Sleeper-only".
Stable, test-pinned shape: platform-NAMED tail "copy this trade to propose it in
<Platform>"; Fleaflicker's reason may say "yet" (no send path built). Pinned by
`check-trade-text.js` cases 12–15 + 29.

## League unlock thresholds (#265, #308 — both were conflation incidents)

Two unlocks on the League home progress module count DIFFERENT populations at
DIFFERENT thresholds — never conflate them:

| Unlock | Threshold | Population | Source of truth |
|---|---|---|---|
| Mutual matches | `MATCH_UNLOCK_MATES = 1` ranked leaguemate | any format, caller EXCLUDED | `mobile/src/utils/leagueUnlocks.ts` (#265); backend basis `trade_service.py generate_trades` |
| Leaderboards / contrarian ranks | 3 users with ≥1 stored ranking | ACTIVE scoring format only, caller INCLUDED | `/api/league/contrarian` (`backend/server.py`; `CONTRARIAN_UNLOCK_USERS` mirrors it client-side) |

Scoring-format display labels are pinned now that two surfaces render them
(TopBar format tile; #308 fold line): `1qb_ppr` → "1QB", `sf_tep` → "SF TEP"
(`TopBar.tsx FORMAT_TILE_LABEL`, `leagueUnlocks.ts FOLD_FORMAT_LABEL`).

## Mock-draft mode + typed-empty reason (#295/#296/#305)

**`mode` is a CLOSED two-member enum:** `cpu` | `manual`. Server constants
`MODE_CPU`/`MODE_MANUAL` (`backend/mock_draft_service.py`); client type
`MockDraftMode` (`mobile/src/api/mockDraft.ts`). On the wire: optional on
`POST /api/mock-draft` (absent/`null`/`""` = `cpu`; anything else → 400
`bad_mode`), always present on `settings_echo`. `settings_echo.mode` is the
only mode truth — no client may infer mode from `by`, cadence, or
`on_the_clock`, and no client may key "my team" off `by` (use
`settings_echo.user_owner_id` vs `picked_by_user_id`).

**`user_not_in_draft`** joins the mock typed-empty reason vocabulary
(server `REASON_USER_NOT_IN_DRAFT`; client: `MockEmptyReason` union member,
`MockDraftScreen.emptyCopy` arm, `DraftRoomScreen` blocked arm
`mock-entry.blocked.user_not_in_draft`). Fourth and last ladder rung; also
produced by the `build_settings` `UserNotInDraft` raise, mapped to the
byte-identical typed-empty at the create route. The reason enum stays OPEN
on clients (`(string & {})` + `default:` arm).

## Mock-draft ownership source (#328)

**`settings_echo.ownership_source` is a CLOSED four-member vocabulary
server-side:** `platform` | `user` | `partial` | `none` — constants
`OWNERSHIP_SOURCE_*` in `backend/mock_draft_service.py`, coerced in
`build_settings` (the `mode` idiom). Client type `MockOwnershipSource`
(`mobile/src/api/mockDraft.ts`) is **OPEN + nullable** (`(string & {})`,
`| null`): the server may grow the set, and `null` ⇔ the mock row was
persisted before the label existed — clients treat absent/`null` as
*unknown*, **never** as `"none"`. `partial` = ownership data applied but not
covering every `(round, slot)` of the mock; uncovered slots draft at slot
order. The mobile caption copy is pinned in
`MockDraftScreen.ownershipCaption` (one helper, two mounts —
`mock-draft.ownership-caption`, `mock-draft.recap.ownership-caption`) and by
`mobile/tests/check-mock-ownership-caption.js`; an unknown value renders
nothing. `mock_started` carries the resolved value as its seventh prop
(`backend/analytics_taxonomy.py`).

## Feedback lifecycle statuses

`app_feedback.status` vocabulary, defined in `backend/database.py:FEEDBACK_STATUSES` and mirrored by the mobile inbox chips (`mobile/src/screens/FeedbackInboxScreen.tsx:STATUS_LABEL`):

| Status | User-facing label | Visible in user inbox? |
|---|---|---|
| `new` | Received | yes |
| `planned` | Planned | yes |
| `in_progress` | In progress | yes |
| `fixed` | Fixed — in next update | yes (the notification that a fix is coming) |
| `shipped` | Shipped | **no — closed** |
| `declined` | Not planned | **no — closed** |

NULL in the DB reads as `new` everywhere. Labels are emoji-free as of the Chalkline re-skin (ADR-004). Closed statuses (2026-07-04) are defined in `backend/database.py:FEEDBACK_CLOSED_STATUSES` and mirrored in `mobile/src/api/feedback.ts:CLOSED_FEEDBACK_STATUSES` — `/api/feedback/mine` excludes them server-side AND the mobile inbox hides locally-persisted notes whose merged status is closed (or that no longer come back from `/mine` for the signed-in account). If you add or reclassify a status, update both constants and this table.

## Feedback note length cap (2026-08-22)

| Invariant | Value | Where |
|---|---|---|
| Max characters in a feedback note's `text` | **8000** (was 2000 until 2026-08-22) | `backend/server.py:FEEDBACK_TEXT_MAX` (authority) · `mobile/src/api/feedback.ts:FEEDBACK_TEXT_MAX` (mirror) |
| Measured on | the **trimmed** body, in characters — the same string the client counts and the server stores | both |
| Over-cap response | `400 {"error": "text_too_long", "limit": <the cap>}` | `POST /api/feedback` |

**Why this is an invariant and not just a number.** The two copies ship on different cadences — the server through Render, the client through TestFlight — so a build in the field can hold either value. A client cap **above** the server's turns every long note into a permanent 400 (`retrySync()` re-POSTs it forever and it is never delivered); a client cap **below** the server's silently shortens what testers are able to say. The 2026-08-22 incident was the first of those: no counter, no cap awareness, and a compose sheet that cleared the draft regardless, so a long operator report vanished with no error anywhere.

`mobile/tests/check-feedback-capture.js` pins the two numbers to each other and runs in CI, so a one-sided change fails the build. The storage column is unbounded (`app_feedback.text` is `TEXT`) — this is validation only; see the data dictionary.

## Premium rankings import (D-058, 2026-08-15)

| Invariant | Value | Where |
|---|---|---|
| `source` enum (preset imports) | `dynasty_nerds`, `dlf` | mobile `rankPresets.ts`, analytics props, backend taxonomy |
| `via` enum | `browser`, `file` | mobile emitters, backend `CLIENT_EVENT_PROPS` |
| Source flags | `ranks.source.dynasty_nerds`, `ranks.source.dlf` — default **false**, client compiled-default **false** (never fail-open) | `config/features.json`, `FLAG_KEYS`, `useFeatureFlags.ts` |
| DN scoring → FTF board map | `PPR→1qb_ppr`, `SFLEXTEP→sf_tep` (exact); `SFLEX→sf_tep`, `STD→1qb_ppr` (nearest — labeled confirmation only) | `rankPresets.ts`, import confirmation UI |
| Contender rule | `contender_` files never apply to a dynasty board without explicit user override | `ImportRankingsSheet.tsx`, `check-premium-import.js` |
| Order-only rule | premium CSV `Value`/`Trend`/`PPG` columns are never sent to or persisted by FTF | `rankPresets.ts`, `rankings_import.py`, both check suites |

## Aggregate value presentation (2026-08-16, D-064)

Aggregate asset values shown to users are expressed as pick-equivalent labels
("≈N firsts", `_aggregate_pick_label`), never raw numerics — on every client,
ungated. Per-asset value uses the 8-rung `Tier` enum (server-computed). Raw
numeric values are a debugging/share-image-only representation (#277/#280).

## Projected slot value

Flag `picks.projected_slot_value` (default off; intended ON). Spec: [plans/pick-value-projected-slot/](plans/pick-value-projected-slot/design.md).

**The price** is step 2b of the waterfall above: `G × (1 + w·(ratio − 1))`, G = step 2's price. `ratio` is zero-sum across the league (each slot's column sums to 1), so a league's total next-draft-first value is unchanged. Every surface reads it through `server._priced_pick_value` with the league's projection hoisted once (`_league_pick_projection`), so the card, calculator, Picks screen, eveners, power rankings, calibration capture and Win-Now cannot disagree.

**The display contract (operator rulings 2026-11-11 and 2026-11-12, D-257).** A pick the projection priced shows its **projected slot**, which is its ORIGINAL team's **rank** in the league's projected order. Every team in the forecast is ordered by expected slot ascending, where the expected slot is `Σ k·p[k]` under the same distribution that set the price, with the playoff probability spread evenly over the playoff slots. Rank 1 is `"1.01"` and rank N is `"1.N"`, so every slot 1..N appears exactly once in a league. Equal expected slots (playoff locks all share the playoff slots' midpoint) are broken first by expected win-equivalents (`expected_record` W + ½T), fewer first, so the stronger team picks later. Roster id breaks any remaining tie. The win tie-break is used only when every team in the run carries `expected_record`. The slot is formatted by `pick_slots.slot_suffix` as `"<round>.<slot, two digits>"`, the same as D-090's real-slot labels (`"1.02"`, `"1.10"`, `"1.14"`). One function computes it, `pick_projection.projected_slot` (via `pick_values.projected_pick_slot`). **The slot is display only.** No price, sort or engine input reads it, and the price still reads the whole distribution.

| field | value | where |
|---|---|---|
| `name` / `label` (existing) | `"2027 1.02 · projected"`, `"2027 1.02 (from dondags) · projected"` — the plain-text marker `" · projected"` (U+00B7) so app builds that predate the fields still say it is a projection | every owned-pick name: deck-card `give_players[]`/`receive_players[]` `name`, `/api/trade/evaluate` `eveners[].name`, `GET /api/league/picks` `label`, power rankings `picks.items[].label`, team-overhaul assets `name`/`label`, Matches name arrays (`_pick_labels_by_id`) |
| `proj_slot` (new) | `"1.02"` | every ASSET payload above except the Matches name arrays (bare strings) |
| `proj_name` (new) | `"2027 1.02"` / `"2027 1.02 (from dondags)"` — the name with the slot in place of the round word and **no** marker | same as `proj_slot` |

Rules: both new fields are present **only** on a pick the projection priced, and absent (never null) on every other pick, which keeps today's exact name. A real D-090 slot wins: such a pick reads `"2027 1.01"` with no fields. **Clients never compose, split or parse these strings**: the new app prints `proj_name` followed by its own PROJECTED tag (accent colour per the design system), and falls back to `name`. Nothing keys, dedupes or hashes a pick by its display name — asset ids (`{league}_{season}_{round}_{original_roster_id}`) are unchanged. Win-Now's asset `name` (`"2027 Round 1 · <team>"`) and the og share card's labels are outside this contract and unchanged.

## Draft-pick year decay is PER ROUND — firsts are flat (D-079, 2026-08-19)

**How much a draft pick loses per season it sits in the future is a function of the pick's ROUND, and round 1 loses nothing.** A 2029 1st and a 2026 1st are the same number. Rounds 2, 3 and 4 keep decaying at 0.85/yr.

This is registered here because pick values reach users through five surfaces that must agree — the tier badge on `GET /api/league/picks`, the rung values on `/api/rankings` and `/api/trio`, the Draft Room board, the trade calculator's pick rows, and every deck card's `give_value`/`receive_value` — and because a client that re-derives "a far-out pick is worth less" locally would now contradict the server.

**The rule and its home.** `pick_values.year_decay(round)` is the single source; it reads `model_config` `pick_year_decay_r{1..4}` live through `trade_service._c` (see [config-reference](config-reference.md#draft-pick-year-decay-d-079--pick_valuespy-db-seeded)). Rounds past 4 clamp onto `_r4`, exactly as `pick_pool_value` clamps deep rounds onto the `(4, 'Mid')` seed. Every pricing scale routes through it:

| Site | Scale | What it prices |
|---|---|---|
| `pick_values.pick_pool_value` | engine value space | `draft_picks.pool_value` for owned league picks |
| `pick_values.discount_pick_value` | rung `pick_value` | the #207 year-explicit generic rungs on `/api/rankings` |
| `pick_values.market_pick_pool_value` | engine value space | ONLY the tail past DynastyProcess's published horizon — inside DP's window the market's own published year-over-year price stands and is never re-discounted |
| `database.compute_pick_value` | legacy 0–100 pick scale | the older `draft_picks.pick_value` column |

**Never** hard-code a per-year discount in a client, and never re-derive one from a pick's label year. `GENERIC_PICK_SEEDS` and the tier band cutoffs are unchanged by D-079 — the twelve rungs are current-year assets and were never year-discounted.

**Two observable consequences that are the point, not bugs:**

- A far-out 1st now badges in the **`first_1`** band, not `second`. D-320-2's rule ("the badge reflects today's value, not the pick's name") is unchanged; the value it reflects moved. Pinned by `backend/tests/test_league_picks_tier.py::test_far_out_pick_tier_is_the_discounted_band`.
- Swapping a 1st for a different-year 1st moves exactly zero value, so the optimizer sees no edge in it. That closes the year arbitrage behind the operator's "random 1st swap. Shouldn't happen" reports.

**Deploy-free revert:** set all four keys to 0.85 and `POST /api/feature-flags/reload`-equivalent for config (`PUT /api/admin/config/<key>`, which calls `trade_service.reload_config`). Pinned by `test_pick_year_decay.py::test_all_rates_at_the_old_constant_reproduce_the_old_behaviour`.

**Analysis, measured prod impact, and the external sources that DISAGREE with the round-1 call:** [docs/reviews/2026-08-19-pick-year-valuation.md](reviews/2026-08-19-pick-year-valuation.md).

---

## Monetization SKU ids, entitlement values & paywall config enums (2026-08-28, flags `monetize.*`, all dark)

Plan of record: [00-platform-foundation.md](plans/monetization/00-platform-foundation.md) §2.1/§4 + [pro-subscription/lld.md](plans/monetization/pro-subscription/lld.md) §3. Every string below is read by at least two of {backend projector, RevenueCat offering config, App Store Connect, mobile paywall, web `pro.html`, extension upsell} — a rename in one place is a silent no-sale in another.

**Store SKU ids (canonical).** These are what `GET /api/paywall/config` serves and what the RevenueCat offering's product identifiers must be:

| `product_id` | What it is | Projects to (`entitlement`, `source`) |
|---|---|---|
| `ftf_pro_monthly` | Pro, auto-renewing monthly. **$4.99** (Founding GM price) while the club is open → **$6.99** for new subscribers from the price rise (`club.closes_at`, 2027-01-02 04:00 UTC, App Store Connect's US start for the 2027-01-02 change). Intro offer: Apple's 1-month free trial (`trial_period` `"1 month"`) | `pro`, `apple_iap` |
| `ftf_pro_annual` | Pro, auto-renewing annual (hero SKU). **$24.99** (Founding GM price, `per_month_equiv` $2.09) while the club is open → **$34.99** (`per_month_equiv` $2.92) for new subscribers from the price rise. `per_month_equiv` is the annual price / 12 **rounded up** to the cent (legal's approved copy). Intro offer: Apple's 1-month free trial | `pro`, `apple_iap` |
| `ftf_founder` | Founder Lifetime, non-renewing; `expires_at` NULL = perpetual | `pro`, `founder_iap` |
| `ftf_season_pass_2026` | Season pass, year-labeled (`ftf_rookie_pass_*` is the rookie-season variant) | `pro`, `season_pass_iap` |
| `ftf_tip_199` / `ftf_tip_499` / `ftf_tip_999` | Tip jar, consumable ($1.99/$4.99/$9.99) — money with **NO entitlement**: `entitlements.is_tip_product()` stores the webhook event and grants nothing. **Served behind `paywall_tips_enabled`:** the config's `tips` array is `_PAYWALL_TIPS` (`{product_id, display_price}` only) while model_config `paywall_tips_enabled` is exactly 1 **and** the resolved platform is `ios` **and** the session is verified and not demo; otherwise `[]` (default 0; web, extension, unverified and demo always `[]`). release-lead sets the knob to 1 once the SKUs exist in App Store Connect ([tip-jar plan](plans/tip-jar/plan.md) §3 S1). A tip SKU **must** keep the `ftf_tip_` prefix — drifting out of it hands the tipper Pro via the default mapping (pinned by `mobile/tests/check-tipjar.js` §9 + `backend/tests/test_paywall_config.py`) | *(none)* |

**Tolerated aliases.** The 2026-08-27 IAP runbook named divergent App Store Connect ids. The canonical names above win (foundation doc), but `backend/entitlements._product_mapping` additionally accepts `founder_lifetime*` → `founder_iap` and `season_pass_*` → `season_pass_iap` so either ASC choice reconciles without a deploy. `pro_monthly_499` / `pro_annual_3499` need no alias — they fall through to the `apple_iap` default like any unrecognised subscription SKU. Aliases are a **reconciliation safety net, not a second vocabulary**: the paywall config, the client, and the docs use the `ftf_*` ids only. Conflict record: [iap-enablement/scope.md](plans/monetization/iap-enablement/scope.md) § "Surfaced conflict".

**Entitlement values** (the `entitlement` column, and the booleans in `GET /api/me/entitlements`): `pro` | `ad_free`. `ad_free` is implied by `pro` — a client must never compute one from the other beyond that implication. Statuses: `active` | `expired` | `revoked` | `refunded`.

**RevenueCat identity.** The `app_user_id` the client passes to `Purchases.logIn()` is the **working key** (`acct_*`, or the sleeper_user_id for pre-account users) — the same id `sess["user_id"]` carries, never the league identity. A pre-sign-in purchase arrives under RevenueCat's own `$RCAnonymousID:<uuid>`; the server reconciles it off `event.aliases` (`entitlements.resolve_rc_identity`), so the client's only obligation is to call `logIn` with the working key as soon as it has one.

**Paywall config enums** (`GET /api/paywall/config`, flag `monetize.paywall`; off → `{"enabled": false}` and nothing else):

- Page `id` / `kind` pairs, rendered in array order: `value_recap`/`trades_found`, `feature_grid`/`features`, `plans`/`purchase`.
- `body_ref`: `matches_preview` — the client substitutes 2–3 matches it has **already fetched**; the config route never recomputes trades.
- Feature keys (page 2): **none at launch, `features: []`** (#393 scope §2 item 3, "5c"; the page object stays). The grid may list only delivered gated features, and none of the earlier keys names one: `engine_knobs`, `extension_overlays` and `ad_free` aren't delivered, `portfolio` is free, and there is no league cap behind `unlimited_leagues`. A client renders the grid only when the list is non-empty (1.21.x does) and skips an unknown key; the paywall's value lines come from the client's copy (`mon.pay.*`). Product may later add real gated-feature keys, each with its copy, in the same change.
- Product `badge`: `best_value` (the only value today). `period`: `monthly` | `annual`. `hero`: exactly one product carries it.
- Product `trial_period`: `"1 month"` on both SKUs (Apple's 1-month intro offer; Apple has no 30-day duration). **`trial_days` is removed** (#393, 2026-10-27): a 1.21.x or older client renders "N days free" only when `trial_days > 0`, so its absence means no trial line. A client shows "free" copy only from StoreKit intro eligibility, never from a server duration.
- **`club`** `{name, closes_at, open}` and the dated fallback prices (#393, operator 2026-10-25): `name` is `"Founding GMs"`. **One instant, `server._PAYWALL_PRICE_RISE_AT` = 2027-01-02 04:00:00 UTC** (11 pm ET / 8 pm PT on Jan 1: App Store Connect's US start time for the price change scheduled for 2027-01-02, operator-approved 2026-10-28; a Jan-1 schedule would start at 11 pm ET on Dec 31 and break Terms §14.8's Founder price "by December 31, 2026"), not a knob or config: it **must equal App Store Connect's scheduled price change** (fallback only: StoreKit's price is authoritative; monetization-pm records the start time App Store Connect shows, setup §3d, and the constant moves if they differ), so it moves only with a reviewed deploy (head-eng 2026-10-27: the club closes at the price rise; no second copy of the date). `closes_at` is that instant, `"2027-01-02T04:00:00Z"`; `open` is `now < closes_at`; **`club.open` flips with the price rise**, both from one clock read per request. While `open`, the Founding GM prices: monthly `$4.99`, annual `$24.99` / `per_month_equiv` `$2.09`; from `closes_at` on, `$6.99` and `$34.99` / `$2.92` (pinned both sides: `2027-01-02T03:59:59Z` old, `04:00:00Z` new). `per_month_equiv` is the annual price / 12 rounded **up** to the cent. Existing subscribers keep their price through App Store price preservation; the config only describes what a new subscriber pays. The offer is the one place the trial terms and `closes_at` are shown. `GET /api/me/entitlements` `founder` (bool) uses the same cut-off: pro through a subscription whose ledger `INITIAL_PURCHASE` (first purchase or intro-trial start) predates `closes_at`; false on an unverified session.
- `tips`: `[]` at launch. `dismissible`: always `true` (no non-dismissible mode).
- `?platform=`: `ios` | `web` | `extension`; echoed back as `platform`. Unknown values degrade to `ios` rather than 400.
- **Fallback prices are dated (#393, operator 2026-10-25).** Before `_PAYWALL_PRICE_RISE_AT`, the **instant 2027-01-02 04:00:00 UTC** (11 pm ET / 8 pm PT on Jan 1: App Store Connect's US start time for the price change scheduled for 2027-01-02, operator-approved 2026-10-28; a Jan-1 schedule would start at 11 pm ET on Dec 31 and break Terms §14.8's Founder price "by December 31, 2026"), the config serves monthly `$4.99` and annual `$24.99` / `per_month_equiv` `$2.09`; from that instant on, `$6.99` and `$34.99` / `$2.92` (pinned both sides: `2027-01-02T03:59:59Z` old, `04:00:00Z` new). Fallback only: StoreKit's price is authoritative; monetization-pm records the start time App Store Connect shows (setup §3d), and the constant moves if they differ. `per_month_equiv` is the annual price / 12 rounded **up** to the cent. Existing subscribers keep their price through App Store price preservation; the config only describes what a new subscriber pays.
- **No `trial_days`.** Products carry no trial day count: the trial is Apple's 1-month intro offer (always "1 month", never "30 days"). Older clients render "N days free" only when `trial_days > 0`, so the absent key shows no trial claim; newer clients read the offer from StoreKit.
- **`display_price` / `per_month_equiv` are FALLBACK COPY.** On iOS the client renders the StoreKit-localized price from the matching RevenueCat offering; the server strings are US-English list prices that know nothing about storefront, currency, or promotional offers. `trial_eligible` is a claim about the SKU, not a per-Apple-ID promise — real eligibility is store-managed.

**Paywall analytics event names** (client-fired; registered in `backend/analytics_taxonomy.py` and all five classified NON_INTENT in `analytics_queries.NON_INTENT_EVENTS`): `paywall_viewed` {`source`, `platform`, `gate`, `kind`}, `paywall_purchase_initiated` {`product_id`, `source`}, `paywall_purchase_completed` {`product_id`, `source`}, `paywall_purchase_failed` {`product_id`, `user_cancelled`}, `paywall_restore` {`restored`}. `platform` is the config **variant** rendered, not the device platform (that is a `user_events` column derived server-side). Conversion truth is the server-fired `entitlement_granted` row, never these echoes.
- **`paywall_viewed.source`** (#393, a CLOSED set; analytics-lead's grant): `first_opinion` | `left_deck` | `gate` | `settings` | `preview_end` | `tip_jar` (plus `unknown` for an unlabeled push). `first_opinion` / `left_deck` = the offer trigger after the first opinion or on leaving the deck; `gate` = a locked action (a 402 or a pre-check); `preview_end` = the free page's end card; `settings` = Settings › See plans; `tip_jar` = the tip jar (`TipJarScreen`, Settings › Subscription › Support Fleeced). `source` is no longer the 402's `gate` string: that rides in its own prop.
- **`paywall_viewed.gate`** = the 402's reason, verbatim (the enum below, minus `verify_required`, which never reaches the paywall). **`paywall_viewed.kind`** = `find` | `send`, the locked action's family. Both ride ONLY when a locked action opened the paywall.

**Paywall gate answers and the client's routing** (#393; server #394/#395/#397, client M1 `mobile/src/api/client.ts` + `state/usePaywallGate.ts`). Every client keys off these strings, never off a subscription field:

- **402 body:** exactly `{"error": "pro_required", "gate": "<reason>"}`. `gate` is the closed enum `preview_used` | `trial_expired` | `lapsed` | `never_trialed` | `verify_required`. The first four open the standard paywall (headline by `kind`: `send` = `/api/trades/propose`, `/propose-espn`, `/propose-mfl`, `/queue`, `/respond-mfl`, `/matches/<id>/disposition`, `/standing-offer`, `/api/overhauls/<id>/send`; every other gated route is `find`). `verify_required` opens the **VerifySheet**, never the paywall, and is returned to every unverified session regardless of subscription (legal R28.9).
- **403 `{"error": "verification_required"}`** (the account-auth gate, which answers before the paywall on the trade routes) opens the same VerifySheet, but **only on a paywall-gated route** (#395's `gated` class). On a free route it keeps its existing banner behaviour and nothing else: the sheet never appears on free surfaces.
- **Only user-initiated calls open anything.** A call made with `background: true` (a poll, a prefetch, an auto-start) gets the rejection and opens nothing.
- **A session the server reported unverified** (`verification.session_verified === false`, not a demo) never sees the paywall or the trial offer: every paywall entry routes to the VerifySheet. After verifying, the original non-send call is sent once more and the server decides; a send is never re-sent without a fresh tap.
- **Web:** the 402 handler and the continue-on-iPhone state are onboarding-eng / eng-web's (not M1); the same `gate` enum applies.
- **The Founding GMs window and `founder`** (#393 M3, iOS; S1 `club {name, closes_at, open}` on `/api/paywall/config`, `founder` on `/api/me/entitlements`). The one-time welcome shows only after a successful purchase while `club.open === true` **and** the device clock is before `closes_at` (a config cached before the cut-off can't welcome a purchase after it); once per user (AsyncStorage `ftf_founder_welcome_shown_<user_id>`). `closes_at` decides; it is never rendered (no countdown). `founder` is **display only** (Settings › Subscription's club lines), never a gate or routing input, and a blanked (unverified) response reads as not a member. Settings › Subscription shows an unverified session one row, "Verify this session first", whatever the account holds (R28.9 3f).

**League pass** (flag `monetize.league_pass`, dark; [league-pass LLD](plans/monetization/league-pass/lld.md) §6–§8, D-281). A cross-client contract between `backend/server.py` (`paywall_config`, `me_entitlements`), `backend/league_pass.py`, App Store Connect, the RevenueCat `league` offering and the mobile client (`api/billing.ts`, `utils/leaguePass.ts`, `screens/LeaguePassScreen.tsx`):

- **Product** (in the "Fleeced Pro" group, ranked above the individual plans; source `league_pass_iap`): **`ftf_league_annual`**, $99.99/year, whose App Store introductory offer is a one-month free trial (D-281 addendum 2026-11-24; the discount tiers and promotional offers are gone). It lives in the RevenueCat offering **`league`**, never the default offering: the launch paywall renders every configured product matching a package in `current`.
- **`GET /api/paywall/config` `league_pass` block**: `{offering: "league", renews_at_price, products: [{product_id, display_price}]}`, served only while the server flag is on **and** the request carries `caps=league_pass`. The mobile client sends `caps=league_pass` only while ITS `monetize.league_pass` is on (`utils/leaguePass.paywallConfigPath`), so a flag-off request is byte-identical to the launch binary's. The price is fallback copy, as `products`: StoreKit's localized price wins. The free month is not in config: the client promises it only when StoreKit confirms this Apple ID is eligible (`api/purchases.checkIntroEligibility` → `utils/leaguePass.purchasePlan`); unknown reads as no free month.
- **`GET /api/me/entitlements` `league_passes`**: `[{league_id, platform, role: "buyer" | "member", covered_until, buyer_display}]`, present only while the server flag is on (absent otherwise; `[]` for an unverified session). `pro` keeps its meaning: a covered member's `pro` stays false. A client reads coverage as **`pro` OR a `league_passes` entry for THAT league whose `covered_until` is in the future, with its own `monetize.league_pass` on** (`utils/leaguePass.proForLeague`); with the flag off that is exactly `pro`. `buyer_display` is null unless the buyer opted in; a client shows "a leaguemate" then. UI only: the 402 gate decides.
- **Refusal reasons** (409 `{error, ...}` on `/api/league-pass/*`): `not_member`, `league_not_allowed`, `already_covered`, `already_buyer`, `refund_blocked`, `no_purchase`, `no_pass`, `cooldown` (with `can_repoint_at`). Each has its own client copy (`utils/leaguePass.REFUSAL_COPY_KEY`); an unknown reason reads as a generic failure. Pinned by `mobile/tests/check-league-pass.js` 1e, which reads this list from `docs/api-reference.md`.
- **Analytics:** purchases reuse `paywall_purchase_initiated` / `_completed` / `_failed` with the league product ids and the existing `source` values (no new client event). Restore on the league pass screen reuses `paywall_restore`.
- **Copy and the quote (legal R29.1-R29.63, 2026-11-26):** the `mon.lp.*` block is legal's approved wording; the disclosure names the product exactly as App Store Connect does ("Fleeced League Pass"). The quote renders, in order: league name, team count, the billed price (`mon.lp.quote.paid`, always the largest text), the free month (`mon.lp.quote.trial`, small, only when StoreKit confirmed it), the four cover lines `mon.lp.quote.t1`-`t4` (body text), the disclosure, the replaces/keeps line, Buy, Choose another league, then Restore purchases · Terms · Privacy. **"30 days"** in `mon.lp.unbound.body`, `mon.lp.move.body`, `mon.lp.quote.t3` and Terms §14.12(c) is tied to the server knob `league_pass_repoint_cooldown_days`: change the copy and the Terms first if the knob changes. Pinned by `mobile/tests/check-league-pass.js` 2b and 9h, and `qa/web/check_web_structure.py` POL-r29-league-pass.
- **Upsell pages (D-290, D-292; flags `monetize.lp_upsell_*`, on by default and baked into the app's first-paint defaults; iOS only):** once-per-user marks in AsyncStorage `ftf_lp_upsell_<page>_shown_<user_id>` (`page` ∈ `plans` \| `who` \| `free` \| `after`; only who, free and after are written), kept by the account reset. A purchase an upsell page led to carries `source` `upsell_plans` \| `upsell_who` \| `upsell_free` \| `upsell_after` on `paywall_purchase_*`: the paywall's own purchase after B or C carries that page's; LeaguePass opened from A's league row, B, C or D carries that page's; a Pro purchase straight from page A, with no step page, keeps the paywall's entry point; new events `league_upsell_viewed {page, source}` and `league_upsell_chosen {page, choice}`. The free month is shown only when `checkIntroEligibility` confirms it for the row it describes (`=== true`); prices only from StoreKit or this block.

### Roster coverage semantics (2026-09-04; dark)

`roster_evaluation.status` is `safe`, `blocked` or `unknown`; clients must never map unknown/missing/estimated evidence to a green safety claim. Safe refers only to checks with reported coverage. Dynasty values are not fantasy-point projections. A FLEX starter is already used and cannot simultaneously be called a backup. Picks cannot fill lineup slots. No mobile/web mount is shipped; the HTML mockup is an additive design review.

## Verified session activation

Clients must prove ownership before calling `/api/session/init`; legacy roster/profile fields are accepted but server-resolved values prevail. Mobile awaits existing Sleeper token replay before activation. `403 verification_required` is a recovery prompt, not an empty dataset. New account/Sleeper binding requires a matching live `sleeper_token`; provider sign-in alone does not authenticate a claimed Sleeper username.

Mobile source-link and init responses must still belong to the session that started them. Screen/form callbacks also check the current user and whether the component is mounted before adopting proof or navigating. An init response must not restore an echoed old session token.

Web and extension Sleeper sign-in use an explicit gesture to request proof from an open, trusted Sleeper tab. Only the resulting verified Fleeced session reaches the first-party page; the raw Sleeper token is never sent to that page or saved in extension storage. The bridge accepts the production web origin, not localhost. Both clients revalidate before displaying private cached boards. Browser ESPN/MFL entry currently directs users to mobile verification; selecting a public team is not proof of account ownership.

---

## Win Now objective and evidence semantics

Experimental beta; the release configuration enables `outlook.season_projections`, `trades.win_now` and `outlook.championship_probabilities` after operator acceptance of exploratory evidence on 2026-09-05. None of these switches asserts statistical calibration. New-model outputs use a dedicated API and UI. The existing `GET /api/league/outlook` display policy above, including the ban on legacy `odds.title_pct`, is **unchanged**.

- Objective enum: `wins` = expected wins in the next three remaining regular-season weeks; `playoffs` = make-playoffs probability; `championship` = experimental new-model title probability. Clients require both the championship flag and snapshot capability; no legacy estimate fallback.
- Probability wire values are fractions. `100 * (after-before)` is an absolute percentage-point change: 0.20 → 0.25 is **+5.0 pp**, not +25%. Missing/unsupported data is not zero. Win-count changes stay wins; lower expected seed is better.
- `max_dynasty_spend_pct` is a percent of the **fixed baseline roster-asset value**, not the outgoing package. API/UI bounds are 0–10%; market balance controls are 75–100% displayed / 0.75–1 on the wire. Server policy may be stricter. Neither fairness nor partner/budget gates relax to fill an empty result.
- Show buyer and partner impacts separately with evidence basis/confidence/coverage and declared/unknown intent. Market fallback is an estimate, never claimed as the partner's actual ranking board. Low standings alone is not rebuild consent.
- Preserve eligible trade server order. Standings sort a copy by expected seed and label the decimal Avg finish. Display uncalibrated-beta status and distinguish paired sampling ranges from forecast confidence intervals. Append the server's `meta.scoring_warning` when present; never invent or suppress that disclosure. Scope local jobs/results by viewer, league, objective and parameters; changing them, leaving the view or expiring evidence invalidates current work. Retained history is never a fresh recommendation.
- Win Now likes/passes use the separate scenario decision endpoint/table. They do not reach legacy swipe/queue/Elo learning and do not constitute the partner's action or a real league proposal.

Locations: `backend/win_now_api.py`, `win_now_service.py`, `win_now_optimizer.py`, `season_simulator.py`; `mobile/src/shared/types.ts`, `utils/winNow.ts`, `screens/WinNowScreen.tsx`; `web/js/win-now.js`. [Build and outstanding calibration](plans/win-now/BUILD.md).

## Team overhaul enums

Shared by `backend/overhaul_service.py` and `mobile/src/api/overhaul.ts` (the one TypeScript definition; screens import from it). Contract: [plans/team-overhaul/BUILD-CONTRACT.md](plans/team-overhaul/BUILD-CONTRACT.md) §1, §5–§7.

- **Outlook** — `push_all_in` | `blow_it_up`. The evaluator adapter maps these to the engine's utility names `championship` / `jets`; that mapping lives server-side only and is applied to the generation context dict, never written to league preferences.
- **Overhaul status** — `setup` → `reviewing` → `assembled` → `executing` → `complete`; `archived` is terminal.
- **Decision** — `like` | `pass` | `undecided`. Overhaul decisions never reach the swipe / Elo learning path.
- **Availability** — `fresh` | `stale`.
- **Attempt state** — `queued`, `sending`, `proposed`, `send_failed`, `outcome_unknown`, `accepted`, `declined`, `expired`, `withdrawn`, `invalidated`, `resolved_elsewhere`, `stale`. **Live** = `queued | sending | proposed | outcome_unknown`. User-assertable (`/attempts/{id}/status`) = `declined | withdrawn | expired`, only from `proposed | outcome_unknown`. Terminal states never regress (compare-and-swap in `overhaul_store.transition_attempt`). Refresh sweeps stuck live states after `LIVE_STUCK_AFTER_S` (300 s): `sending → outcome_unknown`, `queued → stale`, both `state_source: server` with `error.code: worker_lost`. `accepted` is ownership-derived only; an un-arrived receive side made solely of picks never terminalizes an attempt unless a live traded-picks read confirms it.
- **Attempt state source** — `server` | `provider` | `ownership_refresh` | `user_reported`.
- **Package status** (derived at read time) — `open` | `pending` (a live attempt exists) | `complete` (an accepted attempt) | `blocked` (no fresh liked alternative left). Package `reason` — `outlook_move` | `recover_own_first`; `advisory_rank` is 1 only for `recover_own_first`.
- **Recovery state** — `owned` | `missing_with_known_holder` | `unknown` | `unsupported` | `not_yet_available`. An empty pick table is `unknown`, never missing. `draft_order_rule` is `unknown` unless the league payload carries a rule.
- **Shortfall reason** — `insufficient_likes`, `overlapping_sells`, `competing_incoming`, `no_return_supply`, `recovery_unresolved`, `roster_limitation`, `stale_ownership`, `budget_restriction`, `search_exhausted`.
- **Validation codes** (`ValidationReceipt.blockers[].code` / `warnings[].code`) — blockers: `give_overlap`, `receive_overlap`, `asset_not_owned`, `counterparty_asset_not_owned`, `pool_violation`, `capacity_exceeded`, `lineup_illegal`, `offer_stale`, `offer_not_liked`, `tier_duplicate_counterparty`, `asset_reserved`, `reconnect_required` (send platform, `auth_state != linked`; names the platform), `pick_unsupported_on_platform` (ESPN: a selected offer holds a pick on either side; carries `package_id` + `offer_id`); warnings: `recovery_unresolved`, `depth_reduced`. `unknowns[]` carries `capacity_unknown`, `counterparty_roster_unknown` and the `trade_roster` unknown strings verbatim.
- **Capabilities.auth_state** — `linked` | `unlinked` | `expired` | `unverified` | `n/a` (a platform with no send path, e.g. Fleaflicker). Mirrors the platform's link-status GET: Sleeper (stored token, expiry), MFL (stored cookie row **or** the session-only cookie; MFL never reports `expired`), ESPN (both cookie halves + `verified_at`; `expires_hint_at` in the past → `expired`). `can_propose` = `linked` + that platform's send flag on (`trade.send_in_sleeper` / `trade.send_in_mfl` / `espn.send`). `can_propose_picks` — `true` on Sleeper and MFL, `false` on ESPN. `can_read_terminal_status` and `can_withdraw` are always `false`; `supports_conflicting_offer_race` is `supported` on Sleeper (owner-confirmed 2026-09-07) and `unverified` on MFL/ESPN.
- **Handoff mode** — `send` (Sleeper, MFL, ESPN — every platform in `overhaul_service.SEND_FLAGS`) | `copy` (any other platform, with `text`).
- **AttemptView.provider_status** — the provider's own status word on a `proposed` attempt (`mfl_status` / `espn_status`), `null` on Sleeper; `provider_transaction_id` is `null` on MFL, which returns none.
- **Id prefixes** — `ovh_` (overhaul **and** offer), `rm_` (roadmap), `pk_` (package), `bt_` (batch), `at_` (attempt); all 12 hex.

---

## Calibration tags and scale

Unavailable-rule failures use a platform-neutral explanation; do not tell an unsupported Sleeper league to try Sleeper. Membership and credential failures explain reconnection to the caller's own team. An account-binding limitation is separate and does not promise that reconnection solves the shared import-binding design. Genuine insufficient surviving comparisons retain the distinct `comparison_too_few` message. These codes never expose provider credentials or private input details.

New round `outlook-v2-v3-1` keeps the same neutral card/Yes-No/reason-tag wire contract. `current`/`value_core` are installed-client aliases for the exact owner versions named only in private attribution and completed results. SessionView may show `captured_at`; it never carries arm assignment. A shown exercise stays frozen even before its first answer. First-answer retries are idempotent; changed retries conflict. New binaries show as-of and limited-sample context and reopen completed results; older binaries retain first-run voting/immediate results but do not reopen completed results via Start. No client writes organic trade/rank events for Calibration.

In-app blind grading — value-core Gate 2, flag `grading.blind` ([plans/blind-grading/](plans/blind-grading/)) — has one wire vocabulary shared by the service and the mobile client. **`backend/blind_grading.TAGS` and `mobile/src/api/grading.ts` `GRADING_TAGS` are the same seven strings in the same order**, and `blind_grading.validate_answer` rejects anything else with 400 `invalid_body`:

| Key | Mobile label (`GRADING_TAG_LABELS`) |
|---|---|
| `overpay` | Overpay |
| `they_wont_accept` | They won't accept |
| `junk_filler` | Junk filler |
| `too_small` | Too small |
| `wrong_for_my_window` | Wrong for my window |
| `wrong_for_their_window` | Wrong for their window |
| `same_guy_again` | Same guy again |

- **Scale:** `grade` is an integer **1–5** on the wire (the prompt is "Would you send this?"). **Since app 1.21.3 (2026-10-14) the client offers only Yes / No and sends `5` / `1`** (testIDs `calibration.yes` / `calibration.no`); older builds still send any of 1–5, and the server accepts both. `share_ge_4` is therefore the Yes rate for new sessions. A bool, a string `"4"`, 0 or 6 is rejected. `{skip: true}` is the only alternative; it must travel with no tags, and `skip` counts only when it is exactly `true`. Tags are de-duplicated server-side and stored in `TAGS` order.
- **Arm names:** `current` | `value_core` (`blind_grading.ARMS`). They appear on the wire only in `results` and the admin report, and in the client only in `components/GradingResults.tsx` (`ARM_LABEL`: "Today's engine" / "New engine"). No other response, component or copy may name one — `mobile/tests/check-blind-grading.js` and `test_blind_grading_e2e.py::test_no_response_reveals_an_arm_until_results` pin it *(verify after P1/P2/P3 merge)*.
- **Neutral card keys:** `GradingTrade` = `{partner_name, give, receive}`; `GradingAsset` = `{id, name, position, nfl_team, age, value}` with `position` ∈ `QB` | `RB` | `WR` | `TE` | `PICK`, `nfl_team` / `age` null for a pick, `value` int or null. Exactly these — a field added on either side is a blinding change and goes through the plan's change control.
- **Session status:** `building` | `open` | `completed` | `failed`; `SessionView.error.code` ∈ `value_core_too_few` | `value_core_failed`. Ids are 18-digit decimal strings.
- **The CSV tool differs on purpose.** `backend/eval/blind_grade.py`'s `TAGS` still say `never_accept`, `wrong_my_window`, `wrong_their_window`; aligning it is a follow-up (plan decision D7), not drift to fix in passing.

**Locations:** `backend/blind_grading.py` (`TAGS`, `ARMS`, `validate_answer`), `mobile/src/api/grading.ts` (`GradingTag`, `GRADING_TAGS`, `GRADING_TAG_LABELS`, the wire interfaces), `mobile/src/screens/CalibrationScreen.tsx` (`TAG_CHIPS` — testIDs `calibration.tag.<key>`; `GRADE_BUTTONS` — `calibration.grade-1` … `-5`), `mobile/src/components/GradingResults.tsx` (`ARM_LABEL`).

### Bottom-bar third slot — Calibration or Draft, never both

The mobile tab bar is **Rank · Acquire · [Calibration | Draft | —] · Matches · League** and never exceeds five tabs. The third slot is decided **once at `TabNav` mount** from the merged flag map (`useFeatureFlags.getState().flags`, never `useFlag`): `showCalibrationTab ? Calibration : showDraftTab ? Draft : null`. `grading.blind` (on for every app user) wins the slot over `draft.tab` (the seasonal switch, false since 2026-10-02), so while Calibration is on nobody has a Draft tab even in draft season, and with both flags off everyone sees four tabs. The Draft Room stays reachable from League › Rookie draft (`draft.room`) and the Acquire mode strip's Draft chip. testIDs: `tab.calibration` / `tab.draft` (the Draft `<Tab.Screen>` block survives verbatim in source, so `testid-lint.sh` keeps resolving `tab.draft`). Analytics: `tab_selected.tab` / `from_tab` gain `calibration` and stop carrying `draft` while the flag is off — `tab` is a free string, no taxonomy edit ([data dictionary](data-dictionary.md#tab_selected-values-user_events)).

**Locations:** `mobile/src/navigation/TabNav.tsx` (`showCalibrationTab`, `showDraftTab`, the slot ternary), `config/features.json` + `backend/tests/fixtures/flags/*.json` (`grading.blind`, `draft.tab`), `mobile/tests/check-blind-grading.js` (assertion 6), `backend/tests/test_rookie_ranks_editable.py` (the `draft.tab` mirror and the mount-once predicate).

---

## App version int — the minimum-version gate (B8)

The server and the mobile app must encode an app version the same way, or the gate blocks the wrong builds. One encoding, used on the wire and on both sides:

**`major * 10000 + minor * 100 + patch`** — `1.22.0` = **12200**, `1.21.4` = 12104, `2.0.0` = 20000. Minor and patch are 0–99 (the field width); a version that is not exactly three dot-separated integers in range (`1.22`, `1.22.0-beta`, `1.100.0`) has **no** int, and an app with no int is never gated.

- **Server:** `model_config.app_min_version` (Float column, seeded 0) served by `server._app_min_version` as the top-level int `app_min_version` on `GET /api/feature-flags`. **0 = off.** A missing, NaN, infinite, fractional or negative stored value serves 0. Writes are refused unless 0, or a version int ≤ 99999 and ≤ the next minor above `mobile/app.json` (`backend/app_version_policy.py`, whose `version_int` mirrors the mobile `versionInt`). The client stays permissive on purpose; the server is the guard.
- **Update target:** `model_config.app_store_live` (seeded -1), served as the top-level int `app_store_live`: **1** App Store, **0** TestFlight, **-1** unset; anything else serves -1. Mobile `appStoreLiveOrUnset` accepts exactly 1 or 0 (else -1), and `updateGoesToAppStore(served, now, APP_STORE_LIVE_FROM_UTC)` honours 1/0 and otherwise uses the compiled UTC instant `2026-11-18T08:00:00Z`.
- **Mobile:** `utils/appVersion.ts` — `versionInt(Constants.expoConfig?.version)` for the build's own int (the same source `api/client.ts` sends as `X-App-Version`), `minVersionOrOff` for the served field (a positive safe integer, else 0), and `shouldBlockForUpdate(min, appInt)`, which blocks only when `min > 0`, `appInt` is known and `appInt < min` (equal never blocks). The min comes only from a **resolved** fetch and is never cached, so a failed or timed-out fetch never gates.
- **Version source (G-012):** the gate parses `app.json` `expo.version`, but the bare workflow ships the native marketing version. `mobile/app.json`, `Info.plist` `CFBundleShortVersionString` and every `MARKETING_VERSION` in `project.pbxproj` must stay equal — `mobile/tests/check-update-gate.js` §6 fails the build when they drift.
- **Events** (client-fired, both NON_INTENT): `update_gate_shown` (once per gate show) and `update_gate_tapped` (the Update tap), each with exactly `{min_version, app_version_int}` — both ints in this encoding. No version string, no platform prop, no ids.

**Locations:** `backend/database.py` (the two `_MODEL_CONFIG_DEFAULTS` rows), `backend/server.py` (`_update_gate_fields`, `_app_min_version`, `_app_store_live`, `feature_flags_route`, the `admin_config_update` check), `backend/app_version_policy.py`, `scripts/set_knob.py`, `backend/analytics_taxonomy.py` + `backend/analytics_queries.py` (the two events), `mobile/src/utils/appVersion.ts`, `mobile/src/api/flags.ts` (`fetchedAppMinVersion`, `fetchedAppStoreLive`), `mobile/src/state/useFeatureFlags.ts` (`appMinVersion`, `appStoreLive`), `mobile/App.tsx` (the decision and the render fork), `mobile/src/screens/UpdateGateScreen.tsx`. Pinned by `backend/tests/test_min_version_gate.py` and `mobile/tests/check-update-gate.js`.

### Roster setup tier page: the page's placement mirrors the server's (D-233)

The app's tier page (`mobile/src/utils/rosterSetup.ts` `applyTierMove`, `tierRebase`) shows a moved player where `ranking_service.apply_tiers_subset` will put him for a `scope: 'roster'` save: at the bottom of the new tier when moved up, at the top when moved down, judged against the tier the server currently holds him in (the save baseline, not the page's first layout). Ids are posted in page order within a tier and the server fills slots in posted order. The eight tier keys and their order are the shared `TIER` ladder. Change the placement rule on one side, change the other.

### Stored weekly projection results

Mobile Projected standings, League Summary and web League Summary read the same stored batch contract. They must not trigger simulation/provider fetch on entry or fall back to a differently attributed computed model while `league.projections` is enabled. Display expected and modal W-L-T separately; picks are unconditional, expected pick is conditional with sample threshold/null (web only since D-285; see the table below). Ownership applies only to the selected year/round. Weekly inputs remain visibly dated. Read/refresh failures retain same-context last-valid output; switching account/league clears it. Unadmitted missing coverage never becomes zero; finite modeled omissions retain explicit provenance.

Still shared by both clients: the stored contract above, never simulating on entry, expected and modal records shown separately, playoff and miss chances through the one D-262 helper per client, ownership for the selected year/round only, and the "(free agent)" lineup marker. Decoder consistency and simulation invariants are separate from predictive accuracy.

**Deliberately different since D-285 (2026-11-25, mobile only; web unchanged):**

| Shown by | Web (`web/js/league-projections.js`) | Mobile (`StandingsScreen`, `LeagueProjectionDetail`) |
|---|---|---|
| Modeled scoring omissions ("Partial Sleeper data", per-player partial contributions, "not confirmed zeros") | yes | no |
| Weekly Max PF target vs simulated average, "not calibrated" sentence, advanced diagnostics | yes | no |
| Weekly win / tie / loss odds and score SD | yes | win chance only (whole percent) |
| Conditional expected pick if the team misses (with its sample threshold / null) | yes | no; a 10th–90th percentile "likely pick" range at a 25%+ miss chance instead |
| Remaining weeks' matchup table, SoS column, stat rows | no | yes |

The table is the rule: a change to either column is a decision, not drift. No web page loads `league-projections.js` since the 2026-11-25 launch cut, so no user sees the web column today; reversing that cut brings the difference back into view.

### Max PF moves (2026-11-12, D-258, flag `league.max_pf_moves`)

Shared between the server and the app ([contract](plans/league-projections/max-pf-trade-away/contract.md)): the `max_pf_moves.state` enum (`ready`, `no_moves`, `unavailable`, `no_miss`, `draft_order_not_maxpf`, `after_trade_deadline`, `season_over`; an unknown state renders nothing), the `reason` set (open: an unknown reason takes the generic line), the draft-order values (`maxpf_lowest_first`, `reverse_standings`, `lottery_or_other`, request-only `not_sure`), and the formatting rules of contract §11 (whole-point changes with `−`/`+` and plain `0`, whole percents with `<1%` / `>99%`; since D-263 the pick if you miss is shown as the most likely pick and its chance, `1.03 (24%)`, never as the one-decimal average). The section opens by default when the unrounded playoff chance is ≤ 0.45 (`recommendation.REBUILDING_MAX`) or the saved outlook is `rebuilder` or `jets`. The playoff band is server-classified and never re-derived. Labels are served, never composed. Every list says it is the **largest possible change** (it assumes nothing that would start comes back), and the copy never says "tank". **Listing rule (v1.1, 2026-11-13, D-261):** the app lists every saved row in `ready` and `no_moves`, largest max PF drop first (5, then Show all up to 8), passing or not, with no per-row pass marker; when no listed row and no listed combined entry passes it shows "None of these changes your projected pick on its own." above the list; "No single player moves your projected pick by a visible amount." is only for a block with zero rows. Combined lines ("Top 2 together: A and B", "Top 3 together: A, B and C") follow the row formatting rules, drop when any member left the roster, and never offer Find trades. The server keeps `version: 1` and decides `state` from rows alone, so builds ≤ 191 (passing rows in `ready` only) are unaffected. **Most likely pick (2026-11-14, D-263):** the server derives `most_likely_pick` at read time (the saved non-playoff slot distribution renormalised to a miss; ties to the earlier slot; label from `pick_slots.slot_suffix`); the app never computes it, shows both sides of a row even when the labels match, and leaves the part out when the field is absent. `pick_if_miss` stays on the wire for builds ≤ 192.

### Playoff targets (2026-11-14, D-264, flag `league.playoff_targets`)

Shared between the server and the app ([contract](plans/league-projections/playoff-targets/contract.md)):

- **The seller rule lives on the server only.** A team is selling when its playoff probability in the forecast run is strictly below 0.5 (unrounded), or its manager's saved outlook is `rebuilder` or `jets` (`backend/league_projections/playoff_targets.py` `is_seller`, applied in the weekly job and again on every read). An inferred outlook never counts. The app never decides which teams are selling and never receives a league-mate's saved outlook; it states the rule in one sentence (C-ELIGIBLE).
- The `playoff_targets.state` enum (`unavailable`, `season_over`, `after_trade_deadline`, `clinched`, `eliminated`, `near_certain`, `no_sellers`, `no_targets`, `ready`; an unknown state renders nothing) and the `reason` set (open: an unknown reason takes the generic line).
- **Default open is the complement of Max PF moves.** Playoff targets starts open when the state is `ready` / `no_targets`, the viewer's unrounded playoff probability is above 0.45 and the saved outlook is neither `rebuilder` nor `jets`; Max PF moves starts open in exactly the other cases. One constant (`utils/maxPfMoves.DEFAULT_OPEN_MAX_PLAYOFF`, the `REBUILDING_MAX` cut) serves both.
- Formatting: the lineup gain is a whole number with a leading `+` from the integer field; every playoff chance goes through the D-262 rule below (the viewer's with the baseline's proof, a team's with that team's proof).
- The app never re-computes a number, and every string comes from the contract's §10 table (`mobile/src/utils/playoffTargetsCopy.ts`, compared both ways by `mobile/tests/check-playoff-targets.js`). The footer must keep saying what the number assumes: nothing given up, no starter going back, the true gain usually smaller.
- The hand-off pins the **receive** side (`finder_target_pinned {side: receive, source: playoff_targets}`); Max PF moves pins give.

### Team direction: the Home playoff card (2026-11-15, D-265, D-270, flag `league.direction_card`)

Shared between the server and the app ([spec](plans/league-projections/direction-pages/spec.md) §5, §7):

- **The band cuts are server-owned settings**, `config/league_projections.json` → `team_direction.middle_min` 0.35 and `middle_max` 0.65, on the unrounded playoff chance: `low` below 0.35, `middle` from 0.35 up to (not including) 0.65, `high` from 0.65. The lean cut is the fixed `recommendation.REBUILDING_MAX` (0.45, inclusive to the draft pick), the same cut that decides which Standings section starts open. The app never compares a probability: it shows `band`, `primary` and `options` as sent (`mobile/src/utils/directionCard.ts`, guarded by `mobile/tests/check-direction-card.js` I1/I5).
- **One "offered" rule.** Whether each Improve page is offered is `team_direction.options`; the card's sheet and the pages' other-page link both read it when the block is on the read (the pages fall back to the step-1 rule over the two feature blocks when it is not).
- The `options.*.reason` set is open; the sheet's disabled-row line comes from the spec's §7.3 table (`utils/directionCardCopy.ts`) and an unknown reason reads "Not available right now."; `feature_off` hides the row.
- **The projected pick is served, never composed**: the D-257 label (`pick_projection.slot_ranks`), equal to `max_pf_moves.baseline.label` (`backend/tests/test_team_direction.py`), null for a `reverse_standings` / `lottery_or_other` draft order.

**Locations to update together:** `backend/league_projections/team_direction.py`, `config/league_projections.json`, `mobile/src/utils/directionCard.ts`, `mobile/src/utils/directionCardCopy.ts`, `mobile/src/utils/directionPages.ts` (`offered`), the spec §5 and §7.

### Playoff odds: 100% and 0% need a proof (2026-11-13, D-262)

Operator 2026-11-13: a playoff chance prints as 100% only when the team has mathematically clinched, and 0% only when it is mathematically eliminated. The server proves both from the rules and saves them on every forecast team (`playoff_clinched`, `playoff_eliminated`; absent = not proven). The rule, identical in `mobile/src/utils/playoffOdds.ts`, `web/js/playoff-odds.js` and `backend/league_projections/clinch.py` (`odds_text`):

| The surface would print | Proof | Prints instead |
|---|---|---|
| 100.0% (one decimal) | not clinched | `>99.9%` |
| 100% (whole percents) | not clinched | `>99%` |
| 100% (5-point steps, outlook chip) | none exists | `>95%` |
| 0.0% (one decimal) | not eliminated | `<0.1%` |
| 0% (whole percents) | not eliminated | `<1%` |
| 0% (5-point steps) | none exists | `<5%` |

"Would print" means the surface's own rounding (one decimal: `toFixed(1)`; whole: round half up; 5-point: `round(p·100/5)·5`), so every other value prints exactly as before. A proven clinch prints the surface's own 100 (`100.0%` / `100%`). A miss-the-playoffs chance mirrors it: 0% needs a clinch, 100% an elimination. Surfaces without a proof (Win Now, the `outlook.odds` chip) always take the unproven form. Sort: by probability, then at an equal probability a proven clinch above an unproven `>99.9%` and a proven elimination below an unproven `<0.1%`. The Max PF moves baseline carries the viewer's proof, which also governs every row's and combined entry's "after" (the proof is roster-independent). Bye, pick, top-3 and title odds are not covered.

### Best-available weekly projections (engine v4)

Both clients distinguish known scoring subtotals, unpriced player data, historical team fallback and authoritative completed lineup totals. Missing negative coefficients mean a subtotal is not necessarily a lower bound. An observed official total has no historical blend or score simulation even if individual points are missing. Known Max PF conditioning shows original target, achieved feasible bound and adjusted target; no unchanged-60/40 claim on a corrected branch. Stored weekly results and same-context last-success retention remain shared.
Calibration MFL native ranges are server-side captured facts, never client-authored lineup or credential instructions. Both versions use the identical frozen rule family and quality gates. Public blind cards still omit private model attribution and counterparty boards; fixed defenders never appear as proposed assets. Caller authentication is account-scoped; canonical roster/pick ownership is seat-scoped. No new client version or UI flow is required by the native-range repair.

### Mobile trade admission during preference saves

Mobile model and fair searches wait for pending preference/input writes within the original endpoint deadline. DNA's coalesced autosaves form one transition. A failed save after the tap is explicit, including when failure precedes destination mount. The original tap/search ID, detached requested terms and immutable account/token/league/format authority survive the wait. The admitted data revision is captured only when writes are settled; subsequent input changes refuse old cards with retry, while replaced account/context attempts cannot mutate the current screen. This is a client lifecycle rule, not server proof reuse or a latency acceptance claim.
