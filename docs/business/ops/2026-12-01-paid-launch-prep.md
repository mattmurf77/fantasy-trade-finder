# Paid launch preparation and the App Store submission — 2026-12-01

**Status: submitted to App Review** on 2026-12-02 at 03:51: version 1.22.0 (build 204),
the Fleeced Pro subscription group and the three subscriptions. All five items read
"Waiting for Review" when last read (2026-12-02 21:00). Paid enforcement has been on in
production since 2026-12-02 03:49:59. **One thing is owed, with a deadline:** the
2027-01-02 price rise is no longer scheduled in App Store Connect on either Pro plan
(see "Owed").

The sections from "What merged" to "App Store Connect, version 1.22.0" are the record
as it stood on 2026-12-01 at about 22:45, before the submission. What followed starts
at "The owner's answers and the review sign-in".

The owner's instructions (2026-12-01): "merge them when ready" (pull requests 751, 752,
753); "Add founder pricing content for page A"; "I want you to get the app submitted";
"assign lifetime pro to all current app users"; and, for lifetime Pro per league,
"All leagues attached to any of these 12 users (exclude the test users ...)". On
2026-12-02: "yes and yes", to adding the other countries' prices to the two Pro plans
and to turning paid enforcement on and then submitting. Code was written by subagents
and reviewed in the main session.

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

**B6 did not follow that day.** The runbook runs this grant immediately before
enforcement goes on, and accounts created between this run and B6 are not granted. So
the dry run was repeated just before B6 on 2026-12-02 (see "Turn-on and submission"):
nobody new.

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

Open at that point: those two items and the age-rating answers were the owner's, as
was the word to run B6. The owner had chosen to submit as soon as 204 was ready and to
test on a phone while Apple reviews.

## The owner's answers and the review sign-in

- **2026-12-01, about 22:55.** The owner's answers were entered and saved. Content
  rights: yes, the app shows third-party content and has the rights to it. Shared
  Location: no. Dating and Relationships: no. The rating stays 16+ and Apple's
  age-rating banner is gone. The review notes gained a THIRD-PARTY CONTENT section in
  the owner's words: Sleeper, ESPN and MFL team rosters and Dynasty Process player
  values, all pulled from public APIs (3,995 of 4,000 characters).
- **2026-12-02, 02:16.** The owner saved the review sign-in name on Render and in App
  Store Connect. Render lists `REVIEW_ACCOUNT_NAMES` among the setting names (the
  value was not read); "Environment updated" 02:16, deploy live 02:17 on `f1c4183`.
  In App Store Connect the sign-in fields are filled as the review-account runbook
  says. The session did not type the name, and it is not written in any file.

## The submission draft and the Pro plans' prices (2026-12-02)

"Add for Review" on version 1.22.0 at 02:17 made a draft submission holding the app
1.22.0 (204), the Fleeced Pro subscription group and League Pass Annual. The same
button on Fleeced Pro Annual and on Fleeced Pro Monthly was refused: "Unable to Add
for Review. You must add a subscription price."

The page shows only that sentence. The answer the page received from Apple names the
cause: `STATE_ERROR.IAP_SUBMISSION_NOT_ALLOWED_MISSING_PRICING_DATA`, the plan "is
missing UPFRONT pricing" for 174 territories, every country except the United States.

| | League Pass Annual | Fleeced Pro Annual | Fleeced Pro Monthly |
|---|---|---|---|
| Sold in | United States only | United States only | United States only |
| Starting price on file for | 175 countries | 1 country | 1 country |
| US price | $99.99 | $24.99 | $4.99 |
| Scheduled change | none | 2027-01-02: $34.99, existing subscribers kept at $24.99 | 2027-01-02: $6.99, existing subscribers kept at $4.99 |

So a plan sold in one country still needs a price on file for every country. The app
itself is stored the same way (a price for 175 countries, available in 1).

Asked for the go-ahead, the owner first wrote "The app is US only". That is true and
stays true, but it is not a yes to adding prices, so nothing was changed. Asked again
with Apple's error in hand, for the prices and for paid enforcement followed by the
submission, the owner wrote "yes and yes".

The fix is on Apple's page: the subscription, View all Subscription Pricing, Starting
Price, Edit Price, "Recalculate prices for all countries or regions", United States
at the same price, Confirm. Apple fills in the other 174 countries from the US price.
Nobody is charged those prices while the plans are sold in the United States only.

**What it cost: Apple removed the scheduled 2027-01-02 change on both plans.** See
"Owed".

## Turn-on and submission (2026-12-02)

