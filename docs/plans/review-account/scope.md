# Feature Scope — App Review sign-in (made-up Sleeper league)

**Date:** 2026-11-29
**Entry point:** direct ask (owner ruling: a fake account on our end, no real Sleeper accounts)
**Builder:** review-account worktree, branch `feat/review-account`
**Operator sign-off on waivers:** analytics waiver below; no other waivers

**The repository is public**, so nothing secret may live in it. The sign-in name lives only on Render (`REVIEW_ACCOUNT_NAMES`) and in App Store Connect. Seat ids are HMAC-SHA256 values keyed by `CRON_SECRET`. A review id typed as the username is "not found". The name is never served to a third party: the seat shows its team's handle.

Server-only. App Review types a configured name into the app's existing "Sleeper username" field and lands, verified, in a made-up 12-team superflex TE-premium dynasty league ("Gridiron Dynasty League", the screenshots' league) that our server serves. The shipped app (1.22.0 build 203) is unchanged. Module: `backend/review_world.py`; data: `backend/review_world_data/world.json`. Operating it: [runbook.md](runbook.md).

## 1. Analytics scope

- [x] **(c) WAIVED.** No new events. The review account's ids (19 digits, starting `91`) are excluded by shape from every cohort query and model input (`analytics_queries.device_exclusion` and the inline exclusions, `eval/data.py`, `eval/acceptance_eval.py`, the product-wide learning signals in `database.py`).

## 2. Schema & flag scope

- Tables/columns: none. New value `'review'` for `users.verified_via` and `sessions.verified_via` (both `String`, no constraint) → `docs/data-dictionary.md`.
- Flag: `dev.review_account`, default **false** in `config/features.json` and `FLAG_KEYS`. Graduation: none (an operator tool, switched on for each App Review submission).
- Env: `REVIEW_ACCOUNT_NAMES` (comma-separated, at most two used) → `docs/config-reference.md`. Rollback lever: flag off, or the env var emptied. Either ends every review session at the next request.

## 3. Evidence scope

- [x] **Structural guard:** n/a. Nothing under `mobile/` changes.
- [x] **Unit tests:** `backend/tests/test_review_account.py`. Every test runs under `no_real_network` plus a urllib recorder that fails on any outbound URL or body naming a review id or a configured name.
- [x] **Code-walk proof:** the verify stamp sits at sign-in because `session_input.resolve_session_input` 403s any unverified session (`backend/session_input.py:33-35`). The app reads `verification` from session/init. With no Sleeper token in the Keychain, the replay returns `'none'` (`mobile/src/api/sendInSleeper.ts:140-143`), so `subscriptionSession` sees `verified` and RevenueCat may identify the seat. The Apple save prompt stays off because `user_verified` is true (`TradesScreen.tsx` `appleAskEligible`).
- [x] **Local run:** `data/review/review-account-2026-11-29/` (session folder, not in git): normal mode, local SQLite, egress recorder in the server process. See TEST_LEDGER.
- [ ] **Manual TestFlight/simulator checklist:** the runbook's "Check before submitting" list.

## 4. Docs scope

| Doc | Updated? | Section / reason n/a |
|---|---|---|
| `docs/api-reference.md` | updated | `/api/extension/auth` (review seat verified at sign-in), `/api/auth/apple`/`google` and `/api/account/link-sleeper` (403 `review_account`) |
| `living-memory/LLD.md` | n/a | no convention shift: the seam reuses `_sleeper_get` and the test profile's fence pattern |
| `docs/architecture.md` | n/a | no new client or flow; one leaf module behind the existing Sleeper choke point |
| `living-memory/HLD.md` | n/a | as above |
| `docs/cross-client-invariants.md` | n/a | no shared constant reaches a client |
| `docs/glossary.md` | n/a | no new domain term |
| ADR / `DECISIONS.md` | n/a | the owner's ruling is recorded in this scope and the runbook |
| `docs/config-reference.md` | updated | env + flag rows |
| `docs/data-dictionary.md` | updated | `verified_via` value `'review'` |
| `backend/CLAUDE.md` | updated | module table row |

## 5. Ship gate declaration

CI green, the TEST_LEDGER entry written, no push or PR by the builder: the coordinator reviews the diff first.
