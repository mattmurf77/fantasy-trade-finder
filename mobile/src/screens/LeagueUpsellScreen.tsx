import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  AccessibilityInfo,
  findNodeHandle,
  Pressable,
  ScrollView,
  StyleSheet,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import ChalkText from '../components/chalkline/Text';
import { Button, Icon } from '../components/chalkline';
import { chalk, ice, ink, radii, space } from '../theme/chalkline';
import { track } from '../api/events';
import { useFlag } from '../state/useFeatureFlags';
import { useSession } from '../state/useSession';
import { subscriptionSessionState } from '../state/subscriptionSession';
import { chooseUpsell, upsellStepGone, upsellStepMounted, type UpsellChoice } from '../state/leagueUpsell';
import { UPSELL_FLAG, UPSELL_SOURCE } from '../utils/leagueUpsell';
import { MON, PLAN_TITLE, pricePerPeriod, trialLine, type PlanPeriod } from '../copy/monetization';

// LEAGUE PASS UPSELL STEPS — pages B ("Who's it for?"), C (the league free
// month) and D (after the purchase). Flags `monetize.lp_upsell_who | _free |
// _after`, on by default since D-292 (D-290; docs/plans/monetization/
// league-pass-upsell/).
//
// A root-stack MODAL like Paywall and LeaguePass (#188: no FeedbackFAB),
// registered unconditionally; it SELF-GUARDS on its page's flag,
// `monetize.paywall`, `monetize.league_pass` and a VERIFIED session (never
// unverified, demo or unknown), and page C on a StoreKit-confirmed free month
// (`leagueFreeMonth === true`): anything else closes it.
//
// NOTHING IS BOUGHT HERE. B and C record the user's choice and close; the
// paywall, which opened them (state/leagueUpsell.runUpsellStep), receives the
// choice once this screen is gone and runs its own purchase ('pro') or opens
// LeaguePass ('league'). D replaces itself with LeaguePass. No purchase or
// restore import exists in this file (tests/check-league-upsell.js).
//
// Every price arrives in the params from the paywall, which took it from
// StoreKit or the server's config; none is written here. "Free" renders only
// behind a `=== true` StoreKit confirmation for the row it describes.
//
// One centred group (the owner's "Remove the unused space"), scrolling when
// taller than the window. Copy: `mon.up.*` (the owner's wording, D-290).

export type UpsellStepPage = 'who' | 'free' | 'after';

export interface LeagueUpsellParams {
  page: UpsellStepPage;
  /** The paywall's entry point (league_upsell_viewed `source`). */
  source: string;
  /** The league product's yearly price (StoreKit's, else the config's). */
  leaguePrice: string;
  /** StoreKit confirmed the league product's free month for this Apple ID. */
  leagueFreeMonth?: boolean;
  /** The Pro plan selected on the paywall (B, C). */
  planPeriod?: PlanPeriod;
  planPrice?: string;
  /** StoreKit confirmed the selected Pro plan's free month (B). */
  planFreeMonth?: boolean;
}

type Who = 'me' | 'league';

export interface LeagueUpsellViewProps {
  page: UpsellStepPage;
  leaguePrice: string;
  leagueFreeMonth: boolean;
  planPeriod: PlanPeriod;
  planPrice: string;
  planFreeMonth: boolean;
  who: Who;
  onWho: (w: Who) => void;
  onContinue: () => void;
  onLeague: () => void;
  onPro: () => void;
  onClose: () => void;
  titleRef?: React.RefObject<View | null>;
}

/** The page itself: props in, nothing read. (The container below reads the
 *  route, flags and session.) */
