import type { SeasonMeta, SeasonTeam, WinNowScenario, WinNowObjective } from '../shared/types';
import { playoffOddsText } from './playoffOdds';
export const finite = (n: unknown): n is number => typeof n === 'number' && Number.isFinite(n);
export const probability = (n: unknown) => finite(n) && n >= 0 && n <= 1 ? `${(100 * n).toFixed(1)}%` : '—';
/** A playoff chance (D-262): this simulator carries no clinch proof, so 100% / 0% read ">99.9%" / "<0.1%". */
export const playoffChance = (n: unknown) => finite(n) && n >= 0 && n <= 1 ? playoffOddsText(n, null, 0.1) : '—';
export const numeric = (n: unknown) => finite(n) ? n.toFixed(2) : '—';
export function impact(before: unknown, after: unknown, points = false): string {
  if (!finite(before) || !finite(after)) return '—';
  const delta = (after - before) * (points ? 100 : 1);
  return `${delta > 0 ? '+' : ''}${delta.toFixed(points ? 1 : 2)}${points ? ' pp' : ''}`;
}
export function nextThree(team: SeasonTeam): number | undefined {
  // Never derive a horizon from object ordering or include finalized weeks.
  return finite(team.next_three_week_expected_wins) ? team.next_three_week_expected_wins : undefined;
}
export function seasonStale(meta?: SeasonMeta, now = Date.now()): boolean {
  return !!meta?.stale || (!!meta?.expires_at && Date.parse(meta.expires_at) <= now);
}
export function sourceReceipt(meta?: SeasonMeta): string {
  const coverage = ` · Coverage ${finite(meta?.coverage) ? probability(meta.coverage) : 'unavailable'}`;
  const time = meta?.as_of && Number.isFinite(Date.parse(meta.as_of)) ? new Date(meta.as_of).toLocaleString() : 'timestamp unavailable';
  const source = meta?.source === 'sleeper_weekly_experimental' ? 'Sleeper weekly projections' : meta?.source || 'Source unavailable';
  const warning = meta?.scoring_warning ? `\n${meta.scoring_warning}` : '';
  return `${meta?.calibrated === true ? 'Calibrated model' : 'Uncalibrated estimate'} · Intervals describe Monte Carlo sampling only; projection/model uncertainty is excluded.\n${source} · ${time}${coverage}${warning}`;
}

export function projectedStandings(teams: SeasonTeam[]): SeasonTeam[] {
  return [...teams].sort((a, b) => (finite(a.projected_seed) ? a.projected_seed : Infinity)
    - (finite(b.projected_seed) ? b.projected_seed : Infinity) || a.roster_id - b.roster_id);
}
export function samplingEvidence(trade: WinNowScenario, objective: WinNowObjective): string {
  const metric = {wins: 'next_three_week_expected_wins', playoffs: 'playoff_probability', championship: 'championship_probability'}[objective];
  const label = {wins: 'Next 3 weeks', playoffs: 'Make playoffs', championship: 'Championship'}[objective];
  const evidence = trade.buyer.uncertainty?.[metric];
  const format = (value: unknown) => finite(value) ? `${impact(0, value, objective !== 'wins')}${objective === 'wins' ? ' wins' : ''}` : 'unavailable';
  return `${label} · Sampling range ${format(evidence?.lower_bound)} to ${format(evidence?.upper_bound)}. Independent-run change ${format(evidence?.confirmation_delta)}; conservative search gain ${format(trade.conservative_season_gain)}. Sampling error only, not a forecast confidence interval.`;
}

// D-288: the Win Now screen says why the server declined, one line per
// reason code it raises in backend/win_now_service.py (load_league /
// load_bundle). An unknown or missing code gets the caller's fallback.
export const WIN_NOW_UNAVAILABLE_LINES: Readonly<Record<string, string>> = {
  postseason_in_progress_unsupported: 'The regular season is over. Win Now returns next season.',
  live_week_unsupported: 'Win Now is paused for this week’s games. Check back once results are final.',
  standings_not_final: 'This week’s results aren’t final yet. Check back once they are.',
  season_not_active: 'This league’s season isn’t underway.',
  platform_unsupported: 'Win Now works with Sleeper leagues only.',
  best_ball_unsupported: 'Win Now doesn’t support best ball leagues.',
  custom_start_week_unsupported: 'Win Now doesn’t support leagues that start after week 1.',
  multiweek_playoffs_unsupported: 'Win Now doesn’t support playoff rounds longer than one week.',
  unsupported_roster_slots: 'Win Now can’t model this league’s starting lineup.',
};
export function winNowUnavailableLine(reason: unknown, fallback: string): string {
  return typeof reason === 'string' && Object.prototype.hasOwnProperty.call(WIN_NOW_UNAVAILABLE_LINES, reason)
    ? WIN_NOW_UNAVAILABLE_LINES[reason] : fallback;
}
