#!/usr/bin/env node
// check-win-now-unavailable-reasons.js — [D-288].
//
// WHY THIS EXISTS. When /api/league/season-projections declines, it answers
// 200 {status: 'unavailable', reason, message} (backend/win_now_api.py
// `unavailable`). The Win Now screen printed one generic line for every
// reason ("Projections aren’t available for this league yet."), so a working
// feature looked broken in the two common, expected cases: the fantasy
// regular season is over (`postseason_in_progress_unsupported`) and this
// week's games have started (`live_week_unsupported`, roughly Thursday to
// Tuesday). The owner's ruling: show the server's specific reason.
//
// WHAT IS EXECUTED: `winNowUnavailableLine` and `WIN_NOW_UNAVAILABLE_LINES`,
// transpiled from the real `src/utils/winNow.ts`. Known codes give their
// line; unknown, prefixed (`missing_forecast_week:15`), inherited
// (`toString`) and missing codes give the fallback.
// STRUCTURAL (G-035): the screen renders the helper with NO_FORECAST_LINE as
// the fallback under the unchanged `win-now.unavailable` testID, with no
// line clamp; every mapped code is still raised by
// backend/win_now_service.py, so a renamed server code fails here.
//
// Run: node tests/check-win-now-unavailable-reasons.js
//   (or: npm run test:win-now-unavailable-reasons)

'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');

let ts;
try {
  ts = require('typescript');
} catch {
  console.error('typescript not resolvable — run `npm install` in mobile/ first.');
  process.exit(2);
}

const MOBILE = path.join(__dirname, '..');
const REPO = path.join(MOBILE, '..');
let failures = 0;
function assert(cond, name, detail) {
  if (cond) console.log(`PASS  ${name}`);
  else {
    failures += 1;
    console.error(`FAIL  ${name}${detail ? `: ${detail}` : ''}`);
  }
}
const read = (rel) => fs.readFileSync(path.join(REPO, rel), 'utf8');
const strip = (s) => s.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
const cjs = (code) => ts.transpileModule(code, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
}).outputText;

// ── 1. The mapping, executed ─────────────────────────────────────────────
console.log('check-win-now-unavailable-reasons: §1 winNowUnavailableLine (executed)');
const playoffOdds = { exports: {} };
vm.runInNewContext(cjs(read('mobile/src/utils/playoffOdds.ts')), { exports: playoffOdds.exports });
const util = { exports: {} };
vm.runInNewContext(cjs(read('mobile/src/utils/winNow.ts')), {
  exports: util.exports, Date,
  require: (name) => {
    if (name !== './playoffOdds') throw new Error(`unexpected import ${name}`);
    return playoffOdds.exports;
  },
});
const line = util.exports.winNowUnavailableLine;
const LINES = util.exports.WIN_NOW_UNAVAILABLE_LINES || {};
const FALLBACK = 'Projections aren’t available for this league yet.';
assert(typeof line === 'function', '1.0 utils/winNow exports winNowUnavailableLine');

if (typeof line === 'function') {
  assert(line('postseason_in_progress_unsupported', FALLBACK)
    === 'The regular season is over. Win Now returns next season.',
  '1.1 season over: its own line');
  assert(line('live_week_unsupported', FALLBACK)
    === 'Win Now is paused for this week’s games. Check back once results are final.',
  '1.2 games this week: its own line');
  for (const [code, text] of Object.entries(LINES)) {
    assert(line(code, FALLBACK) === text && text !== FALLBACK, `1.3 ${code} maps to its own line`);
  }
  for (const code of ['stale_forecasts', 'source_unavailable', 'missing_forecast_week:15',
    'toString', 'constructor', '__proto__', '', 'LIVE_WEEK_UNSUPPORTED']) {
    assert(line(code, FALLBACK) === FALLBACK, `1.4 unknown code "${code}" gets the fallback`);
  }
  for (const value of [undefined, null, 42, {}]) {
    assert(line(value, FALLBACK) === FALLBACK, `1.5 missing reason (${String(value)}) gets the fallback`);
  }
}

// ── 2. Copy rules (owner): one short plain line, no em dash ──────────────
console.log('check-win-now-unavailable-reasons: §2 copy rules');
assert(Object.keys(LINES).length >= 2, '2.0 at least the two confirmed codes are mapped');
for (const [code, text] of Object.entries(LINES)) {
  assert(!/[—–]/.test(text), `2.1 ${code}: no em or en dash`);
  assert(!/\n/.test(text), `2.2 ${code}: one line, no break`);
  assert(text.length <= 90, `2.3 ${code}: short (${text.length} chars)`);
  assert((text.match(/[.!?](\s|$)/g) || []).length <= 2, `2.4 ${code}: two sentences at most`);
  assert(!/_/.test(text), `2.5 ${code}: no raw code text`);
}

// ── 3. The screen renders it (structural) ────────────────────────────────
console.log('check-win-now-unavailable-reasons: §3 WinNowScreen wiring (structural)');
const screen = strip(read('mobile/src/screens/WinNowScreen.tsx'));
assert(/import \{[^}]*\bwinNowUnavailableLine\b[^}]*\} from '\.\.\/utils\/winNow';/.test(screen),
  '3.1 WinNowScreen imports winNowUnavailableLine');
const node = screen.match(/<Text testID="win-now\.unavailable"[^>]*>([^<]*)<\/Text>/);
assert(!!node && node[1].trim() === '{winNowUnavailableLine(baseline.reason, NO_FORECAST_LINE)}',
  '3.2 win-now.unavailable prints the server reason, NO_FORECAST_LINE as fallback', node && node[1]);
assert(!!node && !/numberOfLines|ellipsizeMode/.test(node[0]), '3.3 the line is not clamped (wraps at 375/390/393 pt)');
assert((screen.match(/testID="win-now\.unavailable"/g) || []).length === 1, '3.4 one win-now.unavailable node');
assert(/baseline\?\.status === 'unavailable' && <Text testID="win-now\.unavailable"/.test(screen),
  '3.5 shown only for an unavailable baseline, as before');

// ── 4. Every mapped code is one the server raises ────────────────────────
console.log('check-win-now-unavailable-reasons: §4 server codes (structural)');
const service = read('backend/win_now_service.py');
for (const code of Object.keys(LINES)) {
  assert(service.includes(`raise Unavailable("${code}"`), `4.1 backend/win_now_service.py raises ${code}`);
}
for (const code of ['postseason_in_progress_unsupported', 'live_week_unsupported']) {
  assert(Object.prototype.hasOwnProperty.call(LINES, code), `4.2 ${code} is mapped`);
}
const api = read('backend/win_now_api.py');
assert(/return jsonify\(\{"status": "unavailable", "reason": exc\.reason, "message": exc\.message\}\)/.test(api),
  '4.3 the route still sends the reason code as `reason`');

if (failures) {
  console.error(`\ncheck-win-now-unavailable-reasons: ${failures} FAILED`);
  process.exit(1);
}
console.log('\ncheck-win-now-unavailable-reasons: all passed');
