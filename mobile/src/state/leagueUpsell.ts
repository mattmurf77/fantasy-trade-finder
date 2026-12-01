import AsyncStorage from '@react-native-async-storage/async-storage';
import { useQuery } from '@tanstack/react-query';

import type { PaywallConfig } from '../api/billing';
import { checkIntroEligibility, getLeagueOffering } from '../api/purchases';
import { useEntitlements } from './useEntitlements';
import { useFlag } from './useFeatureFlags';
import { useSession } from './useSession';
import { subscriptionSessionState } from './subscriptionSession';
import {
  leagueRow,
  prePurchaseOrder,
  threePlansOn,
  upsellBaseOpen,
  upsellShownKey,
  type UpsellFlags,
  type UpsellPage,
} from '../utils/leagueUpsell';

// League pass upsell pages: the paywall's state for them (flags
// `monetize.lp_upsell_*`, on by default since D-292, each its page's off
// switch; D-290). Decisions are the pure
// utils/leagueUpsell.ts; this file only gathers their inputs, makes the two
// StoreKit reads, remembers the once-per-user claims and runs the hand-off
// between the paywall and a step page.
//
// NO REQUEST WITH THE FLAGS OFF. The two queries (the league offering, then
// StoreKit's free-month eligibility for the league product) are enabled only
// when the shared gate is open AND one of the four flags is on. With every
// flag off the paywall renders and buys exactly as before: the pre-purchase
// order is empty, so `onPurchase` takes no extra await
// (tests/check-league-upsell.js, section 5).

export type UpsellChoice = 'pro' | 'league' | 'close';

export interface LeagueUpsellState {
  /** The shared gate (utils/leagueUpsell.upsellBaseOpen). */
  base: boolean;
  flags: UpsellFlags;
  /** Page A replaces the paywall's layout. */
  threePlans: boolean;
  /** The pre-purchase pages to try at the tap, in order (empty ⇒ none). */
  preOrder: Array<'free' | 'who'>;
  /** The league product: id, its price (StoreKit's, else the config's), and
   *  the free month (StoreKit confirmed it for this Apple ID, `=== true`). */
  league: { productId: string | null; price: string | null; freeMonth: boolean };
}

export function useLeagueUpsell(config: PaywallConfig | undefined): LeagueUpsellState {
  const flags: UpsellFlags = {
    plans: useFlag('monetize.lp_upsell_plans'),
    who: useFlag('monetize.lp_upsell_who'),
    free: useFlag('monetize.lp_upsell_free'),
    after: useFlag('monetize.lp_upsell_after'),
  };
  const paywallOn = useFlag('monetize.paywall');
  const leaguePassOn = useFlag('monetize.league_pass');
  const session = useSession(subscriptionSessionState);
  const userId = useSession((s) => s.user?.user_id ?? null);
  const leagues = useSession((s) => s.leagues);
  const loaded = useEntitlements((s) => s.loaded);
  const sources = useEntitlements((s) => s.sources);
  const passes = useEntitlements((s) => s.leaguePasses);

  const lp = config?.league_pass ?? null;
  const product = lp?.products?.[0] ?? null;
  const anyFlag = flags.plans || flags.who || flags.free || flags.after;
  const base = anyFlag && upsellBaseOpen({
    paywallOn,
    leaguePassOn,
    session,
    configEnabled: config?.enabled,
    hasLeaguePassBlock: !!lp,
    entitlementsLoaded: loaded,
    sources,
    passes,
    leagueIds: (leagues ?? []).map((l) => l.league_id),
    nowMs: Date.now(),
  });

  const offeringQuery = useQuery({
    queryKey: ['league-upsell-offering', lp?.offering ?? null],
    queryFn: () => getLeagueOffering(lp?.offering ?? ''),
    enabled: base && !!lp,
    staleTime: 5 * 60_000,
  });
  const pkg = offeringQuery.data?.availablePackages?.find((x) => x.product?.identifier === product?.product_id) ?? null;
  const sp = pkg?.product ?? null;
  const eligibilityQuery = useQuery({
    queryKey: ['league-upsell-eligibility', userId, sp?.identifier ?? null],
    queryFn: () => checkIntroEligibility(sp ? [sp] : []),
    enabled: base && !!sp,
    staleTime: 60_000,
  });
  const confirmed = sp ? eligibilityQuery.data?.[sp.identifier] === true : false;
  const row = leagueRow({
    storePrice: sp?.priceString ?? null,
    configPrice: product?.display_price ?? lp?.renews_at_price ?? null,
    freeMonthConfirmed: confirmed,
  });

  return {
    base,
    flags,
    threePlans: threePlansOn(base, flags),
    preOrder: prePurchaseOrder(base, flags, row.freeMonth, row.price),
    league: { productId: product?.product_id ?? null, price: row.price, freeMonth: row.freeMonth },
  };
}

