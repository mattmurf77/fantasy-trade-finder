import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ActivityIndicator,
  Linking,
  Pressable,
  ScrollView,
  StyleSheet,
  useWindowDimensions,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useQuery } from '@tanstack/react-query';

import ChalkText from '../components/chalkline/Text';
import { Button, Icon } from '../components/chalkline';
import { chalk, flare, ice, ink, radii, space } from '../theme/chalkline';
import { getBaseUrl } from '../api/client';
import { getPaywallConfig, type PaywallConfig, type PaywallProduct } from '../api/billing';
import {
  activeProFrom,
  checkIntroEligibility,
  currentIdentityUserId,
  getOfferings,
  hasProEntitlement,
  isIdentityReady,
  isPaymentPending,
  isUserCancelled,
  onIdentityChange,
  purchasePackage,
  PurchaseIdentityError,
  purchasesReady,
  restorePurchases,
  whenIdentityReady,
  type PurchasesPackage,
  type PurchasesStoreProduct,
} from '../api/purchases';
import { useEntitlements } from '../state/useEntitlements';
import { useFlag } from '../state/useFeatureFlags';
import { syncPurchasesIdentity, useSession } from '../state/useSession';
import { customerInfoApplies, purchasesIdentityTarget } from '../state/subscriptionSession';
import { isUnverifiedSession, verifyThenReturn } from '../state/usePaywallGate';
import { track } from '../api/events';
import { claimFounderWelcome, clubWindowOpen } from './FounderWelcomeScreen';
import { LeaguePassOtherLeagueLine, LeaguePassPaywallEntry } from '../components/LeaguePassRows';
import { claimFirst, claimUpsell, runUpsellStep, useLeagueUpsell } from '../state/leagueUpsell';
import { afterStepAllowed, UPSELL_SOURCE } from '../utils/leagueUpsell';
import PaywallThreePlans, { type FounderPair, type ThreePlansRow } from '../components/PaywallThreePlans';
import {
  FOUNDER_PRICE_LABEL,
  FOUNDER_TAG,
  LEAGUE_PLAN_TITLE,
  MON,
  PLAN_TITLE,
  annualSubLine,
  ctaLabel,
  disclosure,
  founderComparison,
  founderComparisonA11y,
  headlineFor,
  inviteeContext,
  newSubscribersLabel,
  offerBodyFor,
  planPeriod,
  pricePerPeriod,
  trialLine,
  type PlanPeriod,
} from '../copy/monetization';

// PAYWALL — the one purchase surface in the app (#393 M1; ux-lead
// "Monetization copy placement"; design-lead §1 FINAL). Every string is a
// `mon.*` key from copy/monetization.ts, verbatim from marketing-lead §9 with
// legal's R28.8 rules.
//
// SHIPS DARK. `monetize.paywall` is false everywhere today; the route is
// registered unconditionally (RootNav rule) and this component self-guards,
// so a stale push while the flag is off dismisses instead of selling.
//
// ONE SCREEN, VARIANTS BY HOW IT WAS OPENED (`route.params.source`):
//   gate (a locked action, with the 402's `gate` + `kind`) → mon.lock.find /
//   mon.lock.send · first_opinion / left_deck (the M2 trigger) →
//   mon.offer.headline + mon.offer.body · preview_end (the M2 end card) →
//   mon.offer.headline, no body · settings / anything else → mon.pay.headline.
// VERIFIED SESSIONS ONLY: a session the server reported unverified gets the
// VerifySheet instead, never the paywall or the trial offer (R28.9).
// D9 (M3): ONE route to it from here, `verifyFirst`, for both the backstop
// (unverified while this is up) and the button / Restore tapped by an
// unverified session: this modal closes, the sheet opens, and only on
// `verified` does the SAME paywall come back (same variant, same plan
// selected). Nothing reaches Apple's sheet first; nothing is bought for the
// user after verifying. The routing reads the session only (D15).
//
// THE WELCOME (M3, D10): a purchase (trial start or paid) made inside the
// Founding GMs window replaces this modal with FounderWelcome, once per
// user; its Back returns to the same card. After the cut-off, or once it
// has shown, the paywall just closes.
//
// INVITEES (M3, §9.6): the trigger variant shows `mon.invitee.context` as
// the eyebrow and `mon.invitee.board` under the body, only when the
// session still holds BOTH the inviter and the league name; otherwise
// neither line renders (never a broken template).
//
// LAYOUT: a scroll area (headline, body, value + bullets, free line, the
// Founding GMs block in the club window) above a BOTTOM-ANCHORED block that
// is always visible: the plan radio rows, the selected plan's price and
// trial line, its disclosure, the button, and Not now · Restore · Terms ·
// Privacy. The block is about 326 pt, so it fits a 4.7" SE (667 pt); if large
// Dynamic Type makes it taller than half the window it stops anchoring and
// joins the end of the scroll, keeping its order. Nothing is clipped.
//
// "FREE" ONLY WHEN STOREKIT CONFIRMS IT (R28.8 #1): the trial line, the trial
// disclosure and "Start 1-month trial" render only when RevenueCat confirms
// this Apple ID's free month for the selected plan. Unknown, loading or an
// error is the PAID state: the paid disclosure, "Subscribe", no "free"
// anywhere. `config.trial_eligible` is never read for copy.
//
// No countdown, days-left, trial-end date or "ends soon" anywhere (D10).
//
// LEAGUE PASS UPSELL (flags `monetize.lp_upsell_*`, on by default since
// D-292; D-290). With every flag off, or a session that fails the shared
// gate, nothing below changes: no request, no layout, no await. Page A
// shuts out none of the others (D-292).
//   B / C: at the purchase tap on a Pro plan (page A's or this layout's),
//     after the unverified check and before
//     anything else, a step page may open over this one (state/leagueUpsell
//     .runUpsellStep). Its choice comes back here: 'pro' runs THIS purchase,
//     for the plan selected, with no second tap; 'league' opens LeaguePass;
//     'close' returns to this card with nothing bought.
//   D: after a completed purchase, page D replaces this modal (or follows
//     the Founding GMs welcome, through its `then` param), unless B or C
//     showed in this visit.
//   A purchase B or C led to carries that page's `source` (upsell_who |
//     upsell_free); a Pro purchase straight from page A keeps the paywall's
//     entry point. LeaguePass opened from a page carries that page's.
//   A: while `monetize.lp_upsell_plans` is on (and, while the config loads,
//     so the control layout never flashes first), this screen renders
//     components/PaywallThreePlans with its own state and handlers; the
//     league row's button opens LeaguePass (no B or C), a Pro row's is this
//     purchase. In the club window, with a Pro row selected, page A shows
//     the same Founder price comparison as this layout (`founderPair`, one
//     value for both), as two rows; never the Founding GMs block (D-293).
//
// #188 — this is a MODAL. Modals are the documented FeedbackFAB exception, so
// there is deliberately no FeedbackFAB here.
//
// Chalkline: ice only for the one primary action and the selected plan;
// flare only for the FounderTag. No SAVE badge, no gradients, no red.

