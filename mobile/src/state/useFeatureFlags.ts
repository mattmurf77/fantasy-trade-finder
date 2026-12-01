import { create } from 'zustand';
import AsyncStorage from '@react-native-async-storage/async-storage';
import {
  loadFeatureFlags,
  flagProvenance,
  fetchedAppMinVersion,
  fetchedAppStoreLive,
} from '../api/flags';
import { track } from '../api/events';
import type { FlagMap } from '../shared/types';

// AsyncStorage key for the last successfully-fetched feature flag map.
// Hydrating from this on boot keeps gated features visible during a
// cold-start network wait and preserves them through a transient backend
// outage — addresses review fix #10 / silent-bugs.md bug #4 (the bare
// `{}` fallback silently hid every gated feature on net error).
const FF_KEY = 'feature_flags_v1';

interface FlagState {
  flags: FlagMap;
  loaded: boolean;
  /** B8 minimum-version gate: `app_min_version` (0 = off) from the last
   *  RESOLVED flag fetch. Starts 0, is set only on a successful revalidate,
   *  and is never persisted or hydrated from cache, so a boot whose fetch
   *  fails or times out never gates (fails open). A failed refetch leaves the
   *  last resolved value in place. App.tsx feeds it to shouldBlockForUpdate. */
  appMinVersion: number;
  /** B8 Update target: served `app_store_live` (1 App Store, 0 TestFlight,
   *  -1 unset → the gate's compiled UTC fallback). Same rule as
   *  appMinVersion: set only by a resolved revalidate, never persisted. */
  appStoreLive: number;
  /** Local-only AsyncStorage hydrate. Awaited by the boot gate so flag-
   *  gated UI settles to cached values before the first screen renders.
   *  Never touches the network — safe inside the splash-gating set. */
  loadCachedFlags: () => Promise<void>;
  /** Network revalidate. Fetches the live flag map and persists it. Run
   *  detached (fire-and-forget) after boot — must NOT gate the splash. */
  revalidateFlags: () => Promise<void>;
  /** Throttled foreground revalidate (analytics-platform §4.6b): refetches
   *  config at most once per 30 min on foreground resume. This is the
   *  mechanism the analytics kill-switch + experiment-pause client bounds
   *  ride on (FR-19/FR-38). Cold start always fetches via revalidateFlags. */
  maybeRevalidateFlags: () => Promise<void>;
}

// Last successful flag fetch (module scope; cold start re-fetches at boot so
// this need not survive a relaunch). Gates the §4.6b foreground refetch.
let _lastFlagFetchTs = 0;
const FLAG_REFETCH_THROTTLE_MS = 30 * 60_000;

