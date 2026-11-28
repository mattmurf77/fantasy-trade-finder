// Home's next move — the row's pure decisions (flag `league.next_move`;
// scope docs/plans/home-next-move/scope.md, D-278).
//
// THE SERVER DECIDES. Which direction, which player, buy or sell, and every
// figure arrive in the forecast read's `next_move` block; nothing here ranks,
// classifies or computes. This module only decides whether to honour the
// block (flag, version, shape), makes the ONE check the server cannot make —
// the live roster, as the lists make it (utils/maxPfMoves `listedRows`,
// utils/playoffTargets `liveSeller`): the player still on that roster — words
// the line (the move only) and the info row (what it changes, D-289) with the
// lists' formatters, and runs the tap through the list row's own
// "Find trades" hand-off (same pins, same event, same destination).
// No React, no I/O; tests/check-home-next-move.js transpiles and executes it.
import type { MaxPfMoveRow, NextMove, PlayoffTargetRow, ProjectionView } from '../api/leagueProjections';
import { NEXT_MOVE_COPY as C, NEXT_MOVE_NONE_COPY as N, type NextMoveNoneCopyId } from './homeNextMoveCopy';
import { DIRECTION_COPY as D } from './directionPagesCopy';
import { fill, formatPct, handOffToFinder as sellHandOff } from './maxPfMoves';
import { handOffToFinder as buyHandOff, liveSeller, type LiveRoster } from './playoffTargets';
import { playoffOddsText } from './playoffOdds';

export const NEXT_MOVE_FLAG = 'league.next_move';
/** The no-move line (D-279, docs/plans/next-move-empty/scope.md). */
export const NEXT_MOVE_EMPTY_FLAG = 'league.next_move_empty';
export const NEXT_MOVE_VERSION = 1;
/** `home_tile_tapped.tile` for the row (taxonomy: backend/analytics_taxonomy.py). */
export const NEXT_MOVE_TILE = 'next_move' as const;
/** The screen the hand-off's `finder_target_pinned` is logged under. */
export const SCREEN = 'Home';

export interface NextMoveView {
  action: 'buy' | 'sell';
  label: string;
  line: string;
  actionLabel: string;
  /** The info button's spoken label. */
  infoLabel: string;
  /** Why this move: one label / value row behind the info button. */
  why: NextMoveWhy;
  accessibilityLabel: string;
  move: NextMove;
  /** Buy: the live owner of the player's team (the canvas partner). Sell: null. */
  opponentId: string | null;
}

const isStr = (v: unknown): v is string => typeof v === 'string' && v.length > 0;
const isProb = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) && v >= 0 && v <= 1;

/** A version-1 `ready` block in the shape this build knows, or null. */
export function honouredBlock(data: ProjectionView | undefined, flagOn: boolean): NextMove | null {
  const b = data?.next_move;
  if (!flagOn || !b || typeof b !== 'object' || b.version !== NEXT_MOVE_VERSION || b.state !== 'ready') return null;
  if (b.action !== 'buy' && b.action !== 'sell') return null;
  const p = b.player;
  if (!p || !isStr(p.player_id) || !isStr(p.name) || !isStr(p.short_name) || !isStr(p.position)) return null;
  if (!b.playoff_probability || !isProb(b.playoff_probability.now) || !isProb(b.playoff_probability.after)) return null;
  if (b.action === 'buy' && (!b.seller || typeof b.seller.roster_id !== 'number' || !isStr(b.seller.name))) return null;
  return b;
}

/** Max PF moves' per-player roster check (utils/maxPfMoves `listedRows`
 *  drops a row whose player left the live roster): the live roster is loaded
 *  and the suggested player is still on it. Other adds and drops do not
 *  matter (the buy check is the same rule: player still on that team). */
export function sellRosterHolds(move: NextMove, liveIds: string[] | null | undefined): boolean {
  if (!liveIds || !move.player) return false;
  return liveIds.includes(move.player.player_id);
}

/** Playoff targets' check (utils/playoffTargets `liveSeller`): the player is
 *  still on that team's live roster, and the team has a live owner to trade
 *  with (the list row has no Find trades button without one). */
