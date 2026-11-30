# Review account runbook

The App Review sign-in. A reviewer types a sign-in name into the app's normal "Sleeper username" field and lands in **Gridiron Dynasty League**, a made-up 12-team superflex TE-premium dynasty league. Our server serves it and no Sleeper account exists. The reviewer's session is verified at sign-in, so the three subscriptions can be bought in Apple's sandbox, and the account can be deleted.

Code: `backend/review_world.py`. Scope: [scope.md](scope.md).

## Switch on

Both keys are needed. With either missing, the feature is off.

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
   - Preferred: a one-line pull request that changes `"dev.review_account": false` to `true` in `config/features.json`, merged and deployed.
   - Alternative: add `"dev.review_account": true` to the existing `FTF_FLAGS` JSON on Render. Keep every other key exactly as it is (G-076).
4. Check it on the live server with the app, not curl:
   - sign in with the name, and Home shows Gridiron Dynasty League;
   - Settings shows "Verified";
   - See plans opens the paywall.

## App Store Connect: Sign-in information

- **User name:** the sign-in name.
- **Password:** none. If the form insists, write "none (no password: type the user name in the Sleeper username field)".
- **Notes** (suggested):

  > Tap "Sleeper username", type the user name above, and continue. It opens a sample 12-team league served by our server; no Sleeper account is needed. Subscriptions can be bought with your sandbox Apple ID. Sending a trade to Sleeper needs a real Sleeper login, so the sample account can't send; that step shows Sleeper's sign-in. To try Sign in with Apple, sign out first (the sample account can't be linked to Apple).

## Switch off

- Set the flag back to false, or empty `REVIEW_ACCOUNT_NAMES`.
- Every review session ends at its next request. The cleanup sweep runs every 5 minutes, and `POST /api/feature-flags/reload` also ends them.
- Durable session rows are refused and deleted.
- With the gate off, every review-world URL is still answered locally with Sleeper's own "not found" shapes, so these ids never reach Sleeper in either state.

## Rotate a name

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

- **Send:** the seat has no Sleeper credential. Send answers `sleeper_not_linked` and the app offers Sleeper's login, which the reviewer can't complete. Nothing is ever sent.
- **League-mates:** the eleven other managers never joined the app. There are no likes or matches, League summary shows none joined, and the first deck can be small.
- **Apple:** Sign in with Apple and the "save your rankings" prompt can't link the review account. The prompt doesn't appear on its own, because the account is already verified. Linking from Settings returns "This sample account can't be linked to Apple. Sign out to use Sign in with Apple."
- **Shared state:** two reviewers on the same name share one account. Deleting it signs out both. The next sign-in starts fresh.
- **Lifetime Pro:** the grant scripts skip review ids, so a seat never gets lifetime Pro.
