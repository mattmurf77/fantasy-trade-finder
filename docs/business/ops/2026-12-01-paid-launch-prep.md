# Paid launch preparation and the App Store submission — 2026-12-01

**Status: not submitted.** Build 1.22.0 (204) is attached to version 1.22.0 in App Store
Connect. Apple's "Add for Review" check lists two missing items, both the owner's to
supply. Paid enforcement is still off in production.

The owner's instructions (2026-12-01): "merge them when ready" (pull requests 751, 752,
753); "Add founder pricing content for page A"; "I want you to get the app submitted";
"assign lifetime pro to all current app users"; and, for lifetime Pro per league,
"All leagues attached to any of these 12 users (exclude the test users ...)". Code was
written by subagents and reviewed in the main session.

All times UTC.

## What merged

| Time | Pull request | What | Server deploy |
|---|---|---|---|
| 19:43 | [#753](https://github.com/mattmurf77/fantasy-trade-finder/pull/753), `b9ff9e5b` | League pass upsell pages on by default (D-292) | success 19:45 |
| 20:04 | [#751](https://github.com/mattmurf77/fantasy-trade-finder/pull/751), `18c913ee` | `dev.review_account` on | success 20:05 |
| 20:10 | [#752](https://github.com/mattmurf77/fantasy-trade-finder/pull/752), `5e7b092e` | Experiment tool support for paywall tests (D-291) | success 20:11 |
| 22:28 | [#754](https://github.com/mattmurf77/fantasy-trade-finder/pull/754), `f1c4183f` | Page A: Founder price rows and the keep line (D-293) | none (app and docs only) |

Each was merged with `--match-head-commit` on thirteen green checks. 751 and 752 were
brought up to date with main first; the only conflicts were in notes files, and both
sides were kept.

## Production state, as read

- `GET /api/feature-flags` at 20:11: `dev.review_account` true; the four
  `monetize.lp_upsell_*` flags true; `monetize.paywall`, `monetize.league_pass` and
  `monetize.entitlements` true.
- `GET /api/admin/config` at about 22:10: `paywall_enforce_enabled` 0,
  `paywall_preview_pages` 1, `paywall_web_enforce_enabled` 0, `app_store_live` -1,
  `app_min_version` 0. So turn-on runbook step B6 has **not** been run: nothing is
  blocked, and a reviewer would not reach the subscriptions.
- Render, web service, setting names only (values were not read): no
  `LEAGUE_PASS_LEAGUE_ALLOWLIST`, so every league can buy a pass; no
  `REVIEW_ACCOUNT_NAMES`, so the review sign-in is still closed; `EXPERIMENT_SALT_KEY`
  is set.

## Lifetime Pro for existing users (turn-on runbook A6 and B5a)

`scripts/grant_lifetime_pro_existing_users.py` from a checkout identical to main, with
the read-only database connection and the bulk-grant admin route.

| Time | Run | Result |
|---|---|---|
| 22:08:00 | dry run | users rows 22, accounts rows 5; skipped 8 synthetic ids and 1 unverified entry user; 12 people; 0 already held perpetual Pro; would grant 12 |
| 22:08:18 | `--apply` | batch 1: granted 12, failed 0. `SUMMARY: sent 12; confirmed perpetual pro on read-back 12; failures 0` |
| 22:08:34 | dry run again | already hold perpetual Pro 12; would grant 0 |

No excludes were passed: the two-account review plan is gone, and the script skips
review ids by itself. The list of granted ids is kept outside the repository.

**B6 has not followed.** The runbook runs this grant immediately before enforcement
goes on. Accounts created between this run and B6 are not granted, so run the script
once more just before B6; it skips everyone already granted.

## Free league passes for the existing users' leagues

The owner asked for lifetime Pro per league for every league of the 12 granted users,
leaving out test users. The server already has an operator comp pass
(`POST /api/admin/league-pass/comp`, league-pass PRD R39): no buyer, a length in days.
There is no "forever" setting, so each pass is 36,500 days (about 100 years). A comp
pass covers every verified manager in that league, in that league only, including
people who join later, and it follows a Sleeper league into its next season.

A one-off script kept outside the repository read the leagues through a read-only
database connection and sent one request per league.

| Time | Run | Result |
|---|---|---|
| 22:35 | dry run | 12 users (16 ids with aliases); 18 leagues, all season 2026: 16 Sleeper, 1 ESPN, 1 MFL; 1 skipped as seeded test data (its id is not a platform id); none already held a pass; none is the App Review league; would comp 17 |
| 22:35 | apply | 17 created; active comp pass on read-back 17; not created 0 |

Note on each pass: `lifetime comp: league of an existing user at paid launch (owner
2026-12-01)`. The lists of ids and league names are kept outside the repository.

Checked the same hour: none of the 12 granted accounts is a review id or a synthetic
test id (the grant script had skipped 8 synthetic ids and 1 unverified entry user).

## Build 1.22.0 (204)

- From a clean detached checkout of `08fb2485`, whose tree is identical to the merge
  commit `f1c4183f`: `npm ci`, `npx tsc --noEmit` clean, `test:easignore` ok, all 214
  `tests/check-*.js` exit 0, `scripts/testid-lint.sh` OK.
- `eas build --profile production --platform ios --auto-submit --non-interactive`,
  started 22:16: build `1c32d7fb-58a5-40d2-b17b-37be3ca3712d`, finished; submission
  `e7268946-49da-41bc-93e8-3b48da086e9a` uploaded.
- App Store Connect, TestFlight, read at about 22:25: build 204, "Ready to Submit",
  in the internal group.
- What it carries since 203 (`0bead384`): the Win Now reasons (D-288), the Home tiles
  tidy (D-289), the review account's app side, the upsell pages on by default (D-290,
  D-292) and page A's Founder rows (D-293).

## App Store Connect, version 1.22.0

Changed in this session:

- **App Review notes:** the "preparation, not submitted" placeholder is replaced. The
  notes describe the three-plan purchase screen, the one-time step before Apple's
  sheet, the league pass path and the review account (3,962 of 4,000 characters).
- **The three subscriptions** (`ftf_pro_annual`, `ftf_pro_monthly`,
  `ftf_league_annual`): none had a review screenshot. Each now has one, and review
  notes with the new paths. The two Pro pictures are renders of the real page A
  component; the league pass picture is a simulator screenshot. A 786 x 1704 picture
  was refused for its dimensions; 1179 x 2556 and 1206 x 2622 were accepted.
- **Build:** 204 selected and saved.

Read, not changed: the description and keywords already leave out the cut features;
seven iPhone screenshots; categories Sports and Entertainment; age rating 16+; App
Privacy published; the Paid Apps agreement active; release set to manual; the
contact fields filled; "Sign-in required" ticked.

**"Add for Review" refused, with this list:**

1. Content Rights is not set up (App Information).
2. Sign-in information: User name and Password are empty.

Also open on the same pages: two new age-rating questions (Shared Location; Dating
and Relationships) are unanswered. Apple's banner says a new app needs them.

## Open

- **The owner:** the content rights answer and the two age-rating answers; the review
  sign-in name on Render (`REVIEW_ACCOUNT_NAMES`) and in App Store Connect; the word
  to run B6. The reviewing session does not type the sign-in name: it works as that
  account's password.
- **Then:** enter the answers, add the version and the subscription group for review,
  submit. The owner chose to submit as soon as 204 was ready and to test on a phone
  while Apple reviews.
- **Not run on any device:** the purchase checklist, the league pass checklist, the
  upsell checklist (`docs/plans/monetization/league-pass-upsell/scope.md` §3) and the
  review account's sign-in on the live server.
- **Not done:** B6 and B6a; `app_store_live` is unset.
