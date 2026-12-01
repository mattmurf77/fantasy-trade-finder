"""
analytics_taxonomy.py — single source of truth for analytics event names.

Analytics platform P0 (docs/plans/analytics-platform/lld.md §1.1/§6.4b; HLD
§2.2). Three registries live here:

  ALLOWED_CLIENT_EVENTS — the client-fired allowlist enforced by
      POST /api/events (moved out of server.py at P0; server.py imports it).
      New client event types require a tracking-plan addendum first
      (default-deny; unknown types are counted + dropped, never 4xx'd).

  SERVER_FIRED_EVENTS — every event name the backend itself writes via
      database.record_event(). These are server-authoritative: rows carry
      event_id=NULL forever (LLD §6.2) and clients may NEVER submit them
      through /api/events.

  FUNNEL_CRITICAL — client events the SDK queue must retain under overflow
      (drop-last policy, LLD §3.4). Hand-mirrored into each client SDK port
      and copy-checked by eng-qa until OQ-5 promotes it to generated JSON.

Import-time invariant: the client and server namespaces are disjoint. A
collision would let a client forge a server-authoritative row (or make
reports double-count), so the module refuses to import on one.
"""

from __future__ import annotations

# Server-side registries that already encode server-authoritative names.
from .database import _EVENT_TO_USER_COL, _RANK_STREAK_EVENTS

# ---------------------------------------------------------------------------
# Client-fired allowlist (enforced by POST /api/events)
# ---------------------------------------------------------------------------
# Event names + envelope are a cross-client contract — see
# docs/cross-client-invariants.md and the tracking plan
# (docs/business/analytics/2026-07-17-tracking-plan-v2.md).

