#!/usr/bin/env node
// check-league-upsell — the league pass upsell test pages (flags
// `monetize.lp_upsell_plans | _who | _free | _after`, all dark; D-290;
// docs/plans/monetization/league-pass-upsell/scope.md).
//
// WHY THIS EXISTS. Every failure this file pins is silent in a passing app,
// and D-056 retired the simulator:
//   - a page shown to an unverified or demo session, a pass buyer, someone
//     with no league or whose every league is already covered, or with the
//     league pass or paywall flag off;
//   - "free" on screen while StoreKit has not confirmed the league product's
//     free month for this Apple ID (unknown must read as paid);
//   - a price written in code instead of StoreKit's or the config's;
//   - a purchase or restore started from a step page (purchases stay in
//     PaywallScreen and LeaguePassScreen);
//   - with all four flags off, any change at all: a request, a layout, an
//     extra await before Apple's sheet;
//   - a page shown twice to one user, or once per device instead of per user;
//   - an approved string edited in place of a new key (`mon.pay.b1` stays).
//
// HOW. It TRANSPILES AND EXECUTES the pure module (utils/leagueUpsell.ts),
// the copy module and the hand-off (state/leagueUpsell.ts) under plain node
// with throwing stubs for any import it did not expect. What it can only
// READ (screens' JSX, the paywall's branches) it pins structurally and says
// so in the name ("[shape]").
//
// Run: node tests/check-league-upsell.js   (or npm run test:league-upsell)

'use strict';

const fs = require('fs');
const path = require('path');

let ts;
try {
  ts = require('typescript');
} catch {
  console.error('typescript not resolvable — run `npm install` in mobile/ first.');
  process.exit(2);
}

const ROOT = path.resolve(__dirname, '..');
const SRC = path.join(ROOT, 'src');
const REPO = path.resolve(ROOT, '..');
const read = (rel) => fs.readFileSync(path.join(SRC, rel), 'utf8');
const exists = (rel) => fs.existsSync(path.join(SRC, rel));
const strip = (s) => s.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:'"`])\/\/.*$/gm, '$1');

let failures = 0;
let passes = 0;
const tests = [];
function check(name, fn) { tests.push({ name, fn }); }
function assert(cond, msg) { if (!cond) throw new Error(msg); }
function eq(a, b, msg) {
  if (a !== b) throw new Error(`${msg}: expected ${JSON.stringify(b)}, got ${JSON.stringify(a)}`);
}

function load(rel, stubs, globals = {}) {
  const js = ts.transpileModule(read(rel), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2019, jsx: ts.JsxEmit.React },
    fileName: path.basename(rel),
  }).outputText;
  const mod = { exports: {} };
  const req = (name) => {
    if (Object.prototype.hasOwnProperty.call(stubs, name)) return stubs[name];
    throw new Error(`${rel} gained an unexpected runtime import ("${name}") — stub it here deliberately.`);
  };
  const names = Object.keys(globals);
  // eslint-disable-next-line no-new-func
  new Function('module', 'exports', 'require', ...names, js)(mod, mod.exports, req, ...names.map((n) => globals[n]));
  return mod.exports;
}
const tick = () => new Promise((r) => setTimeout(r, 0));

const up = load('utils/leagueUpsell.ts', {});
const copy = load('copy/monetization.ts', { '../utils/supportContact': load('utils/supportContact.ts', {}) });
const PAGES = ['plans', 'who', 'free', 'after'];
const FLAGS = ['monetize.lp_upsell_plans', 'monetize.lp_upsell_who', 'monetize.lp_upsell_free', 'monetize.lp_upsell_after'];
const NOW = Date.parse('2026-12-01T12:00:00Z');
const FUTURE = '2027-12-01T00:00:00Z';
const PAST = '2026-11-01T00:00:00Z';
const allOff = { plans: false, who: false, free: false, after: false };
const on = (...ps) => Object.assign({}, allOff, ...ps.map((p) => ({ [p]: true })));
const BASE = {
  paywallOn: true, leaguePassOn: true, session: 'verified', configEnabled: true, hasLeaguePassBlock: true,
  entitlementsLoaded: true, sources: [], passes: [], leagueIds: ['L1', 'L2'], nowMs: NOW,
};

