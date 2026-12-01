# Data Dictionary

*Jump via the TOC — read sections, not the file.*

Source of truth: `backend/database.py`. Keep this file in sync when adding/changing tables or columns. DB: SQLite at `data/trade_finder.db` (overridable via `DATABASE_URL`). All tables defined as SQLAlchemy Core (`metadata`).

## Private prepared trade inventory

Additive SQLAlchemy Core tables, bootstrapped through normal metadata registration;
no account/session is created by preparation. These are private operational and
offer-evidence records, **not** human exposures, decisions or acceptance labels.
Release evidence: [status](plans/prepared-trade-inventory/status.md).

| Table | Grain and fields |
|---|---|
| `prepared_trade_inventories` | One replaceable artifact per unique `scope_key`: `inventory_id` PK; owner `user_id`, `league_id`; `schema_version`, original `created_at`/`expires_at`; `dependency_hash`, `model_hash`, `card_count`, `payload_sha256`, encoded `payload_json`; adoption lease `adoption_token`/`adoption_lease_until`, durable `adoption_prefix`, frozen `adoption_json` and its `adoption_sha256` checksum. |
| `prepared_trade_sweeps` | One immutable idempotency/cohort binding: `sweep_id` PK, unique `idempotency_key`, `cohort_hash`, aggregate `coverage_json`, `created_at`, `updated_at`, `status`, initial `target_count`, `deleted_count`. Cohort coverage includes discovery completeness/reasons and survives restart separately from resolved target counts. |
| `prepared_trade_targets` | One scope per sweep, unique `(sweep_id,scope_key)`: `target_id` PK, `user_id`, private `payload_json`, `status`/safe machine `reason`, `attempts`, `max_attempts`, `available_at`, `lease_token`/`lease_until`, resulting `inventory_id`, `updated_at`. |
| `prepared_trade_participants` | Compound PK `(subject_kind,subject_id,participant_user_id)` plus owning `user_id`. Indexes every manager whose data the target/artifact consumes, including canonical coowner identity and non-app opponents. |
| `prepared_trade_worker` | Singleton `worker_id` with `lease_token`, `lease_until`, `target_id`; serializes background preparation claims across workers and permits expired-claim recovery. |
| `prepared_trade_manifests_v2` | `inventory_id` PK, indexed `scope_key` and nullable unique `active_scope_key`; owner/league, `state` staging/validating/sealed/retired, original target/generation token and timestamps; compressed `header_json`/`metadata_json` with checksums, `root_sha256`/`tree_sha256`; card/impression/ghost/node/page counts; adoption token/lease, independent card and ghost prefixes, frozen adoption JSON/checksum. Only sealed active rows are adoptable. |
| `prepared_trade_pages_v2` | PK `(inventory_id,kind,page_index)`; kind cards/impressions/admission; contiguous original, real-card and ghost ordinal ranges; logical/encoded byte counts, compressed payload/checksum and sealed-root proof. Admission pages contain compact exact disposition/source/expiry identities, not native proof copies. Page boundaries do not alter card IDs/order or publication batches. |
| `prepared_trade_nodes_v2` | PK `(inventory_id,snapshot_id)`; bounded compressed original diagnostic row, logical/encoded byte counts, checksum and sealed-root proof. Original scoped snapshot ID, packing and capture time survive publication unchanged. |

Scope includes account working-user, league, canonical league-user, scoring format
and exact request key (including fairness). The logical payload is a checksummed,
versioned strict-JSON envelope containing scope, participants, identity lifetime,
dependency/model receipts, full ordered card bundle and deferred publication effects.
The card bundle preserves explicit runtime fields, original public snapshots,
immutable valuation proofs, source-like links, candidate-set membership and scoped
diagnostic snapshots. No pickle/arbitrary class reconstruction or credentials.
The legacy v1 inventory `payload_json` stores `prepared-zlib-base64-1:` followed by base64-encoded zlib
(level 6) bytes. `payload_sha256` binds the original canonical UTF-8 JSON, not its
compressed representation. Limits are 64 MiB logical JSON and 2 MiB encoded SQL
value (including prefix). Exceeding either fails visibly without truncating offers
or replacing the previous artifact. Decoding is bounded while inflating and rejects
invalid base64/UTF-8, incomplete or trailing streams, and checksum mismatches.
Legacy plain JSON remains readable only within both limits; no unknown codec is
accepted. This compression is unrelated to HTTP content encoding.

New preparation uses v2 sealed manifests and `prepared-page-zlib-2:` child values,
bounded to4 MiB logical /768 KiB encoded per page/node, at most100 records per
page. Total inventory size is not an offer-count limit. A separate conservative
2 MiB SQL statement parameter budget covers all batched writes, including actual
adoption evidence. Existing candidate-set JSON remains byte-exact and indivisible;
an oversized candidate or metadata record fails explicitly. Source/identity/model
receipts are checksummed in the bounded header; candidate/job/deferred-mutation
metadata is separately bounded. Participant index kind `inventory_v2` is inserted
before any private child content. Freezing the descriptor root before semantic
validation prevents unchecked appends or changed descriptors from being blessed
by a later root. The sealer alone adds a reserved attestation to metadata, bound
to validated tree/header/original metadata, counts and codec/validator versions;
the final manifest root also binds that attestation. Caller metadata cannot supply
it. Atomic head replacement retires the prior manifest; failure leaves the previous
active inventory intact. No private JSON can self-certify global validity.

Maximum eligibility is 24 hours from original creation and is never extended on
read. Physical pruning follows successful maintenance, including with rollout off;
it is not an exact-time deletion guarantee. Original card expiry and current-source validation can reject an artifact
earlier. A valid empty inventory is distinct from missing/error. Receipts bind
semantic inputs rather than provider poll timestamps or replace-sync surrogate IDs;
a receipt hash by itself does not prove source freshness. Adoption records the
original immutable evidence using actual publication time before public exposure.

The full dependency receipt remains mandatory for each new adoption. A separate
in-memory active-adoption receipt excludes computed feedback ratings and action
history, not explicit inputs: persisted member rankings/confidence, preferences,
user ranking settings, source/model data and ranking-only comparison evidence stay
bound. Only recognized `trade`/`disposition` swipe rows are excluded; NULL and
unknown types remain inputs. Current pass/source-like/awaiting/match state is
checked per publication/read instead of being held immutable. No additional
decision, match, view or acceptance label is manufactured by either receipt.

Account deletion removes entire disposable inventories and targets that contain
any resolved deleted participant/alias, in the account lifecycle transaction, and
fences late claims. It does not rewrite or anonymize retained trade history.
Account export includes owned prepared inventory/target metadata, counts, hashes
and participant rows, but excludes both tables' `payload_json` and internal
adoption/worker lease tokens. These payloads contain other managers' private
inputs and evidence, not just the requesting user's data. Exported
v2 manifests also omit `generation_token`, `adoption_token`, `header_json`,
`metadata_json` and `adoption_json`; child pages/nodes are not exported at all.
All v2 manifest states containing private data, including incomplete/retired work,
are removed when any consumed participant is deleted. Exported
`deck_impressions.features_json` omits only the new top-level `prepared_runtime`
recovery record; existing feature fields and the JSON-text contract are preserved.
Stored payloads and impression evidence remain unchanged.
Operational aggregate counts never imply an actual card view.

## Bilateral evidence (existing JSON columns)

No table/column migration is added for `owner_v2_bilateral`. Existing private
`deck_impressions.valuation_json` stores immutable exact-package evidence with
generator/version, captured market values/source hashes, per-asset personal-source
coverage, both owners' intent and suitability components, weaker-side/total support,
and policy coefficients. Unknown/partial personal evidence is explicit. Numerical
support and ranges are heuristic, not acceptance probabilities or confidence intervals.
`model_arm` and `policy_variant` identify the actual generator; a later selector
change must not reattribute a prior disposition, match, or valuation snapshot.

The default-dark revision `owner-v2-bilateral-2` additionally captures a private
request-level `input_evidence` envelope with schema `owner-age-evidence-1` and
`used_in_model=False`. Each age row records validated selected age or Unknown,
source, imputation state and available observation timestamp/basis. These fields
sit outside strict generator `input` kwargs and Player rows. Existing Player rows
also retain `search_rank` and `pick_value` for this revision. The request hash
binds detached inputs and the envelope; exact-offer diagnostics project only the
offered rows and retain the full-run join. Existing diagnostic compaction applies.
No public fields or table migration are added; old snapshots are not repaired
from newer data. See [capture evidence](plans/bilateral-model-revision/age-evidence.md).

V3 (`owner-v2-bilateral-3`) captures `owner-outlook-input-1` with
`used_in_model=True` and `age_use=diagnostic_only_not_production_fit`.
The runtime kwargs carry this explicit channel; the durable record stores it once
outside `input`, joined back for v3 replay. Exact-offer capture projects age rows
only for the exchanged assets. Proofs retain unknown player production/role,
provisional horizon labels, observed-age endpoints and legal-market QB inventory
context separately from preferences and prices. No new table/column or public
counterparty fields. The default-off model config key is documented in
[configuration](config-reference.md#bilateral-owner-selector).

Overhaul generation JSON records `generation_identity` and a model-transition cache
epoch. Version-scoped offer hashes allow new valuation occurrences without rewriting
old proofs; a separate canonical package hash in private evidence preserves exact
package identity. Prior decided packages remain suppressed across epochs. No public
counterparty board disclosure or client analytics event is added.


## Table of Contents

- [Win Now evidence tables](#win-now-evidence-tables)
- [Team overhaul tables](#team-overhaul-tables) — `overhauls`, `overhaul_offers`, `overhaul_roadmaps`, `overhaul_attempts`, `overhaul_reservations`

**Core / Users / Auth**

- [`users`](#users)
- [`leagues`](#leagues)
- [`league_members`](#league_members)
- [`league_roster_state`](#league_roster_state)
- [`accounts`](#accounts)
- [`linked_identities`](#linked_identities)
- [`sessions`](#sessions)
- [`identity_links`](#identity_links)
- [`device_tokens`](#device_tokens)
- [`sleeper_credentials`](#sleeper_credentials)
- [`platform_write_consents`](#platform_write_consents)
- [`platform_write_moves`](#platform_write_moves)
- [`espn_credentials`](#espn_credentials)
- [`mfl_credentials`](#mfl_credentials)

**Ranking / Boards**

- [`member_rankings`](#member_rankings)
- [`user_taste`](#user_taste)
- [`archetype_auditions`](#archetype_auditions)
- [`user_player_skips`](#user_player_skips)
- [`elo_history`](#elo_history)
- [`asset_preferences`](#asset_preferences)
- [`player_value_history`](#player_value_history)
- [Usage Trends weekly store](#usage-trends-weekly-store) (`usage_week_loads`, `usage_team_weeks`, `usage_player_weeks`)
- [`league_roster_history`](#league_roster_history)
- [`league_board_history`](#league_board_history)
- [`rank_sets`](#rank_sets)
- [`rank_set_entries`](#rank_set_entries)
- [`rank_set_adoptions`](#rank_set_adoptions)
- [`accuracy_scores`](#accuracy_scores)

**Trades / Deck**

- [`swipe_decisions`](#swipe_decisions)
- [`trade_decisions`](#trade_decisions)
- [`trade_block`](#trade_block)
- [`sleeper_trades`](#sleeper_trades)
- [`sleeper_waiver_moves`](#sleeper_waiver_moves)
- [`manager_profiles`](#manager_profiles)
- [`manager_profile_suppressions`](#manager_profile_suppressions) — deleted accounts whose manager profile is never rebuilt (Q-040, D-282)
- [`trade_matches`](#trade_matches)
- [`trade_impressions`](#trade_impressions)
- [`deck_impressions`](#deck_impressions)
- [`deck_outcomes`](#deck_outcomes)
- [`trade_pass_reasons`](#trade_pass_reasons)
- [`deck_candidate_sets`](#deck_candidate_sets)
- [`trade_page_store`](#trade_page_store)
- [`trade_deck_lineage`](#trade_deck_lineage)
- [`deck_card_withdrawals`](#deck_card_withdrawals)
- [`deck_evidence_packs`](#deck_evidence_packs)
- [`suggestion_trade_links`](#suggestion_trade_links)
- [`bakeoff_runs`](#bakeoff_runs)
- [`deck_suppressions`](#deck_suppressions)
- [`deck_fatigue_resets`](#deck_fatigue_resets)
- [`deck_replenish_log`](#deck_replenish_log)
- [`bad_trade_flags`](#bad_trade_flags)
- [`trade_proposals`](#trade_proposals)
- [`trade_offer_outcomes`](#trade_offer_outcomes)
- [`offer_import_consents`](#offer_import_consents)
- [`revised_offer_cards`](#revised_offer_cards)
- [`founder_rule_notes`](#founder_rule_notes)
- [`founder_pages`](#founder_pages)
- [`founder_page_notes`](#founder_page_notes)
- [`trade_policy_shadow`](#trade_policy_shadow)

**Players / Drafts / Picks**

- [`players`](#players)
- [`league_preferences`](#league_preferences)
- [`standing_offers`](#standing_offers)
- [`draft_picks`](#draft_picks)
  - [The containment rule (W3 M-A, ADR-010) — read this before adding a reader](#the-containment-rule-w3-m-a-adr-010-read-this-before-adding-a-reader)
- [`recorded_picks`](#recorded_picks)
- [`mock_drafts`](#mock_drafts)

**Feedback / Ops**

- [`notifications`](#notifications)
- [`notification_prefs`](#notification_prefs)
- [`notification_events_log`](#notification_events_log)
- [`notification_queue`](#notification_queue)
- [`app_feedback`](#app_feedback)

**Analytics / Experiments**

- [`model_config`](#model_config)
- [`model_config_changes`](#model_config_changes)
- [`wrapped_events` — **FROZEN (analytics P0 cutover)**](#wrapped_events-frozen-analytics-p0-cutover)
- [`user_events`](#user_events)
- [Blind grading tables](#blind-grading-tables) — Calibration, value-core Gate 2
  - [`grading_sessions`](#grading_sessions)
  - [`grading_cards`](#grading_cards)
  - [`tab_selected` values (`user_events`)](#tab_selected-values-user_events)
- [`deletion_scrub_jobs`](#deletion_scrub_jobs) — the deletion scrub's work rows (legal R28.20 (ii))
- [Experiment engine tables (analytics platform P3)](#experiment-engine-tables-analytics-platform-p3)
  - [`experiment_layers`](#experiment_layers)
  - [`experiments`](#experiments)
  - [`experiment_assignments`](#experiment_assignments)
  - [`experiment_transitions`](#experiment_transitions)
  - [`experiment_metric_snapshots`](#experiment_metric_snapshots)
  - [`analytics_segments`](#analytics_segments)

**Monetization / Sharing**

- [Monetization platform foundation](#monetization-platform-foundation)
- [`entitlements`](#entitlements)
- [`paywall_previews`](#paywall_previews)
- [`subscription_events`](#subscription_events)
- [`league_passes`](#league_passes)
- [`league_pass_intents`](#league_pass_intents)
- [`referrals`](#referrals)
- [`affiliate_clicks`](#affiliate_clicks)
- [`shared_packages`](#shared_packages)
- [`trade_share_tokens`](#trade_share_tokens)

---

## `users`

Sleeper user identities + denormalized hot-read activity columns.

| Column | Type | Notes |
|---|---|---|
| `sleeper_user_id` | str PK | The app's **working key** (historical column name). Usually Sleeper's stable user ID; account-only users (P2.6) use the synthetic `acct_<account_id>`; demo sessions `demo_user_*` |
| `username` | str | Sleeper handle (empty for account-only users) |
| `display_name` | str | |
| `avatar` | str | Sleeper avatar hash |
| `created_at` | str | ISO timestamp |
| `ranking_method` | str | `null` / `'trio'` / `'manual'` / `'tiers'` / **`'anchor'`** (2026-07-10, Pick Anchor wizard) / **`'quickset'`** (#119, 2026-07-12) — all five accepted by `POST /api/ranking-method` (canonical list: `database.RANKING_METHODS`, mirrored in [cross-client-invariants § Ranking method strings](cross-client-invariants.md#ranking-method-strings)). **Write semantics (P0-1, 2026-08-11) — the column is unchanged; who writes it is not.** It is now written **implicitly at first use** by four save routes — `/api/tiers/save` (`'tiers'`/`'quickset'`), `/api/rank3` (`'trio'`), `/api/rankings/reorder` (`'manual'`), `/api/anchor/save` (`'anchor'`) — via `database.set_ranking_method_if_unset`, a single conditional `UPDATE`. **First-use wins** (last-use-wins can re-lock a user, since `get_rankings_progress`'s unlock rule is method-dependent); the one exception is `'anchor'`, which a completeness-marking tiers/quickset save may overwrite (`allow_over=("anchor",)`) because `'anchor'` can never satisfy any unlock branch. **Subset boards write nothing:** rookie-scope tier saves, `via:'rookie_ranks'` reorders and `via:'draft_room'` anchors. **One-time backfill:** `database.backfill_ranking_method_from_tiers()` runs inside `_migrate_db()` at every Flask boot and tags the pre-fix cohort — `ranking_method` NULL/empty **and** all four of QB/RB/WR/TE saved in `tiers_saved` for ≥1 scoring format — as **`'quickset'`** (a labelling assumption: which flow they actually used is not recoverable). Users with a *partial* tier board are excluded so the method switch can never re-lock them. Idempotent by predicate, chunked at 500, never raises. It also **pre-seeds `unlocked_formats`** with every qualifying format — that is fan-out suppression, not cosmetics (see that column). Ops detail: [runbook § Quick Set unlock backfill](runbook.md) |
| `tiers_saved` | JSON text | Per-format: `{"1qb_ppr": ["RB","WR"], "sf_tep": []}` |
| `tier_overrides` | JSON text | Per-format: `{"1qb_ppr": {pid: elo}, "sf_tep": {pid: elo}}`. Values are raw Elo — tier keys are never stored, so neither the 2026-07-11 pick-value tier-ladder migration nor the 2026-07-12 8-tier revision (#117) needed **any data pass**: existing overrides re-bucket through the new `tier_config.json` band walk on read. **Sibling key `__pre_rookie_scope__` (rookie-draft M2, 2026-08-06):** a one-time snapshot of the whole blob, `{v:1, taken_at, reason, formats:{fmt:{pid:elo}}}`, taken before the user's first rookie-**scoped** tier save. This column is wholesale-overwritten with no history and a scoped save writes only part of the board, so the snapshot is the recovery path ([runbook § Rookie-scope board restore](runbook.md); API `take_/load_/restore_tier_override_snapshot`). **Preservation rule — load-bearing:** `_parse_per_format_json` deliberately narrows to `SCORING_FORMATS`, so any writer that round-trips this column MUST merge non-format keys back via `_parse_extra_keys` (`{**extras, **all_overrides}`, extras first so a format key can never be shadowed) or it silently deletes them. `reset_user_rankings` sets the column to NULL and therefore drops the snapshot with the board — correct, but it means the restore path does not survive a self-service reset. **Sibling key `__override_at__` (F2, 2026-08-18):** `{fmt: {pid: iso8601}}` — when each override was written, so a ranking swipe recorded *after* a pin can release it (`ranking_service._pin_release`, knob `pin_unpin_on_newer_swipe`). Deliberately a sibling key rather than changing the per-format value shape to `{pid: {elo, at}}`: no migration, no risk to `load_tier_overrides`' float cast, and every existing reader of the column (`og_image`, `accounts`, the snapshot/restore path) is untouched. Written by `save_tier_overrides(..., stamps=)` (omitting `stamps` preserves what is stored, and the map is always pruned to pids present in `overrides`); read by `load_tier_override_stamps`. A pid with an override but **no** stamp is a **legacy pin** — 2,735 such entries existed across 5 users at ship — and `pin_legacy_at_epoch` decides whether it is permanent (default) or releasable. `restore_tier_overrides_from_snapshot` clears the restored format's stamps, since the snapshot predates F2 and holds no write times. |
| `first_init_pending` | int, nullable | Positive first-init eligibility: `upsert_user` sets 1 only on a genuine new users INSERT; ordinary updates never reset it. Additive migration leaves all legacy rows NULL/ineligible. The first initialized league session conditionally claims 1→0 under the live-user lock; attribution, an empty invited_by fill and signup commit together or roll back together. No timestamp/event-absence inference or backfill. Deleted/exported with its users row. |
| `invited_by` | str | Referrer's username, set on INSERT or filled only when NULL by the positively claimed first-init transaction; later logins never overwrite it. With `growth.referral_ledger` on and a ledger credit (referral loop L7) it is the credited referrer's `users.username`, server-derived; otherwise the client's legacy `invited_by`, unverified, which credits and notifies no one while the flag is on (FR-15) and is used only as the league-match tie-breaker |
| `unlocked_formats` | JSON text | Formats the user has unlocked Trade Finder in. Monotonic floor — an entry is never removed, so a method change can never subtract an unlock. **P0-1 backfill pre-seed (2026-08-11):** `backfill_ranking_method_from_tiers()` writes the qualifying formats here in the *same* `UPDATE` that sets `ranking_method`. This is **fan-out suppression, not cosmetics** — the unlock ladder fires a push when a format transitions from locked to unlocked, and the backfill flips a whole cohort at once; pre-seeding means the transition has already happened by the time anything reads it, so no retroactive notification burst is sent. Permanent consequence: those users never get the "Trade Finder unlocked" push for the format they were backfilled into |
| `anchor_scale` | JSON text | Per-format pick-value scale (1.5.4 #111): `{"1qb_ppr": 3, "sf_tep": 2}` — "a top-tier asset is worth N firsts" (N ∈ 2/3/4). Absent key = default 4 since the #117 re-derivation (2026-07-12; = the plain `m × base` anchor math). Stored values keep their semantics across the re-derivation — only the neutral point moved. Read/written by `load_anchor_scale` / `save_anchor_scale` via `/api/anchor/scale`. |
| `last_active_at` | str | denormalized from `user_events` for hot reads |
| `last_login_at` | str | |
| `last_rank_at` | str | Bumped by every rank-class event in `_EVENT_TO_USER_COL`: `trio_swipe`, `tier_save`, `ranking_complete_first_time`, and since the #152 residual fix also `anchor_answered` + `ranking_reorder` (notification-nudge gating undercounted anchor-wizard/manual-board users before) |
| `current_streak` | int | Daily ranking streak, advanced by `_recompute_streak_on_rank_event()` on `_RANK_STREAK_EVENTS`. **Stored value only rewrites on the next rank event** — readers (`get_user_streak`, streak leaderboard) compute the *effective* streak, reporting 0 when `last_rank_local_date` is >1 day behind local today (#152 residual) |
| `longest_streak` | int | High-water mark; never decays |
| `last_rank_local_date` | str | `YYYY-MM-DD` of the last rank in the **user's local-day frame** (`last_rank_tz`), so DST shifts and travel don't reset |
| `last_rank_tz` | str | IANA tz (`X-User-TZ` header) the date above was written in; also the read-side decay frame (UTC fallback when null/invalid) |
| `last_match_seen_at` | str | |
| `last_trade_proposed_at` | str | |
| `last_push_sent_at` | str | |
| `signup_at` | str | |
| `events_count` | int | |
| `last_device_type`, `last_os_version`, `last_app_version` | str | most recent client snapshot |
| `verified_at` | str | ISO — when this user record was last proven controlled (account-auth plan P1/P2) |
| `verified_via` | str | `'sleeper'` / `'apple'` / `'google'` / `'mfl_login'` / `'espn'` / `'review'` — the proof source; NULL = never verified (username-only). `'review'` = the App Review account, verified at sign-in by its configured name (`backend/review_world.py`). `'mfl_login'` = an MFL login (`/api/mfl/auth-link`, or the MFL sign-in at `/api/entry/platform`); `'espn'` = the ESPN cookie-pair sign-in proof at `/api/entry/platform` |
| `profile_public` | int | Public-profile opt-in (teardown 06-04, flag `profiles.user_toggle`): 1 = user opted into `/u/<username>` exposure; NULL/0 = private. Checked by the public profile routes IN ADDITION to the global `profiles.public_pages` flag; managed via GET/PUT `/api/profile/visibility` |
| `stud_tax_mode` | str | #214/#215 — per-user stud-tax mode: `'market'` (retuned default; NULL/unknown reads as market) / `'heavy'` (pre-#214 legacy adjustment math) / `'off'` (no crown premium or package-depth discount). Managed via GET/PUT `/api/settings/stud-tax`; read by `trade_service.stud_tax_mode_for_user` for `/api/trade/evaluate` + deck generation |
| `pick_pricing_mode` | str | ⚠️ **DEAD DATA since 2026-08-21 (D-146) — written by nothing, read by nothing.** (Unrelated but adjacent: `draft_picks.pool_value` is still written and still holds the LADDER price; every surface reprices it at read time since D-148 — Q-026 CLOSED.) Every row still says `'tier_ladder'` (or NULL); ignore it. It was **M6b**'s per-user draft-pick pricing mode, managed via GET/PUT `/api/settings/pick-pricing` and read by `trade_service.pick_pricing_mode_for_user`. The operator ruled market pricing *"not an opt-in or even an option to flip"*, so the resolver now returns `'market_slots'` unconditionally without touching this column, the PUT is 410 Gone, and the GET serves the fixed state rather than echoing this value back. **The column is deliberately NOT dropped** (additive-schema rule — never drop a column): keeping it means a restore of the per-user axis, if one is ever authorised, needs no migration, and it costs one unread VARCHAR. `db.get_pick_pricing_mode` / `set_pick_pricing_mode` still exist and still round-trip; nothing in production calls them. Pinned by `test_db_accessors_survive_as_dead_data` and `test_m6b_02_the_stored_column_is_no_longer_read` |

---

## `leagues`

One row **per league** (PK is `sleeper_league_id` alone), owned by the first
member to import it. `upsert_league` keys on the PK: the initial import
INSERTs the owner's row; every later member of that league only refreshes
`name` / `updated_at` (it does **not** INSERT — doing so raised
`UNIQUE constraint failed: leagues.sleeper_league_id`). Per-member rosters
are **not** stored here — see `league_members` for the authoritative
per-`(league, user)` roster.

Session init's background daemon (2026-11-03) only updates a row it found
at its start, so a row an account deletion removed meanwhile is never
re-created, and it never inserts an imported (ESPN/MFL/Fleaflicker) league's
row. It inserts only on a Sleeper league's first init, with
`platform = 'sleeper'`, under the caller's users-row lock.

| Column | Type | Notes |
|---|---|---|
| `sleeper_league_id` | str PK | |
| `user_id` | str, not null | Importer-owner (first member to import the league); not overwritten by later members |
| `name` | str | |
| `season` | str | |
| `roster_data` | JSON text | Importer-owner's player IDs at import time; write-once, not read back |
| `opponent_data` | JSON text | `[{user_id, username, player_ids}]` — importer-owner's snapshot; write-once, not read back |
| `default_scoring` | str | `'1qb_ppr'` / `'sf_tep'` (null → `'1qb_ppr'`) |
| `total_rosters` | int | Sleeper's `total_rosters` (TRUE team count incl. ownerless rosters; FB #41). Written by session_init's meta fetch; null for local leagues / pre-migration rows |
| `platform` | str | League source: NULL reads as `'sleeper'` (session init writes `'sleeper'` on a Sleeper league's first insert since 2026-11-03; older Sleeper rows stay NULL); `'espn'` (flag `espn.link`), `'mfl'` (flag `mfl.link`), `'fleaflicker'` (flag `fleaflicker.link`). For every non-Sleeper platform the PK column holds the **platform-native** league id — the plans chose a platform column over magic-prefix ids ([ESPN §2](plans/espn-league-linking-plan-2026-07-11.md) / [multi-platform](plans/multi-platform-linking-plan-2026-07-17.md)) |
| `espn_season` | int | ESPN `seasonId` used at import — the re-sync key (`/api/espn/import`). NULL for non-ESPN rows |
| `espn_auth` | str | `'public'` / `'cookie'` — how the ESPN league was read; `'cookie'` re-syncs decrypt the importer's `espn_credentials` row |
| `espn_my_team_id` | int | **Legacy (2026-11-11).** The LAST linker's ESPN team id — still written by `upsert_espn_league` (rollback safety), read only by the `platform_league_bindings` backfill. Never anyone's binding: see [`platform_league_bindings`](#platform_league_bindings) |
| `platform_season` | int | Season/year at import for MFL/Fleaflicker (`mfl`/`fleaflicker`) — the re-sync key. NULL for ESPN/Sleeper rows (ESPN uses `espn_season`) |
| `platform_host` | str | MFL's per-league `wwwNN.myfantasyleague.com` host (the wwwNN gotcha) — reused on re-sync so no re-resolve is needed. NULL for Fleaflicker/ESPN/Sleeper |
| `platform_auth` | str | `'public'` / `'cookie'` for MFL/Fleaflicker (Phase 1 is public-only → always `'public'`) |
| `platform_my_team` | str | **Legacy (2026-11-11).** The LAST linker's franchise/team key (MFL `"0001"`, Fleaflicker team id) — written by `upsert_platform_league`, read only by the bindings backfill (see `espn_my_team_id`) |
| `platform_future_picks` | text (JSON) | MFL/Fleaflicker `futureDraftPicks` stored **raw** (`[{franchise_id,year,round,original_owner}]`). Written at link/import by `upsert_platform_league`, and — for MFL since #207/#228 parity — **refreshed on the draft-status refresh cadence** by `server._refresh_mfl_future_picks` via the narrow `set_platform_future_picks` setter (never wiped when the export is unavailable). Normalized into `draft_picks` by `server._sync_mfl_owned_picks` since #158, so it **is** engine-visible through that store |
| `draft_status` | str | #207 rookie-draft verdict for the league's CURRENT season: `'drafted'` / `'not_drafted'` / `'unknown'`. NULL = never checked. Written by `server._refresh_league_draft_status` (`backend/draft_status.py` decides); read by `/api/rankings` + `/api/trio` to year-tag the generic pick rungs. **Fail-safe: anything but `'drafted'` shows current-year picks** |
| `draft_status_confidence` | str | `'high'` (platform-authoritative: Sleeper `complete`+`last_picked`, MFL `made==total`) / `'medium'` (roster heuristic, or a platform/roster conflict) / `'low'` (abstained). Recorded for diagnosis; the serialization path gates on the verdict only |
| `draft_status_checked_at` | str | ISO UTC of the last check — stamped even for `'unknown'` so a persistently flaking league backs off. Drives the asymmetric cheap-skip TTLs in `server._DRAFT_STATUS_TTL_SECONDS` (drafted 12 h, not_drafted 3 h, unknown 1 h) |
| `pick_assignment_settings` | text (JSON) | **W3 M-A (ADR-010)**, flag `picks.assign` — `{rounds:int, order_type:'linear'\|'snake', order:[user_id, …]}`. **NUMBERING ONLY.** Ownership is never stored here — it lives one row per slot in `draft_picks`. `order` is the round-1 pick sequence and `order_type` the shape; both change slot numbers and **never** who owns a pick, which is what makes the toggle safe to flip at any time. NULL = never configured (defaults: 4 rounds, linear, members sorted by `user_id`). Accessors: `load_pick_assignment_settings` / `save_pick_assignment_settings` |
| `draft_slot_order` | text (JSON) | **D-090 (2026-08-19)**, flag `picks.slot_labels` — the league's resolved **CURRENT-season** draft order: `{schema:1, season:int, teams:int, type:'linear'\|'snake', reversal_round:int, slots:{roster_id: slot}, source:'sleeper_draft_order'}`. Written by `server._sync_sleeper_owned_picks` from the `draft_order` already carried on the `/league/<id>/drafts` payload that function fetches for the #228 exclusion, composed with its `roster_id → user_id` map — **zero additional upstream calls**. **NUMBERING ONLY**, exactly like `pick_assignment_settings` above and for the same reason: the ORDER is stored, the SLOT never is, so renumbering can never touch an owner (D18). Season-stamped, so a future season resolves nothing (#273). Written as NULL when the order is unset upstream or the season's draft has completed, so a stale order cannot outlive the draft it described. NULL = unresolved → owned-pick labels fall back to their generic round, which is every pre-D-090 row and every MFL league. Read at label time only (`server._league_slot_order`, 300 s TTL cache); **no engine input reads it and no price depends on it**. Accessors: `load_draft_slot_order` / `save_draft_slot_order`; resolution logic: `backend/pick_slots.py` |
| `median_game` | integer, nullable | **2026-11-11** ([scope](plans/league-projections/median-leagues-scope.md)) — the Sleeper league-median setting (`settings.league_average_match`): `1` = every week each team also plays the league's median score (two results a week), `0` = head-to-head only, `NULL` = unknown (not a Sleeper league, a missing or unexpected setting, or not synced since the column arrived). Written by `upsert_league` from the league payload session init already fetched (`database.league_median_setting`; no extra call), on first link and on every later sync, so a commissioner's change between seasons is picked up; a `NULL` row is filled at that league's next sync (no backfill). An unknown value never overwrites a known one. ESPN / MFL / Fleaflicker rows stay `NULL` (no adapter reads an equivalent setting). **Descriptive only:** the playoff forecast reads the live Sleeper setting at capture, never this column. Not yet returned to clients. Migration entry in `_migrate_db`. |
| `draft_order_rule` | str, nullable | **2026-11-12, D-258** ([contract](plans/league-projections/max-pf-trade-away/contract.md) §7) — how the league orders next year's draft for non-playoff teams, as a member answered it in the app (Max PF moves, flag `league.max_pf_moves`): `'maxpf_lowest_first'` \| `'reverse_standings'` \| `'lottery_or_other'`; NULL = never answered ("not sure" is not stored). Per league, the same for every member; last answer wins; who answered is not stored. Written only by `POST /api/leagues/<id>/draft-order-rule` (`database.set_league_draft_order_rule`). v1 reads it only to show or hide the Max PF moves list; it does not change pick pricing. Name and the first two values follow the unbuilt ESPN/MFL forecast design (§5.2). Migration entry in `_migrate_db`. |
| `draft_order_rule_set_at` | str, nullable | ISO UTC of the last `draft_order_rule` write; NULL with it |
| `previous_league_id` | str, nullable | **2026-11-22, league pass** — Sleeper's `previous_league_id` (last season's id for this league), written by Sleeper league sync (`"0"`/empty is not stored); read by `league_pass.follow_rollover` to move an active pass to the new season's league. NULL for ESPN/MFL and rows synced before the column |
| `created_at`, `updated_at` | str | |

---

## `swipe_decisions`

Atomic interaction log — every pairwise comparison. Insert-only.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str | |
| `winner_player_id` | str | |
| `loser_player_id` | str | |
| `decision_type` | str | `'rank'` (3-player matchup decomposed) or `'trade'` |
| `k_factor` | float | default 32.0 |
| `scoring_format` | str | `'1qb_ppr'` / `'sf_tep'` (null = legacy `'1qb_ppr'`) |
| `created_at` | str | |

A 3-player ranking A>B>C writes 3 rows with `decision_type='rank'`. Trade swipes write rows with `decision_type='trade'` and a smaller `k_factor`.

Indexes: `ix_swipe_dec_user_format` on `(user_id, scoring_format)` — `load_swipe_decisions` is read on every `session_init` (one query per format).

---

## `trade_decisions`

High-level trade card decisions — audit trail.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str | |
| `league_id` | str | |
| `trade_id` | str | |
| `give_player_ids` | JSON text | array |
| `receive_player_ids` | JSON text | array |
| `decision` | str | `'like'` / `'pass'` / `'send'`. **`send`** (#531, D-210) is a Shop send's once-only Elo anchor, written by `server._record_shop_send_signal` with the queue's deterministic `calcq_` `trade_id`. It is **never a like**: every like/pass reader filters `decision IN ('like', 'pass')` (likes-you, matches, Awaiting, counts, analytics `traded`, the offline replay). The one exception is the deck's D-067 discovery keys, where a send is decided like a like (7-day window, never a pass). There is no CHECK constraint, and the column stays a plain string. |
| `created_at` | str | |
| `impression_id` | str, nullable | The `deck_impressions` row this decision came from, **validated for ownership** by `server._owned_impression_id` before it is written — a client-supplied id is untrusted input and an unvalidated one would let a client attribute its decision to somebody else's card. NULL while `trade.valuation_telemetry` is off and on every pre-2026-09-04 row. This table is the older audit log and had no reliable impression key, which is exactly why a mutual match could not name the two impressions that produced it. |
| `trade_concept_id` | str, nullable | Canonical, perspective-independent id for the package (`trade_policy.trade_concept_id`). Same nullability rules. |
| `retracted_at` | str, nullable | ISO UTC; NULL = live like (#318 awaiting-dismiss). Set (never cleared) by `POST /api/trades/awaiting/dismiss` on every like row sharing the dismissed trade's `(league_id, give-set, receive-set)` key. Retracted rows are invisible to `load_awaiting_trades` / `load_recent_league_likes` / `check_for_match`, but stay visible to swipe-Elo history, impressions joins and the past-decisions deck suppression (deliberate). A re-like writes a fresh NULL row — the revive path. Additive boot migration; existing rows backfill NULL. |

Indexes: `ix_trade_dec_user_league_decision` on `(user_id, league_id, decision)` — `check_for_match` fires on every "like" swipe filtering on these three columns; also serves the write-time replay guard below.

**Duplicate rows are legal, and there is deliberately no unique constraint.** Two distinct kinds of duplicate on `(user_id, league_id, trade_id)` are correct behaviour: the #318 **revive path** (like → retract → re-like writes a fresh `retracted_at IS NULL` row), and a **genuine re-decision** of a card a deck regeneration re-served. A unique index over that triple would break both, and could not be created against the live table in any case.

**Write-time replay guard (G-049).** `save_trade_decision()` is idempotent over a short window and returns `True` when it wrote a row, `False` when it recognised a replay and skipped one. It suppresses only the narrow signature of a double-POST: a still-**live** row for the same `(user_id, league_id, trade_id, decision)` with a byte-identical give/receive payload, written less than `database.TRADE_DECISION_DEDUPE_SECONDS` (10 s) ago. Everything else is written, so no decision the user made is dropped; an unparseable `created_at` fails **open**. The window is sized from prod (2026-08-18): true double-writes were at most 0.200 s apart, the closest legitimate re-decision 147.7 s — nothing in between.

`save_trade_swipes()` **must be skipped on a `False` return** — both route call sites (`swipe_trade`, `_apply_reasoned_pass`) do. `swipe_decisions` stores no trade or league identity, so this return value is the only place a downstream writer can learn that a swipe was a replay; ignoring it re-applies `trade_k_pass` twice.

`RankingService.record_trade_signal()` is **deliberately not gated** on it (D-073). It fires before the DB write in both routes and appends to an in-memory list that `replay_from_db` rebuilds from `swipe_decisions` at every `session_init` — derived state, never persisted — so a replay's doubled signal lasts one session and then heals. Gating it would tie in-session board movement to DB reachability, trading a bounded 2x overcount for an unbounded 0x undercount whenever the persist block (best-effort by design) fails. `check_for_match` is likewise ungated: a replayed like must still surface a mutual match.

The guard is not a distributed lock — two genuinely simultaneous requests on separate workers can still both write.

---

## `league_members`

Members of every league `session_init` has seen. Uniqueness enforced via `(league_id, user_id)`. **Sleeper leagues are replace-synced (S0, 2026-10-20):** each session init writes the authoritative snapshot from its Sleeper read with `write_session_init_members` (delete-then-insert in one transaction under the caller's users-row lock; an empty snapshot is refused, G-015), so rows of managers who left are removed (G-075). A row that was there when the init's daemon started and is gone by its write (an account deletion) is not re-created by that init (2026-11-03), except in one Postgres interleaving, a public-data limit documented on `write_session_init_members`; session init only updates an imported league's rows. Rows are keyed by the roster's canonical `owner_id` (ADR-012): one row per roster, co-owners included. Sleeper rows are also refreshed server-side by `server._refresh_sleeper_members` (Sleeper `/rosters` + `/users`, same row shape, still an upsert) when the admin targeted pre-generation runs with `refresh_rosters` (2026-10-09); otherwise a league's rows only change when a member opens it in the app.

For ESPN-imported leagues (`espn.link`), rows are written by `replace_espn_league_members` (delete-then-insert snapshot): **every team an app user is bound to (`platform_league_bindings`) carries that user's real FTF `user_id`** — whoever's link or re-sync writes the snapshot; a team two app accounts are bound to carries the earliest binder's id, and each binder's league list relabels it to them (`database._members_as_seen_by`). Every other team gets a synthetic `espn:{SWID}` (fallback `espn:{league_id}.t{team_id}`) id. Synthetic ids must never reach push/notification paths (same class as unlinked Sleeper members). `roster_data` always holds **Sleeper** player ids — ESPN ids are crosswalked at import (`backend/espn_service.py`).

MFL (`mfl.link`) and Fleaflicker (`fleaflicker.link`) leagues reuse the **same writer** (`replace_espn_league_members`, which is platform-agnostic) and the same snapshot rule, with synthetic counterparty ids `mfl:{league_id}.f{franchise_id}` / `flea:{league_id}.t{team_id}`. Rosters are crosswalked to Sleeper ids via `mfl_id` / `sportradar_id` respectively (`backend/mfl_service.py`, `backend/fleaflicker_service.py`, shared crosswalk in `espn_service`). League rows are written by the generic `upsert_platform_league`; loaded by `load_platform_leagues_for_user(user_id, platform)`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `league_id` | str | |
| `user_id` | str | Real FTF id, or a synthetic id for imported-league counterparties (`espn:` / `mfl:` / `flea:`) |
| `username`, `display_name` | str | |
| `roster_data` | JSON text | Sleeper player ids (strings). For Sleeper this is the roster's `players` array, which includes reserve/IR and taxi players. Null/empty slots are dropped at the writer (G-004, S0) |
| `updated_at` | str | |

---

## `league_roster_state`

S0 (launch §3a, `docs/plans/trade-time-to-suggestion/scope-eng-s0-fetch.md`). One row per league recording the
last **Sleeper roster refresh**: the read `/api/session/init` makes at app open and foreground. Written by
`backend/roster_refresh.py` through `database.mark_league_roster_fresh` / `mark_league_roster_failed` (upserts) and
`cas_league_roster_fp` (the `roster_fp` stamp, a single-row compare-and-set UPDATE); read with
`get_league_roster_state`. Every write is single-row. A failed read **never** touches
`league_members` or `draft_picks`: the last good rows stay and only this row changes. ESPN/MFL/Fleaflicker
leagues get no row from session init (they're not refreshed from the platform there). League-keyed with no
`user_id`, so it is outside account deletion/export. Created by `metadata.create_all` (new table; no migration
row).

| Column | Type | Notes |
|---|---|---|
| `league_id` | str PK | Platform-native league id (same semantics as `leagues.sleeper_league_id`) |
| `roster_fp` | str, nullable | `rfp1:…` roster fingerprint, stamped by S0 PR-B (`roster_refresh.stamp`) after each `fresh` refresh, on the refresh's background thread: `roster_snapshot(...).fp` with the engine's pick source (`server._pick_read_source()`), as the serve computes it. Written only by `database.cas_league_roster_fp`, a compare-and-set (`UPDATE … WHERE roster_fp = <the value read>`, `IS NULL` on the first stamp) that touches no other column; a lost CAS writes nothing. A won CAS on a changed value then calls `roster_snapshot.on_roster_change(league_id, old, new)` with no transaction open. NULL = never stamped (no `fresh` refresh since PR-B, or every stamp failed). Never changed by a failure or by a fingerprint error |
| `refreshed_at` | str, nullable | ISO-8601 UTC (fixed microsecond precision): fetch **start** time of the last refresh whose members **and** owned picks both committed. Only moves forward. NULL = never fully refreshed |
| `status` | str | `fresh` (the last attempt committed) · `stale` (the last attempt failed; any stored rows are the last good ones). **Only these two values are stored** (fingerprint contract v0.3 §3). "Missing" (no cards) is **derived** by trades-eng's `roster_snapshot` from absent `league_members` rows, never stored here, and no state row (or no table) reads as `unknown`. This describes the last attempt, not an age bound; consumers compute age from `refreshed_at` |
| `last_error_code` | str, nullable | NULL after a success. Otherwise one of `rate_limited` (429 or the circuit is open) · `blocked` (403, incl. Cloudflare 1010) · `http_4xx` · `http_5xx` · `timeout` · `network` · `invalid_payload` · `picks_unavailable` (owned-pick sync skipped on a throttled read) · `write_failed` |
| `updated_at` | str | ISO-8601 UTC of this write |

---

## `trade_block`

FB-147 — snapshot of a league's Sleeper trade block: one row per asset a manager currently flags "on the block" in the Sleeper app. Source is Sleeper's **public GraphQL** `league_players` query (`settings.otb` = flagging roster_id, `settings.otb_added_at` = epoch ms — undocumented but unauthenticated; see `backend/trade_block_service.py`). Synced by `session_init`'s background daemon (flag `sleeper.trade_block`) and replaced atomically per league (delete + insert, `member_rankings`-style). Sleeper never clears stale `otb` flags after a player moves, so a flag is stored only when the flagging roster still owns the player (validated against v1 rosters at sync). Pick pseudo-ids (`"<roster>,<season>,<round>"`) are skipped — documented follow-up.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `league_id` | str | |
| `player_id` | str | Sleeper player id (players only; no picks in v1) |
| `user_id` | str | Sleeper user who owns + flagged the player |
| `roster_id` | int | flagging roster (raw `otb` value) |
| `flagged_at` | str, nullable | ISO UTC from `otb_added_at`; NULL on legacy leagues that predate the timestamp |
| `synced_at` | str | ISO UTC of the snapshot |

Constraint: `uq_trade_block` on `(league_id, player_id)`. Written via `replace_trade_block`; read via `load_trade_block` — the documented **trade-engine hook** (weighting is owned by the trade-logic thread; serving-side, `server.trade_card_to_dict` stamps `on_block: true` on involved card players through a 5-min TTL cache).

---

## `sleeper_trades`

Market-data readiness (operator directive 2026-07-26; PRD #43 Phase-1 data foundation / backlog #26) — **executed Sleeper league trades, captured raw**. Source: the documented public v1 endpoint `GET /league/<id>/transactions/<week>`, swept by `backend/sleeper_trades_service.sync_league_trades` during `session_init`'s background daemon (flag `market.trade_capture`, Sleeper numeric league ids only, best-effort). The sweep is incremental (2026-09-03): all 18 legs ONCE, as the first-time backfill for a league with no rows here (`database.has_sleeper_trades`), and thereafter only the live NFL leg and the one before it — nothing at all in the offseason. Only `type="trade"` + `status="complete"` rows are stored. Capture ONLY — no scoring, no aggregation, no UI; this table exists so a future observed-market model (PRD #43 Phases 2–3) and league-specific market signals have raw material accumulating from today. Also populated by the operator-run backfill `scripts/backfill_sleeper_trades.py` (2026-08-16), which additionally walks each league's `previous_league_id` chain — so `league_id` here may be a prior-season Sleeper league that has no row in `leagues`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `transaction_id` | str | Sleeper transaction id — idempotency key |
| `league_id` | str | indexed (`ix_sleeper_trades_league`) |
| `week` | int, nullable | Sleeper `leg` |
| `traded_at` | str, nullable | ISO UTC from `status_updated` (epoch ms) |
| `synced_at` | str | ISO UTC capture time |
| `roster_ids` | text | JSON: participating roster_ids |
| `adds` | text | JSON: `{player_id: receiving roster_id}` |
| `drops` | text | JSON: `{player_id: sending roster_id}` |
| `draft_picks` | text | JSON: traded pick objects (season/round/owners) |
| `waiver_budget` | text | JSON: FAAB transfers inside the trade |
| `raw` | text | JSON: **full Sleeper transaction payload** — source of truth; normalized columns are a convenience projection |

Constraint: `uq_sleeper_trade_txid` on `transaction_id`. Append-only: `record_sleeper_trades` skips already-stored ids (a completed trade never mutates; the first-captured raw payload is kept), so re-sweeps are free. Read via `load_sleeper_trades(league_id)` — the future read seam for League Trade History / observed-market derivation. Retention: keep forever (trades are the dataset).

---

## `sleeper_waiver_moves`

Manager profiles ([`docs/plans/manager-profiles/`](plans/manager-profiles/design.md), flag `market.manager_profiles`, on in `config/features.json`) — the **waiver and free-agent rows** of the same `GET /league/<id>/transactions/<week>` payloads the `sleeper_trades` sweep already fetches (that sweep keeps `type=trade` only). Written by `sleeper_trades_service.sync_league_trades(profiles=True)` via `manager_profiles.parse_waiver_transactions` → `database.record_sleeper_waiver_moves`. Only terminal rows (`complete`, `failed`); pending claims are never stored, so the insert is skip-not-upsert like `sleeper_trades`. Sleeper numeric league ids only; current season only (no `previous_league_id` walk). Capture only — nothing in trade generation reads it.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `transaction_id` | str | Sleeper transaction id — idempotency key |
| `league_id` | str | indexed (`ix_sleeper_waiver_moves_league`) |
| `week` | int, nullable | Sleeper `leg` |
| `type` | str | `waiver` \| `free_agent` |
| `status` | str | `complete` \| `failed` |
| `roster_id` | int, nullable | the claiming roster (`roster_ids[0]`) |
| `creator` | str, nullable | Sleeper user id that submitted the move — the owner, a co-owner, or a commissioner |
| `waiver_bid` | int, nullable | FAAB dollars from `settings.waiver_bid`; NULL on free-agent adds and on non-FAAB claims |
| `adds` | text | JSON `{player_id: roster_id}` (a defense is a team abbreviation, e.g. `"TB"`) |
| `drops` | text | JSON `{player_id: roster_id}` or `{}` |
| `failure_note` | str, nullable | `metadata.notes` on a failed claim ("This player was claimed by another owner." = outbid); NULL otherwise |
| `created_at` | str, nullable | ISO UTC from `created` (ms) — when the claim was placed |
| `processed_at` | str, nullable | ISO UTC from `status_updated` (ms) — the waiver run |
| `synced_at` | str | ISO UTC capture time |
| `raw` | text | JSON: **full Sleeper transaction payload** — source of truth |

Constraint: `uq_sleeper_waiver_move_txid` on `transaction_id`. Read via `load_sleeper_waiver_moves(league_id)` (oldest first). Not touched by account deletion: a public league transaction log, the same posture as `sleeper_trades.raw` (which also carries `creator`). Retention: keep forever.

---

## `manager_profiles`

Manager profiles (flag `market.manager_profiles`, on in `config/features.json`) — **one row per owned roster per league**, a derived view rebuilt from `sleeper_trades` + `sleeper_waiver_moves` after each profiling sweep (`sleeper_trades_service.capture_manager_profiles` → `manager_profiles.build_league_profiles` → `database.replace_manager_profiles`, delete + insert per league in one transaction, under the session-init caller's users-row lock when called from the daemon; an empty build never wipes the previous rows). Keyed on the roster's Sleeper `owner_id`, the manager's **league identity** (`backend/CLAUDE.md` § Identity): a co-owner's moves land on the owner's row and never get a row of their own; an ownerless roster gets no row; a manager with no history gets a row of zeros. Rows are written only after a season sweep whose every leg was fetched, so their presence is the profile-backfill marker (`has_manager_profile_capture`). **One consumer, dark:** with flag `trade.partner_activity` on and engine revision 4 selected, `database.load_manager_trade_counts` reads `owner_id` + `n_trades` once per trade job for revision 4's partner-activity rule (order only; [scope](plans/offer-learnings/scope-partner-activity.md)). Nothing else in trade generation, ordering or any response reads this table, and no client payload carries it.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `league_id` | str | indexed (`ix_manager_profiles_league`) |
| `owner_id` | str | roster `owner_id` (league identity) |
| `roster_id` | int | the Sleeper roster the profile was attributed through |
| `profile_version` | int | `manager_profiles.PROFILE_VERSION` (1) |
| `computed_at` | str | ISO UTC |
| `n_trades` | int | completed trades the roster was party to |
| `last_trade_at` | str, nullable | ISO UTC; NULL = no trade observed |
| `n_waiver_bids` | int | priced FAAB claims (won + lost) attributed to the manager |
| `n_free_agent_adds` | int | completed free-agent adds attributed to the manager |
| `profile` | text | JSON, sorted keys: `trade_activity`, `trade_style`, `trade_assets`, `waiver_bids` (each bid with dollars, `share_of_budget`, `share_of_remaining`, outcome, `clearing_bid`), `free_agents`, `rookie_draft` (`captured: false` in v1), `excluded.foreign_creator_moves`; each signal carries `usable` against the thinness floors in design.md §4 |

Constraint: `uq_manager_profile` on `(league_id, owner_id)`. Read via `load_manager_profiles(league_id)` (no caller yet). Account deletion (`accounts.delete_user_data`) **deletes** a deleted account's rows (`owner_id`) and records a suppression for each of their ids in [`manager_profile_suppressions`](#manager_profile_suppressions), in the same transaction; `capture_manager_profiles` then writes no row for a suppressed owner, so a league-mate's sync never rebuilds it (D-282). Account export includes the rows.

---

## `manager_profile_suppressions`

The league identities of deleted accounts whose manager profile must never be rebuilt (Q-040, [D-282](../living-memory/DECISIONS.md); design.md open question 1). A league-mate's sync rebuilds every roster owner's profile from public league history, so deleting the rows alone would not keep a deleted person's profile deleted.
- **Lifecycle:** one row per id, inserted in `accounts._delete_user_data`'s own transaction (`database.suppress_manager_profiles`), so a committed deletion always has its suppression and a rolled-back one has none. Ids minted by the app (`acct_` account keys, `entry:` ids) are skipped: they are never a Sleeper roster `owner_id`.
- **Read:** `sleeper_trades_service.capture_manager_profiles` loads the suppressed subset of the league's owners once per capture (`database.load_manager_profile_suppressions`) and drops their rows before `replace_manager_profiles`.
- **Cleared:** when the same id's new `users` row is verified for the first time (`accounts.mark_user_verified`, `database.clear_manager_profile_suppression`): the person has proven control of the id and accepted the policy that discloses profiles. A username-only sign-in (unverified) clears nothing.
- **Retention:** kept indefinitely, unlike `deletion_scrub_jobs` (deleted when its scrub finishes): it is the minimal record needed to honour the deletion and holds no id.
- **Privacy:** no raw id, league id or name. Never exported (its subject is gone; `accounts._KEPT_WITH_REASON`) and never logged.

| Column | Type | Notes |
|---|---|---|
| `id_hmac` | str PK | Hex HMAC-SHA256 of the owner id under `EXPERIMENT_SALT_KEY`, domain-separated (`database.manager_profile_suppression_hash`). Changing the key orphans every entry ([config-reference](config-reference.md)) |
| `created_at` | str, not null | ISO UTC of the deletion |

New table: `metadata.create_all` creates it; `_migrate_db` is untouched.

---

## `member_rankings`

Latest Elo per (user, league, player). Replaced atomically (delete + insert) on submit.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str | |
| `league_id` | str | |
| `player_id` | str | |
| `elo` | float | |
| `scoring_format` | str | `'1qb_ppr'` / `'sf_tep'` (null = legacy) |
| `updated_at` | str | |
| `comparison_count` | int, nullable | Pairwise/trio votes behind this player's Elo, from `RankingService.comparison_counts()` at publish time. NULL on every pre-2026-09-04 row and on any publish whose confidence read failed. |
| `confidence_weight` | float, nullable | Weight written with this latest-board row. Historical fractional values remain stored, but D-185 gives identified deliberate ranking entries full authority for **new recommendations**, irrespective of method. Original impression/proposal valuation snapshots remain immutable; never reconstitute an old valuation from this mutable latest-board table. |
| `confidence_source` | str, nullable | `votes` / `seed` / `cross_format` / `explicit`, per player. Placement-band IDs read `explicit`; copy-from-format marks only the actual copied override IDs, not untouched rows published alongside them. Positive comparison count establishes deliberate vote input. Missing source/count remains unknown; do not fabricate provenance. |

**Why these three exist.** The requesting user's live `RankingService` has comparison counts, so `trade_service._shrink_user_elo` could shrink *their* board toward consensus. A league-mate's published snapshot carried only `elo`, so it was used **raw** — the engine trusted a stranger's board more than the owner's own. That asymmetry was measured at 86.9% of boarded-pair cards existing in only one direction (`docs/reviews/2026-08-19-armb-audit-claims-3-4.md` §3) and was called "structural, not tunable" because no knob could close it. These columns are what make symmetric shrinkage possible; `LeagueMember.comparison_counts` / `.confidence_weights` / `.confidence_source` carry them into generation.

**Per-entry read contract (D-185).** `load_member_rankings` adds internal `confidence_sources: {player_id: source}` beside the existing snapshot-majority `confidence_source`, weights and counts. `LeagueMember.confidence_sources` carries it through server/pair policy evaluation. Row provenance takes precedence over old method-based weights for new calculations; a majority of seeded rows must not erase a deliberate entry. This is an additive internal Python contract, not a new column or public partner-ranking payload.

**Deliberately not backfilled.** The evidence behind a historical row may no longer exist; do not fabricate counts or rewrite valuation snapshots. Rows without usable evidence fall back to consensus under the policy evaluator. Existing legacy raw-board generator paths remain a separately documented limitation, not proof of complete fallback coverage.

Written by all seven `upsert_member_rankings` call sites in `server.py` (trio/pair submit, tiers save, anchor, reorder, paste import, copy-from-format, `/api/rankings/submit`) via `server._ranking_confidence` + `_confidence_payload`.

Indexes: `ix_member_rankings_league_fmt_user` on `(league_id, scoring_format, user_id)` — `load_member_rankings` filters by `(league_id, scoring_format)` on every `/api/trades/generate`; trailing `user_id` covers per-user replace.

---

## `trade_matches`

Created when both users like mirrored trades. Lifecycle: `pending → accepted | declined`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `league_id` | str | |
| `user_a_id`, `user_b_id` | str | A swiped first |
| `user_a_give`, `user_a_receive` | JSON text | from A's perspective |
| `status` | str | `pending` / `accepted` / `declined` (default `pending`). Pre-2026-05 rows could be `active`; `_migrate_db()` flips any remaining `active` → `pending` once. |
| `user_a_decision`, `user_b_decision` | str | `accept` / `decline` / null |
| `user_a_decided_at`, `user_b_decided_at` | str | |
| `user_a_dismissed`, `user_b_dismissed` | int | 0/1/null — per-user inbox archive. Set by `dismiss_match`; `load_matches` hides the match from that user only. ELO-neutral (distinct from a decline). |
| `matched_at` | str | |
| `trade_concept_id` | str, nullable | The canonical concept both users' impressions share. This is what makes a match joinable to the two cards that produced it — `trade_hash` is viewer-relative and cannot. |
| `user_a_impression_id`, `user_b_impression_id` | str, nullable | Each manager's own impression. **The source of truth**; the timestamps below are denormalized audit fields, so a match stays readable even if event-query semantics later change. |
| `first_like_at` | str, nullable | When user **B** liked the mirror — earlier, by definition: their like is what made this match possible. |
| `second_like_at` | str, nullable | When user **A** liked, i.e. `matched_at`. |
| `match_latency_seconds` | float, nullable | `second_like_at − first_like_at`, clamped at 0. A malformed `first_like_at` yields NULL rather than raising — the match is the product event and must not fail on an audit field. |
| `match_valuation_json` | text, nullable | A **third** valuation snapshot (`trade_policy` schema v1, `snapshot_stage: "match"`): the unchanged package re-evaluated under the roster / consensus / board state at match time. Answers *"was the concept still valid when mutual interest formed?"* and must never overwrite either user's serve-time snapshot. |

**Why the timing columns exist.** A mutual trade is a **sequence**, not one simultaneous observation: A is served the concept → views → likes → the mirror becomes eligible for B → B may see it minutes or days later. Consensus values, rosters, personal boards and even the active policy can change in between. Evaluating both users against whatever state an analyst finds later is how "A liked and B did not" gets misread as a rejection when B was simply never shown the card. The three snapshots (A's impression, B's impression, this row) answer three different questions.

All seven are NULL on legacy matches and while `trade.valuation_telemetry` is off — which is the honest answer, since those matches genuinely have no impression-level provenance.

Indexes: `ix_trade_matches_user_a_league`, `ix_trade_matches_user_b_league` for cross-league `/api/trades/matches/all` scans.

---

## `trade_impressions`

Every trade card **shown** to a user — one row per card per completed generation job (not per `/status` poll). The implicit-negative side of the acceptance-model training data (Tier 2 work item 2.4); explicit decisions live in `trade_decisions`, and joining the two on `(user_id, league_id, give/receive sets)` labels each impression. Written by `log_trade_impressions()` from `server._run_trade_job`, after deck ordering, so `position_in_deck` records true served positions. Demo league excluded. Calibration's targeted refresh (job `source = "grading_refresh"`, either engine) writes none: it is never shown in Trades, and these rows are the weekly replenishment's "active" eligibility (`load_active_deck_user_leagues`; ADR-025 S4, ungated).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `user_id` | str | user the deck was generated for |
| `league_id` | str | |
| `target_user_id` | str | counterparty on the card |
| `give_player_ids` | JSON text | array, user's give side |
| `receive_player_ids` | JSON text | array, user's receive side |
| `basis` | str | `'divergence'` / `'consensus'` — how the card was generated |
| `likes_you` | int | 0/1 — counterparty had pre-liked the mirror trade |
| `mismatch_score` | float | |
| `fairness_score` | float | |
| `composite_score` | float | |
| `position_in_deck` | int | 0 = top card as served |
| `shown_at` | str | ISO timestamp |

Indexes: `ix_trade_impressions_user_league` on `(user_id, league_id)` — training queries scan one user-league at a time.

---

## `deck_impressions`

### Recommendation significance evidence

When significance mode is enabled, evaluated served rows may carry
`features_json.significance`: version, mode, eligible, reason, context,
thresholds, and qualifying centerpiece (asset ID, side, player/pick kind, and
viewer-personal/consensus source). This is private diagnostics, never public
opponent rankings. Shadow rows can record eligible=false while still served;
enforcement rejects do not get served-impression rows.

Organic `bakeoff_runs.config_json.significance` records captured settings,
evaluated/would-reject/removed counts and reasons, with per-arm final candidate
counts when attribution is available. These are post-generation,
post-existing-policy candidates, not the full enumeration pool; historical
generated/drafted counts retain their existing meanings. No new columns,
tables, event names or migrations. Existing diagnostic storage/retention rules
apply. See [scope](plans/trade-significance/scope.md).

### Owner-v1 snapshot namespace

The owner-construction trial uses existing columns/JSON; there is no new table
or column. When owner generation is included, real served-card impressions are
also written for selected routes and organic jobs even if the legacy F1 write
switch is off. Client view emitters still require `deck.signal_v2`; generated
or served rows alone are **not** views.

For `policy_variant="owner_v1"`, `valuation_json` has
`generator="owner_v1"`, `generator_version="owner-v1"`, `schema_version=1`.
This is an **owner-specific schema**, not the historical personal-market
valuation-v1 shape. Consumers must dispatch on the generator/policy discriminator,
never on the schema integer alone. It freezes exact selections/coverage,
market give/receive/ratio and applied limits, both managers' personal package
values/provenance, declared versus inferred outlook, usable-roster components,
lineup source and provisional utility coefficients. It binds the actual package;
post-construction mutation invalidates eligibility. Raw values remain private.

`features_json.owner_experiment` records selected surface, version
`owner-selected-v1`, stable request hash, assignment unit/probability,
captured time and package-scoped inputs; `served_market` freezes the control's
displayed totals too. Organic owner rows use `owner_request` (team-draft unit,
no invented equal-arm probability). `owner_generation` contains budget, pool,
shape, rejection and shortage diagnostics: the generator's full-solve report. Its shape
depends on how the owner deck was built (ADR-030, `deck.rules_first`):

- **full solve** (flag off, or out of rules-first scope): `generator`, `generator_version`,
  `score_kind`, `config`, `limits`, `pools`, `per_opponent`, `evaluated`, `emitted`,
  `rejections`, `shortage`, `small_supply`, `budget_exhausted`, `partial_search`,
  `max_cards_ignored`, `market_source_snapshot`, `elapsed_seconds`, and for revision 2
  `support_weights`, `term_efficiency`, `term_ordering`, `starter_evidence`;
- **rules-first, gated full solve** (the fallback): the same keys plus `construction`
  (`"rules_first_gated_full"`) and `rules_version`; packages skipped by the rules count under
  `rejections` as `deck_rules`;
- **rules-first, page search** (the normal case): the page-first search's report instead.
  Present: `generator`, `generator_version`, `score_kind`, `page_first_version`, `k`,
  `returned`, `complete`, `takes`, `universe`, `bounded`, `bound`, `priced`,
  `price_envelope`, `floor_pass`, `support_bounded`, `verified`, `eligible_verified`,
  `max_verifications`, `incumbent_budgets_bind`, `prefix_stable`, `term_exact_prefix`,
  `term_horizon`, `families_completed`, `family_verified`, `elapsed_ms` and the rules'
  `rules_version`, `rules_rejected` (screened entries dropped), `rules_unheld` (eligible proofs
  not held). **Absent:** `config`, `limits`, `pools`, `per_opponent`, `evaluated`, `emitted`,
  `rejections`, `shortage`, `small_supply`, `budget_exhausted`, `partial_search`,
  `max_cards_ignored`, `market_source_snapshot`, `elapsed_seconds`, `support_weights`,
  `term_efficiency`, `term_ordering`, `starter_evidence`. A reader of those keys must treat
  them as missing on page-built rows, never as zero. The exact owner fairness floor is
recorded without applying the legacy divergence/relaxation discount.

The once-per-run selected `bakeoff_runs.config_json` contains the full captured
input ledger; organic runs store it under `config_json.owner_request`. With flag
`trade.season_signal` on, an organic trade job's owner request also carries
`season_evidence` (schema `season-evidence-1`: state, reason, run id, model version,
weeks, slots, `players` {id: {ppg, games}}, `unprojected`, `free_agent_level`, digest,
`as_of`) beside `input_evidence`, whatever revision is selected; only its digest (or,
when unavailable, its state and reason) joins the request hash. The per-impression
`owner_request` keeps the card's assets' rows only. Under revision 5 the frozen proof
(`valuation_json`) adds a private `season_signal` object (lld §4). The slim form keeps
`season_evidence`. Each
joins the package-scoped impression record by request hash and capture time,
including board/pool values, lineup context, rosters and preferences. Capture
timestamps are not market source timestamps:
unavailable market-as-of is labelled unavailable. `model_arm` additionally
accepts `owner_v1`, `legacy_fair`, `legacy_asset_ideas`, `legacy_targeted`;
historical attribution remains unchanged. Real group occurrences can have
separate impressions for the same package. Use manager-specific later outcome
timestamps to distinguish their views/actions from offer creation.

Existing `propensity` is an ordering multiplier, **not** selected assignment
probability; the latter lives in explicit experiment JSON. Selected repeated
identical requests share assignment and are not independent trials.

Owner-exclusive mode (`bakeoff_owner_only` with owner include/serve) records a
distinct policy version `owner-only-v1` and assignment probability 1; there is no
concurrently generated legacy control. Analyze this configuration window
separately from the historical 50/50 selected experiment. Stored historical
rows are not rewritten. Organic diagnostics/configuration capture the exclusive
roster and bypassed output quotas; owner organic impressions also use
`policy_version="owner-only-v1"` with unit `owner_only`. Computational budgets
remain recorded; generator/version remains `owner_v1` / `owner-v1`.

Serving trial snapshots are withheld until all returned cards have real IDs;
failure/incomplete persistence produces a named unavailable job rather than
exposing an unmeasured owner draft. Run-ledger writes remain best-effort and are
not proof of exposure. The separate client `deck.signal_v2` flag must be enabled
for the trial readout's viewed denominator.

### Value-core rows (flag `trade.value_core`)

A job served by the value core writes one row per served card through the same `_log_deck_signal_impressions` → `save_deck_impressions` path. It writes them whenever the value core serves, independent of `deck.signal_v2` (client view events still need that flag). No new table or column. Every row of such a job carries every key below, because `save_deck_impressions` compiles its INSERT from the first row's keys.

| Column | Value on a value-core row |
|---|---|
| `model_arm` | `value_core`. **Not a bake-off arm**: the value core replaces the legacy stack for its job, so no other generator's cards share the deck |
| `policy_variant` | `value_core` |
| `policy_version` | `value-core-4` (the engine version; `value-core-3` 2026-10-10, `value-core-2` 2026-10-09, `value-core-1` before) |
| `arm_rank` | the served position, equal to `card_index` |
| `base_score` | the card's priority (its `composite_score`) |
| `final_score` | the effective priority after repeat penalties, as used by deck assembly |
| `propensity` | `1.0`: the order is deterministic |
| `fairness_threshold` | the ratio floor actually applied, `1 / (1 + band)` for the effective band |
| `valuation_json` | the value-core evidence, schema v1 below |
| `trade_concept_id` | the canonical, perspective-independent package id (same function as policy rows) |
| `source_like_impression_id` | `null`: the value core never injects likes-you cards |
| `assets_json` | `{"give": [asset ids], "receive": [asset ids]}` |

`valuation_json` for `generator = "value_core"` is a **generator-specific schema**, like the owner-v1 one: dispatch on `generator`, never on `schema_version` alone. Written with `json.dumps(..., sort_keys=True)`:

```
{schema_version: 1, generator: "value_core", generator_version: "value-core-4",
 deck_position,            # 0-based position in the assembled deck, before already-passed trades are removed
 weights:  {value, outlook, rank, repeat_penalty, player_cap},
 scores:   {value, outlook, rank, priority},                  # each in [0, 1]
 effective,                # priority minus repeat penalties
 market:   {give, receive, adjusted_ratio, premium, premium_side},   # raw market sums; premium_side "give"|"receive"|null
 core:     {band, gain_band, ratio_floor, ratio_ceiling, stud_premium, untouchable_min_ratio,
            uses_untouchable, drops_needed: [viewer, partner], budget_exhausted,
            throwin_min_ratio,
            throwin: {id, recipient, market, recipient_value} | null},   # recipient "viewer"|"partner"
 windows:  {viewer:  {window, score, source, pf_index, standings_weight},
            partner: {…same…}},   # window contender|rebuilder|middle; source declared|inferred|default
 detail:   {value:   {delta_ln, s_delta, best_in_id, best_in_market, best_in_starter, s_piece},
            outlook: {scale, viewer: {window, lineup_gain, future_gain, score}, partner: {…same…}},
            rank:    {has_board, gap_rel, top_asset, top_side, rank_delta}},
 assets:   [{id, side, market, personal, n}]}                 # personal/n null without a board entry
```

- `core.band` (the overpay side) and `core.gain_band` (the gain side) are the **effective** bands, after the client's fairness preference tightened them (if it did). The band is asymmetric: `ratio_floor` = `1 / (1 + band)` and `ratio_ceiling` = `1 + gain_band`.
- `core.throwin` is null unless the trade carries a throw-in: the one piece below the junk floors that its recipient values at ≥ `throwin_min_ratio` × consensus. `recipient` is `"viewer"` (valued on the viewer's board) or `"partner"` (valued on the partner's published board); `market` is its consensus value and `recipient_value` that board's value, both rounded to 0.1.
- `drops_needed` counts the sub-floor bench players each team would have to drop to stay within roster capacity.
- `pf_index` is null when standings were unavailable (non-Sleeper league, or the standings read failed). `source: "default"` marks a team whose window inference raised.
- `detail` floats are rounded to 4 decimals. The schema version bumps on any key change.

### Legacy F1 columns

TikTok-discovery **F1 signal spine** (flag `deck.signal_v2`, `docs/plans/tiktok-discovery/prds/F1-signal-foundation.md`). One row per card in the **final served deck order**, written once per completed generation job by `server._log_deck_signal_impressions` (→ `save_deck_impressions`), **only when the flag is on**. Additive: `trade_impressions` keeps writing unchanged. Demo league excluded. The row's `impression_id` is returned per card in `/api/trades/generate` + `/status` snapshots and echoed back by flag-on clients so `deck_outcomes` rows join to it.

| Column | Type | Notes |
|---|---|---|
| `impression_id` | str PK | Minted at build. **uuid4 hex** on every row written at build and on every ghost row. On a deferred (packed-evidence) deck's non-ghost card: **`<deck_job_id>:<card_index>`**, `backend/eval/contract.card_impression_id` (R4.2 U2), deterministic, ≤ 64 characters; the page payload carries it and the client posts outcomes with it, whether the card has a full row or is packed |
| `user_id` | str | user the deck was served to |
| `league_id` | str | |
| `deck_job_id` | str | generation job id (`_trade_jobs`) |
| `card_index` | int | 0 = top card, final served order |
| `trade_hash` | str | sha256[:16] of sorted give ids \| sorted receive ids \| partner |
| `features_json` | JSON text | **frozen at serve time** — shape, basis, likes_you, lane, give/receive positions, values + 500-wide value bands, `involves_pick`, `partner_user_id`, surplus margin (mismatch), fairness, need/partner fit, fit_premium, aggression_variant, relaxed, plus board-state-at-serve: `ranked_player_count`, `last_board_update_at`, `user_value_basis` (`personal`/`consensus`); `deck_source` only on F10 cron-pre-generated decks (`replenish`) and on Calibration's targeted refresh (`grading_refresh`, which receipts skip); `built_at` (ISO UTC, the build time: the logger's `served_at`) only on a deferred deck's full rows, frozen with the snapshot as the last key, since their `served_at` is the first delivery (ADR-025, ruling 25); `page_store: 1` on every row (full rows and narrow ghosts) of a deck admitted with a page-store scope (flag `trade.first_page_store`), frozen at build, so eval never reads a paged deck under the legacy delivered = served rule (models-lead R2.4 addendum §3); `taste_attrs` (F5, only while `deck.taste_vectors` is on) — the card's frozen taste-attribute keys consumed by `user_taste` updates; `wildcard: true` + `wildcard_pool_size` + `wildcard_provenance` (`taste_tercile`/`low_data_arm`/`uniform`/`audition`) only on the F7 exploration wildcard (flag `deck.exploration`); `first_deck: true` (F9, only while `deck.first_session` is on) on every card of a user's FIRST deck for the league — `first_session_like_position` = MIN(`card_index`) over like outcomes joined to these rows |
| `propensity` | float NOT NULL | the Thompson multiplier **actually applied** to this card's sort key (`0.5 + beta draw`, in (0.5, 1.5)); `1.0` when ordering was off (deterministic serve). **F7 exception:** on a wildcard row (features_json `wildcard: true`) this is instead `exploration_rate × 1/wildcard_pool_size` — the uniform-draw probability that REPLACES the Thompson multiplier (the wildcard never entered the ordering draw) |
| `base_score` | float | `composite_score` before presentation multipliers |
| `final_score` | float | ordering key after Thompson/diversity multipliers (= base when ordering off) |
| `archetype` | str | lane label when stamped (`window`/`value`), else null |
| `shape_bucket` | str | `"1x1"`, `"2x1"`, … (the Thompson arm) |
| `served_at` | str | ISO UTC |
| `centerpiece_id` | str | **F3** (flag `deck.fatigue`) — highest-consensus asset in the package (deterministic tie-break by id), the per-item fatigue key. Stamped only while `deck.fatigue` is on; NULL on pre-F3 / flag-off rows |
| `is_ghost` | int | **suggestion.telemetry** (all five columns below: stamped only while the flag is on; NULL on flag-off / pre-telemetry rows; `docs/plans/matchmaking-engine/telemetry-scope.md`) — 1 = ghost suggestion: deterministically withheld from display (per league × ISO week × `trade_hash`, ~1-in-`ghost_holdout_one_in`), fully logged, **never rendered** — it appears in no job snapshot and can never receive a `deck_outcomes` row, so outcome-joined reads ignore ghosts naturally. Ghost rows' `card_index` is the **would-have-been** rank in the pre-withhold order; served rows keep true served positions (0..n-1 contiguous) |
| `policy_version` | str | serving-policy id, e.g. `v3+ts.div.fat@r1` — engine version + active ordering-layer flags + `suggestion_telemetry.POLICY_REV`. The OPE attribution key |
| `candidate_set_id` | str | soft reference → `deck_candidate_sets.candidate_set_id` (the action set this card was chosen from) |
| `candidate_set_size` | int | denormalized `deck_candidate_sets.size` |
| `assets_json` | JSON text | `{"give": [asset ids], "receive": [asset ids]}` — the first-class asset bundle (`trade_hash` can't be inverted); what the executed-trade matcher compares against `sleeper_trades` |
| `model_arm` | str | **trade.bakeoff** (both columns below: stamped only while the flag is on; NULL on flag-off / pre-bake-off rows; `docs/plans/three-model-bakeoff/scope-phase3.md`) — the arm that PRODUCED this card: `baseline` \| `current` \| `gen_v2`. **Denormalized** from `policy_version` (which also carries it as `<policy>/bo:<arm>`) so no query has to parse a string. NULL on a served card no arm produced — a likes-you injection — which is the honest answer, not a gap. Written on **every** row of a bake-off deck (never conditionally): `save_deck_impressions` inserts the batch with `executemany`, which compiles the statement from the FIRST row's keys, so a deck led by an unattributed card would otherwise silently drop attribution for the whole deck |
| `group_key` | str | **trade.bakeoff** (this and the two below: deck composition, operator decision 2026-08-18, `docs/plans/three-model-bakeoff/scope-composition.md`) — which **group**'s quota this card filled: `current_divergence` \| `current_consensus` \| `gen_v2` on the default roster. A group is (arm, basis), quota'd 5 value / 5 outlook, and the groups — not the arms — are what interleave. NULL when no group produced the served deck: a likes-you injection, a dark-mode deck (arm B's own list in arm B's own order, so those cards filled nobody's quota), or a run with `bakeoff_group_size` = 0 |
| `group_rank` | int | **trade.bakeoff** — 0-based rank inside that group's composed list. Distinct from `arm_rank` (rank in the arm's own FULL ranked list — the generator's opinion) and from `card_index` (deck position). The three answer different questions and all three are recorded; none is derivable from the others |
| `lane_slot` | str | **trade.bakeoff** — which quota slot the card took: `value` \| `outlook` \| `fill`. `fill` means it took a residual slot its own lane did not earn — only reachable under `bakeoff_fill_policy` = 1, or when the lane axis is undefined for the deck (`groups_json[key].lane_split_active: false`). **Lane reallocation (D-086) never produces `fill`:** a value card that took a slot the outlook lane could not use is stamped `value`, because it is a value-lane card in a value slot — the group's value quota grew, no card crossed lanes. Read `groups_json[key].realloc` for how many slots moved. The flag is what stops an analysis mistaking a value-lane backfill for a card that genuinely filled an outlook quota. The card's own `basis` and `lane` are already on `features_json` (and `lane` on the `archetype` column), so no field is duplicated here |
| `trade_intent` | str | **trade.bakeoff** — the EFFECTIVE #172 intent lens this card was filtered under: `consolidate` \| `tier_up` \| `tier_down`, or NULL for an unfiltered deck. Like `fairness_threshold` this was persisted **nowhere** before, and like it the requested and effective values genuinely diverge: `_generate_trades_impl` resolves the request to `None` whenever `trades.intent_modes` is off (a client that sent `consolidate` was served an unfiltered deck), the route already drops anything outside the three modes, and `_filter_by_trade_intent` is a POST-generation filter. **Why it exists:** the user-facing trade settings stay visible during the bake-off (operator decision 2026-08-18 — testers are briefed verbally instead), so a tester can switch the intent chip mid-test and shift every group's basis/lane mix, and without this the shift would be invisible in the data. Same every-row write rule as the columns above |
| `fairness_threshold` | float | **trade.bakeoff** — the consensus fairness bar this card ACTUALLY had to clear. The client sends a per-request value (0.75 fairness toggle on / 0.50 off) which the engine then composes **per card**: a `relaxed` card (#189, reachable on an organic deck via the user's acquire/trade-away preferences) rides `min(requested, relaxed_fairness_threshold)`; a `divergence` card rides `min(…, fairness_floor_divergence)` (both members have real boards, so the consensus check is an extreme-case veto only); a `consensus` card keeps the full bar. NULL on an arm `gen_v2` card — `trade_gen_v2` takes no `fairness_threshold` at all, its bar is the `gen2_*` dual-board ε stack — which is the honest answer, not missing data. **Why it exists:** before this the value was persisted nowhere (`docs/reviews/2026-08-18-trade-logic-archaeology.md`), so a per-arm comparison spanning sessions with different client settings compared arms AND thresholds at once with nothing in the data to separate them. Same every-row write rule as the two columns above |
| `arm_rank` | int | the card's **0-based rank within its own arm's ranked list** — never its deck position (that is `card_index`). The pair `(model_arm, arm_rank, card_index)` is what separates model quality from deck-position effects: `arm_rank` is what the model thought, `card_index` is where the interleaver put it |

`features_json` additionally carries `also_proposed_by` (list of arm names) on a bake-off card that ANOTHER arm also proposed — the duplicate ledger. Credit is first-picker, so the trade appears once; agreement is recorded rather than discarded.

**Bounded small-player presentation:** enabled eligible jobs add
`features_json.presentation = {version: "simple-player-v1", window_size: 6,
original_index, final_index, give_player_count, receive_player_count}` to every
served occurrence, including locked/unmoved ones. `original_index` is its
post-policy/pre-permutation position. Records travel through the final
order-preserving pass/source filter; `final_index` equals the actual F1
`card_index` at insertion. Known counts are integers; unknown sides are null.
Duplicate-shaped objects and repeated occurrences retain separate position
records; removed occurrences get no row. Subsequent polling cannot rewrite
frozen indices. Off/exempt jobs have no presentation key.

The captured serving version adds `/pp:simple-player-v1` before
`/bo:<arm>`. Existing `model_arm`, original arm/group ranks, real propensity,
and separate valuation `policy_variant` are unchanged. Presentation stamping
does not enable suggestion/candidate/ghost telemetry and never writes an
impression while F1 logging is disabled. This uses existing JSON/string
columns, not a schema migration. Exposure analysis must distinguish this
serving order from original model rank and cannot infer causal acceptance
improvement from the before/after labels.

**Fit challenger keys (PR-F3, LLD §3.3 — T2 contract):** on EVERY bake-off row — never conditionally, because `save_deck_impressions`' executemany compiles from the first row's keys and the M4 null-share tripwire needs absence to be impossible — `features_json` carries two more keys, null-valued when absent: `fit` (the arm-fit dual-score payload `{you, them, aggregate (0–200), bucket ∈ {both_high, mixed, you_tilt, them_tilt, both_ok, weak}, boards ∈ {both, viewer, partner, none}, ver, r5_fail, lenses: {you|them: {board, vs_consensus, consensus}}}` — non-null only on served `model_arm='fit'` cards; lens nulls DO serialize) and `fit_diag` (the M3 stamp `{you, them, bucket, ver, lenses}`, present on every card of every arm the post-ranking `stamp_fit_diag` pass reached, null when a card was unscorable). Analysis keys on `fit.boards` — **never** on `basis`, which on a fit card means data-availability, not divergence supply. A `fit_diag` null-share > 5% per arm marks the window suspect (readout §7f). Flag-off rows are byte-identical — both keys sit inside the `bakeoff_run is not None` guard. **`surplus_margin` on `model_arm='fit'` rows** inherits `mismatch_score` = the harmonic mean of the two 0–100 team scores (HLD F-4 — zero when either side scores zero, never used for ranking), NOT a value-space surplus.

**Counterparty-breaker keys (2026-08-21, flag `trade.breaker`; [LLD](plans/counterparty-breaker/LLD.md) §1.4/§2.1/§2.5):** on EVERY row of a flag-on deck — **organic rows included**, unlike the two fit keys above, because the breaker's copy sits *outside* the `bakeoff_run is not None` guard — `features_json` carries two more keys, `breaker` and `breaker_shadow`. Same executemany reasoning as the fit keys, one step stricter: the value is **never a bare null**. A card the evaluator could not score carries a labeled minimal marker `{ver, degraded, objections: null}` instead, so "we did not score this" and "the key went missing" are different states in the data.

- `breaker` — the counterparty-seat verdict: `{ver ("brk-1"), objections: [one entry per class, all six, always], top, narrated, suppressed, tmpl_ver, outlook_src, outlook_pair, format_gap, degraded, them, ms}`. Each `objections[]` entry is `{code, severity (0–1, 3-dp), evidence{}}` plus `skipped` when that class did not run (`format_gap`, `not_applicable`, `predicate_error`). `code` is drawn from the **shipped `trade_pass_reasons` layer-2 vocabulary** (see [`trade_pass_reasons`](#trade_pass_reasons)) plus the one registered extension `roster_crunch` — that shared vocabulary is the whole point, since it makes "predicted objection" ⨝ "filed pass reason" a join rather than a mapping exercise. `other_text` is never emitted, and `shape_aversion` (a `producer=negmem` code) is a defect. `top` is the argmax over classes clearing their per-class floor, tie-broken by a version-pinned priority constant, and is `null` when nothing clears. `narrated` holds the rendered sentence (non-null ⇒ `top` non-null) and is always null while `trade.breaker_narrative` is off; `suppressed` names why a candidate did not narrate (`below_floor` / `repetition` / `class_ineligible` / `format_gap` / `template_error`). `them` is a passthrough of `fit_diag.them`, never re-scored. `ms` is diagnostics only and never an input to a verdict.
- `breaker_shadow` — the same shape evaluated from the **viewer's own seat** (knob `breaker_shadow_run`), the primary calibration population: the viewer files real pass reasons, the counterparty mostly does not. `narrated` is always null here — the shadow never renders. Null when the shadow knob is off.
- **Readout rules.** Filter on `ver` (a `ver: null` row is the synthetic `flag_flip_or_unstamped` marker written when the flag reads on at log time but the card was never stamped — degraded, never "covered"); rung-marked rows are likewise never covered. `is_ghost = 0` regardless (the no-ghost ruling). Flag-off rows are byte-identical to pre-feature: neither key is written at all.

**Negative-results-memory key (2026-08-22, flag `trade.negmem`; [LLD](plans/negative-results-memory/LLD.md) §3.3/§6.5):** one key, `negmem`, written on **every** row a job produces — served and ghost, every bake-off arm, organic decks included — whenever the job built a map (flag ON **and** the league allowlisted). The value is **never null and never absent within such a job**: the same executemany reasoning as the two families above, one step further — absence carries information here, so "no influence" is a stamped `m: 1.0`, not a missing key. The ON-condition being both flag **and** allowlist is why a non-allowlisted league is byte-identical to flag-off (invariant C1).

- `negmem` — four shapes, mutually exclusive, all carrying `ver` (integer, `negmem.NEGMEM_VER`, currently `1`):
  - **influenced** — `{m, keys, ev, ver}`. `m` is the effective multiplier applied to this card, in `[negmem_floor, 1.0)`, rounded to 4 dp. `keys` is the sorted list of reason families that produced it (⊆ `["fit", "value"]`) — the "named down-weight" the operator checklist looks for. `ev` maps each of those families to its decayed evidence mass at serve time (2 dp), so a row explains itself without re-running the builder.
  - **uninfluenced** — `{m: 1.0, ver}`. The card was consulted and nothing fired: no cell, sub-`min_evidence` evidence, or `negmem_strength = 0`. Arm A (`model_arm = 'baseline'`) stamps exactly this on every row, because `MODEL_A_PROFILE` pins `negmem_strength = 0.0`.
  - **exempt** — `{m: 1.0, exempt: true, ver}`. A likes-you **injection**: built by the injector, which has no consultation seam, so it was never offered to the memory. Only cards with no consult site get this — an *organic* card the injector merely boosted keeps its real stamp, because it was consulted at generation before its like status was known.
  - **degraded** — `{m: 1.0, degraded: true, ver}`. The map built but was discarded as unhealthy (a read raised, or the build exceeded `NEGMEM_DEGRADE_MS`). Overrides every card's own stamp for that job, so a degraded window is visible as a block rather than inferred from missing influence. A **hard** build failure is different: no map exists, so the key is absent entirely and the job is indistinguishable from flag-off.
- **Stamps are COPIED at logging, never recomputed.** The value is whatever the generation seam attached to the card. By logging time every arm's config overlay has exited, so recomputing would stamp arm-A rows with the live arm's multiplier — the reason the assembly code contains no `effective_mult` call and no knob read.
- **`m` on a fit-arm row is real but does not appear in the scores.** The fit seam is ordering-only: it multiplies the rank key, not the published `composite_score`. So on `model_arm = 'fit'` rows `base_score` is pure, while on serving and gen_v2 rows `base_score` already contains `m` — which is what makes the GR4 joint (`negmem_m × final_score / base_score`) count `m` exactly once on every path. Query: `scripts/negmem-gr4-joint.sql`.
- **Readout rules.** Stamp coverage is the health tripwire, not a nice-to-have: while the flag is on for an allowlisted league the expected rate is **exactly 1.0** (`scripts/negmem-stamp-rate.sql`). Anything less means map builds are failing silently. Zero *rows* means the allowlist is empty, not that builds failed. Old blobs are inert serve-time facts — never re-stamped, never backfilled — so `ver` is the only compatibility handle.

**Job-dict `negmem_note` (not a column).** The same jobs also write a `negmem_note` onto the in-memory `_trade_jobs` progress dict — `{degraded, build_ms, cells}` — following the `suppression_note` precedent. It is an operator-visible progress note, not part of the deck contract and not persisted anywhere; the C1 byte-identity claim covers cards, scores, order and rows, and deliberately excludes this key. Absent when no map was built.

### Personal-market policy columns (2026-09-04)

Scope block: `docs/plans/personal-market-policy/scope.md`. All four are NULL while `trade.valuation_telemetry` is off and on every pre-change row; additive via `_migrate_db`, **no backfill**.

| Column | Type | Notes |
|---|---|---|
| `valuation_json` | text, nullable | The frozen **serve-time** valuation snapshot (`trade_policy.build_valuation_snapshot`, `schema_version: 1`). |
| `trade_concept_id` | str, nullable | Canonical, **perspective-independent** id for the package. |
| `policy_variant` | str, nullable | `legacy` / `personal_market_v1` / `value_core` — which eligibility/ranking/deck POLICY governed the job. |
| `source_like_impression_id` | str, nullable | The counterparty's impression, set **only** on a card injected because they had already liked the mirror. |

**`valuation_json` is an audit/replay record, not a replacement for the scalar columns beside it.** `fairness_score`, `base_score` and friends stay exactly where they are. What this adds is the half they cannot answer: the raw *and* effective values each manager's **own** board put on each side, the confidence behind them, the floors that applied, and a per-asset breakdown. `member_rankings` is replace-in-place, so without this the values behind a served card become unrecoverable the moment either manager re-ranks. Written for **served, shadow and ghost** rows alike.

Shape (v1) — direction semantics are viewer-centered for **both** boards, i.e. `gives_*` always names the card's give side, and the partner *gives the card's receive side*:

```
{schema_version, snapshot_stage, scoring_format, basis,
 market:        {viewer_gives, viewer_receives, ratio, consensus_asof},
 viewer_board:  {source, gives_raw, receives_raw, gives_effective,
                 receives_effective, effective_surplus, gain_pct,
                 package_confidence, board_updated_at},
 partner_board: {…same…},
 mutual:        {personal_opportunity, harmonic_effective_surplus,
                 trade_confidence},
 policy:        {policy_version, model_arm, value_basis, requested_floor,
                 policy_floor, effective_floor, eligibility_lane, eligible,
                 rejection_reason, relaxed, value_model_version},
 assets:        {give: [{id, market_value, viewer_raw_value,
                         viewer_effective_value, viewer_confidence,
                         partner_raw_value, partner_effective_value,
                         partner_confidence}], receive: […]}}
```

`raw` is the personal board **before** confidence shrinkage; `effective` is after shrinkage and the D-085 placement clamp. Package totals are the values the gate actually used (package curve + waiver-slot cost), never simple asset sums. When the opponent has no real board, `partner_board.source` is `"consensus"` and every personal/confidence field is **null** — a fabricated board would make a one-board card indistinguishable from a proven mutual win in every later query.

**Integrity rule enforced at write time:** the snapshot's asset ids and directions must match the row's `assets_json`. A mismatch increments `trade_policy.HEALTH["asset_mismatches"]` and leaves the column NULL — a snapshot built from a different package than the one served is worse than no snapshot.

**`trade_concept_id` does not replace `trade_hash`.** `trade_hash` is viewer-relative — A's card and B's mirror hash differently — which is why it cannot join the two halves of a mutual match. The concept id sorts the two participants and attributes each asset side to the sorted user, so both perspectives produce the same string; league and both participants are inside the hash so identical packages between different managers never collide. `trade_hash` keeps driving viewer-relative fatigue and dedup. The two answer different questions.

**`policy_variant` is orthogonal to `model_arm`.** `model_arm` says which *generator* produced the card (`current` / `challenger` / `gen_v2` / …); `policy_variant` says which *policy* governed the job. Recording them separately is what lets a result be read overall **and** per generator. A deck never mixes variants.

### Deferred evidence: `evidence_tier` (ADR-025 stage 1, 2026-10-20)

Flag `trade.first_page_store` (default **false**). Spec: `docs/plans/org-bringup/adr-025-draft.md` "Decision" and models-lead's C1–C9. While the flag is on, an **organic** trade job (`_kickoff_trade_job`: no pins, no opponent, no intent, not presentation-exempt, not the demo league, and no `source` or `source = "replenish"`, the weekly replenishment) runs with `evidence_mode = "deferred"`: its logger mints `impression_id`s and assembles the rows it would write, frozen at build (C6) exactly as `save_deck_impressions` would insert them (compacted, debug subtrees as `deck_diagnostic_snapshots`), but writes **no** `deck_impressions` or `deck_candidate_sets` row (C2). A deck that is never delivered (a superseded pre-build, a session-init warm-up nobody opens) writes nothing, nor does a run that hits the safety ceiling. A run that ends partial (it errors, times out, is superseded, or its assembly fails) writes exactly its **delivered** cards, plus its assembled ghosts and candidate set, every row `partial_run` (head-eng ruling 9: a timed-out job's published batches still serve on the legacy path, and swipes on them must land); nothing when none was delivered. Rows are written when a response sends the deck's cards (`_trade_job_public_view`, `_trade_page_view`: page 1, stored-page slices, live-job cursor pages, a non-organic deck's own `deck=` pages, first pages rebased onto a row, a job or (lineage) a gone deck's scope row, legacy polls), by `database.save_deck_evidence`, off the request thread, idempotently (`ON CONFLICT (impression_id) DO NOTHING`), and only for the cards the response actually sends **after S0's serve rules** (#370). A card S0's I-1 filter drops gets **no row at all**, neither delivered nor `first30` / `full_interim` / `partial_run` (models-lead C-b, option b: write impressions after I-1, so a dropped card never reads as a served position; its `card_index` is a gap and its `trade_hash` stays in the candidate set). Once the deck has written, a dropped card stays unwritten even if a later serve sends it (its roster moved back, rare), so an outcome on it is dropped as an unknown id. A gate-miss withhold (§3b `wait_reason`) or `roster_check_unavailable` sends nothing and writes nothing. Repeat polls of delivered cards write nothing again. A deck first delivered after its job left the process whose job held cards past the stored ones (S1b: the store keeps 90; the blob records `truncated`) is written as a partial run: its delivered cards, ghosts and candidate set, every row `partial_run`, since the rest is gone and replay must never take it as whole. A deferred deck's other build-time writes wait for its first delivery too, each exactly once: its `trade_impressions` rows (`shown_at` = that write), its `bakeoff_runs` row and the `trades_generated` event (props unchanged; analytics-lead R3: once per deck). A never-served deck writes none of them; a partial run never emits `trades_generated`. The page store's `evidence_blob` carries the `trades_generated` props, the stored cards' `trade_impressions` fields and the **slim** `bakeoff_runs` row (S5), so a deck first delivered after its job left the process still writes its run: every column and config key as built, with the owner request's frozen `input` and `input_evidence` replaced by `owner_request_sampled = false`, `input_sha256` and `input_bytes` (see `bakeoff_runs.config_json`); in process the full row is written. Every other job (pinned, opponent, intent, presentation-exempt, Calibration's targeted refresh `source = "grading_refresh"`, value core, prepared adoption, demo) is `live`: rows at build, `evidence_tier` NULL, as before. A `grading_refresh` job (ungated, either engine) is never registered under the user's Trades job key (`_kickoff_trade_job`'s `shared`), so it never joins, reuses or supersedes the user's Trades job and Trades never serves it; it also writes no `trade_impressions` and emits no `trades_generated` (ruling 30; S4), and receipts skip its rows; its `deck_impressions` rows are Calibration's to read.

| Column | Type | Notes |
|---|---|---|
| `evidence_tier` | str, nullable | Which rule wrote the row. **NULL** on every row written at build (flag off, or a live-mode job) and on all pre-change rows; additive via `_migrate_db`, no backfill. On a deferred deck, by head-eng's **ruling 17 precedence, ghost > first30 > delivered > archive**: `ghost` (C5: never delivered, always a narrow row, below, even inside the first 30); `first30` (C4: `card_index < 30`, a full row whether delivered or not; `delivered_at` says which); `delivered` (a card past the first 30 sent to a client); `archive` (C8: an undelivered card past the first 30 of a 2% archive deck, `backend/eval/contract.is_archive_deck`: the first 8 hex digits of `sha256("c8-archive-v1\|" + deck_job_id)`, mod 10000, < 200; kept, not purged, until the packing stage restores C8's retention: models-lead R2.6 S2). Two **additional values**: `full_interim` (stage 1 only, at `archive`'s rank: an undelivered card past the first 30 of a non-archive deck, written in full at the deck's first delivery, today's per-served-deck cost; the packing stage replaces these) and `partial_run` (ruling 21's replay-exclusion tag: every row a run that ended partial writes, its delivered cards and its ghosts, and every row of S1b's truncated lost-job deck; it **overrides** the precedence, so such a ghost is `partial_run` with `is_ghost = 1` and a narrow row, and such a first-30 card is `partial_run` too; replay and Calibration's current arm skip a job with any `partial_run` row, ruling 25). A later delivery never downgrades a tier: it raises only `archive` and `full_interim` to `delivered`, stamps `delivered_at`, and never touches `ghost` or `partial_run`. **With `trade.packed_evidence` (S8, R4.2's revised C3)** no `delivered` or `full_interim` row is written: the first delivery writes `first30`, `ghost` and, on an archive deck, `archive` rows, and every other card is packed ([`deck_evidence_packs`](#deck_evidence_packs)); a later delivery only stamps `delivered_at` on a row that exists; a card's first outcome writes its row as **`viewed`** (or raises an `archive` row to it). **Receipts and the executed-trade matcher (`was_recommended`) read a row as a recommendation (U6, analytics-lead's R-U6a, models-lead's R3; one shared predicate, `database._evidence_shown`) only when** its tier is NULL (written at build: legacy and flag-off rows, unchanged), **or** it is `first30`, **or** the card has a first outcome of any kind (`viewed`, `like`, `pass`, `propose`, `undo`, `not_interested`) in [`deck_outcomes`](#deck_outcomes), joined by `impression_id` (an indexed EXISTS on `ix_deck_outcomes_impression`). "Viewed" comes from that outcome, never from the tier or from whether a full row exists, so `delivered` (sent, not seen), `archive`, `full_interim`, `partial_run` and even a `viewed` row count only once acted on. Ghost rows are unchanged (receipts skip them; the matcher links them as its incrementality read). An acted-on card with no full row (no `assets_json`: the upgrade miss) can be neither graded nor matched: both readers report it per run, cause `restart_split` (a row built from the pack past the 90 stored cards) or `other`, never dropping it silently. No row is deleted by the evidence path (S2); the only deletes are the retention cap's (#523, dark at cap 0) and account deletion's. |
| `delivered_at` | str, nullable | ISO UTC: when this card was **first sent to a client**, on a deferred deck's row whatever its tier (`first30` and `partial_run` included). Set at the delivery write; a card written undelivered and delivered later is stamped then, once. **NULL** for an undelivered card (`first30`, `archive`, `full_interim`), every ghost, and every row written at build (flag off, or a live-mode job) **except a live-mode page-scoped deck's** (the value core, prepared adoption: rows written at build with the `page_store` marker, tier NULL): each of its deliveries stamps exactly the cards that response sent, by `impression_id`, with the response's time, once (the first delivery wins), never a ghost's (#417 cross-check P2-1, `database.stamp_live_deliveries`, off the request thread inside the deck's lease), so eval v5 reads its delivered positions from `delivered_at`; additive via `_migrate_db`, no backfill. |

**Narrow ghost rows (C5).** On a deferred deck a ghost row keeps every scalar column, `impression_id` and `assets_json`, has `valuation_json` NULL, and its `features_json` holds **only** the compact scorer inputs: `value_model.extract_features`' keys (`give_value`, `receive_value`, `surplus_margin`, `fairness_score`, `ranked_player_count`, `shape`, `lane`, `basis`, `give_positions`, `receive_positions`, `involves_pick`, `likes_you`, `relaxed`, `user_value_basis`) plus `_inject`'s card inputs `partner_user_id`, `taste_pref_long` and `taste_pref_short` (the serve-time taste matches, when stamped; no writer sets them yet, and a scorer reads them as 0.0 when absent) and the provenance key `taste_attrs` (when stamped): exactly `backend/eval/contract.FROZEN_INPUT_KEYS`, which the writer imports, plus the deck's `page_store` marker when it has one. A ghost inside the first 30 stays narrow. The executed-trade matcher (`partner_user_id`, `assets_json`) and replay's scorers read these keys unchanged; `eval/scorecard_evidence.py` sees no valuation on them.

**`served_at`** on a deferred row is the deck's **first delivery** time, one timestamp shared by every row the deck writes (ghosts and later-written rows included), as the logger's start was one per deck before. Features and valuation stay frozen at build (C6).

Indexes: `ix_deck_impressions_user_league` on `(user_id, league_id)`; `ix_deck_impressions_job` on `deck_job_id`; `ix_deck_impressions_served` on `served_at` (the evidence retention prune's pack-less decks). The last is declared on the table, so a fresh DB gets it, but on prod it is built by `scripts/create_evidence_retention_index.py` (`CONCURRENTLY`, a 5 s `lock_timeout`), never at boot. Until it exists the prune skips pack-less decks. **Retention** (legal R28.20 (iii); dark until the cap is set, `docs/config-reference.md`): the cleanup loop's `purge_deck_evidence` deletes, from a deck's first delivery, a packed deck's rows here after `deck_evidence_full_row_days` (90), and every store of a deck after `deck_evidence_retention_days` (365), all at once: its outcomes, pass reasons, rows, withdrawals, candidate set, `bakeoff_runs` row, `trade_policy_shadow` rows and pack; legacy `trade_impressions` and `trade_page_store` rows past the cap too. A deck with no pack keeps its rows until the cap. No archive index yet: the partial index for C8's purge (`(evidence_tier, served_at) WHERE evidence_tier = 'archive'`) arrives with stage-2 packing, which restores the purge (S2), and must be built `CONCURRENTLY` off the boot path (an operator one-off or a separate migration script, with a `lock_timeout`), never in `_migrate_db`: a plain `CREATE INDEX` on prod's `deck_impressions` blocks writes for a full scan and can outlast gunicorn's 120 s boot timeout.

---

## `deck_outcomes`

F1 labels, **append-only**, joined to `deck_impressions` by `impression_id` (soft reference, no FK — late/duplicate labels legal, rows never mutated). Written by `server._save_deck_outcome_safe` from: `/api/trades/swipe` (`like`/`pass` + dwell/engagement fields), `/api/trades/flag` (`not_interested`), `/api/trades/propose` (`propose`), and the `/api/events` side-channel (`deck_card_viewed` → `viewed` — client fires it after a card is front-of-deck ≥500 ms — and `swipe_undone` → `undo`). An undo **appends alongside** whatever the original outcome was. All writes require flag `deck.signal_v2`, a verified owning HTTP session, an existing owned impression and valid bounded fields. `/api/events` writes only after validated analytics commit; duplicates/races trigger callbacks only for actually inserted event IDs. One view and up to 32 of each other action are retained per impression.

**One exception to duplicates-are-legal (2026-08-29):** `pass` is a disposition and an impression gets at most one *live* pass row. Flag-on clients fire both the decline-reason tile tap (`/api/trades/pass-reason` writes the pass server-side) and the unchanged swipe POST for the same gesture, which double-wrote passes on ~30% of passed impressions in prod; `_save_deck_outcome_safe` now skips a `pass` while `database.deck_pass_outcome_recorded` is true (more `pass` rows than `undo` rows), counted as `dup_pass` in the `/api/admin/analytics/health` reject counters. An undone pass may be passed again.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `impression_id` | str | `deck_impressions.impression_id` |
| `action` | str | `viewed` \| `like` \| `pass` \| `not_interested` \| `propose` \| `undo` (enum enforced in `save_deck_outcome`) |
| `dwell_ms` | int | card fronted → disposition, paused on app background, capped 120 s client-side |
| `detail_expanded` | int | 0/1/NULL — opened player menu / swap sheet / keep-side on the card |
| `calc_opened` | int | 0/1/NULL — edit-in-calculator (#190) from the card |
| `acted_at` | str | ISO UTC (server clock) |
| `user_id` | str, nullable | **G3-e (legal R28.22, 2026-10-29):** the acting session user, written by `save_deck_outcome` from `acting_user_id`; the insert's owner check makes it the impression's owner. Account deletion and export match on it **as well as** on the user's rows and packs, so an outcome stays reachable however its deck's evidence is stored or pruned (deletion counts what only this column reached as `deck_outcomes_by_owner_deleted`). NULL on rows written before it: additive via `_migrate_db`, **no backfill** (those are reached through rows and packs) |

Indexes: `ix_deck_outcomes_impression` on `impression_id`; `ix_deck_outcomes_user` on `user_id` (G3-e). A fresh DB gets it from the declaration; on an existing table it is built **off the boot path** by `scripts/create_outcome_owner_index.py` (Postgres: `CREATE INDEX CONCURRENTLY`, 5 s `lock_timeout`, autocommit; an INVALID leftover is dropped and rebuilt), never in `init_db`: a plain `CREATE INDEX` holds a SHARE lock that blocks every outcome write for its scan. Until it exists, deletion and export find the rows by a scan.

---

## `trade_pass_reasons`

Decline-reason capture (flag `feedback.decline_reasons`, `docs/plans/decline-reason-capture/SPEC.md`) — **one UPSERT row per passed card**, keyed on `impression_id` (soft reference to `deck_impressions`, no FK, house style). Written only by `POST /api/trades/pass-reason`, gated by that flag alone (operator decision 2026-08-17: ships to all users; SPEC §5's tester-allowlist scoping is superseded).

The three tiles (Value · Fit · Neither) replace the card's ✕, so **tapping a tile IS the pass** — one gesture writes the disposition and the layer-1 reason together. The disposition itself still lands in `deck_outcomes` as `action='pass'` exactly as the ✕ wrote it; this table is the *reason*, not the disposition.

**Why upsert, when its `deck_outcomes` sibling is append-only:** every tap commits on its own and no tap may lose an earlier one (SPEC §3), so the row grows in place — layer 1 → layer 2 → free text. `deck_outcomes` could not host this: its rows are never mutated by contract, it holds several rows per impression, and it has no unique key to upsert on. Only the fields a given call supplies are written, so a layer-2 tap cannot blank layer 1.

**`impression_id` is never required** (operator decision 2026-08-17): a client that sends none — `deck.signal_v2` off, or a legacy card — must still be recorded, never refused. When one IS sent it is **validated before it becomes a key** (the 2026-08-14 ownership rule): an id that names no impression, or belongs to another user, degrades to the same per-user surrogate `local:<user_id>:<trade_id>`, so the answer is never lost and the write never lands in another user's key space. `key_source` records which path a row took — only `impression` rows join the F1 spine and are usable for off-policy evaluation.

| Column | Type | Notes |
|---|---|---|
| `impression_id` | str PK | `deck_impressions.impression_id`, or `local:<user_id>:<trade_id>` when unvalidatable |
| `user_id` | str | the passing user (session-resolved, never a body field) |
| `league_id` | str | league the card belonged to |
| `trade_id` | str | the card's per-deck uuid4 prefix |
| `key_source` | str | `impression` \| `local` — whether the PK is a real `deck_impressions` id or the degraded surrogate. Stored explicitly rather than inferred from the key's prefix, which is the kind of implicit encoding that rots. Never rewritten by a later tap: the key a row was minted under is a fact about the row |
| `reason` | str | layer-1 code: `value` \| `fit` \| `other`. A layer-2-first write derives it from the detail's parent |
| `detail` | str | layer-2 code: `value_giving` \| `value_getting` \| `value_other` \| `fit_outlook` \| `fit_new_weakness` \| `fit_duplicate` \| `fit_other` \| `other_player_keep` \| `other_player_avoid` \| `other_picks_keep` \| `other_waiting` \| `other_text`. `other_picks_keep` ("Keeping my picks") and `other_waiting` ("Waiting on something") are written only by the pass-reason cadence chips and accepted only while `trade.pass_reason_cadence` is on ([scope](plans/offer-learnings/scope-pass-reason-cadence.md)); neither writes Elo. **NULL is a first-class answer** — the user stopped at layer 1, which is the signal that that tile's options are wrong or missing |
| `free_text` | text | the user's own words, ≤500 chars, trimmed. **Stored here and nowhere else** — never an analytics property (SPEC §3.4); `trade_pass_layer2` carries only the boolean `has_free_text` |
| `switched_from` | str | the prior layer-1 reason when the user moved to another tile, else NULL. Derived server-side from the stored row, never taken from the client. A stored `detail` is deliberately **kept** across a switch (a refinement, not a reset) |
| `elo_signal_at` | str | ISO UTC of the Elo write this pass produced, or NULL when the reason suppressed it (SPEC §4). Doubles as the once-only guard: the write is claimed with `UPDATE … WHERE elo_signal_at IS NULL`, so no retry or re-tap double-counts a pass into ranking math |
| `created_at` | str | ISO UTC — the tap that passed the card |
| `updated_at` | str | ISO UTC — the most recent tap |

Indexes: `ix_trade_pass_reasons_user_league` on `(user_id, league_id)`.

**This table's `detail` vocabulary now has a second consumer** (2026-08-21, flag `trade.breaker`): the counterparty breaker *predicts* an objection in exactly these layer-2 codes and stamps it into `deck_impressions.features_json.breaker` (above), so the calibration question — did the predicted objection match the reason actually filed? — is a join on `impression_id` and not a mapping table. Two rules follow from that and belong here: a code added to `PASS_REASON_LAYER2` gains a **producer** (who may emit it — user, breaker, or a future sibling), and the breaker's one extension code `roster_crunch` has **no filed-reason anchor**, so it can never be scored for precision against this table. `other_text` rows are unmatched by construction and are excluded from every per-class precision denominator.

**Player preference under "Neither" (SPEC §2a, D-080, 2026-08-19):** `other_player_keep` ("won't trade one of my players") and `other_player_avoid` ("don't want one of their players") joined the enum when the "Neither" tile — 47% of the first production burst, free text only — gained structured options. They are **two codes on purpose**: `keep` is a give-side keep-list signal and `avoid` a receive-side avoid-list signal, and those are different engine fixes. `detail` is a free-form `String` column, so this needed **no migration and no backfill** — the vocabulary lives in `database.PASS_REASON_LAYER2`. **Analysis caveat:** `other_text` did not change meaning but it did change *population* — before 2026-08-19 it was every "Neither" answer, after it is only the ones the two player codes did not absorb. Cohort any before/after `other_text` comparison on that date.

**Elo consequence (SPEC §4, model_config knob `pass_reason_elo_suppression`, default 1.0 = ON):** with the knob on, only `value_giving` keeps the pass's Elo write — it is the one answer that actually asserts "my side is worth more". `value_getting` would *invert* the signal; every `fit_*`, every `other*`, and every layer-1-only answer makes no valuation claim at all. Because layer-1-only always suppresses, a `value_giving` write lands at the **layer-2 tap**, not the tile tap. Knob at 0.0 ⇒ every reasoned pass writes Elo at the tile tap, exactly as today's ✕ does. Switching away from `value_giving` after the fact does **not** retract the signal (there is no negative-K correction path on this route) — it only cannot write a second one.

---

## `trade_proposals`

The durable record of a **confirmed provider send**. Scope block: `docs/plans/personal-market-policy/scope.md`. Written by `server._record_trade_proposal` from all three send routes (`/api/trades/propose`, `…/propose-mfl`, `…/propose-espn`) **after** the provider confirms success. Inert while `trade.valuation_telemetry` is off.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `proposal_event_id` | str, UNIQUE | Minted **before** the provider call. This is the idempotency key that survives the dangerous case: the provider succeeded, the response was lost, the client retried and the send went out twice. A key generated after success would be fresh on every retry. |
| `impression_id` | str, nullable | The originating card, when there was one. |
| `match_id` | int, nullable | The originating match, when there was one. |
| `user_id`, `league_id` | str | |
| `target_user_id` | str, nullable | |
| `provider` | str | `sleeper` / `espn` / `mfl` |
| `provider_transaction_id` | str, nullable | The second idempotency key, deduped in `save_trade_proposal` by select-then-insert rather than a partial unique index — most sends legitimately have none, so the constraint would have to be `UNIQUE … WHERE NOT NULL`, and `_migrate_db` cannot add indexes to existing tables, so it would exist on fresh databases and silently not in production. |
| `source` | str | `deck` / `match` / `calculator` / `shop` / `overhaul`. The propose body's validated `source` (`server._PROPOSE_SOURCES`; absent or unknown is `deck`); `shop` (#531) is sent only by the Shop tile's send. `overhaul` is stamped server-side by the team-overhaul send (`overhaul_api.py`), never from a body. |
| `give_asset_ids`, `receive_asset_ids` | JSON text | The **final** package actually sent. |
| `origin_trade_hash` | str, nullable | The originating impression's `trade_hash`. |
| `final_trade_hash` | str | Hash of the package that was sent. |
| `edited_from_source` | int | 0/1 — `origin_trade_hash != final_trade_hash`. |
| `valuation_json` | text, nullable | `trade_policy` schema v1 with `snapshot_stage: "proposal"`, **recalculated from the final package**, never copied from the impression. Carries `policy.policy_eligible`, `policy.origin_impression_id`, `policy.provider`, `policy.source`. |
| `proposed_at` | str | server UTC |

**Two moments, deliberately not conflated.** `deck_impressions.valuation_json` freezes what the engine believed at **suggestion** time. This table freezes what is true at **proposal** time — routinely different, because the user may have swapped an asset, dropped a piece, added a sweetener or rebuilt the trade in the calculator. Treating the first as the truth for the second mis-attributes every edited send.

**`policy_eligible` is telemetry, not a gate.** A user may deliberately send a trade the finder would never generate; that is recorded with its reason and **not blocked**. Blocking manual sends would be a separate product decision and this change does not make it.

Only a confirmed success writes here — an attempted or failed send is not a proposal. A successful send whose *snapshot* failed still writes the row (with NULL `valuation_json`) and increments `trade_policy.HEALTH["snapshot_failures"]`; losing the row would understate the one metric that matters most.

Indexes: `ix_trade_proposals_user_league` on `(user_id, league_id)`; `ix_trade_proposals_impression` on `impression_id`.

---

## `trade_offer_outcomes`

What happened at the provider to a trade the user **sent through the app** and, with the user's consent, to the other trade offers in their own Sleeper account. Scope blocks: `docs/plans/offer-learnings/scope-trade-outcomes.md` (WS2) and `docs/plans/offer-learnings/scope-sleeper-offer-read.md` (WS2b, flag `trade.sleeper_offer_import`: the private read writes `declined` / `withdrawn` / `lapsed` / `countered` and the counter columns, and imports rows with `source = 'sleeper_import'`). Flag `trade.outcome_tracking` (off ⇒ never written or read). One row per confirmed Sleeper send that returned a transaction id, written by `trade_outcomes.record_sent` from `server._sleeper_propose_core` (so the deck, match, calculator, shop and overhaul sends all land here), then moved by `trade_outcomes.reconcile_league` against [`sleeper_trades`](#sleeper_trades) at session init and in the daily-tick step `trade_outcomes`. Separate from [`trade_proposals`](#trade_proposals), which is written only under `trade.valuation_telemetry` and holds no roster ids.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str | ACCOUNT id of the sender (`sess["user_id"]`). Deleted and exported with the account (`accounts._ADDITIONAL_PRIVATE_TABLES`). |
| `league_id` | str | |
| `provider` | str | `sleeper` (ESPN and MFL sends are not tracked yet) |
| `provider_transaction_id` | str | Sleeper's transaction id. UNIQUE with `user_id` and `provider`: a repeated send of the same id is a no-op and never resets an observed status; two consenting managers of one league each hold their own row for the same offer. |
| `proposal_event_id` | str, nullable | Joins `trade_proposals` when that row exists. |
| `impression_id` | str, nullable | The originating card, validated by `server._owned_impression_id` (NULL unless `trade.valuation_telemetry` or the owner arm is on). |
| `my_roster_id`, `their_roster_id` | int | League-scoped roster ids of sender and counterparty. The counterparty is never stored as a person id. |
| `give_asset_ids`, `receive_asset_ids` | JSON text | The package as sent (players and FTF pick ids). |
| `sent_at` | str | server UTC |
| `status` | str | `sent` (still pending) · `accepted` (the transaction completed) · `completed_different_terms` (public reconcile only: the offer did not complete, but the same two rosters completed a different two-team trade after `sent_at` — an observed later trade, not a confirmed counter; not terminal) · with flag `trade.sleeper_offer_import` and the private read (`backend/sleeper_offer_read.py`): `declined` (Sleeper `rejected`, by the other side), `withdrawn` (`rejected`/`cancelled` with the rejecter on the creator's side), `lapsed` (`cancelled`, no rejecter), `countered` (declined or lapsed and the other side's `is_counter` offer is linked; see the counter columns). `accepted`, `declined`, `withdrawn` and `lapsed` are final; silence is never read as any of them. On imported rows the words describe the offer from its creator's side, and `direction` says who that was. |
| `status_at` | str, nullable | Sleeper's completion time (`sleeper_trades.traded_at`) of the trade behind `status`. |
| `resolved_transaction_id` | str, nullable | That trade's id (= `provider_transaction_id` when `accepted`). |
| `observed_terms_json` | text, nullable | `completed_different_terms` only: that trade from the sender's side — `{give_player_ids, receive_player_ids, give_picks, receive_picks, give_faab, receive_faab}`, picks as `{season, round, original_roster_id}`. |
| `checked_at` | str, nullable | Last reconcile or private read that saw the row. Without the private read, "not accepted by `checked_at`" is the only negative this table supports. |
| `source` | str, nullable | `app` (a send through the app; NULL on rows written before WS2b) · `sleeper_import` (WS2b, written only while the user's latest `offer_import_consents` row is a grant at the current terms version; deleted in the same transaction as a withdrawal). |
| `direction` | str, nullable | `sent` · `received`, from the user's side (`app` rows are `sent`). |
| `counter_transaction_id` | str, nullable | The other manager's `is_counter` transaction linked to this offer: same two rosters, created by the other side, `created` within [−60 s, +10 min] of this offer's `status_updated`; one counter answers one offer. |
| `counter_status` | str, nullable | That counter's state from the user's side: `pending` · `accepted` · `declined` (the user declined it) · `withdrawn` · `lapsed` · `countered` (the user countered back). |
| `counter_status_at` | str, nullable | Sleeper's `status_updated` of the counter. |
| `counter_terms_json` | text, nullable | The counter from the user's side: `{give_asset_ids, receive_asset_ids}` (players and this league's pick ids) plus `give_faab` / `receive_faab` / `unparsed_picks` when present. |
| `extras_json` | text, nullable | Imported rows: `{give_faab, receive_faab, unparsed_picks, unparsed_faab}` when any (FAAB is never an asset id; a pick in an unknown shape is counted, not guessed). |

Indexes: `uq_trade_offer_outcome_user_provider_tx` UNIQUE `(user_id, provider, provider_transaction_id)` (WS2's `(provider, provider_transaction_id)` constraint never shipped to production); `ix_trade_offer_outcomes_league_status` on `(league_id, status)`; `ix_trade_offer_outcomes_user` on `user_id`. A new table, so `metadata.create_all` creates it with its constraint on both dialects; the seven WS2b columns are also in `migration_cols` for a DB that created the table before them. Never stored from the private read: the token, `metadata`, `settings`, `player_map` (not requested) or any Sleeper user id.

---

## `offer_import_consents`

The user's permission to import their own Sleeper trade offers (WS2b, flag `trade.sleeper_offer_import`; scope block `docs/plans/offer-learnings/scope-sleeper-offer-read.md`). **Append-only**: one row per grant or withdrawal, never updated. The latest row decides: a `grant` at `sleeper_offer_read.TERMS_VERSION` is consent; a grant at an older version is not. Written only by `POST` / `DELETE /api/sleeper/offer-import` (verified sessions). A withdrawal and the deletion of every `trade_offer_outcomes` row of the user with `source = 'sleeper_import'` commit in one transaction (`database.withdraw_offer_import_consent`). Holds no token. Deleted and exported with the account (`accounts._ADDITIONAL_PRIVATE_TABLES`).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | append order |
| `user_id` | str | ACCOUNT id |
| `kind` | str | `grant` · `withdrawal` |
| `terms_version` | str | the Terms line the switch showed (`offer-import-draft-1` today) |
| `recorded_at` | str | server UTC |
| `via` | str, nullable | `settings` |

Index: `ix_offer_import_consents_user` on `(user_id, id)`. A new table; no `migration_cols` row.

---

## `revised_offer_cards`

The one card built for the user's own declined offer (offer-learnings WS8, flag `trade.next_move`; scope block `docs/plans/offer-learnings/scope-revised-offer-cards.md`). Written by `trade_revised_offers.build` from the deck worker the first time a deck looks at a source offer: a `trade_offer_outcomes` row of the user with `direction = 'sent'` and `status = 'declined'` (a revision) or `status = 'countered'` with `counter_status = 'declined'` (a middle ground). **Once only:** never rebuilt, so the offered price never climbs; a source whose terms equal any built card's terms is never revised again. Deleted and exported with the account (`accounts._ADDITIONAL_PRIVATE_TABLES`); a card whose source is an imported offer is deleted with it when the import consent is withdrawn.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | the card's `trade_id` is `revised_<id>` |
| `user_id` | str | ACCOUNT id of the sender |
| `league_id` | str | |
| `outcome_id` | int | `trade_offer_outcomes.id` of the source offer. UNIQUE with `user_id` |
| `kind` | str | `revision` · `middle_ground` |
| `status` | str | `active` (served until acted on) · `none` (the evaluator proved no card; never retried) · `retired` |
| `give_asset_ids`, `receive_asset_ids` | JSON text, nullable | the card's package from the user's side (NULL for `none`); re-proven by the evaluator on every deck build |
| `change_json` | text, nullable | `trade_next_move`'s change: `{kind: swap_in_give, asset_id, replaces}` or `{kind: middle_ground, gap_share, added_give, removed_give, added_receive, removed_receive}` |
| `step_fraction` | float, nullable | the other manager's net market gain over the original, as a share of the trade's market value |
| `version` | str | `trade_revised_offers.VERSION` (`revised-offer-1`) |
| `created_at` | str | server UTC |
| `retired_at`, `retired_reason` | str, nullable | `acted` (the user passed or liked it: the evaluator answered `previous_disposition`) · `unavailable` (it no longer passes, or the partner no longer holds the ask) |

Indexes: `uq_revised_offer_card_user_outcome` UNIQUE `(user_id, outcome_id)`; `ix_revised_offer_cards_user_league` on `(user_id, league_id)`. A new table; no `migration_cols` row.

---

## `founder_rule_notes`

A founder's comment or question on one yes/no rule of the trade engine (Founders' review, use case 2: the decline waterfall; design `docs/plans/founder-review/rule-waterfall-design.md` §5). **Append-only history:** every save adds a row; the newest row per `rule_key` is the current note, and an empty `body` clears it without losing earlier versions. Written and read only through `database.save_founder_rule_note`, `load_founder_rule_notes` and `load_founder_rule_note_history`; a `rule_key` that `backend/rule_catalog.py` does not list is rejected (`unknown_rule`), and so is a body over `FOUNDER_NOTE_MAX_CHARS` (2,000) after trimming (`too_long`). The accessors return the rule's key and name, the current text and an author marker (`you` for the reading founder, else `founder`); account ids never leave the server. Deleted and exported with the author's account (`accounts._ADDITIONAL_PRIVATE_TABLES`).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement; orders versions |
| `rule_key` | str, not null | `rule_catalog.RULES[].key` (the engine's own reason string where one exists) |
| `user_id` | str, not null | ACCOUNT id of the founder who wrote this version |
| `body` | text, not null | free text, trimmed, at most 2,000 characters; `""` clears the note |
| `created_at` | str, not null | ISO UTC time this version was saved (the current note's `updated_at`; the first version's is its `created_at`) |

Index: `ix_founder_rule_notes_rule` on `(rule_key, id)`. A new table, created by `metadata.create_all` on fresh and existing databases; no `migration_cols` row.

---

## `founder_pages`

An operator review document for Founders' review "Review pages" ([design](plans/founder-review/pages-design.md)): a self-contained HTML page whose comment boxes are `textarea[data-k]`. Uploaded at runtime through `PUT /api/admin/founder-pages/<slug>` (X-Cron-Secret) and stored only here: the repo is public, so page content is never committed. One row per slug; a re-upload replaces `title`, `html`, `bytes` and `updated_at`. Written through `database.save_founder_page` after `founder_pages.parse_upload`; deleted by `delete_founder_page` (with its notes). Names no person.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `slug` | str, not null, unique | `[a-z0-9-]{1,64}` |
| `title` | str, not null | at most 200 characters; defaults to the slug |
| `html` | text, not null | the whole document, UTF-8, at most 8 MiB |
| `bytes` | int, not null | UTF-8 size of `html` |
| `created_at` | str, not null | ISO UTC, first upload |
| `updated_at` | str, not null | ISO UTC, latest upload |

A new table, created by `metadata.create_all` on fresh and existing databases; no `migration_cols` row.

---

## `founder_page_notes`

A founder's comment in one box of one review page. One row per (page, box, account) holding the box's current text; an empty or whitespace-only save deletes the row (no history). Written through `database.save_founder_page_notes` after `founder_pages.parse_notes`; a founder reads only their own (`load_founder_page_notes`); the operator read (`load_founder_page_notes_for_operator`, `GET /api/admin/founder-pages/<slug>/notes`) returns key, label, body and time, never the account id. Deleted with the page, and deleted and exported with the author's account (`accounts._ADDITIONAL_PRIVATE_TABLES`).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `page_slug` | str, not null | `founder_pages.slug` |
| `box_key` | str, not null | the box's `data-k`, free text, 1–128 characters |
| `label` | str, not null | the box's `data-label`, at most 300 characters (may be "") |
| `body` | text, not null | at most 10,000 characters, never blank |
| `user_id` | str, not null | ACCOUNT id of the founder who wrote it |
| `updated_at` | str, not null | ISO UTC, latest save |

Unique: `uq_founder_page_notes_box` on `(page_slug, box_key, user_id)`. A new table, created by `metadata.create_all`; no `migration_cols` row.

---

## `trade_policy_shadow`

Candidates the **treatment policy rejected**, plus liked mirrors that were never eligible to serve. Written by `server._evaluate_deck_policy` and `_mirror_skip_rows`; capped per deck job by `model_config.policy_shadow_log_cap` (default 40).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `deck_job_id`, `user_id`, `league_id` | str | |
| `trade_hash`, `trade_concept_id` | str, nullable | |
| `model_arm` | str, nullable | The generator that produced the rejected candidate — this is why arm and policy are kept orthogonal. |
| `policy_variant` | str | |
| `eligible` | int | Did the card pass the policy **gate**? `0` for a floor or mutual-gain rejection and for every mirror-skip row; **`1` for a card that passed the gate but lost its slot to deck composition** (`reason` = `deck_quota` / `core_share_shortfall`). Those two states are genuinely different — one is "the policy said no", the other is "the policy said yes and the deck was full" — and collapsing them would make the quota look like a quality filter. |
| `reason` | str | `below_absolute_floor` / `below_effective_floor` / `no_two_sided_gain` / `empty_package` / `deck_quota` / `core_share_shortfall` / `roster_changed` / `already_resolved` / `market_drift` / `expired` |
| `market_ratio`, `policy_floor`, `effective_floor` | float | |
| `personal_opportunity`, `trade_confidence` | float, nullable | |
| `lane` | str | |
| `created_at` | str | |

**Why this table exists.** Without it the treatment's discarded candidates vanish from the denominator: every card it served passed its own gate, because the ones it killed were never written down. The policy would look artificially precise no matter how much supply it destroyed.

**The mirror-skip rows are the other half.** A liked mirror that is no longer actionable (the counterparty no longer rosters what they offered), or that the viewer already decided, produces no impression and no outcome — so before this table every funnel query read the missing second like as a **rejection by the counterparty**. It is not one; they were never shown the card. `roster_changed` / `already_resolved` make "never eligible" and "passed" distinguishable states.

---
## `deck_candidate_sets`

**suggestion.telemetry** counterfactual layer (`docs/plans/matchmaking-engine/telemetry-scope.md`, D-scope-6) — one row per completed generation job **while the flag is on**: the full action set the serving policy chose from at ordering time — the post-gate pre-withhold deck (served + ghost cards) plus the untrimmed F7 exploration over-generation pool. Written by `server._log_deck_signal_impressions` (→ `save_deck_candidate_set`); soft-referenced from `deck_impressions.candidate_set_id` (no FK, house style). This is the "way to reconstruct the candidate set" the OPE literature requires — impossible to backfill, hence logged from day one.

| Column | Type | Notes |
|---|---|---|
| `candidate_set_id` | str PK | uuid4 hex |
| `deck_job_id` | str | generation job id (`_trade_jobs`) |
| `user_id` | str | user the deck was generated for |
| `league_id` | str | |
| `size` | int | member count (= `deck_impressions.candidate_set_size`) |
| `set_hash` | str | sha256[:16] over the sorted member `trade_hash`es — cheap same-set comparator across jobs |
| `candidates_json` | JSON text, not null | `[{trade_hash, partner, give, receive, base_score, in_deck}]` — `in_deck` false only for exploration-pool members that were generated but trimmed before serving. **`''` on a packed row** (below); never parse it |
| `created_at` | str | ISO UTC |
| `candidates_packed` | binary (BLOB / BYTEA), nullable | Candidate-set packing (eng-evidence-contract §9; flag `trade.packed_evidence`): `evidence_pack.pack_candidates`' bytes, stored verbatim, written for a packed-evidence deck's set at its first delivery. **`candidates_packed IS NOT NULL` is authoritative:** readers decode it (`unpack_candidates`) and use `candidates_json` only when it is NULL (legacy rows, or a set `pack_candidates` refused, kept as JSON). A pack that can't be read is a corrupt row, never an empty set. Account export keeps row metadata and omits both candidate payload columns |
| `cand_pack_version` | int, nullable | `CAND_PACK_VERSION` of the pack (1) |

Indexes: `ix_deck_candidate_sets_user_league` on `(user_id, league_id)`.

---

## `trade_page_store`

**P1 first-page store** (flag `trade.first_page_store`, default **false**; [scope](plans/trade-time-to-suggestion/scope-eng-200ms.md) §2, §6.2, §7 on `plan/trades-200ms-eng-scope`). One row per `(user_id, league_id, scoring_format, request_scope)`: the first `trade_pages_stored` × `trade_page_size` cards (90 at the defaults) of the latest **complete organic** trade job, in final served order, so `POST /api/trades/generate` with `page: 1` can serve page 1 in one round trip from a DB read, also after a restart. Written by `server._store_trade_page` once `_run_trade_job` returns (worker thread, inside the job's user-data lease) and read by `server._serve_trade_page` / `_trade_page_status_view`, **only while the store is on** (the flag, AND `trade.packed_evidence` (#370's), AND the `model_config` kill knob `first_page_store_enabled`): off ⇒ the table is never queried. Every page serve goes through S0's serve rules (`server._roster_serve_rules`), like the job views. Never written from an errored, timed-out, revoked, superseded, safety-ceiling-hit, pinned, opponent-scoped, intent, replenishment, prepared-inventory or demo-league job, nor from one with a missing fingerprint stamp. Upserted (`database.save_trade_page`, `ON CONFLICT … DO UPDATE … WHERE built_at <= excluded.built_at`, both dialects), so a row is replaced only by a build at least as new, and concurrent writers leave one row. Private user data: deleted and exported by `user_id` via `accounts._ADDITIONAL_PRIVATE_TABLES`; the export keeps metadata and omits both page/evidence blobs. Evicted by `server._evict_trade_page_store` (the cleanup loop, store on only): rows unused for `trade_page_store_evict_days`, then least recently used rows while `SUM(stored_bytes)` exceeds `trade_page_store_max_bytes`. Size report: `scripts/report_trade_page_store_size.py` (read only).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `user_id` | str, not null | the viewer's account id (deletion/export key) |
| `league_id` | str, not null | |
| `scoring_format` | str, not null | `1qb_ppr` \| `sf_tep` |
| `request_scope` | str, not null | `organic:f=<fairness, 2 decimals>`, e.g. `organic:f=0.50`. Only the organic default search is stored |
| `roster_fp` | str, not null | `rfp1:` roster fingerprint stamped at the job's kickoff (S0, `roster_snapshot`) |
| `values_snapshot_id` | str, not null | `vsn1:` values snapshot id stamped at kickoff (S0) |
| `engine_version` | str, not null | `<engine>+policy:<12 hex>+code:<12 hex>+pipeline:<N>`: `v1`/`v2`/`v3` (as `trades_generated` names it) or `value_core:<value_core.types.ENGINE_VERSION>`; sha256[:12] of the job's safety-policy signature and presentation mode (what `_trade_job_is_fresh` also requires); `server._trade_engine_code_hash()`, sha256[:12] over the bytes of the modules that decide a deck's cards or their order (`server._ENGINE_CODE_MODULES`: `trade_service`, `trade_optimizer`, `trade_gen_*`, `value_core/*`, `trade_first_page` and `trade_fast_deck` (ADR-028's fast deck), `power_rankings`, `outlook/league_state` (value core's standings), `ranking_service`, `pick_values`, `pick_slots`, `tier_config.json` (ruling 25), `trade_policy`, `trade_significance`, `trade_mutual_benefit`, `trade_roster`, `trade_roster_adapter`, `trade_outlook_utility`, `negmem`, `trade_breaker`, `deck_quality`, `bakeoff_runner`, `bakeoff_profiles`, `taste_service`, `value_model`, `suggestion_telemetry`, `trade_bilateral_presentment`, `trade_input_evidence`, `small_trade_presentment`, `trade_narrative`; computed once per process; `server.py` is deliberately excluded, and so are the rest of `outlook/` (the Outlook feature, not on the standings path)); and `server.DECK_PIPELINE_VERSION` (MOD-M1's re-run trigger). `server.py`'s own deck layers (`_run_trade_job`, `_run_value_core_job` and the layer helpers in `server.DECK_PIPELINE_FUNCTIONS`) are not hashed, so a change to them needs a manual `DECK_PIPELINE_VERSION` bump; `test_deck_pipeline_digest` pins their digest, with the constants they read (`server.DECK_PIPELINE_CONSTANTS`), as `server.DECK_PIPELINE_PINS[DECK_PIPELINE_VERSION]` (append-only, version → digest: the test holds a frozen copy of every row, so a version can't be re-pinned in place), and its closure test makes every helper they reference classified (listed, or in `DECK_PIPELINE_IGNORED`), so CI enforces it. A different value at serve time means today's path, so an engine code change or a pipeline bump never serves an older page across a deploy |
| `config_signature` | str, not null | the job's `request_signature` (preferences + `model_config` + flags) |
| `experiment_digest` | str, not null | sha256[:16] over the user's assignment in each deck-affecting experiment (`server._DECK_EXPERIMENT_LAYERS`, today `trade.aggression`): its layer, version, variant and `model_overlay`, as `experiments.variant_overlay` reports it, or `"fallback"` when the user isn't enrolled (trade_service's deterministic MD5 bucket). Read once at job start, on the job's worker thread before the engine runs, and stamped on the job; the store writes the job's value (a job whose read failed stores no page), so a variant that moves mid-build never lands on the page; at serve a different digest falls through to the job path, logged `blocked (experiment variant moved)`. Memoized in process per user on the experiments cache generation (refreshed at most every 60 s) and the `experiments.engine` flag, capped at 10,000 users, so a serve inside a generation does no DB work |
| `deck_job_id` | str, not null | the building job; served as `job_id`, and the key `/api/trades/status?cursor=` pages by |
| `built_at` | str, not null | ISO UTC, microseconds: the job's admission (when its inputs were read). The supersede guard compares it. A stale mark advances it to the input change's time, so no deck admitted before the change can overwrite the mark |
| `expires_at` | str, not null | ISO UTC: the earliest `expires_at` among the stored cards. Past it, the page is not served |
| `last_served_at` | str, nullable | ISO UTC of the last `/generate` page serve; kept across rebuilds. Eviction reads `COALESCE(last_served_at, built_at)` |
| `card_count` | int, not null | cards stored (≤ 90 at the defaults); served as `total_ready` |
| `pages_blob` | binary (BLOB / BYTEA), not null | zlib-compressed JSON `{"v": 1, "opponents_total", "cards": [...]}`; `cards` are the job's raw public card dicts, before the serve-time disposition projection and I-1 filter (`database.CompressedJSON`) |
| `evidence_blob` | binary (BLOB / BYTEA), nullable | ADR-025 stage 1: zlib-compressed JSON (`database.CompressedJSON`; omitted from account export) `{"v": 1, "deck_job_id", "pages_bytes", "rows", "ghosts", "diagnostics", "candidate_set", "trade_impressions", "bakeoff_run", "generated", "served_at", "truncated"}`: a **deferred** deck's build-time evidence not yet written — the frozen full rows of its stored cards, its narrow ghost rows (every rank), the `deck_diagnostic_snapshots` those rows reference, its `deck_candidate_sets` row, its held build-time writes (the stored cards' `trade_impressions` fields, the slim `bakeoff_runs` row, S5, and the `trades_generated` props), and `truncated` (the job held cards past the stored ones, S1b: a lost-job first delivery then writes a partial run). A holding area (S6): never read by eval or analytics. Written by `_store_trade_page`; read only by the evidence writer (`load_trade_page_for_job(..., evidence=True)`), once the deck's job has left the process (restart, or the 4 h job eviction); the serve reads leave it out, so a poll decodes only its pages; rewritten without each snapshot once its row is written (the budget rule, `database.save_trade_page_evidence`), so NULL once everything is written (at the first delivery, in stage 1). NULL for a live-mode deck. The rest of the deck past the stored cards is held only in the job (in process): freed once written, and dropped (the job revoked, so only its stored pages serve, through this blob) when the deck is still undelivered `_PREGEN_TTL_SECONDS` (30 min) after its run ended |
| `stored_bytes` | int, not null | `len(pages_blob) + len(evidence_blob or b"")` |
| `state` | str, not null | `ready` (written by a complete job) or `stale`: every `server._invalidate_trade_jobs` call (rankings, preferences, dispositions) marks the user's rows, or a league-scoped change's whole league, and a board publish (`_publish_member_rankings_for_trade_refresh`) marks the league; one bounded UPDATE (`database.mark_trade_pages_stale`), run with `_trade_jobs_lock` released. A roster move needs no mark: the serve compares `roster_fp`. A stale row serves its checked cards and kicks a rebuild (`freshness_state: "updating"` while that rebuild runs, never for ESPN/MFL/Fleaflicker); the rebuild writes `ready` |

Constraints and indexes: unique `uq_trade_page_store_scope` on `(user_id, league_id, scoring_format, request_scope)`; `ix_trade_page_store_last_served` on `last_served_at`; `ix_trade_page_store_league` on `league_id` (league-scoped stale marks). Measured (2026-10-20, a 2,354-card deck, 90 cards stored): about 109–122 KB raw JSON, **2.9 KiB** compressed for the replicated golden card and **29.2 KiB** for fully random card contents, against the §7 budget of about 0.2 MB per pair.

---

## `trade_deck_lineage`

**P2 deck lineage** (flag `trade.first_page_store`, written and read only while the store is on). One row per organic deck (a job with an organic page scope, the decks that may write a [`trade_page_store`](#trade_page_store) row): the deck's id and the scope it is built under. Inserted by the deck's job worker when it starts, before the engine runs (`server._record_trade_deck_lineage` → `database.record_trade_deck_lineage`): off the request path, best-effort in its own transaction (a failure is logged and never fails the job or touches a page write), insert-or-ignore (`ON CONFLICT (user_id, deck_job_id) DO NOTHING`, both dialects). So a deck still running when a deploy restarts the worker has one too. A lineage row proves a deck organic. Read by `server._trade_deck_status` for `GET /api/trades/status?deck=D` when D's job is gone from this process and no page row is D's own (a deploy restarts the one worker: D never stored a row, or the scope's row was since rebuilt by a newer deck). The row names D's scope, so D is rebased onto that scope's current deck instead of a 404. A deck with no lineage row (non-organic, or older than the purge) stays the legacy 404. The read is one unique-index lookup of the requester's own `(user_id, deck_job_id)`. Purged after 24 h by `server._evict_trade_page_store` (the cleanup loop, store on only), in bounded batches. Private user data: deleted and exported by `user_id` via `accounts._ADDITIONAL_PRIVATE_TABLES`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `user_id` | str, not null | the deck's owner (deletion/export key); a lookup reads only the requester's rows |
| `deck_job_id` | str, not null | the deck (the job that built the page row) |
| `league_id` | str, not null | |
| `scoring_format` | str, not null | `1qb_ppr` \| `sf_tep` |
| `request_scope` | str, not null | `organic:f=<fairness, 2 decimals>`, as `trade_page_store.request_scope` |
| `recorded_at` | str, not null | ISO UTC, microseconds (`page_store_iso`): the deck's first page write. The 24 h purge compares it |

Constraints and indexes: unique `uq_trade_deck_lineage_deck` on `(user_id, deck_job_id)`; `ix_trade_deck_lineage_recorded` on `recorded_at` (the purge).

## `deck_card_withdrawals`

**C-b withdrawals** (models-lead R2.4 addendum §2, head-eng's schema grant; flag-on path only: a deferred deck of `trade.first_page_store`, or a live-mode page-scoped one, #417 cross-check P2-1). One row per card S0's I-1 filter withdrew, or the disposition projection cut (`disposition_cut`, models-lead B4; it happens at `trade_i1_mode` 1 too), from such a deck at a serve: the serve hooks (`server._trade_job_public_view`, `_trade_page_view`) see which cards the rules dropped, and each is recorded off the request thread inside the deck's user-data lease, **in the same transaction as that serve's delivery evidence** (#417 cross-check P3-5): the pack insert or the header CAS of a packed deck, the rows of a stage-1 or partial run, the `delivered_at` stamp of a live-mode deck. A failed transaction records neither, and the withdrawal waits for the next delivery; a serve that withdrew a card and delivered nothing new writes it alone. **Append-only, the first withdrawal wins** (`database._insert_withdrawals` on the caller's connection, `record_deck_withdrawals` alone, `ON CONFLICT (deck_job_id, card_index) DO NOTHING`, both dialects). **The sticky drop:** a withdrawn card is never served again in that deck, whatever its roster says later. While the deck's job is in the process the serves read its `_DeckEvidence.sticky`; after it has left (a restart, the job eviction), the store serve reads this table once per deck per process (`database.load_deck_withdrawals`, cached; a failed read serves on S0's rules alone). **Eval** (eval v5): a never-delivered withdrawal (`served_before = 0`, "W0") is removed from the deck (not scored, not in exposure, not ranked; positions are the displayed ones); a card withdrawn after it was delivered keeps its position and outcomes. A W0 card never has a row with a `delivered_at` (the sticky drop makes that impossible); an undelivered `first30` row of a later-withdrawn card can exist, and the reader removes it too. Never written on the flag-off path or for a live-mode deck without a page scope. New and empty: `create_all` makes it, with no boot DDL. Private user data: deleted and exported by `user_id` via `accounts._ADDITIONAL_PRIVATE_TABLES`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `deck_job_id` | str, not null | the deck |
| `card_index` | int, not null | the card's **build** index (the index in its contract `impression_id`; a live-mode deck's, from its row) |
| `user_id` | str, not null | the deck's owner (deletion/export key) |
| `league_id` | str, not null | |
| `reason` | str, not null | `i1_dropped` (S0's I-1: a give asset the viewer no longer holds, or a receive asset its partner no longer holds) or `partner_deleted` (models-lead J4: the card's partner deleted their account, its target is the deletion scrub's redaction token, and the serve rules drop it in every I-1 mode) or `disposition_cut` (models-lead B4: the serve's disposition projection, `server._project_trade_dispositions`, cut it because the user already acted on it elsewhere). Eval removes them all the same way and counts them by reason. Only G10's mode-1 rule reads one (`i1_dropped`) |
| `first_withdrawn_at` | str, not null | ISO UTC of the withdrawing serve |
| `served_before` | int, not null | exactly 1 when an earlier response had delivered the card (in process: its id was in the deck's delivered set at the withdrawing serve; after a restart: its row has a `delivered_at`, or its `card_index` is at or below its pack's last delivery boundary, read fresh; a live-mode deck: its row's `delivered_at` before this serve's stamp, in the same transaction), else exactly 0 |
| `impression_id` | str, nullable | `contract.card_impression_id(deck_job_id, card_index)`; a live-mode deck's row id (uuid4) |

Constraints and indexes: unique `uq_deck_card_withdrawals_card` on `(deck_job_id, card_index)`; `ix_deck_card_withdrawals_user` on `user_id` (deletion).

## `deck_evidence_packs`

**ADR-025 stage 2, packed deck evidence** (models-lead R2.6 S8; flag `trade.packed_evidence`, which `trade.first_page_store` requires). The row contract is `docs/plans/trade-time-to-suggestion/eng-evidence-contract.md` §6; the codec is `backend/eval/evidence_pack.py` (`PACK_VERSION` 1, frozen); eval reads it through `backend/eval/data.load_decks`. **One row per served packed-evidence deck, written at its first delivery** (models-eng's ruling (a), 2026-10-26), off the request thread (`server._deck_pack_first_write`, insert-or-ignore; when another instance wrote it first, the ignored writer adopts the stored pack, whose cards stand, and merges its deliveries and withdrawals in through the header CAS): `cards_blob` packs **every built card but ghosts**, fixed at build (a never-delivered withdrawal included: eval removes it through `deck_card_withdrawals`), so `card_count` is the build size N and `card_index` 0..N−1 are all present. Its rows hold only the first 30 (C4), the ghosts (C5), the viewed cards and, on a C8 archive deck, every card; a full row wins over its packed card in eval. **Later updates are header-only** (`database.update_deck_evidence_pack_header`, which never SETs `cards_blob`, so Postgres keeps the TOASTed blob): each later delivery (a new page boundary), each counted upgrade miss and the retirement rewrite `header_json` and `checksum`, **compare-and-swap on the stored checksum** (`server._deck_pack_commit`), so a deploy overlap of two instances loses nothing: on a miss the writer re-reads, merges (deliveries: the union, deduplicated by index with each index's earliest `delivered_at`; `retired` stays true once true, the earliest `retired_at`; `upgrade_misses`: the stored count plus its own since its last read) and retries, at most 5 times, then logs an error. The v1 checksum (one sha256 over `{"cards":…,"header":…}`, sorted keys, compact separators) is unchanged; its prefix through `"header":` is fixed at build, so the writer keeps that hash state (`server._PackState`) and adds the new header. `header_json` measured 4.8–10.7 KB at the first delivery (60 to 2,354 cards, the writer decks), plus about 41 B per later page. A pack that can't be packed exactly (`pack_run` refuses) is logged and not written; eval then reads the deck as a lost pack. A partial run (an error, timeout, supersession, S1b's truncated lost job) gets no pack: its rows are `partial_run`. Private user data: deleted and exported by `user_id` via `accounts._ADDITIONAL_PRIVATE_TABLES`; the export keeps metadata and omits both `header_json` and `cards_blob`. New and empty: `create_all` makes it, with no boot DDL.

| Column | Type | Notes |
|---|---|---|
| `run_id` | str PK | the deck's `deck_job_id` |
| `user_id` | str, not null | the deck's owner (deletion/export key) |
| `league_id` | str, not null | |
| `served_at` | str, not null | ISO UTC: the deck's **first delivery**, equal to its rows' `served_at` |
| `pack_version` | int, not null | `PackedRun.pack_version`, verbatim |
| `header_json` | text, not null | verbatim; its `run` metadata: `values_snapshot_id`, `config_ref` (the job's request signature), `scoring_format` and `page_scope` (a page-scoped deck's page-store key, with its league on every card; omitted for a deck with no page scope), **`filter_inputs`** (models-lead addendum D2: the quality filter's inputs, frozen per run for #453's B-DK-4/5/6 audit; audit provenance, never a scorer input. `{v: 1, filter_ran}` and, when it ran, `viewer_team`, `lineup_slots` (as `_league_lineup_slots` returned it: null, a list, or an empty list), `market` (`{asset_id: elo_to_value(seed) or null}`), `position` (`{asset_id: position or null}`) for every asset on the cards the filter returned and in the holdings, `qb_te` (`{team_id: [asset_id, …]}`, the viewer's and each counterparty's QB and TE holdings, keyed as the filter keyed them), `protected` (the trade_hashes `is_protected` exempted) and `repeat_head` (models-eng #503, pipeline v6: when the repeat cap ran short, keeping fewer than 30 cards ahead of the ones it deferred, the trade_hashes of the cards it kept, in order, so every other card is one it deferred; null when its head is full). A `market` value is a float, or null when the asset is unseeded or its value isn't a finite number. A bool is the 1.0 or 0.0 the filter compared. A non-finite value is a data bug, and its null alone would read differently from what the filter did (a NaN first on a card drops the filter's filler bar to the 450 floor, while a skipped null leaves the real max), so such assets are listed in **`market_coerced`** (sorted ids; absent when none; #503 QA P2), and the audit reads a card holding one as not auditable for breakup and filler (the filter's NaN behavior is order-dependent), never as an unseeded asset. B-DK-6 reads NaN and null alike, so it stays audited. An asset absent from `market` is one the filter never saw. `filter_ran` true with no `market`: the record itself failed, so the deck is not auditable. Built only for a deck with deferred evidence (pipeline v6). Absent on a deck built before it, and on a run whose job was revoked or timed out before the record was set (#492 QA P3-5). About 8 KB for a 120-card, 12-team deck, and the header is rewritten with it on every header update), `built_at` (the build time), **`deliveries`** (`[[last_card_index, delivered_at], …]`, one per page first sent, `last_card_index` strictly increasing **in build-index space**, R4.2 U1; a page that finishes out of order, two pages delivered at once, keeps its own entry below the last, so the times needn't rise with the index (a viewed row's `delivered_at` is its first entry at or past it; eval's last delivered index as of a time is the same either way). A card first sent inside a stretch delivered earlier adds no entry), **`display_moves`** (models-lead addendum D3: `{"<card_index>": anchor_card_index}`, string keys, the cards a serve displayed out of build order when it re-applied the repeat cap after serve-time withdrawals, each right after its anchor's card in the same response; the anchor is a card that response sent first, so it is above its card, in the same delivery and never itself moved; a card's first delivery wins, the CAS merge keeping the stored entry; absent when no serve moved a card. eval's loader places a moved card behind its anchor (models-eng's #501)), `page_store` (1 for a deck admitted with a page-store scope), `retired` / `retired_at` (set by the cleanup loop once the deck can't be delivered again from its job: superseded for its key, revoked, 24 h past its first delivery, or about to be evicted; a delivery after it still appends), `upgrade_misses` (an object, every key always present: `{"restart_split": n, "evicted_split": n, "other": n}`, upgrade misses by cause, below), `upgrade_miss_cards` (`{"<card_index>": cause}`, string keys, the same causes: each card whose upgrade missed, once; `upgrade_misses` is always its tally; absent reads as `{}`), `upgrade_miss_row_gone` (`{"<card_index>": n}`, string keys, n the pack's recorded `stored_count`: each stored-path miss whose deck's page row was gone, replaced by a newer deck's or evicted, while n was above the card; written with the card's new map entry, whatever option A's setting; every key is an `upgrade_miss_cards` key; absent reads as `{}`; split by `upgrade_miss_row_gone_why`), `upgrade_miss_row_gone_why` (`{"<card_index>": "replaced" | "no_row"}`: the key's current page row holds another deck, or the key has none, read once at the miss; written only with its row-gone entry, so every key is an `upgrade_miss_row_gone` key; none for a pack without `scoring_format` and `page_scope`, or when the read fails; absent reads as `{}`), `stored_count` (the deck's stored-page card count: written at the first write when the page store came first, the stored path's first write included (the row's count), else added by the store when it lands after (only when missing); never rewritten once recorded (models-lead addendum C (d3): the store miss, the late store and the CAS merge only fill it); 0 when the store wrote no row (it raised, the supersede guard refused it, the deck wasn't page-eligible or was revoked, or the kill knob turned the store off); the miss classifier's fallback, and absent only when the process died between the pack's first write and its store, which reads 0) |
| `cards_blob` | binary (BLOB / BYTEA), not null | verbatim; never rewritten |
| `checksum` | str(64), not null | verbatim; rewritten with the header |
| `card_count` | int, not null | N, the build size (ghosts excluded) |
| `created_at` | str, not null | ISO UTC of the insert |

Indexes: `ix_deck_evidence_packs_served` on `served_at`; `ix_deck_evidence_packs_user_league` on `(user_id, league_id)`.

**Full row on view (R4.2's revised C3, U3/U4).** A packed card's **first outcome of any kind** (the outcome routes' `_load_deck_impression_awaiting`, with the acting user its owner) writes its full row, tier `viewed`, `delivered_at` its page's delivery, from its build-time snapshot: the deck's job while it is in the process (held until the job is evicted), else the page store's `evidence_blob` (the stored cards, kept there while packed). A pending delivery update lands first; **an upgrade never writes a delivery**: an outcome past the recorded deliveries means their update was lost or hasn't landed, which is logged (`[evidence] upgrade past last_delivered`) and left for eval to exclude (`incomplete_deck`), never hidden. Past them is the **miss**: the row is built from the packed card (its logged and attribution columns, and as its features every other packed key, so eval reads it exactly as the packed card; no assets, no valuation), so the outcome still joins, and the pack's `upgrade_misses` counts it **by cause**, once per card (models-lead U4-R2; U4-R1 as addendum C (c4) words it: "A display past snapshot retention is impossible, with two named exceptions, both for a card at or past the deck's effective stored count (its current page-row count, else 0): `restart_split`, when this process never held the deck's job, and `evicted_split`, when this process evicted it. Each is counted per run, its outcome joins the packed card by `impression_id`, and it scores normally in eval. Any other miss is a defect (`other`, must be 0)."): the card goes into `upgrade_miss_cards` with its cause in the same header commit, and a card already there (a retry, here or after a deploy or an eviction reloaded the header) is never counted again; its first cause stands. Concurrent writers' maps merge as the union (the stored cause wins a conflict) and the counts are re-tallied, so two instances that missed the same card count it once. The first named case is `restart_split`: a card at or past the deck's effective stored count (below it, any miss is `other`; its stored count as the page store holds it now: the job's or the deck's current page row's, 0 with no row under option A; with option A off, `server._deck_stored_count` would fall back to the pack's `stored_count`, which is 0 for a deck whose store wrote no row; with no count recorded anywhere, a deck whose process died between its pack's first write and its store, it reads 0, logged as `stored_from=fallback`, with a warning on a page-scoped deck), with a recorded delivery in the pack (one whose update was lost is `other`), whose deck this process never built (`server._deck_held`): another process did, so a restart, a deploy overlap or a re-fork lost its snapshot. `evicted_split` is the same card when this process evicted the deck's job (`server._deck_evicted_at`, the cleanup loop, 4 h), named per addendum C (`server._EVICTED_SPLIT_NAMED`, True; off, it would count as `other`). Both ledgers keep an entry at least the 24 h display cap (OrderedDicts trimmed by age in O(1) per entry; a 131,072-entry memory guard warns, at most once a minute, if it trims a younger one), and an eviction drops the deck's held entry, so a view after its eviction record ages out reads `restart_split`. Anything else is `other`, a defect: it must be 0, and each is logged at error level. Every miss logs `[evidence] upgrade miss cause=… stored_from=…` (the count's source: `job`, `row`, `pack`, `no_row` or `fallback`), the cause being the one the header commit kept (with `local_cause=…` at WARNING when a concurrent writer's stored cause won the merge). A pre-built deck F5 dropped undelivered is recorded as evicted here (models-lead addendum D1), so a miss on it past its effective stored count reads `evicted_split`; a separate ERROR line, `[evidence] f5_past_stored …`, flags one at or past the pack-recorded stored count (it should be impossible: a delivery-recording gap). A stored-path miss whose deck's page row is gone (a newer deck's store replaced it, or eviction deleted it) while the pack's recorded count is above the card is also recorded in `upgrade_miss_row_gone`, with that count, in the same commit as its new map entry (taken back with it; the merge unions it, the stored entry winning). Option A, `server._STORED_COUNT_FROM_ROW_NOW` (True per addendum C; a one-line switch), counts such a card against the row now, 0 with no row, so it reads `restart_split` after a restart (`evicted_split` after this process's eviction) instead of `other`. A deck still held in the process upgrades from its job's snapshot whatever its row did. A never-delivered withdrawal is never upgraded. An archive deck's row is raised `archive` → `viewed` at its first view. Pending pack updates are joined at process exit (`server._deck_evidence_drain`, atexit: gunicorn exits its worker normally on SIGTERM).

---

## `suggestion_trade_links`

**suggestion.telemetry** executed-trade tagging — one row per captured `sleeper_trades` transaction examined by the matcher (`suggestion_telemetry.match_league_trades`, hooked after every `sync_league_trades` pass in `session_init`'s background daemon; idempotent on `transaction_id`, so every sync retries any leftovers). Similarity rule (D-scope-5, glossary "Suggestion-trade match"): same unordered manager pair, `served_at ≤ traded_at ≤ served_at + suggestion_match_lookback_days`, direction-aligned asset tokens (players by id; owned picks → `pick:{season}:r{round}:{orig_roster}`; generic picks relax to round-only pairing); **exact** = both sides fully pair, **partial** = overlap ≥ `suggestion_match_min_overlap` with ≥1 match per side; best candidate = exact > overlap > recency. Only telemetry-era impressions (non-NULL `assets_json`) are matchable. Multi-team / unresolvable trades keep a row with `match_type` NULL so the ratio denominator stays honest. Rows can also be written by the operator-run retro backfill (`scripts/backfill_suggestion_links.py`, 2026-08-16): it covers pre-telemetry trades only (the live matcher owns the telemetry era) and marks its matches `retro_exact` — exact serve-time trade_hash identity, the only semantics possible without historical `assets_json`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `transaction_id` | str UNIQUE | `sleeper_trades.transaction_id` |
| `league_id` | str | |
| `was_recommended` | int | 1 iff a **shown** (non-ghost) suggestion matched: from the packed-evidence flip, "shown" is viewed-or-first-30 (`database._evidence_shown`, #424: NULL tier OR `first30` OR a first outcome by `impression_id`); before it, rendered. **The endorsement ratio has a series break at the flip** — per-league ratio `SUM(was_recommended)/COUNT(*)` is the always-on endorsement dashboard (`GET /api/admin/suggestion-telemetry/ratio`) |
| `matched_impression_id` | str | best non-ghost match (soft ref → `deck_impressions`) |
| `match_type` | str | `exact` \| `partial` \| `retro_exact` (backfill) \| NULL |
| `overlap_score` | float | matched-token share of the larger asset set (1.0 on exact/retro_exact) |
| `ghost_impression_id` | str | best **ghost** match — the incrementality read: a withheld suggestion that executed anyway |
| `ghost_match_type` | str | `exact` \| `partial` \| `retro_exact` (backfill) \| NULL |
| `ghost_overlap_score` | float | |
| `traded_at` | str | ISO UTC (from the Sleeper transaction) |
| `computed_at` | str | ISO UTC |

Indexes: `ix_suggestion_trade_links_league` on `league_id`; unique `uq_suggestion_link_txid` on `transaction_id`.

---

## `bakeoff_runs`

Owner-trial addition: organic `arms_json.owner_v1.diagnostics` records the
independent construction report; an included-only arm is shadow supply, not
exposure. Selected routes also write a run row with two named arms, served arm,
both generation counts, owner error/report, exact served count and full frozen
assignment/input `config_json`. An empty treatment has a run row even with zero
impressions. See [owner snapshot namespace](#owner-v1-snapshot-namespace).

**trade.bakeoff** three-model bake-off run ledger (`docs/plans/three-model-bakeoff/PLAN.md` §5, scope block `scope-phase3.md`) — **one row per organic trade job while the flag is on**, the per-JOB half of the record; the per-CARD half rides `deck_impressions.model_arm` / `.arm_rank`. Written best-effort by `server._run_trade_job` (→ `save_bakeoff_run`) after the deck is assembled; a failure here never fails the job. Written for **every** run including a superseded one — this is a RUN ledger, and the empty-arm/cost questions it answers are just as valid for a deck nobody saw.

| Column | Type | Notes |
|---|---|---|
| `run_id` | str PK | uuid4 hex |
| `deck_job_id` | str | `_trade_jobs` job id — joins to `deck_impressions.deck_job_id` |
| `user_id` | str | |
| `league_id` | str | |
| `arm_order` | JSON text | the team-draft rotation this deck used. Since the 2026-08-18 composition decision the participants are **groups**, e.g. `["gen_v2","current_divergence","current_consensus"]`; with `bakeoff_group_size` = 0 they are arms, e.g. `["current","gen_v2","baseline"]`. The column name is kept because that is what it has always stored. Randomised **per deck**, seeded on `league_id` + ISO week — stable for a league within a week (so a re-run reproduces the deck) and rotating between weeks (so no arm is permanently in slot 3) |
| `served_arm` | str | `current` during Phase-4 dark validation (three arms generated and logged, ONE served); NULL once interleaved serving is lit |
| `deck_size` | int | cards in the **interleaved** deck (30 at the default composition: three groups of ten, less any group that served short) — computed and logged even in dark mode, where it is not what got served |
| `total_ms` | int | wall clock for all three generations (they run sequentially on one thread) |
| `groups_json` | JSON text | `{group_key: {arm, basis, quota, filled, short, realloc, pool, composed, served, lane_split_active}}` — the deck-composition accounting (operator decision 2026-08-18, `scope-composition.md`). **`short` is why this column exists:** the per-(group, lane) UNDER-FILL, e.g. `{"value": 0, "outlook": 3}`. `window` is **24.7%** of live supply (measured, 18 runs / 527 cards on 2026-08-19: `current_consensus` 28.1%, `gen_v2` 16.2%, `current_divergence` **0%**), so no group can find five outlook cards reliably — whether an arm can produce outlook-basis ideas *at all* is one of the findings this test is for, and it is invisible if a backfill hides it. `pool` is the supply the group had to draw on (`{value, window, (none)}`); `filled` what it managed (`{value, outlook, fill}`); `realloc` (`{value, outlook}`, D-086) how many slots each lane absorbed from the other lane's unfillable quota, drawn from its own bucket — which is why a lane's `filled` count can exceed its `quota` while `short` still reports the full under-fill against the nominal ask; `composed` / `served` the list length before and after the draft's duplicate suppression. `lane_split_active` is **false** when no card in the pool carried a lane at all — the outlook axis is undefined for that deck (user has no window direction, or `trade.lanes` is off) so the split went inert rather than serving an empty group. `{}` when `bakeoff_group_size` = 0 kills composition. Written in dark mode too: measuring under-fill before Phase 5 lights interleaved serving is exactly what dark validation is for |
| `arms_json` | JSON text | `{arm: {cards, gen_ms, empty, forfeits, served, error, fairness_threshold, trade_intent}}`. `empty` is the numerator of the empty-arm rate (PLAN.md §3.2 — arm `gen_v2` is divergence-only and expected to under-produce; that is **data**, never an error). `forfeits` counts rotation slots the arm could not fill. `served` counts cards the draft credited to it. `error` is non-NULL only when the arm raised — a raising arm is recorded and forfeits, it never fails the job |

| `groups_json` | JSON text | `{group_key: {arm, basis, quota, filled, short, pool, composed, served, lane_split_active}}` — the deck-composition accounting (operator decision 2026-08-18, `scope-composition.md`). **`short` is why this column exists:** the per-(group, lane) UNDER-FILL, e.g. `{"value": 0, "outlook": 3}`. `window` is only ~19% of live divergence supply, so the divergence groups routinely cannot find five outlook cards, and arm `gen_v2`'s lane mix has never been observed at all — whether an arm can produce outlook-basis divergence ideas *at all* is one of the findings this test is for, and it is invisible if a backfill hides it. `pool` is the supply the group had to draw on (`{value, window, (none)}`); `filled` what it managed (`{value, outlook, fill}`); `composed` / `served` the list length before and after the draft's duplicate suppression. `lane_split_active` is **false** when no card in the pool carried a lane at all — the outlook axis is undefined for that deck (user has no window direction, or `trade.lanes` is off) so the split went inert rather than serving an empty group. `{}` when `bakeoff_group_size` = 0 kills composition. Written in dark mode too: measuring under-fill before Phase 5 lights interleaved serving is exactly what dark validation is for |
| `arms_json` | JSON text | `{arm: {cards, gen_ms, empty, forfeits, served, error, fairness_threshold, trade_intent, diagnostics}}`. `empty` is the numerator of the empty-arm rate (PLAN.md §3.2 — arm `gen_v2` is divergence-only and expected to under-produce; that is **data**, never an error). `forfeits` counts rotation slots the arm could not fill. `served` counts cards the draft credited to it. `error` is non-NULL only when the arm raised — a raising arm is recorded and forfeits, it never fails the job. `diagnostics` (D-087, 2026-08-19) is the arm's **per-stage kill counts** — `{}` for the engine arms, and for arm `gen_v2` `GenerationReport.kill_counts()` (`S0_boarded_opponents`, `S0_unranked_opponents`, `S1_no_board_overlap`, `S1_no_centerpiece`, `S2_considered`, `S3a_composition`, `S3a_net_cap`, `S3a_pick_band`, `S3b_feasibility`, `S3c_dual_board_ir`, `S3d_fairness_band`, `S4_survivors`, `S6_emitted`, `starvation_reason`) plus the post-generation `S7_intent_filter` / `S7_headliner_cap` / `S7_served_to_deck` counts `bakeoff_runner.gen_v2_cards` applies itself. `starvation_reason` is non-NULL only when the batch never ENUMERATED a candidate (`no_boarded_opponents` / `no_board_overlap` / `no_divergence`) — the three causes that were indistinguishable while `cards: 0` was the only signal. **Arm `fit`** (fit challenger PR-F3, LLD §1.2 + §2.3) fills `diagnostics` from `FitReport.diagnostics()` + the same three `S7_*` adapter counts: `opponents`, `boarded_opponents`, `enumerated` (candidates entering the K-chain), `scored`, `killed` (`{K0..K7, junk}` — first-failure attribution, fixed chain order), `r5_fail_scored`, `capped_pairs`, `post_filtered` (`{untouchable, not_interested, position_prefs, r4_swiped, c4_centerpiece, min_them, min_aggregate}`), `emitted`, and the pre-F4 generator-character metrics `one_sided_pct` / `both_high_pct` / `mixed_pct` / `you_tilt_pct` / `median_aggregate` / `top_q_pick_share` / `top_q_junk_share` (LLD §8 R-j: computed over the scored, ranked, PRE-filter set) plus `ms` — every key present on every run, zero/None-valued, never absent. The W3 soak bars read `top_q_junk_share`, `top_q_pick_share` and `killed.K7` straight off this dict |
| `config_json` | JSON text | `{"base": <arm `current`'s effective `trade_service` config>, "arm_delta": {arm: {keys that differ}}}`, snapshotted **inside each arm's own context** (so arm A's reflects `MODEL_A_PROFILE`). `model_config` has no `updated_at`, so a knob's change date is otherwise unknowable after the fact and the whole experiment rests on knowing which configuration produced each card. Stored whole rather than hashed — a fingerprint would say the config changed without saying to what. ~5 KB base plus a handful of delta keys; arm C's delta is empty. Deliberately **not** a config-versioning system: one snapshot per run, no history, no dedup. **Slim form** (ADR-025 S5, flag `trade.first_page_store`): a deferred deck first delivered after its job left the process writes the row its page store's `evidence_blob` held, whose `owner_request` keeps its assignment fields but not `input` or `input_evidence`, beside `owner_request_sampled: false`, `input_sha256` (`backend/eval/capture_owner_benchmark.input_fingerprint({"input": <owner input>})`, ruling 31; null when the input can't be encoded) and `input_bytes` (the input's JSON length); readers count it `not_sampled`. A row without an owner request input is written whole |
| `agreement_json` | JSON text | `{"armA+armB": n}` — served cards both arms proposed (first picker credited, the loser recorded). High `baseline+current` means the 2026-08-16 fixes changed little; `current+gen_v2` is the interesting number for a future blend |
| `created_at` | str | ISO UTC |

Indexes: `ix_bakeoff_runs_league` on `league_id`; `ix_bakeoff_runs_job` on `deck_job_id`.

**"Was this comparison clean?"** — the question PLAN.md §6 needs answered before any per-arm rate is quoted. Two gates the client can move under you (the fairness toggle and the #172 intent chip) and both stay visible to testers, so both are checked. One `GROUP BY`, no archaeology:

```sql
SELECT model_arm,
       group_key,
       COUNT(DISTINCT fairness_threshold) AS thresholds,
       COUNT(DISTINCT trade_intent)       AS intents,
       COUNT(*)                           AS impressions
FROM deck_impressions
WHERE model_arm IS NOT NULL
GROUP BY model_arm, group_key;
```

More than one distinct threshold — or intent — within the population being compared means the arms differ in admission bar as well as in model, and the comparison must be sliced by that column (or restricted to one value) before it means anything. Pinned by `test_bakeoff_serving.py::test_comparison_clean_query_answers_itself_from_the_table`, which executes exactly this query so it cannot rot into documentation-only.

**Grouping by `(model_arm, group_key)`, not by `model_arm` alone, is deliberate.** The three groups are not three arms:

- **Groups 1 vs 3 is the head-to-head.** `current_divergence` vs `gen_v2` — both divergence, both ten cards, both quota'd 5 value / 5 outlook, interleaved together in one rotation with position balanced across decks. This is the arm comparison. Pair within user; slice by threshold and intent.
- **Group 2 is a consensus reference slice with no arm-C counterpart.** Arm `gen_v2` is divergence-only *by construction*, so no consensus arm-C card exists or ever will. `current_consensus` says how consensus supply performs against divergence supply **within arm `current`**, and it keeps the deck realistic. Reading `current` vs `gen_v2` across all three groups silently compares arm `current`'s consensus cards against arm `gen_v2`'s divergence cards and blames the difference on the model.

**Per-(group, lane) under-fill** — the other first-class read, from `groups_json`:

```sql
SELECT json_extract(g.value, '$.arm')             AS arm,
       g.key                                      AS group_key,
       AVG(json_extract(g.value, '$.short.value'))   AS value_slots_missed,
       AVG(json_extract(g.value, '$.short.outlook')) AS outlook_slots_missed,
       COUNT(*)                                   AS runs
FROM bakeoff_runs r, json_each(r.groups_json) g
GROUP BY g.key;
```

(SQLite form; on Postgres use `jsonb_each` / `->>`.) A group that never fills its outlook quota is a finding about that arm's supply, not a bug — which is precisely why the default fill policy leaves the hole rather than topping it up.

---

## `deck_suppressions`

TikTok-discovery **F3 fatigue & durable suppression** (flag `deck.fatigue`, `docs/plans/tiktok-discovery/prds/F3-fatigue-suppression.md`). One row per decline / proposal-kill: near-duplicates (same centerpiece + same shape bucket + package value within ±`fatigue_decline_value_band`) are removed from that user's decks until `expires_at`, after which the row grants exactly **one** low-exposure retest card; a `pass` on the retest re-arms the row (resolved lazily at the next generation — the swipe path stays write-free). Written by `save_deck_suppression` from the disposition route's decline hook (re-declaring a live concept refreshes its window instead of inserting a duplicate). Soft pass-fatigue is **not** stored here — it is derived on read from `deck_impressions ⨝ deck_outcomes`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `user_id` | str | the suppressed user's deck |
| `league_id` | str | |
| `centerpiece_id` | str | highest-consensus asset in the declined package |
| `shape_bucket` | str | `"1x1"`, `"2x1"`, … |
| `package_value` | float | consensus give+receive value at decline time (per-player `elo_to_value` over seed Elos); NULL ⇒ the ±band test is skipped (centerpiece+shape decide) |
| `declined_at` | str | ISO UTC |
| `expires_at` | str | `declined_at` + `fatigue_decline_suppress_days` |
| `retested_at` | str | when the ONE post-window retest card was served (NULL until then) |
| `retest_trade_hash` | str | F1 `trade_hash` of the served retest card |
| `lifted_at` | str | the user's "Undo" (`POST /api/trades/suppressions/undo`); a lifted row is permanently inert |
| `created_at` | str | ISO UTC |

Indexes: `ix_deck_suppressions_user_league` on `(user_id, league_id)`.

---

## `deck_fatigue_resets`

F3 "Refresh my deck" marker — one row per (user, league). Soft-fatigue reads (`load_deck_fatigue_events`) ignore viewed/pass events before `reset_at`; decline suppressions, not-interested and untouchables are unaffected. Written by `set_deck_fatigue_reset` from `POST /api/trades/generate` with `refresh_fatigue: true` (flag-gated).

| Column | Type | Notes |
|---|---|---|
| `user_id` | str PK (composite) | |
| `league_id` | str PK (composite) | |
| `reset_at` | str | ISO UTC of the latest refresh |

---

## `deck_replenish_log`

TikTok-discovery **F10 deck replenishment** (flag `deck.replenishment`, `docs/plans/tiktok-discovery/prds/F10-deck-replenishment.md`). One row per (user, league, ISO week) the weekly replenishment pass inside `/api/cron/daily-tick` pre-generated a deck for. The unique constraint is the idempotency gate: re-running the tick in the same week skips both regeneration and the `deck_replenished` push (hard 1/week/league cap).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `user_id` | str | recipient |
| `league_id` | str | league the deck was generated for |
| `iso_week` | str | e.g. `2026-W30` |
| `deck_size` | int | cards in the pre-generated deck (0 = generated empty, no push sent) |
| `expired_count` | int | prior-deck cards past the 7-day `TradeCard` expiry that dropped from the new deck (only mentioned in push copy when > 0) |
| `created_at` | str | ISO UTC |

Unique: `uq_deck_replenish_week` on `(user_id, league_id, iso_week)`.

---

## `user_taste`

TikTok-discovery **F5 trade-taste vectors** (flag `deck.taste_vectors`, `docs/plans/tiktok-discovery/prds/F5-taste-vectors.md`). Per-user decayed attribute-preference weights — the Monolith long/short interest split without embeddings. One lazily-created row per (user, attribute key), updated synchronously on every F1 `deck_outcomes` write (`w[a] ← w[a]·exp(−Δt/τ) + r(action)`, attrs read from the impression's frozen `features_json.taste_attrs`; one upsert on the primary key, `merge_user_taste_rows`: a row another outcome wrote since this one's read gets this reward added rather than replaced, so two concurrent swipes both count) and GC'd on read/update when **both** decayed weights fall below `taste_epsilon` — so the table stays bounded per user by the attribute-space cardinality (~50 fixed keys + one per league-mate + priors). Rows whose `attr` carries the `prior:` prefix hold the **board-derived prior** (2026-07-26 PRD amendment): rewritten wholesale by `replace_user_taste_prior` on every board save (rank3, tiers/save, copy-from-format, anchor/save, rankings/reorder), never touched by outcome updates, folded into the effective long vector at read time. User-scoped by design (no `league_id`): taste follows the manager; partner attrs are global user ids. All math lives in `backend/taste_service.py`.

| Column | Type | Notes |
|---|---|---|
| `user_id` | str PK (composite) | |
| `attr` | str PK (composite) | attribute key, e.g. `recvpos:RB`, `pick:premium`, `partner:<user_id>`, `prior:cpos:PICK` |
| `w_short` | float | short-interest weight (τ = `taste_tau_short_days`, 21d); always 0 on `prior:` rows |
| `w_long` | float | long-interest weight (τ = `taste_tau_long_days`, 180d); carries the prior mass on `prior:` rows |
| `updated_at` | str | ISO UTC of the last decay+reward write — the lazy-decay anchor |

---

## `archetype_auditions`

TikTok-discovery **F7 exploration slots & archetype audition** (flag `deck.exploration`, `docs/plans/tiktok-discovery/prds/F7-exploration-slots.md`). One **global** row per archetype label (`deck_impressions.archetype` — lane today): the follower-blind staged pool. New/low-data archetypes (all-time viewed < `audition_min_views`, and not one of the established lanes `window`/`value`, which are grandfathered straight to `general`) enter `test` and serve ONLY via wildcard slots across all users; at `viewed_impressions ≥ audition_min_views` they **graduate** to `general` when like-rate ≥ `audition_like_rate_frac` × the global base rate, else **retire** for `audition_retire_days` (excluded from decks and wildcard draws), then re-enter `test` with a fresh window. State machine is evaluated **lazily at wildcard-draw time** by `server._audition_statuses` (no cron); counts refresh from `deck_impressions ⨝ deck_outcomes` (viewed-gated — likes counted only on viewed impressions). `entered_at`/`retired_at` double as the transition log.

| Column | Type | Notes |
|---|---|---|
| `archetype` | str PK | archetype label (lane today, e.g. `window`, `value`) |
| `status` | str | `test` \| `general` \| `retired` |
| `viewed_impressions` | int | viewed count in the CURRENT audition window (since `entered_at`) |
| `likes` | int | liked-and-viewed count in the current window |
| `entered_at` | str | ISO UTC — current window start |
| `retired_at` | str | ISO UTC — set while `status='retired'`; re-audition unlocks at `retired_at + audition_retire_days` |

---

## `players`

Canonical player reference, synced from Sleeper bulk payload (skill positions, Active or prospects). Re-synced if empty or `last_synced` > 24h.

**Freshness (rookie-draft M0, 2026-08-06).** That 24 h gate only ever re-read the on-disk cache, which itself had no refresh path — so the table could sit five months stale without anything noticing. `POST /api/cron/players-refresh` now re-fetches the Sleeper dump daily and calls `sync_players` **directly**, bypassing `needs_player_sync()` (the data is known-new and the gate would skip it); `sync_players` stamps `last_synced` itself. Every value below — `rookie_year`, `team`, `years_exp` — is only as true as the last refresh, which is why THE rookie predicate is freshness-sensitive rather than merely correct. See [runbook.md § Player-cache refresh](runbook.md).

| Column | Type | Notes |
|---|---|---|
| `player_id` | str PK | |
| `full_name`, `first_name`, `last_name` | str | |
| `position` | str | QB / RB / WR / TE |
| `team` | str | abbr or null (FA) |
| `age`, `birth_date` | int / str | |
| `years_exp` | int | 0=rookie, null=prospect. Counts **accrued** NFL seasons, so it is NOT a draft-class field (a 2023 UDFA who spent two years on practice squads reads 1) |
| `rookie_year` | str | `"YYYY"` draft class from Sleeper's `metadata.rookie_year` (#207) — the exact class field `years_exp` isn't. NULL when Sleeper omits it (camp bodies / UDFAs) or serves the bogus `"0"`; readers then fall back to `years_exp == 0 AND team IS NOT NULL`. That pair IS the single pinned rookie predicate — [cross-client-invariants.md § Rookie predicate](cross-client-invariants.md) — reachable **only** through `load_rookie_player_ids(season)` (SQL mirror of `draft_status.is_rookie_row`) or, for the exact-year question the class-load monitor asks, `count_rookie_class_rows(season)`. Do not hand-roll a third rule: `load_rookies` was exactly that and has been rebased. No rows exist for a class until Sleeper loads it ~late April |
| `depth_chart_position`, `depth_chart_order` | str / int | |
| `status`, `injury_status`, `injury_body_part` | str | |
| `height`, `weight`, `college` | str | |
| `search_rank` | int | Sleeper's internal rank proxy |
| `adp` | float | |
| `last_synced` | str | |

Indexes: `ix_players_position` on `position` — `load_players(position=...)` and `load_rookies` filter by position on every positional ranking board request and trio generation (shipped Wave 1, PR #66 / INIT-14a).

---

## `league_preferences`

Per-(user, league) team-building outlook. Unique on `(user_id, league_id)`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id`, `league_id` | str | |
| `team_outlook` | str | `championship` / `contender` / `rebuilder` / `jets` / `not_sure`, or `""` (`database.UNSAVED_OUTLOOK`, 2026-11-12): **no outlook declared**. The column is NOT NULL, so a row created by a positions-only save (`POST /api/league/preferences` without `team_outlook`) stores `""`; `load_league_preference` and `load_league_preferences_bulk` return it as `None`, the same as no row, so the engine keeps its inferred outlook. A positions-only save on an existing row never touches this column. |
| `acquire_positions` | JSON text | e.g. `["WR","TE"]` |
| `trade_away_positions` | JSON text | e.g. `["QB"]` |
| `avoid_positions` | JSON text | **#360/#361** — positions the user will not accept on the RECEIVE side, e.g. `["QB","TE"]`, drawn from `{QB,RB,WR,TE,PICK}`. Added additively via `_migrate_db()` with **no SQL `DEFAULT` and no backfill**: `ALTER TABLE … ADD COLUMN` is issued bare, so every pre-existing row reads `NULL`, and `load_league_preference`'s `_parse_positions` maps `NULL`, `""`, malformed JSON and non-list JSON all to `[]` — the correct "avoiding nothing". Adding a SQL default would make SQLite and Postgres disagree about what a pre-existing row contains. Read is **not** flag-gated (`GET`/`POST /api/league/preferences` always serve and accept it); `trade.avoid_positions` gates only whether the ENGINE reads the column, so a kill-switch flip never destroys the data. |
| `updated_at` | str | |

---

## `draft_picks`

Dynasty pick assets across upcoming seasons. `pick_id = "{league}_{season}_{round}_{original_roster_id}"`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `pick_id` | str, unique | |
| `league_id` | str | |
| `season`, `round` | int | **`season` is BOUNDED by the league's pick horizon (#355, flag `picks.league_horizon`).** It is *not* `current_season … current_season + 3`: a league carries exactly `draft_status.PICK_HORIZON_CLASSES` (3) consecutive rookie classes **anchored to the first class that has not yet been drafted**, so the window ROLLS when a draft completes (pre-draft 2026 league ⇒ 2026-2028; once its draft reads `complete` ⇒ 2027-2029). Derived by `draft_status.pick_horizon()`. A season the platform itself reports a traded pick for widens the window (existence proof, capped at `PICK_HORIZON_MAX_CLASSES`). Flag off ⇒ the historical fixed `seasons_ahead` window. |
| `owner_user_id`, `owner_username` | str | current owner |
| `original_roster_id`, `original_user_id`, `original_username` | str | |
| `is_traded` | int | 1 if ownership changed |
| `pick_value` | float | `compute_pick_value()` output at sync time, on the **0–100 round-tier scale** (mid-1st ≈ 67.5), NOT the 0–10000 player value space. Kept for **pick-share** ratios (`_user_pick_share`, outlook seeds). The LEGACY engine bridges it via `elo_to_value(1200 + 6·pick_value)` in `trade_service.dynasty_value`; the v2/v3 engine instead reads Elo maps primed with `1200 + 6·pick_value` per injected pick (`server._pick_asset_elos`, #185). |
| `pool_value` | float | **#158** — pick value on the **engine/calculator scale** (`elo_to_value` units), = `pick_pool_value(round, years_out)` = the generic-ladder **Mid**-tier value of the round, year-discounted (0.85/yr) in value space. `years_out=0` equals the generic "Mid <round>" pool pick exactly. Shared ladder lives in `backend/pick_values.py`. **⚠️ This is the STORED value, not the SERVED one (D-148, 2026-08-21).** It is written by the league-wide sync and never rewritten; every read site — the calculator, suggestions, `GET /api/league/picks`, Power Rankings, eveners — prices through `pick_values.priced_pool_value` at read time and reaches this column only as the waterfall's step 3 (DP unreachable, or a season DP neither publishes nor extrapolates to). Do not read this column expecting the number a user sees. A NULL here does not mean "unpriceable": the market can price a row the sync never did (distinct from the legacy `pick_value`, the 0-100 round-tier scale used only for share ratios). |
| `platform` | str | **#158** — the **LEAGUE's** provenance: `'sleeper'` \| `'mfl'` \| `'espn'`. ⚠️ **This column's rule CHANGED in W3 (ADR-010).** It used to read "ESPN never writes rows (players-only)"; ESPN rows now exist, written by a league's own members. `platform` says where the league lives; `source` (below) says who asserted the row. They answer different questions and both are load-bearing — the two engine guards read `platform`, the containment reads `source`. |
| `source` | str | **W3 M-A (ADR-010)** — the **ROW's** provenance. `NULL` or `'platform'` = platform-written; `'user'` = a league member asserted it. **Every pre-W3 row is NULL and NO BACKFILL RUNS.** |
| `assigned_by` | str | W3 — FTF `user_id` of the last editor (`'user'` rows only). |
| `assigned_at` | str | W3 — ISO-8601 UTC, and **also the optimistic-concurrency token**: `PUT /api/league/pick-assignments/<pick_id>` carries the value it read and the UPDATE's WHERE clause compares it. `NULL` on a never-assigned row. |
| `synced_at` | str | |

**Account deletion (#452).** On a platform grid (`platform` set and not `'sleeper'`: MFL, ESPN) `accounts.delete_user_data` keeps the row, because other members rely on it, but never the deleted person: a deleted `owner_user_id` / `original_user_id` becomes `deleted_user`, and that side's `owner_username` / `original_username` becomes `Team <slot>`, the writers' own fallback. The original side's slot is `original_roster_id`. The owner side's is the same on the person's own pick; on a pick they traded in, it's their one slot in that league, else `deleted_user`. `assigned_by` → NULL on every grid. Sleeper grids and legacy NULL-platform rows keep their ids and usernames: public Sleeper data, re-synced from Sleeper.

**Sync (revived #158):** `sync_draft_picks()` (Sleeper: pristine grid × traded-picks overlay) runs on the **session_init background daemon** per league; MFL picks normalize into the same table via `server._sync_mfl_owned_picks()` at link/import. Both gated on `picks.owned_sync` (default off). Delete+bulk-insert per league via `replace_draft_picks()`. `rounds` comes from Sleeper `settings.draft_rounds` (was hard-coded 3, which dropped 4th-round picks in 4-round leagues).

**Pick horizon (#355, 2026-08-19, flag `picks.league_horizon`).** The pristine grid spans the league's REAL horizon, not a fixed offset from `current_season` — see the `season` row above. The old fixed window invented a 4th class for exactly the **pre-draft** leagues (post-draft ones were already correct, because #228's current-season exclusion shifted their anchor by one), and 12.8% of served cards ended up offering a 2029 pick that did not exist. Because this is a **replace**-sync, no migration is needed in either direction: stale out-of-horizon rows are deleted on the league's next sync, and flipping the flag off rebuilds them. MFL is unaffected — it enumerates the real `futureDraftPicks` export rather than synthesising a grid.

### The containment rule (W3 M-A, ADR-010) — read this before adding a reader

`load_draft_picks(league_id, owner_user_id=None, source='platform', include_contested=False)` **defaults to platform-only**, and `NULL` reads as platform. So every read site written before W3 returns byte-identical rows in byte-identical order, for every league and every provenance mix, with no backfill. **That default IS the containment**, not a table split.

- `'platform'` (default) → `source IS NULL OR source = 'platform'`
- `'user'` → `source = 'user'`
- `'any'` → no source predicate

When the result *can* contain user rows and `include_contested` is False, **contested** and **orphaned** slots are dropped by a **row filter**. Nulling `pool_value` instead is forbidden: `server._power_picks_by_owner` re-derives a price from a NULL `pool_value`, so nulling would silently re-price the very row the rule withholds.

The original seven engine read sites were `_roster_eveners`, `_user_pick_share`, `_run_trade_job` (now its `_job_draft_picks` memo), `_trade_evaluate_impl`, `get_league_picks`, `_owned_pick_assets`, and `_power_picks_by_owner`. The explicitly sanctioned shared-helper readers also include `_first_round_ledgers`, `_owner_selected_ideas`, and `_owner_generation_context`. The latter captures original-owner next-draft protection and expired-asset evidence only for the bilateral owner model; it uses `_pick_read_source()` and retains the loader's contested/orphaned row filter. It neither asserts ownership nor widens the enabled pick universe. `backend/tests/test_pick_assignment.py` enumerates the exact reader set and verifies the helper expression; an unreviewed reader or a removed opt-in fails that guard. Bilateral route tests also verify platform-only behavior with asserted trading off and disputed-row exclusion with it on.

**W3 M-C (2026-08-08, flag `picks.assign_tradeable`)** opted all seven in together. Each now passes `source=server._pick_read_source()`, which is `'platform'` with the flag off (the shipped default, so the paragraph above still describes the shipped state) and `'any'` with it on. A read site passing a **literal** `PICK_SOURCE_ANY` would ignore the kill switch and is failed by its own AST test. Only the assignment surface (`seed_pick_grid`, `_assignment_slots`, `_assignment_grid`, `pick_assignment_put_route`) may name a literal provenance. `database.has_assigned_picks(league_id)` is the memoised "does this league hold any asserted row" probe behind M-C's engine guard and `picks_supported`; it is invalidated by the same hook as the contested cache and **fails closed**.

`load_draft_pick_seasons(league_id, source='platform')` is the season-only reader: one `SELECT DISTINCT season` under the same platform predicate. It is platform-only; any other `source` raises `ValueError`, because the contested/orphaned exclusion is a row filter that a season set can't carry. Its one caller is `server._sleeper_prior_grid_excludes` (#470 QA P3-2), which the AST guard in `test_pick_assignment.py` sanctions.

`replace_draft_picks(league_id, rows, preserve_source=None)` scopes its DELETE to one provenance: a writer only ever deletes rows it could have written. Platform callers keep the default; only W3's assignment projection passes `'user'`.

`pick_id` has exactly one constructor — `database.make_pick_id()`. Round is unpadded, so a `pick_id` is **not** lexicographically sortable. Its unique key has no provenance dimension, so one slot cannot hold both a platform row and an asserted one; the seeder skips such a slot (the platform wins).

---

## `recorded_picks`

**W3 M-D (2026-08-08, flag `draft.manual_picks`, ADR-010)** — the live offline-draft feed. An off-platform rookie draft (the only shape ESPN's has, per the operator ruling that ESPN has no rookie-draft concept) leaves no platform object to read, so this table is the only record that a pick happened. It projects into `GET /api/draft/board`'s ESPN branch `picks[]` and **nowhere else** — it never writes `draft_picks`, never sets `leagues.draft_status*`, and never marks a draft complete.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `league_id` | str | |
| `season`, `round`, `slot` | int | `slot` = 1-based position in `settings.order` (the M-A assignment grid's numbering), not a platform value |
| `overall` | int | **1-based, league-wide pick number.** ⚠️ Legitimate **only here** — it must never leak onto a `draft_picks` row, whose grain is `(league, season, round, original_roster)` and whose `pick_id` format cannot express a slot. `backend/tests/test_recorded_picks.py`'s D18 tests pin this both structurally (AST — the write functions below never reference `draft_picks_table`) and behaviorally (a full recording batch leaves every `draft_picks` row byte-unchanged) |
| `picking_team_id` | str | `league_members.user_id` on the clock. Client-supplied, **defaulted from the M-A assignment grid's owner for that slot** (recording is "confirm, not select") but editable when the grid was wrong. Nullable — orphaned/never-assigned slots may still be recorded with no team |
| `player_id` | str, not null | OUR id space (the same space `players.player_id` and every other client-facing player id use) |
| `recorded_by` | str, not null | FTF `user_id` of the recorder. **Any linked league member may record — no designated-recorder role** |
| `event_id` | str | The client offline-queue's uuid (`mobile/src/api/_queue.ts`'s `uuidv4()`). Stored for audit and for matching a `rejected[i]` entry back to a queue item — **not** the uniqueness key, since two devices recording the same physical pick will not share a uuid |
| `recorded_at` | str | ISO-8601 UTC, **server time** (`client_ts` in the request is untrusted and not stored) |
| `voided_at` | str | Nullable. `IS NULL` = live. **Undo is non-destructive — never a DELETE.** Set by `POST /api/league/recorded-picks/void`; a later `record_draft_picks` call at the same slot resets it back to `NULL` (re-recording a voided pick is how you reverse an undo) |

**Unique constraint `uq_recorded_pick_slot` on `(league_id, season, overall)`** — this triple is the offline-queue's idempotency key (plan §6.5), **not** `event_id`. A replayed batch (the client's retry-on-reconnect path) produces `deduped`, never a duplicate row. There is deliberately no partial unique index on `voided_at IS NULL`: a correction is an UPDATE in place, not a void-then-insert, so exactly one row exists per physical slot forever (dialect-portable across SQLite/Postgres, mirroring the reasoning `mock_drafts` already documents for its own one-active-row rule).

**Write surface — exactly three functions, all in `backend/database.py`:**

- `record_draft_picks(league_id, season, rows, recorded_by)` — idempotent batch. Per row: no existing row at `(league_id, season, overall)` → insert (`accepted`); existing live row, same `player_id` → `deduped`; existing live row, different `player_id` → UPDATE in place (`accepted`, a correction); existing **voided** row, any `player_id` → UPDATE in place (`accepted`, revives it). Validated before any write: `round`/`slot`/`overall` positive ints bounded against the league's stored `pick_assignment_settings` when one exists (`slot_out_of_range`); `player_id` must resolve via `load_players_by_ids` (`unknown_player`); a non-empty `picking_team_id` must be a current `league_members` row (`not_in_league`). A batch never partially corrupts the table — every row is independently classified before the write executes, and rejected rows never touch the DB.
- `void_recorded_pick(league_id, season, overall, actor)` — `SET voided_at = now() WHERE … AND voided_at IS NULL`. Never a DELETE.
- `load_recorded_picks(league_id, season)` — live rows only (`voided_at IS NULL`), ordered by `overall`. This is what the board route reads and passes into `draft_board_service.assigned_board(..., recorded=…)`.

**Routes:** `POST /api/league/recorded-picks` (batch; response `{accepted, deduped, rejected:[{index, reason}]}` — the **same reconciliation shape** `mobile/src/api/events.ts` already parses) and `POST /api/league/recorded-picks/void`. Both gated on `draft.manual_picks`; flag off ⇒ 404 `feature_disabled` before any session work, and `GET /api/draft/board`'s ESPN branch does not even read the table — the flag gates the **read**, not just the writes, so a row left over from a flag that was flipped on and back off can never leak into a flag-off board (verified in `backend/tests/test_recorded_picks.py`).

**Board wiring:** `draft_board_service._recorded_picks_projection()` maps live rows to the identical `picks[]` shape every other platform's board renders (`round`, `pick_no` = `overall`, `slot`, `player_id`, `name`, `position`, `team`, `picked_by_user_id`, `picked_at`). `assigned_board`'s `drafted` set (fed to `_undrafted`) is derived from this projection, so a recorded player disappears from `undrafted[]` through the same code path Sleeper/MFL boards use — **one renderer, no second source of truth**. `state` becomes `live` once ≥1 pick is recorded and `complete` once every `order[]` slot has one.

**See also:** `docs/runbook.md` § Pick-recording queue integrity for the client offline-queue's zero-tolerance contract.

---

## `notifications`

In-app bell inbox. **Not a push mirror** — `_send_typed_push` has never written a row here, and rows are written beside a push at the call site, never inside the dispatcher (see `docs/cross-client-invariants.md` § Notification type strings for why, and `living-memory/LLD.md`).

Ten `type` values, a cross-client enum: `trade_match`, `trade_accepted`, `trade_declined`, `referral_joined`, `league_member_joined`, `league_member_unlocked_trades`, `match_expiring`, `deck_replenished`, `counter_offer`, `referral_activated` (referral loop L7, FR-19: the inviter's inbox-only row when their invitee activates; written by `referral_ledger.maybe_activate_referral`, or folded into the still-unread `referral_joined` row for the same `referral_id` by `merge_into_unread_referral_join`, ux-lead R-F7; both clients route it to Trades).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str | |
| `type` | str | cross-client enum — see above |
| `title`, `body` | str | |
| `metadata_json` | JSON text | type-specific context (default `"{}"`). `match_id` is the idempotency key for `match_expiring`; `league_id` + `joined_count` + `new_usernames` carry the `league_member_joined` coalescing state |
| `is_read` | int | 0=unread, 1=read |
| `created_at` | str | |
| `dismissed_at` | str \| NULL | ISO UTC when the user cleared the row; **NULL = live**. `get_notifications` filters non-NULL out of both legs. Distinct from `is_read` on purpose — "I have seen this" and "I am done with this" are different facts. Rows are never deleted: they are the only history this surface has |

**Read shape:** `get_notifications` returns ALL live unread + the most recent 20 live read, `created_at DESC`. Ordering is recency-only — there is no priority or expiry column, by decision (GD-3). An unread row therefore never ages out.

---

## `user_player_skips`

"I don't know this player" / dismiss decisions. Composite PK `(user_id, player_id, scoring_format)`. Filtered out of future trios. No Elo update.

| Column | Type | Notes |
|---|---|---|
| `user_id` | str PK | |
| `player_id` | str PK | |
| `scoring_format` | str PK | |
| `skipped_at` | str | |

---

## `elo_history`

Append-only Elo snapshots powering the Trends tab. Written on every `save_ranking_swipes` call, only for players whose Elo actually changed.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str | |
| `league_id` | str, nullable | null for global rankings |
| `player_id` | str | |
| `scoring_format` | str | `'1qb_ppr'` / `'sf_tep'` |
| `elo` | float | |
| `snapshot_at` | str | ISO UTC |

Compaction (snapshots >90 days) is a future maintenance task — not done in v1.

Indexes: `ix_elo_history_user_fmt_at` on `(user_id, scoring_format, snapshot_at)` — `/api/trends/risers-fallers` scans per (user, format) ordered by snapshot.

---

## `asset_preferences`

Per-player trade preferences, per league (backlog #2). Where `league_preferences` expresses intent at position granularity, this expresses it per player.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str | |
| `league_id` | str | |
| `player_id` | str | Sleeper player id |
| `list_type` | str | `ASSET_PREF_LISTS`: `'untouchable'` (never suggest giving away) \| `'target'` (bias toward acquiring) \| `'not_interested'` (never suggest acquiring, #163) \| `'trade_block'` (willing to move — soft give-side bonus, engine read gated by `trades.roster_setup`, D-212). Free `String`; no DB enum, so a new value needs no migration |
| `created_at` | str | ISO UTC |

Constraint: `uq_asset_pref` on `(user_id, league_id, player_id)` — a player holds at most one tag per league; `set_asset_preference` deletes any prior tag before inserting (single membership), so setting `target` (or `trade_block`) on an existing untouchable moves it. `player_id` is unvalidated, so owned pick ids (`draft_picks.pick_id`) can be tagged too. Read via `load_asset_preferences` (and the per-user-identical `load_asset_preferences_bulk`) → `{"untouchables": [...], "targets": [...], "not_interested": [...], "trade_block": [...]}`; written via `set_asset_preference(..., list_type)` where `list_type=None` removes. Add/remove history for the #65 label stream is captured in `user_events` (`asset_pref_added`/`asset_pref_removed`), not here.

---

## `standing_offers`

Per-`(user, league, player, round)` broadcast intent to trade a player for any pick of a round (**#362**, flag `trade.standing_offers`). Where `trade_decisions` holds ONE exact package the user liked, this holds a **generalised** offer: "I will send player P for any round-R pick, in seasons Y, from teams T, in this league, until `expires_at`." Read by `server._inject_likes_you_cards_impl` as a second candidate source next to the exact mirrors; written only by `POST /api/trades/standing-offer`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str | the **SENDER** |
| `league_id` | str | |
| `player_id` | str | the asset offered OUT |
| `round` | int | pick round wanted IN; v1 always `1`. The column exists so widening past firsts is a config change, not a schema change |
| `seasons` | JSON text | e.g. `[2027, 2028]`. Validated at create time against the league's REAL pick horizon (the distinct round-1 `draft_picks` seasons), never a hardcoded N-year window — that is the #355 defect D-091 fixed at the writer |
| `team_user_ids` | JSON text | e.g. `["u_1","u_2"]`. **Private** — read only inside the injector's match test and on the sender's own payloads; never on a recipient-facing payload (#362 R-19) |
| `source_trade_id` | str, nullable | provenance: the `trade_id` of the like that created it. Never validated against the deck — an FB-46-reconstructed card carries a synthetic id and must still work |
| `created_at` | str | ISO UTC |
| `expires_at` | str | ISO UTC. **Stored, not derived**, at `created_at + standing_offer_days` (knob, default 30): a derived expiry would let a knob change silently move the deadline on an offer the user was already shown a countdown for |
| `revoked_at` | str, nullable | ISO UTC; `NULL` = live. Revoke NEVER deletes — the row is history |

Index: `ix_standing_offers_league_live` on `(league_id, revoked_at)` — the injector's read shape.

**Constraint:** at most ONE **live** row per `(user_id, league_id, player_id, round)`, enforced **at the writer** with a `revoked_at IS NULL AND expires_at > now` predicate in `create_standing_offer`, and deliberately **not** by a unique index. Revoke-then-repost is the supported "edit" flow and a hard DB constraint would collide with it. Same idiom as `trade_decisions.retracted_at` (#318). Created by `metadata.create_all`, so there is **no `migration_cols` entry** — that list is three-tuples for columns on *existing* tables, and a bogus entry there would `ALTER TABLE ADD COLUMN` a column `create_all` just made.

---

## `player_value_history`

Daily **consensus** value snapshots (backlog #57 / player profiles #17). `elo_history` logs each user's *personal* Elo; this table logs the market side — one row per universal-pool player per scoring format per day, written by `POST /api/cron/value-snapshot` **plus a fallback guard on `POST /api/cron/hourly-tick`** (market-data readiness 2026-07-26: if today's UTC date is missing rows for any scoring format, the hourly tick writes the snapshot via the shared `server._write_daily_value_snapshots`; `database.value_snapshot_formats_for` is the cheap presence check). Both writers share the `uq_value_snapshot` upsert, so they can never duplicate. The DynastyProcess-seeded universal pool is rebuilt from the live CSV on every boot, so yesterday's consensus numbers are otherwise unrecoverable; this is pure retention so value-history charts, the movers digest (#33), and Wrapped (#46) have history to draw on.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `player_id` | str | Sleeper player id (or pick pseudo-id) |
| `scoring_format` | str | `'1qb_ppr'` / `'sf_tep'` |
| `consensus_elo` | float | seed Elo at snapshot time. Since #145 (2026-07-17) the seed is the **blended** DP+KTC consensus (`data_loader._apply_consensus_blend`); no schema or scale change and **no migration** — a blend shifts individual players slightly on the *same* affine value scale (unlike the #117 scale change below), so pre- and post-blend rows are directly comparable and the 30d trend baselines stay meaningful. See runbook → "KTC consensus blend". |
| `consensus_value` | float, nullable | `elo_to_value(consensus_elo)`, stored denormalised so later `elo_value_*` config changes don't rewrite recorded history |
| `search_rank` | int, nullable | Sleeper rank proxy, if known |
| `adp` | float, nullable | ADP, if known |
| `snapshot_date` | str | `"YYYY-MM-DD"` UTC |

Constraint: `uq_value_snapshot` on `(player_id, scoring_format, snapshot_date)` — the daily upsert (INSERT OR REPLACE / ON CONFLICT DO UPDATE) is idempotent, so a same-day cron retry overwrites rather than duplicating. Written via `record_value_snapshots`; read via `load_value_history` / `load_value_extremes` / `load_value_snapshot_baseline` (FB4-61: oldest prior-day snapshot in the trailing 30d window — the baseline for the consensus positional-rank trend on `/api/rankings`). Retention: keep-forever in v1 (~700 players × 2 formats × 365 ≈ 0.5M rows/yr; revisit with a downsample-to-weekly policy after year one).

**2026-07-12 (#117) scale migration:** rows written before the consensus seed recalibration stored old-scale (`elo = 1200 + dp/10000 × 600`) values; `database._migrate_db` rescaled them in place to the new value-affine scale (closed-form, invertible), guarded by the one-time `model_config` marker row `value_history_seed_scale = 2.0`. See docs/runbook.md → "8-tier ladder + consensus seed recalibration".

**Index (ADR-011, 2026-08-14):** `ix_pvh_format_date` on `(scoring_format, snapshot_date)` — the recap's league-wide query (`WHERE scoring_format = ? AND snapshot_date IN (…)`) had no leading-column match against `uq_value_snapshot` (which leads with `player_id`) and would full-scan.

---

## Usage Trends weekly store

Raw NFL usage counts per **completed** week, from Sleeper's public weekly stats feed (`/stats/nfl/{season}/{week}`). They are normalized by `usage_trends.normalize_week`, written ONLY by `usage_trends_refresh.refresh_usage_weeks`, and read by `GET /api/usage-trends`. Spec: [weekly-update.md](plans/usage-trends/weekly-update.md).

The tables hold **counts only**. Shares, averages, signals and order are computed at read time, so a rule change never rewrites data.

Each week is replaced whole: delete and insert in one transaction, via `replace_usage_week`. A week is trusted only once its `usage_week_loads` row exists. A team with no `usage_team_weeks` row in a loaded week had a bye.

All seasons are kept, at about 11,000 rows a season (about 600 player rows and 32 team rows a week). The tables hold no user data, so account export and deletion are unaffected.

### `usage_week_loads`

| Column | Type | Notes |
|---|---|---|
| `season`, `week` | int | Unique `uq_usage_week_load` |
| `source` | str | `'sleeper_stats'` |
| `first_fetched_at` | str | ISO UTC, first successful load. Opens the 7-day stat-correction window |
| `fetched_at` | str | ISO UTC, last fetch (changed or not) |
| `changed_at` | str | ISO UTC, last time the week's content changed (a stat correction) |
| `content_hash` | str | sha256 of the normalized week; an identical re-fetch only moves `fetched_at` |
| `team_count`, `player_count` | int | Sanity readout; a normal week has 26–32 teams |

### `usage_team_weeks`

| Column | Type | Notes |
|---|---|---|
| `season`, `week`, `team` | int, int, str | Unique `uq_usage_team_week`; Sleeper team abbreviation |
| `snaps` | int | Team offensive plays: the max `tm_off_snp` over the team's rows |
| `carries` | int | Sum of `rush_att` over the team's QB/RB/WR/TE/FB rows (QB scrambles included) |
| `targets` | int | Sum of `rec_tgt` over the same rows |

### `usage_player_weeks`

| Column | Type | Notes |
|---|---|---|
| `season`, `week`, `player_id` | int, int, str | Unique `uq_usage_player_week`; Sleeper `player_id` |
| `name` | str | `first_name last_name` |
| `position` | str | `RB` / `WR` / `TE` |
| `team` | str | His team **that week** |
| `played` | int | 1 when `gp` > 0 or `off_snp` > 0. 0 = inactive: the feed still sends a row carrying only `gms_active` |
| `snaps`, `carries`, `targets` | int | `off_snp`, `rush_att`, `rec_tgt` |

Helpers: `load_usage_week_loads(season)`, `load_usage_weeks(season, weeks)`, which returns loaded weeks only and never fabricates an empty one, `replace_usage_week(...)` and `touch_usage_week(...)`.

---

## `league_roster_history`

Append-only **ownership-side** snapshots (ADR-011, #46 Wrapped P0) — `player_value_history` logs the market side daily; this logs who held which roster, weekly. The half `league_members.roster_data` was overwriting on every sync. Written by three triggers through one precedence-aware upsert (`upsert_roster_snapshots`): on-sync (beside the two `league_members` writers, own transaction after theirs commits), the `daily-tick` weekday-gated sweep (server-side fetch, all four platforms — YR-8), and `POST /api/cron/roster-snapshot`. Flag `market.roster_history` gates the writes, never the table.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `league_id` | str | |
| `team_key` | str | **The platform-native team slot, never derived from a user id** (SWID rotates): `sleeper:<lid>.r<roster_id>` / `espn:<lid>.t<team_id>` / `mfl:<lid>.f<franchise_id>` / `fleaflicker:<lid>.t<team_id>`. Weak fallback `sleeper:<lid>.u<user_id>` when the roster map is unavailable |
| `team_key_quality` | str | `'strong'` \| `'weak'` — the recap declines to chart weak-keyed teams rather than fragmenting them silently |
| `platform` | str | `sleeper` \| `espn` \| `mfl` \| `fleaflicker` |
| `owner_user_id` | str, nullable | **Re-stampable attribute, never part of the key** — resolved forward at link time (`restamp_roster_history_owner`); synthetic member ids are stored as NULL |
| `scoring_format` | str | one format per league (`leagues.default_scoring`) |
| `period_key` | str | ISO-week bucket label, **ISO week-numbering year** (`'2026-W33'`; 2025-12-29 ⇒ `'2026-W01'`) — never an instant |
| `period_kind` | str | `'week'` today; `'day'` reserved |
| `snapshot_date` / `snapshot_at` | str | `"YYYY-MM-DD"` (the pvh join key) / ISO UTC instant |
| `player_ids` | JSON text | sorted array — the input of record |
| `starter_ids` | JSON text, nullable | the platform-**set** lineup (the fact; the optimal lineup is an analysis, computed at read time) |
| `pick_ids` | JSON text, nullable | `draft_picks.pick_id`s, uncontested/unorphaned only |
| `pick_ids_excluded` | JSON text, nullable | slots this team asserted that the contested/orphaned filter withheld — non-empty ⇒ recap suppresses pick flow for the league |
| `pick_source` | str, nullable | `'platform'` \| `'user'` \| `'mixed'` (ADR-010: `'user'` is never rendered as fact) |
| `roster_hash` | str | 16-hex set-semantics hash; suppresses EXTRA intra-week sync writes only — **never the weekly write** |
| `changed_from_prev` | int, nullable | 0/1 vs the team's previous period; NULL = first observation |
| `player_count` / `valued_player_count` | int | coverage pair — K/DEF/deep-bench ids have no pvh row, ever |
| `team_value` | float, nullable | `compute_power_rankings` consensus-basis players total. **NULL, never 0, when nothing prices.** Renderers grey NULL or `valued < 0.8 × count`, never interpolate |
| `team_value_picks` | float, nullable | pick capital, separate pipeline. **⚠️ TIME-SERIES BOUNDARY at 2026-08-21 (D-148, ADR-011).** Rows written from that date price picks through `_priced_pick_value` (per-slot where the draft order resolves); rows written before hold the flat `pool_value` ladder. `team_value` = players + this, so it moves too. Nothing historical was recomputed — `roster_history` has no pricing path of its own, it stores the dict `_power_picks_by_owner` hands it (pinned by `test_league_pick_value_alignment.py::test_history_snapshot_reads_the_same_priced_picks_as_power_rankings`) — so the series is append-only with a step, not rewritten. Measured on a 12-team grid: per-roster pick capital moves +12.4 % (roster picking 1.01) to -40.3 % (1.12), -22.1 % league-wide. Any trend read across that date must say so. |
| `value_basis_date` | str, nullable | the pvh `snapshot_date` actually used (nearest ≤) |
| `in_season` | int, nullable | NULL in P0 |
| `source` | str | `'sync'` \| `'weekly'` \| `'backfill'` — **precedence, not recency**: weekly outranks sync. Doubles as the rollback lever and the cron liveness detector |

Constraint: `uq_roster_snapshot` on `(league_id, team_key, scoring_format, period_key)`. Indexes: `ix_lrh_team_period`, `ix_lrh_league_period`, `ix_lrh_owner_period`. Volume: ~240 rows/league-season. Retention: one policy with `player_value_history` (ADR-011).

---

## `league_board_history`

Weekly **complete** board snapshots per member (C5/C6, YR-3 — ADR-011). Deliberately not a fork of `elo_history`, which stays as the event log: changed-only writes cannot rebuild a board at date D, it has no uniqueness constraint, and row-per-player weekly is ~270× these rows. Read accessors (P3) must take a caller identity and assert league membership; there is no public-URL read path (the surviving half of D-P1-12).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` / `league_id` / `scoring_format` | str | |
| `period_key` / `snapshot_date` / `snapshot_at` | str | as `league_roster_history` |
| `elos` | JSON text | `{player_id: round(elo,1)}` — the whole board |
| `player_count` | int | |
| `board_updated_at` | str, nullable | `member_rankings.updated_at` at capture — distinguishes "re-ranked this week" from "re-snapshotted an unchanged board"; "Your calls" is built on exactly that distinction |
| `source` | str | `'sync'` \| `'weekly'` \| `'backfill'` |

Constraint: `uq_board_snapshot` on `(user_id, league_id, scoring_format, period_key)`. Indexes: `ix_lbh_league_period`, `ix_lbh_user_period`. Each private snapshot write locks its caller and every actual owner together in stable user-id order and revalidates its `member_rankings` timestamp and rounded Elo values in the same transaction. Missing/deleted owners and stale inputs, including pre-deletion inputs held across re-signup, are skipped. SQLite takes `BEGIN IMMEDIATE`; PostgreSQL holds users-row KEY SHARE locks through commit. No platform/network read holds these locks.

---

## `model_config`

Runtime-tunable constants. Edited via `/api/admin/config`. Defaults seeded on first run via `INSERT OR IGNORE` (manual overrides survive redeploys).

| Column | Type | Notes |
|---|---|---|
| `key` | str PK | snake_case |
| `value` | float | |
| `description` | str | human-readable explanation |
| `updated_at` | str, nullable | **M-rail (fit-challenger PR-M, LLD §5.1)** — ISO UTC of the last write that went through `database.set_config()`. NULL until a key's first logged write after the column landed (additive, no backfill). A raw-SQL bypass leaves it stale — which the per-run `bakeoff_runs.config_json` snapshot diff then catches (R-5: discard) |

See [config-reference.md](config-reference.md) for the seeded defaults.

---

## `model_config_changes`

**M-rail knob-change log (fit-challenger PR-M, LLD §5.1)** — one row per `database.set_config()` call, appended **in the same transaction** as the `model_config` update, so the log and the value can never disagree. `set_config` is the single write funnel: `PUT /api/admin/config/<key>` (source default `"admin-api"`, optional body `source` ≤64 chars) and `scripts/set_knob.py` (`source='operator'` via the route; `'operator-local'` in `--local` mode) both go through it. Unknown keys still `KeyError` with no change row. Operator telemetry, not analytics — the M2 readout (`scripts/bakeoff_readout.sql` §1) reads it to censor measurement windows at logged knob-change timestamps (PLAN-v2 R-5).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `key` | str | the `model_config` key |
| `old_value` | float, nullable | value before the write; NULL on a first logged write |
| `new_value` | float | |
| `changed_at` | str | ISO UTC |
| `source` | str, nullable | `'operator'` \| `'admin-api'` \| `'operator-local'` \| `'unspecified'` \| free-form ≤64 chars |

Index: `ix_model_config_changes_key` on `(key, changed_at)`.

---

## `wrapped_events` — **FROZEN (analytics P0 cutover)**

Legacy event stream that powered the "Fantasy Trade Wrapped" recap. `event_type` ∈ `swipe | trade_match | trade_accepted | trade_declined | tier_save | ranking_reorder | league_sync`.

**Zero writes since the analytics P0 cutover** ([ADR-007](adr/adr-007-first-party-analytics-experimentation.md), LLD §6.4): all five writers now route through `record_event()` into `user_events` (`league_sync` renamed to the live `league_synced`; `tier_save` also joined `_RANK_STREAK_EVENTS`, so tier saves now advance the ranking streak). The cutover instant lives in `model_config` key `analytics.wrapped_cutover_at` (epoch seconds; read via `get_wrapped_cutover_iso()`). Retained read-only for pre-cutover history: `load_league_activity()` unions `wrapped_events.created_at < cutover` with `user_events.occurred_at >= cutover` (zero overlap by construction). Do not add writers.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id`, `league_id` | str | |
| `season` | int | default 2026 |
| `event_type` | str | |
| `payload_json` | JSON text | opaque |
| `created_at` | str | |

---

## `user_events`

Append-only log of meaningful user actions. Hot reads use the denormalized `users.last_*_at` columns instead — see `record_event()` for the dual-write.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str, indexed | |
| `event_type` | str | see taxonomy below |
| `occurred_at` | str | ISO UTC |
| `league_id`, `session_id` | str | `session_id` is a 77-character domain-separated analytics digest; never a bearer token. |
| `device_type` | str, nullable | `iphone` / `ipad` / `macos` / `android` (mobile's `X-Device`) / `web` / `extension`, or NULL. **`overhaul_generation_completed`, `overhaul_batch_reconciled` and `win_now_objective_selected`** resolve it in `backend/client_device.py` (`event_device_type`): the `X-Device` header, stripped, else `X-Source` (lowercased) if it is `web` or `extension`, else **NULL**. Every other writer (the ingest, and server events that spread `g.device_info`) stores `X-Device` as sent, else NULL. NULL means no client identified itself, never another client's name (G-068 rule, extended to these stamps by head-eng 2026-10-31). Before that fix the three events stored `web` whenever `X-Device` was absent, which meant web *or* unidentified. analytics-lead's read-only prod count (2026-10-31) found none stored that way: 5 `overhaul_generation_completed` rows, all `iphone`, and 0 of the other two. So the pre-fix reading applies to no row. No backfill. |
| `os_version`, `app_version` | str | |
| `source` | str, nullable | Which writer produced the row. **Client values** (only via `POST /api/events`): `mobile` / `web` / `extension` (`extension` is accepted and has 0 rows today). **Server values** (`record_event()`, never via `/api/events`): `api` / `server` / `calc_queue` / `shop_send`. There is no `cron`. Ingest resolves it in order (`_resolve_event_source` in `backend/analytics_ingest.py`): an `X-Source` header in the client set, else body `source` in the client set, else body `platform` `web`/`extension`, else `mobile` when an `X-Device` header is present (only the mobile SDK sends one), else **NULL**. NULL means no client identified itself (from the G-068 fix, 2026-10-31, on), never another client's name. A claimed `api`/`server`/`calc_queue`/anything else, by header or body, falls through. **Pre-fix rows:** before the fix a missing header landed `mobile`, so web's `sendBeacon` page-hide flushes were filed under `mobile`. Read pre-fix rows with `platform='web'` as web whatever their `source`. No backfill was run. |
| `props` | JSON text | event-specific extras |
| `event_id` | str, unique (nullable) | client-generated UUID — idempotent retries / dedup ([tracking plan v2 §S1](business/analytics/2026-07-17-tracking-plan-v2.md)) |
| `device_id` | str, indexed | stable per-install anon id (`dev_` + UUID) — pre-signin attribution |
| `platform` | str | `ios` / `web` / `extension` / `server` |
| `screen` | str | screen/view the event fired from |
| `client_ts` | str | client wall-clock ISO; `occurred_at` stays server receive time |
| `experiments` | JSON text | `{exp_key: variant}` snapshot of active assignments at event time |
| `country` | str | ISO-3166 alpha-2, stamped at ingest from a CDN geo header (`CF-IPCountry` / `X-Country-Code`) only — never derived from or stored with raw IP; NULL when no header (bare Render today) |

Indexes: `(user_id, occurred_at)`, `(event_type, occurred_at)`, **full** unique `event_id` (`ix_user_events_event_id` — NULLS-DISTINCT on both dialects, so unlimited server-fired NULL rows coexist; conflict-ignore inserts must target it *without* `index_where`), `(device_id, occurred_at)` (`ix_user_events_device_occurred` — replaced the single-column `ix_user_events_device_id`, dropped at the analytics P0 migration).

The envelope columns (`event_id` … `experiments`) are nullable and only populated by `POST /api/events` (client batches, `insert_client_events()`); server-fired `record_event()` rows leave them NULL. Pre-auth client events store `user_id = 'device:<device_id>'` — resolve through `identity_links`.

**`platform = 'server'`** on server-fired rows whose emitter passes `record_event(..., platform="server")`. Since referral loop D-1 (2026-10-15) these are `invite_landing_opened` and `invite_landing_cta`; every other server-fired row still leaves `platform` NULL. The same two emitters pass `touch_user=False`, so their row is the only write: no `users` denorm bump (`last_active_at`, `events_count`, pointer columns) and no streak step. Their `user_id` is the referrer of the referrals row the invite id `t` names (any status); with no row, the user a legacy `ref` resolves to; else `'system:invite'`.

**event_type taxonomy** (registry: `backend/analytics_taxonomy.py` — client and server namespaces are disjoint, asserted at import):
- Session: `signup`, `login`, `logout`, `app_open`
- Ranking: `trio_swipe`, `tier_save` (streak event since the P0 cutover; `props.via` ∈ `tiers`/`quickset`), `ranking_complete_first_time`, `ranking_method_changed`, `ranking_reorder` (streak event since #152), `anchor_answered` (streak event since #152), `quickset_completed` (`position, players_placed, duration_ms, skipped` — fires per `via:'quickset'`-tagged tier commit, NOT per completed position; dark until the 2026-08-24 mobile fix first sent the tag, and current clients pass neither `duration_ms` nor `skipped` → null; see the [2026-08-24 addendum](business/analytics/2026-08-24-quickset-via-gap.md)), `quickrank_completed` (`position, players_ranked, duration_ms, skipped`), `swipe` (cutover twin of the legacy wrapped writer: `count, scoring_format`). Streak-qualifying set = `_RANK_STREAK_EVENTS` in `backend/database.py`: `trio_swipe`, `tier_save`, `ranking_complete_first_time`, `anchor_answered`, `ranking_reorder` — also the event set the "Ranks" leaderboard counts.
- Trade: `match_viewed`, `match_swiped`, `trade_proposed` (`props.decision` ∈ `like` | `send`; `send` = a #531 Shop send's Elo half, one per `trade_decisions` `send` row, D-210), `counter_sent`, `trade_accepted`, `trade_declined`, `trade_ratified`, `trade_match` (cutover twin: `match_id, partner_id, give, receive`), `trades_generated` (`count, gen_ms, engine_version, lanes`; `engine_version` ∈ `v1` / `v2` / `v3` / `value_core`, and a value-core job sends `lanes: {}`), `calc_trade_evaluated` (`verdict, asset_count, mode` — WAT north-star input; fires for pre-auth `device:` identities too), **`sleeper_send_succeeded`** (P0-7, 2026-08-11 — `give_n, receive_n, pick_n, from_deck, transaction_id`; `source:"api"`, `league_id` set; fired by `_record_send_success` on a successful `POST /api/trades/propose`. **Server-fired only** — it is the north-star SEND leg (`WAT_LIVE`, funnel stage 8, `FEATURE_VERTICALS["send_in_sleeper"]`) and a client-forgeable success would sit next to `trade_ratified`. The counterparty's user id deliberately never rides in props. Its two siblings `sleeper_send_attempted` / `sleeper_send_failed` are **client**-fired and, like every client event, are documented via `analytics_taxonomy.py` + the [P0-7 addendum](business/analytics/2026-08-11-p0-7-addendum.md) rather than in this list — the same treatment `guide_*` and `draft_room_*` got)
- Engagement: `push_sent`, `push_opened`, `notif_pref_changed`, `league_synced`, `wrapped_viewed`, `feedback_submitted`, `asset_pref_added`, `asset_pref_removed`
- API observability (flag `obs.api_events`, `backend/api_observability.py`): `api_call` (one outbound external HTTP call) and `api_request` (one inbound `/api/*` request). Written under the constant `user_id = 'system:api'` (never a real user; the session user rides in `props.user` on inbound rows), `platform = 'server'`, `screen` = `{service}.{endpoint}` / route pattern. Prop specs: `OBS_EVENT_PROPS` in `backend/analytics_taxonomy.py`. Successes are 1-in-N sampled (`props.sample_n`); errors always full. Aged out after `FTF_OBS_RETENTION_DAYS` (default 30) — the only `user_events` rows with a retention purge.
- Client-fired (via `POST /api/events` only, allowlisted in `ALLOWED_CLIENT_EVENTS` in `backend/analytics_taxonomy.py`): see [cross-client-invariants.md](cross-client-invariants.md) — the allowlist is a cross-client contract.

---

## `identity_links`

Stitches pre-auth `device:<device_id>` `user_events` rows to the signed-in identity ([tracking plan v2 §S1](business/analytics/2026-07-17-tracking-plan-v2.md)). Written idempotently by `link_identity()` on every successful sign-in that carries a `device_id` (body or `X-Device-Id` header): `/api/extension/auth`, `/api/auth/apple`, `/api/auth/google`, `/api/session/demo`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `device_id` | str | `dev_` + UUID per install |
| `sleeper_user_id` | str | user-keyed identity (demo ids and synthetic `acct_…` working keys land here too); null when unknown |
| `account_id` | str | `acct_…` anchor when the sign-in was provider-backed; null otherwise |
| `linked_at` | str | ISO UTC |

Indexes (analytics P0, LLD §3.2): `(device_id, linked_at)` (`ix_identity_links_device_linked` — new name on purpose: `CREATE INDEX IF NOT EXISTS` would silently no-op on the old single-column name; that old `ix_identity_links_device` is dropped by the migration) and `sleeper_user_id` (`ix_identity_links_user`). Code-enforced CHECK in `link_identity()`: at least one of `sleeper_user_id`/`account_id` non-null.

---

## `device_tokens`

Expo push tokens. Composite uniqueness via `device_token` PK + indexed `user_id`. Re-signing in on the same device refreshes `last_seen_at`.

| Column | Type | Notes |
|---|---|---|
| `user_id` | str, indexed | |
| `device_token` | str PK | |
| `platform` | str | `ios` / `android` |
| `created_at`, `last_seen_at` | str | |

---

## `sleeper_credentials`

⚠️ Flagged-beta ("Send in Sleeper", `trade.send_in_sleeper`). Encrypted Sleeper write tokens — one row per FTF `user_id`. Written by `upsert_sleeper_credential`; read/deleted by `get_sleeper_credential` / `delete_sleeper_credential`. Crypto lives in `backend/sleeper_write.py` (Fernet, `SLEEPER_TOKEN_KEY`); this table never holds plaintext.

| Column | Type | Notes |
|---|---|---|
| `user_id` | str PK | FTF user_id (one Sleeper link per user) |
| `sleeper_user_id` | str | Linked Sleeper account (from the JWT `user_id` claim) |
| `token_encrypted` | text | **Fernet ciphertext** of the Sleeper JWT — never plaintext, never logged |
| `expires_at` | str | ISO UTC of the JWT `exp` (365-day token); drives proactive reconnect |
| `created_at`, `updated_at` | str | |

Interim home; folds into the auth epic's `linked_sources` when that lands.

**Deleting a row ends roster-move consent.** `delete_sleeper_credential(user_id, *, withdrawn_via)` deletes the row and, in the same transaction, appends a `platform_write_consents` withdrawal for every open Sleeper grant (`withdrawn_via` is required: `disconnect` | `credential_expired` | `credential_rejected`). Server callers go through `server._drop_sleeper_credential`. A link that changes the stored credential (`POST /api/sleeper/link` with another token or another Sleeper user) ends any open grant first, as `relink` (legal R28.26 2f); a replay of the stored token withdraws nothing. Account deletion deletes both consent tables outright instead (R15.8 D12).

---

## `platform_write_consents`

D1 free-agent moves ([contract](plans/sleeper-fa-write/contract.md); legal R15.3; flag `sleeper.send_add_drop`). The user's authorization for Fleeced to make roster moves in their platform league, and every end of it. **Append-only:** rows are inserted, never updated or deleted (except by account deletion). A grant is one row; ending it is a new `withdrawal` row whose `refers_to` names the grant. Never holds a token or credential. Written by `record_platform_write_grant` (the move route, committed before any platform call) and `withdraw_platform_write_grants` (Settings, disconnect, credential expiry or rejection); read by `active_platform_write_grant`.

**Credential deletion withdraws.** `delete_sleeper_credential` and (D1 Update 1) `delete_mfl_credential` each append a withdrawal for every open grant of their platform in the same transaction (`withdrawn_via` `disconnect` | `credential_expired` | `credential_rejected`), so a reconnect always means re-consent. MFL grants are bound to the lowered `mfl_username`.

**Validity is computed at read time:** the latest grant for (user, platform, `platform_user_id`) is valid while its `copy_version` equals the server's current one (`fa_move_copy.CURRENT_CONSENT_VERSION`), no withdrawal refers to it, and now < `expires_at`. Moves never extend it. Keyed by user and platform account, never by league (R15.8 D11).

| Column | Type | Notes |
|---|---|---|
| `consent_id` | str PK | uuid4 hex |
| `kind` | str | `grant` \| `withdrawal` |
| `refers_to` | str | Withdrawals: the grant's `consent_id` |
| `user_id` | str | FTF user id (indexed with `platform`) |
| `platform` | str | `sleeper` \| `mfl` \| `espn` (required) |
| `platform_user_id` | str | The platform account the moves are made as (Sleeper: the credential's `sleeper_user_id`) |
| `league_scope` | str | Grants: always `all_linked` (per account, R15.8 D11) |
| `copy_version`, `locale` | str | Grants: the text shown, e.g. `sleeper-roster-moves-v1` / `en-US`; the words live in `backend/fa_move_copy.py` under that version |
| `consented_at`, `expires_at` | str | Grants: server UTC; `expires_at` = `consented_at` + 7 × 24 h |
| `client_platform`, `app_version` | str | Grants: the `X-Device` / `X-App-Version` headers |
| `trigger_attempt_id` | str | Grants: the `attempt_id` of the move the tick was given for |
| `withdrawn_at` | str | Withdrawals: server UTC |
| `withdrawn_via` | str | Withdrawals: `settings` \| `disconnect` (the user's own choice) \| `credential_expired` \| `credential_rejected` \| `relink` (side effects) |
| `recorded_at` | str | Row insert time, server UTC |

User-keyed: deleted with the account and included in the export (`accounts._ADDITIONAL_PRIVATE_TABLES`).

---

## `platform_write_moves`

D1 free-agent moves. The record of each move Fleeced sent to a platform for the user (legal R15.3). **Append-only, two rows per move** under the client's `attempt_id`: phase `sent`, written **before** the platform call, then phase `result`. Unique on (`user_id`, `attempt_id`, `phase`), so one tap can never send twice; the id is opaque and only unique per user (another user's identical id is a different move); a repeat of an `attempt_id` replays the `result` row's `response_json`. A move refused before the write (no consent, roster full, player taken, …) writes no row. Never holds a token. `sent` rows are written by `claim_platform_write_move` (the locked block check + insert), `result` rows by `record_platform_write_move`; read by `platform_write_move_rows` (idempotency) and `recent_platform_write_moves` (the double-move block: a `sent` row with no result or `result = 'unknown'` under 15 minutes old, or a pending claim under 24 h, blocks a new move for that player; the block check and the `sent` insert run in one transaction under a Postgres advisory lock on (user, league, add player), `database.claim_platform_write_move`, so the block is atomic; on SQLite, local dev only, a post-insert re-read by lower `id` settles a race instead).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `attempt_id` | str | Client id, one per tap: opaque, 8–64 of `[A-Za-z0-9._-]` (UUID-shaped, never parsed as one); joins the `fa_move_*` events |
| `phase` | str | `sent` \| `result` |
| `user_id` | str | FTF user id (indexed with `league_id`) |
| `platform` | str | `sleeper` \| `mfl` \| `espn` |
| `platform_user_id` | str | The account the move was made as |
| `league_id` | str | |
| `consent_id` | str | The grant that covered it |
| `move_kind` | str | `add` \| `claim` |
| `add_player_ids`, `drop_player_ids` | text | JSON lists of FTF (Sleeper) player ids |
| `faab_bid` | int | Claims on FAAB leagues |
| `sent_at` | str | Server UTC, taken before the platform call |
| `result` | str | `result` rows: `accepted` \| `partial` \| `rejected` (the platform refused) \| `error` (nothing done: not sent, token refused, unconfigured) \| `unknown` (outcome unknown; never retried) |
| `status` | str | `result` rows on a 200: `complete` \| `pending` (a claim) |
| `platform_transaction_id` | str | When the platform returns one |
| `error_code` | str | `result` rows on a refusal: the route's code |
| `response_status`, `response_json` | int, text | `result` rows: the HTTP status and body answered |
| `recorded_at` | str | Row insert time, server UTC |

User-keyed: deleted with the account and included in the export (`accounts._ADDITIONAL_PRIVATE_TABLES`).

---

## `espn_credentials`

ESPN league linking (`espn.link`, [plan](plans/espn-league-linking-plan-2026-07-11.md)). Encrypted ESPN session cookies for private-league reads — one row per FTF `user_id`. Written by `upsert_espn_credential`; read/deleted by `get_espn_credential` / `delete_espn_credential`. Crypto reuses `backend/sleeper_write.py`'s Fernet helpers (same `SLEEPER_TOKEN_KEY` — one credential-encryption key per deployment).

| Column | Type | Notes |
|---|---|---|
| `user_id` | str PK | FTF user_id (one ESPN cookie pair per user) |
| `swid` | str | Braced GUID — doubles as the user's ESPN member id in league payloads; plaintext. Stored **as captured** (braced or bare, any case); platform sign-in's D6 conflict check compares it through `accounts.platform_subject` (braced, upper-cased) on both sides |
| `espn_s2_encrypted` | text | **Fernet ciphertext** of the `espn_s2` cookie — never plaintext, never logged |
| `expires_hint_at` | str | ISO UTC guess (~1yr community consensus; undocumented). NULL = unknown — 401s drive reconnect |
| `verified_at` | str | ISO UTC of the last live authenticated ESPN read that PROVED this pair (credential-honesty fix, 2026-08-12). Means EXACTLY ONE THING: the **server** observed a successful **authenticated** read using this pair — never "the client captured cookies", "the user looked signed in", or "ESPN answered 200". Stamped by both `/api/espn/link` store paths; the credential-only path proves it via `server._espn_verify_credential` (authenticated read of a linked private league, else a fan-profile probe that returned account data — result asserted, not just exception-free). **Identity binding (#321, 2026-08-16):** since this release the stamp additionally implies the pair's SWID passed the membership assertion (owns the caller's bound team, or the check was conclusively inconclusive — zero-false-reject posture); a conclusive mismatch discovered later (team-binding step, re-sync) NULLs the stamp in place (`clear_espn_credential_verification`, row kept). **One-time invalidation migration (2026-08-16, `_evict_prerelease_espn_verified_stamps`):** every stamp `< 2026-08-17T06:00:00+00:00` (the release cutoff) was nulled at deploy — **no pre-identity-binding stamp is identity-trustworthy** — so NULL now also means "evicted pending an identity-bound re-sign-in", not only "never proven". NULL → `GET /api/espn/link` reports not connected. **Do not widen:** a device-reported "looks connected" signal needs its own column |
| `created_at`, `updated_at` | str | |

Interim home; folds into the auth epic's `linked_sources` when that lands.

---

## `platform_league_bindings`

Per-user binding for linked ESPN / MFL / Fleaflicker leagues (2026-11-11, [design](plans/platform-league-binding/design.md)): "this app user manages this team in this league". The `leagues` row and `league_members` stay one shared copy per league; before this table "my team" was the shared `leagues.espn_my_team_id` / `platform_my_team` (last linker wins), so a league-mate's link rebound or unlisted the first user. Written **only** by that user's own link (`upsert_espn_league` / `upsert_platform_league`, same transaction as the row) and by the boot backfill; read **only** through `get_platform_binding(user_id, league_id, platform)` ("my team" — no row = not the user's league, fail closed) and `platform_bound_teams(league_id)` (every bound team → its earliest binder, the id `league_members` carries). Pinned by `test_platform_league_binding.py::test_binding_columns_have_one_reader`.

| Column | Type | Notes |
|---|---|---|
| `user_id` | str PK | FTF user_id |
| `league_id` | str PK | `leagues.sleeper_league_id` (platform-native id). Index `ix_plb_league` |
| `platform` | str | `'espn'` \| `'mfl'` \| `'fleaflicker'` |
| `team_id` | str | Native team id as text (ESPN teamId, MFL franchise id `"0001"`, Fleaflicker team id) |
| `source` | str | `'link'` (the user's own link / re-sync) \| `'backfill'` |
| `created_at` | str | Kept on re-link; orders co-owner labels |
| `updated_at` | str | |

**Backfill** (`backfill_platform_league_bindings`, `_migrate_db` every boot, idempotent): only leagues with no binding row yet; binds the league's single app-user `league_members` row to the legacy team column (the last link's own pair); zero or several app-user members, a null team, or (ESPN) the candidate's own SWID labelling another team → nothing (that user re-links). `INSERT … ON CONFLICT DO NOTHING`; never writes `leagues` / `league_members`.

User-keyed: deleted with the account and exported (`accounts._ADDITIONAL_PRIVATE_TABLES`). On deletion a platform `leagues` row the user created is handed (`leagues.user_id`) to the earliest surviving binder instead of deleted.

---

## `mfl_credentials`

MFL authenticated linking (#177, `mfl.auth_link`). Encrypted MFL session cookies — one row per FTF `user_id` who signed in via `POST /api/mfl/auth-link`. The user's **password is never stored** (transient, single MFL login call); what's kept is the `MFL_USER_ID` cookie MFL returns. Written by `upsert_mfl_credential`; read/deleted by `get_mfl_credential` / `delete_mfl_credential`. Crypto reuses `backend/sleeper_write.py`'s Fernet helpers (same `SLEEPER_TOKEN_KEY`); if the key is absent the route falls back to session-only storage and this table stays empty.

| Column | Type | Notes |
|---|---|---|
| `user_id` | str PK | FTF user_id (one MFL link per user) |
| `mfl_username` | str | MFL login handle — identifier only (for "connected as" display), not a secret. Stored as typed; platform sign-in's D6 conflict check compares it trimmed + lower-cased on both sides |
| `cookie_encrypted` | text | **Fernet ciphertext** of `MFL_USER_ID=<value>` — never plaintext, never logged |
| `year` | int | Season the cookie was minted for |
| `created_at`, `updated_at` | str | |

Interim home; folds into the auth epic's `linked_sources` when that lands.

---

## `accounts`

Identity-anchor layer above the app's working key (`sleeper_user_id`) — account-auth plan P2 (docs/plans/account-auth-plan-2026-07-11.md). One row per durable account; provider identities hang off it via `linked_identities`. Managed by `backend/accounts.py` (`find_or_create_account`, `bind_sleeper_user`, `delete_user_data`).

| Column | Type | Notes |
|---|---|---|
| `account_id` | str PK | Opaque hex id (`secrets.token_hex(16)`) |
| `sleeper_user_id` | str | Bound Sleeper source — NULL until first bind (account-only users, P2.6, stay NULL and work under the derived `acct_<account_id>` key; synthetic keys are never bound here). Binding is **sticky**: never silently rebound; a conflicting bind attempt is refused (see `bind_sleeper_user`) |
| `created_at` | str | ISO UTC |
| `email` | str | Plaintext, normalized lower/trim — **dark behind `auth.email_capture` (default off)**; per [email-capture spec](business/product/2026-07-17-email-capture-spec.md). NULL until the flag + capture UI + privacy-policy flip ship together. Deleted with the row (`delete_user_data`) |
| `email_source` | str | `'apple'` \| `'user'` — how the address arrived |
| `email_consent_at` | str | ISO UTC, stamped at capture (consent to product updates + research outreach) |
| `email_unsubscribed_at` | str | ISO UTC — set on unsubscribe/STOP; never send when set |

---

## `linked_identities`

One row per provider identity. Keyed on the provider's stable `sub` claim — **never** on email (Apple only returns email on first authorization). Since platform sign-in (2026-10-26) a proven ESPN/MFL team claim at `POST /api/entry/platform` also anchors an account here (`accounts.PLATFORM_PROVIDERS`; deliberately outside `accounts.PROVIDERS`, which stays the Apple/Google `/api/auth/*` set). No CHECK constraint, so no DDL.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `account_id` | str, not null | → `accounts.account_id` |
| `provider` | str, not null | `'apple'` / `'google'` / `'espn'` / `'mfl'` |
| `provider_subject` | str, not null | Provider's stable `sub`; unique per provider (`uq_linked_identity`). `espn`: the canonical braced SWID, upper-cased. `mfl`: the MFL login username, trimmed and lower-cased (first controller wins — the row never moves) |
| `email_hash` | str | SHA-256 hex of the normalized provider email; raw email is never stored |
| `linked_at` | str | ISO UTC |

---

## `sessions`

**Teardown 06-03 P3 (W3B), flag `auth.persistent_sessions`.** Durable layer under `server.py`'s in-memory session dict. Rows exist **only for verified sessions** (Sleeper-JWT proof or Apple/Google anchor) — username-only unverified sessions deliberately stay memory-only so their 4h idle TTL + restart loss keeps bounding the impersonation/squatting window. On a memory miss the server rebuilds the live session from this row (rolling 90-day idle expiry, enforced at read time and purged by the 5-min cleanup loop). Rows are deleted on sign-out, account deletion, `acct_*`→Sleeper working-key migration (link-sleeper), test-user teardown, and when `/api/session/init` re-points a token at a different user. Flag off: no rows are written or read.

| Column | Type | Notes |
|---|---|---|
| `token_hash` | str PK | **SHA-256 hex of the bearer token** — the raw token is never stored (a DB leak must not yield live credentials) |
| `user_id` | str, not null | Sleeper user id or `acct_<account_id>` working key. Indexed (`ix_sessions_user`) for the delete-all-for-user eviction paths |
| `account_id` | str | → `accounts.account_id` when the session is account-anchored |
| `verified_via` | str | `'sleeper'` / `'apple'` / `'google'` / `'mfl_login'` / `'espn'` / `'review'` — re-stamped onto the rebuilt session (a `'review'` row only while its seat is still configured) |
| `account_only` | int | 0/1 — 1 = `acct_*` session with no Sleeper source (rebuilds as the empty-sentinel-league account session) |
| `username` | str | Snapshot for rebuild; falls back to the `users` profile when null |
| `display_name` | str | Snapshot for rebuild |
| `created_at` | str, not null | ISO UTC |
| `last_seen_at` | str, not null | ISO UTC — heartbeat-refreshed (throttled to ≥10 min between writes); drives the rolling 90d expiry |

---

## `shared_packages`

**Teardown S7 PRD-01 follow-up (W3B), flag `growth.share_landing`.** Landing objects for arbitrary shared trade packages (`POST /api/share/package` → `/s/p/<short_id>` + `/og/p/<short_id>.png`) — calculator builds and liked-but-unmatched trades, which have no `trade_matches` row to share. **Retention:** rows are kept indefinitely (share links shouldn't rot); `created_at` is recorded so a future sweep can prune. **Privacy note for the operator:** the landing page is public-by-URL and shows only the player ids the sharer chose; `user_id` is stored server-side for rate limiting/abuse tracing and is never rendered.

| Column | Type | Notes |
|---|---|---|
| `short_id` | str PK | URL token (`secrets.token_urlsafe(6)`, 8 chars) |
| `user_id` | str, not null | Sharer. Indexed (`ix_shared_packages_user`) — feeds the 20/hour rate limit |
| `give_ids` | text, not null | JSON `list[str]` of player ids (≤5) |
| `receive_ids` | text, not null | JSON `list[str]` of player ids (≤5) |
| `created_at` | str, not null | ISO UTC |
| `value_snapshot` | text, nullable | The share-time value snapshot (models-lead K-a2; see [value_snapshot](#value_snapshot-share-time-value-json) below). Written once, by `POST /api/share/package`, only when the body carries `scoring_format`; there's no league, so only generic picks price. NULL = the card draws no value bar. Added in place by `_migrate_db` (`migration_cols`), no default, no backfill: every older row reads NULL. **Anonymized with the row:** it holds values, labels and the date only, so account deletion's `user_id` → placeholder rewrite leaves nothing personal |

---

## `trade_share_tokens`

**Build O8 (2026-10-20), minted under flag `growth.share_landing`.** The only way `/s/trade/<token>` and `/og/trade/<token>.png` reach a `trade_matches` row. Those routes used to take the sequential `trade_matches.id`, so walking the ids exposed every mutual match. `POST /api/share/trade` mints a row for a party to the match; the mint is idempotent per (match, sharer), so each party holds at most one live token per match (on Postgres a per-user advisory lock serialises mints; on SQLite a concurrent race can leave two, which is harmless). **Retention:** no TTL; a link lives until `revoked_at` is set, the match row is gone, or the sharer deletes their account (`accounts.delete_user_data` deletes rows by `created_by`). Created by `metadata.create_all` on fresh and existing databases, like `shared_packages`. **Privacy:** `match_id` and `created_by` never leave the server — not in a URL, a response or a rendered page; the token is a bearer secret. The app never logs a token; the host's request log records request paths, so `/s/trade/<token>` and `/og/trade/<token>.png` requests carry it there (`docs/runbook.md` § Trade share links).

| Column | Type | Notes |
|---|---|---|
| `token` | str PK | `secrets.token_urlsafe(16)`: 22 URL-safe chars, 128 bits |
| `match_id` | int, not null | `trade_matches.id` (no FK, like the other match-keyed tables). Indexed (`ix_trade_share_tokens_match`) |
| `created_by` | str, not null | Sharer's session `user_id`. Part of `ix_trade_share_tokens_creator (created_by, created_at)`, the 30/hour mint-limit count |
| `created_at` | str, not null | ISO UTC mint time |
| `revoked_at` | str, nullable | ISO UTC; NULL = live. Set it to revoke a link (it then gets the generic expired page). Nothing in v1 writes it; see `docs/runbook.md` § Trade share links |
| `value_snapshot` | text, nullable | The share-time value snapshot (models-lead K-a2; see below). Written once, on a NEW token, by `POST /api/share/trade`: priced on the sharer's side (the lists swap for user_b), in the league's format, with the league's owned picks. A re-share returns the token with the snapshot it was minted with; a token minted before the column existed stays NULL. NULL = no value bar. Added in place by `_migrate_db` (`migration_cols`), no default, no backfill. Deleted with the row when the sharer deletes their account; exported with the user's other `trade_share_tokens` columns (only `token` is omitted) |

### `value_snapshot` (share-time value JSON)

The og share card (`/og/trade/<token>.png`, `/og/p/<short_id>.png`) and its share page draw the value bar **only** from this snapshot; a view never prices (`server._value_bar_from_snapshot`). Written by `server._share_value_snapshot` from Mode A consensus only: `_consensus_verdict` (the call `POST /api/trade/evaluate` makes) in market stud-tax mode. It is NULL (K-a6) when any asset can't be priced, a side is empty or values at 0 or less, or the computation raises. Shape (`v` 1):

| Field | Meaning |
|---|---|
| `v` | `1`, the shape version |
| `favors` | `give` \| `receive` \| `even`, oriented to the sharer: `receive` = the YOU GET column has more value |
| `firsts` | the gap in generic Mid 1sts (`gap.firsts`, non-negative): the fill length, and the "≈ 1.4 Mid 1sts" label |
| `label` | `gap.pick_equivalent.label` (e.g. "Early 2nd Round Pick"), or null when no single pick fits |
| `format` | `1qb_ppr` \| `sf_tep` |
| `league_id` | the match's league (trade shares); null for packages |
| `computed_at` | ISO UTC mint time; the card's date is its UTC date |
| `second_in_firsts` | Mid 2nd / Mid 1st over the generic-pick values at mint: where the ±2nd ticks go. Required, a number with 0 < x < 1; there is no default fraction, so a snapshot without a valid one is malformed and draws no bar |
| `pool.snapshot` | `roster_snapshot`'s `vsn1` for (format, league): a hash of the consensus seed and the league's pick rows that priced it |
| `pool.version` | the pricing that produced it: `evaluate-mode-a/<stud-tax mode>/<pick-pricing mode>`, today `evaluate-mode-a/market/market_slots` |

**Never stored:** a member's board or rankings, client-sent values, player values, package totals or `gap.value` points, usernames or user ids, player ids.

---

## `notification_prefs`

Per-user push notification preferences. Buckets (`trade_matches` / `weekly_digest` / `reengagement`) map kinds → user-facing toggle in `get_pref_bucket()` in the push dispatcher.

| Column | Type | Notes |
|---|---|---|
| `user_id` | str PK | |
| `trade_matches` | int | 0/1, default 1 |
| `weekly_digest` | int | 0/1, default 1 |
| `reengagement` | int | 0/1, default 1 — served/persisted as **0** for users with no stored pref while `notif.reengagement_default_off` is on (teardown 05-04a: primer consent covers only transactional matches) |
| `quiet_hours_enabled` | int | 0/1, default 1 |
| `tz` | str | IANA, e.g. `America/New_York` (the default). While `notif.tz_sync` is on, session-init/register-device adopt the device's `X-User-TZ` header when the stored value is still the default and the header is a valid IANA tz; an explicit non-default value is never overwritten (teardown 05-01) |
| `updated_at` | str | |

---

## `notification_events_log`

Append-only log of pushes actually sent. Used for dedup ("don't send same kind twice in 1/30d") without scanning `user_events`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str | |
| `kind` | str | e.g. `new_match`, `winback_dormant` |
| `dedup_key` | str | e.g. `match_id`, week-stamp |
| `sent_at` | str | |

Index: `(user_id, kind, sent_at)`.

---

## `notification_queue`

Pushes deferred by quiet hours land here. The 8am cron tick collapses per-user rows into one summary push and clears them.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str, indexed | |
| `kind` | str | |
| `title`, `body` | str | |
| `data_json` | JSON text | original push payload |
| `dedup_key` | str | from `_send_typed_push` |
| `queued_at` | str | |
| `deliver_after` | str | ISO UTC timestamp when eligible |

---

## `app_feedback`

In-app feedback notes captured via the mobile FeedbackSheet and POSTed to `/api/feedback`. The mobile client keeps a local AsyncStorage copy too; this is the canonical record.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | server-side autoincrement |
| `client_id` | str UNIQUE | mobile's local id; load-bearing dedup key for retries |
| `user_id` | str, nullable | nullable — anonymous submission allowed |
| `username` | str | denormalized snapshot from session at submit time |
| `screen` | str, not null | e.g. `Trades` / `Tiers` / `Rank/Trios`; auto-filled by FAB, user-editable |
| `severity` | str, not null | `'bug'` / `'polish'` / `'idea'` — see cross-client-invariants.md |
| `text` | text, not null | the feedback content. **Unbounded in storage** — SQLAlchemy `Text` is `TEXT` in both SQLite and Postgres, neither of which enforces a length. The 1..8000-character bound is *application-level validation* in `POST /api/feedback` (`backend/server.py:FEEDBACK_TEXT_MAX`), not a column constraint, so rows written before 2026-08-22 or by any future path that bypasses the route are not limited by it. Raised 2000 → 8000 on 2026-08-22 |
| `app_version` | str | from `X-App-Version` header |
| `platform` | str | `ios` / `android` |
| `device_type` | str | from `X-Device` (`iphone` / `ipad` / `macos`) |
| `os_version` | str | from `X-OS-Version` |
| `client_created_at` | str | ISO timestamp from client (when user tapped Save) |
| `created_at` | str, not null | ISO timestamp from server (canonical) |
| `status` | str, nullable | operator-set lifecycle status; NULL reads as `'new'`. Vocabulary `new/planned/in_progress/fixed/shipped/declined` — see cross-client-invariants.md |
| `status_updated_at` | str, nullable | ISO timestamp of the last status change |
| `session_key` | text, nullable | sha256 hex of the `X-Session-Token` of the **unverified** session that sent the note (never the raw token; #360 QA P2-1). Set only for an existing, unverified session; NULL for verified-at-post, no-token and unknown-token notes. When that same session verifies in place (today only the Sleeper link; the MFL login and provider re-auth hooks are defensive, see `api-reference.md`), `attach_session_feedback` sets `user_id`/`username` on its still-anonymous notes and clears this column. If `/api/session/init` re-points the token at a different user, `detach_session_feedback` clears it on those notes instead, so they never attach (release-lead delta QA E). Omitted from account export |

Indexes: `idx_app_feedback_created_at`, `idx_app_feedback_user_id`.

---

## `bad_trade_flags`

"This is a bad trade" flags from the TradesHome swipe deck (feedback #85) — an engine-quality feedback loop, distinct from a pass (not interested): a flag means "the engine got this one wrong". Written by `POST /api/trades/flag`; reviewed by the operator via `GET /api/trades/flags/admin` to iterate on the trade-generation logic. Each row snapshots the card's package, counterparty, and engine telemetry at flag time (pulled from the live in-memory card when `trade_id` still resolves, else from client-echoed fallback values).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | server-side autoincrement |
| `dedupe_key` | str UNIQUE | `user\|league\|sorted(give)\|sorted(receive)` — one flag per user per package; idempotent-insert key (same pattern as `app_feedback.client_id`) |
| `user_id` | str, not null | the flagger |
| `username` | str | denormalized snapshot from session at flag time |
| `league_id` | str, not null | |
| `target_user_id` | str | counterparty on the card |
| `target_username` | str | denormalized snapshot |
| `give_player_ids` | JSON text, not null | flagger's give side |
| `receive_player_ids` | JSON text, not null | flagger's receive side |
| `scoring_format` | str | `'1qb_ppr'` / `'sf_tep'` — resolved server-side from the session |
| `trade_id` | str | ephemeral card id, correlation only (deck ids don't survive restarts) |
| `mismatch_score` | float, nullable | engine telemetry at flag time |
| `fairness_score` | float, nullable | 0–1 |
| `composite_score` | float, nullable | |
| `need_fit` | float, nullable | 0–1 (FB-96); NULL when flag off / not stamped |
| `partner_fit` | float, nullable | 0–1 (FB-47); NULL when not stamped |
| `basis` | str, nullable | `'divergence'` / `'consensus'` |
| `reason` | text, nullable | optional user free-text, ≤ 500 chars |
| `created_at` | str, not null | ISO timestamp from server (canonical) |

Indexes: `idx_bad_trade_flags_created_at`.

---

## Monetization platform foundation

Tables added 2026-07-17 (docs/plans/monetization/00-platform-foundation.md §2.1). All ship dark — no route writes them until `monetize.*` flags flip; the manual-grant admin routes can write dormant rows at any time. Managed by `backend/entitlements.py`.

## `entitlements`

Single source of truth for paid access. Writers: billing webhook projector, referral/group-unlock reward granting, manual-grant admin routes — never client receipts. Resolution is read-time (`expires_at` compared at query time).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `user_id` | str, not null, indexed | Working key (sleeper id or `acct_*`) |
| `account_id` | str, indexed | `accounts.account_id` when known — grants survive Sleeper re-links (resolution checks both) |
| `entitlement` | str, not null | `'pro'` \| `'ad_free'` (ads plan HLD §4) |
| `source` | str, not null | `apple_iap` \| `stripe` \| `founder_iap` \| `season_pass_iap` \| `league_pass_iap` (a league pass buyer's row, `ftf_league_*`) \| `promo_referral` \| `promo_group_unlock` \| `manual_grant` \| `trial` \| `rankset_purchase` |
| `product_id` | str | Store SKU (`ftf_pro_annual`, `ftf_season_pass_2026`, `ftf_founder`, …) |
| `status` | str, not null | `active` (default) \| `expired` \| `revoked` \| `refunded` — revoke/refund flip status, never delete |
| `starts_at` / `expires_at` | str | ISO UTC; `expires_at` NULL = perpetual (founder, manual perpetual) |
| `granted_by` | str | `'operator'` on manual grants; webhook event id otherwise. A `sandbox:` prefix (`sandbox:<event_id>`) marks a sandbox-lane row: production billing events never touch such rows, and sandbox events touch only them |
| `note` | str | Operator note on manual grants |
| `metadata` | JSON text | Store payloads (original_transaction_id, stripe sub id, referral id) |
| `created_at` / `updated_at` | str | ISO UTC |

## `paywall_previews`

The deck preview's consumption record (`backend/paywall_gate.py`, 2026-10-25). One row per never-entitled user, on a verified session, once a `/api/trades/generate` or `/status` response has served cards from their first deck while the paywall gate enforces. Warm-up and cron-built jobs never write it, and unverified sessions never do (R28.14). Created by `metadata.create_all` (both dialects); `window_trade_ids` also has a `_migrate_db` `migration_cols` row (additive, 2026-10-27). **Private:** deleted and exported with the account (`accounts._ADDITIONAL_PRIVATE_TABLES`, every alias; the export carries every column, `window_trade_ids` included).

| Column | Type | Notes |
|---|---|---|
| `user_id` | str PK | Working key (sleeper id or `acct_*`), the session user_id entitlements resolve by |
| `deck_key` | str, not null | The trade job's `job_id` whose preview page(s) were served: "the first deck" |
| `pages_served` | int, not null | Highest preview page served (1..`paywall_preview_pages`); only grows |
| `first_served_at` / `updated_at` | str, not null | ISO UTC |
| `window_trade_ids` | text (JSON list), nullable | P3-1 (2026-10-27): the trade ids of the deck's preview window (its first `paywall_preview_pages` × `trade_page_size` raw cards) at the last serve, sorted; rewritten when a later serve of the same deck sees a different window. The swipe / pass-reason check reads it only once the process no longer holds the deck (job evicted after 4 h, or a deploy). NULL on rows written before the column (read as an empty window); trade ids, not credentials |

## `subscription_events`

Append-only billing ledger — every RevenueCat/Stripe webhook lands verbatim before projection. `event_id` UNIQUE (`uq_subscription_event`) = idempotency on provider retries.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `source` | str, not null | `revenuecat` \| `stripe` \| `app_store_notification` |
| `event_type` | str, not null | `INITIAL_PURCHASE`, `RENEWAL`, `EXPIRATION`, `REFUND`, `checkout.session.completed`, … |
| `user_id` / `account_id` / `product_id` | str | As carried by the event (Stripe: from Checkout `metadata`) |
| `event_id` | str UNIQUE | Provider event id |
| `payload` | JSON text, not null | Raw event, never trimmed |
| `occurred_at` | str, not null | Provider timestamp (fallback: receipt time) |
| `processed_at` | str | NULL until the projector ran |
| `process_error` | str | `'ignored: unhandled event_type …'` for consciously-skipped types |

## `league_passes`

League pass bindings ([design](plans/monetization/league-pass/lld.md) §2.1, 2026-11-22; flag `monetize.league_pass`, dark). One row per binding of one buyer's annual subscription (or an operator comp) to one league. **Coverage is derived at read time, never stored per member** (`league_pass.covers`): this row, the buyer's live `entitlements` row with source `league_pass_iap` (comp: `comp_expires_at`), and current membership (`league_members` for Sleeper, `platform_league_bindings` for ESPN/MFL), capped at `total_rosters` + `league_pass_seat_allowance`. `status` is reporting state only. Written only by `backend/league_pass.py`. A re-point or rollover releases the row and inserts its successor. Account deletion releases the buyer's active row (`deleted`) and blanks the buyer ids on all their rows (`league_pass.release_for_deletion`); exported under `buyer_user_id`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `origin` | str, not null | `purchase` \| `comp` |
| `buyer_user_id` | str | Working key of the buyer; NULL for a comp and after the buyer's account deletion. Partial unique index `uq_league_passes_active_buyer` (one active row per buyer) |
| `buyer_account_id` | str | `accounts.account_id` when known; NULL as above |
| `product_id` | str | `ftf_league_annual`; NULL for a comp |
| `league_id` | str, not null | Platform-native league id (`leagues.sleeper_league_id`). Partial unique index `uq_league_passes_active_league` (one active row per league) |
| `platform` | str, not null | `sleeper` \| `espn` \| `mfl` |
| `status` | str, not null | `active` (default) \| `released` \| `ended` |
| `comp_expires_at` | str | ISO UTC; comp only |
| `show_buyer` | int, not null | 1 = the buyer opted in to being named to covered members (default 0) |
| `bound_at` | str, not null | ISO UTC; the re-point cooldown reads the buyer's latest non-rollover `bound_at` |
| `released_at` / `release_reason` | str | Set when the row stops being active: `repoint` \| `rollover` \| `transfer` \| `ended` \| `refund` \| `deleted` \| `admin` |
| `note` | str | Operator note on a comp |
| `created_at` / `updated_at` | str, not null | ISO UTC |

## `league_pass_intents`

The league a member chose before the purchase sheet (lld §2.2). The billing webhook binds from the user's newest unconsumed, unexpired row (`league_pass_intent_ttl_minutes`). Private: deleted and exported with the user (`accounts._ADDITIONAL_PRIVATE_TABLES`).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | autoincrement |
| `user_id` | str, not null | Working key of the would-be buyer |
| `league_id` / `platform` | str, not null | The chosen league |
| `product_id` | str, not null | The product offered (`ftf_league_annual`) |
| `created_at` / `expires_at` | str, not null | ISO UTC |
| `consumed_at` / `consumed_event_id` | str | Set when a billing event binds from it |

## `referrals`

Give-get program state (foundation §5). Fraud controls are structural: `uq_referral_pair` = one reward per unique referred user ever; league co-membership + activation gating enforced by the (future) reward writer.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `referrer_user_id` | str, not null, indexed | |
| `referred_user_id` | str, indexed | NULL until invitee identified |
| `league_id` | str, not null | The shared league, any platform (Sleeper, ESPN, MFL, Fleaflicker id as the clients know it). Indexed with `status` (`ix_referrals_league_status`) |
| `invite_token` | str UNIQUE | Carried by share-card deep links (`/join/<token>`) |
| `status` | str, not null | `pending` → `joined` → `activated` → `rewarded` \| `rejected` \| `expired` |
| `qualifying_event` | str | e.g. `'matchups_completed>=25'` |
| `reward_entitlement_id` | int | → `entitlements.id` |
| `created_at` / `joined_at` / `activated_at` / `rewarded_at` | str | Lifecycle timestamps |
| `opened_at` | str | Referral loop D-1 (FR-8). ISO UTC of the **first** human open of the join landing carrying this row's `invite_token` as `t`. First write wins (`COALESCE`). NULL until then |
| `last_opened_at` | str | ISO UTC of the latest human open of the join landing |
| `open_count` | int, `server_default 0` | Human landing opens, `COALESCE(open_count, 0) + 1` per open |
| `unfurled_at` | str | ISO UTC of the **first** link-preview fetch (iMessage, Slack, Discord, WhatsApp, …; an empty user agent counts). First write wins. Preview fetches never touch the three open columns |
| `share_token` | str, indexed (`ix_referrals_share_token`) | Referral loop L7 (§7.1, §7.6). The invite id in the link (`t`, `invite_id` in API bodies and event props): `secrets.token_urlsafe(9)`, 12 URL-safe chars. **= `invite_token` on a minted row**; on a group-chat **sibling** row it is the parent's id while the sibling's own `invite_token` is `<share_token>~<6 random>` (never emitted, never a link). "Joins per share" = rows grouped by `share_token`. NULL on rows written before L7, and **NULLed on the referrer's rows when the referrer deletes their account** (the link stops crediting; `uq_referral_token` keeps `invite_token`). A bearer id for a public link, so account export omits it (as `invite_token`) |
| `surface` | str | `InviteSurface` at mint: `league_home` \| `matches_empty` \| `trades_banner` \| `members_overlay` \| `notif_empty` \| `web_invite` (closed; `referral_ledger.INVITE_SURFACES`). A sibling copies its parent's |
| `attribution_method` | str | `token` (§7.4) \| `league_match` (§7.5); NULL while `pending` |

The four landing columns are written only by `record_referral_landing_open()`: one atomic `UPDATE … WHERE invite_token = :t` (served by `uq_referral_token`; no new index), from `GET /app/league/join/<id>` while `growth.referral_ledger` is on and `t` is well-formed, and only when the row's `league_id` is the path's league (`invite_status` valid or expired): a `t` pasted into another league's path never stamps the row, because the league-match fallback reads `opened_at`. A HEAD request writes nothing. Added through `_migrate_db`'s `migration_cols` as well as the table, so existing databases gain them on boot.

**The ledger (referral loop L7, PRD §7, §9; all behind `growth.referral_ledger`).** Writers, all in `backend/database.py` and driven by `backend/referral_ledger.py`: **mint** `create_referral_invite()` (`POST /api/invite/token`): one `pending` row, `referrer_user_id` = the session user, `invite_token` = `share_token` = the new id, `surface`, `created_at`. **Credit** at a NEW user's first session init (`referral_ledger.attribute_first_session`): `claim_referral()` is one conditional `UPDATE … WHERE id = :id AND referred_user_id IS NULL AND status = 'pending'` → `referred_user_id`, `status 'joined'`, `joined_at`, `attribution_method`; when the minted row is already claimed, `insert_referral_sibling()` adds the §7.6 sibling (`status 'joined'`, same referrer / league / `surface` / `created_at`, `share_token` = the parent's). `uq_referral_pair` keeps one row per (referrer, referred), and a referred user is credited at most once ever. **Activation** `activate_referral()`: `joined → activated`, `activated_at`, `qualifying_event` (`trade_proposed` \| `match_swiped`, stage 7 of `analytics_queries.FUNNEL_STAGES`), one conditional `UPDATE … WHERE status = 'joined'`. `expired` is derived on read (`created_at` + 30 d), never written. The ledger's server events, `referral_attributed` and `referral_activated` (owner = the referrer), are written with `platform = 'server'` and `touch_user=False`, like the D-1 landing events. Both new indexes are declared on the table and created by an explicit `CREATE INDEX IF NOT EXISTS` in `_migrate_db` (an existing table gets no new index from `create_all`); both dialects, idempotent.

## `affiliate_clicks`

Outbound affiliate click ledger; `subid` (UNIQUE) joins partner payout CSVs back to placement/user cohort. No PII in subids. Reconciliation columns written by `scripts/affiliate_reconcile.py` (affiliate LLD §7).

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str, indexed | NULL for DNT/anonymous clicks |
| `partner` | str, not null | `underdog` \| `draftkings` \| `fanduel` \| `fanatics` \| `caesars` \| … |
| `placement` | str, not null | `web_bestball_card`, `web_offers_hub`, `ext_player_overlay`, `ios_bestball_card`, … |
| `subid` | str UNIQUE | Passed to the partner link |
| `clicked_at` | str, not null | |
| `converted_at` / `payout_cents` / `reconciled_at` | str / int / str | Reconciliation write-back (nullable) |

## `rank_sets`

Rankings-marketplace sets (docs/business/product/2026-07-17-rankings-marketplace-plan.md). Format-agnostic by schema: `set_type` declares the benchmark family. Published versions are immutable — re-publishing bumps `version`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `owner_user_id` | str, not null, indexed | Contributor's working key |
| `owner_type` | str, not null | `'user'` (default) \| `'publisher'` |
| `set_type` | str, not null, indexed | `dynasty` (default) \| `rookie` \| `redraft` \| `bestball` — extended types behind `ranks.set_types_extended` |
| `scoring_format` | str, not null | `'1qb_ppr'` \| `'sf_tep'` (matches `member_rankings`) |
| `title` / `description` | str / text | |
| `version` | int, not null | Default 1; bumped per publish |
| `visibility` | str, not null | `private` (default) \| `published` \| `delisted` |
| `price_credits` | int | NULL = free / not for sale |
| `published_at` / `created_at` / `updated_at` | str | ISO UTC |

## `rank_set_entries`

One row per (set, version, player). `uq_rank_set_entry` on the triple.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `rank_set_id` / `version` | int, not null | Composite-indexed (`ix_rank_set_entries_set`) |
| `player_id` | str, not null | `players.player_id`; picks use the draft-pick pseudo-player ids |
| `rank` | int, not null | Canonical ordering |
| `elo` | float | Optional — present when exported from a live Elo board |

## `rank_set_adoptions`

One row per adoption event (plan §Adoption mechanics). Adoption is per-league so a superflex set can't seed a 1QB league.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `rank_set_id` / `version` | int, not null | |
| `user_id` | str, not null, indexed | |
| `league_id` | str, not null | |
| `mode` | str, not null | `seed` \| `replace` \| `track` |
| `entitlement_id` | int | → `entitlements.id`; NULL for free adoptions |
| `adopted_at` | str, not null | |

## `accuracy_scores`

Quarterly accuracy-scoring output (plan §Accuracy engine). One row per (snapshot, benchmark, horizon); `uq_accuracy_score` on (`user_id`,`rank_set_id`,`snapshot_at`,`benchmark`,`horizon`). Badge tiers derive from rolling windows in the scoring job — never stored denormalized here.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `rank_set_id` | int | NULL for passive user-board scores |
| `user_id` | str, not null, indexed | Board owner (passive) or set owner |
| `set_type` / `scoring_format` | str, not null | |
| `snapshot_at` | str, not null | Lock timestamp of the scored board |
| `benchmark` | str, not null | `production` \| `market` \| `rookie_tiers` |
| `horizon` | str, not null | `'13wk'` \| `'1yr'` \| `'2yr'` \| `'season'` |
| `raw_score` | float | Benchmark-native (lower = better for gap metrics; per-job docs) |
| `peer_zscore` / `peer_percentile` | float | Peer-relative within the scored window / 0–100 |
| `sample_weight` | float | Relevance-weighted assets scored (min-sample gating input) |
| `scored_at` | str, not null | |

---

## `mock_drafts`

FTF-native mock-draft state (draft-extensions W2, [plan](plans/draft-extensions/plan.md) §5 / [lld](plans/draft-extensions/lld.md) §3.3). One row per simulation. A resumable simulation is genuinely stateful — in-memory state dies on a Render spin-down, which is a real event on the free plan — so this is the wave's only new table. Written by `backend/database.py`'s four `*_mock_draft` helpers; every rule lives in `backend/mock_draft_service.py`.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `user_id` | str, not null | Owner. Every read/write helper is owner-scoped — a row is invisible to anyone else |
| `league_id` | str, not null | Indexed with `user_id` (`ix_mock_drafts_user_league`) |
| `season` | int, not null | |
| `status` | str, not null, `server_default 'active'` | `active` \| `complete` \| `abandoned` |
| `settings` | text (JSON), not null | `{rounds, type, teams, order[], order_source, ownership_source, slots[], ownership{}, personas{}, user_owner_id, lineup_slots[], scoring_format, noise{bpa_prob, reach_decay, max_reach}}`. **Everything the mock needs is snapshotted here at create** — which is what makes "zero platform egress after creation" structural. `ownership` is frozen at create so a mid-mock `draft_picks` resync cannot shift picks under the user; `noise` is frozen so retuning `model_config` cannot change an in-flight mock. `ownership_source` (#328) = create-time provenance of the traded-pick overlay, `platform` \| `user` \| `partial` \| `none` — present on rows written since #328 only; older rows have no key and echo `null` (read-time convention, no backfill) |
| `picks` | text (JSON), not null, `server_default '[]'` | Append-only `[{pick_no, round, slot, roster_id, player_id, by}]`, `by` ∈ `user`\|`cpu` |
| `rng_seed` | int, not null | Per-pick RNG is `Random(rng_seed * 10007 + pick_no)` — a pure function of `(seed, pick_no)`, never of call order, so a resumed mock replays byte-identically |
| `created_at` / `updated_at` | str | ISO-8601 UTC |

**No unique constraint, deliberately.** "One active mock per user per league" is enforced in application code inside `create_mock_draft`'s transaction (abandon-then-insert). `UniqueConstraint(user_id, league_id, status)` would also block a second *abandoned* row, and the partial unique index that fixes that is dialect-divergent across SQLite/Postgres.

**`server_default`, not Python `default`** (the `referrals` precedent), so a raw-SQL insert cannot produce NULL.

---

## Receipts tables (graded suggestion track record)

[docs/plans/receipts/LLD.md](plans/receipts/LLD.md) §3. The grading queue (`database._receipts_candidate_where`) skips ghosts and (ADR-025 S4) any `deck_impressions` row whose `features_json` carries `deck_source` `grading_refresh` (Calibration's targeted refresh, never shown in Trades); a NULL `features_json` stays eligible. Written **only** by `backend/receipts_service.py` (flag `receipts.grading`, default off); read by that module's two read surfaces and by nothing else. No engine module imports it, and nothing in generation or ordering reads a `receipts_*` table — that boundary is the feature's Goodhart line and is test-enforced.

**Both tables are APPEND-ONLY, and that is the whole design.** The serve-time `deck_impressions` row is a *preregistered* prediction: it names the asset set and direction and was frozen before any outcome existed. These tables record only how consensus moved afterwards. A wrong grade is corrected by bumping `grader_version` and regrading — the superseded rows stay — never by editing a row. `backend/database.py` exposes INSERT and SELECT helpers only; there is no UPDATE path for either table. **The one sanctioned delete isn't a correction:** legal's retention cap (R28.20 (iii)) deletes a deck's `receipts_grades` rows with the deck, 365 days after its first delivery: exactly two statements in `_delete_deck` (by the pack's contract ids and by the deck's row ids), called only by `purge_deck_evidence`, called only by the cleanup tick's `server._prune_deck_evidence` (never with `now=`). Account deletion removes a user's rows by `user_id`, as before (`accounts._ADDITIONAL_PRIVATE_TABLES`). **T-10** (`backend/tests/test_receipts_append_only.py`) parses every non-test `.py` and reads every `.sql` file under `backend/` and `scripts/`. It allows USES, not writes: a receipts table, or a name bound to one (an alias, a `metadata.tables[...]` / `getattr` / `Table(...)` lookup by a name built from strings), may appear only as the subject of a read or an insert (`select`, `select_from`, `join`, `insert`, `_dialect_insert`, `exists`, `.c`, `.insert()`), as `.name` inside SQL text, bound to a local name, or in the two pinned statements. Passing it on, returning, storing, a default, a star, or any other method is a finding. So is SQL text that writes one (comments and quotes stripped; `ONLY`, a schema and `MERGE … THEN DELETE` covered), and any rebinding of the names those statements read. Account deletion's own loop over table names is exempt from name resolution; a direct reference there is still checked. Its residual, not caught (it catches accidents, not deliberate evasion): a table reached through a value computed at run time across functions or a runtime search of `metadata.sorted_tables`; a back-reference from an allowed use (`t.c.<col>.table`, `insert(t).table`, `get_final_froms()`); SQL text built with `%(…)s` dicts, `.format_map`, `string.Template`, `bytes.decode` or `list.append` + `join`; `exec`/`eval` or a file read and executed; and the ORM (none in the codebase). A static name looked up in `globals()`, `vars()`, `__dict__`, `attrgetter` or `__getattribute__` is resolved.

### `receipts_grades`

One row per `(impression_id, window_days, grader_version)` that reaches a TERMINAL status. An impression×window still waiting on its window snapshot has **no row at all** — retry-pending is queue-implicit and never persisted, which is exactly what lets the work queue be defined as "no grade row exists yet" and makes the job idempotent by construction.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `impression_id` | str, not null | Soft ref to `deck_impressions` (house style: no FKs) |
| `window_days` | int, not null | `14` \| `28` \| `56`. All three are always graded and always shipped together |
| `grader_version` | str, not null | `'receipts-1'`. Reads pin the MAX by **numeric suffix** — `receipts-10` beats `receipts-2`; lexicographic ordering would silently pin reads to a stale version at the tenth correction |
| `taxonomy_version` | str | Mirrors `docs/plans/shared/trade-shape-taxonomy.md` (`1.1.1`) |
| `status` | str, not null | `graded` \| `ungradeable` |
| `reason` | str | NULL when graded; else `pick_majority` \| `no_serve_snapshot` \| `missing_snapshot` \| `malformed_assets` \| `format_missing` |
| `serve_snap_date` / `window_snap_date` | str | The snapshot dates ACTUALLY used, so the ±tolerance match is auditable and the admin `effective_window` block can report the real span (a nominal 14d window runs ~11–20d once both anchors resolve) |
| `give_serve_value` / `receive_serve_value` | float | Players-only consensus sums at the serve anchor, VALUE units. Never from the card's own frozen values — those may be the user's personal board |
| `give_delta` / `receive_delta` | float | Window sum minus serve sum, per side |
| `edge` | float | **The metric.** `receive_delta − give_delta`. The give side is the market control |
| `edge_pct` | float | `edge ÷ serve-time package midpoint`. **NULL** below a 100.0 midpoint (junk-for-junk guard) — the edge is still recorded and the row still counted, but a ±40 swing on a 60-value package is not a 67% call. NULL rows are excluded from the median and disclosed |
| `baseline_edge` | float | **RESERVED, always NULL in v1** — the shuffle-baseline follow-on |
| `coverage_give` / `coverage_receive` | float | Share of each side's serve-time weight that actually resolved. Read surfaces filter on `min(give, receive)` — a package measured well on one side and barely on the other is not a swap measurement |
| `has_picks` | int | 1 when either side contains a draft pick. Picks contribute delta 0: their prices are static code seeds repriced by commits, so grading them would grade our own deploys |
| `imputed_count` | int | Assets present at serve and GONE at the window date, imputed to the consensus pool floor. Dropping them instead would delete our worst outcomes — survivorship bias that flatters the engine exactly where it was most wrong |
| `assets_detail_json` | text (JSON) | `[{id, side, is_pick, cv0, cv1, imputed_floor}]` — the per-asset audit trail |
| `league_id` / `user_id` | str, not null | Denormalized from the impression. `user_id` is the ACCOUNT id; the user route scopes on it |
| `scoring_format` | str | Pinned at grade time, so a league that flips format later does not rewrite old grades |
| `served_at` | str, not null | ISO UTC, copied from the impression |
| `trade_hash` | str | Read-time dedup key ONLY. The hash is not invertible and nothing reconstructs assets from it — that would mint a new prediction after the outcome was known |
| `is_ghost` | int | Always NULL/0 on a graded row: the queue excludes ghosts entirely (operator ruling 2026-08-21). Kept as a column so a ruling change is a one-line predicate flip rather than a migration |
| `shape_bucket` / `archetype` / `basis` / `model_arm` / `policy_version` | str | Taxonomy slice keys **copied** from the impression (`basis` from `features_json`, which is read for slicing only and never for valuation). Denormalized so a per-cell read is one GROUP BY with no read-time recomputation to drift |
| `graded_at` | str, not null | ISO UTC |

`UniqueConstraint(impression_id, window_days, grader_version)` = `uq_receipts_grade` — with insert-or-ignore, this is the entire idempotency mechanism: a crashed run's completed inserts stand and the rest simply re-queue. Indexes: `ix_receipts_grades_league` (league, window), `ix_receipts_grades_user` (user, league), `ix_receipts_grades_shape` (shape, window).

### `receipts_grade_runs`

Run ledger — the observability surface for a job with no UI. **TWO rows per invocation sharing a `run_id`**: `kind='start'` at begin, `kind='end'` at completion. A killed run (crash, Render free-instance spin-down mid-run) is therefore visible as an **unmatched start row**, which is the point of splitting them; counts live on the `end` row.

| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `run_id` | str, not null | uuid4 hex, shared by the pair. Indexed (`ix_receipts_grade_runs_run`) |
| `kind` | str, not null | `start` \| `end` |
| `run_at` | str, not null | ISO UTC of THIS row |
| `trigger` | str | `cron` \| `daily_tick` \| `backfill` — three triggers, one idempotent writer |
| `duration_ms` | int | `end` rows only |
| `graded` / `ungradeable` | int | Terminal rows written this run |
| `reason_counts_json` | text (JSON) | `{reason: count}` — the supply-health read |
| `batch_cap` / `cap_hit` | int | The cap in force and whether it bound |
| `remaining_resolvable` | int | Backlog that can reach a terminal row today (retry-pending excluded) |
| `grader_version` | str | |

---

## Blind grading tables

Additive new-round columns: `grading_sessions.round_id` (nullable version namespace), `active_round_key` (nullable unique account/league/round hash retained through completion, released on failure), `first_exposed_at` (nullable first public card time). Old rows remain null. `grading_build_leases` contains `lease_key` PK, random `token`, ISO `expires_at`; no personal identifiers. New source_json stores frozen account/seat context, source/code identities, gate settings and selected full proofs; arms_json stores only alias/version/rank/proof hash. Counts include complete inventory, duplicate/shared/unique/selected denominators and private gate diagnostics. Account exports withhold new-round source/diagnostics/answer keys; retention uses existing session/card policies. Participant deletion invalidates private replay rather than retaining another manager's board. [Schema/use contract](plans/outlook-calibration-round/architecture.md). With `grading.revision4_arm` on, a new build's source_json adds `extra_arms: {"revision_4": "owner-v2-bilateral-4"}` and `revision_4` in `execution_order`; counts_json adds `arms["owner-v2-bilateral-4"]` (`role: "additive"`, `selected`, `shared_with_pair`, `inserted` or an error status); arms_json may carry a `revision_4` key with the same alias/version/rank/proof-hash shape. No column changes ([scope](plans/offer-learnings/scope-revision-4.md)).

`round_id` values: `NULL` (legacy mixed-engine exercise), `"outlook-v2-v3-1"` (owner-v2-bilateral-2 vs -3) and, with `grading.revision4_round`, `"outlook-v2-v4-1"` (owner-v2-bilateral-2 vs -4; source_json `version` and `model_versions` say so, arms_json keeps the `current`/`value_core` aliases). Each account/league holds at most one building/open/completed session per round (`active_round_key` hashes the round id), so both rounds can be open for one pair. `grading_build_leases` holds at most one row per round, `lease_key` = the round id (the finish/fail fences already match `lease_key` to `round_id`). Participant deletion discards the replay snapshot for both round versions. No column changes ([scope](plans/offer-learnings/scope-revision-4-round.md)).

**Calibration** — in-app blind grading, value-core Gate 2 ([plans/blind-grading/](plans/blind-grading/), [lld.md §3](plans/blind-grading/lld.md#3-schema)). Written **only** by `backend/blind_grading.py` through the `database.py` grading helpers (`insert_grading_session`, `answer_grading_card`); read by that module's `results` / `report` and by nothing else. Sessions are created one at a time by `POST /api/grading/sessions` or in bulk by `POST /api/admin/grading/pregenerate`, whose candidate query (`list_grading_candidates`) reads `deck_impressions`, `league_members` and `leagues` — not these tables — for every user with a qualifying current-engine deck served within `blind_grading.MAX_DECK_AGE_DAYS` (14 days) in a league they belong to. A deck job with any `evidence_tier = 'partial_run'` row never qualifies there or in `load_grading_legacy_deck`, the current arm's deck (ADR-025 ruling 25). No engine module imports them, and nothing in generation, ordering, impressions or swipes reads a `grading_*` table — grading leaves `deck_impressions`, `trade_impressions`, `trade_decisions`, `swipe_decisions` and `trade_service._trade_cards` untouched. Both tables are new, so `metadata.create_all` in `init_db()` creates them on SQLite and Postgres; there is no `migration_cols` entry because no existing table gains a column. No FKs, per house style — joins carry an explicit onclause.

**`user_id` is the ACCOUNT id (`sess["user_id"]`) on both tables**, denormalized onto cards so account deletion and data export cover them with no join: both names sit in `accounts._ADDITIONAL_PRIVATE_TABLES`, so `accounts.delete_user_data` deletes a user's rows from both and the export includes them (`test_account_deletion_coverage.py` is parametrised over them). The export therefore shows `arms_json` to a grader who downloads their own data mid-session — an accepted residual; brief graders.

**Hidden columns.** `grading_sessions.counts_json` / `source_json` and `grading_cards.arms_json` record which engine produced what. **Nothing serializes them before a session completes:** `load_next_grading_card` returns `{card_id, position, trade_json}` only; `session_view` exposes just `progress {answered, total}`; the only readers of `arms_json` are `blind_grading.results()` (completed sessions, per-arm aggregates, never per card) and `blind_grading.report()` (`X-Cron-Secret`). Adding a reader is a blinding change and goes through the plan's change control ([specs.md §3.3](plans/blind-grading/specs.md#33-change-control)).

### `grading_sessions`

One row per grading session: one grader, one league, up to 40 cards. A session with zero cards is never created.

| Column | Type | Notes |
|---|---|---|
| `session_id` | str PK | Random 18-digit decimal string (`blind_grading.new_id`). Decimal on purpose: the mobile `api_request_failed` route normaliser folds digit runs to `:id`, so a failed grading call never puts a random id into analytics |
| `user_id` | str, not null | Account id |
| `league_id` | str, not null | |
| `status` | str, not null | `building` \| `open` \| `completed` \| `failed`. `building` while the background thread runs the value core (`build_session`); `open` once the cards are written; `completed` when every card is answered or skipped; `failed` when the build refused — `error_json` says why. A `building` or `open` row is resumed by the next `POST /api/grading/sessions` (a `building` one also has its build re-kicked, so a restart or deploy never orphans it; `finish_grading_session_build` guards on status, so a duplicate build writes nothing). A `failed` row is never resumed: the next POST starts a new session |
| `seed` | str, not null | Decimal of a 63-bit `secrets.randbits` int, as a String because Postgres `INTEGER` is 32-bit. Drives `random.Random(seed).shuffle` once, at build; never returned |
| `created_at` | str, not null | ISO UTC |
| `completed_at` | str | ISO UTC; NULL until completed |
| `counts_json` | text (JSON), not null | **Hidden.** `{total, current, value_core, shared, current_candidates, current_dropped_stale, current_dropped_unknown, value_core_pool}` — filled by `build_session` (a placeholder before that); `add_fit_arms` adds `fit_a`, `fit_b`, `fit_merged` (fit cards merged into an existing card) and updates `total` |
| `source_json` | text (JSON), not null | **Hidden provenance.** `{version: "blind-grading-1", seat, scoring_format, current: {deck_job_id, served_at}, value_core: {engine_version, core, rank, standings_weight, completed_weeks, lineup_slots, max_players, pool, elapsed_ms, budget_exhausted}}` once built. While `building`, holds the current-arm trades `start_session` selected, for the background half to merge `add_fit_arms` adds `fit_a` / `fit_b`: `{version (fit-a-1 / fit-b-2), core_engine (the value-core rules they passed, e.g. value-core-3), pool, cards, dropped_unknown, diag, ros: {season, from_week, weeks}}`. |
| `error_json` | text (JSON) | `failed` only: `{"code": "value_core_too_few", "usable": N, "min_cards": 10}`, `{"code": "value_core_failed"}`, or `{"code": "superseded"}` (an unanswered session retired by a targeted rebuild after an engine change, `blind_grading.retire_unanswered`, 2026-10-09); NULL otherwise. Surfaces as `SessionView.error` |

Index: `ix_grading_sessions_user_league` (`user_id`, `league_id`, `status`) — the resume lookup.

### `grading_cards`

One row per card in a session, in shuffled order.

| Column | Type | Notes |
|---|---|---|
| `card_id` | str PK | Random 18-digit decimal string. Not a trade id, so an answer can never reach `/api/trades/swipe` |
| `session_id` | str, not null | Soft ref to `grading_sessions` |
| `user_id` | str, not null | = the session's `user_id` (account id), for deletion / export coverage |
| `position` | int, not null | 1-based, assigned **after** the shuffle. `UniqueConstraint(session_id, position)` = `uq_grading_card_position` |
| `arms_json` | text (JSON), not null | **HIDDEN** `{arm: provenance}`, arm ∈ `current` \| `value_core` \| `fit_a` \| `fit_b`: `current` → `{impression_id, card_index, model_arm}`; `value_core` → `{deck_position, reasons}`; `fit_a` / `fit_b` (folded in after the build by `blind_grading.add_fit_arms`, 2026-10-09) → `{deck_position, gain_viewer, gain_partner}`. A trade both engines produced has **both** keys — one card, credited to both arms (a **shared card**) **In the account export, every arm loses `gain_partner` and `reasons`**, for every partner, live or deleted (legal R28.26 #9, MUST: Calibration is blind, so the grader never saw them; `accounts._export_grading_arms`). An `arms_json` that doesn't parse is exported as null. |
| `trade_json` | text (JSON), not null | The neutral payload, served verbatim as `card.trade`: `{partner_name, give: [...], receive: [...]}`, each asset exactly `{id, name, position, nfl_team, age, value}`, sides sorted by (−value, name, id). The only producer is `blind_grading.neutral_trade`, which is never given an arm; values come from one consensus catalog (players `elo_to_value(consensus_elo)` from `player_value_history`, picks `draft_picks.pool_value`) |
| `grade` | int | 1..5; NULL = unanswered or skipped |
| `skipped` | int, not null, server default `0` | `1` ⇒ `grade IS NULL` and `tags_json = '[]'` |
| `tags_json` | text (JSON), not null, server default `[]` | De-duplicated subset of the seven tags in `blind_grading.TAGS` ([cross-client-invariants § Calibration tags and scale](cross-client-invariants.md#calibration-tags-and-scale)), in `TAGS` order |
| `graded_at` | str | ISO UTC of the latest answer — a re-grade overwrites |
| `partner_user_id` | str | **HIDDEN**, never served: the card's partner (`league_members.user_id`), written by `build_session` and `add_fit_arms`, so an account deletion's scrub finds the person's cards by id (a built session keeps no partner ids anywhere else). NULL on cards built before it (#562) until the boot backfill (`database.backfill_grading_card_partners`: the current arm's deck row, else the one league member, never the session's own user, shown by `partner_name` whose roster holds the card's received players; chunked, under lock and statement timeouts on Postgres); the scrub traces any still NULL by deck row, raw id or name. The scrub sets it to the redaction token |

Index: `ix_grading_cards_session` (`session_id`). Invariants: `grade IS NOT NULL ⇒ skipped = 0`; a session is `completed` ⇔ every card has `grade IS NOT NULL OR skipped = 1`, flipped in the same transaction as the last answer (`answer_grading_card`); an answer against a non-`open` session is rejected (409 `session_completed`), never written.

### `tab_selected` values (`user_events`)

Calibration adds **no** event (scope waiver, plan D9); the tables above are the record and the admin report is the readout. The existing client event `tab_selected {tab, from_tab, refocus, intercepted}` (NON_INTENT) gains the value **`calibration`** in `tab` and `from_tab`, from `trackTab('calibration', …)`; `tab` is a free string, so the taxonomy is unchanged. **`draft` / `from_tab: "draft"` stop arriving while `draft.tab` is false** (off since 2026-10-02): a dashboard reading `tab = 'draft'` reads zero from that date — a real behavior change, not data loss. `screen_viewed` / `screen_left` gain the `screen` value `CalibrationHome`.

---

## `deletion_scrub_jobs`

The deletion scrub's work rows (legal R28.20 (ii), R28.22; `backend/deletion_scrub.py`; scope `docs/plans/trade-time-to-suggestion/scope-deletion-scrub.md`).
- **Lifecycle:** one row per account deletion, inserted in `accounts._delete_user_data`'s own transaction, so a committed deletion always has its scrub and a rolled-back one has none. The row is deleted when the scrub of other users' decks is done (legal (ix)).
- **Retention:** it's deleted once its grace pass and the model store are done (`deletion_scrub.COMPLETE` since stage 3; before that, rows were kept so later stages re-ran them through `SCRUB_VERSION`). Past 24 h unfinished, it's retried and counted at ERROR. Past 30 days (`RETRY_LIMIT`) it's **kept**: marked `escalated_at`, still retried, and logged at ERROR every day by its own job id and where it stands (`deletion_scrub._escalate`; legal R28.26 #8). It's deleted only once a pass completes, after eng fixes the poison row by hand.
- **Privacy:** it holds the deleted user's ids only for that time. It's never exported (its subject is gone), and no id from it is ever logged.

| Column | Type | Notes |
|---|---|---|
| `job_id` | str PK | uuid4 hex. Logs show its first 8 characters |
| `token` | str, not null | `redacted:<uuid4 hex>`, random, one per deletion, the same in every store (glossary: redaction token) |
| `partner_ids_json` | text (JSON), not null | The deleted user's resolved ids (`accounts._user_data_scope`: aliases, account working keys) |
| `league_ids_json` | text (JSON), not null | The leagues their traces may be in, read before the deletion removes their rows: memberships, imported leagues, roster history, their own decks. They drive the fast league pass. A fallback scan of each whole store then finds the rest (a league the person left) |
| `deleted_at` | str, not null | ISO UTC. The DB pass touches decks served up to `deleted_at` + 6 h (`IN_FLIGHT_GRACE`: a deck built before the deletion carries its first delivery as `served_at`), never later ones |
| `db_version` | int, not null, default 0 | The `SCRUB_VERSION` of the last full DB pass; older re-runs |
| `db_done_at` | str | ISO UTC of the **start** of the last full DB pass (it covers what was written before it began; a pass that ran across the grace isn't the grace pass, #562 QA P2-3). One more runs once the grace has passed |
| `model_done_at` | str | ISO UTC the value-model store was redacted (the daily tick's `deletion_scrub` step, before the refit) |
| `attempts` | int, not null, default 0 | Lease claims |
| `claimed_until` | str | ISO UTC lease (10 min), taken by compare-and-swap; NULL = free |
| `last_error` | str | The last failure's exception class, never its message |
| `partner_names_json` | text (JSON) | `{leagues: {league_id: [display names, usernames]}, usernames: [...], match_ids: [...]}` (their `trade_matches` ids, before the deletion puts the placeholder on their side), read before the deletion removes the person's `league_members` and `users` rows. Used where a row names its partner only by name: an older Calibration card (before `grading_cards.partner_user_id`), a traded-pick label, a notification. A name a remaining member of that league uses is never matched on a card. A notification's match row decides who its partner is; without one, usernames (unique) match anywhere and display names only for a recipient who shared a league. As private as the ids, and never logged. Added to existing tables at boot (`_migrate_db`) |
| `escalated_at` | str | ISO UTC, set once when the job passes 30 days unfinished (`RETRY_LIMIT`; legal R28.26 #8). The row stays and is retried; the daily tick logs it by job id |
| `scan_json` | text (JSON) | An unfinished DB pass's state: the league pass's counts, which fallback scan is running, and its keyset cursor. The next run resumes from it. NULL between passes |

Index: `ix_deletion_scrub_jobs_deleted` (`deleted_at`), for the 24 h count.

**What a redacted card holds** (stage 1: `deck_impressions` and `deck_candidate_sets`; stage 2 adds `deck_evidence_packs` and `trade_page_store`, below):
- **Which cards:** every card whose partner is a deleted id is treated the same way, in every store (R28.22 b2). Any other row naming the id gets the token in its place.
- **`deck_impressions`:** `features_json.partner_user_id`, `partner:<id>` taste attrs and owner-request member ids become the token. These are removed: `likes_you`, `standing_offer`, `standing_offer_reason`, `breaker`, `breaker_shadow`, `negmem.exempt`, the partner's side of `fit` / `fit_diag` (`them`, `aggregate`, `bucket`, `lenses.them`), `roster_evaluation.teams[<id>]` and its `mutual_benefit`, and the owner request's partner board, sources and preferences.
- **Nulled:** `surplus_margin`, the `base_score` / `final_score` / `source_like_impression_id` columns. In `valuation_json`, the partner's board and the values blending it are removed (`partner_board`, `mutual`, `counterparty`, `preference_priority`, the floors, assets' partner values and `counterparty_preference`, the bilateral `bilateral` and `term_efficiency`, `windows.partner`, `detail.outlook.partner`, `core.throwin.recipient_value`), every id takes the token, and the market and the viewer's own stay. These fail legal's solve-back test (scope §1.3).
- **`deck_candidate_sets`:** the member's `partner` becomes the token and its `base_score` is nulled, in `candidates_packed` through the codec and in legacy `candidates_json`. `set_hash` is unchanged.
- **The owner request (on any row naming the person) and other users' `bakeoff_runs.config_json` (`owner_request` or, for owner-selected runs, the top-level `input`), with `arms_json` / `agreement_json` / `groups_json` tokenized and an owner arm's `pools[<id>]` removed:** the frozen owner input loses the person's member board (`elo`, `board_updated_at`) and their `opponent_sources`, `manager_preferences`, `opponent_outlooks` and `inferred_outlooks` entries. Any other id becomes the token.
- **`deck_evidence_packs` (stage 2):** rewritten only through the codec (`unpack_run`, the four changes, `pack_run`; G-a3), by CAS on the checksum.
  - **Cards:** a redacted card's `partner_user_id` takes the token, `likes_you` is removed and `surplus_margin` / `base_score` / `final_score` are nulled. `partner:<id>` taste attrs take the token on any card.
  - **Run:** `run.filter_inputs.qb_te[<id>]` and the person's protected hashes go, and `run.redacted_at` is added.
  - **Unchanged:** `card_count`, `PACK_VERSION` and the other cards. A writer's cached copy reloads before writing (`server._fresh_pack_state`).
- **`trade_page_store` (stage 2):**
  - **A redacted page card:** its target takes the token and the placeholder name, and it loses `likes_you`, `standing_offer_reason`, `reasons`, `rationale`, `fit`, `breaker` and `match_context.opponent_outlook`. `mismatch_score` / `composite_score` are nulled, and it never serves again (withdrawn at serve).
  - **`evidence_blob`:** its rows and candidate set are redacted as above, `trade_impressions[].target_user_id` is NULLed, and `run_meta.filter_inputs` is redacted as a pack run.
- **Stage 3:**
  - **Other users' Calibration sessions:**
    - A building, failed or retired session's hidden `source_json` takes the token.
    - The person's cards are found by `grading_cards.partner_user_id` (older cards by the boot backfill, their deck row, a raw id, or a name no remaining member uses). They take the placeholder as `partner_name` and the token as `partner_user_id`, and every arm loses `gain_partner` and `reasons`. Grades are kept.
    - On any card, a traded-pick label "(from <their name>)" takes the placeholder.
  - A diagnostic past the 14-day retention naming them is deleted.
  - A redacted page card also loses its `narrative`.
  - A redacted value_core card loses `scores.outlook`, `scores.priority` and `effective`.
  - **Other users' `notifications`** naming them in `metadata_json.partner_username`, matched as stored (JSON escapes included):
    - a match notification when its `trade_matches` row's other side is the placeholder;
    - otherwise by username anywhere, by display name for a recipient who shared a league, or by a raw id.
    The name takes the placeholder there and as `@name` in the title and body, so does any `@<id>`, and ids in the metadata take the token.
  - **Other users' `user_events`:** ids in `props` take the token.
- **Kept:** hashes (`trade_hash` and the rest, legal (viii)).
- **In the deletion transaction:** other users' `user_taste` `partner:<id>` rows become one `partner:<token>` row each (two aliases' weights summed). Standing offers' `team_user_ids` take the token. `trade_matches.match_valuation_json` is cleared when either side is the person.

---

## Experiment engine tables (analytics platform P3)

`backend/experiments.py` + `backend/analytics_stats.py`. Append-only except `experiments.status`. Gated on `experiments.engine`.

### `experiment_layers`
Per-layer bucketing salt. `layer` PK ∈ `onboarding|ranking|trades_ui|engine|growth|operator|monetization` (`operator` added 2026-11-25 for allowlist-targeted operator rollouts; `monetization` added 2026-11-30 for paywall and purchase tests, D-291; each seeded at boot like the others); `salt` = `HMAC(EXPERIMENT_SALT_KEY, layer)` in prod (deterministic constant off-prod); `created_at`. Seeded once by `_seed_experiment_layers` — **never rotate a stored salt** (reshuffles every bucket in the layer).

### `experiments`
PK `(key, version)`. `layer`, `status` (draft|running|paused|stopped|decided), `unit_type` (account|device), `hypothesis`, `bucket_start`/`bucket_end` (half-open in-layer claim, 0..10000), `targeting_json`, `variants_json` (`[{name, weight_bp, model_overlay?, client_config?}]`, weights sum 10000), `primary_metric` (program-plan catalog), `guardrails_json` (PFO five auto-attached), `exposure_surface`, `scope_json` (FR-32 stamp scope), `mde`/`alpha`/`power`, `override_underpowered`, timestamps, `decision`/`decision_rationale`/`decided_at`. Edits to a running experiment mint a new version (`revise`).

### `experiment_assignments`
PK `(unit_id, experiment_key, version)`, conflict-ignore. `variant`, `assigned_at`, `context_json`. **Audit only** — the variant is always re-derivable from the deterministic two-stage hash (layer bucket + version-keyed variant bucket); concurrent first evals race benignly.

### `experiment_transitions`
Append-only status-change log: `id` PK, `experiment_key`, `version`, `from_status`/`to_status`, `actor`, `reason`, `at`.

### `experiment_metric_snapshots`
Daily rollup per `(experiment_key, version, variant, metric_key, window)`: `n` (exposed units), `numerator`/`denominator` (proportion), `mean`/`m2` (continuous, Welford), `computed_at`. On-request at beta scale; cron-ready for Postgres.

### `analytics_segments`
Saved analytics cohorts (Fullstory-style Segments). `id` PK, `name` (unique), `definition_json`, `created_at`. The definition is a **closed grammar** (`did` / `did_not` / `platform` / `min_events`) evaluated live per query window by `analytics_queries.evaluate_segment` — every operand maps to a code-controlled SQL fragment, so a segment can never inject SQL. Unknown ops/events/platforms raise `BadParam` → 400.

### Roster evidence in existing telemetry (2026-09-04)

`deck_impressions.features_json.roster_evaluation` freezes schema-v1 both-team inputs/results whenever roster shadow or enforcement computes them. Null means evaluation unavailable; `status: unknown` names incomplete inputs; neither is a pass. Values are consensus dynasty proxies. `schedule_coverage: unknown` explicitly excludes weekly/bye guarantees. `trade_policy_shadow` also holds capped roster rejections: `lane=roster_check`, reason prefixed `roster_blocked:` or `roster_unknown:`, final trade hash/concept and generator arm. Market-only numeric columns remain NULL on those rows. Keep these rows separate from market-floor rejection metrics. Job counts/reasons are ephemeral and are not a durable denominator by themselves. No new tables/columns.

### Whole-team diagnostics in deck_impressions.features_json

`roster_evaluation.teams[team_id].outlook_utility` freezes `normalized_gain`, `confidence`, `basis`, `ready_for_enforcement`, outlook source, component before/after/delta/scale and uncertainties. Production values are null when no fresh point source exists. Dynasty players and picks are one disjoint roster total; depth is diagnostic, not an additional reward.

`roster_evaluation.mutual_benefit` records each side's reported versus usable gain, readiness, preference source, weakest gain, total, threshold values and eligibility reasons. These are utility/evidence measures, not acceptance probabilities. Existing `trade_policy_shadow` uses lane `mutual_benefit` for structurally safe packages whose benefit remains unknown or insufficient; `roster_check` retains structural failures. The per-job cap still applies. Generator model_arm is preserved. No additional table or column is added for these nested diagnostics.

## Privacy and session identifiers

The private manifest includes `trade_proposals` and `trade_policy_shadow`. On deletion, another manager's proposal record can retain provider/package history, but a deleted target user's attribution and frozen `valuation_json` are cleared.

Server and client analytics session identifiers are domain-separated SHA-256 values, never authentication bearer tokens. `accounts.delete_user_data` deletes credential rows for Sleeper/ESPN/MFL, account aliases, durable sessions, identity links, linked anonymous history, and private recommendation/billing/ranking/mock data transactionally. Shared counterpart records are anonymized or preserved according to the explicit matrix; public draft/transaction data, global aggregates and published ranking snapshots are retained. Export version 2 includes this private scope, aliases, owned outcomes/ranking entries, and account-attributed shared rows; it omits credentials, session identifiers, push tokens and raw billing payloads. Submitted feedback text is replaced on deletion. Counterparties’ embedded JSON and public records may retain incidental personal mentions. Process-local work leases drain active account operations and invalidate queued work after deletion; see ADR-017.

---

## Win Now evidence tables

Additive schema for the experimental beta; the release configuration enables all three serving flags under operator authorization, with deployment verification recorded separately. Defined in `backend/database.py`; persistence lives in `backend/win_now_store.py`. JSON is serialized deterministically with nonfinite numbers rejected. Snapshot timestamps are ISO UTC strings. There are no new dynasty-ranking writes.

| Table | Grain / key | Columns besides primary key |
|---|---|---|
| `season_forecast_snapshots` | Immutable normalized player/week batch; `snapshot_id` string PK | `season`, `source`, `captured_at`, `payload_json` (all required) |
| `season_projection_snapshots` | Immutable league/model/forecast snapshot; `snapshot_id` string PK | `league_id` (indexed), `forecast_snapshot_id`, `created_at`, `expires_at`, `payload_json` (all required) |
| `win_now_jobs` | Viewer-owned generation job; `job_id` string PK | `user_id` (indexed), `league_id`, `status` (indexed), `created_at`, `updated_at`, `expires_at`, `input_json` required; `result_json`, `reason` nullable |
| `win_now_scenarios` | Directed buyer/partner exchange and evaluated snapshot; `scenario_id` string PK | `user_id` (indexed), `league_id`, `snapshot_id`, `objective`, `asset_key`, `created_at`, `expires_at`, `payload_json` (all required) |
| `win_now_decisions` | Viewer decision on a scenario; autoincrement integer `id` PK | `user_id` (indexed), `scenario_id`, `decision`, `created_at` required; unique `(user_id,scenario_id)` |

Forecast payloads retain original source capture/publication times, provenance and quality; whole batches prevent joins across publication revisions. Projection payloads retain league facts plus the simulation baseline. Job input JSON freezes the requesting actor’s valuation inputs and parameters and must be treated as private. Pricing/ranking revision hashes and package-level evidence are retained; other managers’ complete boards are not persisted. Job result and scenario payloads retain immutable before/after evidence and metadata; `asset_key` groups repeated exchanges without rewriting prior scenario evidence. Enforced lifecycle is queued → running → complete/failed; queued work resumes from durable input. Unexpired running jobs are never requeued during overlapping deploys; a crashed running search expires before retry. Account lifecycle admissions drain active searches before deleting all user-owned rows.

Serving expiry does not delete history. Worker housekeeping removes jobs after 7 days, scenarios/decisions after 180 days and forecast/projection snapshots after 400 days. Account export/deletion includes all three user-owned tables. Short account-row-guarded writes prevent queued or calculator work from recreating evidence after account deletion; no simulation holds that lock. References are application-enforced strings, not new SQL foreign-key constraints. Access checks live in the new authenticated routes. See [API contract](api-reference.md#season-projections-and-win-now).

## Team overhaul tables

Five additive tables for the durable multi-trade plan ([BUILD-CONTRACT §4](plans/team-overhaul/BUILD-CONTRACT.md)). Defined in `backend/database.py`; persistence in `backend/overhaul_store.py`. JSON columns hold `json.dumps` text; timestamps are ISO-8601 UTC via `_now()`. No `_migrate_db` rows (new tables are created by `create_all`). References are application-enforced strings.

### `overhauls`

One row per planning session. `overhaul_id` (`ovh_` + 12 hex) unique. Columns: `account_user_id` (= `sess.user_id`), `league_user_id` (= `_league_user_id(sess)`, the roster identity), `league_id`, `platform`, `scoring_format`, `status` (`setup|reviewing|assembled|executing|complete|archived`), `revision` (bumps on every settings PUT), `client_key` (create idempotency within account + league — **added beyond the contract's column list** because the contract requires create idempotency and nothing else could hold the key), `settings_json` (OverhaulSettings §5.1), `snapshot_json` (§5.2, refreshed on generate / prepare-send / refresh; also carries `my_roster_id` and `rosters` per user), `recovery_json` (RecoveryRequirement §5.3), `generation_json` (last run summary incl. `exhausted_subsets`), `selected_roadmap_id`, `created_at`, `updated_at`. Indexes `(account_user_id, league_id)`, `(league_id, status)`. **Account deletion** removes a user's own rows (and every child row). In other users' rows, a deleted user's Fleeced-minted id (`entry:*`, `acct_*`) keying `snapshot_json.rosters` or held in `recovery_json.holder_user_id` (with `holder_username`) becomes `deleted_user`; public platform ids stay. **Orphan sweep** (legal R28.22 d2; `accounts.delete_orphaned_overhauls`, run once per process from the cleanup loop; runbook § Orphaned-overhaul sweep): overhauls whose `account_user_id` is named by no `users` row, durable `sessions` row or `accounts` row (as the `acct_` alias or the bound Sleeper id), or whose owner's `users` row was created more than an hour after the overhaul (a new account under a reused id; not when a durable session or `accounts` row for that owner is no newer than the overhaul), are deleted with every child row, and so are child rows whose overhaul is gone; the log carries counts only.

### `overhaul_offers`

One generated exchange with one counterparty. `offer_id` (`ovh_` + 12 hex) unique; `overhaul_id`; `revision` it was generated under; `package_hash` = sha1 of `platform|league|seller|counterparty|sorted give|sorted receive`; `counterparty_user_id`, `counterparty_username`; `give_ids_json`, `receive_ids_json` (mixed player + FTF pick ids); `card_json` (the public `trade_card_to_dict` payload plus `offer_id`); **`evidence_json` — PRIVATE**: `OwnerDecisionContext.as_dict()` and never returned to any client; `is_recovery` (1 when the receive side targets the user's own next-season first); `decision` (`like|pass|undecided`), `decided_at`, `decision_client_key` (decisions idempotency — **added beyond the contract's column list** for the same reason as `client_key`); `availability` (`fresh|stale`); `created_at`. **Unique `(overhaul_id, package_hash)`** — regeneration cannot resurrect a passed exact offer. **Account deletion** (`accounts._delete_user_data`): an offer in another user's overhaul that names the deleted user (any id in their scope) keeps its package and decision; `counterparty_user_id` / `counterparty_username` and the card's `target_user_id` / `target_username` become `deleted_user`, the card loses the counterparty's Fleeced-derived fields, `mismatch_score` / `composite_score` become null, `evidence_json` becomes NULL, a liked or undecided offer's `availability` becomes `stale`, and an undecided offer's `package_hash` becomes `redacted_` + 32 hex (a liked or passed one keeps its hash). The deleted user's own overhauls go with all five tables' rows. The export omits `evidence_json`.

### `overhaul_roadmaps`

Immutable rows; a priorities write inserts a new `version` and flips the previous row's `is_current` to 0. `roadmap_id` (`rm_` + 12 hex), `overhaul_id`, `version`, `revision`, `packages_json` (Package[] §5.5 — `status` stored as `open`, recomputed at read time from attempts), `compat_json` (ValidationReceipt §5.6), `summary_json` (`outgoing_ids, incoming_ids, counterparties, unused_eligible_ids, score, diversity_key` + `rank`, `recovery_resolved`), `is_current`, `created_at`. Unique `(roadmap_id, version)`. **Account deletion:** in another user's roadmap, `summary_json.counterparties` entries naming the deleted user become `deleted_user`, and a `compat_json` `counterparty_asset_not_owned` item on a scrubbed offer gets `ownership_copy`'s unnamed message (it named the team).

### `overhaul_attempts`

One send attempt of one offer inside one batch. `attempt_id` unique; `batch_id`; `overhaul_id`; `roadmap_id`, `roadmap_version`; `package_id`, `tier`, `offer_id`; `idempotency_key` (batch-level client key); `request_hash` (sha1 of the exact offer set + roadmap version); `state` (cross-client enum, see [cross-client-invariants](cross-client-invariants.md#team-overhaul-enums)); `state_source` (`server|provider|ownership_refresh|user_reported`); `provider_transaction_id` (NULL on MFL, which returns none); `provider_status` (nullable, added 2026-09-07 for all-platform sends — the provider's own status word from `mfl_status` / `espn_status`, NULL on Sleeper); `proposal_event_id` (the id handed to the platform's propose core — `_sleeper_propose_core` / `_mfl_propose_core` / `_espn_propose_core` — and therefore `trade_proposals`); `error_json` (`{code, message}`, the core's structured error on `send_failed`); `created_at`, `updated_at`, `observed_at`. Unique `(batch_id, offer_id)`; index `(overhaul_id, state)`. Transitions are compare-and-swap on `state` and terminal states never regress.

### `overhaul_reservations`

One ACTIVE row per outgoing asset per seller per league while a send is live. `league_id`, `seller_user_id`, `asset_id`, `overhaul_id`, `package_id`, `batch_id`, `active` (1 while active, **NULL once released** so the unique constraint only binds active rows), `created_at`, `released_at`. Unique `(league_id, seller_user_id, asset_id, active)`. Claims are all-or-nothing inside one transaction; a conflict lists every reserved asset and writes nothing.

## Deck diagnostic storage (2026-09-15)

`deck_diagnostic_snapshots`: `snapshot_id` (SHA-256 primary key), `user_id`,
`deck_job_id`, `created_at` (ISO UTC), `payload_json`. Each non-key column except
payload is individually indexed; all columns are required. `metadata.create_all`
adds this table on existing databases without an ALTER/backfill at startup.

Only `features_json` keys `owner_request`, `owner_experiment`, `owner_generation`
and `roster_evaluation` use `{"$deck_diagnostic_v1":"<snapshot_id>"}` references.
The roots live separately; repeated dictionary/list subtrees of at least 1 KiB
are shared within a single user/job. IDs hash the canonical original JSON and
user/job scope. Snapshot and impression pages within each save invocation commit
in one transaction. Incremental owner publication (2026-09-21) invokes the writer
for the first 30 impressions and then bounded 100-row batches; an earlier committed
prefix remains durable if a later batch fails. Global `card_index` is assigned
against the full final inventory, not restarted at each batch. A published card's
impression identity and exact terms do not change as the snapshot grows. In-process
structured feature dictionaries can reach compaction without an eager JSON
round-trip; the stored column is still JSON text with the same expanded values.
No schema, ownership, retention or valuation contract changes. Legacy
inline JSON remains readable. `database.load_deck_diagnostics(impression_id,
user_id)` resolves exact frozen detail for its owner, with
`diagnostic_status=expired_or_missing` when a referenced node has expired.
No serving/evaluation path should treat that marker as a successful evaluation.

Core numerical/taste features, `valuation_json`, assets, positions, propensities,
all impressions and outcomes are unchanged. Generated/served records still do
not establish an actual view; `deck_outcomes.action=viewed` remains explicit.
Private account export includes snapshot metadata, omitting `payload_json`; account deletion removes them
alongside impressions. Diagnostics expire after 14 days by default; all nodes
for a job share the original serve time. Retention deletes up to 500 nodes per
five-minute cleanup tick. References persist as explicit evidence of expired
detail. Full valuations and receipt/decision history do not expire under this
policy. See the [incident scope](plans/db-storage-reduction/scope.md).


### Account-export payload visibility

Owned rows remain in export v2. Internal mixed-owner payload columns from
`deck_candidate_sets`, `deck_diagnostic_snapshots`, `deck_evidence_packs`,
`trade_page_store`, `bakeoff_runs` and `grading_sessions` are omitted by
`accounts._EXPORT_INTERNAL_PAYLOADS`, along with private shadow-policy and
blended impression fields. SQL projects only non-omitted columns, so hidden
cache/evidence payloads are not fetched or decompressed by export. Inline feature/valuation partner evidence is
filtered; malformed private JSON is null. Shared match valuation is null
because its viewer may be the other party. Own rankings, row metadata, trade
packages, grades/tags, actions and outcomes remain. This is an export boundary,
not a storage, schema or evidence-retention change.

### league_projection_runs / league_projection_targets

Default-off weekly advisory sidecar. `league_projection_runs` owns run_id,user_id,league_id,request/input hashes, immutable request/snapshot/result JSON, created/updated/expiry timestamps, state/reason/details, worker_token and retry_count. The worker token fences abandoned attempts; recovery reuses saved inputs once. `league_projection_targets` owns a random target generation, unique(user_id,league_id), canonical league seat, season, next weekly eligibility, dispatch lease/token and last-attempt/last-success references. Both tables join the account deletion/export registry; writes lock the live user. New tables use metadata.create_all. No trade/ranking data is rewritten. Ordinary history retention is configurable(default7days); the last successful target baseline is retained until replaced or account deletion. Raw unrelated user profiles are not stored.

**`result_json.teams[].playoff_clinched` / `.playoff_eliminated` and `result_json.playoff_proof` (2026-11-13, D-262).** Booleans per team, proven by `league_projections/clinch.py` from the saved snapshot's records, remaining schedule and playoff spots (no probability is read); `playoff_proof = {status: "exact" | "not_proven", reason}`. Attached by the weekly job to every result, including a reused prior result. Absent on results saved before D-262, which every reader treats as not proven. Not part of `snapshot_json`, `input_hash` or `snapshot_hash`.

**`result_json.max_pf_moves` (2026-11-12, D-258, flag `league.max_pf_moves`).** Baseline runs saved while the flag is on carry the Max PF moves block computed by the weekly job (`league_projections/maxpf_moves.compute`): settings and their hash, the viewer's roster ids, the league's trade deadline week, baseline figures, up to 8 rows with their after-move slot odds, and the kept free-agent pool. Shape: [contract](plans/league-projections/max-pf-trade-away/contract.md) §13.1. A failed or timed-out step saves no block. It is never served as saved (reads strip it) and it shares `result_json`'s retention (7 days, 90 for kept baselines). `snapshot_json`, `input_hash` and `snapshot_hash` are unaffected: the extra capture data (free agents, deadline, names) travels outside the snapshot. **v1.1 (2026-11-13, D-261):** the block may also carry `combined` (the top 2 and top 3 rows removed together: ids, names, max PF and lineup change, now → after figures, the after slot odds, `passes_threshold`; contract §13.1), and `settings` gains `combined_sizes`, so blocks saved before v1.1 have a different `settings_hash` (the operator's `retry_missing_moves` re-runs them). A failed combined step saves the block without `combined`.

**`result_json.playoff_targets` (2026-11-14, D-264, flag `league.playoff_targets`).** Baseline runs saved while the flag is on carry the playoff targets block computed by the weekly job (`league_projections/playoff_targets.compute`): settings and their hash, the league's trade deadline week, baseline week figures, `sellers` (one entry per other team: name, playoff probability in the run, whether it was selling when the job ran, and the roster's Sleeper owner and co-owner ids, which the read uses to look saved outlooks up again; the outlook itself is not stored), `skipped` (why no simulation ran, if none did), `pool_size`, `candidates_total`, up to 8 `rows` (player, the team he is on, lineup gain, who he replaces, playoff chance now → after) and `elapsed_ms`. Shape: [contract](plans/league-projections/playoff-targets/contract.md) §6.1. A failed or timed-out step saves no block. It is never served as saved (reads strip it) and it shares `result_json`'s retention. `snapshot_json`, `input_hash` and `snapshot_hash` are unaffected: the owner ids travel in the capture side channel, outside the snapshot. No table or column was added.
Calibration native MFL range inputs add no tables. Frozen source/proof JSON records original native bounds, explicit partition totals, the representative-template-only role of slot arrays, account/native-franchise/canonical-seat provenance and unchanged fixed holdings. `calibration_native_lineup.py` joins `_ENGINE_CODE_MODULES` because both owner engines consume its optional exact assignment. Existing code-currentness and complete Calibration source hashes cover helper changes; no stored page is re-labeled current without matching source identity.

### founder_label_overrides

Founders' review ([design](plans/founder-review/design.md) §3): the founder's correction of a win-now season-signal player label. One row per **(player_id, scope)**; deleting the row returns the player to the engine's label in that scope. Written only by `POST /api/founder/labels`; read by `server._season_evidence` (every row, once per usable evidence build) → `season_value.with_label_overrides` → `league_profile`. New table: `metadata.create_all`, no `migration_cols` row.

| Column | Type | Notes |
|---|---|---|
| `player_id` | String, PK | Sleeper player id (QB/RB/WR/TE; never a pick) |
| `scope` | String, PK | `all` (RB / WR / TE: every league) \| `superflex` / `single_qb` (QB: leagues of that QB format, `season_value.qb_scope` of the lineup slots). Any position can take a narrower scope later (e.g. TE premium) without a migration |
| `label` | String, not null | `cornerstone` \| `win_now` \| `rebuild` \| `depth` (`season_value.OVERRIDE_LABELS`). A value, not per-label booleans: a multi-label model would widen the key to `(player_id, scope, label)` |
| `set_by` | String, not null | the founder's account id (`sess["user_id"]`). Account deletion sets it to `deleted_user` and keeps the row (a judgment about an NFL player and an engine input); exported with the account (`accounts._EXPORT_TABLES`) |
| `set_at` | String, not null | ISO UTC; changes only when the label changes |

