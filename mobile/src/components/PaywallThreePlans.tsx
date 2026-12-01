import React from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import ChalkText from './chalkline/Text';
import { Button, Icon } from './chalkline';
import { chalk, ice, ink, radii, space } from '../theme/chalkline';
import { FOUNDER_PRICE_LABEL, MON, founderComparisonA11y, newSubscribersLabel } from '../copy/monetization';

// PAGE A of the league pass upsell (flag `monetize.lp_upsell_plans`, on by
// default since D-292; D-290): the paywall as ONE centred group, scrolling when taller than
// the window, with the league pass as a third plan row. PaywallScreen owns
// every state, query and handler and renders this in place of its own
// layout only while page A is on; with the flag off this file is never
// rendered. Presentational: props in, nothing read, nothing fetched.
//
// Shown: the source's lines (invitee eyebrow, headline, trigger body,
// invitee board line, the R26 other-league line), `mon.pay.value`, four
// bullets (`mon.up.b1`, `mon.pay.b2`, `mon.pay.b3`, `mon.up.b4`), the plan
// radio rows (Pro Annual, Pro Monthly, Fleeced League Pass with "Your whole
// league"), the Founder price comparison as two label/value rows (D-293; the
// caller passes it only in the club window, for a selected Pro plan with a
// scheduled price) and under them, only with them, `mon.pay.founder.keep`
// (D-293 round 2), the free-month line for the selected row (the caller
// passes it only when StoreKit confirmed it), one button, the four links.
//
// NOT shown, by D-290 (the owner's approved page): `mon.lock.free`, the
// Founding GMs block (D-293 keeps it off: no tag, no `mon.club.join`, no
// `mon.pay.founder.price` / `.new` / `.lapse`), the annual per-month sub line,
// the repeated price, the `disclosure()` billing sentence, and
// the league pass link (the third row replaces it). The plan row for the
// pass is an exception to league pass PRD R30 for this page; the row
// only opens the league pass page, where a league is picked before any price
// or Subscribe. tests/check-league-upsell.js section 7 pins all of this.

export interface ThreePlansRow {
  id: string;
  title: string;
  /** "<price>/year" | "<price>/month": StoreKit's price, else the config's. */
  price: string;
  /** Second line under the title (the league row's "Your whole league"). */
  sub?: string | null;
}

/** The Founder price comparison for the selected Pro plan (D-293). Built
 *  once by PaywallScreen for both layouts. */
export interface FounderPair {
  /** The selected plan's price per period, e.g. "$24.99/year". */
  founderPrice: string;
  /** The config's `closes_at`, formatted once by PaywallScreen. */
  date: string;
  /** The scheduled price per period, e.g. "$34.99/year". */
  nextPrice: string;
}