// ═══ 1. utils/leagueUpsell.ts — the gate, precedence and keys, executed ═══
check('1a. the shared gate: open only with both flags, a VERIFIED session, the server config\'s league_pass block, loaded entitlements, no pass held, a league, and an uncovered league', () => {
  eq(up.upsellBaseOpen(BASE), true, 'positive control');
  const closed = [
    ['paywall flag off', { paywallOn: false }],
    ['league pass flag off', { leaguePassOn: false }],
    ['unverified', { session: 'unverified' }],
    ['demo', { session: 'demo' }],
    ['unknown session', { session: 'unknown' }],
    ['config loading', { configEnabled: undefined }],
    ['server paywall off', { configEnabled: false }],
    ['no league_pass block', { hasLeaguePassBlock: false }],
    ['entitlements not loaded', { entitlementsLoaded: false }],
    ['holds the league product (unbound)', { sources: ['league_pass_iap'] }],
    ['a live pass as its buyer', { passes: [{ league_id: 'L9', role: 'buyer', covered_until: FUTURE }] }],
    ['no leagues', { leagueIds: [] }],
    ['every league already covered', { passes: [
      { league_id: 'L1', role: 'member', covered_until: FUTURE }, { league_id: 'L2', role: 'member', covered_until: FUTURE }] }],
  ];
  for (const [name, patch] of closed) eq(up.upsellBaseOpen(Object.assign({}, BASE, patch)), false, name);
  eq(up.upsellBaseOpen(Object.assign({}, BASE, { passes: [{ league_id: 'L1', role: 'member', covered_until: FUTURE }] })), true,
    'one league covered, another not: open');
  eq(up.upsellBaseOpen(Object.assign({}, BASE, { passes: [{ league_id: 'L1', role: 'buyer', covered_until: PAST },
    { league_id: 'L1', role: 'member', covered_until: PAST }, { league_id: 'L2', role: 'member', covered_until: 'garbage' }] })), true,
    'expired or unreadable passes are not coverage');
  eq(up.upsellBaseOpen(Object.assign({}, BASE, { sources: ['apple_iap'] })), true, 'an individual subscriber is not a pass holder');
  eq(up.allLeaguesCovered([], [], NOW), false, 'no leagues is not "all covered" (handled on its own)');
});

check('1b. precedence: A replaces the paywall and suppresses B, C and D; at the tap C (confirmed === true only) before B; nothing when the gate is closed', () => {
  eq(up.threePlansOn(true, on('plans')), true, 'A on');
  eq(up.threePlansOn(false, on('plans')), false, 'gate closed');
  eq(up.threePlansOn(true, on('who', 'free', 'after')), false, 'A off');
  const order = (base, flags, conf) => JSON.stringify(up.prePurchaseOrder(base, flags, conf));
  eq(order(true, allOff, true), '[]', 'all flags off');
  eq(order(true, on('who'), true), '["who"]', 'B');
  eq(order(true, on('free'), true), '["free"]', 'C confirmed');
  for (const unknown of [false, undefined, null, 'true', 1]) {
    eq(order(true, on('free'), unknown), '[]', `C with eligibility ${JSON.stringify(unknown)}: no step`);
    eq(order(true, on('free', 'who'), unknown), '["who"]', `C+B with eligibility ${JSON.stringify(unknown)}: B only`);
  }
  eq(order(true, on('free', 'who'), true), '["free","who"]', 'C first, then B');
  eq(order(true, on('plans', 'free', 'who'), true), '[]', 'A on: no step');
  eq(order(false, on('free', 'who'), true), '[]', 'gate closed');
  eq(up.afterStepAllowed(true, on('after'), false, '$X'), true, 'D');
  eq(up.afterStepAllowed(true, on('after', 'plans'), false, '$X'), false, 'A on: no D');
  eq(up.afterStepAllowed(true, on('after'), true, '$X'), false, 'an upsell page already showed this visit');
  eq(up.afterStepAllowed(true, on('after'), false, null), false, 'no price to show');
  eq(up.afterStepAllowed(false, on('after'), false, '$X'), false, 'gate closed');
  eq(up.afterStepAllowed(true, allOff, false, '$X'), false, 'flag off');
});