ALLOWED_CLIENT_EVENTS: frozenset[str] = frozenset({
    # Lifecycle / navigation
    "app_opened", "app_backgrounded", "screen_viewed", "client_error",
    # Observability addendum (tracking plan v2, 2026-07-19): universal API-
    # failure signal from the client wrapper + explicit screen-exit so dwell
    # time has a real terminator instead of a next-screen_viewed inference.
    "api_request_failed", "screen_left",
    # Pre-auth funnel
    "signin_attempted", "signin_succeeded", "signin_failed",
    "league_selected", "demo_entered",
    # Ranking
    "rank_method_selected",
    # Trades
    "find_trades_tapped", "trade_card_viewed", "trade_flagged",
    "match_opened",
    # Time to trade suggestion (addendum docs/business/analytics/
    # 2026-10-20-time-to-suggestion-events.md v2): R2/R2b, the AC-L1 outcome
    # of an R1 tap — exactly one of the two per `search_id`. NON_INTENT
    # (analytics_queries.NON_INTENT_EVENTS): a system outcome echoing the tap,
    # which already counts the user. Registered in the SAME commit as the
    # emitters (mobile/src/state/tradeSearchTrace.ts).
    "trade_first_card_shown", "trade_first_card_failed",
    # deck_buffer_empty (granted, analytics-lead ruling 30): the user reached
    # the last ready card while the deck was still building and no next page
    # was local — an AC-L4 failure. NON_INTENT. Same commit as its emitter.
    "deck_buffer_empty",
    # TikTok-discovery deck engine (docs/plans/tiktok-discovery/). The F1
    # /api/events derives verified, owned viewed/undo outcomes only after
    # taxonomy filtering and successful ingestion. These analytics rows
    # also feed F8 offline evaluation. deck_reranked is F4 telemetry.
    "deck_card_viewed", "swipe_undone", "deck_reranked",
    # F9 (deck.first_session) — activation instrumentation. Client-fired
    # only on the user's first deck for a league (server-marked
    # `first_deck` job field) while the flag is on: first_session_like =
    # position of the session's FIRST like; first_session_deck_completed =
    # session-one deck completion; first_session_adaptation_shown = the
    # honest mid-deck adaptation moment rendered.
    "first_session_like", "first_session_deck_completed",
    "first_session_adaptation_shown",
    # Engagement
    "push_opened",
    # Onboarding & conversion plan (docs/plans/onboarding-conversion/plan.md)
    "apple_prompt_shown", "apple_prompt_accepted", "apple_prompt_declined",
    "apple_prompt_dismissed",
    "quickset_prompt_shown", "quickset_prompt_accepted",
    "quickset_prompt_snoozed",
    "trade_card_shared",
    "coach_mark_shown", "coach_mark_dismissed",
    "celebration_shown", "deck_exhausted_viewed",
    # Guided avatar tour (docs/plans/onboarding-conversion/guided-avatar-script.md §6)
    "guide_step_shown", "guide_step_advanced", "guide_step_skipped",
    "guide_tour_dismissed", "guide_tour_completed",
    # Draft Room per-player actions (draft-extensions W1, lld §2.2 / §4.1;
    # tracking-plan addendum docs/business/analytics/2026-08-06-draft-room-
    # w1-addendum.md). The Draft Room shipped with ZERO track() calls — D0's
    # first deliverable is that the bridge row and the new row actions are
    # measurable at all. NOTE: the anchor WRITE itself stays server-fired
    # (`anchor_answered`, now carrying `via`); these four are the client-side
    # intent/exposure signals the server cannot see.
    "draft_room_row_menu_opened", "draft_room_action_taken",
    "draft_room_coverage_nudge_shown", "draft_room_rank_rookies_tapped",
    # ESPN Connect WebView cookie capture (Phase 1b, flag
    # `espn.webview_capture`; scope docs/plans/espn-connect-webview/scope.md).
    # Client-only intent/exposure signals for the in-app ESPN login →
    # native-cookie-store capture flow. `espn_connect_captured` /
    # `_abandoned` carry `saw_otp` so we can measure how often the Disney SSO
    # one-time-code step gates the flow. The cookies themselves are NEVER an
    # event property — nothing but the two credential strings leaves the
    # WebView, and they go to POST /api/espn/link, not analytics.
    "espn_connect_opened", "espn_connect_otp_step",
    "espn_connect_captured", "espn_connect_abandoned",
    # #321 (2026-08-16): the connect flow's first FAILURE event — fired when
    # the server refuses (or can't judge) a captured pair at store time.
    # `reason` distinguishes wrong_account / bad_credentials / unavailable,
    # so the identity-binding rejection is measurable and the R10
    # migration's re-sign-in wave has a signal.
    "espn_connect_store_rejected",
    # ── P0 remediation batch, 2026-08-11 ────────────────────────────────
    # Plans: docs/plans/audit-p0-remediation/{hld,lld-p0-7,plan-p0-7}.md.
    # Tracking-plan addendum (the precondition this module's docstring
    # demands): docs/business/analytics/2026-08-11-p0-7-addendum.md.
    #
    # REGISTERED BEFORE ANY EMITTER SHIPS. This registry is default-deny
    # behind a 200 (analytics_ingest.py counts + drops), so a name that
    # lands after its track() call is a silent data loss with a
    # success-shaped response. Four instances of exactly that already
    # exist in this tree: the NULL-`platform` incident, `invite_shared`
    # and `deck_regenerated` (both below), and `celebration_fired` (a
    # typo the CLIENT fixes by rename — no alias here).
    #
    # `tab_selected`, `league_view`, `experiment_exposed` and
    # `quickset_abandoned` are ALSO added to
    # analytics_queries.NON_INTENT_EVENTS — INTENT is a deny-list, so
    # without that these impression-class names would step-change DAU/WAU
    # on ship day and break every retention series at that seam.
    #
    # P0-7 — navigation + League surfaces (mobile only; web and the
    # extension fire none of these).
    "tab_selected",
    "league_view", "league_basis_changed", "league_subset_changed",
    "league_team_opened", "league_home_action_tapped",
    # P0-7 — Send in Sleeper. The ATTEMPT and the FAILURE are client-only
    # signals: a tap that never reaches the server, a network/timeout
    # error, and the pre-identity refusals (feature_disabled, no_user,
    # test_mode_propose_disabled) the server cannot attribute to a user.
    # The SUCCESS is server-fired — see SERVER_FIRED_EVENTS below.
    "sleeper_send_attempted", "sleeper_send_failed",
    # P0-3 — the invite loop. `invite_shared` is NOT new: it has been
    # fired by InviteLeaguematesBanner.tsx since it shipped and dropped
    # on the floor every time, which is why "the invite loop converts
    # zero" has never actually been measurable. Registering it is a bug
    # fix, not an addition.
    "invite_shared", "invite_link_opened", "invite_league_pinned",
    "invite_pin_failed",
    # P0-7 §6 F1 — exposure, not assignment. `experiment_exposed` is
    # already in FUNNEL_CRITICAL (below) and in the mobile SDK's mirror
    # (events.ts) but was NEVER in this allowlist, so anything that fired
    # it was dropped: a live instance of this file's own trap.
    # backend/experiments.py uses assignment as an exposure proxy and
    # reports the dilution; every A/B read is diluted until this lands.
    "experiment_exposed",
    # P0-7 §6 F3/F4 — the Quick Set per-rung drop-off curve. quickset_
    # completed is server-fired PER COMPLETED POSITION, so a user who does
    # three rungs of QB and quits is invisible today. quickset_step_
    # advanced stays INTENT (it is real ranking intent); quickset_
    # abandoned is an outcome/impression signal and is NON_INTENT.
    "quickset_step_advanced", "quickset_abandoned",
    # P0-8/9 D-4 (approved fold-in) — the post-Quick-Set deck reveal
    # counter. Fired by TradesScreen.tsx's diff-banner effect since it
    # shipped and dropped every time, so the S5 reveal — the number the
    # trades-first hypothesis turns on — has never been readable in
    # production. Registration only: the emitter already exists.
    "deck_regenerated",
    # League Summary outlook strip (#169 frame E, scope.md §1a; flag
    # `outlook.odds`) — the collapsed-strip expand/collapse toggle. NOT
    # funnel-critical; zero volume until the flag lights (specced now
    # because the operator rejected the analytics waiver 2026-08-11).
    "outlook_strip_toggled",
    # ── Feedback #297 / #299 / #302, 2026-08-11 ──────────────────────────
    # Tracking plan (the addendum this module's docstring demands):
    # docs/feedback/items/297-lineup-impact-single-pin/analytics.md.
    # The operator REJECTED both build agents' analytics waivers.
    #
    # Only TWO names are added, and both are also listed in
    # analytics_queries.NON_INTENT_EVENTS in this same commit — INTENT is
    # derived by SUBTRACTION, so a name added here and nowhere else
    # step-changes DAU/WAU with no error and no log.
    #
    #   lineup_impact_unavailable — #297. The honest-empty "Starting
    #     lineup" row rendered by the in-league calculator when the server
    #     omits `starter_impact`. An IMPRESSION the server cannot see: the
    #     server knows it omitted the field, it does not know the client
    #     reached the both-sides-populated state that renders the row.
    #
    #   league_team_closed — #299/#302. The EXIT half of the League team
    #     drill-in. The ENTER half is `league_team_opened` (P0-7, above) and
    #     is NOT duplicated: this event deliberately does not re-register a
    #     "focused" name. #302's entire claim is that the drill-in now HAS
    #     exits; `via` is the only way to learn which one users find.
    "lineup_impact_unavailable",
    "league_team_closed",
    # ── Feedback #300, 2026-08-12 ───────────────────────────────────────
    # Tracking plan (the addendum this module's docstring demands):
    # docs/feedback/items/300-league-rankings-trade-candidates/analytics.md.
    # The operator flipped `league.pos_candidates` +
    # `league.player_trade_handoff` ON at ship (d207b03) AND waived the
    # simulator gate and the Maestro run, so these two events are the only
    # evidence that will ever exist that the feature works in the wild.
    #
    # Exactly ONE of the two is also listed in
    # analytics_queries.NON_INTENT_EVENTS, in this same commit — INTENT is
    # derived by SUBTRACTION, so a passive name added here and nowhere else
    # step-changes DAU/WAU with no error and no log.
    #
    #   league_pos_candidates_viewed — the EXPOSURE half, and NON_INTENT.
    #     Fires when the user reaches the single-position candidate view
    #     (the exact `candidatePos` memo the divider's own render gate
    #     reads). Without it, a zero on the action below is unreadable:
    #     nobody found the feature vs nobody wanted it. There is no
    #     existing event to hang this on — `league_view` fires ONCE per
    #     mount, before any pill is tapped; `league_subset_changed` fires
    #     on the All/Starters/Bench control only (a position-pill tap
    #     emits nothing today, anywhere); and `league_team_opened` fires
    #     only for users who already acted, which is the population whose
    #     absence is the thing being measured.
    #
    #   league_candidate_pinned — the ACTION half, and INTENT. The Offer /
    #     Target row action: pins give/receive through useFinderTargets and
    #     routes to the trade finder. This is the feature's conversion
    #     moment and the one number worth reading.
    "league_pos_candidates_viewed",
    "league_candidate_pinned",
    # ── P1 remediation, commit T1 — 2026-08-11 ──────────────────────────
    # Plans: docs/plans/audit-p1-remediation/{HLD-p1.md §A.2, LLD-p1-1-2.md
    # §10, LLD-p1-5.md §8}. Binding operator decisions: DECISIONS-p1.md.
    #
    # T1 is deliberately a REGISTRATION-ONLY commit and it lands BEFORE any
    # P1 client emitter, because this registry is default-deny behind a 200
    # (analytics_ingest.py counts + drops, no error signal on either side).
    # A name that arrives after its track() call is silent, unrecoverable
    # data loss with a success-shaped response.
    #
    # `share_package_created` and `invite_cta_shown` are ALSO added to
    # analytics_queries.NON_INTENT_EVENTS in this same commit — INTENT is
    # derived by SUBTRACTION, so a name registered here and nowhere else
    # ships as INTENT and step-changes DAU/WAU on the day its emitter goes
    # live. `calc_trade_shared` and `invite_cta_tapped` stay INTENT: both
    # are real user decisions.
    #
    # NOT REGISTERED HERE, ON PURPOSE — three sets of names people will
    # expect to find and must not assume are missing by accident:
    #   * `tier_board_shared` — CANCELLED by D-P1-12 (sharing of rankings /
    #     tier boards is not a product surface). Its routes are now flag-off.
    #   * `email_captured` — CANCELLED by AN-6 (operator skipped the event).
    #   * `sleeper_connect_opened/_failed/_captured/_abandoned` (P1-10) —
    #     DEFERRED, not dropped. Their naming decision AN-1 is still open
    #     with the operator, and this file is default-deny, so guessing a
    #     name here would be worse than waiting. **A T1 AMENDMENT COMMIT IS
    #     REQUIRED** for them before P1-10's client wiring ships. This file
    #     is NOT final.
    #
    # P1-1/2 — the share loop. `calc_trade_shared` is a REPAIR, not a new
    # signal: TradeCalculatorScreen.tsx has fired it since it shipped while
    # the name was absent from this set, so every envelope was dropped
    # behind a 200. There is NO historical series for it, which is also why
    # the P1 build could safely narrow its firing conditions.
    "calc_trade_shared", "share_package_created",
    # P1-5 — the promoted invite CTA. `invite_shared` is NOT re-added: P0-3
    # registered it above and T1 only EXTENDS its prop row (see
    # CLIENT_EVENT_PROPS). Re-adding a name is harmless in a set but the
    # prop-row edit is not, and the two are easy to confuse.
    "invite_cta_shown", "invite_cta_tapped",
    # ── #295/#296/#305 mock-draft family, 2026-08-13 ─────────────────────
    # Registration-ONLY commit, ordered FIRST on branch mock-draft-fix
    # (INV-11): this registry is default-deny behind a 200, so a name that
    # arrives after its track() call is silent data loss. All five are
    # CLIENT-fired (one family, one namespace — no SERVER_FIRED_EVENTS
    # sibling exists or may be added without a rename; the #292 server-side
    # bulk-clear emits nothing). `mock_completed` and `mock_create_refused`
    # are NON_INTENT — their analytics_queries.NON_INTENT_EVENTS rows land
    # in this SAME commit (the DAU-seam rule; see that file's block comment).
    # `platform` on every row is the LEAGUE platform from the session league
    # cache (the InLeagueCalculator convention), never the device platform.
    "mock_started", "mock_pick_made", "mock_completed", "mock_abandoned",
    "mock_create_refused",
    # ── #322–#327 mock-draft room UI (G2), 2026-08-16 ────────────────────
    # Operator-approved extension of the mock family (scope.md §1 of
    # docs/feedback/items/322-mock-draft-room-ui/): the three new room
    # affordances — team sheet, position filter, pool search. Registered in
    # the SAME change as their emitters (the G-031 lesson: this registry is
    # default-deny behind a 200, so a name that ships after its track() call
    # is silent data loss). All three CLIENT-fired from MockDraftScreen; all
    # INTENT (user gestures). `mock_pool_searched` fires at most once per
    # turn, on the first non-empty query — never per keystroke, and the
    # query string is never sent.
    "mock_team_sheet_opened", "mock_pool_filtered", "mock_pool_searched",
    # Notification-inbox growth surface, 2026-08-13 — the bell's first
    # instrumentation of any kind. Tracking plan:
    # docs/plans/notif-inbox-growth/analytics.md.
    #
    # REGISTERED BEFORE ANY EMITTER EXISTS. This commit adds no track()
    # call anywhere; the client wiring lands two commits later. That order
    # is the whole point — a name that arrives after its track() call is
    # dropped behind a 200 and the data is unrecoverable.
    #
    # `notif_inbox_opened` and `notif_empty_state_shown` are ALSO added to
    # NON_INTENT_EVENTS in analytics_queries.py in THIS commit; see the
    # block there. `notif_row_tapped` stays INTENT — it is the one number
    # this whole batch exists to produce.
    "notif_inbox_opened", "notif_row_tapped", "notif_empty_state_shown",
    # ── Dropped-emitter backlog registration, 2026-08-13 ─────────────────
    # Tracking plan (the addendum this module's docstring demands):
    # docs/business/analytics/2026-08-13-dropped-emitter-backlog.md.
    #
    # REGISTRATION ONLY — every name below has a LIVE mobile track() call
    # that has been counted-and-dropped (dropped_unknown_type) behind a 200
    # since it shipped. This is the remainder of the 2026-08-11 sweep that
    # found 33 of 73 emitted names unregistered (G-031); most are teardown
    # S3/S4 instrumentation whose metrics have been dark since ship.
    # NO new emitter ships in this commit; prop rows below mirror what the
    # shipped emitters actually send TODAY.
    #
    # Eight of these are impression / dismissal / exposure class and land
    # in analytics_queries.NON_INTENT_EVENTS in this SAME commit (the
    # DAU-seam rule; see that file). The rest are real user decisions and
    # stay INTENT — which still moves INTENT coverage on ship day, so the
    # seam date is recorded in the addendum.
    #
    # DELIBERATELY ABSENT: `quickset_completed`. The client emitter in
    # QuickSetTiersScreen.tsx collided with the server-fired name —
    # registering it here would trip the import-time disjointness assert
    # below and take the app down at boot. The client emitter is REMOVED in
    # this same commit; its `onboarding` prop (was this walk an onboarding
    # return?) is the one signal that dies with it, recorded as accepted
    # loss in the addendum. CORRECTION (2026-08-24): the server row was
    # believed to fire "per completed position on the scoped save" — it
    # actually fires per via:'quickset'-tagged tier COMMIT, and no client
    # sent that tag until the 2026-08-24 mobile fix, so the row was dark
    # the whole time. Per-position completion is derived from the client's
    # `quickset_step_advanced` (tier_index == tier_count - 1). See
    # docs/business/analytics/2026-08-24-quickset-via-gap.md.
    #
    # Interrupt arbiter + prompt surfaces (teardown S4 PRD-04,
    # flag ux.prompt_arbiter):
    "prompt_shown", "apple_banner_dismissed",
    "push_primer_shown", "push_primer_accepted", "push_primer_dismissed",
    # Help surface (teardown S4 PRD-01, flag ux.help_surface):
    "help_opened", "help_read_more_tapped",
    # Player context menu (teardown S3 PRD-02, flag ux.player_context_menu):
    "player_menu_opened",
    # Undo affordances (teardown S3 PRD-03 toast-undo family):
    "calc_clear_undone", "match_dismiss_undone", "suppression_undo_tapped",
    # Trades deck card actions + pin lifecycle:
    "deck_summary_viewed", "demo_bridge_tapped",
    "trade_asset_removed", "trade_edit_in_calculator_tapped",
    "trade_keep_side_tapped", "trade_pin_cleared",
    "trade_swap_suggest_opened", "untouchable_toggled",
    # Trios entry + session exposure (onboarding 8b retention metric):
    "trio_entry_tapped", "trio_session_started",
    # Settings:
    "notif_denied_settings_shown", "notif_denied_settings_tapped",
    "pick_pricing_mode_changed", "stud_tax_mode_changed",
    # Guided tour re-enable (Settings row; the tour family is above):
    "guide_tour_reenabled",
    # Rating prompt REQUEST (growth.rating_prompt) — the OS decides whether
    # a dialog actually appears; we can only instrument the request:
    "rating_prompt_requested",
    # ── Premium rankings import v1, 2026-08-15 ([D-058]) ─────────────────
    # Scope block (the addendum this module's docstring demands):
    # docs/plans/connected-rankings/build-v1-premium-import/scope.md §1.
    #
    # REGISTERED BEFORE ANY EMITTER SHIPS — this registry is default-deny
    # behind a 200 (analytics_ingest.py counts + drops), so a name that
    # arrives after its track() call is silent, unrecoverable data loss
    # with a success-shaped response. Both names are MOBILE-fired; the
    # backend fires neither (the server never sees the file — presets are
    # parsed client-side and arrive as the `rows` payload of
    # POST /api/rankings/import-match).
    #
    # BOTH are NON-INTENT and both land in
    # analytics_queries.NON_INTENT_EVENTS in this SAME commit — INTENT is
    # derived by SUBTRACTION, so a passive name registered here and
    # nowhere else step-changes DAU/WAU on the day its emitter ships. They
    # describe pipeline mechanics mid-flow; the INTENT event for this
    # funnel is the apply (`rankings_import_applied`, server-fired below).
    #
    #   rankings_preset_detected — a premium CSV's header signature matched
    #     a known source and the user cleared the confirmation step.
    #     `source` ∈ {dynasty_nerds, dlf} (the flag-name enum, mirrored in
    #     docs/cross-client-invariants.md); `via` ∈ {browser, file} (in-app
    #     browser capture vs file picker / "Open in FTF"); `set_confirmed`
    #     is TRUE when the user CHANGED the inferred value system/format —
    #     the addendum's `rankings_preset_confirm_changed` folded into one
    #     event rather than split across two names.
    #
    #   rankings_preset_fallback — a file arrived with no matching
    #     signature, so the generic column-mapping UI took over. `via` only:
    #     with no recognized signature there is no honest `source` to send,
    #     and guessing one would poison the enum.
    #
    # NOT registered: any event carrying a player value. Premium imports are
    # order-only; Value/Trend/PPG columns never enter FTF, analytics least
    # of all.
    "rankings_preset_detected", "rankings_preset_fallback",
    # ── Guided Onboarding v2 addendum, 2026-08-15 ───────────────────────
    # Plan: docs/plans/guided-onboarding-v2/{PRD.md,scope.md} §1;
    # event-state verdicts in DELTA-2026-08-15.md §E.
    #
    # REGISTERED BEFORE ANY EMITTER SHIPS (FR-E8 / G-031 / G-036) — the
    # registry is default-deny behind a 200, so a name that lands after
    # its track() call is silent data loss with a success-shaped response.
    # All five are mobile-only; the guide is not a web/extension surface.
    #
    # `guide_step_suppressed` is the FR-E5 measurement: `requestStep` drops
    # silently today (useGuide.ts:94), so every deferral is invisible.
    # `quickset_started` is the client-observable INTENT half of the
    # QuickSet walk — `quickset_completed` is SERVER-fired (see the
    # DELIBERATELY ABSENT note above) and can never be a client receipt.
    # `outlook_saved` / `finder_target_pinned` / `awaiting_segment_viewed`
    # are the adoption receipts the v2 beats retire against.
    #
    # NOT here, on purpose: `trade_sent` and the MFL/ESPN send-attempt rows
    # (PRD Phase 2, not built), and any client `quickset_completed`.
    #
    # `guide_step_suppressed` and `awaiting_segment_viewed` are
    # suppression / impression class and belong in
    # analytics_queries.NON_INTENT_EVENTS before their emitters ship —
    # INTENT is a deny-list, so taxonomy growth is intent-by-default and
    # admitting them would step-change DAU at the emitter's ship date.
    "guide_step_suppressed",
    "outlook_saved", "finder_target_pinned", "quickset_started",
    # ── Team Review (#357/#358/#359, flag `trades.team_review`) ──────────
    # Registered in the SAME commit as the emitters (the NULL-`platform`
    # lesson). `team_review_beat_viewed` and `team_review_exited` are
    # impression/terminator class and are classified in
    # analytics_queries.NON_INTENT_EVENTS — INTENT is a deny-list, so leaving
    # them out would let one flow mint six user-days and step-change DAU on
    # ship day. `team_review_opened` and `team_review_action_taken` ARE intent
    # and are deliberately absent from that set: the first is "I asked for a
    # read of my team", the second changes engine configuration.
    "team_review_opened", "team_review_beat_viewed",
    "team_review_exited", "team_review_action_taken",
    "awaiting_segment_viewed",
    # ── Roster-first setup (flag `trades.roster_setup`) ──────────────────
    # Spec: docs/plans/roster-first-trade-setup/analytics.md §2; addendum
    # docs/business/analytics/2026-11-10-roster-setup-events.md. Registered
    # in the SAME commit as the mobile emitters (the NULL-`platform` lesson).
    # Mobile-only. `roster_setup_shown` (an impression the user did not ask
    # for on the first-pass entry) and `roster_setup_skipped` (the terminator for a
    # non-completing entry) are classified in
    # analytics_queries.NON_INTENT_EVENTS; the other four are intent. No
    # per-tap client event: per-asset writes are already logged server-side
    # by asset_pref_added / asset_pref_removed.
    "roster_setup_shown", "roster_setup_toggles_done",
    "roster_setup_rank_saved", "roster_setup_completed",
    "roster_setup_skipped", "roster_setup_prompt_tapped",
    # Step 2 as one-page tier placement (flag `trades.roster_tier_rank`,
    # 2026-11-11, docs/plans/roster-first-trade-setup/scope-tier-rank.md §1.7).
    # Fires once when every per-position save from one Save tap succeeded with
    # >=1 moved player. INTENT (a deliberate board write), so it is NOT in
    # analytics_queries.NON_INTENT_EVENTS.
    "roster_setup_tiers_saved",
    # ── Team overhaul (flag `overhaul.enabled`, BUILD-CONTRACT §2) ────────
    # Registered in the SAME commit as the mobile emitters. All four are
    # deliberate user actions (start a plan, pick a roadmap, confirm a send
    # batch, ask for a fallback tier) and therefore INTENT — none is listed
    # in analytics_queries.NON_INTENT_EVENTS. Props are ids/counts/enums only.
    "overhaul_started", "overhaul_roadmap_selected",
    "overhaul_batch_requested", "overhaul_fallback_requested",
    # ── Decline-reason capture, 2026-08-17 ──────────────────────────────
    # Spec: docs/plans/decline-reason-capture/SPEC.md §6 (operator-approved;
    # it IS the tracking-plan entry for these two names).
    #
    # REGISTERED BEFORE ANY EMITTER SHIPS — the registry is default-deny
    # behind a 200, so a name that lands after its track() call is silent,
    # unrecoverable data loss with a success-shaped response. Mobile-only:
    # web and the extension have no trade deck.
    #
    # CLIENT-fired, not server-fired, and the split is deliberate. The
    # DURABLE truth of a reasoned pass is the `trade_pass_reasons` row the
    # route upserts plus the `deck_outcomes` action='pass' — neither is
    # forgeable and neither depends on this allowlist. These two names are
    # the CLIENT-side receipt: they
    # carry `ms_since_render`, which only the emitter knows, and they fire
    # at the tap rather than at the write. The server keeps firing
    # `match_swiped` on the pass exactly as the ✕ did, so no existing funnel
    # moves and nothing double-counts a disposition.
    #
    #   trade_pass_layer1 — the tile tap. It carries the DISPOSITION: there
    #     is no separate pass event any more, because there is no ✕.
    #   trade_pass_layer2 — the option tap, or the free-text send.
    #
    # Layer-1-WITHOUT-layer-2 is the metric this pair exists to produce (a
    # tile people tap but never drill into means that category's options are
    # wrong or missing), so both stay INTENT and neither belongs in
    # analytics_queries.NON_INTENT_EVENTS: both are real user decisions, and
    # every user who fires one has already fired trade_card_viewed on the
    # same card, so admitting them cannot step-change DAU/WAU.
    #
    # NOT registered, and never to be: the user's free text. It is stored
    # on the trade_pass_reasons row and nowhere else (SPEC §3.4) — no prop
    # below carries it, `has_free_text` is a BOOLEAN, and no event in this
    # family may gain a text prop.
    "trade_pass_layer1", "trade_pass_layer2",
    # ── Deck double-fire guards, 2026-08-18 ─────────────────────────────
    # Tracking-plan addendum (the precondition this module's docstring
    # demands): docs/business/analytics/2026-08-18-swipe-guard-blocked.md.
    # Origin: docs/reviews/2026-08-18-bug-sweep/ticket.md §B4; D-068 is the
    # decision that DEFERRED this event, and G-049 the gotcha it leaves open.
    #
    # `advance()` in TradesScreen.tsx has two early-return double-fire
    # guards. When either rejects a disposition the user's ✕/✓/swipe does
    # NOTHING and, until this row, produced NO telemetry of any kind — the
    # B4 user tapped through a permanent stall and generated zero events, so
    # a human report was the only detector. One name, two guards, told apart
    # by the `guard` prop (swipe_undo | decline_reasons) so "is anyone stuck
    # on the deck?" stays one query.
    #
    # CLIENT-fired and unforgeable-by-design-irrelevant: the server never
    # learns that a tap was swallowed, which IS the finding. It may never
    # appear in SERVER_FIRED_EVENTS (the disjointness assert below).
    #
    # NOT in FUNNEL_CRITICAL, deliberately. That set is the SDK's drop-LAST
    # policy under queue overflow, hand-mirrored in mobile/src/api/events.ts
    # (unchanged by this commit). Beyond "diagnostic, not a pre-auth funnel
    # primitive": a trapped user is the one most likely to overflow the
    # queue, so drop-last would make their guard rows evict signin_* and
    # experiment_exposed. This is the event that SHOULD go first.
    #
    # NOT in analytics_queries.NON_INTENT_EVENTS, deliberately — the one
    # case in this file where that omission is argued rather than an
    # oversight. INTENT is derived by SUBTRACTION, so the test is whether
    # admitting it step-changes DAU/WAU: it cannot. (a) It is a real user
    # gesture the app REFUSED — the class of sleeper_send_failed, which is
    # INTENT. (b) Every emission is preceded on the same card in the same
    # session by trade_card_viewed, which is INTENT and fires on every card
    # reaching the top of the deck, so no new user-day exists to add. The
    # decline-reason pair above was admitted on exactly this argument.
    #
    # VOLUME: the emitter fires on a LADDER of blocked_n (1,2,3,5,10,25) per
    # (card, guard) with a 50-row session cap — six rows per trapped card,
    # never unbounded. Analysis reads max(blocked_n), NEVER count(rows).
    "swipe_guard_blocked",
    # ── #362 standing offers, 2026-08-19 ────────────────────────────────
    # Tracking-plan addendum: docs/feedback/items/362-standing-offer/prd.md
    # §5 (single-session pipeline; the addendum waiver is scope.md §4).
    #
    # A standing offer is a user's generalised, time-boxed, team-targeted
    # intent to trade one player for any pick of a round in one league.
    # These four are CLIENT-fired because all four moments happen in the
    # sheet / manage screen and the server cannot see the prompt at all —
    # the impression half of the health metric (prompted ÷ posted) exists
    # nowhere else. The fifth name, `standing_offer_card_shown`, is
    # SERVER-fired: the client cannot know an injection happened without the
    # server telling it, which would be a round trip for an impression.
    #
    # COUNTS ONLY, NEVER ID LISTS — `seasons` and `teams` are integers and
    # `team_user_ids` is never an analytics prop. That is R-19 (privacy: the
    # recipient learns THEY were selected, never who else was, and never who
    # was excluded) enforced at the taxonomy, not just at the payload.
    #
    # NOT in FUNNEL_CRITICAL: a side surface, not a step in the
    # sign-in → suggestion loop.
    #
    # NON_INTENT_EVENTS verdicts (classified in analytics_queries.py in this
    # SAME commit — INTENT is derived by SUBTRACTION, so an omitted
    # impression-class name silently inflates DAU/WAU):
    #   standing_offer_prompted     → NON-INTENT (a passive impression; the
    #                                 user did nothing but swipe, and the
    #                                 swipe already counted them)
    #   standing_offer_skipped      → NON-INTENT (dismissal class, like
    #                                 quickset_abandoned; every skip is
    #                                 preceded by a prompted on the same
    #                                 card in the same session)
    #   standing_offer_posted       → INTENT (a deliberate broadcast)
    #   standing_offer_revoked      → INTENT (a deliberate retraction)
    "standing_offer_prompted", "standing_offer_posted",
    "standing_offer_skipped", "standing_offer_revoked",
    # ── Receipts, 2026-08-21 (docs/plans/receipts/, PRD DR-9) ────────────
    # Registered in the SAME commit as the emitters
    # (mobile/src/screens/ReceiptsScreen.tsx), the default-deny rule this
    # file's docstring states: a name that arrives after its track() call is
    # dropped behind a 200 and the data is unrecoverable.
    #
    # `receipts_opened` is INTENT — deliberately ABSENT from
    # analytics_queries.NON_INTENT_EVENTS. Opening your own track record is a
    # deliberate feature engagement, the peer of `find_trades_tapped`, and it
    # is the one number this surface exists to produce (PRD §8.2 makes unique
    # openers per week the primary success metric). Fires once per RESOLVED
    # payload, not per render, so a re-render cannot inflate it.
    #
    # `receipts_window_changed` IS in NON_INTENT_EVENTS (that row lands in
    # this same commit) — it is navigation, the `tab_selected` class. Every
    # emission is preceded on the same screen by receipts_opened, which is
    # already intent, so there is no user-day it could add. It also cannot be
    # a cohort switch: the chips select a field of a payload already in
    # memory and never refetch.
    "receipts_opened", "receipts_window_changed",
    # ── #384 merged calculator + finder, 2026-08-22 ─────────────────────
    # Tracking-plan addendum (the precondition this module's docstring
    # demands): docs/business/analytics/2026-08-22-384-calc-finder-
    # addendum.md. Origin: docs/feedback/items/384-calc-finder-merge/
    # review-2026-08-22-e2e.md §Analytics, which found the W4 tour firing
    # three names this registry had never heard of.
    #
    # This registry is default-deny behind a 200 (analytics_ingest.py counts
    # + drops), so every name below has been — or would have been —
    # SILENTLY dropped with a success-shaped response. `calc_tour_started`,
    # `calc_tour_ended` and `calc_tour_beat_missing` already have live
    # emitters (mobile/src/utils/calcTour.ts:100/53/72); the rest land with
    # their emitters in the same change.
    #
    # All MOBILE-fired; web and the extension have neither the merged
    # calculator nor the deck. Six of the fourteen are also added to
    # analytics_queries.NON_INTENT_EVENTS in this SAME commit — INTENT is
    # derived by SUBTRACTION, so a passive name registered here and nowhere
    # else step-changes DAU/WAU on ship day, silently and permanently.
    #
    # Calculator tour (screen 'TradeCalculator'). The tour AUTO-starts on
    # landing, which is exactly why all three are NON_INTENT: admitting them
    # would promote every calculator visit to a user-day (the
    # `trio_session_started` mount precedent).
    "calc_tour_started", "calc_tour_ended", "calc_tour_beat_missing",
    # Calculator interactions — all three are real user decisions and stay
    # INTENT (deliberately absent from NON_INTENT_EVENTS): a mode switch is a
    # configuration change (the `league_basis_changed` / `stud_tax_mode_changed`
    # peers), adding an asset is the calculator's core gesture (the
    # `finder_target_pinned` peer), and clearing is a deliberate destructive
    # action whose undo (`calc_clear_undone`) is already INTENT.
    # `calc_include_players_toggled` was registered in W5-B and REMOVED in W6-B
    # (2026-08-22, D-153) together with its control: the operator dropped the
    # Include-players toggle — the canvas is now always the anchor — so the
    # name had no emitter and no plan. A dead registration is noise, not
    # forward compatibility.
    "calc_mode_switched",
    "calc_asset_added", "calc_cleared",
    # `calc_find_a_trade_tapped` — the merged calculator's OWN hand-off
    # control (TradeCalculatorScreen, testID calc.find-a-trade). It does NOT
    # duplicate `find_trades_tapped`, which fires only from TradesScreen's
    # own controls: the calculator's control navigates to TradesHome and
    # TradesScreen fires nothing on mount, so one tap still produces one
    # event. A separate name (rather than a `source` value on
    # find_trades_tapped) because the props are the CALCULATOR's state —
    # they are meaningless on the deck's emitter and would hollow out its
    # two-prop row. INTENT: the conversion moment of the whole merge.
    "calc_find_a_trade_tapped",
    # `calc_trade_queued` — #384 W6-A / D-152, the merged calculator's ✓ cell
    # (testID calc.action.confirm). Fires once per TAP, on both outcomes.
    # INTENT, and deliberately absent from NON_INTENT_EVENTS: the tap IS the
    # user's decision to offer this trade — the calculator's equivalent of a
    # deck `like`, which is already INTENT via `trade_proposed`. The server
    # may REFUSE to record it (the counterparty's preferences), but a refusal
    # is the system's answer to a decision the user made, not something shown
    # to them unbidden — the `sleeper_send_attempted` class, not the
    # `prompt_deferred` one. It also cannot open a DAU seam: it can only be
    # reached from a filled canvas, which required `calc_asset_added` (INTENT)
    # on the same screen the same day.
    "calc_trade_queued",
    # Deck (screen 'Trades'). Both are INTENT and deliberately absent from
    # NON_INTENT_EVENTS. `deck_back_to_calculator` is the end-of-deck return
    # to editing — the `trade_edit_in_calculator_tapped` peer, not
    # navigation-class: it is reachable only from a deck the user reached by
    # tapping Find a Trade, so it can add no user-day. `deck_unpin_retry` is
    # a retry after an empty/failed deck, the `find_trades_tapped{source:
    # deck_error_retry}` and `suppression_undo_tapped` peer.
    # `deck_search_all_tapped` (#384 W6-B, D-153) joins them on the same
    # argument: it is the end-of-a-FAIR-deck escape hatch — "search all
    # trades", which drops the canvas anchor and runs the model deck for the
    # same partner. INTENT, same class as `deck_unpin_retry` (a deliberate
    # widening after an exhausted deck), and reachable only from a deck the
    # user reached by tapping Find a Trade, so it opens no DAU seam.
    "deck_back_to_calculator", "deck_unpin_retry", "deck_search_all_tapped",
    # #402/#403 — the shop-a-player window (rev-3: a pushed ShopAsset
    # screen, rev3-spec.md §1; flag trade.shop_asset,
    # docs/feedback/items/402-more-offers-shop/). All four are INTENT and
    # deliberately absent from NON_INTENT_EVENTS (scope.md §1): each is a
    # deliberate tap — `shop_opened` names the TAP that opens the window
    # (a control tap, never an impression), so it fires with screen
    # 'Trades' — where the tap happens — exactly once per open, at the
    # single open path (TradesScreen's `openShopWindow`, the navigate call
    # site; QA round 2 P-3): the give-side "More offers" press when one
    # give asset navigates directly, or the "Shop which player?" chooser
    # row pick (carrying the PICKED asset's position) — the chooser's own
    # open and its Cancel emit nothing. The other three fire from inside
    # the window and carry screen 'ShopAsset': `shop_mode_selected` a
    # mode-chip tap, `shop_positions_selected` the position filter's
    # selection settling into a fetch (rev-3: the row filters all three
    # modes), and `shop_dismiss_undone` the Undo tap inside the held
    # window — its sibling `swipe_undone` is likewise not in the
    # non-intent set. The window's send (#531 follow-up, from the 11-06
    # binary) is the platform send router, whose `sleeper_send_attempted` /
    # `_failed` events carry surface 'shop' (`_succeeded` carries none);
    # before that binary its ✓ reused `calc_trade_queued` (screen
    # 'ShopAsset'), which Shop no longer fires. Its dismiss lands as
    # the server-fired `match_swiped`. None of these needs registration here.
    "shop_opened", "shop_mode_selected", "shop_positions_selected",
    "shop_dismiss_undone",
    # The #384-local pass overlay (plan.md W2 — this page only; the shipped
    # deck keeps DeclineReasonPanel's inline tiles). BOTH are NON_INTENT and
    # both land in NON_INTENT_EVENTS in this same commit.
    #   trade_pass_overlay_opened — the EXPOSURE of the capture surface. The
    #     decision it collects already has two INTENT names
    #     (`trade_pass_layer1` / `trade_pass_layer2`); an overlay the user
    #     opens and dismisses without choosing is precisely a
    #     NON-conversion, and admitting it to INTENT would credit a user-day
    #     to a flow nobody finished (the `rankings_preset_detected`
    #     argument). No new blind spot either way: every emission is
    #     preceded on the same card by `trade_card_viewed` (INTENT).
    #   trade_pass_overlay_dismissed — a TERMINATOR / dismissal, the
    #     `league_team_closed` and `apple_banner_dismissed` class. `banked`
    #     is the boolean that makes the pair readable: dismissed-with-a-
    #     reason-banked vs dismissed-having-said-nothing is the only measure
    #     of whether the overlay presentation costs reasons the inline tiles
    #     were getting. NEVER the free text — that lives on the
    #     trade_pass_reasons row and nowhere else (SPEC §3.4).
    "trade_pass_overlay_opened", "trade_pass_overlay_dismissed",
    # Pass-reason cadence (flag `trade.pass_reason_cadence`, offer-learnings
    # WS3; scope docs/plans/offer-learnings/scope-pass-reason-cadence.md).
    # The deck keeps the plain ✕ and asks only after N consecutive passes, on
    # one card: its ✕ opens a frame of chips + "Just pass". BOTH NON_INTENT and both
    # in NON_INTENT_EVENTS in this same commit:
    #   pass_reason_prompt_shown — an EXPOSURE (the chip frame opened). The
    #     answer is the existing INTENT pair trade_pass_layer1/_layer2.
    #   pass_reason_prompt_dismissed — a DISMISSAL (any no-reason exit). The pass
    #     itself still lands server-side as `match_swiped`.
    # The #384 overlay pair is NOT reused: it measures that one surface (its
    # `banked` prop is that surface's question), and a prop-less `opened`
    # shared by two surfaces could not be split afterwards.
    "pass_reason_prompt_shown", "pass_reason_prompt_dismissed",
    # `prompt_deferred` — REGISTRATION OF A LIVE EMITTER, not a new signal.
    # mobile/src/state/useInterruptCoordinator.ts:170/183 has fired it since
    # the prompt arbiter shipped (flag ux.prompt_arbiter) and every envelope
    # was counted-and-dropped behind a 200, which is why "the tour ate my
    # prompt" (blocked_by:'tour') has never been readable. Its granted twin
    # `prompt_shown` was registered in the 2026-08-13 backlog sweep and this
    # one was missed — the G-031 backlog's last live straggler on this
    # surface. NON_INTENT: a SYSTEM refusal, the exact peer of
    # `guide_step_suppressed`; the user chose nothing and, on the tour lane,
    # was not even shown anything.
    "prompt_deferred",
    # ── Paywall funnel (IAP enablement, 2026-08-28) ──────────────────────
    # Scope: docs/plans/monetization/iap-enablement/scope.md §1; contract:
    # pro-subscription/lld.md §3. REGISTERED BEFORE THE EMITTER SHIPS, and
    # all five land in analytics_queries.NON_INTENT_EVENTS in this same
    # commit — the discipline stated at the top of the P0 block above.
    #
    # These five are the CLIENT ECHO of the purchase funnel, never its
    # truth. Conversion truth is server-side and already exists:
    # `entitlement_granted` (SERVER_FIRED, written by entitlements.grant()
    # off the RevenueCat webhook). A client `paywall_purchase_completed`
    # with no matching grant is a webhook gap, which is exactly the
    # reconciliation these rows exist to make visible.
    "paywall_viewed", "paywall_purchase_initiated",
    "paywall_purchase_completed", "paywall_purchase_failed",
    "paywall_restore",
    # ── Home hub (flag `nav.home_hub`, 2026-10-10) ───────────────────────
    # Scope: docs/plans/home-engagement/scope.md §1. REGISTERED BEFORE THE
    # EMITTERS SHIP (Phase 1 foundations), and both land in
    # analytics_queries.NON_INTENT_EVENTS in this same commit.
    #   home_tile_tapped          — any tap on a Home hub tile, row or button.
    #   standings_segment_changed — the Standings page's view control, on a
    #                               user tap only (never mount). Since the
    #                               single table (2026-11-12) that is the
    #                               Record | Points pill; before it, the
    #                               Current | Projected segment.
    "home_tile_tapped",
    "standings_segment_changed",
    # ── Max PF moves (flag `league.max_pf_moves`, D-258, 2026-11-12) ──────
    # docs/plans/league-projections/max-pf-trade-away/contract.md §9. All
    # three are app-emitted from the user's own Standings card and are
    # registered in the same change as the emitters (one squash-merge).
    #   maxpf_moves_viewed        — the section body became visible (default
    #                               open on render, or the tap that opens it).
    #                               IMPRESSION: in NON_INTENT_EVENTS.
    #   maxpf_move_expanded       — a listed row was opened. INTENT.
    #   draft_order_rule_answered — the once-per-league draft-order question
    #                               was answered (POST returned 200). INTENT.
    # The hand-off rides the existing `finder_target_pinned` (side: give,
    # source: maxpf_moves).
    "maxpf_moves_viewed", "maxpf_move_expanded", "draft_order_rule_answered",
    # ── Playoff targets (flag `league.playoff_targets`, D-264, 2026-11-14) ─
    # docs/plans/league-projections/playoff-targets/contract.md §9. Both are
    # app-emitted from the user's own Standings card and registered in the
    # same commit as the emitters.
    #   playoff_targets_viewed  — the section body became visible. IMPRESSION:
    #                             in NON_INTENT_EVENTS.
    #   playoff_target_expanded — a listed row was opened. INTENT.
    # The hand-off rides the existing `finder_target_pinned` (side: receive,
    # source: playoff_targets).
    "playoff_targets_viewed", "playoff_target_expanded",
    # ── Improve pages and the Home playoff card (D-265, D-270, 2026-11-15) ─
    # docs/plans/league-projections/direction-pages/spec.md §9. App-emitted,
    # registered in the same commit as the emitters.
    #   direction_card_shown  — the playoff card rendered with a
    #                           `team_direction` block, once per mount.
    #                           IMPRESSION: in NON_INTENT_EVENTS.
    #   direction_page_opened — an Improve page gained focus. INTENT.
    # The card's own taps ride `home_tile_tapped` (tiles improve_playoffs,
    # improve_pick, playoff_options; prop `via`). The list bodies' existing
    # events carry the page's route name as the screen on a page.
    "direction_card_shown", "direction_page_opened",
    # ── Usage Trends, 2026-10-10 (docs/plans/usage-trends/scope.md §1) ──────
    # Addendum: docs/business/analytics/2026-10-10-usage-trends-events.md.
    # Registered in the SAME commit as the emitters
    # (mobile/src/screens/UsageTrendsScreen.tsx). Screen opens ride the
    # auto-emitted `screen_viewed {screen: 'UsageTrends'}`; these answer what
    # people DO with a usage signal.
    #   usage_trends_action              → INTENT (Trade / Add / Re-rank tap —
    #                                       the outcome this surface exists for)
    #   usage_trends_availability_opened → NON_INTENT (reads a sheet; the
    #                                       `tab_selected` class)
    #   usage_trends_view_changed        → NON_INTENT (metric / filter chips
    #                                       over a payload already in memory)
    "usage_trends_action", "usage_trends_availability_opened",
    "usage_trends_view_changed",
    # ── Referral loop v1, launch binary (2026-10-23) ─────────────────────
    # Grant: analytics-lead, PR #350
    # (docs/business/analytics/2026-10-15-referral-loop-events.md), P18.
    # Registered in the SAME commit as its emitter (C7, G-031):
    # mobile/src/utils/deepLinks.ts handleDeepLink, when a NON-league link
    # (`/s/trade/<id>`, `/s/p/<id>`, a bare `/?ref=`) opens the app.
    # INTENT, deliberately absent from NON_INTENT_EVENTS: its twin
    # `invite_link_opened` is INTENT and twins land on the same side.
    # Anonymous openers are stripped by device_exclusion() either way.
    # The four referral SERVER names (invite_landing_opened,
    # invite_landing_cta, referral_attributed, referral_activated) are NOT
    # here: they land in SERVER_FIRED_EVENTS with their emitters (D-1).
    "share_link_opened",
    # ── Minimum-version gate (B8, 2026-10-24; head-eng ruling 35 + the
    # analytics-lead B8 grant). Registered in the SAME commit as the emitters
    # (mobile/src/screens/UpdateGateScreen.tsx); both land in
    # analytics_queries.NON_INTENT_EVENTS in this same commit.
    #   update_gate_shown  — once per gate show, after the flag fetch resolves
    #   update_gate_tapped — the Update tap (opens the App Store listing)
    "update_gate_shown", "update_gate_tapped",
    # ── Sleeper app hand-off, 2026-10-28 (#351 / #379) ───────────────────
    # Grant: analytics-lead, 2026-10-20, G1–G7 (widened @ 8b63ef10).
    # Addendum: docs/business/analytics/2026-10-28-sleeper-handoff-events.md.
    # Registered in the SAME commit as the emitter
    # (mobile/src/utils/sleeperHandoff.ts, trackHandoff). INTENT, so NO
    # analytics_queries.NON_INTENT_EVENTS row: every firing follows a
    # deliberate CTA tap, on the Free Agents claim sheet it is the only
    # record of that tap, and the outcome of a deliberate act stays INTENT,
    # failure included (the sleeper_send_* precedent). NOT a WAT event: an
    # FA add is not a trade opinion, and send_button's trade intent is
    # already counted by sleeper_send_attempted.
    "sleeper_handoff_resolved",
    # ── D1 free-agent moves, 2026-11-01 (granted by analytics-lead with
    # C1–C6) ────────────────────────────────────────────────────────────────
    # Scope: docs/plans/sleeper-fa-write/scope.md §1 (plan/fa-moves-launch).
    # Addendum: docs/business/analytics/2026-11-01-fa-move-events.md.
    # Registered in the SAME commit as the emitters (mobile/src/api/faMove.ts
    # trackFaMove / attemptMove), which ship dark in the 11-06 binary: they
    # fire only when the server's capability says `move.mode = 'submit'`
    # (C1). The two exposures land in analytics_queries.NON_INTENT_EVENTS in
    # this commit; the two write events stay INTENT. The three server-fired
    # siblings (fa_move_consent_recorded / _consent_withdrawn /
    # _write_succeeded) are registered by the server PR, with their emitters.
    "fa_move_connect_shown", "fa_move_consent_shown",
    "fa_move_write_attempted", "fa_move_write_failed",
    # ── League pass upsell pages (flags `monetize.lp_upsell_*`, on by default
    # since D-292; D-290, 2026-11-30) ────────────────────────────────────
    # Addendum: docs/business/analytics/2026-11-30-league-upsell-events.md.
    # Registered in the SAME commit as the emitters (PaywallScreen.tsx and
    # LeagueUpsellScreen.tsx); both land in analytics_queries.NON_INTENT_EVENTS
    # in this commit — the monetization funnel is measured against the
    # server's grant row, like the paywall_* echoes.
    "league_upsell_viewed", "league_upsell_chosen",
})

