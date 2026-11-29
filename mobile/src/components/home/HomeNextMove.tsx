import React, { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { useQuery } from '@tanstack/react-query';
import { Icon, Text } from '../chalkline';
import { chalk, fonts, ink, radii, space, type } from '../../theme/chalkline';
import { getLeagueProjectionBatch } from '../../api/leagueProjections';
import { NO_LEAGUE_ID, useSession } from '../../state/useSession';
import { useFlag } from '../../state/useFeatureFlags';
import { NEXT_MOVE_EMPTY_FLAG, NEXT_MOVE_FLAG, nextMoveEmptyView, nextMoveView, type NextMoveView } from '../../utils/homeNextMove';
import type { LiveRoster } from '../../utils/playoffTargets';
import { StatRow } from '../StatRow';
import { RowAction } from './StatusRow';

// Home's next move (flag `league.next_move`; docs/plans/home-next-move/
// scope.md, D-278): ONE player and ONE action under the playoff card, from
// the server's `next_move` block. Everything shown is decided in
// utils/homeNextMove; this file only renders. NO new request: the block
// rides the one cached forecast read the card uses (same key, fetcher and
// staleTime as HomePlayoffBanner), and the live rosters are HomeHub's shared
// ['league-rosters', leagueId] query, passed in. Nothing to show ⇒ nothing
// rendered (no placeholder, no error). HomeHub owns the tap (event, "‹ Home"
// arm, navigation).
//
// D-289: the line is the move only. An info button beside it (the playoff
// card's toggle: same icon, size, hit area and props) opens one label / value
// row inside the card saying what the move changes ("Projected pick
// 1.02 → 1.01"). The button is nested in the row's Pressable, so a touch on
// it is the button's alone and never runs "Find trades". VoiceOver reads the
// row as one button whose label carries the move and the reason, so the
// reason never depends on the toggle.
//
// With `league.next_move_empty` (D-279, docs/plans/next-move-empty/
// scope.md) the same row also shows when there is no move: the label and one
// line from utils/homeNextMove `nextMoveEmptyView`, no button, not tappable,
// no event. That flag off ⇒ exactly the build 199 row.

interface Props {
  rosters: LiveRoster[] | null | undefined;
  /** The viewer's own live roster (`findMyRoster(...)?.players`). */
  liveIds: string[] | null | undefined;
  onPress: (view: NextMoveView) => void;
}

export default function HomeNextMove({ rosters, liveIds, onPress }: Props) {
  const leagueId = useSession(s => s.league?.league_id);
  const userId = useSession(s => s.user?.user_id);
  const hasToken = useSession(s => s.hasToken);
  const switching = useSession(s => s.switching);
  const platform = useSession(s => s.leagues.find(l => l.league_id === leagueId)?.platform ?? 'sleeper');
  const enabled = useFlag('league.projections');
  const flagOn = useFlag(NEXT_MOVE_FLAG);
  const available = flagOn && enabled && hasToken && !switching && !!userId && !!leagueId
    && leagueId !== NO_LEAGUE_ID && platform === 'sleeper';
  const query = useQuery({ queryKey: ['league-projection-batch', userId, leagueId],
    queryFn: () => getLeagueProjectionBatch(leagueId!), enabled: available, staleTime: 60_000 });
  const emptyOn = useFlag(NEXT_MOVE_EMPTY_FLAG);
  const [open, setOpen] = useState(false);
  const view = available ? nextMoveView(query.data, flagOn, rosters, liveIds) : null;
  if (!view) {
    const empty = available ? nextMoveEmptyView(query.data, flagOn, emptyOn, rosters, liveIds) : null;
    if (!empty) return null;
    return <View testID="home.next-move" accessible accessibilityLabel={empty.accessibilityLabel} style={styles.card}>
      <View style={styles.row}>
        <View style={styles.text}>
          <Text scale="dense" style={type.label}>{empty.label}</Text>
          <Text testID="home.next-move.none" style={styles.line}>{empty.line}</Text>
        </View>
      </View>
    </View>;
  }
  return <Pressable testID="home.next-move" accessibilityRole="button" accessibilityLabel={view.accessibilityLabel}
    onPress={() => onPress(view)} style={({ pressed }) => [styles.card, pressed ? styles.pressed : null]}>
    <View style={[styles.row, styles.moveRow]}>
      <View style={styles.text}>
        <Text scale="dense" style={type.label}>{view.label}</Text>
        <View style={styles.lineRow} testID="home.next-move.line.row">
          <Text testID="home.next-move.line" style={[styles.line, styles.moveText]}>{view.line}</Text>
          <Pressable testID="home.next-move.explain" accessibilityRole="button" aria-expanded={open}
            accessibilityLabel={view.infoLabel} hitSlop={INFO_SLOP}
            onPress={() => setOpen(value => !value)} style={styles.info}>
            <Icon name="info" size={16} color={chalk.base} />
          </Pressable>
        </View>
      </View>
      <View style={styles.actionColumn} testID="home.next-move.action.column">
        <Text scale="dense" style={type.label} testID="home.next-move.action.spacer" aria-hidden
          accessibilityElementsHidden importantForAccessibility="no-hide-descendants">{' '}</Text>
        <View style={styles.action}>
          <RowAction label={view.actionLabel} />
        </View>
      </View>
    </View>
    {open ? <View testID="home.next-move.explanation" style={styles.explanation}>
      <StatRow testID="home.next-move.why" label={view.why.label} value={view.why.value} />
    </View> : null}
  </Pressable>;
}

// The playoff card's info toggle (HomePlayoffBanner `INFO_SLOP`, `styles.info`):
// 32 × 40 plus this slop is a 44pt target.
const INFO_SLOP = { top: 2, bottom: 2, left: 6, right: 6 };

// The playoff card's construction (ink-1, hairline, radius md), directly
// under it. The whole card is the target (44pt minimum); ice only on the
// RowAction, as on the card's "View ›".
const styles = StyleSheet.create({
  card: {
    marginBottom: space.sm,
    backgroundColor: ink.ink1,
    borderWidth: 1,
    borderColor: ink.line,
    borderRadius: radii.md,
    overflow: 'hidden',
  },
  row: {
    minHeight: 44,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.sm,
    paddingHorizontal: space.md,
    paddingVertical: space.xs,
  },
  // The move row is top-aligned and "Find trades ›" sits in a column that
  // mirrors the text (a label-height spacer, then the move line's height,
  // 40pt or more when a long move wraps), so it stays level with the move
  // and the info button, as the playoff card's "View ›" does.
  moveRow: { alignItems: 'flex-start' },
  actionColumn: { flexShrink: 0, alignSelf: 'stretch', gap: 2 },
  action: { flexGrow: 1, minHeight: 40, justifyContent: 'center' },
  pressed: { backgroundColor: ink.ink3 },
  text: { flex: 1, minWidth: 0, gap: 2 },
  line: { fontFamily: fonts.uiSemi, fontSize: 14, lineHeight: 20, color: chalk.base },
  // The move wraps (never truncates) and the info button stays beside it.
  lineRow: { flexDirection: 'row', alignItems: 'center', columnGap: space.sm, minHeight: 40 },
  moveText: { flexShrink: 1, minWidth: 0 },
  info: { width: 32, height: 40, flexShrink: 0, alignItems: 'center', justifyContent: 'center' },
  // The reason row spans the card under the move, as the playoff card's
  // explanation does.
  explanation: { paddingHorizontal: space.md, paddingBottom: space.xs },
});