export function buyOpponent(move: NextMove, rosters: LiveRoster[] | null | undefined): string | null {
  if (!rosters || !move.player || !move.seller) return null;
  const row = { player_id: move.player.player_id, seller: { roster_id: move.seller.roster_id } } as PlayoffTargetRow;
  return liveSeller(row, rosters)?.owner_id || null;
}

const proofOf = (move: NextMove) => move.playoff_proof ?? null;
const playoff = (p: number, move: NextMove) => playoffOddsText(p, proofOf(move), 1);

/** The one line: the move only ("Sell R. Sato (WR)", "Buy D. Ortega (RB)
 *  from Sellers FC"). Why lives behind the info button (`moveWhy`). */
export function moveLine(move: NextMove): string {
  const p = move.player!;
  const base = { short_name: p.short_name, position: p.position };
  return move.action === 'buy' ? fill(C['NM-BUY'], { ...base, team: move.seller!.name }) : fill(C['NM-SELL'], base);
}

/** Why this move, as one label / value row. */
export interface NextMoveWhy { label: string; value: string }

/** The measure the move changes, and how. A sell names the projected pick
 *  when it moves, else the top-3 pick chance when that moves (at whole
 *  percents), else the playoff chance; a buy names the playoff chance. */
export function moveWhy(move: NextMove): NextMoveWhy {
  const change = (now: string, after: string) => fill(C['NM-WHY.change'], { now, after });
  const chance = move.playoff_probability!;
  const odds = { label: D['SUM.playoff'], value: change(playoff(chance.now, move), playoff(chance.after, move)) };
  if (move.action === 'buy') return odds;
  const pick = move.pick;
  if (pick && isStr(pick.now) && isStr(pick.after) && pick.now !== pick.after) {
    return { label: D['SUM.pick'], value: change(pick.now, pick.after) };
  }
  const top3 = move.top3_probability;
  if (top3 && isProb(top3.now) && isProb(top3.after) && formatPct(top3.now) !== formatPct(top3.after)) {
    return { label: C['NM-WHY.top3'], value: change(formatPct(top3.now), formatPct(top3.after)) };
  }
  return odds;
}

/**
 * The row, or null for nothing at all (no placeholder, no error text):
 * flag off, no block or a `none` block, an unknown version or shape, the
 * live rosters not loaded, or the move failing the live-roster check.
 *
 * rosters  the shared ['league-rosters', leagueId] query's data
 * liveIds  the viewer's own live roster (`findMyRoster(rosters, userId)?.players`)
 */
export function nextMoveView(
  data: ProjectionView | undefined,
  flagOn: boolean,
  rosters: LiveRoster[] | null | undefined,
  liveIds: string[] | null | undefined,
): NextMoveView | null {
  const move = honouredBlock(data, flagOn);
  if (!move) return null;
  let opponentId: string | null = null;
  if (move.action === 'sell') {
    if (!sellRosterHolds(move, liveIds)) return null;
  } else {
    opponentId = buyOpponent(move, rosters);
    if (!opponentId) return null;
  }
  const line = moveLine(move);
  const why = moveWhy(move);
  return {
    action: move.action!, label: C['NM-LABEL'], line, actionLabel: C['NM-ACTION'], infoLabel: C['NM-INFO'], why,
    accessibilityLabel: fill(C['NM-A11Y'], { line, why_label: why.label, why_value: why.value, short_name: move.player!.short_name }),
    move, opponentId,
  };
}

// ── No move (flag `league.next_move_empty`, D-279) ───────────────────────
// docs/plans/next-move-empty/scope.md. The same row, one line, no button.
// The line is a lookup of what the server sent (`reason`, `direction`, and
// for `settled` its `playoff_proof`); nothing here re-derives a forecast
// rule. Anything this build does not know stays hidden.
export interface NextMoveEmptyView {
  label: string;
  line: string;
  accessibilityLabel: string;
}