# ---------------------------------------------------------------------------
# Server-fired taxonomy (record_event call sites; event_id is always NULL)
# ---------------------------------------------------------------------------

SERVER_FIRED_EVENTS: frozenset[str] = frozenset({
    # Session
    "signup", "login", "logout", "app_open",
    # Ranking
    "trio_swipe", "tier_save", "ranking_complete_first_time",
    "ranking_method_changed", "ranking_reorder", "anchor_answered",
    "quickset_completed", "quickrank_completed", "swipe",
    # rankings_import_applied (REGISTRATION ONLY, 2026-08-15) — fired by
    # POST /api/rankings/import-apply since #232's follow-on shipped
    # (2026-08-02) while absent from this registry, i.e. written to
    # user_events but invisible to every taxonomy-driven read. Server-fired
    # because only the route knows how many submitted rows actually landed
    # on the board (`imported_count` vs `submitted_count`), and it must
    # never be client-forgeable — it is a board WRITE. INTENT by default
    # (deliberately NOT in analytics_queries.NON_INTENT_EVENTS): applying
    # an import is a deliberate ranking action, the peer of ranking_reorder
    # and tier_save. NOTE: registration is retroactive — historical rows
    # already in user_events start counting toward INTENT/DAU from this
    # commit, backwards as well as forwards. Volume is small (the flag
    # gates a rarely-used path) and every applier is already counted that
    # day by the tier_save / ranking_reorder side effects of the same
    # session, so no DAU seam is expected.
    "rankings_import_applied",
    # Trades
    # trade_proposed `props.decision` is a closed set: 'like' | 'send'.
    # 'send' (#531, D-210, 2026-11-01) is a Shop send's Elo half, fired by the
    # propose routes once per `trade_decisions` row with decision 'send'.
    # match_swiped stays 'pass'. WAT, first opinion and the opinions count
    # read the event type, so a Shop send counts in each.
    # trade_proposed / match_swiped props gained `source` (2026-08-29,
    # propose-label spine — docs/plans/three-model-bakeoff/
    # scope-propose-label.md): which surface produced the disposition.
    # Closed enum 'deck' | 'browse' | 'today' | 'shop' (client-declared via
    # the swipe body's `surface` field, server-validated against
    # server._SWIPE_SURFACES; 'shop' is also server-stamped on a Shop send's
    # Elo-half trade_proposed by the propose routes, #531) | 'calculator'
    # (server-stamped on the /api/trades/queue emitter) | null (pre-surface
    # client / unknown —
    # never a raw passthrough; the NULL-`platform` lesson says null must
    # mean "old client", not "we trusted a string").
    "trade_proposed", "match_swiped", "match_viewed", "match_dismissed",
    "trade_accepted", "trade_declined", "trade_ratified", "counter_sent",
    "trade_match", "trades_generated", "calc_trade_evaluated",
    # Committed Win Now search objective/budget, server-authoritative. Never
    # submitted by a client event emitter and never used to update dynasty Elo.
    "win_now_objective_selected",
    # Team overhaul (flag `overhaul.enabled`) — fired by backend/overhaul_api.py
    # with ids/counts/enums only. Both are outcome/reconciliation class and
    # are classified in analytics_queries.NON_INTENT_EVENTS: the user already
    # emitted overhaul_started / overhaul_batch_requested to reach them.
    "overhaul_generation_completed", "overhaul_batch_reconciled",
    # P0-7 — the north-star SEND leg. analytics_queries reserved this and
    # its two client siblings in WAT_DARK on 2026-07-17 and nothing ever
    # fired them; the same commit as this one moves all three to WAT_LIVE.
    # FUNNEL_STAGES stage 8 and FEATURE_VERTICALS["send_in_sleeper"]
    # already reference this exact string and light up on their own.
    # SERVER-fired because POST /api/trades/propose is the only place the
    # send is KNOWN to have landed in Sleeper — a client-forgeable success
    # would sit in WAT and funnel stage 8 next to server-authoritative
    # trade_ratified. NOT added to database._EVENT_TO_USER_COL: bumping
    # last_trade_proposed_at would change notification gating, which is
    # out of scope for an instrumentation item (hld.md S-34).
    "sleeper_send_succeeded",
    # trade_sent (2026-08-11, operator-approved taxonomy addition — tracking
    # plan v2 addendum 2026-08-11, rescoped at the MFL merge the same day):
    # a CONFIRMED outbound send into a real NON-SLEEPER platform league.
    # Fired server-side on the success paths of POST /api/trades/propose-mfl
    # and POST /api/trades/propose-espn ONLY — never on validation or
    # hard-block failures (e.g. mfl_asset_unmapped, espn_pick_unsupported,
    # espn_asset_unmapped). Deliberately NOT fired on the Sleeper path:
    # Sleeper's confirmed send is `sleeper_send_succeeded` (P0-7, above),
    # and firing both for one real send would double-count funnel stage 8.
    # Cross-platform send counts = sleeper_send_succeeded ∪ trade_sent.
    # Props (the NULL-`platform` incident is why `platform` is mandatory
    # and non-null):
    #   platform      'mfl' | 'espn' (2026-08-11, Send-in-ESPN) — REQUIRED,
    #                 never null ('sleeper' never appears; future non-Sleeper
    #                 send platforms extend this enum)
    #   give_count    assets offered (players + side-attributed picks)
    #   receive_count assets requested (players + side-attributed picks)
    #   outcome       platform-confirmed status string ('proposed')
    # league_id rides the envelope column, not props. No player ids/PII.
    "trade_sent",
    # trade_responded (2026-08-11, trade-lifecycle follow-up to trade_sent —
    # tracking plan v2 addendum 2026-08-11): a CONFIRMED response to a
    # pending platform trade. Fired server-side on the success path of
    # POST /api/trades/respond-mfl only (no Sleeper respond route exists) —
    # never on validation, auth, or write failures. Props (same discipline
    # as trade_sent; `platform` mandatory and non-null):
    #   platform  'mfl'  — REQUIRED, never null
    #   response  accept | reject | revoke — the action the user requested
    #   outcome   platform-confirmed result ('accepted'|'rejected'|'revoked')
    # league_id rides the envelope column. No trade contents/ids/PII.
    "trade_responded",
    # awaiting_trade_dismissed (#318, 2026-08-13 — tracking-plan addendum in
    # docs/feedback/items/311-lineup-values-nonsleeper/): the caller
    # retracted an "Awaiting them" like via POST /api/trades/awaiting/
    # dismiss. SERVER-fired because only the server knows how many like
    # rows the dismiss actually marked (`dismissed_likes`) — the client
    # fires nothing (one event, one source of truth; trade_match precedent).
    # Fired ONLY when dismissed_likes >= 1: an idempotent 0-row repeat is
    # not a fresh intent, so no phantom INTENT rows. INTENT by default —
    # deliberately NOT in analytics_queries.NON_INTENT_EVENTS (a deliberate
    # destructive user action belongs in WAT/DAU).
    # Props: partner_id (deck-invalidation target, trade_match's naming),
    # dismissed_likes (rows newly marked, int >= 1). league_id rides the
    # envelope column, never a prop. No platform prop — source 'api'.
    "awaiting_trade_dismissed",
    # Engagement / misc
    "push_sent", "notif_pref_changed", "league_synced", "wrapped_viewed",
    "feedback_submitted", "asset_pref_added", "asset_pref_removed",
    # API observability (flag obs.api_events, backend/api_observability.py) —
    # server-fired capture of outbound external HTTP calls (api_call) and
    # inbound /api/* requests (api_request). Rows carry user_id="system:api"
    # (never a real user) and are NON_INTENT in analytics_queries so they can
    # never leak into DAU/retention. Property specs: OBS_EVENT_PROPS below —
    # enforced by api_observability._scrub_props (unknown props stripped,
    # credential-shaped keys/values redacted).
    "api_call", "api_request",
    # draft-extensions W3 M-A (ADR-010) — the pick-assignment AUDIT TRAIL.
    # `user_events` IS the audit trail for asserted pick ownership: it is what
    # `database.contested_pick_ids` derives disagreement from, and what
    # docs/runbook.md's recovery procedure reconstructs a league's grid from.
    # It must therefore stay SERVER-FIRED and must NEVER appear in
    # ALLOWED_CLIENT_EVENTS — a client-forgeable audit row is a forgeable
    # audit trail, and the import-time disjointness assert below would raise
    # (taking the app down at boot) if someone added it to both.
    "pick_assignment_changed",
    # #362 — one per standing-offer card injected into a served deck.
    # Props: round (int), seasons (int COUNT). Never team ids and never a
    # team count (R-19). Server-fired events carry no CLIENT_EVENT_PROPS
    # entry, so the props are documented here, per awaiting_trade_dismissed.
    # NOT in ALLOWED_CLIENT_EVENTS: the client cannot know an injection
    # happened without the server telling it, which would be a round trip
    # for an impression. NON-INTENT (impression class) — classified in
    # analytics_queries.NON_INTENT_EVENTS in this same commit.
    "standing_offer_card_shown",
    # paywall_gate_hit (C8 §B, analytics-lead 2026-10-27; registered in the
    # SAME commit as its emitter, server._emit_paywall_gate_hit): one per 402
    # the paywall gate's before_request hook sends, capped in-process to the
    # first per (user_id, gate, route_family) per UTC day; owner = the
    # session's user, written non-touching. NON_INTENT (system outcome).
    # Props, closed sets only: gate (the 402 body's: preview_used |
    # never_trialed | trial_expired | lapsed | verify_required), route_family
    # (paywall_gate.route_family: deck | send | matches | calculator | shop |
    # overhaul | win_now | other), enforced (bool, always true: nothing is
    # written while dark). No path params, ids or prices.
    "paywall_gate_hit",
    # ── Receipts grading job, 2026-08-21 (docs/plans/receipts/, PRD DR-9) ──
    # Registered in the SAME commit as its emitter
    # (`receipts_service._emit_run_event`), the house rule this file's
    # docstring states and the NULL-`platform` incident is the reason for.
    #
    # SERVER-fired and unforgeable by design: a grading run is an OPERATIONAL
    # fact about a background job, not a user gesture. Rows carry
    # user_id="system:receipts" (never a real user), so it must never appear
    # in ALLOWED_CLIENT_EVENTS — the import-time disjointness assert below
    # would raise at boot if someone added it to both.
    #
    # NON_INTENT in analytics_queries (that row lands in this same commit):
    # the job fires daily whether or not a human touched the app, so
    # admitting it would mint a user-day out of a cron tick and break
    # DAU/WAU at the seam, permanently and silently.
    #
    # Props: graded, ungradeable, cap_hit, duration_ms, trigger. Server-fired
    # names need no CLIENT_EVENT_PROPS row — that registry is the client
    # allowlist's prop filter, and the import-time completeness check below
    # is scoped to ALLOWED_CLIENT_EVENTS.
    "receipts_grade_run",
    # ── Referral loop D-1, 2026-10-15 (docs/plans/referral-loop/prd.md FR-7,
    # FR-8, §8.2, §10). Grant: analytics-lead 2026-10-15, conditions C1–C9.
    # Registered in the SAME commit as their emitters (server.py
    # `_record_join_landing_open` and `league_join_go`).
    #
    # SERVER-fired: no client runs on the join landing, so only the route
    # sees an open from someone without the app, and a client-forgeable open
    # would feed the league-match fallback (§7.5). Never in
    # ALLOWED_CLIENT_EVENTS — the disjointness assert below would raise.
    #
    # Owner: the referrer of the referrals row `t` names (any status); with
    # no row, the user a legacy `ref` resolves to (by username); else
    # user_id="system:invite" (no users row). Written with platform="server"
    # and touch_user=False: the owner did nothing, so their
    # users.last_active_at / events_count and streak never move (C6).
    #
    # NON_INTENT in analytics_queries (that row lands in this same commit):
    # admitting them would mint a user-day for an inviter out of someone
    # else's tap.
    #
    # Both fire only while growth.referral_ledger is on (#350 "Takes
    # effect"), for human GETs only (C4: never HEAD, never a link-preview
    # fetcher in server.PREVIEW_UA_TOKENS, never an empty UA).
    #
    # Props (no UA string, IP, username, display name or league name — C4,
    # C9; no key contains "token" — C1; no "platform" prop — the column
    # carries 'server'). Server-fired names need no CLIENT_EVENT_PROPS row,
    # so the props are documented here and pinned at the writer by
    # tests/test_analytics_taxonomy_referral_loop.py:
    #   invite_landing_opened  invite_id? (the well-formed `t`), league_id,
    #                          invite_status valid|expired|league_mismatch|
    #                          unknown, or null without a `t`; device_class
    #                          ios|android|desktop|other. Every human GET of
    #                          the join path, landing or 302 mode.
    #   invite_landing_cta     invite_id?, league_id, cta ios_install|web_app,
    #                          device_class. GET /app/league/join/<id>/go/<cta>
    #                          (the route also needs growth.join_landing).
    "invite_landing_opened",
    "invite_landing_cta",
    # ── Referral loop L7, 2026-10-24 (prd.md FR-13–FR-17, §7, §10). Same
    # grant (analytics-lead PR #350, C1–C9), registered in the SAME commit as
    # each emitter (backend/referral_ledger.py). Owner: the REFERRER, while
    # the invitee is the one acting; written with platform="server" and
    # touch_user=False (C6), and NON_INTENT in analytics_queries for the
    # invite_landing_* reason above. No invitee id (C2), no username (C9),
    # no key containing "token" (C1). Server-fired, so the props live here
    # and are pinned at the writer by tests/test_referral_ledger.py:
    #   referral_attributed  invite_id (the share id `t` = share_token, never
    #                        a sibling's invite_token), referral_id
    #                        (referrals.id), league_id, attribution_method
    #                        token|league_match, league_platform
    #                        sleeper|espn|mfl|fleaflicker, notified (bool:
    #                        the FR-18 bell row was written). At a NEW
    #                        user's first session init, ledger credit only.
    #   referral_activated   invite_id, referral_id, league_id,
    #                        days_to_activate (int 0–14), notified (bool:
    #                        the FR-19 row was written or merged). The
    #                        invitee's first stage-7 event (C5: read from
    #                        analytics_queries.FUNNEL_STAGES, today
    #                        trade_proposed | match_swiped) within 14 days of
    #                        joined_at; never trades_generated.
    #
    # `signup` (above, owner = the new user, class unchanged) gains two props
    # while growth.referral_ledger is on (FR-16): attribution
    # token|league_match|legacy_ref|none and attribution_miss
    # unknown|expired|not_member|null. A signup row with no props predates
    # the flag (pre-instrumentation), not `none`.
    "referral_attributed",
    "referral_activated",
    # ── S0's I-1 serve check, 2026-10-27 (analytics-lead's pre-grant, the
    # 2026-10-26 report §2 (a); models-lead R2.4 addendum (ii)) — registered
    # in the SAME commit as its emitter (server._emit_deck_i1_check).
    # The C-a readout's data path: one row per job serve page that ran the
    # check (the `[i1] serve` log point), deduped per (job, page) in-process;
    # trade_i1_mode 0 runs no check and emits nothing. Owner = the viewer,
    # written non-touching (touch_user=False) off the request thread; the
    # league rides the row's `league_id` column. NON_INTENT (classified in
    # analytics_queries in this same commit): a system outcome of a serve.
    # Props, exactly: job_key (sha256(job_id)[:12], to de-duplicate by job),
    # mode (strict | lenient), status (fresh | stale | unknown | missing),
    # outcome (the log's), age_bucket (under_5m | 5m_to_1h | 1h_to_24h |
    # over_24h | none), cards, kept, dropped_cards (distinct cards with a
    # moved asset), dropped_give_player, dropped_give_pick,
    # dropped_receive_player, dropped_receive_pick (cards per side x asset
    # type), unchecked_generic, unchecked_pick_owner. No league id, no raw job
    # id, no player ids.
    "deck_i1_check",
    # ── D1 free-agent moves, 2026-11-01 (granted by analytics-lead with
    # C1-C6: docs/plans/sleeper-fa-write/scope.md §1 on plan/fa-moves-launch;
    # consent.md §6 F1-F5). The three SERVER halves, registered in the SAME
    # commit as their emitters (server._fa_move_core, the consent route and
    # every Sleeper-credential deletion). The four client halves
    # (fa_move_connect_shown, _consent_shown, _write_attempted,
    # _write_failed) are registered by the client PR with their emitters.
    # Never a prop named `platform` (that is the device column, the NULL-
    # `platform` incident): the league's platform rides `league_platform`
    # ('sleeper' | 'mfl' | 'espn', always set, C1). Telemetry only: the
    # platform_write_consents / platform_write_moves rows are the R15.3 record
    # of truth, never these (F1). Props, exactly:
    #   fa_move_consent_recorded  — surface, copy_version, league_platform.
    #     NON_INTENT. `surface` ∈ free_agents | usage_trends from the request,
    #     ABSENT when the request has none (G2: absent, never null).
    #   fa_move_consent_withdrawn — via, league_platform. NON_INTENT. `via` has
    #     5 values: settings | disconnect, the user's own choice; and
    #     credential_expired | credential_rejected | relink, side effects
    #     (written non-touching, F2). `relink` (legal R28.26 2f, 11-01): a
    #     Sleeper link that CHANGES the stored credential, never a replay of it.
    #   fa_move_write_succeeded   — move_kind (add | claim, C5), has_drop,
    #     has_bid, result (accepted | partial), attempt_id, league_platform.
    #     INTENT. Only on a 200 (F4); league_id rides the envelope column.
    "fa_move_consent_recorded", "fa_move_consent_withdrawn",
    "fa_move_write_succeeded",
    # ── C8, 2026-10-28 (analytics-lead's C8 spec §A) ──────────────────────
    # entitlement_granted — written by entitlements.grant() since the
    # monetization foundation but never registered here, so every
    # taxonomy-driven read missed it. Fired for webhook projections AND for
    # manual / comp / bulk / Founders / referral / group-unlock grants, none
    # of which is the recipient acting in a session: NON_INTENT (classified
    # in analytics_queries in this same commit) and written non-touching
    # (touch_user=False). A renewal on an existing row never calls grant(),
    # so this is the first grant per (user, product) plus manual and promo
    # grants. Props, exactly: entitlement (pro | ad_free), source
    # (entitlements.VALID_SOURCES), expires_at.
    "entitlement_granted",
    # ── League pass (docs/plans/monetization/league-pass/lld.md §9) ──────
    # Server-fired, written non-touching, NON_INTENT (classified in
    # analytics_queries in this same commit). Props, closed sets and counts
    # only, never ids or prices:
    #   league_pass_quote_viewed  — an intent is created (league_pass.
    #     create_intent). platform (sleeper | espn | mfl), teams (int
    #     count). league_id rides the envelope column.
    #   league_pass_bound         — a league_passes row is inserted. origin
    #     (purchase | comp), platform, via
    #     (webhook | manual | repoint | rollover | comp).
    #   league_pass_ended         — a pass stops being live. reason
    #     (ended | refund | deleted | admin).
    #   league_pass_coverage_used — a gated request is allowed by a pass;
    #     first per user, league and UTC day (paywall gate, phase 1 part 2).
    #     family (paywall_gate.route_family).
    "league_pass_quote_viewed", "league_pass_bound", "league_pass_ended",
    "league_pass_coverage_used",
})

