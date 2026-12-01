# Review account runbook

The App Review sign-in. A reviewer types a sign-in name into the app's normal "Sleeper username" field and lands in **Gridiron Dynasty League**, a made-up 12-team superflex TE-premium dynasty league. Our server serves it and no Sleeper account exists. The reviewer's session is verified at sign-in, so the three subscriptions can be bought in Apple's sandbox, and the account can be deleted.

Code: `backend/review_world.py`. Scope: [scope.md](scope.md).

**The repository is public.** Nothing secret lives in it.
- The league, its id and its managers are public, and the league's rosters and users can be read without a session.
- The sign-in name lives only on Render (`REVIEW_ACCOUNT_NAMES`) and in App Store Connect.
- The seats' ids are public (roster owners), but they are keyed by the server secret `CRON_SECRET`, so they can't be traced back to the name.
- Typing a seat id or a manager id as the username is "not found". Only the typed name signs in.
- The name is never served: the seat shows its team's handle (`redzonerally` / `hailmarytuesday`) everywhere a third party can read it. Only the sign-in response echoes it back to the device that typed it.

## Switch on

Both keys are needed, and `CRON_SECRET` must be set (production already requires it). With any of them missing, the feature is off.

1. **Generate a name** with a random part. It is effectively the account's password: anyone who types it gets the session.

   ```bash
   python3 -c "import secrets;print('review.' + secrets.token_hex(4))"
   ```

   The name rule: lowercase letters and digits, at least one dot, 12 to 40 characters. A Sleeper username has no dot, so a name can never be a real Sleeper user. A name that breaks the rule is ignored, and a warning is logged.
2. **Render → Environment** (the owner sets this): `REVIEW_ACCOUNT_NAMES=<name>`.
   - An optional second name after a comma is a spare seat. At most two names are used, in order.
   - Seat 1 plays Red Zone Rally and seat 2 plays Hail Mary Tuesday.
   - Saving restarts the service.
3. **Flag `dev.review_account`.**
   - Preferred: a small pull request that changes `"dev.review_account": false` to `true` in `config/features.json`, merged and deployed. The same line changes in the three flag fixtures that carry the key (`backend/tests/fixtures/flags/release.json`, `onboarding-v2.json`, `profiles-on.json`): `release.json` must mirror `config/features.json` exactly, or `test_seed_ui_test_db` fails. Update the flag's row in `docs/config-reference.md` too.
   - Alternative: add `"dev.review_account": true` to the existing `FTF_FLAGS` JSON on Render. Keep every other key exactly as it is (G-076).
4. Check it on the live server with the app, not curl:
   - sign in with the name, and Home shows Gridiron Dynasty League;
   - Settings shows "Verified";
   - See plans opens the paywall.

## App Store Connect: Sign-in information

- **User name:** the sign-in name.
- **Password:** none. If the form insists, write "none (no password: type the user name in the Sleeper username field)".
- **Notes** (suggested):

  > Tap "Sleeper username", type the user name above, and continue. It opens a sample 12-team league served by our server; no Sleeper account is needed. To see the subscriptions (buy with your sandbox Apple ID): Settings › See plans; or Acquire › Find a Trade, then "Send in Sleeper" on any card; or, after the first deck, "Adjust your search", change one setting, Done. To try Sign in with Apple, sign out first (the sample account can't be linked to Apple).

## Switch off

- Set the flag back to false (the same four files as in "Switch on"), or empty `REVIEW_ACCOUNT_NAMES`.
- Every review session ends at its next request. The cleanup sweep runs every 5 minutes, and `POST /api/feature-flags/reload` also ends them.
- Durable session rows are refused and deleted.
- With the gate off, every review-world URL is still answered locally with Sleeper's own "not found" shapes, so these ids never reach Sleeper in either state.

## Rotate a name (or the secret)

Changing `CRON_SECRET` also changes every seat id: it has the same effect as rotating the names.

Replace the value in `REVIEW_ACCOUNT_NAMES`.
- The new name gets a new seat id: never entitled, with an empty board.
- The old seat's sessions end. Its rows stay as orphans, and the shape-based exclusions keep them out of crons, analytics and grants.
- Sandbox purchases on the old id expire on their own (sandbox grants are capped at 24 hours).
- Update App Store Connect.

## What the league looks like over the season

The live week comes from Sleeper's real `state/nfl` (cached 10 minutes; the calendar is the fallback).

- **NFL weeks 1–14:**
  - every week before the live week is scored; later weeks show 0;
  - records, points for and against, and max PF are computed from those same matchups, and each week's scores never change;
  - the Home forecast uses live NFL projections. It is refused while the live week's NFL games are being played (Sunday to Monday night), like any real league, and runs at the next weekly slot.
- **Weeks 15–18:** the regular season is over (14 games). Six playoff teams, the forecast shows clinched or eliminated, and Win Now says the season is over.
- **After the NFL regular season:** the league reads `complete`. A new seat gets no forecast (the capture refuses outside the regular season); a saved forecast shows as stale.
- **2027:** the league is served for season 2026 only. When the app's league discovery moves to 2027, the review world needs an update.

The first Home forecast for a new seat is made at once: the 15-minute realtime tick registers the seat with an immediate due time. No operator call is needed, except in the live-game window above.

## Known limits

- **Send:** for a subscriber, the seat has no Sleeper credential. Send answers `sleeper_not_linked` and the app offers Sleeper's login, which the reviewer can't complete. Nothing is ever sent. Before buying, Send opens the offer.
- **League-mates:** the eleven other managers never joined the app. There are no likes or matches, and League summary shows none joined.
- **The offer:** the free preview is the first page of the *first* deck. The first deck for a new seat was 8 cards locally, so it ends on "You've seen every trade for now" and not on the offer. The offer opens when the reviewer asks for a **new** deck ("Adjust your search", change one thing, Done: a new search answers 402 `preview_used`), taps **Send in Sleeper** on any card, or goes to **Settings › See plans**. With `monetize.league_pass` on, See plans also offers the league pass for Gridiron Dynasty League.
- **Apple:** Sign in with Apple and the "save your rankings" prompt can't link the review account. The prompt doesn't appear on its own, because the account is already verified. Linking from Settings returns "This sample account can't be linked to Apple. Sign out to use Sign in with Apple." Linking the name to an Apple-first account (Settings › link a Sleeper username) returns "This sample account can't be linked. Sign out and enter it on the first screen."
- **Shared state:** two reviewers on the same name share one account. Deleting it signs out both. The next sign-in starts fresh.
- **Lifetime Pro:** the grant scripts skip review ids, so a seat never gets lifetime Pro.