export function LeagueUpsellView(p: LeagueUpsellViewProps) {
  const leagueYear = pricePerPeriod('annual', p.leaguePrice);
  let title: React.ReactNode;
  let body: React.ReactNode;
  if (p.page === 'who') {
    const mePrice = pricePerPeriod(p.planPeriod, p.planPrice);
    // The free-month line for the SELECTED row, only when StoreKit confirmed it.
    const freeLine = p.who === 'me'
      ? (p.planFreeMonth === true ? trialLine(p.planPeriod, p.planPrice) : null)
      : (p.leagueFreeMonth === true ? trialLine('annual', p.leaguePrice) : null);
    title = <ChalkText variant="display" testID="league-upsell.title">{MON['mon.up.who.title']}</ChalkText>;
    body = (
      <>
        <View accessibilityRole="radiogroup" style={styles.rows}>
          {([
            ['me', MON['mon.up.who.me'], mePrice],
            ['league', MON['mon.up.who.league'], leagueYear],
          ] as const).map(([key, label, price]) => {
            const active = p.who === key;
            return (
              <Pressable
                key={key}
                testID={`league-upsell.who.${key}`}
                accessibilityRole="radio"
                accessibilityState={{ selected: active, checked: active }}
                accessibilityLabel={`${label}. ${price}.`}
                onPress={() => p.onWho(key)}
                style={({ pressed }) => [styles.planRow, active && styles.planRowActive, pressed && styles.pressed]}
              >
                <ChalkText variant="title" style={styles.planLeft}>{label}</ChalkText>
                <ChalkText variant="dataLg" style={styles.price}>{price}</ChalkText>
              </Pressable>
            );
          })}
        </View>
        {freeLine ? (
          <ChalkText variant="bodySm" style={styles.freeLine} testID="league-upsell.free-line">{freeLine}</ChalkText>
        ) : null}
        <Button testID="league-upsell.continue" label={MON['mon.up.continue']} onPress={p.onContinue} />
      </>
    );
  } else {
    const isFree = p.page === 'free';
    title = isFree ? (
      <View style={styles.titleTiers}>
        <ChalkText variant="display" testID="league-upsell.title">{MON['mon.up.free.title']}</ChalkText>
        <ChalkText variant="heading">{MON['mon.up.free.sub']}</ChalkText>
      </View>
    ) : (
      <ChalkText variant="display" testID="league-upsell.title">{MON['mon.up.after.title']}</ChalkText>
    );
    const priceLabel = isFree ? MON['mon.up.row.after_free'] : MON['mon.up.row.price'];
    const see = (
      <Button
        testID="league-upsell.see-league-pass"
        label={MON['mon.up.see_lp']}
        variant={isFree ? 'secondary' : 'primary'}
        onPress={p.onLeague}
      />
    );
    body = (
      <>
        <ChalkText variant="body" style={styles.dim}>{MON['mon.up.why']}</ChalkText>
        <View>
          <View style={styles.kvRow} accessible accessibilityLabel={`${MON['mon.up.row.pro']}, ${MON['mon.up.row.included']}`}>
            <ChalkText variant="bodySm" style={styles.kvLabel}>{MON['mon.up.row.pro']}</ChalkText>
            <ChalkText variant="body" style={styles.kvValue}>{MON['mon.up.row.included']}</ChalkText>
          </View>
          <View style={styles.kvRow} accessible accessibilityLabel={`${priceLabel}, ${leagueYear}`} testID="league-upsell.price-row">
            <ChalkText variant="bodySm" style={styles.kvLabel}>{priceLabel}</ChalkText>
            <ChalkText variant="dataLg" style={styles.price}>{leagueYear}</ChalkText>
          </View>
        </View>
        {isFree ? (
          <View style={styles.buttons}>
            {see}
            <Button
              testID="league-upsell.continue-pro"
              label={MON['mon.up.continue_with'].replace('{plan}', () => PLAN_TITLE[p.planPeriod])}
              onPress={p.onPro}
            />
          </View>
        ) : (
          <View style={styles.buttons}>
            {see}
            <Button testID="league-upsell.back" label={MON['mon.club.back']} variant="secondary" onPress={p.onClose} />
          </View>
        )}
      </>
    );
  }

  return (
    <SafeAreaView style={styles.root} testID="league-upsell-screen" edges={['top', 'bottom']}>
      <View style={styles.header}>
        <Pressable
          testID="league-upsell.close"
          accessibilityRole="button"
          accessibilityLabel={MON['mon.offer.close_a11y']}
          onPress={p.onClose}
          style={({ pressed }) => [styles.closeBtn, pressed && styles.pressed]}
        >
          <Icon name="x" size={20} color={chalk.dim} />
        </Pressable>
      </View>
      <ScrollView contentContainerStyle={styles.scroll}>
        <View ref={p.titleRef} accessible accessibilityRole="header">
          {title}
        </View>
        {body}
      </ScrollView>
    </SafeAreaView>
  );
}