# ---------------------------------------------------------------------------
# Funnel-critical client events (SDK overflow retention, LLD §3.4)
# ---------------------------------------------------------------------------

FUNNEL_CRITICAL: frozenset[str] = frozenset({
    "app_opened_first",
    "signin_attempted",
    "signin_succeeded",
    "experiment_exposed",
})

# ---------------------------------------------------------------------------
# Per-event client prop allowlist (ingest step 7, LLD §4.1 — unknown props
# are STRIPPED + counted, the event itself is still accepted)
# ---------------------------------------------------------------------------
# Union of the tracking-plan "Key props" columns (tracking plan v2 §S3 +
# addendum) and the props the shipped mobile client actually fires today —
# the two have drifted (e.g. the client sends coach_mark `mark` where the
# plan says `mark_key`, apple_prompt `trigger` vs `trigger_moment`).
# Stripping live props would silently destroy data, so both spellings are
# legal until a tracking-plan addendum reconciles them. New props require a
# tracking-plan PR first (default-deny).
#
# Props the SERVER stamps after stripping (`seq` from the envelope,
# `ts_suspect` from the client_ts clamp) never pass through this filter and
# deliberately do not appear here.

CLIENT_EVENT_PROPS: dict[str, frozenset[str]] = {
    # Lifecycle / navigation
    "app_opened":        frozenset({"launch_type", "from_push", "push_kind"}),
    "app_backgrounded":  frozenset({"session_ms", "screens_viewed"}),
    "screen_viewed":     frozenset({"screen", "prev_screen", "tab"}),
    "client_error":      frozenset({"screen", "error_kind", "message", "fatal"}),
    # route is NORMALIZED client-side (query stripped, id runs → ':id') so
    # cardinality stays bounded and no user identifiers ride in props.
    # `bg` (2026-08-05): true when the request spanned a foreground exit, so
    # its wall-clock duration is meaningless (prod showed several routes
    # sharing one 992310ms / 3906711ms value — the device slept mid-request).
    # `ms` is OMITTED entirely on untrustworthy samples, so latency analysis
    # filters on "ms present", and `bg` explains why a sample is missing.
    "api_request_failed": frozenset({"route", "method", "status", "ms",
                                     "timeout", "bg"}),
    "screen_left":        frozenset({"screen", "dwell_ms", "reason"}),
    # Pre-auth funnel
    "signin_attempted":  frozenset({"method", "has_league_url"}),
    "signin_succeeded":  frozenset({"method"}),
    "signin_failed":     frozenset({"method", "error_code"}),
    "league_selected":   frozenset({"league_index", "league_count", "platform",
                                    "auto", "league_type"}),
    "demo_entered":      frozenset({"source"}),
    # Ranking
    "rank_method_selected": frozenset({"method", "is_first_time"}),
    # Trades
    # #298 (2026-08-11) — TWO shipped entries widened, no new event name.
    # Called out loudly because this file is claimed by four branches this
    # week: both edits are pure ADDITIONS to an existing frozenset, no key
    # removed, no neighbouring block reformatted.
    #
    # `source` is a BUG FIX, not a feature: TradesScreen.handleFindTrades
    # (:768) has been sending it since #257 and the empty registry above
    # popped it on every row — the live twin of `trade_card_shared`'s
    # `landing`. Values in flight today: prefs_changed_strip,
    # deck_error_retry, absent.
    # `mode` ∈ single_pin | deck is #298's discriminator. Before the fix a
    # pinned surface could not fire this event AT ALL (the CTA was gated
    # out), so a non-zero find_trades_tapped{mode:single_pin} count IS the
    # regression fix's telemetry.
    #
    # Time to trade suggestion (R1; addendum docs/business/analytics/
    # 2026-10-20-time-to-suggestion-events.md v2, analytics-lead ruling 30):
    # WIDENED with `search_id`, a client UUID minted AT THE TAP that the same
    # search sends as /api/trades/generate's `search_id`, so the tap, its job
    # and R2/R2b join on one key. Fires at the tap on every #339 table-A
    # control (no longer at dispatch on the push path). Exact `source` values:
    # absent (the deck's own Find a Trade), deck_error_retry,
    # prefs_changed_strip, deck_summary_unpin, deck_search_all, calculator
    # (the canvas Find a Trade), league_offer (League Summary Offer ONLY after
    # the seam), and new: league_target (League Summary Target), usage_trends
    # (Usage Trends Trade), deep_link (app/trades/finder), end_card_adjust
    # (the P30 card's apply tap), and team_review (Team Review's "Find my
    # trades" hand-off, only when a partner is scoped; granted by
    # analytics-lead, Q-A — per Product it is OUT of the AC-L1 cells for
    # launch and reported separately). Still INTENT.
    # Native R1/R2/R2b also carry capture-time build and a boolean for a
    # physical iPhone. Do not infer it from the label on a flushed batch.
    "find_trades_tapped":   frozenset({"source", "mode", "search_id", "scenario", "input_age_ms",
                                       "client_build", "physical_iphone"}),
    # R2 — at T1, the first frame where a real card is >= 50% visible with
    # Like and Pass enabled; once per search_id. `ms_from_tap` is a MONOTONIC
    # client delta (performance.now()), int. `entry_point` = the tap's R1
    # `source`; `search_type` organic | pinned | fair_sweep; `launch_state`
    # cold_launch | first_tap | repeat_tap; `network_type` wifi | cellular |
    # offline | unknown (the tap's); `serve_source` device | page | cached |
    # joined | fresh; `freshness_state` fresh | updating; `job_id`;
    # `card_index`. No player ids, names or league-identifying values.
    "trade_first_card_shown":  frozenset({"search_id", "ms_from_tap", "entry_point",
                                          "search_type", "launch_state",
                                          "network_type", "serve_source",
                                          "freshness_state", "job_id",
                                          "card_index", "client_build", "physical_iphone"}),
    # R2b — instead of R2. `reason` is the closed set empty | error |
    # abandoned (unmount, blur, or the app leaving `active` before a card,
    # T4) | timeout (10,000 ms from the tap) | paywall | verify. Every R2b
    # counts as > 200 ms in the p95 (T2), except paywall / verify, which the
    # AC-L1 p95 excludes (product gates, reported as their own rows).
    # paywall = a 402 pro_required with any gate but verify_required; verify
    # = a 402 gate=verify_required or a 403 verification_required on a gated
    # route (the client's gateSignalFor; analytics-lead's grant, #393 M2).
    "trade_first_card_failed": frozenset({"search_id", "ms_from_tap", "reason",
                                          "entry_point", "search_type",
                                          "launch_state", "network_type",
                                          "serve_source", "client_build", "physical_iphone"}),
    # At most once per search_id. `deck_id` = the deck being paged (P2's, else
    # the job's id); `cards_seen` = cards fronted so far, the empty one
    # included; `ms_since_first_card` = monotonic ms since R2 (absent when R2
    # had not fired yet); `network_type` at the moment.
    "deck_buffer_empty":       frozenset({"search_id", "deck_id", "cards_seen",
                                          "ms_since_first_card",
                                          "network_type"}),
    # Receipts. `status` is ledger | ready — which of the two designed screen
    # states the user actually saw, so "did anyone see a number?" is
    # answerable without joining grades. `headline_bucket` is neg | flat | pos,
    # the 28d win share against the explicit 50% null, BUCKETED on purpose:
    # the raw share is a league-identifying value at n around 10 and belongs
    # in the admin readout, not in an event stream. `window_days` is 14|28|56.
    "receipts_opened":        frozenset({"league_id", "status",
                                         "n_graded_28d", "headline_bucket"}),
    "receipts_window_changed": frozenset({"league_id", "window_days"}),
    # Usage Trends. `action` is trade | add | rerank; `league_id` is the
    # league acted in (an availability-sheet action may target another of the
    # caller's leagues); `focus_status` is the player's status THERE (mine |
    # rostered | free_agent | unknown); `signal` is the headline kind the row
    # showed for the selected metric (spike | return | new | out | rising |
    # falling | none) — "do spikes drive adds?" is the question. `metric` is
    # snaps | carries | targets; `ownership` is all | rostered | free_agents;
    # `view` is simple (Version A cards) | stats (Version B table) — which of
    # the two the operator's pill experiment people actually use. `sort` (view
    # changes only) is Version B's column sort: default | player_asc |
    # w<week>_desc | total_asc | … — do raw-stats users actually sort?
    # `weeks` is the user's week selection: default (last four) | "2,6" | …
    # `order` is Simple's order toggle: jumps (default) | week — do users
    # read usage by change or by level, and which one drives Add/Trade?
    # `period` is Simple's period toggle: week (default, Last week) |
    # three_weeks (Last 3 weeks) — does anyone read the longer reading?
    "usage_trends_action":   frozenset({"league_id", "action", "player_id",
                                        "position", "metric", "signal",
                                        "focus_status", "ownership", "view", "order",
                                        "period"}),
    "usage_trends_availability_opened": frozenset({"league_id", "player_id",
                                                   "n_leagues", "n_free_agent",
                                                   "view"}),
    "usage_trends_view_changed": frozenset({"league_id", "metric", "ownership",
                                            "view", "sort", "weeks", "order", "period"}),
    # `mode` mirrors find_trades_tapped's — the OUTCOME half of the pair. A
    # find_trades_tapped{mode:single_pin} with no following
    # trade_card_viewed{mode:single_pin} is #298 reappearing: a deck
    # generated with nowhere to render and no disposition path. Still fired
    # from TradesScreen.tsx:2380 — #169 moved the Pass/Like CONTROLS into
    # TradeCard.tsx, it did not move this emitter.
    "trade_card_viewed":    frozenset({"trade_id", "card_index", "lane",
                                       "dwell_ms", "ms_since_open",
                                       "cold_start", "mode"}),
    "trade_flagged":        frozenset({"reason", "trade_id"}),
    "match_opened":         frozenset({"match_id"}),
    # TikTok-discovery deck engine (F1 viewed/undo joins + F4 rerank moves)
    "deck_card_viewed":     frozenset({"impression_id", "trade_id", "card_index", "dwell_ms"}),
    "swipe_undone":         frozenset({"trade_id", "impression_id"}),
    "deck_reranked":        frozenset({"moved", "moves"}),
    # F9 — `position` is the 1-based disposition ordinal within the first
    # session (the swipe at which the first like landed); `variant` is
    # 'rerank' (deck.session_rerank on — the deck literally re-ranks) or
    # 'descriptive' (the honest fallback); `attribute` is the dominant
    # liked attribute key (client-local sessionRerank key space).
    "first_session_like":            frozenset({"position", "trade_id",
                                                "impression_id"}),
    "first_session_deck_completed":  frozenset({"deck_size", "dispositions",
                                                "liked"}),
    "first_session_adaptation_shown": frozenset({"variant", "attribute",
                                                 "likes"}),
    # Engagement
    "push_opened":          frozenset({"kind", "dedup_key"}),
    # Onboarding & conversion plan (docs/plans/onboarding-conversion/plan.md)
    "apple_prompt_shown":     frozenset({"trigger_moment", "trigger"}),
    "apple_prompt_accepted":  frozenset({"trigger_moment", "trigger"}),
    "apple_prompt_declined":  frozenset({"trigger_moment", "trigger"}),
    "apple_prompt_dismissed": frozenset({"trigger_moment", "trigger"}),
    "quickset_prompt_shown":    frozenset({"screen", "position", "show_count"}),
    "quickset_prompt_accepted": frozenset({"screen", "position", "via"}),
    "quickset_prompt_snoozed":  frozenset({"screen", "position", "retired"}),
    # +landing +surface (P1 T1, P1-1/2 — LLD-p1-1-2.md §10.3). MODIFIED IN
    # PLACE, never delete-and-re-add: a three-way merge that resolves to the
    # pre-existing row keeps the EVENT working and delivers every row
    # hollowed out, with no error anywhere. Pre-edit contents, verbatim:
    #     frozenset({"trade_id", "channel"})
    # `landing` has been STRIPPED since it shipped — TradesScreen.tsx has
    # sent it and analytics_ingest.py popped it silently on every row, so
    # there is no historical `landing` to reconcile with. It is a boolean:
    # TRUE when the shared artifact carried a rich landing (/s/trade/<id> or
    # /s/p/<id>), FALSE when the link ladder degraded to a bare ?ref= — i.e.
    # the rung-A hit rate as the RECIPIENT experienced it, not as the mint
    # reported it. `channel` and `surface` are both RESERVED: no client has
    # ever sent either. Registered so adding them is a client change alone.
    "trade_card_shared":     frozenset({"trade_id", "channel", "landing",
                                        "surface"}),
    "coach_mark_shown":      frozenset({"mark_key", "mark"}),
    "coach_mark_dismissed":  frozenset({"mark_key", "mark"}),
    "celebration_shown":     frozenset({"beat_key", "beat"}),
    "deck_exhausted_viewed": frozenset({"lane", "cards_seen", "deck_size"}),
    # Guided avatar tour — `step` is the script id (s0.1 … s8.1), `via` is the
    # advance mechanism (tap | cta | action | auto | timeout).
    # `spotlight` (guided-onboarding-v2, FR-E6) ∈ measured | degraded | none —
    # whether the beat's cutout resolved, fell back, or was never deictic.
    # AnalystGuide renders the same line either way today, so without this
    # prop a deictic beat pointing at nothing is indistinguishable from one
    # that landed (s7.1 is the live exhibit).
    "guide_step_shown":      frozenset({"step", "pose", "screen",
                                        "spotlight"}),
    "guide_step_advanced":   frozenset({"step", "via"}),
    "guide_step_skipped":    frozenset({"step"}),
    "guide_tour_dismissed":  frozenset({"at_step"}),
    "guide_tour_completed":  frozenset({"steps_seen"}),
    # Draft Room W1 — `surface` is the host ('draft_room'); `valued` mirrors
    # the payload's `undrafted[].valued` (false = the row has no consensus
    # value, which is exactly the row the anchor action exists for); `rank`
    # is the row's cross-position undrafted rank, not a list index.
    # `action` ∈ set_value | rank_rookies | add_target. `window` is the
    # coverage nudge's fixed top-N (25). `state` is the board state the
    # bridge row was tapped from; `from` is the host surface.
    "draft_room_row_menu_opened":      frozenset({"surface", "player_id",
                                                  "valued", "rank"}),
    "draft_room_action_taken":         frozenset({"action", "player_id",
                                                  "valued"}),
    "draft_room_coverage_nudge_shown": frozenset({"unvalued_count", "window"}),
    "draft_room_rank_rookies_tapped":  frozenset({"state", "from"}),
    # ESPN Connect WebView (Phase 1b) — `source` is the entry point
    # ('link_sheet'); `saw_otp` records whether the Disney SSO one-time-code
    # step appeared before the outcome. No cookie/credential prop exists or
    # may be added.
    "espn_connect_opened":    frozenset({"source"}),
    "espn_connect_otp_step":  frozenset(),
    "espn_connect_captured":  frozenset({"saw_otp"}),
    "espn_connect_abandoned": frozenset({"saw_otp"}),
    # #321 — `reason` ∈ wrong_account | bad_credentials | unavailable
    # (derived from the store response: 403 + reason:"wrong_account" →
    # wrong_account; other 403 espn_bad_credentials → bad_credentials;
    # anything else → unavailable); `source`/`saw_otp` mirror the events
    # above. No cookie/credential prop exists or may be added.
    "espn_connect_store_rejected": frozenset({"reason", "source", "saw_otp"}),
    # ── P0 remediation batch, 2026-08-11 ────────────────────────────────
    # NOTE `platform` on league_view is the LEAGUE platform (sleeper /
    # espn / mfl / fleaflicker), matching league_selected's precedent
    # above. It is NOT the device platform — that is a user_events COLUMN
    # derived server-side in analytics_ingest.py from the batch body /
    # X-Device headers (the NULL-`platform` incident). No event in this
    # block carries a device-platform prop, and the prop-stripping test in
    # test_events_api.py pins that.
    "tab_selected":            frozenset({"tab", "from_tab", "refocus",
                                          "intercepted"}),
    "league_view":             frozenset({"surface", "state", "platform",
                                          "team_count", "basis", "subset",
                                          "starters_available",
                                          "outlook_shown", "is_tab_root"}),
    "league_basis_changed":    frozenset({"basis", "from", "boards_differ",
                                          "team_focused"}),
    "league_subset_changed":   frozenset({"subset", "from", "source",
                                          "filter_count", "picks_stripped"}),
    # `is_self` is deliberately ABSENT (hld.md S-33): session-user ↔
    # PowerRankedTeam.user_id identity was never proven, and a guessed
    # prop is worse than a missing one. Adding it later is a one-line
    # taxonomy change plus one client line — do that only with the
    # identity proven.
    # `via`: bar | row (the two in-screen taps) | home_tile (D-269: the
    # drill-in a Home position tile's body opens; it is the user's own team,
    # which is still not sent as a prop).
    "league_team_opened":      frozenset({"via", "rank", "basis", "subset",
                                          "filter_count"}),
    "league_home_action_tapped": frozenset({"action"}),
    # `surface` ∈ deck | match | awaiting | calculator | shop — the five
    # SendInSleeperButton mounts (P0-6 SEND_SURFACES; 'awaiting' is the
    # Matches non-match send row, NOT 'suggested'; 'shop' is the ShopAsset
    # window's tile, #531's follow-up, 2026-11-01).
    "sleeper_send_attempted":  frozenset({"surface", "give_n", "receive_n",
                                          "from_deck", "has_target"}),
    # `error_code` is a CLOSED enum: the 17 server codes of
    # /api/trades/propose (incl. #413's sleeper_pick_unmapped |
    # sleeper_pick_not_owned and #428's sleeper_pick_untradable) plus
    # network | timeout | unknown. 20 values, forever (18 → 20 on
    # 2026-10-26, I-2 #411 asset_not_owned | counterparty_asset_not_owned).
    # `kind` is SleeperWriteError.kind, present only on
    # sleeper_rejected / sleeper_write_failed — or `roster_read` (I-2 R3):
    # the live rosters read failed, so nothing was sent; not a write failure.
    "sleeper_send_failed":     frozenset({"surface", "error_code", "status",
                                          "kind", "give_n", "receive_n",
                                          "from_deck"}),
    # P0-3 invite loop. `league_id` is a Sleeper/platform league id, not a
    # person; no user identifier rides in any of these four. `auth_state`
    # ∈ signed_out | authed_member | authed_non_member | account_only —
    # the fourth value is the HLD S-17 account-only case (lld-p0-3 D-8);
    # values are not constrained by this registry, so it is the addendum
    # that carries the enum.
    # EXTENDED by P1 T1 (P1-5 — LLD-p1-5.md §8). MODIFIED IN PLACE, for the
    # same reason as trade_card_shared above. Pre-edit contents, verbatim:
    #     frozenset({"league_id"})
    # `surface` ∈ league_home | matches_empty | trades_banner |
    # members_overlay | notif_empty — CLOSED, 5 values. `members_overlay` is
    # present per operator decision PR-9 (D-P1-13), which put the
    # members-overlay invite button in scope; without it that surface's rows
    # land surface-less. `notif_empty` is the bell sheet's empty state
    # (operator decision GD-1, 2026-08-13): the invite ask lives THERE and
    # never as a standing inbox row, gated at the same <50%-penetration rule
    # MatchesScreen already ships. Registered in the same commit that adds
    # the three notif_* names below, and BEFORE the client can emit it —
    # `surface` values are carried by this comment rather than enforced by
    # code (CLIENT_EVENT_PROPS constrains prop KEYS, not values), so an
    # unregistered value is not rejected, it is merely undocumented, which
    # is worse. Mirror: mobile InviteLeaguematesBanner.tsx `InviteSurface`.
    # `not_joined` / `total_mates` are int | null. NULL IS HONEST, 0 IS A
    # LIE: the Trades banner has no join counts and a stale league summary
    # can leave them unknown — never substitute 0.
    # `platform` is the LEAGUE platform (sleeper | espn | mfl | fleaflicker
    # | unknown), the same sense league_selected.platform and
    # league_view.platform carry above. It is NOT the device platform: that
    # is a user_events COLUMN derived server-side in analytics_ingest.py
    # (the NULL-`platform` incident), it is never a prop, and it must not
    # become one.
    # REFERRAL LOOP v1 (2026-10-23; grant: analytics-lead, PR #350,
    # docs/business/analytics/2026-10-15-referral-loop-events.md). The four
    # rows below are WIDENED IN PLACE, in the emitters' commit (C7).
    # Pre-edit contents, verbatim:
    #     invite_shared        {"league_id", "surface", "not_joined",
    #                           "total_mates", "platform"}
    #     invite_link_opened   {"league_id", "has_ref", "format", "auth_state"}
    #     invite_league_pinned {"league_id", "source", "ms_since_open"}
    #     invite_pin_failed    {"league_id", "reason"}
    # `invite_id` is the public share id `t` (C3): opaque, no PII, grants no
    # access, never an auth credential. The parse rows send the well-formed
    # `t` as received (^[A-Za-z0-9_-]{8,64}$), else omit it;
    # `invite_shared` sends the id the mint returned, only on success.
    # `mint_outcome` ∈ ok | failed | timeout | rate_limited | disabled |
    # demo (disabled = growth.referral_ledger off, no call made). NO key
    # here may contain "token" (C1): ingest drops such keys silently.
    "invite_shared":           frozenset({"league_id", "surface",
                                          "not_joined", "total_mates",
                                          "platform", "invite_id",
                                          "mint_outcome"}),
    "invite_link_opened":      frozenset({"league_id", "has_ref", "format",
                                          "auth_state", "invite_id"}),
    "invite_league_pinned":    frozenset({"league_id", "source",
                                          "ms_since_open", "invite_id"}),
    "invite_pin_failed":       frozenset({"league_id", "reason",
                                          "invite_id"}),
    # NEW (same grant). `kind` ∈ trade | package | ref_root (the link
    # format, never a surface); `has_ref` is a boolean, never the username
    # (C9); `auth_state` is the invite_link_opened enum above (a signed-in
    # opener reports authed_non_member: these links carry no league).
    # `utm_*` props wait for the UTM capture build.
    "share_link_opened":       frozenset({"kind", "has_ref", "auth_state"}),
    # `unit` (account|device) is registered but NOT emitted today: the
    # client cannot derive it — GET /api/feature-flags returns the merged
    # experiments/configs maps without the unit_type that
    # experiments.resolve_for_unit knew server-side. Registered now so
    # adding it later is a server change alone, never a taxonomy change.
    # `key` is the flag key whose first consumption triggered the
    # exposure, which is what makes an exposure auditable back to a
    # surface.
    "experiment_exposed":      frozenset({"experiment", "variant", "unit",
                                          "key"}),
    "quickset_step_advanced":  frozenset({"position", "tier_index",
                                          "tier_count", "seeded_accepted",
                                          "picked_n", "via", "ms"}),
    "quickset_abandoned":      frozenset({"position", "tier_index",
                                          "tiers_done", "ms", "reason"}),
    # P0-8/9 D-4 — the two props the shipped TradesScreen emitter already
    # sends: the Quick Set position that forced the regeneration and the
    # count of cards that were not in the pre-Quick-Set deck.
    "deck_regenerated":        frozenset({"position", "new_trades"}),
    # Outlook strip (#169 frame E) — `expanded` is the RESULTING state.
    "outlook_strip_toggled":  frozenset({"league_id", "expanded"}),
    # ── Feedback #297, 2026-08-11 ───────────────────────────────────────
    # `platform` is the LEAGUE platform (sleeper | espn | mfl |
    # fleaflicker | unknown), read from the session's cached league list —
    # the SAME sense league_selected.platform and league_view.platform
    # carry above. It is NOT the device platform: that is a user_events
    # COLUMN derived server-side in analytics_ingest.py (the NULL-
    # `platform` incident), it is never a prop, and it must not become one.
    #
    # 'unknown' is a REAL value, not a placeholder: the calculator can be
    # reached for a league that is not in the session's cached list (deep
    # link, cold start before the switcher hydrates).
    #
    # There is deliberately NO `reason` prop. The client's only honest
    # split of "why is starter_impact absent" would be
    # `platform == 'sleeper'`, i.e. a pure function of the prop above —
    # two encodings of one fact, which is the two-sources-of-truth bug this
    # surface's history (#208/#248/#293) is a catalog of. The finer split
    # (no_slot_template vs roster_missing) is knowable ONLY server-side and
    # is recorded as deliberately-not-instrumented in the tracking plan.
    "lineup_impact_unavailable": frozenset({"platform"}),
    # ── Feedback #299 / #302, 2026-08-11 ────────────────────────────────
    # The EXIT half of the League drill-in. `league_team_opened` (P0-7,
    # above) is the enter half and is reused unchanged — there is no
    # parallel "focused" name.
    #
    # `via` is a CLOSED enum of the five ways focus can end, one per
    # control that calls the screen's single close helper:
    #   header_back   — #302's fixed stack-header "‹ All teams" (tab root)
    #   in_card_link  — the #243 in-card link (legacy root-stack push only;
    #                   mutually exclusive with header_back on screen)
    #   hardware_back — RESERVED, no emitter. #302's Android BackHandler was
    #     built and withdrawn before ship (iOS-only release, unverifiable on
    #     Android); the name is kept so re-enabling is one effect, not a
    #     taxonomy migration. Pinned both ways by check-analytics-297-302.js.
    #   tab_retap     — #302's re-tap of the already-active League tab
    #   refocus       — opened a DIFFERENT team without leaving the panel
    #   home_back     — D-269's header "Home" control, shown only during an
    #     arrival from a Home position tile; closes that drill-in and
    #     returns to the Home tab
    # A `league_team_opened` with no `league_team_closed` before the next
    # screen_left is the sixth case — abandoned by navigating away. It is
    # measured by ABSENCE on purpose: an unmount-cleanup emitter would
    # double-fire on React strict-mode remounts and invent dwell.
    #
    # `dwell_ms` terminates the focus interval the way screen_left
    # terminates screen_viewed. `rank` is the rank AT OPEN (carried in the
    # focus ref), so it joins to league_team_opened.rank even when the user
    # changes basis mid-focus. Bounded small integers; no league id, no
    # member id, no team name.
    "league_team_closed":     frozenset({"via", "dwell_ms", "rank"}),
    # ── Feedback #300, 2026-08-12 ───────────────────────────────────────
    # `position` is a CORE POSITION (QB | RB | WR | TE) — the single
    # position the ranked list is filtered to. It is NOT a device platform
    # and NOT a roster slot; the divider exists only for the four core
    # positions the server publishes a median for.
    #
    # `divider` is the render OUTCOME, three closed values, each read
    # straight off the memo the render itself reads — never re-derived:
    #   shown     — the line drew (`cutAfter` non-null)
    #   no_median — `medians[position]` absent from the payload: an old
    #               server, or the position missing from the object. The
    #               ops signal that the rollout is incomplete, and the
    #               reason this is a three-valued prop rather than a
    #               shown-only impression event.
    #   no_split  — a median arrived but marks no boundary (every team on
    #               one side, or a list too short to split), so the client
    #               deliberately draws nothing.
    "league_pos_candidates_viewed": frozenset({"position", "divider"}),
    # The conversion moment. `verb` ∈ offer | target is the user's action;
    # `side` ∈ above | below is the TAPPED TEAM's side of the median line.
    #
    # THE TWO ARE NOT REDUNDANT, and the reason is the mirror. The primary
    # roster's verb is fixed by the side (above ⇒ target theirs, below ⇒
    # offer yours), but the drill-in also stacks the MIRROR roster, whose
    # rows carry the OPPOSITE verb. So all four combinations occur, and
    # `mirror = (verb == 'target') == (side == 'below')` — i.e. the user
    # acted against the direction the line chose for them. That rate is
    # the direct test of the feature's central bet and it is unreadable
    # from either prop alone.
    #
    # `rank` is the tapped team's 1-based ON-SCREEN rank at the moment of
    # the pin (the same `selectedIdx` the drill-in header prints), so it
    # is coherent with `side` even if the user changed basis mid-focus —
    # which is also why it can differ from the `league_team_opened.rank`
    # that preceded it. Bounded small integer; no league id, no member id,
    # no team name, no player id.
    #
    # There is deliberately NO `band` prop (Buyer / Seller). Those labels
    # drive no behaviour by operator ruling, and the band is a pure
    # function of `rank` and `league_view.team_count` on the same mount.
    # See the tracking plan's deliberately-not-instrumented section.
    "league_candidate_pinned": frozenset({"verb", "position", "rank", "side"}),
    # ── P1 remediation, commit T1 — 2026-08-11 ──────────────────────────
    # P1-1/2, the share loop (LLD-p1-1-2.md §10.2 / §10.5).
    #
    # `mode` ∈ live | demo (the type also admits `league`, which never
    # reaches the calculator's share path). `landing` is the same boolean
    # documented on trade_card_shared above. `surface` ∈ calc_live |
    # calc_in_league | trades_liked — a CLOSED enum, and OMITTED on the
    # calculator's demo lane rather than faked. `tiers` is deliberately NOT
    # a member: D-P1-12 cancelled tier-board sharing outright.
    "calc_trade_shared":     frozenset({"mode", "landing", "surface"}),
    # `outcome` ∈ ok | rate_limited | demo | failed — the rung-A SUCCESS
    # rate, and the only way to tell "nobody shares" from "sharing is
    # broken". Fired on every mint attempt that reached the server, and it
    # is dismissal-INDEPENDENT: unlike calc_trade_shared it does not wait
    # for the share sheet to resolve. That is precisely why it is a SYSTEM
    # OUTCOME and not a user action — see NON_INTENT_EVENTS in
    # analytics_queries.py. `give_n`/`receive_n` are 0–5 (server's
    # _SHARE_PACKAGE_SIDE_MAX). The client-side `skipped` state fires NO
    # event at all and is not an `outcome` value.
    "share_package_created": frozenset({"surface", "give_n", "receive_n",
                                        "outcome"}),
    # P1-5, the promoted invite CTA (LLD-p1-5.md §8). Both rows carry the
    # SAME four props as the extended invite_shared row above minus
    # `league_id`, which stays exclusive to invite_shared — see that row for
    # the closed `surface` enum, the null-not-zero rule on the counts, and
    # the league-vs-device meaning of `platform`.
    #
    # invite_cta_shown is an IMPRESSION (the card rendered; the user has not
    # chosen anything) and is NON_INTENT. invite_cta_tapped is a real
    # decision and stays INTENT.
    #
    # Known measurement caveat, recorded so the number is not over-read
    # later (D-P1-04 / HLD §H OG-12): on the Matches empty state the block
    # sits inside a region with no scroll container, so
    # invite_cta_shown{surface: matches_empty} is a MOUNT COUNTER, not a
    # true impression, until that clipping is fixed. The league_home surface
    # is unaffected and its rate is sound.
    "invite_cta_shown":      frozenset({"surface", "not_joined",
                                        "total_mates", "platform"}),
    "invite_cta_tapped":     frozenset({"surface", "not_joined",
                                        "total_mates", "platform"}),
    # ── #295/#296/#305 mock-draft family, 2026-08-13 ─────────────────────
    # `platform` (REQUIRED on all five, never null) is the LEAGUE platform
    # (sleeper | espn | mfl | fleaflicker | unknown) from the session league
    # cache — the InLeagueCalculator convention verbatim, NOT the device
    # platform (that is a user_events COLUMN; the NULL-`platform` incident).
    # `mode` ∈ cpu | manual = settings_echo.mode, the only mode truth.
    # `mock_started` props read off the server's resolved settings_echo,
    # never the setup sheet's request values. `mock_pick_made.for_own_team`
    # = the just-picked slot's roster_id vs settings_echo.user_owner_id
    # (always true in cpu mode). `mock_completed.user_picks` counts
    # my_picks.length — the user's TEAM's picks, never a `by == "user"`
    # count (in manual mode every pick is by:"user").
    # `mock_create_refused.reason` is the typed-empty reason verbatim
    # (open string).
    # #328: `ownership_source` ∈ platform|user|partial|none|null — resolved
    # provenance of the traded-pick overlay, read off settings_echo like the
    # rest. The fallback rate per platform is one query.
    "mock_started":        frozenset({"platform", "teams", "rounds", "type",
                                      "order_source", "mode",
                                      "ownership_source"}),
    "mock_pick_made":      frozenset({"platform", "mode", "round", "pick_no",
                                      "for_own_team"}),
    "mock_completed":      frozenset({"platform", "mode", "rounds", "teams",
                                      "user_picks"}),
    "mock_abandoned":      frozenset({"platform", "mode", "picks_made"}),
    "mock_create_refused": frozenset({"platform", "reason"}),
    # ── #322–#327 mock-draft room UI (G2), 2026-08-16 ────────────────────
    # Same prop conventions as the family above: `platform` is the LEAGUE
    # platform from the session league cache (never the device platform);
    # `mode` ∈ cpu | manual = settings_echo.mode. Low-cardinality only.
    # mock_team_sheet_opened — "Your team" link tapped (the sheet opens);
    #   `round`/`pick_no` locate the moment in the draft.
    # mock_pool_filtered — a non-All position chip selected; `position` ∈
    #   QB | RB | WR | TE (the All chip fires nothing — it is the reset).
    # mock_pool_searched — at most ONCE per turn, on the first non-empty
    #   query. `filter_position` is the position filter active when the
    #   search began (ALL | QB | RB | WR | TE) — the query string is NOT
    #   sent, by design.
    "mock_team_sheet_opened": frozenset({"platform", "mode", "round",
                                         "pick_no"}),
    "mock_pool_filtered":     frozenset({"platform", "mode", "position"}),
    "mock_pool_searched":     frozenset({"platform", "mode",
                                         "filter_position"}),
    # ── Bell inbox, 2026-08-13 ────────────────────────────────────────────
    # Tracking plan: docs/plans/notif-inbox-growth/analytics.md. MOBILE
    # ONLY — web/js/app.js has no analytics SDK (no track(), no /api/events
    # caller), so none of these three is a product-wide rate. Said here
    # because the number is easier to over-read than to re-derive.
    #
    # notif_inbox_opened — `unread_count` is read BEFORE markAllRead()
    #   runs (after, it is always 0). `row_count` is the PRE-HYDRATION row
    #   count: the server fetch is async and lands later, so this is "rows
    #   the user saw immediately", never "rows the server holds". Firing
    #   after the network settles would lose every offline open, which is
    #   why it is measured this way.
    "notif_inbox_opened":    frozenset({"unread_count", "row_count"}),
    # notif_row_tapped — fired BEFORE resolveNotificationTarget, so a tap
    #   on an unroutable kind is still recorded. That is deliberate: a row
    #   tapped that goes nowhere is exactly the referral_joined bug this
    #   batch fixes, and this event is the only way to catch the next one.
    #   `type` is the row's data.type verbatim ('' when absent).
    "notif_row_tapped":      frozenset({"type", "position", "age_hours"}),
    # notif_empty_state_shown — `not_joined`/`total_mates` are int | null,
    #   under the SAME rule as the invite rows above: NULL IS HONEST, 0 IS
    #   A LIE. The bell is global — it opens with no active league and
    #   before /api/league/summary lands, and neither case is "everyone
    #   joined". `invite_offered` is whether the penetration gate opened.
    "notif_empty_state_shown": frozenset({"not_joined", "total_mates",
                                          "invite_offered"}),
    # ── Dropped-emitter backlog registration, 2026-08-13 ─────────────────
    # Every row mirrors what the SHIPPED emitter sends today — no reserved
    # keys, no reconciliation renames (the addendum records call sites).
    # `surface` on prompt_shown is the InterruptSurface enum
    # (quickset_prompt | coach_mark | apple_banner | outlook_banner —
    # mobile useInterruptCoordinator.ts, the values are carried there), plus
    # `roster_setup_card` (roster-first setup's TradesHome return card,
    # fired directly by RosterSetupEntryCard — it does not go through the
    # interrupt coordinator, so InterruptSurface is unchanged). An enum
    # widening, not a new prop.
    "prompt_shown":            frozenset({"surface"}),
    "apple_banner_dismissed":  frozenset(),
    # push_primer_shown.trigger ∈ session | want_it (usePushPriming.ts);
    # push_primer_dismissed.declines is the post-increment decline count.
    "push_primer_shown":       frozenset({"trigger"}),
    "push_primer_accepted":    frozenset(),
    "push_primer_dismissed":   frozenset({"declines"}),
    # `topic` is the HelpSheet topic key (matching | trade_pricing today).
    "help_opened":             frozenset({"topic"}),
    "help_read_more_tapped":   frozenset({"topic"}),
    # `surface` ∈ matches | matches_awaiting | trades | trios (the trios
    # mount omits `side`); `side` ∈ give | receive where present.
    "player_menu_opened":      frozenset({"surface", "side"}),
    "calc_clear_undone":       frozenset(),
    "match_dismiss_undone":    frozenset({"match_id"}),
    "suppression_undo_tapped": frozenset(),
    # sessionTally spread + deck length at summary render.
    "deck_summary_viewed":     frozenset({"passed", "liked", "proposed",
                                          "deck_size"}),
    "demo_bridge_tapped":      frozenset(),
    "trade_asset_removed":     frozenset({"side"}),
    "trade_edit_in_calculator_tapped": frozenset(),
    "trade_keep_side_tapped":  frozenset({"side"}),
    # `restored` — whether clearing the pin restored a pre-pin deck snapshot.
    "trade_pin_cleared":       frozenset({"restored"}),
    "trade_swap_suggest_opened": frozenset({"side"}),
    # `marked` is the RESULTING untouchable state (post-toggle).
    "untouchable_toggled":     frozenset({"marked"}),
    "trio_entry_tapped":       frozenset({"from"}),
    "trio_session_started":    frozenset(),
    "notif_denied_settings_shown":  frozenset(),
    "notif_denied_settings_tapped": frozenset(),
    "pick_pricing_mode_changed":    frozenset({"mode"}),
    "stud_tax_mode_changed":        frozenset({"mode"}),
    "guide_tour_reenabled":         frozenset(),
    # `version` is the app version the request fired under (StoreReview
    # once-per-version backoff key).
    "rating_prompt_requested":      frozenset({"trigger", "version"}),
    # Premium rankings import v1 ([D-058]) — see the block in
    # ALLOWED_CLIENT_EVENTS. Closed enums only; no filename, no column
    # names, no player values.
    "rankings_preset_detected":     frozenset({"source", "via",
                                               "set_confirmed"}),
    "rankings_preset_fallback":     frozenset({"via"}),
    # ── Guided Onboarding v2 addendum, 2026-08-15 ───────────────────────
    # `step` is the script id the guide asked for (same vocabulary as
    # guide_step_shown.step); `blocked_by` is the refusal reason — the
    # authoritative low-cardinality union is the client's `GuideBlockedBy`
    # type (mobile/src/state/useGuide.ts): guide_active | slot_busy | seen |
    # display_cap | invalidated | retired | degrade | v1_release_cap |
    # matched. One row per deferral episode, not per retry.
    "guide_step_suppressed":   frozenset({"step", "blocked_by"}),
    # `source` on all three is the entry point that produced the receipt
    # (guide hand-off vs. organic), so adoption can be attributed without
    # a session join: outlook_saved ∈ guide | sheet | strip;
    # awaiting_segment_viewed ∈ guide | tab | push.
    # `source` gains `review` (#357): Team Review's window beat makes the SAME
    # write the guide and the Trade DNA sheet make, so it joins this adoption
    # series rather than splitting it with a private event.
    "outlook_saved":           frozenset({"source"}),
    "team_review_opened":      frozenset({"league_id", "source"}),
    "team_review_beat_viewed": frozenset({"league_id", "beat", "index"}),
    "team_review_exited":      frozenset({"league_id", "beat", "index", "outcome"}),
    "team_review_action_taken": frozenset({"league_id", "beat", "action"}),
    # Roster-first setup (analytics.md §2): ids, counts and closed enums only.
    #   entry   ∈ first_pass | roster_changed | manual_dna | entry_card
    #             (first_pass = the automatic entry, pushed on the user's
    #             first declined Find a Trade suggestion in a league)
    #   stage   ∈ toggles | rank | tiers   (`tiers` = the one-page tier
    #             placement step, flag `trades.roster_tier_rank`, 2026-11-11)
    #   surface ∈ entry_card | roster_changed_card | dna_row
    # `position` on roster_setup_rank_saved is a CORE POSITION
    # (QB|RB|WR|TE) — the roster position being ranked, NOT a device
    # platform (the NULL-`platform` incident).
    "roster_setup_shown":         frozenset({"league_id", "entry", "roster_size",
                                             "pick_count", "prefilled_count"}),
    "roster_setup_toggles_done":  frozenset({"league_id", "entry", "move_count",
                                             "keep_count", "open_count",
                                             "pick_move_count", "pick_keep_count",
                                             "changed_count", "duration_ms"}),
    "roster_setup_rank_saved":    frozenset({"league_id", "position",
                                             "players_ranked", "players_total"}),
    "roster_setup_completed":     frozenset({"league_id", "entry", "ranked_positions",
                                             "changed", "duration_ms"}),
    "roster_setup_skipped":       frozenset({"league_id", "entry", "stage"}),
    "roster_setup_prompt_tapped": frozenset({"league_id", "surface", "new_asset_count"}),
    # scope-tier-rank.md §4: counts only. moved_up/down are relative to the
    # pre-fill tier; positions_saved = the number of per-position saves (0-4).
    "roster_setup_tiers_saved":   frozenset({"league_id", "entry", "moved_count",
                                             "moved_up_count", "moved_down_count",
                                             "players_total", "positions_saved",
                                             "duration_ms"}),
    # Team overhaul (BUILD-CONTRACT §2): ids, counts and enums only.
    "overhaul_started":            frozenset({"league_id", "outlook", "entry"}),
    "overhaul_roadmap_selected":   frozenset({"overhaul_id", "roadmap_id", "package_count"}),
    "overhaul_batch_requested":    frozenset({"overhaul_id", "batch_id", "package_count",
                                              "offer_count", "tied_package_count"}),
    "overhaul_fallback_requested": frozenset({"overhaul_id", "package_id", "tier", "offer_count"}),
    # `side` ∈ give | receive — the targeting board half the pin landed on
    # (the same vocabulary as player_menu_opened.side). `source` ∈
    # deck_summary | board | maxpf_moves (2026-11-12: "Find trades for
    # [player]" on the user's own Standings card, side always give) |
    # playoff_targets (2026-11-14: the same button in the Playoff targets
    # section of that card, side always receive).
    "finder_target_pinned":    frozenset({"side", "source"}),
    # `position` is a CORE POSITION (QB|RB|WR|TE) — the QuickSet walk being
    # started, NOT a device platform (the NULL-`platform` incident).
    "quickset_started":        frozenset({"position", "source"}),
    "awaiting_segment_viewed": frozenset({"source"}),
    # ── Decline-reason capture, 2026-08-17 ──────────────────────────────
    # SPEC §6, which enumerates every property — these two rows are that
    # list and nothing more. See the block in ALLOWED_CLIENT_EVENTS for why
    # they are client-fired and why no free-text prop exists.
    #
    # CLOSED ENUMS, exactly as SPEC §2 defines them:
    #   reason        ∈ value | fit | other                     (3 values)
    #   detail        ∈ value_giving | value_getting | value_other |
    #                   fit_outlook | fit_new_weakness | fit_duplicate |
    #                   fit_other | other_player_keep |
    #                   other_player_avoid | other_picks_keep |
    #                   other_waiting | other_text             (12 values)
    #                 `other_picks_keep` / `other_waiting` joined on
    #                 2026-11-10 (WS3): written only by the cadence chips
    #                 (flag trade.pass_reason_cadence), which fire BOTH
    #                 layer events for one tap. No new prop.
    #                 The two `other_player_*` codes joined the enum on
    #                 2026-08-19 (SPEC §2 amendment, D-080) when the
    #                 "Neither" tile gained structured options. NO NEW EVENT
    #                 and no new property — this widens the `detail` enum of
    #                 an event that already exists, so the emitter in
    #                 TradesScreen is unchanged. `detail` is registered here
    #                 as a prop NAME; the enum lives in this comment and in
    #                 database.PASS_REASON_LAYER2, which is what the route
    #                 validates against.
    #   switched_from ∈ the three `reason` values, or the LITERAL string
    #                   'none' when the user did not change tiles. 'none'
    #                   is a real value, not a placeholder: absence would be
    #                   indistinguishable from a dropped prop, and the
    #                   switch RATE is what says whether the three tiles
    #                   read clearly on first contact.
    #
    # `platform` here is the DEVICE platform (ios | android | web), set
    # explicitly at the emitter per SPEC §6. That makes this the one
    # deliberate exception to the rule stated on invite_shared and
    # lineup_impact_unavailable above — device platform is normally a
    # user_events COLUMN derived server-side in analytics_ingest.py and
    # never a prop. It is registered because the spec is operator-approved
    # and explicit, and because a prop the client sends but this registry
    # omits is stripped silently behind a 200 (the failure mode this file
    # exists to prevent). The COLUMN remains authoritative for any
    # cross-event platform cut; this prop is the emitter's own claim, and
    # a disagreement between the two is a client bug worth seeing.
    #
    # `ms_since_render` is card-render → this write, in ms.
    # `has_free_text` (layer 2 only) is a BOOLEAN — whether the row carries
    # free text, never the text.
    "trade_pass_layer1": frozenset({"reason", "switched_from",
                                    "impression_id", "trade_id",
                                    "ms_since_render", "platform"}),
    "trade_pass_layer2": frozenset({"reason", "detail", "has_free_text",
                                    "switched_from",
                                    "impression_id", "trade_id",
                                    "ms_since_render", "platform"}),
    # ── Deck double-fire guards, 2026-08-18 ─────────────────────────────
    # Addendum: docs/business/analytics/2026-08-18-swipe-guard-blocked.md,
    # whose props table IS this row and nothing more.
    #
    # CLOSED ENUMS:
    #   guard    ∈ swipe_undo | decline_reasons  — which early-return fired.
    #             A third guard extends the enum HERE first.
    #   decision ∈ like | pass — what the user was trying to do. A `like`
    #             row on a card already passed is the escape attempt, and it
    #             is what separates "double-tapped" from "trapped".
    #
    # `blocked_n` is the CONSECUTIVE block count on this (card, guard), and
    # only ladder points are emitted (1,2,3,5,10,25). blocked_n == 1 is an
    # ordinary double-fire; >= 3 cannot be one. Read max(blocked_n), never
    # count(rows).
    # `impression_id` is the SERVE, not the card — the trap is per-serve (a
    # re-fronted card is a fresh predicament on the same trade_id) — and is
    # the literal 'none' when absent, matching reasonEventProps() so a
    # missing serve is distinguishable from a stripped prop.
    # `ms_since_render` is card-render → block, in ms (same source as the
    # trade_pass_layer* family): a fat-finger double-tap and a user tapping
    # again because nothing happened are tens of ms apart vs seconds.
    #
    # NO `platform` PROP, on purpose. Device platform is a user_events
    # COLUMN derived server-side in analytics_ingest.py (the NULL-`platform`
    # incident); the trade_pass_layer* rows above are the one deliberate,
    # operator-approved exception and this event does not inherit it.
    # No player ids, names, league identity or free text — nothing here
    # identifies a person; league_id rides the envelope column as always.
    "swipe_guard_blocked": frozenset({"guard", "decision", "trade_id",
                                      "impression_id", "blocked_n",
                                      "ms_since_render"}),
    # ── #362 standing offers, 2026-08-19 ────────────────────────────────
    # MANDATORY: the import-time completeness check below raises ValueError
    # at boot for any ALLOWED_CLIENT_EVENTS member with no entry here.
    # Counts only — `seasons_offered`/`teams_offered` are the sizes of the
    # pill/row sets SHOWN, `seasons`/`teams` the sizes SELECTED. No member
    # ids, no player ids, no free text (R-19).
    "standing_offer_prompted": frozenset({"round", "seasons_offered",
                                          "teams_offered"}),
    "standing_offer_posted":   frozenset({"round", "seasons", "teams",
                                          "used_all_teams"}),
    "standing_offer_skipped":  frozenset({"snoozed", "retired"}),
    "standing_offer_revoked":  frozenset({"age_days"}),
    # ── #384 merged calculator + finder, 2026-08-22 ─────────────────────
    # Addendum: docs/business/analytics/2026-08-22-384-calc-finder-
    # addendum.md, whose props table IS this block and nothing more. An
    # unregistered prop key is STRIPPED at ingest while the envelope still
    # reports dropped == 0, so a narrowed row is silent data loss.
    #
    # CLOSED ENUMS:
    #   calc_tour_started.source ∈ auto | show_me_around — the two entry
    #     points calcTour.ts:startCalcTour takes. The split is the whole
    #     point: `auto` is the tour the product forces, `show_me_around` is
    #     the tour a user asked for, and their completion rates are not
    #     comparable numbers.
    #   calc_tour_ended.reason ∈ finished | abandoned. `beats_shown` is the
    #     count of beats actually rendered at exit (int >= 0) — where the
    #     tour lost people. The pre-#384-fix emitter zeroed its counter
    #     BEFORE reading it and shipped `beats_shown: 0` on every row (the
    #     e2e review's finding); the emitter now snapshots first. A field
    #     that is 0 on every row in a window is that bug returning, not a
    #     tour nobody sees — beat 1 renders before any exit can fire.
    #   calc_mode_switched.mode ∈ live | league — the mode being switched
    #     TO. Same vocabulary as calc_cleared.mode.
    #   calc_asset_added.side ∈ give | receive (the `player_menu_opened.side`
    #     and `finder_target_pinned.side` vocabulary).
    # `on` is a BOOLEAN — the RESULTING include-players state (post-toggle),
    # the `untouchable_toggled.marked` convention.
    "calc_tour_started":           frozenset({"source"}),
    "calc_tour_ended":             frozenset({"reason", "beats_shown"}),
    # `beat` is the script beat id (n10…n24) that could not be built — a
    # bounded vocabulary owned by components/analystScript.ts, never copy.
    "calc_tour_beat_missing":      frozenset({"beat"}),
    "calc_mode_switched":          frozenset({"mode"}),
    "calc_asset_added":            frozenset({"side"}),
    "calc_cleared":                frozenset({"mode"}),
    # The calculator's hand-off, and the one row here that carries shape.
    # `path` (#384 W6-B, D-153) is the LOW-CARDINALITY fork the tap took:
    #   'fair'  — the canvas had a give side, so the tap ran the synchronous
    #             fairness sweep (POST /api/trades/fair-packages)
    #   'model' — the canvas was empty, so the tap ran the model deck
    # It REPLACES `include_players`, which described a toggle that no longer
    # exists. The two are not renameable into each other: the toggle was the
    # user's declaration, `path` is what the system actually did.
    # `give_count` / `receive_count` are small ints (assets per side, the
    # trade_sent naming); `has_partner` (bool) is whether a trade partner was
    # selected. NO player ids, NO names, NO league id (that rides the envelope
    # column), and NO device platform — that is a user_events COLUMN
    # derived server-side (the NULL-`platform` incident).
    # R1 widening (time to suggestion, addendum v2): + `search_id`, the same
    # client UUID as the tap's find_trades_tapped {source: calculator}.
    "calc_find_a_trade_tapped":    frozenset({"path",
                                              "give_count", "receive_count",
                                              "has_partner", "search_id"}),
    # The ✓ cell's outcome (#384 W6-A / D-152). `queued` is a BOOLEAN — did
    # the server record the package as a like. `reason` is present ONLY on
    # `queued: false` and is a LOW-CARDINALITY enum: the six server refusal
    # codes (`server.CALC_QUEUE_REASONS`, mirrored in
    # docs/cross-client-invariants.md and mobile/src/api/trades.ts) plus the
    # client-only value `error` for a request that never got an answer. NO
    # player ids, NO opponent id, and NOT the server's `detail` string —
    # detail is free text for the server log, and admitting it here would put
    # unbounded cardinality (and player names) into a props column.
    "calc_trade_queued":           frozenset({"queued", "reason"}),
    # `pin_count` (int >= 0) on both deck rows: how many assets were pinned
    # when the user backed out / retried. It is the ONLY number that
    # separates "the finder returns nothing with three pins" from "the user
    # changed their mind", which is what both affordances exist to answer.
    "deck_back_to_calculator":     frozenset({"pin_count"}),
    "deck_unpin_retry":            frozenset({"pin_count"}),
    # #384 W6-B — the fair deck's "Search all trades" exit. NO props on
    # purpose: a fair deck has no pins to count (the anchor rode the request,
    # not the pin store), the partner is already on every card the user just
    # saw, and the model run this exit dispatches fires its own
    # `find_trades_tapped` with the source. A prop here would be a second
    # source of truth for a fact two other rows already carry.
    "deck_search_all_tapped":      frozenset(),
    # #402/#403 — the shop window. `asset_position` is the shopped asset's
    # position (QB/RB/WR/TE, or PICK for a pick pseudo-asset — shopping a
    # pick is legitimate); `source` is a closed enum, 'more_offers' in W1;
    # `give_count` (int ≥ 1) is how many give-side assets the tapped card
    # held — the chooser-vs-direct split in one number. `mode` is the
    # shop-mode enum (tier_up/tier_down/same_value) and `n_ideas` the
    # selected mode's visible idea count. `shop_positions_selected` carries
    # the COUNT only — the selected set is user preference data and would
    # raise prop cardinality for no analytic gain (lld-delta.md §8). NO
    # player ids anywhere.
    "shop_opened":                 frozenset({"asset_position", "source",
                                              "give_count"}),
    "shop_mode_selected":          frozenset({"mode", "n_ideas"}),
    "shop_positions_selected":     frozenset({"n"}),
    "shop_dismiss_undone":         frozenset({"mode"}),
    # The overlay pair. `opened` carries NO props on purpose: the card it
    # belongs to is already identified by the trade_pass_layer* rows and by
    # trade_card_viewed on the same card, and a trade_id here would be a
    # third source of truth for one interaction (#208/#248/#293).
    # `banked` is a BOOLEAN — whether a layer-1 reason was committed before
    # the dismiss. Never the free text, and never a reason code: the code
    # is `trade_pass_layer1.reason`'s job and duplicating it here would let
    # the two disagree.
    "trade_pass_overlay_opened":    frozenset(),
    "trade_pass_overlay_dismissed": frozenset({"banked"}),
    # Pass-reason cadence pair (WS3). `trade_id` names the card the chips sat
    # on (the join to the trade_pass_layer* answer on the same card);
    # `consecutive_passes` is the run length that triggered the ask, an int.
    # No reason codes here — the answer is trade_pass_layer1/_layer2's job.
    "pass_reason_prompt_shown":     frozenset({"trade_id", "consecutive_passes"}),
    "pass_reason_prompt_dismissed": frozenset({"trade_id"}),
    # `prompt_deferred` — the row MIRRORS what the shipped emitter sends
    # today (useInterruptCoordinator.ts:170/183), the registration-only
    # discipline of the 2026-08-13 backlog sweep. `surface` is the
    # InterruptSurface enum, identical to `prompt_shown.surface`
    # (quickset_prompt | coach_mark | apple_banner | outlook_banner |
    # guide_step | paywall_offer). `blocked_by` is the refusal reason: the
    # literal 'tour' for a calc-tour hold, otherwise the InterruptSurface
    # currently holding the slot. One row per deferral episode, not per retry.
    # `paywall_offer` (#393 M2) appears only as `blocked_by`, while the
    # paywall offer holds the slot: the offer claims it imperatively (as the
    # guide does), so it never emits prompt_shown and is never itself the
    # `surface` of a deferral.
    "prompt_deferred":             frozenset({"surface", "blocked_by"}),
    # ── Paywall funnel (IAP enablement, 2026-08-28) ──────────────────────
    # `source` is the paywall ENTRY POINT — the `gate` string of the 402 that
    # sent the user here (portfolio | league_limit | knobs | …, foundation
    # §2.2) or a non-gate origin like `settings` / `onboarding`. Low
    # cardinality, owned by the gate list, never free text.
    #
    # `platform` on paywall_viewed is the `?platform=` VARIANT the config
    # was fetched with (ios | web | extension — server.py
    # `_PAYWALL_PLATFORMS`), i.e. which server-rendered paywall the user
    # actually saw. It is NOT the device platform: that is a user_events
    # COLUMN derived server-side, and duplicating it in props is the
    # NULL-`platform` incident. The two coincide today and will not once
    # web/pro.html ships.
    #
    # `product_id` is the store SKU (ftf_pro_monthly | ftf_pro_annual |
    # ftf_founder | ftf_season_pass_2026 | ftf_tip_199 | ftf_tip_499 |
    # ftf_tip_999 — docs/cross-client-invariants.md),
    # a closed vocabulary. NO price, NO currency, NO transaction or receipt
    # identifier ever rides in props: the money is the ledger's
    # (subscription_events) and the receipt is Apple's.
    #
    # `user_cancelled` (bool) is the one prop that makes paywall_purchase_
    # failed readable — an Apple sheet the user backed out of is a decision,
    # a StoreKit error is a defect, and a single failure count conflates
    # them. `restored` (bool) is whether Restore Purchases actually found an
    # entitlement; a false-heavy series is the "I paid and it's gone"
    # support ticket before it is filed.
    #
    # paywall_viewed, #393 (analytics-lead's grant; registered with the M1
    # emitter, PaywallScreen.tsx): `source` is the CLOSED set
    #   first_opinion | left_deck | gate | settings | preview_end | unknown | tip_jar
    # and, on paywall_purchase_* only, the league pass upsell pages that led
    # to the purchase (D-290): upsell_plans | upsell_who | upsell_free |
    # upsell_after (LeaguePassScreen's league product, or the paywall's own
    # purchase resumed from page B or C).
    # (first_opinion / left_deck = the offer trigger after the first opinion
    # or on leaving the deck; gate = a locked action's 402 or a pre-check;
    # preview_end = the free page's end card; settings = Settings › See plans;
    # tip_jar = TipJarScreen, Settings › Subscription › Support Fleeced).
    # `gate` is the 402's reason, verbatim from the server's closed enum
    #   preview_used | trial_expired | lapsed | never_trialed
    # (verify_required never reaches the paywall: it opens the VerifySheet).
    # `kind` is the locked action's family, find | send, which picks the
    # headline. Both ride ONLY when a locked action opened the paywall.
    "paywall_viewed":              frozenset({"source", "platform", "gate", "kind"}),
    "paywall_purchase_initiated":  frozenset({"product_id", "source"}),
    "paywall_purchase_completed":  frozenset({"product_id", "source"}),
    "paywall_purchase_failed":     frozenset({"product_id", "user_cancelled"}),
    "paywall_restore":             frozenset({"restored"}),
    # ── Home hub (flag `nav.home_hub`, 2026-10-10; scope.md §1) ──────────
    # `tile` is a CLOSED vocabulary:
    #   outlook | standings | overall_rank          — the three status rows
    #   buy | sell | position_ranking               — a position tile's controls
    #                                                 (position_ranking = the
    #                                                 no-split fallback button)
    #   position_roster                             — the tile's BODY (flag
    #     nav.home_position_roster, D-269): League rankings at that position
    #     with the user's own team drilled in
    #   find_trade | rank | matches | trends | usage_rates | free_agents — task tiles
    #   (usage_rates: the Usage Trends tile, only while usage_trends.enabled)
    #   link_league | retry                          — empty/error states
    #   playoff_options                              — the playoff card's
    #     "View" while it opens the half sheet (flag league.direction_view_sheet,
    #     D-270); `standings` stays the percentage tap and the sheet's
    #     "View projected standings"
    #   improve_playoffs | improve_pick              — a sheet row that opens
    #     an Improve page (D-270; the card's buttons, cells A/B, are deferred)
    #   next_move                                    — Home's next-move row
    #     under the playoff card (flag league.next_move, D-278, docs/plans/
    #     home-next-move/scope.md): opens Find a Trade with that one player,
    #     as the list row's "Find trades" does. No prop: whether it was a buy
    #     or a sell rides the `finder_target_pinned` that follows (side
    #     receive | give, screen Home).
    # `position` (QB|RB|WR|TE) and `band` (seller|buyer|mid — the USER's
    # band at that position) ride ONLY on buy / sell / position_ranking /
    # position_roster. `split` (shown | no_split | no_median — the tile's
    # state, utils/positionSplit) rides ONLY on position_roster, so a body
    # tap on a "No clear split" tile is not read as Mid-pack.
    # `band` with `tile` is what makes the suggested-side emphasis readable:
    # a Seller tapping Sell took the suggestion. No league id, no team, no
    # player, no device platform (a user_events COLUMN, never a prop).
    # `via` (card | sheet, D-270) rides ONLY on the playoff card's direction
    # taps: playoff_options (card), and standings / improve_playoffs /
    # improve_pick chosen in the half sheet (sheet). Absent everywhere else,
    # so today's taps keep their exact shape.
    "home_tile_tapped":            frozenset({"tile", "position", "band", "split", "via"}),
    # `segment` — the view the tap SELECTED: record | points from the single
    # standings table (2026-11-12, docs/plans/home-engagement/
    # scope-standings-table.md); current | projected on older builds (the
    # retired segment, whose Projected tap ran the outlook simulation).
    # Neither new value runs anything: the table reads the saved forecast.
    "standings_segment_changed":   frozenset({"segment"}),
    # Max PF moves (contract §9). No player id or name in any prop.
    #   maxpf_moves_viewed.state ∈ ready | no_moves | unavailable | no_miss |
    #     draft_order_not_maxpf | after_trade_deadline | season_over (the
    #     server's `max_pf_moves.state` verbatim); n_moves = rows listed (int
    #     ≥ 0); band ∈ jets | rebuilder | contender | championship | none
    #     (the server's `baseline.playoff_band`; not home_tile_tapped's
    #     per-position band).
    #   v1.1 (D-261, 2026-11-13), additive: n_listed = rows listed whether
    #     or not they pass (int ≥ 0; n_moves keeps its v1 meaning, passing
    #     rows listed, 0 unless ready); any_pass = a listed row or combined
    #     entry passes the threshold (bool). Builds ≤ 191 send neither.
    #   maxpf_move_expanded.position = the row's position string; rank 1..8.
    #     v1.1: a combined line ("Top 2 together") sends rank 'combined_2' |
    #     'combined_3' and position 'combined'.
    #   draft_order_rule_answered.answer ∈ maxpf_lowest_first |
    #     reverse_standings | lottery_or_other | not_sure; source ∈
    #     first_ask | change.
    "maxpf_moves_viewed":          frozenset({"state", "n_moves", "band", "n_listed", "any_pass"}),
    "maxpf_move_expanded":         frozenset({"position", "rank"}),
    "draft_order_rule_answered":   frozenset({"answer", "source"}),
    # Playoff targets (contract §9). No player id or name in any prop.
    #   playoff_targets_viewed.state ∈ ready | no_targets | no_sellers |
    #     near_certain | clinched | eliminated | after_trade_deadline |
    #     season_over | unavailable (the server's `playoff_targets.state`
    #     verbatim); n_listed = rows listed (int ≥ 0); any_pass = a listed
    #     row passes the threshold (bool); n_sellers = teams selling now,
    #     the server's `eligible_teams` (int ≥ 0); band ∈ jets | rebuilder |
    #     contender | championship | none (`baseline.playoff_band`).
    #   playoff_target_expanded.position = the row's position string; rank 1..8.
    "playoff_targets_viewed":      frozenset({"state", "n_listed", "any_pass", "n_sellers", "band"}),
    "playoff_target_expanded":     frozenset({"position", "rank"}),
    # Improve pages and the Home playoff card (spec §9; D-265, D-270). No
    # player id or name in any prop.
    #   direction_card_shown.band ∈ low | middle | high | none (the server's
    #     `team_direction.band`; none while the forecast is not usable);
    #     primary ∈ playoffs | draft_pick | none (the server's); shown ∈
    #     playoffs | draft_pick | both | none (buttons drawn on the card:
    #     always none until cells A/B ship); sheet = "View" opens the half
    #     sheet (bool); pick_shown = the projected pick figure is drawn (bool).
    #   direction_page_opened.page ∈ playoffs | draft_pick; source ∈ card |
    #     sheet | standings | other_page | deep_link; state = the page's
    #     feature block `state` verbatim, or unavailable | error | no_league
    #     when the page shows no list.
    "direction_card_shown":        frozenset({"band", "primary", "shown", "sheet", "pick_shown"}),
    "direction_page_opened":       frozenset({"page", "source", "state"}),
    # ── Minimum-version gate (B8, 2026-10-24) ────────────────────────────
    # Both props are version INTS (major*10000 + minor*100 + patch, see
    # docs/cross-client-invariants.md): `min_version` is the served
    # app_min_version, `app_version_int` the build's own. No version string,
    # no ids, no device platform (a user_events COLUMN, never a prop).
    "update_gate_shown":           frozenset({"min_version", "app_version_int"}),
    "update_gate_tapped":          frozenset({"min_version", "app_version_int"}),
    # ── Sleeper app hand-off (2026-10-28; grant G1–G7, widened @ 8b63ef10) ─
    # Every value set is CLOSED. This registry constrains keys only, so the
    # enums ride here and in the addendum:
    #   surface  ∈ free_agents | usage_trends | send_button | trade_queue
    #   target   ∈ add | trade
    #   rung     ∈ add | player | players_tab | league | bare | trade |
    #              trades_tab — the rung actually opened (#351 PRD §4.1)
    #   outcome  ∈ app | not_installed. not_installed means `openURL`
    #              REJECTED; the client never calls canOpenURL (G4)
    #   has_drop   bool, only on a target=add row on any surface but
    #              send_button. ABSENT, never null, on send_button and every
    #              target=trade row (G2)
    # One row per hand-off: a Send All of N queued trades is one. No player
    # id, name or league id (G5). No device `platform`: that is a
    # user_events COLUMN, never a prop.
    "sleeper_handoff_resolved":    frozenset({"surface", "target", "rung",
                                              "outcome", "has_drop"}),
    # ── D1 free-agent moves (2026-11-01, scope.md §1; addendum
    # 2026-11-01-fa-move-events.md). Every row carries `league_platform` ∈
    # sleeper | mfl | espn (P2, C1: always present, never null — the client
    # emits only in `submit` mode, where it is set). NEVER a prop named
    # `platform`: that is the device-platform column. Values are carried by
    # this comment and the addendum (this registry constrains KEYS):
    #   `surface` ∈ free_agents | usage_trends — the claim sheet's host.
    #   connect_shown `reason` ∈ not_linked | expired | unverified |
    #     other_account | unknown (`unknown` = a connect value outside the
    #     closed set; the UI still shows the plain connect step).
    #   consent_shown `reason` ∈ first | lapsed | version | withdrawn.
    #   write_failed `error_code` is CLOSED, 21 values, platform-free (C2/C3):
    #     feature_disabled | bad_request | verification_required |
    #     not_linked | expired | unconfigured | consent_required |
    #     roster_full_drop_required | asset_not_owned | player_unavailable |
    #     waiver_bid_over_budget | waiver_claim_unsupported |
    #     move_kind_changed | rejected | write_failed | outcome_unknown |
    #     move_in_progress | internal_error | network | timeout | unknown.
    #     "Couldn't confirm" = outcome_unknown | internal_error | timeout |
    #     network, or unknown with status >= 500 or 200-299 (a 2xx the
    #     client couldn't read); unknown with a 4xx stays out. "Repeat tap
    #     blocked" = move_in_progress (C4, widened by analytics-lead in
    #     round 3). `status` is the HTTP status, 0 for the client's timer and
    #     for no answer at all.
    #   write_failed `kind` ∈ network | roster_read, ONLY when the response
    #     body carries one (C6): state 11 "not sent" vs 10f "refused".
    # An offline tap sends nothing and records nothing, `attempted` included
    # (no attempt_id is minted), so network/0 always means a request went out.
    "fa_move_connect_shown":   frozenset({"surface", "reason", "league_platform"}),
    "fa_move_consent_shown":   frozenset({"surface", "reason", "league_platform"}),
    "fa_move_write_attempted": frozenset({"surface", "has_drop", "has_bid",
                                          "consent_ticked", "attempt_id",
                                          "league_platform"}),
    "fa_move_write_failed":    frozenset({"surface", "error_code", "status",
                                          "attempt_id", "league_platform",
                                          "kind"}),
    # ── League pass upsell (D-290; addendum 2026-11-30-league-upsell-events)
    # `page` ∈ plans | who | free | after (the four test pages A–D).
    # league_upsell_viewed `source` is the PAYWALL's entry point (the closed
    # paywall_viewed `source` set above), so a purchase whose `source` is
    # upsell_* can still be traced to how the paywall opened.
    # league_upsell_chosen `choice` ∈ pro | league | close (page A sends pro
    # or league; D sends league or close). No price, currency or league id.
    "league_upsell_viewed":    frozenset({"page", "source"}),
    "league_upsell_chosen":    frozenset({"page", "choice"}),
}