const BULLETS = ['mon.pay.b1', 'mon.pay.b2', 'mon.pay.b3', 'mon.pay.b4'] as const;
const FOUNDER_LINES = [
  'mon.pay.founder.price',
  'mon.pay.founder.new',
  'mon.pay.founder.keep',
  'mon.pay.founder.lapse',
] as const;

/** Shown only on a build without the RevenueCat key (dev / pre-11-05). */
const UNAVAILABLE_COPY =
  'Purchases aren’t available on this build yet. Try again after the next update.';

type Status = 'error' | 'pending' | 'restore_ok' | 'restore_none' | 'unavailable';

interface Plan {
  product: PaywallProduct;
  period: PlanPeriod;
  /** The StoreKit package, when offerings loaded. Null ⇒ display-only. */
  pkg: PurchasesPackage | null;
  /** StoreKit's localized price when offerings loaded, else the server's. */
  price: string;
}

/** May this session buy or restore NOW (state/subscriptionSession,
 *  customerInfoApplies)? A verified session whose own RevenueCat logIn is
 *  still landing waits for it (whenIdentityReady's 15 s), the wait
 *  `_assertIdentity` always gave; an unverified, unknown or demo session is
 *  refused at once. Re-reads the session after the wait. */
async function customerInfoAppliesNow(): Promise<boolean> {
  const target = purchasesIdentityTarget(useSession.getState());
  if (target && purchasesReady() && currentIdentityUserId() !== target) {
    try {
      await whenIdentityReady(target);
    } catch {
      /* timed out: refused below */
    }
  }
  return customerInfoApplies(useSession.getState(), currentIdentityUserId());
}

/** Re-check right before noting CustomerInfo the SDK returned for `userId`:
 *  the session (or RevenueCat's identity) may have changed while Apple's
 *  sheet was up. False skips only the optimistic note; the server refresh
 *  decides either way. */
function customerInfoStillApplies(userId: string): boolean {
  const s = useSession.getState();
  return s.user?.user_id === userId && customerInfoApplies(s, currentIdentityUserId());
}

