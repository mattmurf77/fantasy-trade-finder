#!/usr/bin/env node
// check-league-upsell — the league pass upsell pages (flags
// `monetize.lp_upsell_plans | _who | _free | _after`, on by default since
// D-292, each its page's off switch; D-290; D-292;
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
//   - with all four flags off, or a session that fails the shared gate, any
//     change at all: a request, a layout, an extra await before Apple's
//     sheet (the old paywall stays for them);
//   - page A shutting out B, C or D again (D-292), D after B or C in the
//     same visit, the wrong purchase `source`;
//   - a flag's default that differs between config/features.json and the
//     app's baked first-paint defaults (a paint flip on first boot);
//   - a page shown twice to one user, or once per device instead of per user;
//   - an approved string edited in place of a new key (`mon.pay.b1` stays);
//   - page A's Founder price rows (D-293) shown outside the club window, for
//     the league row, or without a scheduled price; their words or date
//     drifting from the old paywall's; the Founding GMs block on page A.
//
// HOW. It TRANSPILES AND EXECUTES the pure module (utils/leagueUpsell.ts),
// the copy module and the hand-off (state/leagueUpsell.ts) under plain node
// with throwing stubs for any import it did not expect. Section 8 mounts the
// real PaywallScreen with the real upsell state module under a small fake
// React and taps through the default flow. What it can only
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