const NONE_LINES: Record<string, NextMoveNoneCopyId> = {
  keep: 'NM-NONE.keep',
  pick_owned_elsewhere: 'NM-NONE.pick-elsewhere',
  no_moves: 'NM-NONE.none',
  no_targets: 'NM-NONE.none',
  collapsed: 'NM-NONE.none',
  no_direction: 'NM-NONE.none',
  not_offered: 'NM-NONE.none',
};

/** The copy id for a version-1 `none` block, or null to stay hidden
 *  (`direction_off`, `unavailable`, `read_failed`, an unknown reason, or a
 *  `settled` / `below_threshold` block without the field that words it). */
export function noneLineId(data: ProjectionView | undefined): NextMoveNoneCopyId | null {
  const b = data?.next_move;
  if (!b || typeof b !== 'object' || b.version !== NEXT_MOVE_VERSION || b.state !== 'none' || !isStr(b.reason)) return null;
  if (b.reason === 'below_threshold') {
    return b.direction === 'draft_pick' ? 'NM-NONE.sell-threshold' : b.direction === 'playoffs' ? 'NM-NONE.buy-threshold' : null;
  }
  if (b.reason === 'settled') {
    const proof = b.playoff_proof;
    if (!proof || typeof proof !== 'object') return null;
    if (proof.playoff_clinched === true && proof.playoff_eliminated !== true) return 'NM-NONE.clinched';
    if (proof.playoff_eliminated === true && proof.playoff_clinched !== true) return 'NM-NONE.eliminated';
    return null;
  }
  return Object.prototype.hasOwnProperty.call(NONE_LINES, b.reason) ? NONE_LINES[b.reason] : null;
}

/**
 * The no-move row, or null. Only ever asked when `nextMoveView` gave
 * nothing. Both flags on, then either a `none` block with a known line,
 * or an honoured `ready` move whose live-roster check FAILED once the
 * rosters loaded (sell: the viewer's live roster is known and the player is
 * not on it; buy: the rosters are known and `buyOpponent` finds no live
 * owner holding him) ⇒ "No move to suggest right now". Rosters still
 * loading or failed to load (no data) ⇒ null, as before.
 */
export function nextMoveEmptyView(
  data: ProjectionView | undefined,
  flagOn: boolean,
  emptyOn: boolean,
  rosters: LiveRoster[] | null | undefined,
  liveIds: string[] | null | undefined,
): NextMoveEmptyView | null {
  if (!flagOn || !emptyOn) return null;
  let id = noneLineId(data);
  if (!id) {
    const move = honouredBlock(data, flagOn);
    if (!move || nextMoveView(data, flagOn, rosters, liveIds)) return null;
    const failed = move.action === 'sell'
      ? !!rosters && !!liveIds && !sellRosterHolds(move, liveIds)
      : !!rosters && !buyOpponent(move, rosters);
    if (!failed) return null;
    id = 'NM-NONE.none';
  }
  const line = N[id];
  return { label: C['NM-LABEL'], line, accessibilityLabel: fill(N['NM-A11Y.none'], { line }) };
}

// ── The tap: the list row's own "Find trades" ──────────────────────────
/** Find a Trade's route params, as the two lists' `finderNavParams` build them. */
export interface FinderNav { screen: string; params: unknown }
export interface TapDeps {
  setSide: (side: 'give' | 'receive', players: { id: string; name: string; position: string }[]) => void;
  track: (event: string, props: Record<string, unknown>, screen: string) => void;
  navigate: (params: FinderNav) => void;
  now: () => number;
}
/** Runs the row's hand-off: a sell pins the player on the give side
 *  (utils/maxPfMoves), a buy on the receive side with his team as the
 *  partner (utils/playoffTargets); each logs `finder_target_pinned` under
 *  Home and opens Find a Trade with the player on the canvas. */
export function nextMoveTap(view: NextMoveView, deps: TapDeps): boolean {
  const p = view.move.player!;
  const handOff = { ...deps, screen: SCREEN };
  if (view.action === 'sell') {
    return sellHandOff({ keep: false, player_id: p.player_id, name: p.name, position: p.position } as MaxPfMoveRow, handOff);
  }
  return buyHandOff({ player_id: p.player_id, name: p.name, position: p.position } as PlayoffTargetRow,
    view.opponentId, handOff);
}