export default function PaywallScreen({ navigation, route }: any) {
  const source: string = route?.params?.source ?? 'unknown';
  const gate: string | undefined = route?.params?.gate || undefined;
  const kind: 'find' | 'send' | undefined =
    route?.params?.kind === 'send' || route?.params?.kind === 'find' ? route.params.kind : undefined;
  const paywallOn = useFlag('monetize.paywall');
  const refreshEntitlements = useEntitlements((s) => s.refresh);
  const noteCustomerInfo = useEntitlements((s) => s.noteCustomerInfo);
  const userId = useSession((s) => s.user?.user_id ?? null);
  // The router's predicate: server-reported unverified, or a demo (demo shows
  // no purchase flow, head-eng 2026-10-29).
  const unverified = useSession((s) => isUnverifiedSession(s));
  const planParam: string | undefined = route?.params?.plan || undefined;
  // Read-only: the invite intent as the session holds it (useSession P0-3).
  const invitedBy = useSession((s) => s.invitedBy);
  const invitedLeagueName = useSession((s) => s.invitedLeagueName);
  const { height: windowHeight } = useWindowDimensions();

  const [selectedId, setSelectedId] = useState<string | null>(null);
  // Page A only (D-290): the league pass row is selected instead of a plan.
  const [leagueRowSelected, setLeagueRowSelected] = useState(false);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState<Status | null>(null);
  const [idReady, setIdReady] = useState(() => isIdentityReady(userId));
  const [blockHeight, setBlockHeight] = useState(0);
  const closeTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => () => {
    if (closeTimer.current) clearTimeout(closeTimer.current);
  }, []);

  const dismiss = useCallback(() => {
    if (navigation?.canGoBack?.()) navigation.goBack();
    else navigation?.navigate?.('Main');
  }, [navigation]);
  const closeSoon = useCallback(() => {
    if (closeTimer.current) clearTimeout(closeTimer.current);
    closeTimer.current = setTimeout(dismiss, 2500);
  }, [dismiss]);

  // Self-guard. The route stays registered while the flag is off (a flag must
  // gate the entry point, not the navigator entry), so the screen itself is
  // what refuses: pop immediately and render nothing.
  useEffect(() => {
    if (!paywallOn) dismiss();
  }, [paywallOn, dismiss]);

  // D9 — the ONE route from this screen to the VerifySheet: close this
  // modal, then (once it's gone, so the two never present at once) the
  // sheet; on `verified`, the same paywall with the same plan selected.
  // Reads the session only (D15). Once per mount: the backstop and a tap
  // can't both pop the stack.
  const leavingForVerify = useRef(false);
  const verifyFirst = useCallback(() => {
    if (leavingForVerify.current) return;
    leavingForVerify.current = true;
    const back = {
      source,
      ...(gate ? { gate } : {}),
      ...(kind ? { kind } : {}),
      ...(selectedId ? { plan: selectedId } : {}),
    };
    dismiss();
    // Not cleared on unmount: dismissing unmounts this screen, and the sheet
    // must still open once the modal is gone. openVerify is idempotent.
    setTimeout(() => void verifyThenReturn(back), 450);
  }, [source, gate, kind, selectedId, dismiss]);

  // Backstop for a direct navigate (the router already sends these to the
  // sheet): an unverified session gets the VerifySheet. Nothing
  // subscription-specific renders in between (R28.9).
  useEffect(() => {
    if (!paywallOn || !unverified) return;
    verifyFirst();
  }, [paywallOn, unverified, verifyFirst]);

  const configQuery = useQuery({
    queryKey: ['paywall-config', 'ios'],
    queryFn: () => getPaywallConfig('ios'),
    enabled: paywallOn && !unverified,
    staleTime: 5 * 60_000,
  });

  // Offerings are a SEPARATE, failure-tolerant read: `getOfferings` resolves
  // null rather than throwing when purchases are unavailable, so a missing SDK
  // degrades the screen to server prices instead of an error state.
  const offeringsQuery = useQuery({
    queryKey: ['paywall-offerings'],
    queryFn: () => getOfferings(),
    enabled: paywallOn && !unverified,
    staleTime: 5 * 60_000,
  });

  const config: PaywallConfig | undefined = configQuery.data;
  // League pass upsell (D-290): every input, decided in utils/leagueUpsell.
  const upsell = useLeagueUpsell(config);
  // D can't follow B or C in the same visit (D-292).
  const upsellShown = useRef(false);
  // One step at a time: a second tap while a step opens does nothing.
  const stepping = useRef(false);
  const closesAt = config?.club?.closes_at;
  const [expiredCutoff, setExpiredCutoff] = useState<string>();
  useEffect(() => {
    if (!closesAt) return;
    const cutoff = Date.parse(closesAt);
    if (!Number.isFinite(cutoff)) return;
    let timer: ReturnType<typeof setTimeout>;
    function checkCutoff() {
      const remaining = cutoff - Date.now();
      if (remaining <= 0) setExpiredCutoff(closesAt);
      else timer = setTimeout(checkCutoff, Math.min(remaining, 2_147_483_647));
    }
    checkCutoff();
    return () => clearTimeout(timer);
  }, [closesAt]);

  // The SERVER's flag beats this device's cached one. `{"enabled": false}` is
  // what /api/paywall/config answers while `monetize.paywall` is off, so a
  // client whose flag map is stale still leaves rather than selling.
  useEffect(() => {
    if (config && config.enabled === false) dismiss();
  }, [config, dismiss]);

  // `dismissible` (always true from S1) governs Close, Not now and the swipe.
  const dismissible = config?.dismissible !== false;
  useEffect(() => {
    navigation?.setOptions?.({ gestureEnabled: dismissible });
  }, [navigation, dismissible]);

  // Only the two launch SKUs, whose titles match App Store Connect (R28.8
  // #6): Annual (the hero) first, Monthly below.
  const plans: Plan[] = useMemo(() => {
    const packages = offeringsQuery.data?.current?.availablePackages ?? [];
    const out: Plan[] = [];
    for (const product of config?.products ?? []) {
      const period = planPeriod(product.period);
      if (!period) continue;
      const pkg = packages.find((x) => x.product?.identifier === product.product_id) ?? null;
      out.push({ product, period, pkg, price: pkg?.product?.priceString || product.display_price });
    }
    return out.sort((a, b) => (a.period === 'annual' ? 0 : 1) - (b.period === 'annual' ? 0 : 1));
  }, [config, offeringsQuery.data]);

  // StoreKit intro eligibility for the two products (D6). Until it answers,
  // and on any error, `eligibleFor` is false: the paid state.
  const storeProducts = useMemo(
    () => plans.map((p) => p.pkg?.product).filter((p): p is PurchasesStoreProduct => !!p),
    [plans],
  );
  const eligibilityQuery = useQuery({
    queryKey: ['paywall-intro-eligibility', userId, storeProducts.map((p) => p.identifier).join(',')],
    queryFn: () => checkIntroEligibility(storeProducts),
    enabled: paywallOn && !unverified && storeProducts.length > 0,
    staleTime: 60_000,
  });
  const eligibleFor = (productId: string) => eligibilityQuery.data?.[productId] === true;

  // Default selection = the plan a verify round-trip carried back (D9), else
  // Annual (the hero), else the first plan.
  useEffect(() => {
    if (selectedId || plans.length === 0) return;
    const pick = plans.find((p) => p.product.product_id === planParam)
      ?? plans.find((p) => p.period === 'annual')
      ?? plans[0];
    setSelectedId(pick.product.product_id);
  }, [plans, selectedId, planParam]);

  const selected = plans.find((p) => p.product.product_id === selectedId) ?? null;
  const eligible = !!selected && eligibleFor(selected.product.product_id);

  // R28.8 #2: "$2.09/month, billed yearly. 58% less than 12 months at $4.99."
  // from live StoreKit prices only; absent without them.
  const annualSub = useMemo(() => {
    const annual = plans.find((p) => p.period === 'annual')?.pkg?.product;
    const monthly = plans.find((p) => p.period === 'monthly')?.pkg?.product;
    return annualSubLine(annual, monthly);
  }, [plans]);

  // RevenueCat identity must be this session's user before Apple's sheet
  // (D12). While it isn't, the button shows a pending state.
  useEffect(() => {
    setIdReady(isIdentityReady(userId));
    const unsub = onIdentityChange(() => setIdReady(isIdentityReady(userId)));
    // A logIn that failed earlier gets another go, through useSession's
    // bridge: only a verified session may identify RevenueCat (demo and
    // unverified never). The bridge never throws.
    if (userId && purchasesReady() && !isIdentityReady(userId)) syncPurchasesIdentity(useSession.getState());
    return unsub;
  }, [userId]);
  const identityPending = purchasesReady() && !idReady;

  useEffect(() => {
    if (!paywallOn || unverified) return;
    // `platform` is the literal 'ios': this build's only store surface is the
    // App Store, and a literal keeps the taxonomy dimension enumerable.
    // `gate` (the 402's reason) and `kind` (find | send) ride only when the
    // paywall was opened by a locked action.
    track('paywall_viewed', {
      source,
      platform: 'ios',
      ...(gate ? { gate } : {}),
      ...(kind ? { kind } : {}),
    });
  }, [paywallOn, unverified, source, gate, kind]);

  // Page A's impression, once per paywall mount (league_upsell_viewed).
  const threePlansViewed = useRef(false);
  useEffect(() => {
    if (!paywallOn || unverified || !upsell.threePlans || threePlansViewed.current) return;
    threePlansViewed.current = true;
    track('league_upsell_viewed', { page: 'plans', source });
  }, [paywallOn, unverified, upsell.threePlans, source]);

  const onPurchase = useCallback(async () => {
    // D9: an unverified session never reaches Apple's sheet.
    if (isUnverifiedSession()) {
      verifyFirst();
      return;
    }
    if (!selected || busy || !userId || stepping.current) return;
    // D-290 B / C (page A's Pro rows too, D-292): empty with the flags off,
  // so no await is added.
    let purchaseSource = source;
    if (upsell.preOrder.length > 0) {
      stepping.current = true;
      try {
        const page = await claimFirst(userId, upsell.preOrder);
        if (page === 'who' || page === 'free') {
          upsellShown.current = true;
          // The choice comes back once the step's modal has left the screen
          // (state/leagueUpsell STEP_DISMISS_MS). A 'pro' choice shows this
          // button as busy through that wait, so it never reads as a dead tap.
          const choice = await runUpsellStep(() => navigation.navigate('LeagueUpsell', {
            page,
            source,
            leaguePrice: upsell.league.price ?? '',
            leagueFreeMonth: upsell.league.freeMonth === true,
            planPeriod: selected.period,
            planPrice: selected.price,
            planFreeMonth: eligibleFor(selected.product.product_id),
          }), (c) => { if (c === 'pro') setBusy(true); });
          if (choice === 'league') {
            navigation.navigate('LeaguePass', { source: UPSELL_SOURCE[page] });
            return;
          }
          if (choice !== 'pro') return;
          // The session may have changed while the step was up.
          if (isUnverifiedSession()) {
            setBusy(false);
            verifyFirst();
            return;
          }
          purchaseSource = UPSELL_SOURCE[page];
          // Back to the purchase below, which sets busy again in this same
          // tick (batched, no flicker); the no-package exit leaves it clear.
          setBusy(false);
        }
      } finally {
        stepping.current = false;
      }
    }
    const productId = selected.product.product_id;
    setStatus(null);
    track('paywall_purchase_initiated', { product_id: productId, source: purchaseSource });
    if (!selected.pkg) {
      // No StoreKit package behind this row — offerings never loaded (no SDK
      // key, Expo Go, or an offering without this SKU). Say so plainly.
      setStatus('unavailable');
      track('paywall_purchase_failed', { product_id: productId, user_cancelled: false });
      return;
    }
    setBusy(true);
    try {
      // A purchase returns CustomerInfo, so it runs only while this session is
      // verified AND RevenueCat is this user, even one that verified earlier
      // and has since lost it. A refusal is the identity-not-ready path.
      if (!(await customerInfoAppliesNow())) throw new PurchaseIdentityError();
      const result = await purchasePackage(selected.pkg, userId);
      if (!result) {
        setStatus('unavailable');
        track('paywall_purchase_failed', { product_id: productId, user_cancelled: false });
        return;
      }
      track('paywall_purchase_completed', { product_id: productId, source: purchaseSource });
      // Optimistic unlock so the app opens up now; the webhook + the fetch
      // below are what actually decide, and the server can still say no.
      if (customerInfoStillApplies(userId)) noteCustomerInfo(hasProEntitlement(result.customerInfo));
      await refreshEntitlements();
      // D-290 D: claimed before the welcome, so it follows it (`then`).
      const after = afterStepAllowed(upsell.base, upsell.flags, upsellShown.current, upsell.league.price)
        && (await claimUpsell(userId, 'after'))
        ? { page: 'after' as const, source, leaguePrice: upsell.league.price ?? '' }
        : null;
      // D10: the Founding GMs welcome, once per user, only inside the club
      // window. It REPLACES this modal, so its Back lands on the same card.
      if (clubWindowOpen(config?.club, Date.now()) && (await claimFounderWelcome(userId))) {
        navigation.replace('FounderWelcome', {
          period: selected.period,
          since: activeProFrom(result.customerInfo)?.since ?? new Date().toISOString(),
          ...(after ? { then: after } : {}),
        });
        return;
      }
      if (after) {
        navigation.replace('LeagueUpsell', after);
        return;
      }
      dismiss();
    } catch (err) {
      const cancelled = isUserCancelled(err);
      track('paywall_purchase_failed', { product_id: productId, user_cancelled: cancelled });
      if (isPaymentPending(err)) {
        // Ask to Buy: nothing charged yet. Say so once, then close.
        setStatus('pending');
        closeSoon();
      } else if (!cancelled) {
        // A cancel is a decision, not a failure — it gets no message.
        setStatus('error');
      }
    } finally {
      setBusy(false);
    }
  }, [selected, busy, userId, source, noteCustomerInfo, refreshEntitlements, dismiss, closeSoon, verifyFirst, config, navigation, upsell, eligibleFor]);

  const onRestore = useCallback(async () => {
    // D9: Restore waits for verification too (R28.9 3f).
    if (isUnverifiedSession()) {
      verifyFirst();
      return;
    }
    if (busy || !userId) return;
    setBusy(true);
    setStatus(null);
    try {
      // Restore reads CustomerInfo and moves this Apple ID's purchases onto
      // RevenueCat's identity, so it runs only while this session is verified
      // AND RevenueCat is this user (state/subscriptionSession). Otherwise it
      // takes the identity-not-confirmed path, the same as the catch below.
      if (!(await customerInfoAppliesNow())) {
        setStatus('error');
        return;
      }
      const info = await restorePurchases(userId);
      const restored = hasProEntitlement(info);
      track('paywall_restore', { restored });
      if (restored && customerInfoStillApplies(userId)) noteCustomerInfo(true);
      // Always re-ask the server: a restore that found nothing on THIS Apple
      // ID can still be a user whose grant lives on their account row.
      await refreshEntitlements();
      if (restored) {
        setStatus('restore_ok');
        closeSoon();
      } else {
        // The offer stays open.
        setStatus('restore_none');
      }
    } catch {
      // RevenueCat's identity couldn't be confirmed as this user.
      setStatus('error');
    } finally {
      setBusy(false);
    }
  }, [busy, userId, noteCustomerInfo, refreshEntitlements, closeSoon, verifyFirst]);

  const openLegal = useCallback((path: '/privacy' | '/terms') => {
    // The backend origin serves the web app at `/` (client.ts getBaseUrl), so
    // the legal pages live at the API base — one origin, no second constant.
    void Linking.openURL(`${getBaseUrl()}${path}`);
  }, []);

  if (!paywallOn || unverified) return null;

  const loading = configQuery.isLoading || offeringsQuery.isLoading;
  const body = offerBodyFor(source, eligible);
  // §9.6: invitees, on the trigger variant only.
  const trigger = source === 'first_opinion' || source === 'left_deck';
  const invitee = trigger ? inviteeContext(invitedBy, invitedLeagueName) : null;
  const clubOpen = clubWindowOpen(config?.club, Date.now()) && expiredCutoff !== closesAt;
  const nextPrice = clubOpen && selected
    ? founderComparison(selected.pkg?.product, selected.product.display_price, selected.product.scheduled_us_price)
    : null;
  const nextDate = nextPrice && closesAt
    ? new Date(closesAt).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' })
    : null;
  // The Founder price comparison for the selected Pro plan: one value for
  // both layouts (the old paywall's pair, page A's two rows, D-293).
  const founderPair: FounderPair | null = selected && nextPrice && nextDate
    ? {
      founderPrice: pricePerPeriod(selected.period, selected.price),
      date: nextDate,
      nextPrice: pricePerPeriod(selected.period, nextPrice),
    }
    : null;
  // Dynamic Type: past half the window, the block joins the scroll's end.
  const unanchored = blockHeight > 0 && blockHeight > windowHeight * 0.5;

  const statusSlot = status ? (
    <View style={styles.statusSlot} testID="paywall-status" accessibilityLiveRegion="polite">
      <ChalkText variant="bodySm" style={styles.statusText}>
        {status === 'error'
          ? MON['mon.pay.error']
          : status === 'pending'
            ? MON['mon.pay.pending']
            : status === 'restore_ok'
              ? MON['mon.pay.restore_ok']
              : status === 'restore_none'
                ? MON['mon.pay.restore_none']
                : UNAVAILABLE_COPY}
      </ChalkText>
      {status === 'error' ? (
        <Button
          testID="paywall-try-again"
          label={MON['mon.pay.error.retry']}
          variant="ghost"
          compact
          onPress={() => void onPurchase()}
          disabled={busy}
        />
      ) : null}
    </View>
  ) : null;

  const anchoredBlock = (
    <View
      style={[styles.anchored, unanchored && styles.anchoredInline]}
      onLayout={(e) => setBlockHeight(e.nativeEvent.layout.height)}
      testID="paywall-anchored"
    >
      {statusSlot}
      <View accessibilityRole="radiogroup" style={styles.plans}>
        {plans.map((plan) => {
          const active = plan.product.product_id === selectedId;
          const pp = pricePerPeriod(plan.period, plan.price);
          const sub = plan.period === 'annual' ? annualSub : null;
          return (
            <Pressable
              key={plan.product.product_id}
              testID={`paywall-plan-${plan.product.product_id}`}
              accessibilityRole="radio"
              accessibilityState={{ selected: active, checked: active }}
              accessibilityLabel={`${PLAN_TITLE[plan.period]}. ${pp}.${sub ? ` ${sub}` : ''}`}
              onPress={() => setSelectedId(plan.product.product_id)}
              style={({ pressed }) => [
                styles.planRow,
                active && styles.planRowActive,
                pressed && styles.pressedWell,
              ]}
            >
              <View style={styles.planLeft}>
                <ChalkText variant="title">{PLAN_TITLE[plan.period]}</ChalkText>
                {sub ? <ChalkText variant="bodySm">{sub}</ChalkText> : null}
              </View>
              {/* /year is the largest price text (R28.8 #2): data-lg, while
                  the per-month figure above is body-sm. */}
              <ChalkText variant="dataLg">{pp}</ChalkText>
            </Pressable>
          );
        })}
      </View>

      {selected ? (
        <View style={styles.summary} testID="paywall-summary">
          {/* The selected price, at 22 pt against the button's 14 pt label:
              the prominence legal's CTA rule reads (R28.8 #3). */}
          {founderPair ? (
            <View
              style={styles.pricePair}
              testID="paywall-founder-comparison"
              accessible
              accessibilityLabel={founderComparisonA11y(founderPair.founderPrice, founderPair.date, founderPair.nextPrice)}
            >
              <View>
                <ChalkText variant="bodySm">{newSubscribersLabel(founderPair.date)}</ChalkText>
                <ChalkText variant="bodySm" style={styles.scheduledPrice}>
                  {founderPair.nextPrice}
                </ChalkText>
              </View>
              <View>
                <ChalkText variant="bodySm">{FOUNDER_PRICE_LABEL}</ChalkText>
                <ChalkText variant="dataLg">{founderPair.founderPrice}</ChalkText>
              </View>
            </View>
          ) : (
            <ChalkText variant="dataLg">{pricePerPeriod(selected.period, selected.price)}</ChalkText>
          )}
          {eligible ? (
            <ChalkText variant="bodySm" style={styles.trialLine}>
              {trialLine(selected.period, selected.price)}
            </ChalkText>
          ) : null}
        </View>
      ) : null}

      {selected ? (
        <ChalkText variant="bodySm" style={styles.disclosure} testID="paywall-disclosure">
          {disclosure(selected.period, selected.price, eligible)}
        </ChalkText>
      ) : null}

      <View testID="paywall-offer-cta">
        <Button
          testID="paywall-purchase-cta"
          label={ctaLabel(eligible)}
          onPress={() => void onPurchase()}
          loading={busy || identityPending}
          disabled={!selected || busy || identityPending}
        />
      </View>

      <View style={styles.linkRow}>
        {dismissible ? (
          <>
            <Pressable
              testID="paywall-offer-not-now"
              accessibilityRole="button"
              onPress={dismiss}
              style={styles.linkHit}
            >
              <ChalkText variant="bodySm" style={styles.linkChalk}>
                {MON['mon.offer.not_now']}
              </ChalkText>
            </Pressable>
            <ChalkText variant="bodySm" style={styles.linkDot}>
              ·
            </ChalkText>
          </>
        ) : null}
        <Pressable
          testID="paywall-restore"
          accessibilityRole="button"
          onPress={() => void onRestore()}
          disabled={busy}
          style={styles.linkHit}
        >
          <ChalkText variant="bodySm" style={styles.linkChalk}>
            {MON['mon.pay.restore']}
          </ChalkText>
        </Pressable>
        <ChalkText variant="bodySm" style={styles.linkDot}>
          ·
        </ChalkText>
        <Pressable
          testID="paywall-terms-link"
          accessibilityRole="link"
          accessibilityHint="Opens in your browser"
          onPress={() => openLegal('/terms')}
          style={styles.linkHit}
        >
          <ChalkText variant="bodySm" style={styles.linkUnderline}>
            {MON['mon.pay.terms']}
          </ChalkText>
        </Pressable>
        <ChalkText variant="bodySm" style={styles.linkDot}>
          ·
        </ChalkText>
        <Pressable
          testID="paywall-privacy-link"
          accessibilityRole="link"
          accessibilityHint="Opens in your browser"
          onPress={() => openLegal('/privacy')}
          style={styles.linkHit}
        >
          <ChalkText variant="bodySm" style={styles.linkUnderline}>
            {MON['mon.pay.privacy']}
          </ChalkText>
        </Pressable>
      </View>
      {/* League pass R30 (D-281): a SEPARATE entry below the plans, never a
          plan row; self-gated on monetize.league_pass (nothing when off). */}
      <LeaguePassPaywallEntry source={source} />
    </View>
  );

  // D-290 page A: the three-plans layout, in place of everything below.
  if (upsell.threePlans || (upsell.flags.plans && configQuery.isLoading)) {
    const leaguePrice = upsell.league.price;
    const leagueId = upsell.league.productId;
    const rows: ThreePlansRow[] = plans.map((plan) => ({
      id: plan.product.product_id,
      title: PLAN_TITLE[plan.period],
      price: pricePerPeriod(plan.period, plan.price),
    }));
    if (upsell.threePlans && leagueId && leaguePrice) {
      rows.push({ id: leagueId, title: LEAGUE_PLAN_TITLE, sub: MON['mon.up.lp.sub'], price: pricePerPeriod('annual', leaguePrice) });
    }
    const leagueOn = leagueRowSelected && !!leagueId && !!leaguePrice;
    // The selected row's free month, only when StoreKit confirmed it.
    const freeLine = leagueOn
      ? (upsell.league.freeMonth === true && leaguePrice ? trialLine('annual', leaguePrice) : null)
      : (eligible && selected ? trialLine(selected.period, selected.price) : null);
    return (
      <PaywallThreePlans
        invitee={invitee}
        headline={headlineFor(source, kind)}
        body={body}
        inviteeBoard={!!invitee}
        otherLeagueLine={<LeaguePassOtherLeagueLine />}
        rows={rows}
        selectedId={leagueOn ? leagueId : selectedId}
        onSelect={(id) => {
          if (id === leagueId) {
            setLeagueRowSelected(true);
          } else {
            setLeagueRowSelected(false);
            setSelectedId(id);
          }
        }}
        founderPair={leagueOn ? null : founderPair}
        freeLine={freeLine}
        ctaLabel={leagueOn ? MON['mon.up.continue'] : ctaLabel(eligible)}
        onCta={() => {
          if (leagueOn) {
            track('league_upsell_chosen', { page: 'plans', choice: 'league' });
            navigation.navigate('LeaguePass', { source: UPSELL_SOURCE.plans });
            return;
          }
          track('league_upsell_chosen', { page: 'plans', choice: 'pro' });
          void onPurchase();
        }}
        ctaLoading={!leagueOn && (busy || identityPending)}
        ctaDisabled={leagueOn ? false : !selected || busy || identityPending}
        statusSlot={statusSlot}
        loading={loading}
        empty={!loading && plans.length === 0}
        dismissible={dismissible}
        busy={busy}
        onClose={dismiss}
        onRestore={() => void onRestore()}
        onTerms={() => openLegal('/terms')}
        onPrivacy={() => openLegal('/privacy')}
      />
    );
  }

  return (
    <SafeAreaView style={styles.root} testID="paywall-screen" edges={['top', 'bottom']}>
      <View style={styles.header}>
        {dismissible ? (
          <Pressable
            testID="paywall-close"
            accessibilityRole="button"
            accessibilityLabel={MON['mon.offer.close_a11y']}
            onPress={dismiss}
            style={({ pressed }) => [styles.closeBtn, pressed && styles.pressedWell]}
          >
            <Icon name="x" size={20} color={chalk.dim} />
          </Pressable>
        ) : null}
      </View>

      <ScrollView>
        <View style={styles.scrollPad}>
          {invitee ? (
            <ChalkText variant="label" testID="paywall-invitee-context">
              {invitee}
            </ChalkText>
          ) : null}
          <ChalkText variant="display" testID="paywall-headline">
            {headlineFor(source, kind)}
          </ChalkText>
          {body ? (
            <ChalkText variant="body" style={styles.dim}>
              {body}
            </ChalkText>
          ) : null}
          {invitee ? (
            <ChalkText variant="bodySm" testID="paywall-invitee-board">
              {MON['mon.invitee.board']}
            </ChalkText>
          ) : null}
          {/* League pass R26 (D-281): covered in another league only.
              Self-gated on monetize.league_pass (nothing when off). */}
          <LeaguePassOtherLeagueLine />

          <View style={styles.value}>
            <ChalkText variant="body">{MON['mon.pay.value']}</ChalkText>
            {BULLETS.map((key) => (
              <View key={key} style={styles.bulletRow}>
                <Icon name="check" size={16} color={chalk.dim} />
                <ChalkText variant="body" style={styles.bulletText}>
                  {MON[key]}
                </ChalkText>
              </View>
            ))}
          </View>

          <ChalkText variant="bodySm">{MON['mon.lock.free']}</ChalkText>

          {clubOpen ? (
            <View style={styles.club} testID="paywall-club">
              <View style={styles.founderTag}>
                <ChalkText variant="label" style={styles.founderTagText}>
                  {FOUNDER_TAG}
                </ChalkText>
              </View>
              <ChalkText variant="title">{MON['mon.club.join']}</ChalkText>
              {FOUNDER_LINES.map((key) => (
                <ChalkText key={key} variant="bodySm">
                  {MON[key]}
                </ChalkText>
              ))}
            </View>
          ) : null}

          {loading ? (
            <View style={styles.loading}>
              <ActivityIndicator color={chalk.dim} />
            </View>
          ) : null}
          {!loading && plans.length === 0 ? (
            <ChalkText variant="bodySm" style={styles.emptyNote}>
              Plans aren’t available right now. Please try again later.
            </ChalkText>
          ) : null}
        </View>
        {unanchored ? anchoredBlock : null}
      </ScrollView>

      {unanchored ? null : anchoredBlock}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: ink.ink0 },
  header: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    paddingHorizontal: space.sm,
    minHeight: 44,
  },
  closeBtn: {
    width: 44,
    height: 44,
    borderRadius: radii.sm,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressedWell: { backgroundColor: ink.ink3 },
  scrollPad: { paddingHorizontal: space.lg, paddingBottom: space.lg, gap: space.md },
  dim: { color: chalk.dim },
  value: { gap: space.sm },
  bulletRow: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  bulletText: { flex: 1 },
  club: { gap: space.sm, marginTop: space.sm },
  // FounderTag (design-lead): flare label, 1px flare border, r-xs, no fill.
  founderTag: {
    alignSelf: 'flex-start',
    borderWidth: 1,
    borderColor: flare.base,
    borderRadius: radii.xs,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  founderTagText: { color: flare.base },
  loading: { paddingVertical: space.lg, alignItems: 'center' },
  emptyNote: { textAlign: 'center', paddingVertical: space.lg },
  // The anchored block: ink-1, a 1px line top hairline, padded space.md.
  anchored: {
    backgroundColor: ink.ink1,
    borderTopWidth: 1,
    borderTopColor: ink.line,
    padding: space.md,
    gap: space.sm,
  },
  anchoredInline: { marginTop: space.md },
  statusSlot: { gap: space.xs },
  statusText: { color: chalk.base },
  plans: { gap: space.sm },
  planRow: {
    minHeight: 44,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.sm,
    borderWidth: 1,
    borderColor: ink.lineStrong,
    borderRadius: radii.md,
    paddingHorizontal: space.md,
    paddingVertical: space.sm,
  },
  // Selection is a border change, never a lift or a shadow.
  planRowActive: { borderColor: ice.base },
  planLeft: { flex: 1, gap: 2 },
  summary: { flexDirection: 'row', alignItems: 'baseline', flexWrap: 'wrap', gap: space.sm },
  pricePair: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'flex-end', gap: space.md },
  scheduledPrice: { color: chalk.dim, textDecorationLine: 'line-through' },
  trialLine: { color: chalk.base },
  disclosure: { color: chalk.dim },
  linkRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    justifyContent: 'center',
  },
  linkHit: { minHeight: 44, justifyContent: 'center', paddingHorizontal: space.xs },
  linkChalk: { color: chalk.base },
  linkUnderline: { color: chalk.base, textDecorationLine: 'underline' },
  linkDot: { color: chalk.faint },
});