export default function LeagueUpsellScreen({ navigation, route }: any) {
  const params: Partial<LeagueUpsellParams> = route?.params ?? {};
  const page: UpsellStepPage = params.page === 'free' || params.page === 'after' ? params.page : 'who';
  const source = params.source ?? 'unknown';
  const pageOn = useFlag(UPSELL_FLAG[page]);
  const paywallOn = useFlag('monetize.paywall');
  const leaguePassOn = useFlag('monetize.league_pass');
  const verified = useSession((s) => subscriptionSessionState(s) === 'verified');
  const leaguePrice = params.leaguePrice ?? '';
  // C only behind StoreKit's confirmation of the league free month.
  const freeOk = page !== 'free' || params.leagueFreeMonth === true;
  const proOk = page === 'after' || (!!params.planPeriod && !!params.planPrice);
  const allowed = pageOn && paywallOn && leaguePassOn && verified && !!leaguePrice && freeOk && proOk;

  const [who, setWho] = useState<Who>('me');
  const chose = useRef(false);
  const titleRef = useRef<View>(null);

  const dismiss = useCallback(() => {
    if (navigation?.canGoBack?.()) navigation.goBack();
    else navigation?.navigate?.('Main');
  }, [navigation]);

  // Self-guard: anything off closes the page (B / C hand 'close' back).
  useEffect(() => {
    if (!allowed) dismiss();
  }, [allowed, dismiss]);

  // The hand-off (B, C): mounted now; the choice goes back once this is gone.
  useEffect(() => {
    if (page === 'after') return undefined;
    upsellStepMounted();
    return () => upsellStepGone();
  }, [page]);

  useEffect(() => {
    if (!allowed) return undefined;
    track('league_upsell_viewed', { page, source });
    const t = setTimeout(() => {
      const node = titleRef.current ? findNodeHandle(titleRef.current) : null;
      if (node != null) AccessibilityInfo.setAccessibilityFocus(node);
    }, 150);
    return () => {
      clearTimeout(t);
      // A swipe-down or any close without a button is a close.
      if (!chose.current) track('league_upsell_chosen', { page, choice: 'close' });
    };
    // Once per appearance.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const finish = useCallback((choice: UpsellChoice) => {
    chose.current = true;
    track('league_upsell_chosen', { page, choice });
    if (page === 'after') {
      if (choice === 'league') navigation.replace('LeaguePass', { source: UPSELL_SOURCE.after });
      else dismiss();
      return;
    }
    chooseUpsell(choice);
    dismiss();
  }, [page, navigation, dismiss]);

  if (!allowed) return null;

  return (
    <LeagueUpsellView
      page={page}
      leaguePrice={leaguePrice}
      leagueFreeMonth={params.leagueFreeMonth === true}
      planPeriod={params.planPeriod ?? 'annual'}
      planPrice={params.planPrice ?? ''}
      planFreeMonth={params.planFreeMonth === true}
      who={who}
      onWho={setWho}
      onContinue={() => finish(who === 'me' ? 'pro' : 'league')}
      onLeague={() => finish('league')}
      onPro={() => finish('pro')}
      onClose={() => finish('close')}
      titleRef={titleRef}
    />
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
  closeBtn: { width: 44, height: 44, borderRadius: radii.sm, alignItems: 'center', justifyContent: 'center' },
  pressed: { backgroundColor: ink.ink3 },
  scroll: {
    flexGrow: 1,
    justifyContent: 'center',
    paddingHorizontal: space.lg,
    paddingBottom: space.xl,
    gap: space.md,
  },
  titleTiers: { gap: space.xs },
  dim: { color: chalk.dim },
  rows: { gap: space.sm },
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
  // Selection is a border change, as on the paywall.
  planRowActive: { borderColor: ice.base },
  planLeft: { flex: 1, minWidth: 0 },
  price: { flexShrink: 0, textAlign: 'right' },
  freeLine: { color: chalk.base },
  kvRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.sm,
    minHeight: 44,
    paddingVertical: space.sm,
    borderTopWidth: 1,
    borderTopColor: ink.line,
  },
  kvLabel: { flex: 1, minWidth: 0 },
  kvValue: { flexShrink: 0, textAlign: 'right' },
  buttons: { gap: space.sm },
});