export interface PaywallThreePlansProps {
  invitee: string | null;
  headline: string;
  body: string | null;
  inviteeBoard: boolean;
  /** The R26 other-league line (a self-gated component). */
  otherLeagueLine?: React.ReactNode;
  rows: ThreePlansRow[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  /** The Founder price comparison, or null (no rows, no gap). */
  founderPair?: FounderPair | null;
  /** The selected row's free-month line, or null (the paid state). */
  freeLine: string | null;
  ctaLabel: string;
  onCta: () => void;
  ctaLoading: boolean;
  ctaDisabled: boolean;
  statusSlot?: React.ReactNode;
  loading: boolean;
  empty: boolean;
  dismissible: boolean;
  busy: boolean;
  onClose: () => void;
  onRestore: () => void;
  onTerms: () => void;
  onPrivacy: () => void;
}

const BULLETS = [MON['mon.up.b1'], MON['mon.pay.b2'], MON['mon.pay.b3'], MON['mon.up.b4']] as const;

export default function PaywallThreePlans(p: PaywallThreePlansProps) {
  return (
    <SafeAreaView style={styles.root} testID="paywall-screen" edges={['top', 'bottom']}>
      <View style={styles.header}>
        {p.dismissible ? (
          <Pressable
            testID="paywall-close"
            accessibilityRole="button"
            accessibilityLabel={MON['mon.offer.close_a11y']}
            onPress={p.onClose}
            style={({ pressed }) => [styles.closeBtn, pressed && styles.pressedWell]}
          >
            <Icon name="x" size={20} color={chalk.dim} />
          </Pressable>
        ) : null}
      </View>

      <ScrollView contentContainerStyle={styles.group} testID="paywall-three-plans">
        {p.invitee ? (
          <ChalkText variant="label" testID="paywall-invitee-context">
            {p.invitee}
          </ChalkText>
        ) : null}
        <ChalkText variant="display" testID="paywall-headline">
          {p.headline}
        </ChalkText>
        {p.body ? (
          <ChalkText variant="body" style={styles.dim}>
            {p.body}
          </ChalkText>
        ) : null}
        {p.inviteeBoard ? (
          <ChalkText variant="bodySm" testID="paywall-invitee-board">
            {MON['mon.invitee.board']}
          </ChalkText>
        ) : null}
        {p.otherLeagueLine}

        <View style={styles.value}>
          <ChalkText variant="body">{MON['mon.pay.value']}</ChalkText>
          {BULLETS.map((text) => (
            <View key={text} style={styles.bulletRow}>
              <Icon name="check" size={16} color={chalk.dim} />
              <ChalkText variant="body" style={styles.bulletText}>
                {text}
              </ChalkText>
            </View>
          ))}
        </View>

        {p.statusSlot}
        {p.loading ? (
          <View style={styles.loading}>
            <ActivityIndicator color={chalk.dim} />
          </View>
        ) : null}
        {!p.loading && p.empty ? (
          <ChalkText variant="bodySm" style={styles.emptyNote}>
            Plans aren’t available right now. Please try again later.
          </ChalkText>
        ) : null}

        {p.rows.length > 0 ? (
          <View accessibilityRole="radiogroup" style={styles.plans}>
            {p.rows.map((row) => {
              const active = row.id === p.selectedId;
              return (
                <Pressable
                  key={row.id}
                  testID={`paywall-plan-${row.id}`}
                  accessibilityRole="radio"
                  accessibilityState={{ selected: active, checked: active }}
                  accessibilityLabel={`${row.title}.${row.sub ? ` ${row.sub}.` : ''} ${row.price}.`}
                  onPress={() => p.onSelect(row.id)}
                  style={({ pressed }) => [styles.planRow, active && styles.planRowActive, pressed && styles.pressedWell]}
                >
                  <View style={styles.planLeft}>
                    <ChalkText variant="title">{row.title}</ChalkText>
                    {row.sub ? <ChalkText variant="bodySm">{row.sub}</ChalkText> : null}
                  </View>
                  {/* The billed price is the largest price text (data-lg). */}
                  <ChalkText variant="dataLg" style={styles.price}>{row.price}</ChalkText>
                </Pressable>
              );
            })}
          </View>
        ) : null}

        {p.founderPair ? (
          <View
            testID="paywall-founder-comparison"
            accessible
            accessibilityLabel={founderComparisonA11y(p.founderPair.founderPrice, p.founderPair.date, p.founderPair.nextPrice)}
          >
            <View style={styles.kvRow}>
              <ChalkText variant="bodySm" style={styles.kvLabel}>{FOUNDER_PRICE_LABEL}</ChalkText>
              <ChalkText variant="body" style={styles.kvValue}>{p.founderPair.founderPrice}</ChalkText>
            </View>
            <View style={styles.kvRow}>
              <ChalkText variant="bodySm" style={styles.kvLabel}>{newSubscribersLabel(p.founderPair.date)}</ChalkText>
              <ChalkText variant="bodySm" style={[styles.kvValue, styles.scheduledPrice]}>{p.founderPair.nextPrice}</ChalkText>
            </View>
          </View>
        ) : null}
        {/* The keep line (D-293 round 2), only with the rows, read after them. */}
        {p.founderPair ? (
          <ChalkText variant="bodySm" testID="paywall-three-plans-founder-keep">
            {MON['mon.pay.founder.keep']}
          </ChalkText>
        ) : null}

        {p.freeLine ? (
          <ChalkText variant="bodySm" style={styles.freeLine} testID="paywall-three-plans-free-line">
            {p.freeLine}
          </ChalkText>
        ) : null}

        <View testID="paywall-offer-cta">
          <Button
            testID="paywall-purchase-cta"
            label={p.ctaLabel}
            onPress={p.onCta}
            loading={p.ctaLoading}
            disabled={p.ctaDisabled}
          />
        </View>

        <View style={styles.linkRow}>
          {p.dismissible ? (
            <>
              <Pressable testID="paywall-offer-not-now" accessibilityRole="button" onPress={p.onClose} style={styles.linkHit}>
                <ChalkText variant="bodySm" style={styles.linkChalk}>{MON['mon.offer.not_now']}</ChalkText>
              </Pressable>
              <ChalkText variant="bodySm" style={styles.linkDot}>·</ChalkText>
            </>
          ) : null}
          <Pressable testID="paywall-restore" accessibilityRole="button" onPress={p.onRestore} disabled={p.busy} style={styles.linkHit}>
            <ChalkText variant="bodySm" style={styles.linkChalk}>{MON['mon.pay.restore']}</ChalkText>
          </Pressable>
          <ChalkText variant="bodySm" style={styles.linkDot}>·</ChalkText>
          <Pressable
            testID="paywall-terms-link"
            accessibilityRole="link"
            accessibilityHint="Opens in your browser"
            onPress={p.onTerms}
            style={styles.linkHit}
          >
            <ChalkText variant="bodySm" style={styles.linkUnderline}>{MON['mon.pay.terms']}</ChalkText>
          </Pressable>
          <ChalkText variant="bodySm" style={styles.linkDot}>·</ChalkText>
          <Pressable
            testID="paywall-privacy-link"
            accessibilityRole="link"
            accessibilityHint="Opens in your browser"
            onPress={p.onPrivacy}
            style={styles.linkHit}
          >
            <ChalkText variant="bodySm" style={styles.linkUnderline}>{MON['mon.pay.privacy']}</ChalkText>
          </Pressable>
        </View>
      </ScrollView>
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
  closeBtn: { width: 44, height: 44, borderRadius: radii.sm, alignItems: 'center', justifyContent: 'center' },
  pressedWell: { backgroundColor: ink.ink3 },
  // One centred group (the owner's "Remove the unused space on page A").
  group: {
    flexGrow: 1,
    justifyContent: 'center',
    paddingHorizontal: space.lg,
    paddingBottom: space.lg,
    gap: space.md,
  },
  dim: { color: chalk.dim },
  value: { gap: space.sm },
  bulletRow: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  bulletText: { flex: 1 },
  loading: { paddingVertical: space.lg, alignItems: 'center' },
  emptyNote: { textAlign: 'center', paddingVertical: space.lg },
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
  planLeft: { flex: 1, minWidth: 0, gap: 2 },
  price: { flexShrink: 0, textAlign: 'right' },
  // The label/value row of pages C and D (LeagueUpsellScreen kvRow).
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
  // The old paywall's scheduled price (PaywallScreen scheduledPrice).
  scheduledPrice: { color: chalk.dim, textDecorationLine: 'line-through' },
  freeLine: { color: chalk.base },
  linkRow: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'center' },
  linkHit: { minHeight: 44, justifyContent: 'center', paddingHorizontal: space.xs },
  linkChalk: { color: chalk.base },
  linkUnderline: { color: chalk.base, textDecorationLine: 'underline' },
  linkDot: { color: chalk.faint },
});