check('1c. the league row: StoreKit\'s price, else the config\'s; the free month only when StoreKit confirmed it (=== true) and a package exists', () => {
  const r = (s, c, f) => JSON.stringify(up.leagueRow({ storePrice: s, configPrice: c, freeMonthConfirmed: f }));
  eq(r('S', 'C', true), JSON.stringify({ price: 'S', freeMonth: true }), 'StoreKit + confirmed');
  eq(r('S', 'C', false), JSON.stringify({ price: 'S', freeMonth: false }), 'not eligible');
  for (const u of [undefined, null, 'true', 1]) eq(JSON.parse(r('S', 'C', u)).freeMonth, false, `unknown ${JSON.stringify(u)}`);
  eq(r(null, 'C', true), JSON.stringify({ price: 'C', freeMonth: false }), 'no StoreKit: config price, never free');
  eq(r(null, null, true), JSON.stringify({ price: null, freeMonth: false }), 'no price at all');
});

check('1d. once per user: the key names the page AND the user (so sign-out keeps it and a second account sees it); the sources are the closed upsell set', () => {
  eq(up.upsellShownKey('u1', 'who'), 'ftf_lp_upsell_who_shown_u1', 'key');
  const keys = new Set(PAGES.map((p) => up.upsellShownKey('u1', p)));
  eq(keys.size, 4, 'one key per page');
  assert(up.upsellShownKey('u2', 'who') !== up.upsellShownKey('u1', 'who'), 'per user');
  eq(JSON.stringify(Object.values(up.UPSELL_SOURCE)), JSON.stringify(['upsell_plans', 'upsell_who', 'upsell_free', 'upsell_after']), 'sources');
  eq(JSON.stringify(Object.values(up.UPSELL_FLAG)), JSON.stringify(FLAGS), 'flags');
  const reset = strip(read('state/accountReset.ts'));
  for (const k of ['ftf_lp_upsell']) {
    assert(!reset.includes(k), 'accountReset must not remove the upsell keys (they carry the user id)');
  }
  assert(/ftf_lp_upsell_<page>_shown_<user>/.test(read('state/accountReset.ts')), 'accountReset\'s header lists the kept upsell keys');
});

// ═══ 2. copy and flags ═════════════════════════════════════════════════════
const UP_COPY = {
  'mon.up.b1': 'A trade deck that weighs your rankings and theirs',
  'mon.up.b4': 'Win Now and draft-slot trade moves',
  'mon.up.lp.sub': 'Your whole league',
  'mon.up.continue': 'Continue',
  'mon.up.who.title': "Who's it for?",
  'mon.up.who.me': 'Just me',
  'mon.up.who.league': 'My league',
  'mon.up.free.title': 'You have a month free.',
  'mon.up.free.sub': 'Why not bring the whole squad?',
  'mon.up.row.after_free': 'After the free month',
  'mon.up.why': 'Fleeced matches trades for you. It works best when your leaguemates join.',
  'mon.up.row.pro': 'Your Pro plan',
  'mon.up.row.included': 'Included',
  'mon.up.see_lp': 'See the league pass',
  'mon.up.continue_with': 'Continue with {plan}',
  'mon.up.after.title': 'Bring the whole squad?',
  'mon.up.row.price': 'Price',
};
check('2a. the mon.up block is the owner\'s wording verbatim, new keys only; mon.pay.b1 and mon.pay.b4 are untouched; no price, no em dash; "free" only in the two page-C keys', () => {
  const keys = Object.keys(copy.MON).filter((k) => k.startsWith('mon.up.'));
  eq(JSON.stringify(keys.sort()), JSON.stringify(Object.keys(UP_COPY).sort()), 'the key set');
  for (const [k, v] of Object.entries(UP_COPY)) eq(copy.MON[k], v, k);
  eq(copy.MON['mon.pay.b1'], 'A trade deck that weighs your board and theirs', 'mon.pay.b1 unchanged');
  eq(copy.MON['mon.pay.b4'], 'Shop a player and Win Now trade targets', 'mon.pay.b4 unchanged');
  eq(copy.LEAGUE_PLAN_TITLE, 'Fleeced League Pass', 'the league plan title');
  assert(copy.MON['mon.lp.disclosure.paid'].startsWith('Fleeced League Pass for '), 'the title is the approved disclosure\'s product name');
  const free = keys.filter((k) => /\bfree\b/i.test(copy.MON[k])).sort();
  eq(JSON.stringify(free), JSON.stringify(['mon.up.free.title', 'mon.up.row.after_free']), '"free" keys');
  for (const k of keys) {
    assert(!/[$€£]\s?\d/.test(copy.MON[k]), `${k} hard-codes a price`);
    assert(!/—|–/.test(copy.MON[k]), `${k} has an em/en dash`);
  }
});