| Time | What | Result |
|---|---|---|
| about 03:44 | Fleeced Pro Annual: prices recalculated from United States $24.99 | 175 countries priced, US $24.99. The 2027-01-02 change is gone |
| 03:46 | Pro Annual added to the draft | accepted |
| 03:47 | Fleeced Pro Monthly: the same from United States $4.99 | 175 countries priced, US $4.99. The 2027-01-02 change is gone |
| 03:48 | Pro Monthly added to the draft | accepted. The draft holds the app, the group and the three subscriptions |
| 03:49:34 | Lifetime Pro grant, dry run (B5a) | users rows 22, 12 people, all 12 already hold perpetual Pro, would grant 0. No apply needed |
| 03:49:59 | `python3 scripts/set_knob.py paywall_enforce_enabled 1` (B6) | `0.0 -> 1.0`, source operator. Read back: `paywall_enforce_enabled` 1, `paywall_preview_pages` 1, `paywall_web_enforce_enabled` 0 |
| 03:51 | "Submit for Review" on the draft | "5 Items Submitted" |
| 03:52 | App Review page read | the iOS submission and all five items "Waiting for Review" |

The first four times are to the minute at best; the rest are from command output.
After the price change all three plans were read again: still available in the United
States only, and not set to become available in new countries.

Where this left the turn-on runbook
(`docs/plans/monetization-launch/paid-launch/turn-on-runbook.md`):

- **Its price prerequisite no longer holds.** §A, item 1 lists as a hard
  prerequisite: "The scheduled price change starts 2027-01-02 with 'keep current
  price for existing subscribers'". The recalculation removed that change a few
  minutes before B6.
- **C1 and C14**, which the runbook runs on a phone before B6, were not run. Neither
  were C2 to C15, which follow B6. The owner chose to submit first and test on a
  phone while Apple reviews.
- **B6a** (`paywall_web_enforce_enabled 1`) waits for those checks. `app_store_live`
  is unset.
- **B7**, the 24-hour watch, had one read right after B6 (the analytics health
  counters were all 0) and none since.
- Rollback if a gate misfires (§R, step 1):
  `python3 scripts/set_knob.py paywall_enforce_enabled 0`.

## After the submission (2026-12-02)

| Time | Read | Result |
|---|---|---|
| 17:46 | `GET /api/admin/config` | unchanged: `paywall_enforce_enabled` 1, `paywall_preview_pages` 1, `paywall_web_enforce_enabled` 0, `app_store_live` -1, `app_min_version` 0 |
| 21:00 | App Review page | "Waiting for Review", all five items. No message from Apple |
| 21:01 | Lifetime Pro grant, dry run | users rows 23 (22 the night before), 12 people, all 12 hold perpetual Pro, would grant 0. Skipped counts unchanged (8 synthetic ids, 1 unverified entry user) |

The 23rd row is not a new real person. It would fit one sign-in with the review name
(the script counts review-account rows but does not print the count), but what the row
is was not established. The review-account runbook's check is with the app, and nobody
has reported running it.

## Owed: the 2027-01-02 price rise

Before 2026-12-02 each Pro plan had a US price change scheduled for 2027-01-02
($34.99 a year, $6.99 a month) that kept existing subscribers at $24.99 and $4.99.
Neither plan has it now.

Apple's page gives no way to put it back on a plan that has never been approved. The
"+" next to Subscription Prices lists only the four offer types, and "Edit Price" can
only replace the starting price (both checked on both plans, then cancelled). Apple's
help puts "Plan Subscription Price Change" behind that "+", so it should appear once
the plans are approved. That is an expectation; it has not been seen. How the
original schedule was put on unapproved plans is not known.

Until it is scheduled again, the app's Founder rows state a rise that App Store
Connect does not hold: the rows come from the server's price window, not from Apple.

**To do, once Apple approves the plans and before 2027-01-02:** on each Pro plan,
Subscription Prices, "+", Plan Subscription Price Change, United States, start
2027-01-02, $34.99 (annual) and $6.99 (monthly), "Keep the current price for existing
subscribers". The owner agreed beforehand that it be put back as it was; confirm the
figures with the owner when doing it.

## What App Store Connect does (for the next operator)

- A subscription sold in one country still needs a price on file for all 175 before
  "Add for Review" accepts it. The page says only "You must add a subscription price".
- "Recalculate prices for all countries or regions" deletes any scheduled price
  change on that plan.
- A plan that has never been approved cannot be given a scheduled price change from
  the page.
- "Add for Review" with something missing only lists what is missing. It submits
  nothing.
- A subscription's review picture must be a standard iPhone screenshot size.

## Open

- **The 2027-01-02 price rise** (see "Owed"). Deadline 2027-01-02.
- **Apple's review result:** not known. Release is set to manual, so approval does
  not release the app.
- **The review sign-in on the live server:** nobody has reported signing in with the
  review name (`docs/plans/review-account/runbook.md`, step 4). It is the first
  thing the reviewer does.
- **Not run on any device:** the turn-on runbook's checks C1 to C15, the league pass
  checklist and the upsell checklist
  (`docs/plans/monetization/league-pass-upsell/scope.md` §3).
- **Not done:** B6a; `app_store_live` is unset.