// Launched features fail OPEN (feedback #115 recurrence, 2026-07-17): a
// first-ever boot has no cached map, and if the network revalidate fails or
// races the first screen, `{}` hid every gated surface — the operator's
// build 44 showed no ESPN linking anywhere despite the flag being live.
// These baked defaults make launched features visible from first paint;
// the server fetch remains authoritative BOTH ways (a server `false` still
// kill-switches on the next successful revalidate, since cached/network
// maps override these keys). Only add flags here once they are launched —
// dark features must stay absent so they default hidden.
const LAUNCHED_FLAG_DEFAULTS: FlagMap = {
  'espn.link': true,
  'auth.accounts': true,
  // #232 follow-on — rankings import ships ON (the flag is a kill switch,
  // not a dark launch), so the chooser entry is visible from first paint;
  // a server `false` still hides it on the next successful revalidate.
  'ranks.import': true,
  // #293/#294 — draft-pick value counted in every subset and position
  // filter. Graduated to ON at ship (operator: "293/294 ship live"), so it
  // must be visible from first paint; the flag stays a kill switch, and a
  // server `false` still turns it off on the next successful revalidate.
  'league.picks_always_counted': true,
  // ── #300, LIT (both true, operator direction 2026-08-12) ───────────────
  // `league.pos_candidates` = the median divider + Buyer/Seller band labels
  // on the ranked list; `league.player_trade_handoff` = the drill-in's
  // direction swap and its Offer/Target row actions.
  //
  // These MUST carry the same value as `config/features.json`, and that is
  // the whole reason they are listed rather than absent: `revalidateFlags`
  // does a whole-map `set({ flags })`, so a key that exists in only one of
  // the two places disagrees with itself across the first two paints — a
  // feature that paints for one frame and then vanishes, or the reverse.
  // Flipping either one is a one-word edit HERE **and** in
  // `config/features.json`; changing only one is the bug. Pinned by
  // `mobile/tests/check-league-candidates-300.js` §1, which compares the
  // two files rather than asserting a literal.
  'league.pos_candidates': true,
  'league.player_trade_handoff': true,
  // ── Premium rank sets (Connected Rankings addendum §2, [D-058]) ────────
  // DELIBERATELY `false`, and deliberately LISTED rather than absent.
  //
  // `false` because these gate a surface that reaches a paid third-party
  // site: `espn.link`-style fail-open is forbidden here (scope block §2).
  // Listed because the compiled default must state the answer rather than
  // rely on a missing key reading falsy — an operator flipping one of these
  // edits `config/features.json` AND this line, and a reviewer can see both
  // sides agree. (`revalidateFlags` replaces the whole map, so an absent
  // server key still resolves falsy; false → undefined is not a paint flip.)
  //
  // Graduation is an operator action after testing lane 2a on their own
  // Dynasty Nerds account. Flags off ⇒ the premium rows vanish from the
  // import sheet; the CSV-upload and paste rows are NOT gated by these.
  'ranks.source.dynasty_nerds': false,
  'ranks.source.dlf': false,
  // ── v1.16.11 canvas-era pair (QA A-D1; both LAUNCHED true, operator
  // cadence — see config/features.json) ──────────────────────────────────
  // `nav.trades_landing`: the launch tab is Trades for everyone. TabNav
  // reads it imperatively ONCE at mount, so this baked default is the whole
  // of what a fresh install's first boot (no cached map) and a stale-cache
  // first paint see — absent here, the first-ever cold launch would open on
  // Rank despite the ruling. A server `false` still kill-switches on the
  // next successful revalidate.
  'nav.trades_landing': true,
  // `nav.home_tab`: the Home tab is first in the bar and is the launch tab
  // for returning users (docs/plans/home-tab/plan.md). Read imperatively
  // ONCE at mount by TabNav, same as the line above and for the same reason:
  // absent here, a fresh install's first boot would see no Home tab. A
  // server `false` kill-switches on the next launch after a revalidate.
  'nav.home_tab': true,
  // `nav.home_hub`: the Home tab renders the tile hub (status rows, Buy /
  // Sell position tiles, task tiles; docs/plans/home-engagement/scope.md).
  // HomeScreen reads it imperatively ONCE per mount, so absent here a fresh
  // install's first Home would be the old four rows until a revalidate.
  // A server `false` kill-switches on the next Home mount.
  'nav.home_hub': true,
  // `nav.home_position_roster`: the Home position tile's body opens your
  // roster at that position in League rankings (D-269). Same value as
  // config/features.json; a server `false` removes the body tap.
  'nav.home_position_roster': true,
  // `nav.home_return` + `nav.continuity` (D-275, docs/plans/nav-continuity/
  // scope.md): the Home tiles' "‹ Home" control, and the navigation
  // continuity fixes. Same values as config/features.json; a server `false`
  // restores today's navigation at the next revalidate.
  'nav.home_return': true,
  'nav.continuity': true,
  // `nav.home_return_unified` (D-276, docs/plans/home-return-unify/
  // scope.md): with `nav.home_return`, the position tile body arms the same
  // "‹ Home" bar and League rankings drops D-269's header control. Same
  // value as config/features.json; a server `false` restores D-269's
  // header control at the next revalidate.
  'nav.home_return_unified': true,
  // `league.next_move` (D-278, docs/plans/home-next-move/scope.md): Home's
  // one-player next move under the playoff card. Same value as
  // config/features.json. The row also needs the server's `next_move`
  // block, which a server with the flag off never sends; a server `false`
  // hides the row at the next revalidate.
  'league.next_move': true,
  // `league.next_move_empty` (D-279, docs/plans/next-move-empty/scope.md):
  // with `league.next_move`, the row also shows one line when the server's
  // block has no move. Same value as config/features.json; a server `false`
  // hides the no-move line at the next revalidate.
  'league.next_move_empty': true,
  // `usage_trends.enabled`: Usage Trends (docs/plans/usage-trends/scope.md),
  // shipped ON (operator, 2026-10-10). Absent here, a fresh install's first
  // Home would lack the Usage Rates tile until a revalidate. A server
  // `false` hides the tile and Free Agents link at the next revalidate, and
  // the route 404s at once.
  'usage_trends.enabled': true,
  // `calc.canvas_results`: found ideas browse inside the merged canvas.
  // 2026-08-31 operator ruling 1 (D-171): OFF — the landing is the builder
  // only and results moved to the pushed deck (`calc.results_push` below).
  // Baked FALSE so a fresh install / stale cache never paints one browse
  // session before the fetched map lands; the code stays for the server-
  // side restore pair (results_push false + this true).
  'calc.canvas_results': false,
  // `calc.results_push`: Find a Trade on the merged landing pushes the
  // full-screen classic results deck (2026-08-31 rulings 1-5, D-171 —
  // launched LIT by explicit operator call). Absent here a first boot
  // would run the search in place for one session (with canvas_results
  // false that is the retired deck-below-canvas layout) and then flip —
  // the #115 paint-flip this list exists to prevent. A server `false`
  // still kill-switches on the next successful revalidate.
  'calc.results_push': true,
  // ── The launched onboarding (Product's pre-launch review B2, 2026-10-27) ──
  // These decide the FIRST screen a fresh install paints. Absent here, a
  // first-ever boot (no cached map) and an offline first open painted the
  // old Apple-first sign-in and settings, and stayed there until a
  // revalidate. Each carries config/features.json's value (pinned by
  // mobile/tests/check-onboarding-flag-defaults.js, which compares the two
  // files); a server `false` still kill-switches on the next revalidate.
  'onboarding.v2': true,
  'onboarding.landing': true,
  'mfl.link': true,
  'account.settings_hub': true,
  // ── The league pass upsell pages (D-292, the owner's 2026-12-01 ruling:
  // the pages are the baseline, not tests). Absent here, a first-ever or
  // offline boot would paint the old paywall and then flip to page A. Each
  // carries config/features.json's value (pinned by
  // mobile/tests/check-league-upsell.js 2c, which compares the two files);
  // a server `false` still switches its page off on the next revalidate.
  'monetize.lp_upsell_plans': true,
  'monetize.lp_upsell_who': true,
  'monetize.lp_upsell_free': true,
  'monetize.lp_upsell_after': true,
  // NOT baked, on purpose (release-lead #502 QA P1-1): the landing's
  // platform-chip flag. While the server holds it off (the entry-purge
  // window) a baked `true` would paint chips whose entry sheet dead-ends
  // (the entry route 404s). It's baked in the PR that turns the proof-based
  // ESPN/MFL sign-in on, in both files. The ESPN sign-in flag likewise waits
  // for ask 15. The guard holds both out until then.
};