check('1b. precedence (D-292): A replaces the paywall and shuts out nothing; at the tap C (confirmed === true only) before B, with or without A; D unless B or C showed this visit, with or without A; nothing when the gate is closed', () => {
  eq(up.threePlansOn(true, on('plans')), true, 'A on');
  eq(up.threePlansOn(false, on('plans')), false, 'gate closed');
  eq(up.threePlansOn(true, on('who', 'free', 'after')), false, 'A off');
  const order = (base, flags, conf, ...price) => JSON.stringify(up.prePurchaseOrder(base, flags, conf, price.length ? price[0] : 'LP'));
  eq(order(true, allOff, true), '[]', 'all flags off');
  eq(order(true, on('who'), true), '["who"]', 'B');
  eq(order(true, on('free'), true), '["free"]', 'C confirmed');
  for (const unknown of [false, undefined, null, 'true', 1]) {
    eq(order(true, on('free'), unknown), '[]', `C with eligibility ${JSON.stringify(unknown)}: no step`);
    eq(order(true, on('free', 'who'), unknown), '["who"]', `C+B with eligibility ${JSON.stringify(unknown)}: B only`);
  }
  eq(order(true, on('free', 'who'), true), '["free","who"]', 'C first, then B');
  eq(order(true, on('plans', 'free', 'who'), true), '["free","who"]', 'A on: C then B still at the tap');
  eq(order(true, on('plans', 'who'), false), '["who"]', 'A on, no confirmed free month: B');
  eq(order(true, on('plans'), true), '[]', 'A alone: no step');
  eq(order(false, on('free', 'who'), true), '[]', 'gate closed');
  for (const price of [null, undefined, '']) {
    eq(order(true, on('free', 'who'), true, price), '[]', `no league price (${JSON.stringify(price)}): no page offered or claimed, the tap goes straight to the purchase`);
  }
  eq(up.afterStepAllowed(true, on('after'), false, '$X'), true, 'D');
  eq(up.afterStepAllowed(true, on('after', 'plans'), false, '$X'), true, 'A on: D still');
  eq(up.afterStepAllowed(true, on('after', 'plans', 'who', 'free'), true, '$X'), false, 'A on, B or C showed this visit: no D');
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

check('2c. the four flags are registered everywhere a flag must be and ON by default (D-292): FLAG_KEYS, config/features.json, the flag fixtures, and the app\'s baked first-paint defaults with the SAME value as config/features.json; the store lets a cached or server false win', () => {
  const ff = fs.readFileSync(path.join(REPO, 'backend', 'feature_flags.py'), 'utf8');
  const features = JSON.parse(fs.readFileSync(path.join(REPO, 'config', 'features.json'), 'utf8'));
  const ffts = strip(read('state/useFeatureFlags.ts'));
  const block = ffts.match(/const LAUNCHED_FLAG_DEFAULTS\s*:\s*FlagMap\s*=\s*\{([\s\S]*?)\n\};/);
  assert(block, 'LAUNCHED_FLAG_DEFAULTS is parseable');
  const baked = {};
  for (const m of block[1].matchAll(/'([a-z0-9_.]+)'\s*:\s*(true|false)\s*,/g)) {
    assert(!(m[1] in baked), `${m[1]} baked twice`);
    baked[m[1]] = m[2] === 'true';
  }
  for (const f of FLAGS) {
    assert(new RegExp(`^\\s*"${f.replace('.', '\\.')}",`, 'm').test(ff), `${f} in FLAG_KEYS`);
    eq(features[f], true, `${f} in config/features.json`);
    assert(f in baked, `${f} is baked into LAUNCHED_FLAG_DEFAULTS (a first or offline boot would paint the old paywall, then flip)`);
    eq(baked[f], features[f], `${f}: the baked default matches config/features.json`);
    for (const fx of ['release', 'profiles-on', 'onboarding-v2', 'release-300', 'release-espn-send-off']) {
      const j = JSON.parse(fs.readFileSync(path.join(REPO, 'backend', 'tests', 'fixtures', 'flags', `${fx}.json`), 'utf8'));
      eq(j[f], true, `${f} in fixtures/flags/${fx}.json`);
    }
  }
  // A server or cached false wins over the baked true (the same store rules
  // check-onboarding-flag-defaults 5 pins for the onboarding flags).
  assert(/\n  flags: \{ \.\.\.LAUNCHED_FLAG_DEFAULTS \},/.test(ffts), 'the store starts from the baked defaults');
  assert(/set\(\{ flags: \{ \.\.\.LAUNCHED_FLAG_DEFAULTS, \.\.\.\(parsed as FlagMap\) \} \}\)/.test(ffts), 'a cached map spreads over them');
  assert(/const flags = await loadFeatureFlags\(/.test(ffts) && /set\(\{\s*flags,\s*loaded: true[,\s]/.test(ffts), 'a fetched map replaces them whole');
  assert(/return useFeatureFlags\(\(s\) => !!s\.flags\[key\]\);/.test(ffts), 'useFlag reads the map (false is off)');
  const cfg = fs.readFileSync(path.join(REPO, 'docs', 'config-reference.md'), 'utf8');
  for (const f of FLAGS) assert(new RegExp('\\| `' + f.replace('.', '\\.') + '` \\| true \\|').test(cfg), `${f} documented as default true in docs/config-reference.md`);
});

// ═══ 3. state/leagueUpsell.ts — the claims and the hand-off, executed ═════
function makeStorage() {
  const m = new Map();
  let broken = false;
  return {
    m,
    breakIt() { broken = true; },
    default: {
      getItem: async (k) => { if (broken) throw new Error('io'); return m.has(k) ? m.get(k) : null; },
      setItem: async (k, v) => { if (broken) throw new Error('io'); m.set(k, v); },
    },
  };
}
function loadState(storage) {
  return load('state/leagueUpsell.ts', {
    '@react-native-async-storage/async-storage': storage,
    '@tanstack/react-query': { useQuery: () => { throw new Error('the hook is not executed here'); } },
    '../api/purchases': { checkIntroEligibility: async () => ({}), getLeagueOffering: async () => null },
    './useEntitlements': { useEntitlements: () => { throw new Error('hook'); } },
    './useFeatureFlags': { useFlag: () => { throw new Error('hook'); } },
    './useSession': { useSession: () => { throw new Error('hook'); } },
    './subscriptionSession': { subscriptionSessionState: () => 'verified' },
    '../utils/leagueUpsell': up,
  });
}

check('3a. [executed] once per user: claimed before it shows, true exactly once per user and page, false on unreadable storage; claimFirst takes the first page still unclaimed (C, else B)', async () => {
  const st = makeStorage();
  const s = loadState(st);
  eq(await s.claimUpsell('u1', 'who'), true, 'first time');
  eq(st.m.get('ftf_lp_upsell_who_shown_u1'), '1', 'remembered under the user');
  eq(await s.claimUpsell('u1', 'who'), false, 'never twice');
  eq(await s.claimUpsell('u2', 'who'), true, 'per user');
  eq(await s.claimUpsell('', 'who'), false, 'no user');
  eq(await s.claimFirst('u3', ['free', 'who']), 'free', 'C first');
  eq(await s.claimFirst('u3', ['free', 'who']), 'who', 'then B (C already shown)');
  eq(await s.claimFirst('u3', ['free', 'who']), null, 'both shown');
  eq(await s.claimFirst('u4', []), null, 'nothing to try');
  st.breakIt();
  eq(await s.claimUpsell('u5', 'after'), false, 'unreadable storage → not shown');
});

check('3b. [executed] the hand-off: the paywall hears the choice at the step\'s unmount (onChoice) but receives it only STEP_DISMISS_MS later, once the modal has left the screen; a close without a choice is "close"; a step that never mounts frees the paywall', async () => {
  const s = loadState(makeStorage());
  eq(s.STEP_DISMISS_MS, 450, 'the app\'s 450 ms convention');
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  let opened = 0;
  let got = null;
  const heard = [];
  let p = s.runUpsellStep(() => { opened += 1; }, (c) => heard.push(c));
  p.then((c) => { got = c; });
  eq(opened, 1, 'opened once');
  s.upsellStepMounted();
  s.chooseUpsell('pro');
  await tick();
  eq(got, null, 'not before the step is gone');
  s.upsellStepGone();
  eq(JSON.stringify(heard), '["pro"]', 'onChoice at the unmount (the paywall shows busy)');
  await wait(400);
  eq(got, null, 'not before the modal has left the screen (450 ms)');
  await wait(100);
  eq(got, 'pro', 'the choice, after the wait');
  got = null;
  p = s.runUpsellStep(() => {});
  p.then((c) => { got = c; });
  s.upsellStepMounted();
  s.upsellStepGone();
  await wait(500);
  eq(got, 'close', 'no choice → close (after the wait too)');
  got = null;
  p = s.runUpsellStep(() => {}, () => { throw new Error('listener'); });
  p.then((c) => { got = c; });
  s.upsellStepMounted();
  s.chooseUpsell('league');
  s.upsellStepGone();
  await wait(500);
  eq(got, 'league', 'a throwing listener never strands the hand-off');
  got = null;
  p = s.runUpsellStep(() => {});
  p.then((c) => { got = c; });
  await wait(2100);
  eq(got, 'close', 'never mounted → close after the wait');
  s.upsellStepGone();
});

check('3d. [shape] the dismissal wait: one named constant (450, the PaywallScreen.verifyFirst / LeaguePassScreen precedent, cited), applied to every choice in upsellStepGone; the comment cites the installed sources showing the unmount comes at the start of the native dismissal', () => {
  const raw = read('state/leagueUpsell.ts');
  const s = strip(raw);
  assert(/export const STEP_DISMISS_MS = 450;/.test(s), 'the constant');
  assert(/setTimeout\(\(\) => p\.resolve\(p\.choice\), STEP_DISMISS_MS\);/.test(s), 'every choice waits');
  assert(!/p\.resolve\(p\.choice\)(?!, STEP_DISMISS_MS)[^;]*;/.test(s.replace('setTimeout(() => p.resolve(p.choice), STEP_DISMISS_MS);', '')), 'no immediate resolve');
  for (const cite of ['PaywallScreen.verifyFirst', 'LeaguePassScreen', 'StackRouter.tsx', 'NativeStackView.native.tsx', 'RNSScreenStack.mm', 'START of the']) {
    assert(raw.includes(cite), `the comment cites ${cite}`);
  }
  assert(/setTimeout\(\(\) => void verifyThenReturn\(back\), 450\);/.test(strip(read('screens/PaywallScreen.tsx'))), 'the precedent still holds');
});

check('3c. [shape] no request with the flags off: both StoreKit reads are enabled only by the shared gate, which needs one of the four flags; the gate itself is utils/leagueUpsell', () => {
  const s = strip(read('state/leagueUpsell.ts'));
  assert(/const anyFlag = flags\.plans \|\| flags\.who \|\| flags\.free \|\| flags\.after;/.test(s), 'anyFlag');
  assert(/const base = anyFlag && upsellBaseOpen\(\{/.test(s), 'the gate needs a flag');
  eq((s.match(/useQuery\(\{/g) || []).length, 2, 'two queries');
  assert(/queryFn: \(\) => getLeagueOffering\([^)]*\),\s*enabled: base && !!lp,/.test(s), 'the offering waits on the gate');
  assert(/queryFn: \(\) => checkIntroEligibility\([^)]*\),\s*enabled: base && !!sp,/.test(s), 'the eligibility waits on the gate');
  assert(/eligibilityQuery\.data\?\.\[sp\.identifier\] === true/.test(s), 'eligibility is strictly === true');
  assert(!/purchasePackage|restorePurchases/.test(s), 'no purchase or restore here');
});

// ═══ 4. the step screen (B, C, D) ═════════════════════════════════════════
const tokens = new Proxy({}, { get: () => 1 });
const textOf = (n) => {
  if (n == null || n === false || n === true) return '';
  if (typeof n === 'string' || typeof n === 'number') return String(n);
  if (Array.isArray(n)) return n.map(textOf).join(' ');
  return n.props ? textOf(n.props.children) + (typeof n.props.label === 'string' ? ` ${n.props.label}` : '') : '';
};
const findAll = (n, pred, out = []) => {
  if (!n || typeof n !== 'object') return out;
  if (Array.isArray(n)) { n.forEach((c) => findAll(c, pred, out)); return out; }
  if (n.props && pred(n)) out.push(n);
  if (n.props) findAll(n.props.children, pred, out);
  return out;
};
const byId = (n, id) => findAll(n, (x) => x.props.testID === id)[0] || null;
function renderTree(node) {
  // Expand function components (the view renders only host strings, so this
  // only unwraps the top call and Fragments).
  if (!node || typeof node !== 'object') return node;
  if (Array.isArray(node)) return node.map(renderTree);
  const props = Object.assign({}, node.props, { children: renderTree(node.props && node.props.children) });
  return { type: node.type, props };
}
function loadStep() {
  const React = {
    createElement: (type, props, ...children) => ({ type, props: Object.assign({}, props || {}, { children: children.length <= 1 ? children[0] : children }) }),
    Fragment: 'Fragment', useCallback: (f) => f, useEffect: () => {}, useRef: (v) => ({ current: v }), useState: (v) => [v, () => {}],
  };
  return load('screens/LeagueUpsellScreen.tsx', {
    react: Object.assign({ __esModule: true, default: React }, React),
    'react-native': { AccessibilityInfo: {}, findNodeHandle: () => null, Pressable: 'Pressable', ScrollView: 'ScrollView', StyleSheet: { create: (x) => x }, View: 'View' },
    'react-native-safe-area-context': { SafeAreaView: 'SafeAreaView' },
    '../components/chalkline/Text': { __esModule: true, default: 'ChalkText' },
    '../components/chalkline': { Button: 'Button', Icon: 'Icon' },
    '../theme/chalkline': { chalk: tokens, ice: tokens, ink: tokens, radii: tokens, space: tokens },
    '../api/events': { track: () => {} },
    '../state/useFeatureFlags': { useFlag: () => true },
    '../state/useSession': { useSession: () => true },
    '../state/subscriptionSession': { subscriptionSessionState: () => 'verified' },
    '../state/leagueUpsell': { chooseUpsell() {}, upsellStepGone() {}, upsellStepMounted() {} },
    '../utils/leagueUpsell': up,
    '../copy/monetization': copy,
  });
}
const STEP_BASE = {
  leaguePrice: 'LP', leagueFreeMonth: false, planPeriod: 'annual', planPrice: 'PP', planFreeMonth: false,
  who: 'me', onWho() {}, onContinue() {}, onLeague() {}, onPro() {}, onClose() {},
};

check('4a. [executed] page B: the heading, two radio rows (Just me with the selected plan\'s price + period, My league with the league\'s yearly price), one Continue; the free-month line for the SELECTED row only when StoreKit confirmed it', () => {
  const step = loadStep();
  const v = (patch) => renderTree(step.LeagueUpsellView(Object.assign({}, STEP_BASE, { page: 'who' }, patch)));
  let t = v({});
  assert(textOf(t).includes("Who's it for?"), 'heading');
  const me = byId(t, 'league-upsell.who.me');
  const lg = byId(t, 'league-upsell.who.league');
  eq(me.props.accessibilityRole, 'radio', 'radio role');
  eq(JSON.stringify(me.props.accessibilityState), JSON.stringify({ selected: true, checked: true }), 'Just me preselected');
  eq(JSON.stringify(lg.props.accessibilityState), JSON.stringify({ selected: false, checked: false }), 'My league not selected');
  assert(textOf(me).includes('Just me') && textOf(me).includes('PP/year'), `Just me row: ${textOf(me)}`);
  assert(textOf(lg).includes('My league') && textOf(lg).includes('LP/year'), `My league row: ${textOf(lg)}`);
  eq(findAll(t, (x) => x.props.accessibilityRole === 'radiogroup').length, 1, 'a radiogroup');
  eq(findAll(t, (x) => x.type === 'Button').length, 1, 'one button');
  assert(!/free/i.test(textOf(t)), 'paid state: no "free"');
  t = v({ planFreeMonth: true });
  eq(textOf(byId(t, 'league-upsell.free-line')), '1 month free, then PP/year', 'Just me confirmed');
  t = v({ planFreeMonth: true, who: 'league' });
  assert(!/free/i.test(textOf(t)), 'My league selected, league not confirmed: no "free"');
  t = v({ leagueFreeMonth: true, who: 'league' });
  eq(textOf(byId(t, 'league-upsell.free-line')), '1 month free, then LP/year', 'My league confirmed');
  t = v({ planPeriod: 'monthly', planFreeMonth: 'true' });
  assert(!/free/i.test(textOf(t)) && textOf(byId(t, 'league-upsell.who.me')).includes('PP/month'), 'truthy-but-not-true is the paid state; monthly suffix');
});

check('4b. [executed] page C: the two-tier heading, the reason, "Your Pro plan / Included" and "After the free month / <league>/year" (large), "See the league pass" (secondary) and "Continue with <plan>" (primary); page D: its heading, the same reason, "Price", "See the league pass" (primary) and "Back to my trades" (secondary), no free wording', () => {
  const step = loadStep();
  const c = renderTree(step.LeagueUpsellView(Object.assign({}, STEP_BASE, { page: 'free', leagueFreeMonth: true, planPeriod: 'monthly' })));
  const ct = textOf(c);
  for (const w of ['You have a month free.', 'Why not bring the whole squad?', copy.MON['mon.up.why'], 'Your Pro plan', 'Included', 'After the free month', 'LP/year'])
    assert(ct.includes(w), `C says ${w}`);
  const price = byId(c, 'league-upsell.price-row');
  assert(findAll(price, (x) => x.type === 'ChalkText' && x.props.variant === 'dataLg').length === 1, 'the price is the large text');
  eq(byId(c, 'league-upsell.see-league-pass').props.variant, 'secondary', 'C: see is secondary');
  eq(byId(c, 'league-upsell.continue-pro').props.label, 'Continue with Fleeced Pro Monthly', 'C: continue with the plan');
  const d = renderTree(step.LeagueUpsellView(Object.assign({}, STEP_BASE, { page: 'after', leagueFreeMonth: true })));
  const dt = textOf(d);
  for (const w of ['Bring the whole squad?', copy.MON['mon.up.why'], 'Your Pro plan', 'Included', 'Price', 'LP/year'])
    assert(dt.includes(w), `D says ${w}`);
  assert(!/free/i.test(dt), 'D: no free wording, ever');
  eq(byId(d, 'league-upsell.see-league-pass').props.variant, 'primary', 'D: see is primary');
  eq(byId(d, 'league-upsell.back').props.label, 'Back to my trades', 'D: mon.club.back');
  eq(byId(d, 'league-upsell.back').props.variant, 'secondary', 'D: back is secondary');
  for (const t of [c, d]) {
    eq(byId(t, 'league-upsell.close').props.accessibilityLabel, 'Close', 'the close control');
    eq(findAll(t, (x) => x.props.accessibilityRole === 'header').length, 1, 'one header');
  }
});

check('4c. [shape] the step screen buys nothing (no purchase / restore / offering import), writes no price, self-guards (page flag, both monetization flags, a VERIFIED session, C only on leagueFreeMonth === true), hands B/C back through the hand-off, D replaces itself with LeaguePass; a modal with no FeedbackFAB; every interactive element has a testID', () => {
  const raw = read('screens/LeagueUpsellScreen.tsx');
  const s = strip(raw);
  assert(!/purchasePackage|restorePurchases|getOfferings|getLeagueOffering|api\/purchases/.test(s), 'no purchase path');
  assert(!/[$€£]\d/.test(s.replace(/\$\{/g, '')), 'no price literal');
  assert(!/FeedbackFAB/.test(s), 'no FeedbackFAB (modal)');
  assert(/const freeOk = page !== 'free' \|\| params\.leagueFreeMonth === true;/.test(s), 'C needs the confirmed free month');
  assert(/const allowed = pageOn && paywallOn && leaguePassOn && verified && !!leaguePrice && freeOk && proOk;/.test(s), 'the self-guard');
  assert(/useSession\(\(s\) => subscriptionSessionState\(s\) === 'verified'\)/.test(s), 'verified only');
  assert(/if \(!allowed\) dismiss\(\);/.test(s) && /if \(!allowed\) return null;/.test(s), 'closes and renders nothing');
  assert(/upsellStepMounted\(\);\s*return \(\) => upsellStepGone\(\);/.test(s), 'the hand-off');
  assert(/navigation\.replace\('LeaguePass', \{ source: UPSELL_SOURCE\.after \}\)/.test(s), 'D → LeaguePass in its place');
  assert(/leagueFreeMonth=\{params\.leagueFreeMonth === true\}/.test(s) && /planFreeMonth=\{params\.planFreeMonth === true\}/.test(s), 'free flags strictly === true');
  const sf = ts.createSourceFile('x.tsx', raw, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  let n = 0;
  (function visit(node) {
    if ((ts.isJsxOpeningElement(node) || ts.isJsxSelfClosingElement(node)) && /^(Pressable|Button)$/.test(node.tagName.getText(sf))) {
      n += 1;
      assert(node.attributes.properties.some((p) => ts.isJsxAttribute(p) && p.name.getText(sf) === 'testID'),
        `<${node.tagName.getText(sf)}> at line ${sf.getLineAndCharacterOfPosition(node.getStart()).line + 1} has no testID`);
    }
    ts.forEachChild(node, visit);
  })(sf);
  assert(n >= 6, `positive control (${n})`);
  const nav = strip(read('navigation/RootNav.tsx'));
  eq((nav.match(/name="LeagueUpsell"/g) || []).length, 1, 'registered once');
  assert(/name="LeagueUpsell"\s*component=\{LeagueUpsellScreen\}\s*options=\{\{ presentation: 'modal', headerShown: false \}\}/.test(nav), 'a root-stack modal, unconditional');
  const tab = strip(read('navigation/TabNav.tsx'));
  assert(!/LeagueUpsell/.test(tab), 'not in a tab stack');
});

// ═══ 5. the paywall with the flags off, and its B / C / D seams ═══════════
check('5a. [shape] FLAGS OFF = TODAY: the step code runs only when the pre-purchase order is non-empty (no await otherwise); D only through afterStepAllowed; the Founder welcome path is unchanged except for an empty `then`; the paywall still has exactly its three queries', () => {
  const s = strip(read('screens/PaywallScreen.tsx'));
  assert(/const upsell = useLeagueUpsell\(config\);/.test(s), 'one read of the upsell state');
  const at = s.indexOf('if (upsell.preOrder.length > 0) {');
  assert(at > s.indexOf("if (isUnverifiedSession()) {") && at < s.indexOf("track('paywall_purchase_initiated'"), 'B/C after the verify check, before purchase_initiated');
  assert(at < s.indexOf('if (!selected.pkg) {'), 'and before the no-package check (Q7)');
  const before = s.slice(s.indexOf('const onPurchase = useCallback('), at);
  assert(!/await /.test(before.replace(/verifyFirst\(\);/, '')), 'no await before the gate');
  assert(/const after = afterStepAllowed\(upsell\.base, upsell\.flags, upsellShown\.current, upsell\.league\.price\)\s*&& \(await claimUpsell\(userId, 'after'\)\)/.test(s),
    'D: the pure rule first (no storage read with the flags off: && short-circuits)');
  assert(/track\('paywall_purchase_initiated', \{ product_id: productId, source: purchaseSource \}\);/.test(s)
    && /track\('paywall_purchase_completed', \{ product_id: productId, source: purchaseSource \}\);/.test(s), 'the purchase source');
  assert(/let purchaseSource = source;/.test(s), 'the source is the paywall\'s unless a page led');
  assert(/\}\), \(c\) => \{ if \(c === 'pro'\) setBusy\(true\); \}\);/.test(s), 'a pro choice shows the button busy from the step\'s unmount');
  assert(/purchaseSource = UPSELL_SOURCE\[page\];\s*setBusy\(false\);\s*\}/.test(s), 'busy handed back to the purchase (set again in the same tick)');
  assert(/if \(isUnverifiedSession\(\)\) \{\s*setBusy\(false\);\s*verifyFirst\(\);/.test(s), 'busy cleared before the verify route');
  const blk = s.slice(s.indexOf('stepping.current = true;'), s.indexOf('stepping.current = false;'));
  assert(blk.includes('await runUpsellStep('), 'stepping held through the step and its wait (the wait is inside runUpsellStep\'s promise)');
  assert(s.indexOf('stepping.current = false;') > s.indexOf("purchaseSource = UPSELL_SOURCE[page];"), 'stepping released only after the wait has resolved');
  eq((s.match(/useQuery\(\{/g) || []).length, 3, 'the paywall\'s own three queries');
  assert(/if \(choice === 'league'\) \{\s*navigation\.navigate\('LeaguePass', \{ source: UPSELL_SOURCE\[page\] \}\);\s*return;\s*\}\s*if \(choice !== 'pro'\) return;\s*if \(isUnverifiedSession\(\)\) \{\s*setBusy\(false\);\s*verifyFirst\(\);\s*return;\s*\}/.test(s),
    'league → LeaguePass; close → nothing; pro → re-check the session, then this purchase');
});

check('5b. [executed] FLAGS OFF: with every upsell flag off the shared gate is closed whatever else holds, so the pre-purchase order is empty, A is off and D is not allowed', () => {
  for (const flags of [allOff]) {
    const base = false; // useLeagueUpsell: base = anyFlag && upsellBaseOpen(...)
    eq(up.threePlansOn(base, flags), false, 'A');
    eq(up.prePurchaseOrder(base, flags, true, 'LP').length, 0, 'B/C');
    eq(up.afterStepAllowed(base, flags, false, 'LP'), false, 'D');
  }
  const s = strip(read('state/leagueUpsell.ts'));
  assert(/threePlans: threePlansOn\(base, flags\)/.test(s) && /preOrder: prePurchaseOrder\(base, flags, row\.freeMonth, row\.price\)/.test(s), 'the hook feeds the gate');
});

check('5c. [shape] the slot the offer trigger holds covers the upsell step; the Founder welcome\'s Back opens D only when `then` is set', () => {
  const g = strip(read('state/usePaywallGate.ts'));
  assert(/return name === 'Paywall' \|\| name === 'FounderWelcome' \|\| name === 'LeagueUpsell';/.test(g), 'slot hold');
  const w = strip(read('screens/FounderWelcomeScreen.tsx'));
  assert(/const then = route\?\.params\?\.then;/.test(w) && /if \(then\) navigation\.replace\('LeagueUpsell', then\);\s*else if \(navigation\?\.canGoBack\?\.\(\)\) navigation\.goBack\(\);/.test(w), 'Back');
});

// ═══ 6. analytics ═════════════════════════════════════════════════════════
check('6a. the new events are registered with exactly the props sent; purchases through a page carry an upsell_* source', () => {
  const tax = fs.readFileSync(path.join(REPO, 'backend', 'analytics_taxonomy.py'), 'utf8');
  assert(/"league_upsell_viewed":\s*frozenset\(\{"page", "source"\}\)/.test(tax), 'viewed row');
  assert(/"league_upsell_chosen":\s*frozenset\(\{"page", "choice"\}\)/.test(tax), 'chosen row');
  const q = fs.readFileSync(path.join(REPO, 'backend', 'analytics_queries.py'), 'utf8');
  assert(/"league_upsell_viewed",\s*"league_upsell_chosen",/.test(q), 'NON_INTENT');
  const step = strip(read('screens/LeagueUpsellScreen.tsx'));
  assert(/track\('league_upsell_viewed', \{ page, source \}\)/.test(step), 'viewed {page, source}');
  assert(/track\('league_upsell_chosen', \{ page, choice \}\)/.test(step), 'chosen {page, choice}');
  for (const f of ['screens/LeagueUpsellScreen.tsx', 'screens/PaywallScreen.tsx']) {
    for (const m of strip(read(f)).matchAll(/track\('([a-z_]+)', \{([^}]*)\}/g)) {
      assert(!/price|currency|league_id/.test(m[2]), `${f}: ${m[1]} carries a price, currency or league id`);
    }
  }
});

// ═══ 7. page A — components/PaywallThreePlans.tsx and its paywall branch ═══
function loadThree() {
  const React = {
    createElement: (type, props, ...children) => ({ type, props: Object.assign({}, props || {}, { children: children.length <= 1 ? children[0] : children }) }),
    Fragment: 'Fragment',
  };
  return load('components/PaywallThreePlans.tsx', {
    react: Object.assign({ __esModule: true, default: React }, React),
    'react-native': { ActivityIndicator: 'ActivityIndicator', Pressable: 'Pressable', ScrollView: 'ScrollView', StyleSheet: { create: (x) => x }, View: 'View' },
    'react-native-safe-area-context': { SafeAreaView: 'SafeAreaView' },
    './chalkline/Text': { __esModule: true, default: 'ChalkText' },
    './chalkline': { Button: 'Button', Icon: 'Icon' },
    '../theme/chalkline': { chalk: tokens, ice: tokens, ink: tokens, radii: tokens, space: tokens },
    '../copy/monetization': copy,
  });
}
const THREE = {
  invitee: null, headline: 'H', body: null, inviteeBoard: false, otherLeagueLine: null,
  rows: [{ id: 'a', title: 'Fleeced Pro Annual', price: 'PA/year' }, { id: 'm', title: 'Fleeced Pro Monthly', price: 'PM/month' },
    { id: 'l', title: 'Fleeced League Pass', sub: 'Your whole league', price: 'LP/year' }],
  selectedId: 'a', onSelect() {}, freeLine: null, ctaLabel: 'Subscribe', onCta() {}, ctaLoading: false, ctaDisabled: false,
  statusSlot: null, loading: false, empty: false, dismissible: true, busy: false,
  onClose() {}, onRestore() {}, onTerms() {}, onPrivacy() {},
};

check('7a. [executed] page A: headline, the lead-in, the four bullets (mon.up.b1, b2, b3, mon.up.b4), three radio rows (prices in data-lg, the league row\'s "Your whole league"), one button, the four links; the free line only when passed', () => {
  const A = loadThree().default;
  let t = renderTree(A(THREE));
  const txt = textOf(t);
  for (const w of ['H', copy.MON['mon.pay.value'], copy.MON['mon.up.b1'], copy.MON['mon.pay.b2'], copy.MON['mon.pay.b3'], copy.MON['mon.up.b4'],
    'Not now', 'Restore purchases', 'Terms of Use', 'Privacy Policy']) assert(txt.includes(w), `A says ${w}`);
  const rows = findAll(t, (x) => x.props.accessibilityRole === 'radio');
  eq(rows.length, 3, 'three radio rows');
  eq(findAll(t, (x) => x.props.accessibilityRole === 'radiogroup').length, 1, 'a radiogroup');
  eq(JSON.stringify(rows.map((r) => r.props.accessibilityState.selected)), '[true,false,false]', 'selection');
  const league = byId(t, 'paywall-plan-l');
  assert(textOf(league).includes('Fleeced League Pass') && textOf(league).includes('Your whole league'), 'league row');
  eq(league.props.accessibilityLabel, 'Fleeced League Pass. Your whole league. LP/year.', 'league row label');
  for (const r of rows) eq(findAll(r, (x) => x.type === 'ChalkText' && x.props.variant === 'dataLg').length, 1, `${r.props.testID}: the price is data-lg`);
  eq(findAll(t, (x) => x.type === 'Button').length, 1, 'one button');
  assert(!/free/i.test(txt), 'paid state: no "free"');
  t = renderTree(A(Object.assign({}, THREE, { freeLine: 'FREE-LINE' })));
  eq(textOf(byId(t, 'paywall-three-plans-free-line')), 'FREE-LINE', 'the free line as passed');
});

check('7b. [shape] page A omits, by D-290, the disclosure, mon.lock.free, the Founding GMs block (still off by D-293), the per-month sub line and the league pass link; the Founder comparison only as the paywall passes it (D-293: no window, date or price logic of its own); no purchase, restore or query of its own', () => {
  const s = strip(read('components/PaywallThreePlans.tsx'));
  for (const [re, what] of [
    [/disclosure|paywall-disclosure/, 'the disclosure() billing sentence'],
    [/mon\.lock\.free/, 'mon.lock.free'],
    [/mon\.club|mon\.pay\.founder\.(?!keep')|FOUNDER_TAG|FOUNDER_LINES|paywall-club|Founding|flare/, 'the Founding GMs block (the keep line aside)'],
    [/Keep this price|stays active|may lose|switch plans|subscribe by|new members pay/i, 'a Founding GMs line written inline'],
    [/founderComparison\(|clubWindowOpen|closes_at|toLocaleDateString|scheduled_us_price|Date\(/, 'its own window, date or scheduled-price logic'],
    [/annualSub|annualSubLine|per.?month/i, 'the annual per-month sub line'],
    [/LeaguePassPaywallEntry|mon\.lp\.entry/, 'the league pass link'],
    [/purchasePackage|restorePurchases|useQuery|api\/purchases|api\/billing/, 'a purchase, restore or request'],
    [/FeedbackFAB/, 'a FeedbackFAB'],
  ]) assert(!re.test(s), `A renders ${what}`);
  assert(!/[$€£]\d/.test(s.replace(/\$\{/g, '')), 'no price literal');
  assert(/D-290/.test(read('components/PaywallThreePlans.tsx')) && /disclosure\(\)/.test(read('components/PaywallThreePlans.tsx')), 'the omission is recorded by decision in the header');
  const p = strip(read('screens/PaywallScreen.tsx'));
  assert(/if \(upsell\.threePlans \|\| \(upsell\.flags\.plans && configQuery\.isLoading\)\) \{/.test(p), 'A only while its flag is on');
  assert(/const freeLine = leagueOn\s*\? \(upsell\.league\.freeMonth === true && leaguePrice \? trialLine\('annual', leaguePrice\) : null\)\s*: \(eligible && selected \? trialLine\(selected\.period, selected\.price\) : null\);/.test(p),
    'the free line: the league row on === true, a Pro row on StoreKit eligibility');
  assert(/navigation\.navigate\('LeaguePass', \{ source: UPSELL_SOURCE\.plans \}\);/.test(p), 'the league row opens LeaguePass');
  assert(/headline=\{headlineFor\(source, kind\)\}/.test(p) && /body=\{body\}/.test(p) && /otherLeagueLine=\{<LeaguePassOtherLeagueLine \/>\}/.test(p), 'the source lines and R26 stay');
  assert(/rows\.push\(\{ id: leagueId, title: LEAGUE_PLAN_TITLE, sub: MON\['mon\.up\.lp\.sub'\], price: pricePerPeriod\('annual', leaguePrice\) \}\);/.test(p), 'the league row from StoreKit / config');
  // D-293: page A gets the old paywall's comparison value, never for the league row.
  assert(/founderPair=\{leagueOn \? null : founderPair\}/.test(p), 'page A\'s rows: the shared value, null with the league row selected');
  eq((p.match(/founderPair=/g) || []).length, 1, 'one founderPair prop (page A only)');
  // D-293 round 2: the keep line, once, from the copy file, only with the pair.
  eq((s.match(/mon\.pay\.founder\./g) || []).length, 1, 'one Founding GMs line on page A');
  assert(/\{p\.founderPair \? \(\s*<ChalkText variant="bodySm" testID="paywall-three-plans-founder-keep">\s*\{MON\['mon\.pay\.founder\.keep'\]\}\s*<\/ChalkText>\s*\) : null\}/.test(s),
    'the keep line: MON[\'mon.pay.founder.keep\'], small dim text, only while founderPair is set');
  // The control paywall keeps its disclosure pins (check-paywall 12 and check-paywall-gate 4h run unchanged).
  eq((p.match(/testID="paywall-disclosure"/g) || []).length, 1, 'the control disclosure stays, once');
});

check('7c. text fits at 375 / 390 / 393 pt: each plan title beside a US price (11 glyphs) on one line in a plan row; the bullets on one line; a longer store price wraps the title, never overflows (the title shrinks, the price does not)', () => {
  // Advance widths (pt) measured 2026-11-30 from the app's own font files
  // (the design source's fonts/, the same TTFs as @expo-google-fonts) with
  // a cmap + hmtx reader, no kerning: Archivo SemiBold 16 / Regular 14,
  // IBM Plex Mono SemiBold 22 (13.2 per glyph). Display letter-spacing added.
  const TITLE = { 'Fleeced League Pass': 157.0, 'Fleeced Pro Monthly': 150.7, 'Fleeced Pro Annual': 143.7, 'Just me': 58.3, 'My league': 74.8 };
  const PRICE_US = 145.2; // "$99.99/year", "$24.99/year", "$4.99/month"
  const LONGEST_BULLET = 301.6; // "A trade deck that weighs your rankings and theirs"
  for (const screen of [375, 390, 393]) {
    const rowInner = screen - 2 * 16 - 2 * (12 + 1) - 8; // page padding, row padding + border, gap
    for (const [t, w] of Object.entries(TITLE)) assert(w + PRICE_US <= rowInner, `${screen}pt: "${t}" + price = ${w + PRICE_US} > ${rowInner}`);
    assert(LONGEST_BULLET <= screen - 2 * 16 - 16 - 8, `${screen}pt: the longest bullet wraps`);
  }
  for (const rel of ['components/PaywallThreePlans.tsx', 'screens/LeagueUpsellScreen.tsx']) {
    const s = strip(read(rel));
    assert(/planLeft: \{ flex: 1, minWidth: 0/.test(s) && /price: \{ flexShrink: 0, textAlign: 'right' \}/.test(s), `${rel}: the title shrinks, the price never does`);
  }
});

check('7c2. text fits at 375 / 390 / 393 / 402 pt: page A\'s two Founder rows (D-293), each label beside its value on one line; a longer label wraps, the value never does', () => {
  // Advance widths (pt) measured 2026-12-01 the same way as 7c, from the
  // installed Archivo Regular: labels at 13 (bodySm), the Founder price at
  // 14 (body), the scheduled price at 13 (bodySm). "Dec 31, 2027" is the
  // widest date the short US format can give.
  const ROWS = [
    ['Founder price', 80.0, '$24.99/year', 73.9],
    ['Founder price', 80.0, '$4.99/month', 78.9],
    ['New subscribers from Jan 2, 2027', 195.6, '$34.99/year', 68.7],
    ['New subscribers from Jan 2, 2027', 195.6, '$6.99/month', 73.5],
    ['New subscribers from Dec 31, 2027', 204.2, '$34.99/month', 80.7],
  ];
  for (const screen of [375, 390, 393, 402]) {
    const rowInner = screen - 2 * 16 - 8; // page padding, gap (the rows have no side padding)
    for (const [l, lw, v, vw] of ROWS) assert(lw + vw <= rowInner, `${screen}pt: "${l}" + "${v}" = ${lw + vw} > ${rowInner}`);
  }
  // D-293 round 2: the keep line (Archivo Regular 13, 366.4 pt) wraps to two
  // lines at 375, 390 and 393, and fits one line at 402 (370 pt wide). It is
  // a plain wrapping text: never more than two lines, never clipped.
  const KEEP = 366.4;
  const wraps = [375, 390, 393, 402].filter((w) => KEEP > w - 2 * 16);
  eq(wraps.join(), '375,390,393', 'the keep line wraps at these widths (recorded)');
  for (const w of [375, 390, 393, 402]) assert(KEEP <= 2 * (w - 2 * 16), `${w}pt: the keep line needs more than two lines`);
  const s = strip(read('components/PaywallThreePlans.tsx'));
  assert(!/founder-keep"[^>]*numberOfLines/.test(s), 'the keep line is never clamped');
  assert(/kvLabel: \{ flex: 1, minWidth: 0 \}/.test(s) && /kvValue: \{ flexShrink: 0, textAlign: 'right' \}/.test(s), 'the label shrinks, the value never does');
});

check('7d. [executed] page A\'s Founder rows (D-293): under the plan rows, above the free line; two label/value rows with a hairline each; the value is never data-lg (the plan rows keep the largest price); the scheduled price dim and struck through; one accessible element with the old paywall\'s label; no Founding GMs block; with no pair, nothing and no gap', () => {
  const A = loadThree().default;
  const pair = { founderPrice: '$24.99/year', date: 'Jan 2, 2027', nextPrice: '$34.99/year' };
  const t = renderTree(A(Object.assign({}, THREE, { founderPair: pair, freeLine: 'FREE-LINE' })));
  const cmp = byId(t, 'paywall-founder-comparison');
  assert(cmp, 'the rows render');
  eq(cmp.props.accessible, true, 'one accessible element');
  eq(cmp.props.accessibilityLabel, 'Founder price: $24.99/year. New subscribers from Jan 2, 2027: $34.99/year.', 'the old paywall\'s spoken label');
  eq(cmp.props.accessibilityLabel, copy.founderComparisonA11y(pair.founderPrice, pair.date, pair.nextPrice), 'built by the shared helper');
  const rows = findAll(cmp, (x) => x.type === 'View' && x.props.style && x.props.style.borderTopWidth === 1);
  eq(rows.length, 2, 'two rows, a hairline above each');
  for (const r of rows) {
    eq(r.props.style.flexDirection, 'row', 'label and value side by side');
    eq(!!r.props.accessible, false, 'the rows are not read one by one');
  }
  const cells = (r) => findAll(r, (x) => x.type === 'ChalkText');
  const [l1, v1] = cells(rows[0]);
  const [l2, v2] = cells(rows[1]);
  eq(JSON.stringify([textOf(l1), textOf(v1), textOf(l2), textOf(v2)]),
    JSON.stringify(['Founder price', '$24.99/year', 'New subscribers from Jan 2, 2027', '$34.99/year']), 'the two labels and the two prices, in that order');
  for (const l of [l1, l2]) eq(l.props.variant, 'bodySm', 'labels in the small dim text');
  for (const v of [v1, v2]) assert(v.props.variant !== 'dataLg' && v.props.variant !== 'display', 'a value is not the largest price text');
  eq(findAll(t, (x) => x.type === 'ChalkText' && x.props.variant === 'dataLg').length, 3, 'data-lg only in the three plan rows');
  const st = [].concat(v2.props.style).reduce((a, x) => Object.assign(a, x), {});
  eq(st.textDecorationLine, 'line-through', 'the scheduled price is struck through');
  eq(st.color, tokens.dim, 'the scheduled price is dim');
  // The fake theme answers 1 for every token, so read which one it is.
  assert(/scheduledPrice: \{ color: chalk\.dim, textDecorationLine: 'line-through' \}/.test(strip(read('components/PaywallThreePlans.tsx'))),
    'the scheduled price uses the old paywall\'s style (chalk.dim, line-through)');
  const fst = [].concat(v1.props.style || []).reduce((a, x) => Object.assign(a, x), {});
  assert(fst.textDecorationLine !== 'line-through', 'the Founder price is not struck through');
  // Order inside the group: plan rows, the comparison, the free line, the button.
  const group = byId(t, 'paywall-three-plans');
  const kids = [].concat(group.props.children).flat(Infinity).filter((x) => x && typeof x === 'object');
  const at = (pred) => kids.findIndex(pred);
  const iPlans = at((x) => x.props.accessibilityRole === 'radiogroup');
  const iCmp = at((x) => x.props.testID === 'paywall-founder-comparison');
  const iFree = at((x) => x.props.testID === 'paywall-three-plans-free-line');
  assert(iPlans >= 0 && iPlans < iCmp && iCmp < iFree, `order: plans ${iPlans}, rows ${iCmp}, free line ${iFree}`);
  // The Founding GMs block stays off page A.
  const txt = textOf(t);
  for (const w of [copy.FOUNDER_TAG, copy.MON['mon.club.join'], copy.MON['mon.pay.founder.price'], copy.MON['mon.pay.founder.new'],
    copy.MON['mon.pay.founder.lapse']]) assert(!txt.includes(w), `page A shows "${w}"`);
  // D-293 round 2: the keep line, verbatim, small dim text, its own element
  // right after the pair (read after it, not folded into its label).
  const keep = byId(t, 'paywall-three-plans-founder-keep');
  assert(keep, 'the keep line renders with the pair');
  eq(textOf(keep), copy.MON['mon.pay.founder.keep'], 'the keep line is mon.pay.founder.keep');
  eq(textOf(keep), 'Keep this price on your plan while your subscription stays active.', 'the keep line verbatim');
  eq(keep.props.variant, 'bodySm', 'small dim text, as the old block\'s lines');
  assert(!keep.props.style && !keep.props.numberOfLines, 'no style override, no clamp');
  assert(!textOf(cmp).includes(copy.MON['mon.pay.founder.keep']), 'the keep line is not inside the pair');
  eq(txt.split(copy.MON['mon.pay.founder.keep']).length - 1, 1, 'the keep line once');
  const iKeep = at((x) => x.props.testID === 'paywall-three-plans-founder-keep');
  eq(iKeep, iCmp + 1, 'the keep line directly under the rows');
  assert(iKeep < iFree, 'the keep line above the free line');
  // No pair: no element and nothing in its place.
  const none = JSON.stringify(renderTree(A(Object.assign({}, THREE, { founderPair: null }))));
  eq(none, JSON.stringify(renderTree(A(THREE))), 'null renders exactly what no pair renders');
  assert(!none.includes('paywall-founder-comparison'), 'no rows');
  assert(!none.includes('paywall-three-plans-founder-keep') && !none.includes(copy.MON['mon.pay.founder.keep']), 'no keep line without the rows');
  for (const patch of [{ freeLine: 'FREE-LINE' }, { selectedId: 'l' }, { loading: true }, { statusSlot: 'STATUS' }]) {
    const other = JSON.stringify(renderTree(A(Object.assign({}, THREE, { founderPair: null }, patch))));
    assert(!other.includes('paywall-three-plans-founder-keep'), `no keep line without the rows (${Object.keys(patch)[0]})`);
  }
});

check('7e. [shape + executed] one source for the comparison\'s words and date (D-293): the labels and the spoken label come from copy/monetization helpers that give the old paywall\'s words verbatim; neither layout spells them; the date is formatted once, in PaywallScreen, and both layouts read the same founderPair', () => {
  eq(copy.FOUNDER_PRICE_LABEL, 'Founder price', 'label 1 verbatim');
  eq(copy.newSubscribersLabel('Jan 2, 2027'), 'New subscribers from Jan 2, 2027', 'label 2 verbatim');
  eq(copy.founderComparisonA11y('A', 'D', 'B'), 'Founder price: A. New subscribers from D: B.', 'the spoken label verbatim');
  for (const rel of ['screens/PaywallScreen.tsx', 'components/PaywallThreePlans.tsx']) {
    const s = strip(read(rel));
    assert(!/Founder price|New subscribers/.test(s), `${rel} spells a label itself`);
    for (const h of ['FOUNDER_PRICE_LABEL', 'newSubscribersLabel(', 'founderComparisonA11y(']) assert(s.includes(h), `${rel} does not use ${h}`);
  }
  const p = strip(read('screens/PaywallScreen.tsx'));
  eq((p.match(/toLocaleDateString/g) || []).length, 1, 'the date formatted once');
  assert(/const founderPair: FounderPair \| null = selected && nextPrice && nextDate/.test(p), 'one founderPair from the selected plan, the comparison and the date');
  assert(/\{founderPair \? \(\s*<View\s+style=\{styles\.pricePair\}/.test(p), 'the old paywall\'s pair reads founderPair');
  eq((p.match(/founderComparison\(/g) || []).length, 1, 'founderComparison called once');
});

// ═══ 8. the default flow, EXECUTED: the real PaywallScreen + the real ═════
// state/leagueUpsell under a small fake React (hooks keep their state across
// renders; effects run after each render when their deps change), with the
// four flags from a map. D-292: page A shuts out none of the others.
function fakeReact() {
  const slots = [];
  let i = 0;
  let dirty = false;
  const effects = [];
  const same = (a, b) => !!a && !!b && a.length === b.length && a.every((x, k) => Object.is(x, b[k]));
  const R = {
    createElement: (type, props, ...children) => ({ type, props: Object.assign({}, props || {}, { children: children.length <= 1 ? children[0] : children }) }),
    Fragment: 'Fragment',
    useState(init) {
      const k = i++;
      if (!(k in slots)) slots[k] = { v: typeof init === 'function' ? init() : init };
      const s = slots[k];
      return [s.v, (x) => { const nv = typeof x === 'function' ? x(s.v) : x; if (!Object.is(nv, s.v)) { s.v = nv; dirty = true; } }];
    },
    useRef(v) { const k = i++; if (!(k in slots)) slots[k] = { current: v }; return slots[k]; },
    useMemo(fn, deps) {
      const k = i++;
      if (slots[k] && same(slots[k].deps, deps)) return slots[k].v;
      slots[k] = { v: fn(), deps };
      return slots[k].v;
    },
    useCallback(fn, deps) { return R.useMemo(() => fn, deps); },
    useEffect(fn, deps) {
      const k = i++;
      if (slots[k] && deps && same(slots[k].deps, deps)) return;
      slots[k] = { deps };
      effects.push(fn);
    },
  };
  R.render = (Comp, props) => {
    for (let n = 0; n < 20; n += 1) {
      i = 0;
      dirty = false;
      const out = Comp(props);
      for (const fn of effects.splice(0)) fn();
      if (!dirty) return out;
    }
    throw new Error('render loop');
  };
  return R;
}

const CONFIG = {
  enabled: true,
  dismissible: true,
  products: [
    { product_id: 'ftf_pro_annual', period: 'annual', display_price: '$24.99' },
    { product_id: 'ftf_pro_monthly', period: 'monthly', display_price: '$4.99' },
  ],
  league_pass: { offering: 'league', products: [{ product_id: 'ftf_league_annual', display_price: '$99.99' }] },
};
const DEFAULT_FLAGS = { 'monetize.paywall': true, 'monetize.league_pass': true,
  'monetize.lp_upsell_plans': true, 'monetize.lp_upsell_who': true, 'monetize.lp_upsell_free': true, 'monetize.lp_upsell_after': true };

// `choice` is what the step page (B or C) answers: 'pro' | 'league' | null (a close).
// `founder` adds the club window's data (D-293): the config's `closes_at`
// and scheduled prices (`scheduled: 'none'` leaves them out), and StoreKit
// packages in USD at the Founder price (`storekit: 'none'` leaves that out).
const FOUNDER_CONFIG = (closesAt, scheduled) => Object.assign({}, CONFIG, {
  club: { closes_at: closesAt },
  products: CONFIG.products.map((p) => Object.assign({}, p, scheduled ? { scheduled_us_price: p.period === 'annual' ? '$34.99' : '$6.99' } : {})),
});
function mountDefault({ flags = {}, leagueFree = false, leagues = [{ league_id: 'L1' }], storage = makeStorage(),
  choice = 'pro', club = false, welcome = false, founder = null } = {}) {
  const F = Object.assign({}, DEFAULT_FLAGS, flags);
  const React = fakeReact();
  const queries = [];
  const events = [];
  const buys = [];
  const calls = [];
  const state = { user: { user_id: 'u1' }, leagues, isDemo: false, invitedBy: null, invitedLeagueName: null };
  const useSession = (sel) => sel(state);
  useSession.getState = () => state;
  const ent = { refresh: async () => {}, noteCustomerInfo() {}, loaded: true, sources: [], leaguePasses: [] };
  const purchases = {
    activeProFrom: () => null, checkIntroEligibility: async () => ({}), currentIdentityUserId: () => 'u1', getOfferings: async () => null,
    getLeagueOffering: async () => null, hasProEntitlement: () => true, isIdentityReady: () => true, isPaymentPending: () => false,
    isUserCancelled: () => false, onIdentityChange: () => () => {},
    purchasePackage: async (pkg) => { buys.push(pkg.product.identifier); return { customerInfo: {} }; },
    PurchaseIdentityError: class PurchaseIdentityError extends Error {}, purchasesReady: () => true,
    restorePurchases: async () => ({}), whenIdentityReady: async () => {},
  };
  const usd = (price) => (founder && founder.storekit !== 'none' ? { price, currencyCode: 'USD' } : {});
  const DATA = {
    'paywall-config': founder ? FOUNDER_CONFIG(founder.closesAt || FUTURE, founder.scheduled !== 'none') : CONFIG,
    'paywall-offerings': { current: { availablePackages: [
      { identifier: '$rc_annual', product: Object.assign({ identifier: 'ftf_pro_annual', priceString: '$24.99' }, usd(24.99)) },
      { identifier: '$rc_monthly', product: Object.assign({ identifier: 'ftf_pro_monthly', priceString: '$4.99' }, usd(4.99)) }] } },
    'paywall-intro-eligibility': {},
    'league-upsell-offering': { availablePackages: [{ product: { identifier: 'ftf_league_annual', priceString: '$99.99' } }] },
    'league-upsell-eligibility': { ftf_league_annual: leagueFree },
  };
  const useQuery = ({ queryKey, enabled }) => {
    if (enabled === false) return { isLoading: false, data: undefined };
    if (!queries.includes(queryKey[0])) queries.push(queryKey[0]);
    return { isLoading: false, data: DATA[queryKey[0]] };
  };
  const useFlag = (k) => !!F[k];
  const subSession = { customerInfoApplies: () => true, purchasesIdentityTarget: () => 'u1', subscriptionSessionState: () => 'verified' };
  const stateMod = load('state/leagueUpsell.ts', {
    '@react-native-async-storage/async-storage': storage,
    '@tanstack/react-query': { useQuery },
    '../api/purchases': purchases,
    './useEntitlements': { useEntitlements: (sel) => sel(ent) },
    './useFeatureFlags': { useFlag },
    './useSession': { useSession },
    './subscriptionSession': subSession,
    '../utils/leagueUpsell': up,
  });
  const nav = {
    canGoBack: () => true,
    goBack() { calls.push(['goBack']); },
    navigate(name, params) {
      calls.push(['navigate', name, params]);
      if (name === 'LeagueUpsell') {
        // The step page: mounts, the user answers, it closes.
        setTimeout(() => {
          stateMod.upsellStepMounted();
          if (choice) stateMod.chooseUpsell(choice);
          stateMod.upsellStepGone();
        }, 0);
      }
    },
    replace(name, params) { calls.push(['replace', name, params]); },
    setOptions() {},
  };
  const Paywall = load('screens/PaywallScreen.tsx', {
    react: Object.assign({ __esModule: true, default: React }, React),
    'react-native': {
      ActivityIndicator: 'ActivityIndicator', Linking: { openURL() {} }, Pressable: 'Pressable', ScrollView: 'ScrollView',
      StyleSheet: { create: (x) => x }, useWindowDimensions: () => ({ height: 800, width: 390 }), View: 'View',
    },
    'react-native-safe-area-context': { SafeAreaView: 'SafeAreaView' },
    '@tanstack/react-query': { useQuery },
    '../components/chalkline/Text': { __esModule: true, default: 'ChalkText' },
    '../components/chalkline': { Button: 'Button', Icon: 'Icon' },
    '../theme/chalkline': { chalk: tokens, flare: tokens, ice: tokens, ink: tokens, radii: tokens, space: tokens },
    '../api/client': { getBaseUrl: () => 'https://api.test' },
    '../api/billing': { getPaywallConfig: async () => CONFIG },
    '../api/purchases': purchases,
    '../state/useEntitlements': { useEntitlements: (sel) => sel(ent) },
    '../state/useFeatureFlags': { useFlag },
    '../state/useSession': { useSession, syncPurchasesIdentity() {} },
    '../state/subscriptionSession': subSession,
    '../state/usePaywallGate': { isUnverifiedSession: () => false, verifyThenReturn: () => { calls.push(['verify']); } },
    '../api/events': { track: (name, props) => { events.push([name, props]); } },
    './FounderWelcomeScreen': { claimFounderWelcome: async () => welcome, clubWindowOpen: () => club },
    '../components/LeaguePassRows': { LeaguePassOtherLeagueLine: 'LeaguePassOtherLeagueLine', LeaguePassPaywallEntry: 'LeaguePassPaywallEntry' },
    '../state/leagueUpsell': stateMod,
    '../utils/leagueUpsell': up,
    '../components/PaywallThreePlans': { __esModule: true, default: 'PaywallThreePlans' },
    '../copy/monetization': copy,
  }).default;
  const props = { navigation: nav, route: { params: { source: 'settings' } } };
  const m = { storage, queries, events, buys, calls, tree: null };
  m.render = () => { m.tree = React.render(Paywall, props); return m.tree; };
  m.render();
  m.isA = () => !!m.tree && m.tree.type === 'PaywallThreePlans';
  // A tap on the page's one button (page A's, or the old paywall's).
  m.tap = () => {
    if (m.isA()) return m.tree.props.onCta();
    const btn = byId(m.tree, 'paywall-purchase-cta');
    assert(btn, 'the old paywall\'s purchase button');
    return btn.props.onPress();
  };
  m.purchaseSources = (ev) => events.filter(([n]) => n === ev).map(([, p]) => p.source);
  m.steps = () => calls.filter(([k, n]) => k === 'navigate' && n === 'LeagueUpsell').map(([, , p]) => p.page);
  m.replaced = (name) => calls.filter(([k, n]) => k === 'replace' && n === name).map(([, , p]) => p);
  m.claimed = () => [...storage.m.keys()].sort();
  return m;
}
const settle = (ms = 650) => new Promise((r) => setTimeout(r, ms));

check('8a. [executed] the default flow, no league free month: page A renders; a tap on a Pro plan opens B; "Just me" buys that plan with no second tap, source upsell_who; no D after B; the paywall closes', async () => {
  const m = mountDefault();
  assert(m.isA(), 'page A is the paywall');
  eq(JSON.stringify(m.tree.props.rows.map((r) => [r.title, r.price])),
    JSON.stringify([['Fleeced Pro Annual', '$24.99/year'], ['Fleeced Pro Monthly', '$4.99/month'], ['Fleeced League Pass', '$99.99/year']]),
    'three rows: title, length and price each');
  m.tap();
  await settle();
  eq(JSON.stringify(m.steps()), '["who"]', 'B at the tap');
  eq(JSON.stringify(m.buys), '["ftf_pro_annual"]', 'one purchase, the selected plan, no second tap');
  eq(JSON.stringify(m.purchaseSources('paywall_purchase_initiated')), '["upsell_who"]', 'initiated carries B');
  eq(JSON.stringify(m.purchaseSources('paywall_purchase_completed')), '["upsell_who"]', 'completed carries B');
  eq(m.replaced('LeagueUpsell').length, 0, 'no D after B');
  eq(JSON.stringify(m.claimed()), '["ftf_lp_upsell_who_shown_u1"]', 'D not claimed');
  assert(m.calls.some(([k]) => k === 'goBack'), 'the paywall closes');
});

check('8b. [executed] the default flow with the league free month confirmed: A, then C at the tap; "Continue with" buys the plan, source upsell_free; no D after C', async () => {
  const m = mountDefault({ leagueFree: true });
  assert(m.isA(), 'page A');
  assert(m.tree.props.rows.length === 3, 'three rows');
  m.tap();
  await settle();
  eq(JSON.stringify(m.steps()), '["free"]', 'C, not B');
  eq(JSON.stringify(m.buys), '["ftf_pro_annual"]', 'the purchase');
  eq(JSON.stringify(m.purchaseSources('paywall_purchase_completed')), '["upsell_free"]', 'source upsell_free');
  eq(m.replaced('LeagueUpsell').length, 0, 'no D after C');
  eq(JSON.stringify(m.claimed()), '["ftf_lp_upsell_free_shown_u1"]', 'only C claimed');
});

check('8c. [executed] A then D: with B and C already used, a Pro purchase from page A keeps the entry source and ends on D (once per user); with the club open, the welcome first, D as its `then`', async () => {
  const storage = makeStorage();
  storage.m.set('ftf_lp_upsell_who_shown_u1', '1');
  let m = mountDefault({ storage });
  m.tap();
  await settle(80);
  eq(m.steps().length, 0, 'no step (B already shown to this user)');
  eq(JSON.stringify(m.purchaseSources('paywall_purchase_completed')), '["settings"]', 'a Pro purchase straight from A carries the entry point');
  eq(JSON.stringify(m.replaced('LeagueUpsell')), JSON.stringify([{ page: 'after', source: 'settings', leaguePrice: '$99.99' }]), 'D replaces the paywall');
  m = mountDefault({ storage });
  m.tap();
  await settle(80);
  eq(m.replaced('LeagueUpsell').length, 0, 'D once per user');
  const s2 = makeStorage();
  s2.m.set('ftf_lp_upsell_who_shown_u1', '1');
  m = mountDefault({ storage: s2, club: true, welcome: true });
  m.tap();
  await settle(80);
  const w = m.replaced('FounderWelcome');
  eq(w.length, 1, 'the welcome');
  eq(JSON.stringify(w[0].then), JSON.stringify({ page: 'after', source: 'settings', leaguePrice: '$99.99' }), 'D after the welcome');
  eq(m.replaced('LeagueUpsell').length, 0, 'not D directly');
  m = mountDefault({ flags: { 'monetize.lp_upsell_who': false, 'monetize.lp_upsell_free': false } });
  m.tap();
  await settle(80);
  eq(m.replaced('LeagueUpsell').length, 1, 'A with D only: D');
});

check('8d. [executed] D is suppressed for the rest of a visit in which B showed, even after B was closed and the plan bought on a second tap', async () => {
  const m = mountDefault({ choice: null });
  m.tap();
  await settle();
  eq(JSON.stringify(m.steps()), '["who"]', 'B');
  eq(m.buys.length, 0, 'closed: nothing bought');
  m.render();
  m.tap();
  await settle(80);
  eq(m.steps().length, 1, 'no B twice');
  eq(JSON.stringify(m.buys), '["ftf_pro_annual"]', 'bought on the second tap');
  eq(JSON.stringify(m.purchaseSources('paywall_purchase_completed')), '["settings"]', 'no page led to this purchase');
  eq(m.replaced('LeagueUpsell').length, 0, 'no D in a visit where B showed');
});

check('8e. [executed] the league paths: A\'s league row goes straight to the league pass page (source upsell_plans, no B or C, nothing claimed or bought); B\'s "My league" opens it with upsell_who', async () => {
  let m = mountDefault({ leagueFree: true });
  m.tree.props.onSelect('ftf_league_annual');
  m.render();
  eq(m.tree.props.selectedId, 'ftf_league_annual', 'the league row selected');
  m.tap();
  await settle(80);
  eq(JSON.stringify(m.calls.filter(([k]) => k === 'navigate')), JSON.stringify([['navigate', 'LeaguePass', { source: 'upsell_plans' }]]), 'straight to LeaguePass');
  eq(m.buys.length + m.claimed().length, 0, 'nothing bought or claimed');
  m = mountDefault({ choice: 'league' });
  m.tap();
  await settle();
  eq(JSON.stringify(m.calls.filter(([k, n]) => k === 'navigate' && n === 'LeaguePass')), JSON.stringify([['navigate', 'LeaguePass', { source: 'upsell_who' }]]), 'B → LeaguePass');
  eq(m.buys.length, 0, 'nothing bought');
});

check('8f. [executed] each flag alone is its page\'s off switch: A off → the old paywall, B still at its tap; B off → no step, D; C off → B even with the free month; D off → no D', async () => {
  let m = mountDefault({ flags: { 'monetize.lp_upsell_plans': false } });
  assert(!m.isA() && m.tree && m.tree.props.testID === 'paywall-screen', 'A off: the old paywall');
  m.tap();
  await settle();
  eq(JSON.stringify(m.steps()), '["who"]', 'A off: B at the old paywall\'s tap');
  m = mountDefault({ flags: { 'monetize.lp_upsell_who': false } });
  m.tap();
  await settle(80);
  eq(m.steps().length, 0, 'B off: no step');
  eq(m.replaced('LeagueUpsell').length, 1, 'B off: D');
  m = mountDefault({ flags: { 'monetize.lp_upsell_free': false }, leagueFree: true });
  m.tap();
  await settle();
  eq(JSON.stringify(m.steps()), '["who"]', 'C off: B');
  const s = makeStorage();
  s.m.set('ftf_lp_upsell_who_shown_u1', '1');
  m = mountDefault({ flags: { 'monetize.lp_upsell_after': false }, storage: s });
  m.tap();
  await settle(80);
  eq(m.replaced('LeagueUpsell').length, 0, 'D off: no D');
  eq(m.claimed().join(), 'ftf_lp_upsell_who_shown_u1', 'D off: not claimed');
});

check('8g. [executed] the old paywall stays, unchanged, with all four flags off or when the shared gate is closed: its layout, no upsell request, no claim, the entry source, no step, no D', async () => {
  const off = { 'monetize.lp_upsell_plans': false, 'monetize.lp_upsell_who': false, 'monetize.lp_upsell_free': false, 'monetize.lp_upsell_after': false };
  for (const [name, opts] of [['all four off', { flags: off, leagueFree: true }], ['gate closed (no league)', { leagues: [], leagueFree: true }]]) {
    const m = mountDefault(opts);
    assert(!m.isA() && m.tree.props.testID === 'paywall-screen', `${name}: the old paywall`);
    assert(!m.queries.some((q) => q.startsWith('league-upsell')), `${name}: no upsell request (${m.queries.join()})`);
    m.tap();
    await settle(80);
    eq(m.steps().length + m.replaced('LeagueUpsell').length, 0, `${name}: no page`);
    eq(m.claimed().length, 0, `${name}: nothing claimed`);
    eq(JSON.stringify(m.purchaseSources('paywall_purchase_completed')), '["settings"]', `${name}: the entry source`);
    assert(m.calls.some(([k]) => k === 'goBack'), `${name}: closes as today`);
  }
});

check('8h. [executed] page A\'s Founder rows follow the old paywall\'s conditions (D-293): in the club window with a scheduled price, for the selected Pro plan (Annual, then Monthly); none for the league row, outside the window, past the cut-off, or with no comparison; the old paywall shows the same labels, prices and spoken label', async () => {
  const ANNUAL = { founderPrice: '$24.99/year', date: 'Dec 1, 2027', nextPrice: '$34.99/year' };
  const MONTHLY = { founderPrice: '$4.99/month', date: 'Dec 1, 2027', nextPrice: '$6.99/month' };
  const A = loadThree().default;
  // The real page A rendered from the props the real paywall passes: the
  // keep line must follow the rows (D-293 round 2).
  const keepShown = (m) => !!byId(renderTree(A(m.tree.props)), 'paywall-three-plans-founder-keep');
  const pairOf = (m) => {
    const pair = m.tree.props.founderPair;
    eq(keepShown(m), !!pair, 'the keep line exactly when the rows show');
    return JSON.stringify(pair === undefined ? 'missing' : pair);
  };
  let m = mountDefault({ club: true, founder: {} });
  assert(m.isA(), 'page A');
  eq(pairOf(m), JSON.stringify(ANNUAL), 'window open, Annual selected');
  m.tree.props.onSelect('ftf_pro_monthly');
  m.render();
  eq(pairOf(m), JSON.stringify(MONTHLY), 'Monthly selected: the rows follow');
  m.tree.props.onSelect('ftf_league_annual');
  m.render();
  eq(m.tree.props.selectedId, 'ftf_league_annual', 'the league row selected');
  eq(pairOf(m), 'null', 'the league row: no rows');
  m.tree.props.onSelect('ftf_pro_annual');
  m.render();
  eq(pairOf(m), JSON.stringify(ANNUAL), 'back on Annual: the rows again');
  m = mountDefault({ club: false, founder: {} });
  eq(pairOf(m), 'null', 'window closed: no rows');
  m = mountDefault({ club: true, founder: { closesAt: PAST } });
  eq(pairOf(m), 'null', 'past the cut-off: no rows');
  m = mountDefault({ club: true, founder: { scheduled: 'none' } });
  eq(pairOf(m), 'null', 'founderComparison null (no scheduled price): no rows');
  m = mountDefault({ club: true, founder: { storekit: 'none' } });
  eq(pairOf(m), 'null', 'founderComparison null (no StoreKit USD price): no rows');
  // The old paywall, same data: its pair says what page A's rows say.
  const old = mountDefault({ club: true, founder: {}, flags: { 'monetize.lp_upsell_plans': false } });
  assert(!old.isA(), 'the old paywall');
  const cmp = byId(old.tree, 'paywall-founder-comparison');
  assert(cmp, 'the old paywall\'s comparison');
  eq(cmp.props.accessibilityLabel, copy.founderComparisonA11y(ANNUAL.founderPrice, ANNUAL.date, ANNUAL.nextPrice), 'the same prices, date and words as page A');
  eq(cmp.props.accessibilityLabel, 'Founder price: $24.99/year. New subscribers from Dec 1, 2027: $34.99/year.', 'the old paywall\'s spoken label, verbatim');
  // What the old pair SHOWS: its two labels and two prices, read from the
  // rendered text, the same words and values as page A's rows (7d renders
  // those from the same helpers). Order on screen: the scheduled pair, then
  // the Founder pair.
  const shown = findAll(cmp, (x) => x.type === 'ChalkText').map((x) => textOf(x));
  eq(JSON.stringify(shown), JSON.stringify([copy.newSubscribersLabel(ANNUAL.date), ANNUAL.nextPrice, copy.FOUNDER_PRICE_LABEL, ANNUAL.founderPrice]),
    'the old pair\'s labels and prices');
  eq(JSON.stringify(shown), JSON.stringify(['New subscribers from Dec 1, 2027', '$34.99/year', 'Founder price', '$24.99/year']), 'the old pair, verbatim');
  assert(byId(old.tree, 'paywall-club'), 'the old paywall keeps its Founding GMs block');
});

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
