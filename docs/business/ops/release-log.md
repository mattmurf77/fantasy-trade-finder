# Release log — Fleeced

Release authorization and verified delivery are recorded separately. Engineering evidence remains in the linked feature records; no release is marked live from intent alone.

| Date | Release | Status | Record |
|---|---|---|---|
| 2026-12-01 | Upsell pages on by default, page A Founder rows, review-account flag, experiment tool support; iOS 1.22.0 (204) | Backend LIVE `5e7b092e` (#753, #751, #752), each deploy confirmed; #754 is app and docs only (`f1c4183f`). iOS built and uploaded, Apple processing finished, build attached to version 1.22.0 in App Store Connect. **Submitted to App Review 2026-12-02 03:51 UTC** with the Fleeced Pro group and the three subscriptions; "Waiting for Review" when last read (2026-12-02 21:00 UTC). Paid enforcement ON since 2026-12-02 03:49:59 UTC (`paywall_enforce_enabled` 1; web enforcement off). **Owed:** the 2027-01-02 price rise is no longer scheduled in App Store Connect on either Pro plan and has to be put back after approval. Nothing run on a device; the review sign-in is untested on the live server. | [Paid launch preparation](2026-12-01-paid-launch-prep.md) |
| 2026-11-11 | Projection model v5 and outlook suggestion; iOS 1.22.0 (185) | Backend/web LIVE `253136ac` (#647), CI green on the merged head, `league.projection_outlook` on. iOS built/uploaded; Apple processing and tester availability unverified. Same day: #648 (a player's NFL team change stopped every forecast), #649 (fast deck off again, D-232; held-rank wording; Home link), #650 (operator re-run option); main `74cbbce8`. All six supported forecasts completed on v5 at 19:34, four of them incomplete. Nothing verified on a device; the score SD is provisional. | [2026-11-11-projection-model-v5.md](2026-11-11-projection-model-v5.md) |
| 2026-11-10 | Offer learnings and fast deck; iOS 1.22.0 (184) | Backend/web LIVE `13865d73` with seven flags on (#641 dark, then #643); CI green on both heads. Approved Terms and Privacy wording published. iOS built/uploaded, Apple processing; tester availability unverified. Revision 4 Calibration round: 11 decks ready, 5 provider failures. Nothing verified on a device; fast deck turned on without a shadow day. | [Release evidence and rollback](2026-11-10-offer-learnings.md) |
| 2026-09-16 | Web landing page | Initial release LIVE `3789bb36`; all four CI jobs green; public assets verified. Narrow embedded-browser scroll correction in follow-up validation. | [Release evidence and rollback](2026-09-16-landing-page.md) |
| 2026-09-05 | Season projections + Win Now + championship experimental beta; iOS 1.17.0 (147) | Backend/web LIVE `c28ec6d8`; all three flags true; final CI green. iOS built/uploaded, Apple processing; tester availability and physical QA unverified. Calibration unproven. | [Release evidence and rollback](2026-09-05-win-now.md) |

## Decisions needed

None for the already authorized release. Authorization accepts exploratory, uncalibrated evidence; it does not certify deployment or predictive accuracy.

## Handoffs

Confirm Apple processing/tester availability and complete the linked physical TestFlight checklist. Rollback remains all three flags false; prior main `a927e3a7` is the code rollback target.