export const useFeatureFlags = create<FlagState>((set, get) => ({
  flags: { ...LAUNCHED_FLAG_DEFAULTS },
  loaded: false,
  appMinVersion: 0,
  appStoreLive: -1,
  loadCachedFlags: async () => {
    // Optimistically hydrate from AsyncStorage before the network fetch
    // so users get cached flags during a cold-start wait. First-ever
    // launch (no stored entry) falls back to the launched defaults.
    // Merge under the cache: a genuinely-cached `false` (server kill
    // switch seen on a prior boot) must win over the baked default.
    try {
      const cachedRaw = await AsyncStorage.getItem(FF_KEY);
      if (cachedRaw) {
        const parsed = JSON.parse(cachedRaw);
        if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
          set({ flags: { ...LAUNCHED_FLAG_DEFAULTS, ...(parsed as FlagMap) } });
        }
      }
    } catch {
      /* non-fatal — hydrate is opportunistic */
    }
  },
  revalidateFlags: async () => {
    // Network fetch. On success, replace the in-memory map AND persist so
    // the next boot has a fresh cache. On failure, `loadFeatureFlags`
    // returns `{}` today — but we don't want that to clobber the hydrated
    // cache, so we detect the failure here and keep the cached flags.
    try {
      const flags = await loadFeatureFlags({ throwOnError: true });
      _lastFlagFetchTs = Date.now();
      // One set: the update gate (App.tsx) mounts with the fetched flags
      // already in place, so its `update_gate_shown` track() reads the
      // fetched `analytics.client_events`, not the baked defaults.
      set({
        flags,
        loaded: true,
        appMinVersion: fetchedAppMinVersion(),
        appStoreLive: fetchedAppStoreLive(),
      });
      try {
        await AsyncStorage.setItem(FF_KEY, JSON.stringify(flags));
      } catch {
        /* non-fatal — cache write is opportunistic */
      }
    } catch {
      // Network fetch failed — keep whatever we hydrated (or `{}` on first
      // launch). Mark loaded=true so gated components stop waiting.
      set({ loaded: true });
    }
  },
  maybeRevalidateFlags: async () => {
    if (Date.now() - _lastFlagFetchTs < FLAG_REFETCH_THROTTLE_MS) return;
    await get().revalidateFlags();
  },
}));