# ---------------------------------------------------------------------------
# API-observability server event prop specs (api_call / api_request).
# Enforced at write time by api_observability._scrub_props — a prop key not
# listed here is STRIPPED before storage (same default-deny posture as
# CLIENT_EVENT_PROPS; the NULL-`platform` incident is why specs exist).
# Per-service safe-context props follow docs/integrations/ instrumentation
# guidance: booleans/counts/enums only, never credential values.
# ---------------------------------------------------------------------------

OBS_EVENT_PROPS: dict[str, frozenset[str]] = {
    # One outbound HTTP call. `endpoint` is a route-template CLASS (e.g.
    # "league.rosters", "graphql.propose_trade", "export.rosters") — never a
    # raw URL. `error_kind` is the service's closed error enum (EspnError /
    # MflError / FleaflickerError / SleeperWriteError .kind). `sample_n` is
    # present on sampled success rows only (rescale: Σ sample_n + errors).
    "api_call": frozenset({
        "service", "endpoint", "method", "status", "ok", "ms",
        "response_bytes", "error_class", "error_kind", "retry", "fallback",
        "sample_n",
        # per-service safe context (docs/integrations/ §instrumentation)
        "league_id", "season", "host", "auth_mode",       # espn/mfl/sleeper
        "s2_encoded", "swid_braced",                       # espn cookie SHAPE booleans
        "week", "rows", "format",                          # sleeper sweeps / DP row counts
        "input_tokens", "output_tokens", "prompt_class",   # anthropic cost visibility
        "candidate_count",                                 # anthropic prompt size class
        "batch_size", "kind",                              # expo push
    }),
    # One inbound request to our own /api/* surface. `route` is the Flask
    # url_rule PATTERN ("/api/sleeper/rosters/<league_id>") — never the raw
    # path, so no user identifiers ride in the event. `user` is the resolved
    # session user/account id when authenticated (diagnosis only — the row's
    # user_id column stays "system:api"). `error_code` is the JSON `error`
    # field of a 4xx/5xx payload (closed enums like "feature_disabled").
    "api_request": frozenset({
        "route", "method", "status", "ok", "ms", "response_bytes",
        "error_code", "error_class", "user", "sample_n",
    }),
}