/** Claim this user's one showing of `page`. True exactly once per user
 *  (remembered BEFORE it shows, claimFounderWelcome's rule); false when it
 *  already showed or when storage can't say (a broken read never shows a
 *  page twice). */
export async function claimUpsell(userId: string, page: UpsellPage): Promise<boolean> {
  if (!userId) return false;
  const key = upsellShownKey(userId, page);
  try {
    if ((await AsyncStorage.getItem(key)) === '1') return false;
    await AsyncStorage.setItem(key, '1');
    return true;
  } catch {
    return false;
  }
}

/** The first page in `order` this user may still see, claimed; else null. */
export async function claimFirst(userId: string, order: readonly UpsellPage[]): Promise<UpsellPage | null> {
  for (const page of order) {
    if (await claimUpsell(userId, page)) return page;
  }
  return null;
}

// ── The hand-off between the paywall and a step page (B, C) ────────────────
// The paywall's `onPurchase` awaits `runUpsellStep`, which opens the step and
// resolves with the user's choice once the step's modal has LEFT THE SCREEN,
// so Apple's sheet (or LeaguePass) never opens under a closing modal.
//
// The step's React unmount is NOT that moment. `goBack()` is a POP that
// removes the route from the navigator state at once
// (@react-navigation/routers/src/StackRouter.tsx 'GO_BACK' → 'POP');
// NativeStackView renders only `state.routes`
// (@react-navigation/native-stack/src/views/NativeStackView.native.tsx, the
// `state.routes.concat(state.preloadedRoutes).map` in NativeStackView), so
// the screen unmounts on that commit; react-native-screens then drops the
// child (ios/RNSScreenStack.mm `unmountChildComponentView`) and animates
// the native view out afterwards (`dismissViewControllerAnimated:` in
// `setModalViewControllers`). So the unmount comes at the START of the
// dismissal, and the choice is handed over STEP_DISMISS_MS later: the app's
// convention for opening something after a modal closes
// (PaywallScreen.verifyFirst and LeaguePassScreen's VerifySheet hand-off,
// both 450 ms). `onChoice` hears the choice at the unmount, before the wait,
// so the paywall can show its button busy through it.
//
// A step that never mounts resolves 'close' after STEP_MOUNT_MS, so the
// paywall is never left waiting. Nothing is bought here or on the step: the
// paywall runs its own purchase for 'pro'.

/** The wait between the step's unmount and handing its choice over. */
export const STEP_DISMISS_MS = 450;
const STEP_MOUNT_MS = 2000;
let _pending: {
  resolve: (c: UpsellChoice) => void;
  choice: UpsellChoice;
  mounted: boolean;
  onChoice?: (c: UpsellChoice) => void;
} | null = null;

export function runUpsellStep(open: () => void, onChoice?: (c: UpsellChoice) => void): Promise<UpsellChoice> {
  if (_pending) _pending.resolve('close');
  return new Promise<UpsellChoice>((resolve) => {
    const entry = { resolve, choice: 'close' as UpsellChoice, mounted: false, onChoice };
    _pending = entry;
    open();
    setTimeout(() => {
      if (_pending === entry && !entry.mounted) {
        _pending = null;
        resolve('close');
      }
    }, STEP_MOUNT_MS);
  });
}

/** The step page mounted. */
export function upsellStepMounted(): void {
  if (_pending) _pending.mounted = true;
}

/** The user's choice on the step page (before it closes). */
export function chooseUpsell(choice: UpsellChoice): void {
  if (_pending) _pending.choice = choice;
}

/** The step page unmounted (the start of its dismissal): tell the paywall
 *  the choice now, and hand it over once the modal has left the screen. */
export function upsellStepGone(): void {
  const p = _pending;
  _pending = null;
  if (!p) return;
  try {
    p.onChoice?.(p.choice);
  } catch {
    /* a listener error never strands the hand-off */
  }
  setTimeout(() => p.resolve(p.choice), STEP_DISMISS_MS);
}