// ── P0-7 F1 · experiment_exposed ───────────────────────────────────────
// EXPOSURE, not assignment. backend/experiments.py uses assignment as a
// proxy and reports the dilution; for a first-session test the gap is
// large AND arm-correlated, so an assignment-based read is biased, not
// merely noisy.
//
// Fired at most ONCE PER FLAG KEY PER SESSION, and always DEFERRED —
// `useFlag` runs during render, and calling track() there would queue an
// AsyncStorage write from a render body. setTimeout(0) moves it to the
// next tick, after the commit.
const _exposed = new Set<string>();
function noteFlagConsumed(key: string): void {
  if (_exposed.has(key)) return;
  const p = flagProvenance()[key];
  if (!p) return;                 // not an overlaid key — no experiment, no exposure
  _exposed.add(key);              // claim BEFORE the deferral: two consumers in
                                  // one render must not queue two events
  setTimeout(() => {
    track('experiment_exposed', {
      experiment: p.experiment,
      variant: p.variant,
      key,
      // `unit` is registered in the taxonomy but not emitted: the client
      // cannot derive account-vs-device (the flag endpoint returns the
      // merged maps without unit_type). Adding it is a server change.
    });
  }, 0);
}

/** Convenience hook: `useFlag("swipe.community_compare")` returns bool. */
export function useFlag(key: string): boolean {
  noteFlagConsumed(key);                       // no-op unless key is overlaid
  return useFeatureFlags((s) => !!s.flags[key]);
}

// ── Onboarding redesign flag semantics (docs/plans/onboarding-conversion/plan.md) ──
// Every onboarding.* feature is live iff the master kill-switch
// `onboarding.v2` AND the feature's own flag are both true. All callers
// must go through these helpers — never read an onboarding.* key directly,
// or the master switch stops being a kill switch.

/** Hook form: `useOnboardingFeature("onboarding.trades_first")`. */
export function useOnboardingFeature(key: string): boolean {
  noteFlagConsumed('onboarding.v2');
  noteFlagConsumed(key);
  return useFeatureFlags((s) => !!s.flags['onboarding.v2'] && !!s.flags[key]);
}

/** Non-hook form for imperative code paths (nav handlers, api modules). */
export function onboardingEnabled(key: string): boolean {
  noteFlagConsumed('onboarding.v2');
  noteFlagConsumed(key);
  const flags = useFeatureFlags.getState().flags;
  return !!flags['onboarding.v2'] && !!flags[key];
}