def _assert_namespaces_disjoint(client: frozenset[str],
                                server: frozenset[str]) -> None:
    """Raise if any client event name collides with a server-authoritative
    name. Called at import time; also called directly by tests with synthetic
    collisions."""
    collisions = client & server
    if collisions:
        raise ValueError(
            "analytics_taxonomy: client event name(s) collide with "
            f"server-authoritative names: {sorted(collisions)!r} — rename "
            "the client event (server-fired rows are event_id=NULL and must "
            "never be client-forgeable)."
        )


# Server-authoritative = the explicit taxonomy plus everything the denorm /
# streak maps in database.py know about (belt and braces — those maps are
# where new server event wiring lands first).
_SERVER_AUTHORITATIVE: frozenset[str] = (
    SERVER_FIRED_EVENTS
    | frozenset(_EVENT_TO_USER_COL)
    | frozenset(_RANK_STREAK_EVENTS)
)

_assert_namespaces_disjoint(ALLOWED_CLIENT_EVENTS, _SERVER_AUTHORITATIVE)

# Every allowlisted client event must carry a prop registry entry (possibly
# empty) — a missing entry would silently strip every prop of a newly
# allowlisted event. Enforced at import so the two registries can't drift.
_missing_props = ALLOWED_CLIENT_EVENTS - frozenset(CLIENT_EVENT_PROPS)
if _missing_props:
    raise ValueError(
        "analytics_taxonomy: allowlisted client event(s) missing a "
        f"CLIENT_EVENT_PROPS entry: {sorted(_missing_props)!r}"
    )
