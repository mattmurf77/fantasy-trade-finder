// League pass upsell pages: the client's pure decisions (flags
// `monetize.lp_upsell_plans | _who | _free | _after`, all on by default since
// D-292; each flag is its page's off switch. D-290, D-292,
// docs/plans/monetization/league-pass-upsell/scope.md).
//
// ZERO RUNTIME IMPORTS, on purpose: tests/check-league-upsell.js transpiles
// and executes this module under plain node. Everything here is a function
// of its arguments; no flag, store, clock, storage or SDK is read.
//
// The four pages:
//   plans (A) — the paywall with the pass as a third plan row;
//   who   (B) — "Who's it for?", after the purchase tap;
//   free  (C) — the league free month, after the purchase tap, ONLY when
//               StoreKit confirmed it for this Apple ID;
//   after (D) — after an individual Pro purchase completed.
//
// PRECEDENCE (D-292: each page shows where it was drawn; A shuts out none):
//   A on → the paywall is page A (its league row goes straight to the
//     league pass page, no B or C).
//   At the tap on a Pro plan (A or the old paywall): C when due, else B when
//     due, else nothing.
//   D after an individual Pro purchase, only when no step page (B or C)
//     showed in this paywall visit: the same question is not asked twice
//     within seconds.
// "Due" includes once per user (the claim, state/leagueUpsell.ts).

export type UpsellPage = 'plans' | 'who' | 'free' | 'after';

/** The flag behind each page. */
export const UPSELL_FLAG: Record<UpsellPage, string> = {
  plans: 'monetize.lp_upsell_plans',
  who: 'monetize.lp_upsell_who',
  free: 'monetize.lp_upsell_free',
  after: 'monetize.lp_upsell_after',
};

/** The `source` a purchase carries when an upsell page led to it
 *  (paywall_purchase_* events; LeaguePass's `source` param). */
export const UPSELL_SOURCE: Record<UpsellPage, string> = {
  plans: 'upsell_plans',
  who: 'upsell_who',
  free: 'upsell_free',
  after: 'upsell_after',
};

export type UpsellFlags = Record<UpsellPage, boolean>;

/** One entry of `/api/me/entitlements` `league_passes`, as far as it matters here. */
export interface UpsellPassLike {
  league_id: string;
  role: string;
  covered_until: string | null;
}

function liveMs(iso: string | null | undefined): number {
  if (!iso) return NaN;
  const t = Date.parse(iso);
  return Number.isFinite(t) ? t : NaN;
}

/** Every league the user is in already has a live pass covering them (so
 *  any pick on the league pass page would be refused `already_covered`).
 *  False for no leagues: that case is handled on its own. */
export function allLeaguesCovered(
  leagueIds: readonly string[],
  passes: readonly UpsellPassLike[] | null | undefined,
  nowMs: number,
): boolean {
  if (leagueIds.length === 0) return false;
  return leagueIds.every((id) => (passes ?? []).some((p) => p && p.league_id === id && liveMs(p.covered_until) > nowMs));
}

/** Holds the league product: a league_pass_iap source (bound or unbound), or
 *  a live pass as its buyer. */
export function holdsLeaguePass(
  sources: readonly string[] | null | undefined,
  passes: readonly UpsellPassLike[] | null | undefined,
  nowMs: number,
): boolean {
  if ((sources ?? []).includes('league_pass_iap')) return true;
  return (passes ?? []).some((p) => p && p.role === 'buyer' && liveMs(p.covered_until) > nowMs);
}

export interface UpsellBaseInput {
  paywallOn: boolean;
  leaguePassOn: boolean;
  /** state/subscriptionSession.subscriptionSessionState */
  session: string;
  /** /api/paywall/config `enabled` (undefined while loading). */
  configEnabled: boolean | undefined;
  /** The config carries the `league_pass` block. */
  hasLeaguePassBlock: boolean;
  entitlementsLoaded: boolean;
  sources: readonly string[] | null | undefined;
  passes: readonly UpsellPassLike[] | null | undefined;
  leagueIds: readonly string[];
  nowMs: number;
}

/** The gate every page shares. Anything unknown is closed. */
export function upsellBaseOpen(i: UpsellBaseInput): boolean {
  if (!i.paywallOn || !i.leaguePassOn) return false;
  if (i.session !== 'verified') return false;
  if (i.configEnabled !== true || !i.hasLeaguePassBlock) return false;
  if (!i.entitlementsLoaded) return false;
  if (holdsLeaguePass(i.sources, i.passes, i.nowMs)) return false;
  if (i.leagueIds.length === 0) return false;
  if (allLeaguesCovered(i.leagueIds, i.passes, i.nowMs)) return false;
  return true;
}

/** Page A replaces the paywall's layout. */
export function threePlansOn(base: boolean, flags: UpsellFlags): boolean {
  return base && flags.plans === true;
}

/** The pre-purchase pages to try, in order, before the claim (C first, only
 *  when StoreKit confirmed the league free month, strictly `=== true`; then
 *  B). Page A does not change this (D-292). Empty when nothing applies, or
 *  when there is no league price to show: then no page is claimed and the
 *  tap goes straight to the purchase (a page opened without a price would
 *  close itself and swallow the tap and the once-per-user claim). */
export function prePurchaseOrder(
  base: boolean,
  flags: UpsellFlags,
  leagueFreeMonthConfirmed: boolean | null | undefined,
  leaguePrice: string | null | undefined,
): Array<'free' | 'who'> {
  if (!base || !leaguePrice) return [];
  const out: Array<'free' | 'who'> = [];
  if (flags.free === true && leagueFreeMonthConfirmed === true) out.push('free');
  if (flags.who === true) out.push('who');
  return out;
}

/** Page D may be claimed after a Pro purchase: its flag, no step page (B or
 *  C) in this visit, and a price to show. Page A does not change this
 *  (D-292). */
export function afterStepAllowed(
  base: boolean,
  flags: UpsellFlags,
  shownThisVisit: boolean,
  leaguePrice: string | null | undefined,
): boolean {
  return base && flags.after === true && !shownThisVisit && !!leaguePrice;
}

/** The once-per-user AsyncStorage key. Carries the user id, so the account
 *  reset keeps it (state/accountReset.ts, D-280): sign-out and sign-in again
 *  does not show a page twice. */
export function upsellShownKey(userId: string, page: UpsellPage): string {
  return `ftf_lp_upsell_${page}_shown_${userId}`;
}

/** The league product's row: StoreKit's price when a package loaded, else the
 *  config's display price; the free month only when StoreKit confirmed it
 *  (strictly `=== true`) AND a package exists. */
export function leagueRow(i: {
  storePrice: string | null | undefined;
  configPrice: string | null | undefined;
  freeMonthConfirmed: boolean | null | undefined;
}): { price: string | null; freeMonth: boolean } {
  if (i.storePrice) return { price: i.storePrice, freeMonth: i.freeMonthConfirmed === true };
  return { price: i.configPrice || null, freeMonth: false };
}