check('2b. the header records the owner\'s wording as facts (given 2026-11-30, not reviewed, D-290 lists what is open); the block sits before the league pass block', () => {
  const src = read('copy/monetization.ts');
  const head = src.slice(0, src.indexOf('export const CLUB_NAME'));
  assert(/`mon\.up\.\*` block[\s\S]{0,200}owner's\s+\/\/ own wording, given directly on 2026-11-30/.test(head), 'owner\'s wording, 2026-11-30');
  assert(/has not been through the\s+\/\/ marketing or legal review/.test(head), 'not reviewed');
  assert(/D-290[\s\S]{0,80}lists what is open before production use/.test(head), 'D-290');
  assert(!/must not go on in production/i.test(src), 'no rule the owner did not make');
  assert(src.indexOf("'mon.up.b1'") < src.indexOf("'mon.lp.title'"), 'before the league pass block');
  const decisions = fs.readFileSync(path.join(REPO, 'living-memory', 'DECISIONS.md'), 'utf8');
  assert(/^## D-290 /m.test(decisions), 'D-290 is recorded');
});

check('2c. the four flags are registered everywhere a flag must be, dark: FLAG_KEYS, config/features.json, and the flag fixtures; never baked into the first-paint defaults', () => {
  const ff = fs.readFileSync(path.join(REPO, 'backend', 'feature_flags.py'), 'utf8');
  const features = JSON.parse(fs.readFileSync(path.join(REPO, 'config', 'features.json'), 'utf8'));
  for (const f of FLAGS) {
    assert(new RegExp(`^\\s*"${f.replace('.', '\\.')}",`, 'm').test(ff), `${f} in FLAG_KEYS`);
    eq(features[f], false, `${f} in config/features.json`);
    for (const fx of ['release', 'profiles-on', 'onboarding-v2', 'release-300', 'release-espn-send-off']) {
      const j = JSON.parse(fs.readFileSync(path.join(REPO, 'backend', 'tests', 'fixtures', 'flags', `${fx}.json`), 'utf8'));
      eq(j[f], false, `${f} in fixtures/flags/${fx}.json`);
    }
  }
  const ffts = strip(read('state/useFeatureFlags.ts'));
  for (const f of FLAGS) assert(!ffts.includes(f), `${f} is baked into LAUNCHED_FLAG_DEFAULTS`);
  const cfg = fs.readFileSync(path.join(REPO, 'docs', 'config-reference.md'), 'utf8');
  for (const f of FLAGS) assert(cfg.includes(`\`${f}\``), `${f} documented in docs/config-reference.md`);
});

// (sections 3+ are appended below by later commits)

// ── run ───────────────────────────────────────────────────────────────────
(async () => {
  console.log('check-league-upsell');
  for (const t of tests) {
    try {
      await t.fn();
      passes += 1;
      console.log(`  ok   ${t.name}`);
    } catch (e) {
      failures += 1;
      console.log(`  FAIL ${t.name}\n       ${String(e && e.message).split('\n').join('\n       ')}`);
    }
  }
  console.log(`\n${passes} passed, ${failures} failed`);
  process.exit(failures ? 1 : 0);
})();
