# Runbook

*Jump via the TOC — read sections, not the file.*

Operational procedures. Add to this as you learn things.

## Silent prepared trade inventory

Use the [dedicated runbook](plans/prepared-trade-inventory/runbook.md) and check its
[validation/status](plans/prepared-trade-inventory/status.md) before any release or
sweep. Operator-only `/api/admin/prepared-trades` supports asynchronous POST
discovery/preparation, aggregate GET status and DELETE stop using existing cron
authorization. Dry-run first, then a scoped canary, then the authorized all-current
linked-team cohort. Do **not** invoke daily-tick or notification replenishment.

The actual rollout knob is `prepared_trade_inventory_enabled` (default 0; exactly
1 enables, alongside the capability and compatible model). Use the audited config
workflow/readback; 0 is the global prep/adoption rollback. Stopping one sweep does
not disable adoption or erase durable evidence. Keep other flags/model settings
and all offer limits unchanged.

New v2 preparation uses private staging/sealed manifests and bounded pages/nodes;
an incomplete stage is never a cache hit. Ordinary rollback is the flag-off action
above. Before downgrading to a pre-v2 binary, purge disposable v2 private data and
verify all child/participant rows are gone, or use a deletion-compatible bridge.
Old binaries cannot fulfill account deletion for tables they do not know about.
Never purge historical impressions, decisions or matches as part of cache rollback.

Report resolved targets and unresolved cohort/source/binding reasons separately.
`unexpired_artifacts` is not validated fresh-ready coverage, and an empty inventory
is not an error. Eligibility is at most 24 hours with no read renewal, subject to
current dependencies and original expiry. Physical deletion follows successful
maintenance; cache-off does not disable private expiry pruning. Oversized singleton
evidence is a target error, not a reason to drop offers or turn off telemetry.
No prepare-time views, likes, proposals,
login/activity or push/inbox messages are authorized. Production coverage and the
three-second actionable-tile goal require observed release/device evidence, not
a successful unit test or cache-hit label.

## Bilateral revision evaluation and rollback

Revision selector `owner_bilateral_revision_enabled` defaults to 0. Do not infer
live state from a branch or this document. Before activation, review the revision
[status](plans/bilateral-model-revision/status.md), independent comparison,
release gates and exact-head CI. Preserve owner include/serve/exclusive and all
unrelated arms/settings. Existing `scripts/set_knob.py` performs audited hot-reload
changes; set the revision knob to 0 and read authenticated `/api/admin/config`
back for deploy-free rollback to bilateral version -1. Only exactly 1 enables -2,
and only if bilateral itself is selected. Never use direct DB writes for knobs.

The2026-09-22 owner-authorized version-2 learning release accepts documented
latency/quality uncertainty but still requires exact-head CI and live readback.
Follow [its release contract](plans/bilateral-model-revision/production-learning-release.md).
Keep existing `owner_bilateral_enabled` and owner-exclusive settings unchanged;
only the revision selector changes. Do not apply the original initial-bilateral
rollout's disable/re-enable sequence to this revision rollout.

Offline export: `python -m backend.eval.capture_owner_benchmark --secrets
<existing-secrets-path> --output <new-private-json>` uses the established
read-only production engine with statement timeout and at most 100 recent run
rows. Supply the established HTTPS API base through `FTF_API_BASE` if not locally
configured. Output is exclusive-create mode 0600; never commit it or copy private
boards into reports. No server imports, provider writes or app traffic generation.
Missing fields remain missing. Fresh-process comparison commands and data-source
hashes belong in the initiative's evaluation evidence, not an asserted live grade.


## Table of Contents

- [EAS build archive secret exclusions](#eas-build-archive-secret-exclusions)

- [Independent offline model scorecard](#independent-offline-model-scorecard)
- [Local dev](#local-dev)
- [Deploy (Render)](#deploy-render)
- [DB connections and background threads across fork](#db-connections-and-background-threads-across-fork)
- [Server error alerts (Sentry)](#server-error-alerts-sentry)
- [Pre-ship simulator gate (2026-08-08)](#pre-ship-simulator-gate-2026-08-08)
  - [Risk-tier matrix (operator-owned; deviations are decisions, recorded in the feature's scope block)](#risk-tier-matrix-operator-owned-deviations-are-decisions-recorded-in-the-features-scope-block)
  - [Evidence](#evidence)
  - [Enforcement](#enforcement)
  - [Screen library (capture freshness)](#screen-library-capture-freshness)
  - [Failure symptom / lever](#failure-symptom-lever)
- [Database](#database)
  - [Orphaned-overhaul sweep (legal R28.22 d2, 2026-10-29)](#orphaned-overhaul-sweep-legal-r2822-d2-2026-10-29)
- [Migration DDL never blocks boot](#migration-ddl-never-blocks-boot)
- [Feature flags](#feature-flags)
- [Owner-proof decoder activation](#owner-proof-decoder-activation)
- [Free-agent moves kill switch (`sleeper.send_add_drop`, D1)](#free-agent-moves-kill-switch-sleepersend_add_drop-d1)
- [Trade engine flags + kill switch](#trade-engine-flags-kill-switch)
- [Runtime tuning](#runtime-tuning)
- [Presentment-rules tripwire (`trade.presentment_rules`, G6 2026-08-16)](#presentment-rules-tripwire-tradepresentment_rules-g6-2026-08-16)
- [Negative-results memory (`trade.negmem`, 2026-08-22)](#negative-results-memory-tradenegmem-2026-08-22)
- [Value-core bench (freeze / run / recall / blind grade)](#value-core-bench-freeze--run--recall--blind-grade)
  - [Gate 2 — Calibration (in-app blind grading)](#gate-2--calibration-in-app-blind-grading)
- [Debug log](#debug-log)
- [Verified-session grace monitoring (account-auth P1)](#verified-session-grace-monitoring-account-auth-p1)
- [Common failure modes](#common-failure-modes)
- [Cron schedule](#cron-schedule)
- [Weekly deck replenishment (F10, flag `deck.replenishment`, 2026-07-26)](#weekly-deck-replenishment-f10-flag-deckreplenishment-2026-07-26)
- [Reset / wipe](#reset-wipe)
- [HTTP compression / encoding (OBS-API-02)](#http-compression-encoding-obs-api-02)
- [Mobile UI-test harness (RETIRED 2026-08-15 — historical)](#mobile-ui-test-harness-retired-2026-08-15--historical)
  - [Harness build gotchas (2026-07-11)](#harness-build-gotchas-2026-07-11)
  - [Draft replay corpora (rookie-draft M1, 2026-08-06)](#draft-replay-corpora-rookie-draft-m1-2026-08-06)
- [Sign in with Apple — App Store Connect / Apple Developer setup (account-auth P2, 2026-07-11)](#sign-in-with-apple-app-store-connect-apple-developer-setup-account-auth-p2-2026-07-11)
- [Pick-value tier ladder migration (2026-07-11)](#pick-value-tier-ladder-migration-2026-07-11)
- [8-tier ladder + consensus seed recalibration (2026-07-12, feedback #117/#118)](#8-tier-ladder-consensus-seed-recalibration-2026-07-12-feedback-117118)
- [ESPN league linking — API fragility monitoring (`espn.link`, 2026-07-12)](#espn-league-linking-api-fragility-monitoring-espnlink-2026-07-12)
- [MFL + Fleaflicker league linking — monitoring (`mfl.link` / `fleaflicker.link`, 2026-07-18)](#mfl-fleaflicker-league-linking-monitoring-mfllink-fleaflickerlink-2026-07-18)
- [ESPN/MFL sign-in temporarily refused (429 `too_many_attempts`) for one user (platform sign-in, 2026-10-27)](#espnmfl-sign-in-temporarily-refused-429-too_many_attempts-for-one-user-platform-sign-in-2026-10-27)
- [Bare workflow: `app.json` iOS config is silently ignored (feedback #131, 2026-07-12)](#bare-workflow-appjson-ios-config-is-silently-ignored-feedback-131-2026-07-12)
- [Universal Links AASA is CDN-cached by Apple (feedback #239, 2026-08-02)](#universal-links-aasa-is-cdn-cached-by-apple-feedback-239-2026-08-02)
- [Render cold starts — keep-warm cron (onboarding item 3, 2026-07-17)](#render-cold-starts-keep-warm-cron-onboarding-item-3-2026-07-17)
- [KTC consensus blend — source fragility + kill switch (#145/#148, 2026-07-17)](#ktc-consensus-blend-source-fragility-kill-switch-145148-2026-07-17)
- [Analytics platform P0 — WAL, wrapped cutover, kill switches (2026-07-17)](#analytics-platform-p0-wal-wrapped-cutover-kill-switches-2026-07-17)
- [Reading REAL analytics (prod, not dev) — 2026-08-05](#reading-real-analytics-prod-not-dev-2026-08-05)
- [Analytics platform P1 — ingestion pipeline + kill-switch latency (2026-07-18)](#analytics-platform-p1-ingestion-pipeline-kill-switch-latency-2026-07-18)
- [Render ignores render.yaml envVars on the dashboard-created web service (2026-07-19)](#render-ignores-renderyaml-envvars-on-the-dashboard-created-web-service-2026-07-19)
- [Offline eval harness — replay/IPS on the F1 impression spine (F8, 2026-07-26)](#offline-eval-harness-replayips-on-the-f1-impression-spine-f8-2026-07-26)
- [200 ms flip: model-side 24 h read (2026-10-26)](#200-ms-flip-model-side-24-h-read-2026-10-26)
- [B-DK-4..7 production audit (2026-10-26)](#b-dk-47-production-audit-2026-10-26)
- [MFL numeric league ids wiped draft picks on session init (#200, 2026-07-27)](#mfl-numeric-league-ids-wiped-draft-picks-on-session-init-200-2026-07-27)
- [Sleeper-flake still wiped draft picks after the #200 fix (#220, 2026-08-01)](#sleeper-flake-still-wiped-draft-picks-after-the-200-fix-220-2026-08-01)
- [Sleeper 429 / circuit open (S0, 2026-10-20)](#sleeper-429--circuit-open-s0-2026-10-20)
- [Outlook result cache (2026-10-27)](#outlook-result-cache-2026-10-27)
- [Player-cache refresh (rookie-draft M0, 2026-08-06)](#player-cache-refresh-rookie-draft-m0-2026-08-06)
- [Rookie-scope board restore (rookie-draft M2, 2026-08-06)](#rookie-scope-board-restore-rookie-draft-m2-2026-08-06)
- [Draft Room polling budget (rookie-draft M4, 2026-08-06)](#draft-room-polling-budget-rookie-draft-m4-2026-08-06)
- [Pick-assignment recovery (draft-extensions W3 M-A, 2026-08-08)](#pick-assignment-recovery-draft-extensions-w3-m-a-2026-08-08)
- [Pick-recording queue integrity (draft-extensions W3 M-D, 2026-08-08)](#pick-recording-queue-integrity-draft-extensions-w3-m-d-2026-08-08)
- [Quick Set unlock backfill (P0-1, 2026-08-11)](#quick-set-unlock-backfill-p0-1-2026-08-11)
- [Mobile UI-test identity seam — `FTFTestAppleSub` (P0-5, 2026-08-11)](#mobile-ui-test-identity-seam-ftftestapplesub-p0-5-2026-08-11)
- [Operator-only onboarding test — `trades_first_operator_test` (P0-9, 2026-08-11)](#operator-only-onboarding-test-trades_first_operator_test-p0-9-2026-08-11)
- [Onboarding test profile — become a new user, flip back (2026-11-11)](#onboarding-test-profile-become-a-new-user-flip-back-2026-11-11)
- [Retiring the onboarding experiment overlay — open-access Phase A (2026-08-15)](#retiring-the-onboarding-experiment-overlay--open-access-phase-a-2026-08-15)
- [Organic trade backfill (2026-08-16)](#organic-trade-backfill-2026-08-16)
- [ESPN identity binding — one-time cohort re-sign-in (#321, 2026-08-16)](#espn-identity-binding--one-time-cohort-re-sign-in-321-2026-08-16)
- [Linked ESPN/MFL league missing for a user, or showing someone else's team (2026-11-11)](#linked-espnmfl-league-missing-for-a-user-or-showing-someone-elses-team-2026-11-11)
- [Purge orphaned ESPN/MFL entry users (one-time, 2026-11)](#purge-orphaned-espnmfl-entry-users-one-time-2026-11)
- [Deletion scrub: other users' decks after an account deletion (legal R28.20 (ii), 2026-10-31)](#deletion-scrub-other-users-decks-after-an-account-deletion-legal-r2820-ii-2026-10-31)
- [Playoff forecasts: a league's run stops, or needs re-running before its weekly slot (2026-11-11)](#playoff-forecasts-a-leagues-run-stops-or-needs-re-running-before-its-weekly-slot-2026-11-11)
- [Fast deck: a 150-card page can leave an almost empty deck (2026-11-11)](#fast-deck-a-150-card-page-can-leave-an-almost-empty-deck-2026-11-11)
- [Rules-first deck (fast deck v2): kill switch, log lines, replay (2026-11-11)](#rules-first-deck-fast-deck-v2-kill-switch-log-lines-replay-2026-11-11)

---

## Independent offline model scorecard

Use [model-evaluation commands and contracts](model-evaluation/README.md). The
runner consumes an explicit local frozen manifest, never the production database
environment. The evidence reader supports only existing allowlisted local
read-only SQLite/JSON exports. The optional constructor replay requires a fresh
process, an exact full checkout SHA, frozen request/config and a new private
output directory; it forces an isolated scratch database and blocks sockets.

Record constructor/config/input/evaluator identities. Register empty/error
requests; distinguish generated, projected-policy and actually viewed stages.
Never label a common significance projection as the full live pipeline or a
stored impression as a verified view. Grade source timestamps at capture; bind
independent reviews to exact terms and the normalized configuration/value snapshot.
Unknown boards/projections/pick validity never count as successful evidence.

Default reports aggregate; `--private-details` explicitly discloses private rows
locally. Do not commit input manifests or identities. Existing output directories
are rejected to prevent silent overwrite. These commands do not deploy, toggle
arms or approve promotion. Broad production measurement, signed thresholds and
the real three-second device KPI remain separate gates.

## Local dev

```bash
pip install -r requirements.txt
python run.py            # Flask on :5000
```

Mobile:
```bash
cd mobile && npm install && npx expo start --tunnel
```

Extension: `chrome://extensions` → developer mode → Load unpacked → pick `extension/`.

Port conflicts: macOS AirPlay Receiver uses :5000. Free it: `lsof -ti:5000 | xargs kill -9`.

---

## Deploy (Render)

Inspect the service's current deployment settings before releasing. On 2026-09-20,
service `srv-d7g37ftckfvc73a32gvg` reported `autoDeploy: no`: merging/pushing `main`
alone did **not** deploy it. After exact-head CI, explicitly deploy the tested merge
commit through Render, and verify its commit SHA/status and application health.
Do not change automatic-deployment settings as part of a feature release.

Owner-model rollout: read all relevant admin config, deploy with
`owner_bilateral_enabled=0`, then set only that key to 1 using `scripts/set_knob.py`
and read it back. Preserve owner-exclusive serving and existing zero output caps.
Set 0 for rollback. Inspect actual-arm attribution from fresh generation separately
from historical decisions/inbound offers, which must retain original terms.

- **Backend:** Python service runs `run.py`.
- **DB:** Postgres via injected `DATABASE_URL`.
- **Static:** `web/` served by Flask.
- Set `ANTHROPIC_API_KEY` in Render dashboard if smart matchups should be enabled in prod.

### The gthread switch (E1)

The web service runs one gunicorn worker with **`--threads 4`** (E1). The live start command comes from the
service settings, **not** `render.yaml` (G-018; confirmed 2026-10-24 by an API read, which showed the dashboard
command while the blueprint said `plan: free` against a live `standard`). So merging this file changes nothing
by itself. On the operator's word, set the start command on the service (Render API `PATCH /v1/services/<id>`
or the dashboard), then deploy and read the live command back. **Rollback:** the same command without
`--threads 4`, then deploy. Watch the first 13:30 UTC daily tick and the request p95 after the switch.

As of 2026-10-24 the service reports **`autoDeploy: yes`**: every merge to `main` deploys at once. That
supersedes the 2026-09-20 note above.

### Build filter (2026-11-10)

Since 2026-11-10 the service has a build filter (D-211). A push deploys unless **every** changed file matches
one of its `ignoredPaths`: `docs/`, `living-memory/`, `mockups/`, `screens/`, `archive/`, `qa/`, `scripts/`,
`reference/`, `extension/`, `githooks/`, `.github/`, `.claude/`, the mobile folders `src/`, `tests/`,
`.maestro/`, `ios/`, `android/`, `assets/`, `scripts/` and `patches/`, and the root `README.md`, `CLAUDE.md`,
`context.md`, `FEATURES.md` and `TRADE_ENGINE_BALANCE_ENGINEERING_BRIEF.md`. Everything the server reads
still deploys: `backend/`, `config/`, `web/`, `mobile/app.json` (read by `backend/app_version_policy.py`), the
other mobile root files and the build files (`render.yaml`, `build.sh`, `requirements.txt`, `run.py`).

So documentation and mobile-source merges no longer restart the server, and nobody adds `[skip render]`.
Render still honors that marker anywhere in a commit message, so one inherited into a code release's merge
message would silently skip that release, as it did for PR #283 on 2026-09-06; check the full message.
Before adding a folder to the list, confirm the server never reads it at runtime.

The filter lives in the service settings, set through the Render API, because this dashboard-created
service doesn't take settings from `render.yaml` (G-018); `render.yaml` mirrors it. **Change:**
`PATCH /v1/services/srv-d7g37ftckfvc73a32gvg` with `{"buildFilter": {"paths": [], "ignoredPaths": [...]}}`,
update `render.yaml` to match, then read it back. **Rollback:** the same call with `"ignoredPaths": []`.

### First-action latency release (2026-09-21)

This backend release changes job admission, diagnostic preparation and incremental
owner publication, not the model selector. Do not toggle `owner_bilateral_enabled`
or other arms as part of this performance deployment. Capture settings before and
after, explicitly deploy the tested commit if autodeploy is disabled, and verify
the live SHA and health. [Release evidence](plans/trade-search-latency/release-20260921/README.md)
records the tested commit and rollback target.

The `first durable owner batch` log reports server elapsed time to the first
committed prefix, not Find-a-Trade tap-to-visible-card time. Full-worker
`trades_generated.gen_ms` remains completion timing. Running snapshots can hold
30 or more durable cards while evidence for remaining offers is saved. A later
storage failure retains only the committed prefix and returns an error; do not
count it as a successfully completed capped deck. Unchanged hard-timeout settings
now remain terminal instead of allowing a late worker to revive the job. Ordinary
identical requests join; input changes/force can revoke old work. No database
cleanup, arm adjustment or new TestFlight binary is required for this compatible
backend increment. Physical-device checks and the three-second KPI remain separate.

---

## DB connections and background threads across fork

**Root cause** (found in release-lead's 2026-10-26 deploy watch):
- Render's default for Python services is `GUNICORN_CMD_ARGS="--preload --access-logfile - --bind=0.0.0.0:10000"`. It does not appear in the service's env list.
- With `--preload`, gunicorn imports the app in the **master** and then forks the worker. Every boot logs "Database initialised" before "Booting worker".
- So prod has **always** preloaded, and the import-time background work has probably never run in the serving process. The gunicorn version is not the cause: 26.2.0 still loads in the master only with `preload_app`.
- **Inherited connections:** pooled DB connections opened during import (init_db, player sync) were inherited by the worker. Master and worker then shared the same SSL sockets, which gave "decryption failed or bad record mac", for example in `load_pending_matches_older_than` inside `cron_realtime_tick`.
- **Threads that never ran in the worker:** threads do not survive fork.
  - The import-time `_cleanup_loop` ran **only in the master**. The serving worker never swept its own sessions or trade jobs, while the master's loop issued its DB purges over the shared connections.
  - The import-time Win Now resume (`start_worker_on_startup`) started `win-now-worker` in the master. The worker inherited `_worker_running=True` with no thread, so `wake_worker` was a no-op until a restart.
- **Idle drops:** "SSL SYSCALL EOF" on later idle passes was the server dropping idle connections.

**Fix.** It does not depend on the gunicorn version, and uses no gunicorn hooks or conf file.
- `backend/database.py`:
  - `os.register_at_fork(after_in_child=_reset_pools_after_fork)` calls `dispose(close=False)` on `engine`, `ingest_engine` and `ro_engine`. A forked child starts with empty pools, and the parent keeps its sockets.
  - Postgres engines get `pool_recycle=280` and libpq TCP keepalives (`keepalives=1, keepalives_idle=30, keepalives_interval=10, keepalives_count=5`) via `_pg_engine_kwargs`. `ro_engine` keeps its read-only `options`.
  - No `pool_pre_ping`.
- `backend/server.py`: `_ensure_background_threads()` runs once per pid from a `before_request` hook, so it runs in whichever process serves requests (the gunicorn worker, or `python run.py` on its first request). It:
  - starts `_cleanup_loop`, unless `FTF_DISABLE_CLEANUP_LOOP=1` (tests);
  - then starts a short-lived `win-now-resume` thread that resumes queued Win Now work. That always runs, but the function keeps its own `FTF_TEST_MODE` / `FTF_BUILD_MODE` guard. It runs off the request path: inline it held `_bg_threads_lock` for ~49 ms while concurrent first requests waited.
- `backend/server.py` `_cleanup_loop`: each step (including the in-memory session sweep, `_prune_deck_evidence`, the trade-job sweep, `_evict_trade_page_store` and `_drop_stale_deck_evidence`) has its own `try/except` + `log.exception`, so one failure cannot end that worker's loop.
- `requirements.txt` pins `gunicorn==26.2.0` to match what Render installs. The pin is harmless and is not the cause (see `living-memory/DEPENDENCIES.md` 2026-10-26).

**What to watch after the deploy:**
- **No** "decryption failed or bad record mac" and **no** "SSL SYSCALL EOF" for 24 h.
- "Cleaned up N stale session(s)" and "Trade jobs swept: … evicted" now appear with the **worker's** pid, starting about 5 min after the first request. Before this fix they could only come from the master, where the session and job maps are empty.
- In-process trade jobs older than `_JOB_RETENTION` (4 h) are now evicted in prod for the first time. A tap after that rebuilds the deck instead of reusing a long-finished job.
- `_JOB_HARD_TIMEOUT` also applies in prod for the first time. It is 300 s, measured from `started_at` (or a prepared job's last durable adoption progress): a stuck-job backstop, not a latency target (prod pre-gens reach their first owner batch at 60-75 s). Each timed-out job logs one WARNING, `trade-job <id> timed out: <N>s since start, <M> cards published`, next to the "Trade jobs swept" summary.
- Worker memory should flatten instead of growing with every session since the last restart.
- Win Now jobs queued before a deploy now resume in the worker after its first request. Previously a job stayed queued until something triggered a restart.

---

## Server error alerts (Sentry)

GNG-1 (error alerts) and SUP-M7 (`feedback_received`): `backend/error_alerts.py`, [scope](plans/server-error-alerts/scope.md). **Dark until `SENTRY_DSN` is set.** With no DSN, the SDK is never initialized or even imported.

**What becomes an event, once on:**
- **Every ERROR+ log line.** That covers:
  - route exceptions (the generic `handle_unexpected_error` logs them with the stack);
  - the `_cleanup_loop` step guards;
  - `daily-tick: step … raised`;
  - every other `log.error` / `log.exception` / `log.critical` (about 177 call sites scanned);
  - gunicorn's own ERROR lines in the master (`--preload` imports the app there).
  - `log.warning` never alerts.
- **`http_5xx`:** a 5xx response that produced no event of its own (no ERROR log on the way to it), tagged `route` / `status` / `method`. A 500 is never counted twice, and 4xx never reports.
  - **Never for a 501:** that's our "not available for this platform or basis" answer, not a fault.
  - **At most one per route and status per worker per hour.** About 37 handled-5xx returns log no ERROR (a Sleeper outage's 503s, a platform write's 502s), so without the cap an outage would be one event per request. Sentry is the alarm; the request count is in the Render access log.
- **`feedback_received`** (info level): one per new `POST /api/feedback` note, tagged only `feedback_id` and `kind` (bug / polish / idea). The note itself stays in our DB; read it with `GET /api/feedback/admin` or the `feedback` skill.

**What an event contains: an allowlist (legal R28.23).** `scrub_event` builds every event from this list and drops everything else, unknown fields included. If building it fails, the event isn't sent.
- **The SDK's own fields:** event id, time, level, logger name, release, environment, SDK and module versions, the fingerprint, and the transaction (the Flask endpoint's function name). Not the server's host name.
- **The request:** the method and the **Flask route pattern** (`/s/trade/<match_id>`), never the real path or query. Outside a request, there's no request at all.
- **The error:** its exception type and module, and the stack frames as file, function and line only: no locals, no source lines, and no absolute paths. **Never the exception's message**, which can carry a username or SQL `[parameters: …]`.
- **The log line:** its **template** (`"lookup failed for %s"`), and only from a logger we control: `backend.*`, `trade_finder`, `ftf.*` and `gunicorn.error`. Any other logger's template becomes `[Filtered]`, though its logger name and level still go, so the alert fires and says where it came from.
  - **Every parameter is `[Filtered]`, numbers included**, because a `match_id` is a `/s/trade/` link code. Counts and timings stay in the Render logs.
  - A pattern scrub also runs over the template as a second layer.
  - A logged object that isn't a string (`log.error(exc)`, whose "template" would be the exception's text) becomes `[Filtered]`.
  - Our templates are kept constant by a CI test that needs no SDK (`test_error_log_templates.py`, over `backend/` and `scripts/`).
- **Messages:** `http_5xx` and `feedback_received` only; anything else becomes `[Filtered]`.
- **Tags:** `route`, `status`, `method`, `feedback_id` and `kind` only.
- **Contexts:** the Python runtime and the OS.
- **Never sent:** users, IPs, headers, cookies, request bodies, extras, breadcrumbs (they're off), log parameters, frame locals, source code lines, third-party log templates, tracing, profiling, SQL queries, and log lines as Sentry Logs.
  - **No trace ids or baggage** (legal R28.23 condition 3): a caller can set them with `sentry-trace` / `baggage` headers, and the SDK would copy them into the event and its envelope header.
  - **No release-health sessions:** with no error, nothing is sent at all.
- **Detail lives in the Render logs; Sentry locates.** An event tells you which error, in which code, on which route, and how often. To see the actual values, look up the same minute in the Render logs.

**Before turning it on (both gates):**
1. **MUST, privacy page:** set `SENTRY_DSN` only once the privacy page with legal's R28.23 lines is **live** in production. Those lines ship in #373 (onboarding-eng). Legal cleared backend Sentry on that condition. Until then, the page names Sentry for the mobile app only.
2. **Volume:** release-lead counts prod ERROR lines per day (Render logs, `[ERROR]`; 0 in 48 h on 10-29 → 10-31) and the 5xx rate (the access log), and checks both against the Sentry plan's event quota. `http_5xx` is capped as above; an ERROR-log storm isn't capped in code, so keep Sentry's spike protection on.

**Turning it on (operator only; agents never handle the DSN):**
1. Create a Sentry project with the Python / Flask platform.
2. **In that project's Settings → Security & Privacy, keep these ON** (legal R28.23 condition 5, a second layer the operator controls):
   - **Data Scrubber**;
   - **Use Default Scrubbers**;
   - **Prevent Storing of IP Addresses**. Legal's Q11 asks whether this is on; tell legal it is.
3. Copy the project's DSN. In the Render dashboard → the web service → Environment, add `SENTRY_DSN`, and optionally `SENTRY_ENVIRONMENT` (default `production`). Render redeploys.
   - It goes in the dashboard, not `render.yaml`. [Render ignores render.yaml envVars](#render-ignores-renderyaml-envvars-on-the-dashboard-created-web-service-2026-07-19) on this service, and the DSN is never committed.
   - `RENDER_GIT_COMMIT` (set by Render) becomes the release.
4. **First hour:** trigger nothing on purpose. Watch the Sentry issue stream for:
   - the volume you expected from the gate-2 count;
   - one issue per distinct error;
   - **open three events.** Each request should be a route pattern, with no real path or `?`; the log message should be a template with `[Filtered]` parameters only; and there should be no exception message, user, IP or headers.
   - The boot log has **no** `error_alerts: Sentry init failed` line. That line means a malformed DSN, and alerts are off.

**Suggested alert rules (in Sentry):**
- **A new issue is created → email** the operator. This is the main alert.
- **`message` equals `feedback_received` → email.** Send it per event while volume is low, or as an hourly or daily digest once it isn't.
- **Optional:** an issue tagged `route` seen more than N times in 1 h → email, for a route that has started failing hard.

**Turning it off:** delete `SENTRY_DSN` in the Render dashboard. The redeploy that follows starts with alerts dark, and no code change is needed.

---

## Pre-ship simulator gate (2026-08-08)

> **RETIRED (2026-08-15, D-056 — extending D-P1-08).** Maestro/simulator work is retired
> **entirely**: no flow authoring, no runs, no captures, for any change. TestFlight is
> primary QA; automated evidence is `check-*.js` suites + unit tests; `FTF_SKIP_SIM_GATE=1`
> is the standing posture for the pre-push hook. Everything below is historical.

`main` auto-deploys (Render) and feeds EAS → TestFlight, so the Maestro/simulator check
sits **before merge/push to `main`**. CI cannot run the iOS simulator (no free macOS
runner), so the run is local and the enforceable artifact is the **evidence**, not the
execution — the operator keeps the decision, the system keeps the receipts.

### Risk-tier matrix (operator-owned; deviations are decisions, recorded in the feature's scope block)

| Tier | Change class | Required before merge to `main` |
|---|---|---|
| 1 | Mobile screen / navigation / state change | Full smoke suite (11 flows) + the feature's own flow, on sim **+ `mobile/scripts/screen-capture.sh --screen <touched>` for every screen whose visuals changed** |
| 2 | Mobile logic touched, no UI change | Feature's flow + affected smoke subset **+ run `mobile/scripts/screen-freshness.sh`; re-capture only the screens it flags** |
| 3 | Backend route/schema consumed by mobile | Smoke subset that exercises the route |
| 4 | Backend-only, web-only, docs-only | No sim run; pytest / `tsc --noEmit` (CI covers these) |

### Evidence

After the run, do both:
1. Append the result to `living-memory/TEST_LEDGER.md` (flows run, pass/fail, sim device, SHA).
2. Write `qa/sim-runs/last-sim-run.json` (gitignored, per-machine):
   ```json
   {"date": "YYYY-MM-DDTHH:MM:SSZ", "sha": "<commit tested>", "tier": 1,
    "flows": ["smoke/01", "..."], "result": "pass"}
   ```

### Enforcement

`githooks/pre-push` blocks a push to `main` that includes `mobile/src` changes unless
`qa/sim-runs/last-sim-run.json` records a passing run on a commit that is an ancestor
of what's being pushed. Install once per clone:

```bash
git config core.hooksPath githooks
```

Escape hatch (operator decision, deliberately loud): `FTF_SKIP_SIM_GATE=1 git push …`
— the hook prints that the gate was skipped; record why in TEST_LEDGER. This is
the intended mechanism for **express-lane** pushes (operator-declared quick
fixes — CLAUDE.md §Conventions "Feature gates" → "Rigor is an operator
decision"); a one-line ledger note (`express: <what> — gates skipped by
operator`) is the whole ceremony.

### Screen library (capture freshness)

`screens/` is the committed capture library: every mobile screen in every state
(`screens/mobile/<screen>/<state>.png`), taken hermetically from the real app on the
canonical simulator. It exists so design work starts from what the app *actually* looks
like instead of from memory. Two scripts own it — nothing else writes there:

| Script | Cost | What it does |
|---|---|---|
| `mobile/scripts/screen-freshness.sh` | < 1 s, no sim | Rehashes each screen's declared source files against `screens/manifest.json`. Exit `0` fresh · `1` stale · `2` no manifest. `--quiet` for scripting. |
| `mobile/scripts/screen-capture.sh --screen <x>` | 4–7 min, needs sim | Re-captures screen `<x>` in every state and rewrites its manifest entry. `--interactive` leaves the sim parked in that state instead. |

**Evidence is the manifest**, not the run: `screens/manifest.json` records each capture's
flow, profile, injections, `captured_at`, and the source-file hash that freshness compares
against. A screen is "captured for this change" exactly when its manifest hash matches HEAD.

The pre-push hook **warns, never blocks**, when a push touches `mobile/src/screens/**`
without any `screens/` path in the same range — capture freshness is a design-truth
obligation, not a ship blocker. The scope block's capture-delta row (§3 of
`docs/templates/feature-scope.md`) is where the intent gets declared up front.

Details, layout conventions, and the mockup-agent contract: `screens/CLAUDE.md`.
Prereq: `brew install pngquant` (the runner falls back to `sips` downscale with a warning).

### Failure symptom / lever

- Hook blocks unexpectedly → the marker is stale (different machine, or the sim run
  predates a rebase). Re-run the required tier; don't reach for the escape hatch first.
- Hook silent when it should block → `git config core.hooksPath` unset in this clone.
- Capture warning on every push → a screen's source moved but was never re-captured. Run
  `screen-freshness.sh` to see which, then `screen-capture.sh --screen <x>`.

---

## Database

- **Local:** SQLite at `data/trade_finder.db`. Back up by copying the file.
- **Prod:** Postgres via `DATABASE_URL`. Take a Render snapshot before destructive changes.
- **Schema source of truth:** `backend/database.py`.
- **Migrations:** No migration tool. `_migrate_db()` in `database.py` applies idempotent additive ALTERs and seeds `model_config` defaults via INSERT OR IGNORE on every startup. For destructive changes, write a one-off script and run it manually.

### Orphaned-overhaul sweep (legal R28.22 d2, 2026-10-29)

A background DELETE in the cleanup loop. It runs once per process, on the first tick, 5 minutes after boot (`server._sweep_orphaned_overhauls_once` → `accounts.delete_orphaned_overhauls`).
- **What it removes:** team overhauls whose owner account no longer exists, with their offers, roadmaps, attempts and reservations, and child rows whose overhaul is already gone. These are accounts deleted, or entry users purged, before account deletion covered overhauls (#540).
  - An owner is **live** while a `users` row, a durable `sessions` row, or an `accounts` row (as the `acct_` alias or the bound Sleeper id) names their `account_user_id`.
  - An overhaul is also swept when its owner's `users` row was created more than an hour after it, which means a new account under a reused id. The exception is an owner with a durable session or `accounts` row no newer than the overhaul: they were live when they made it, and their `users` row only landed late.
- **Logs:** a success logs `Deleted N overhaul(s) whose owner account no longer exists, and M row(s) under them`, and logs nothing when there's nothing to do. A failure logs `orphaned-overhaul sweep failed (<ErrorClass>); retried next tick` and tries again next tick. Neither ever carries ids: the failure line logs the class only, because a DB error's text holds the statement's parameters.
- **If it misbehaves:** set `FTF_DISABLE_CLEANUP_LOOP=1` to stop the whole loop (tests do), or revert #540. Rows already swept are gone. They're data the owner asked to delete, so there's nothing to restore.

---

## Migration DDL never blocks boot

Why this exists: on #416's deploy, the boot spent about 90 s in `init_db`.
- `_migrate_db()` ran every listed `ALTER TABLE … ADD COLUMN` (112) and every `CREATE INDEX IF NOT EXISTS` (15) on every boot.
- On Postgres the ALTER takes ACCESS EXCLUSIVE and the CREATE INDEX takes SHARE, both **before** checking whether the object already exists.
- The new instance's DDL queued behind the still-serving old instance, and the old instance's queries then queued behind the DDL.

How it works now (`backend/database.py`, `_SchemaSnapshot` / `_run_guarded_ddl`):
- **Precheck.** `_migrate_db` reads each table's columns and indexes once, and skips any column or index that already exists. A normal boot therefore issues **no** ADD COLUMN and **no** CREATE INDEX. Only the two `DROP INDEX IF EXISTS` no-ops remain; they take no lock when the index is absent.
- **Catalog reads cannot hang.** On Postgres each read runs on its own short-lived connection that first runs `SET lock_timeout = '3s'`, and that connection is closed before any DDL.
  - A lock-busy read fails the boot with `MIGRATION_LOCK_BUSY <table>`. It does not fall back to "assume nothing exists", which would retry every column.
  - Any other read error keeps the old fallback: that table's DDL just runs.
- **Lock guard for missing DDL (Postgres).** Each statement runs in its own transaction after `SET LOCAL lock_timeout = '3s'`. A missing **column** also gets `SET LOCAL statement_timeout = '30s'` (ADD COLUMN is metadata-only). A missing **index** gets **no** statement_timeout, so a build that has its lock is never cancelled.
  - On `55P03` (lock_not_available) or `57014` (query_canceled) it retries up to 10 attempts, about 1 s apart (about 40 s at most).
  - If the table is still locked, it logs at ERROR `MIGRATION_LOCK_BUSY <table>.<col>` (or `<index>`) and **raises**, so `init_db` and the boot fail.
  - Any other error is swallowed as before (the "already exists" race).
- **SQLite:** same precheck. No SET, no retry.

**Why it fails instead of serving:** readers need every metadata column.
- SQLAlchemy Core `select(<table>)`, and any insert that lists every metadata column, names every declared column. Postgres rejects one that is not there yet.
- For example, a missing `deck_impressions.evidence_tier` would fail every deck evidence write.
- A missing `deck_candidate_sets.candidates_packed` would fail the prepared-offer reads.
- A missing `overhaul_attempts.provider_status` would fail every overhaul status read.

**Fail-boot is safe only because prod preloads.**
- Render's default `GUNICORN_CMD_ARGS` includes `--preload`, so `init_db` runs in the gunicorn master before the port opens. A failed boot never takes traffic: the deploy fails and the old instance keeps serving.
- **Without** `--preload`, the master opens the port first. Then a failing worker boot exits only after traffic has switched to it.
- Making `--preload` explicit in `render.yaml` is release-lead's call.

**Shipping a column or index:**
- A deploy that adds a column goes out in a **quiet window**: low traffic, and no long-running cron or job holding the table.
- While the guard retries (up to about 40 s), the old instance's queries on that table can stall up to 3 s per attempt, queued behind the waiting ALTER.
- **If the boot fails with `MIGRATION_LOCK_BUSY`:** the old instance keeps serving, so nothing is down. **Redeploy** in a quieter moment.
- **Never hand-edit the prod schema.**
- **A new index on a large table** must be built `CREATE INDEX CONCURRENTLY` **off the boot path**, as an operator one-off or a migration script with a lock_timeout. See the C8 retention note beside `deck_impressions`' indexes in `database.py`. The boot guard only bounds the lock wait. A plain build still blocks writes for the length of the scan once it has the lock.
- **`build.sh` imports `backend.server`**, so `init_db` also runs during the Render build. A lock-busy failure there hides behind the "Sleeper cache bake skipped" message. Read the build log, not only the deploy log.
- **Check it landed:** the boot completes, and `\d <table>` in psql against `DATABASE_URL_PROD` shows the column or index.

---

## Feature flags

- Edit `config/features.json` and commit/deploy, OR
- `POST /api/feature-flags/reload` to re-read without restart, OR
- Set `FTF_FLAGS` env var for process-level overrides.
- Don't roll back `account.settings_hub` after the 11-06 build: the flat Settings fallback deletes without the LEG-S6 Apple code (#446).

---

## Owner-proof decoder activation

`FTF_OWNER_PROOF_FAST_JSON` defaults **off**, even when the pinned `orjson`
dependency is installed. Only the exact value `1` at process startup opts in.
Unset, empty, `0` and other values use the standard decoder without importing
`orjson`. This is not an `FTF_FLAGS`/hot-reload switch: enabling or disabling it
requires restarting all backend processes. A missing optional package still
falls back to standard decoding.

**Keep production off until representative overlapping-worker load evidence is
reviewed.** The single-worker decoder parity/latency tests do not establish
capacity. Existing pinned/opponent/forced requests can overlap and superseded
background workers can keep running; deduplication does not impose a global
admission bound. Validation must exercise those actual scheduling paths with
synthetic realistic large rosters, ordinary and selected searches, preference
changes, and cancelled/superseded work. Compare default-off and opt-in on the
same workload, preserving full ranked/frozen proof output and every validation.
Measure peak and end memory for the whole service, simultaneous workers, CPU,
first durable publication, errors/timeouts and remaining capacity under sustained
repetition. Include the deployed worker/process count and the single-instance
2 GB memory limit; do not extrapolate safe concurrency from the 60-second idle
production samples. Independent review must assess that headroom before any
activation.

The local 6,430-card single-worker fixture gained seconds but showed a repeatable
peak-memory increase (807.0 to 875.2 MB in one clean pair). This optimization
alone does not meet the universal 200 ms first-card goal. Evidence and limitations
are in [current trade delivery scope](plans/current-trade-delivery/scope.md#local-proof-decoder-candidate--2026-11-06).
After the capacity gate, the authorized operator may set the startup variable to
`1`, restart, and verify the actual process configuration and service metrics.
Rollback is to remove it (or set `0`) and restart all backend processes; it needs
no data purge or ranking/model-policy change. No production environment change
is authorized or performed by the code/test rollout itself.

CI opts the complete backend suite in, while fresh-process negative tests cover
default-off, non-`1` values, package absence and the inability to toggle a running
process by modifying its environment.

---

## Free-agent moves kill switch (`sleeper.send_add_drop`, D1)

The app makes Sleeper free-agent moves on the user's behalf only while `sleeper.send_add_drop` is on **and** the captured shapes are in the code (`sleeper_write.FA_MOVE_SHAPES_CAPTURED`). A move has no undo, so the lever is the env var, not the file:

- **Kill it:** on Render, set `FTF_FLAGS` to include `"sleeper.send_add_drop": false` (merge with whatever `FTF_FLAGS` already holds; it is one JSON object) and let the service restart. `FTF_FLAGS` beats `config/features.json`, so no deploy and no build. `POST /api/feature-flags/reload` re-reads it without a restart.
- **What users see:** `POST /api/league/free-agents/move` answers 404 `feature_disabled`; the next `GET /api/league/free-agents` says `move.mode: 'handoff'`, so the claim sheet offers "Open in Sleeper to claim" (state 1). A sheet already open falls to the hand-off on its next tap (the 404). Nothing in flight is cancelled: a move already sent stays in Sleeper.
- **What it doesn't touch:** consent and move records stay (append-only, R15.3); grants keep their own 7-day clocks. `/api/platform-write-consent` never follows the flag, so Settings › Leagues › Stop roster moves still works while moves are off (it needs a verified session, like the move itself). Trade sends (`trade.send_in_sleeper`) are unaffected.
- **The flip on** is the operator's, under D6 for launch (`docs/plans/sleeper-fa-write/scope.md` §5): `FTF_FLAGS` with `true`, then the scope's TestFlight checklist straight after, and back to `false` on any failure.
- **MFL (D1 Update 1):** the same lever with `"mfl.send_add_drop": false`. Off (or the shapes unverified), an MFL league's sheet goes back to its NO_ADD_REASON text (`move.mode: 'unsupported'`) — there is no MFL hand-off button. MFL returns no transaction id, so for a disputed MFL move read the league's transactions in MFL itself.
- **Reading the records** (support, a disputed move): `platform_write_moves` by `attempt_id` (two rows: `sent`, then `result`; a `sent` row with no `result` or `result = 'unknown'` means the outcome was never confirmed, so check the user's Sleeper transactions), and `platform_write_consents` for the grant that covered it (`consent_id`). Neither holds a token.

---

## Trade engine flags + kill switch

The trade engine is selected by flags in `config/features.json` (reload via `POST /api/feature-flags/reload`, or override with `FTF_FLAGS`):

- `trade_engine.v3` — Tier 3 optimizer (`backend/trade_optimizer.py`)
- `trade_engine.v2` — Tier 1/2 scorer in `backend/trade_service.py`
- Tier 2 features toggle independently within v2: `trade.marginal_value`, `trade.outlook_blend`, `trade.likes_you`, `trade.fuzzy_match`, `trade.thompson_deck`, `trade.deck_diversity`
- `trade.three_team` — 3-team cycle cards (Tier 3)
- `trade.value_core` — the value-core engine (`backend/value_core/`). For the jobs it serves it replaces everything above, so flipping `trade_engine.*` does not change a value-core deck; its own kill steps are in [Value-core bench](#value-core-bench-freeze--run--recall--blind-grade)

**Kill-switch order** (bad cards / latency / errors after a trade-engine change):

1. `trade_engine.v3: false` → falls back to the v2 engine.
2. Still bad: `trade_engine.v2: false` → falls back to the legacy scorer (kept byte-for-byte unchanged).

No data migration either way; users just get the other engine's decks on next generate. See [ADR-002](adr/adr-002-trade-engine-v2-v3-rebuild.md) and [config-reference.md](config-reference.md).

**Offline validation scripts** (read-only, never write to the DB — run from repo root):

```bash
python3 -m backend.scripts.replay_trade_decisions   # regenerate historical decks legacy vs v2;
                                                    # reports precision@5, like recall, match@5,
                                                    # multi-player share, gen time
python3 -m backend.scripts.calibrate_elo_value      # Spearman check of elo_to_value(seed) vs
                                                    # dynasty_value(search_rank); PASS at ≥ 0.98,
                                                    # plus a grid/level-fit for elo_value_k
```

---

## Runtime tuning

`model_config` table is editable live (requires `X-Cron-Secret: $CRON_SECRET`):
```
curl -H "X-Cron-Secret: $CRON_SECRET" .../api/admin/config              # read all
curl -H "X-Cron-Secret: $CRON_SECRET" -X PUT .../api/admin/config/<key> # update one
```
See [config-reference.md](config-reference.md) for keys. All `/api/admin/*`
endpoints, `/api/debug/log`, and `/api/feature-flags/reload` share this auth.

**Keep / untouchable rule (`owner_untouchable_hard`).** 1 (default) = a generated owner card never
sends a manager's Keep player (the viewer's own give pin excepted). To restore the older
premium-return rule without a deploy: `PUT .../api/admin/config/owner_untouchable_hard` with
`{"value": 0}`; back with `{"value": 1}`. Takes effect on the next deck request (the knob is in
every job's and stored page's request signature, so nothing built under the other value is served).
Expect thinner decks for users with many Keep marks; the roster-setup guard note past ~40% Keep
is the user-facing warning.

---

## Presentment-rules tripwire (`trade.presentment_rules`, G6 2026-08-16)

Every trade job logs an INFO line `trade-job <id>: presentment kills={'R1':…,
'R2':…, 'R3':…, 'R5':…, 'R4':…} served=<n>` (R1/R2/R3/R5 are
construction-candidate kills — enumeration-scale numbers are normal; R4 is
distinct excluded keys; `served` is the post-ghost count). A WARNING with the
grep-able prefix **`presentment-tripwire`** fires only when a deck is thin
AND the rules' own kills explain the thinness (`served < 5 AND served +
rule_kills > 15`) — decks thinned by fairness/surplus never fire it.

Response: identify the dominant rule in the logged counters, then kill that
rule live (deploy-free) via `PUT /api/admin/config/<knob>`:
R1 → `max_overpay_frac = 0` · R2 → `pos_net_cap = 0` · R3 →
`pick_gap_frac = 0` · R5 → `need_gate_min_value = 0`. R4 has no knob; the
whole group reverts by flipping `trade.presentment_rules` to `false` in
`config/features.json` (one-line commit + deploy). Expect zero hits on
healthy leagues; contender-heavy leagues thin the most by design (#304 is a
contender complaint) — log any hit with its rule attribution in
`docs/feedback/items/304-positional-need-filter/status.md`.

---

## Negative-results memory (`trade.negmem`, 2026-08-22)

Feature docs: [`plans/negative-results-memory/`](plans/negative-results-memory/) ·
[ADR-015](adr/adr-015-negmem-soft-prior-not-fourth-filter.md) · knobs in
[config-reference](config-reference.md#negative-results-memory-flag-tradenegmem--trade_service_default_cfg-db-seeded).
Operator surfaces are **scripts, not routes**: `python3 -m backend.scripts.negmem_readout
--user <id> --league <id> [--as-of ISO] [--prod]` prints the §7.1 dump (the substance of
the [TestFlight checklist](plans/negative-results-memory/testflight-checklist.md)), and
`python3 -m backend.scripts.negmem_rfps` computes the graduation metric. Two pack queries:
`scripts/negmem-stamp-rate.sql`, `scripts/negmem-gr4-joint.sql`.

1. **negmem stamp-rate < 100% on allowlisted leagues while `trade.negmem` is ON** ⇒ map
   builds are failing silently (flag ON + no `negmem` keys is the failure signature —
   failure is in the data, never inferred from absence). **Triage order:** stamp rate →
   degraded notes (`negmem_note` on job dicts / `{degraded:true}` stamps) → the knob
   triple (`negmem_strength` / `negmem_floor` / `gen2_accept_prior_strength`).
2. **negmem degraded-rate > 1% of jobs over 24h** ⇒ set `negmem_strength = 0` and
   investigate; the measurement window is censored at the flip timestamp (PRD §8.3).
3. **Any PRD §8.3 guardrail breach at any time** ⇒ `negmem_strength = 0` (deploy-free). A
   breach plausibly originating in the acceptance prior additionally takes
   `gen2_accept_prior_strength = 0` (or rung 1: flag off) — **`negmem_strength` does NOT
   govern M2.**
4. **Kill M2 via the GLOBAL knob only** (`PUT /api/admin/config/gen2_accept_prior_strength`
   = 0, i.e. `scripts/set_knob.py`), **NEVER an arm overlay pin** — arm overlays are
   bake-off instruments, not kill switches, and the feed guard fires on the job-level
   GLOBAL read, so only the global knob verifiably empties the feed. A per-arm pin with a
   nonzero global leaves the feed populated and `acceptance_prior` computing the raw
   unshrunk ratio.
5. **Flag flips and every `negmem_*` / `gen2_accept_prior_*` knob move land at bake-off
   ROUND BOUNDARIES only** (GR3 — a mid-round flip censors the window,
   [ADR-014](adr/adr-014-bakeoff-serving-rounds.md)).
6. **GR4:** p5 of (`negmem_m` × `final_score`/`base_score`) on allowlisted non-bake-off
   rows **< 0.15** ⇒ raise floors. First check the known downward pollution (the diversity
   penalty rides the same ratio) before concluding real compounding.
7. **The stamp-rate query returns ZERO ROWS (empty denominator) while the flag is ON** ⇒
   the allowlist file is missing, unparseable, or empty — check the build warning log and
   the readout's `allowlisted` field before assuming build failures. (`config/negmem_leagues.json`;
   `["*"]` is the every-league wildcard.)
8. **"A partner's cards moved for one deck and then settled"** ⇒ likely a min-evidence
   crossing, not a bug: the curve steps at the threshold. Compare the readout's
   `n_decayed` for that partner's cells against `negmem_min_evidence` — a value hovering
   just either side confirms it. To soften the step, raise `negmem_sat_k` (step size =
   `(1 − negmem_floor)/(1 + negmem_sat_k)`: 0.10 at k=3, 0.05 at k=7, 0.02 at k=19);
   deploy-free, at a round boundary, and note that a higher k also flattens mid-range
   damping.

**Reading zeros.** `dropped_unmapped_partner_ids: 0` in the readout means "no count taken"
whenever `m2` reads `killed (…)` or `degraded` — the M2 queries never ran. Always read that
counter together with the `m2` annotation. Likewise `likes_net` is pre-clamp and
readout-only: `n_decayed + likes_net` does not reconstruct the gross evidence.

## Value-core bench (freeze / run / recall / blind grade)

Feature docs: [`plans/value-core-engine/`](plans/value-core-engine/) · [ADR-024](adr/adr-024-value-core-engine.md) · flag and knobs in [config-reference](config-reference.md#flags--value-core-trade-engine-2026-09-30-ships-off). The bench is how the value core earns wider serving. Four operator-run CLIs, run from the repo root, none wired to the server.

**Private outputs (all four tools).** Every output path must not exist yet; the tools refuse to overwrite. Files are written mode `0600`. Stdout carries aggregate numbers only, never user ids. Frozen files, result dirs, card sets and grade keys hold real rosters and boards: never commit them, never paste their contents into a report, and keep them outside the repo or in a gitignored scratch dir.

**1. Freeze the bench** (prod read-only; credentials from `secrets.local.env`):

```bash
python -m backend.eval.value_core_bench freeze --secrets secrets.local.env \
  --league <ID> [--league <ID> ...] --output <PRIVATE>.json
```

It connects through `prod_analytics._connect_readonly` and asserts `SHOW transaction_read_only` returns `on` before any read, raising otherwise. It reads `leagues`, `league_members`, `draft_picks` (platform picks, top 6 per owner), `member_rankings`, `players`, `player_value_history` and `league_preferences`. Sleeper leagues also get lineup slots, roster capacity and standings from the Sleeper public API. Other platforms get the default lineup, no roster-size rule and no standings. A league with no `league_members` rows cannot be benched: check the printed summary counts (`leagues, teams, assets, boards, standings_leagues`).

**2. Run variants and read the verdict:**

```bash
python -m backend.eval.value_core_bench run --frozen <PRIVATE>.json --output <NEW_DIR> \
  [--variant NAME=overrides.json ...] [--seats all|boarded]
```

A variant file holds `{"core": {...}, "rank": {...}, "standings_weight": x}` overrides on top of the defaults (core keys are `CoreConfig` field names, e.g. `band`, `gain_band`, `throwin_min_ratio`). For every league and seat the tool runs the pipeline and computes the guardrails on the first 30 cards. Each seat's snapshot carries every other seat's frozen board as a partner board, shrunk the way the server shrinks one (`adapter.partner_board_from`), so throw-ins to partners are benched the way they are served. It writes `results.json` and one `cards-<variant>.json` blind-grade card set per variant, then prints a markdown table with one row per variant (the card count, the three pooled rates, the worst seat's acquired-asset appearances, near-duplicates and repeat acquisitions, and the verdict), followed by one `verdict <variant>: PASS|FAIL` line per variant.

| Guardrail | Definition | Target |
|---|---|---|
| Insult rate | share of cards where the other side loses more than 20% of the raw market value it gives up | < 3%, pooled |
| Real-piece-back share | best incoming asset starts in the viewer's post-trade lineup or is worth at least a Late 1st | ≥ 70%, pooled |
| Median value given | median of (get − give) ÷ give | ≥ −10%, pooled |
| Max acquired appearances | most cards any one acquired (received) asset appears in, first 30 | ≤ 3 on every seat with a card |
| Near-duplicates | first-30 cards that repeat an earlier card's trade idea (same partner and headliners; only minor pieces or pick years differ) | 0 on every seat with a card |

`PASS` needs all five. Repeat acquisitions (the same headliner, or a pick, from the same partner), `max_partner_cards` and `max_asset_appearances` (both sides) are reported per seat but not gated. On a `FAIL`, tune in a new variant file and re-run; do not move a live `vc_*` knob to try a variant. Per-seat rows in `results.json` carry the pass flags and the core diagnostics (`truncated_partners`, `budget_exhausted`, reject counts per rule), which show which rule or cap is responsible.

**3. Real-trade recall** (committed fixtures, no network):

```bash
python -m backend.eval.value_core_recall --fixtures backend/tests/fixtures --output <NEW_DIR> \
  [--variant NAME=overrides.json]
```

It rebuilds the in-season two-team trades in the committed Sleeper fixtures (FFV3 2022–2025, Lakeview 2024–2025) from the week-before rosters and dated DP values. It reports exact and close recall@10, the share of real trades that are in the fair pool, why the rest failed, and a band calibration: `recommended_band` is the band that would admit 80% of the real trades. This is a baseline, not a gate. The fixtures carry no ages and only the traded picks, so outlook is neutral here. Do not change `vc_band` or `vc_gain_band` from this number without the operator. The recommendation is symmetric (it fits the absolute log ratio), while the live band is asymmetric: the viewer may overpay by up to `vc_band` but gain at most `vc_gain_band`.

**4. Blind grade:**

```bash
# incumbent's actually served cards (prod read-only)
python -m backend.eval.blind_grade served --secrets secrets.local.env --user <ID> --league <ID> [...] --output served.json
python -m backend.eval.blind_grade export --cards A.json --cards B.json [...] --per-variant 40 --seed 7 --output <NEW_DIR>
python -m backend.eval.blind_grade import --sheet <NEW_DIR>/grade-sheet.csv --key <NEW_DIR>/key.private.json
```

`served` reads the latest Trades deck per league served in the last 30 days (`SERVED_LOOKBACK`), skipping Calibration refresh decks, decks whose evidence contradicts itself, and decks holding a card whose partner deleted their account (`partner_redacted`: the partner is a token and their inputs are gone, so the card can't be graded fairly; models-lead M2 (a)). It takes the top `--top` cards (30) by displayed position, after removing withdrawn cards nobody saw. Its stdout summary names `leagues_without_deck` (no gradeable deck in 30 days: pick another league or seat) and `leagues_with_no_cards` (a deck was found but gave 0 gradeable cards, every chosen card lacking a full row: also pick another league or seat), and counts `skipped_no_row` (chosen cards with no full row, never back-filled). It also prints `skipped_decks_in_lookback_by_reason` (the CardSet's `skipped_decks_by_reason`): every ungradeable deck in the 30-day lookback, by reason, in every league and older than the graded deck too. A `pack_integrity` or `withdrawal_conflict` count there is also a flip-read G1 / G8 signal.

`export` samples 40 cards per variant, merges identical trades, shuffles, and writes `grade-sheet.csv` plus `key.private.json`. The sheet names no variant, and its reasons column is blank by default (`show_reasons=False`), because engine-specific phrasing would reveal the source. Give graders the CSV only, never the key. Grades are integers 1–5 (blank = ungraded). Tags are `;`-separated from `same_guy_again`, `too_small`, `never_accept`, `wrong_my_window`, `wrong_their_window`, `junk_filler`, `overpay`. `import` rejects anything else and names the card, then writes `summary.json` next to the sheet: per-variant mean, share graded 4 or more, and tag counts. Target: mean ≥ 4.0 and clearly above the incumbent.

**Kill switch.** A value-core failure while building a deck is logged (`value-core: deck build failed … falling back to the legacy engine`) and that job is finished by the legacy engine, so a rising count of that log line is the signal to act.

1. **Stop it:** set `trade.value_core` to `false` (a `config/features.json` change, or an `FTF_FLAGS` override), then `POST /api/feature-flags/reload`. The safety signature changes, so the next `/api/trades/generate` runs the legacy engine and no cached value-core deck is reused.
2. **Narrow it (deploy-free):** `vc_testers_only` → `1` with `scripts/set_knob.py` or `PUT /api/admin/config/vc_testers_only` (`X-Cron-Secret`). Serving returns to the tester allowlist only.

**Reading the job log.** Each value-core job logs one INFO line: `trade-job <id> value_core: partners=… packages=… checked=… fair=… served=… truncated=… budget_exhausted=… core_ms=… total_ms=…`. The only thing that sets `budget_exhausted` is the 30 s safety ceiling (pathology), always together with `CoreDiagnostics.safety_ceiling_hit`. The core is bounded by its check caps, never by the clock, so this is not load. A ceiling run never reaches this INFO line, because the job refuses the partial pool (head-eng ruling 15). Look instead for two ERROR lines: `value-core: safety ceiling … hit; stopped with N/M partners done, K pairs checked` and `trade-job <id> value_core: safety ceiling hit (…); refusing the partial pool`. The job ends with error `value_core_failed`. Check for a machine stall (a frozen or starved process, a paused instance) or a pathological input (an extreme roster or package count), not traffic. `truncated` counts partners that hit the per-partner keep cap or the check cap. A standings failure logs `value-core: standings unavailable league=…` and the job continues with windows from roster age and picks only.

### Gate 2 — Calibration (in-app blind grading)

**Current posture (2026-11-25, owner launch ruling): testers only.** `grading.blind` is **false** in `config/features.json` and its three mirrors, and `server._calibration_allowed` again requires the session's user id or league user id on the tester allowlist (`FTF_TESTER_ALLOWLIST` ∪ `config/tester_allowlist.json`). An allowlisted account gets the flag from a running `calibration_rollout` experiment filed in the **`operator` layer** (see "To restrict Calibration to testers again" below for its fields); the owner launches it in production. Every product layer already holds a running full-range rollout, so `operator` (added 2026-11-25, allowlist-targeted operator rollouts only; `validate_spec` refuses it without `is_tester_allowlist: true`) is the only layer it can launch in. The layer exists only after this code is deployed, so there is a short window after the deploy when Calibration is off for everyone, the owner included, until the experiment is launched. Everyone else gets no Calibration tab and a 404 on every `/api/grading/*` route. Founders' review lives inside the Calibration tab, so a founder needs both: the allowlist entry plus the overlay for the tab, and `founder.review` plus `FOUNDER_ACCOUNTS` plus a verified session for the `/api/founder/*` routes (those routes do not read `grading.blind`). Kill in this posture = stop the experiment (routes 404 within the 60 s experiment cache; the tab disappears at the next launch). The rest of this section describes the 2026-10-05 posture (on for everyone) and still applies to the steps themselves.

Feature docs: [`plans/blind-grading/`](plans/blind-grading/) · flag row in [config-reference](config-reference.md#flags--value-core-trade-engine-2026-09-30-ships-off) · routes in [api-reference](api-reference.md#calibration--blind-grading-apigrading-flag-gradingblind-on-for-every-app-user) · tables in the [data dictionary](data-dictionary.md#blind-grading-tables). Step 4 above is the operator's CSV; Calibration asks the same question inside the app, of every app user, against the deck they were actually served. `grading.blind` is **on for everyone** in `config/features.json` (operator, 2026-10-05: under ten users, TestFlight-only) and `server._calibration_allowed` returns `True`, so there is no allowlist to edit and no experiment to run. Two production writes, each held for operator approval: the deploy with the flag on, and the pre-generation call.

`CRON_SECRET` lives in `secrets.local.env` — read it from there, never paste it into chat.

```bash
export CRON_SECRET="$(grep -E '^CRON_SECRET=' secrets.local.env | cut -d= -f2-)"
export FTF_PROD=https://fantasy-trade-finder.onrender.com
```

**1. Deploy with the flag on.** `grading.blind: true` in `config/features.json`, mirrored in `backend/tests/fixtures/flags/release.json`, `profiles-on.json` and `onboarding-v2.json` (`test_flag_registered_default_off_and_shipped_on_mirrored` pins the mirror; the code default in `feature_flags.py` stays false). Deploy, or `POST /api/feature-flags/reload`. Keep `trade.value_core` **false** while grading: a user being served value-core decks would fail the 14-day freshness rule, because the current arm reads only legacy-attributed rows. On the device: force-quit and relaunch — tab presence is decided once at mount from the cached map, which the background refetch then replaces, so the first launch after the flip may still show the old bar; relaunch once more. Expected bar: **Rank · Acquire · Calibration · Matches · League**.

**2. Pre-generate every session** so nobody has to open Acquire first:

```bash
curl -X POST -H "X-Cron-Secret: $CRON_SECRET" "$FTF_PROD/api/admin/grading/pregenerate"
# → 202 {"candidates": 8, "building": 6, "already_open": 2, "skipped": {}}
```

A candidate is a user with a qualifying current-engine deck served in the last 14 days (`blind_grading.MAX_DECK_AGE_DAYS`) in a league they are a member of; cards whose players have since moved are dropped regardless. The `building` sessions are built one after another on a single daemon thread (`grading-pregenerate`), each ending `open` or `failed` — allow a couple of minutes, then check with `include_open=1` below. Re-run freely: open sessions are resumed (`already_open`), building ones are re-kicked, and a duplicate build writes nothing. `skipped` counts refusals by `GradingError` code (`needs_fresh_deck`, `league_not_synced`) plus `error` for anything unexpected (logged). A user with no fresh deck is not a candidate: they open Acquire for the league, then Calibration › Start, exactly as before. Nothing else is needed on the device — Calibration › Start resumes the pre-built session.

To build for a user with **no fresh deck** without waiting for them to open Acquire, name the pairs (2026-10-07) — each pair's Acquire deck is refreshed first with the weekly-replenishment path, then its session is built:

```bash
curl -X POST -H "X-Cron-Secret: $CRON_SECRET" -H "Content-Type: application/json" \
  -d '{"targets": [{"user_id": "<sleeper id>", "league_id": "<league id>"}]}' \
  "$FTF_PROD/api/admin/grading/pregenerate"
```

→ `202 {"targets": n, "rebuild": false, "refresh_rosters": false}`. **Add `"refresh_rosters": true` for any league nobody has opened lately** — stored rosters only refresh when a member opens that league in the app, and on 2026-10-09 several leagues were 6–8 weeks stale (76–139 player moves). It re-reads Sleeper leagues only; MFL/ESPN rosters still need their owner to open the league. After an engine change, add `"rebuild": true` to replace each pair's **unanswered** session with one built on the new engine (a session with any graded or skipped card is kept; the retired one becomes `failed` / `superseded`). Read the new engine's results with `report?since=<deploy time>`. A refresh is a full trade job (tens of seconds each on the one worker), so keep the list short and don't deploy while it runs — a restart kills the daemon thread (re-POST to finish; open sessions are resumed). Check with `include_open=1` below; a pair that failed is logged as `blind-grading: target …`. The refreshed deck is also what the user sees in Acquire, like any weekly refresh.

**Fit arms (2026-10-09; automatic since 2026-10-14).** Every new deck now gets the fit arms right after its build, including decks users start themselves and the pre-generation routes' decks. The route below is only for decks built before 2026-10-14. Fold the two fit-engine arms (`fit_a`, `fit_b`) into every open session, or only named pairs:

```bash
curl -X POST -H "X-Cron-Secret: $CRON_SECRET" "$FTF_PROD/api/admin/grading/add-fit-arms"
```

→ `202 {"sessions": n}`. Each session gets up to 20 cards per fit arm, merged with any identical trade and blind-shuffled into the unanswered positions; answered cards never move, and re-running skips sessions that already have the arms. Expect fewer than 20 per arm: mutual-fit trades that also pass the fairness rules are scarce (dry run 2026-10-09: A 1–18, B 0–6 per deck). Projections come from Sleeper's weekly feed; if it is down, B's redraft grades are all zero and its cards skew to dynasty value — check the `ros` block in the session's source.

**3. Read the report** once the graders are done. Completed sessions only by default:

```bash
curl -s -H "X-Cron-Secret: $CRON_SECRET" "$FTF_PROD/api/admin/grading/report" | python3 -m json.tool
# filters: ?since=2026-10-02   ?include_open=1
```

Read `overall.arms.value_core.mean` against `overall.arms.current.mean` (`overall.delta_mean` = value core − current), the per-arm `share_ge_4` (the share the grader would actually send) and `tag_counts` (why cards lose), and `by_grader[*].delta_mean` to see whether the verdict holds per grader or only in aggregate. Wait for **≥ 40 graded cards per arm** (about two complete sessions) before reading anything. The parent plan's bar is a value-core mean ≥ 4.0, clearly above the incumbent; the report computes no pass/fail — the verdict is the lead's and the operator's, recorded in `living-memory/DECISIONS.md`. `overall.shared` is how often both engines proposed the same trade; shared cards count for both arms and narrow the gap. Each `sessions[]` row carries its hidden `source` (deck job, engine version, config) and `counts` for audit. This route is cron-secret only and **not** flag- or audience-gated, so it stays readable after step 4.

**4. Kill = flag false.** `grading.blind` → `false` in `config/features.json` (and the three fixtures that mirror it) and deploy, or an `FTF_FLAGS` override plus `POST /api/feature-flags/reload` for an immediate, deploy-free stop. Every `/api/grading/*` user route 404s at once; a stale tab shows "Calibration isn't turned on for this account" until the next launch, when it disappears. The tables, the report and the pre-generation route remain. Don't empty `config/tester_allowlist.json` for this — other surfaces share it (`POST /api/test-users`, `vc_testers_only`), and since 2026-11-25 Calibration reads it again.

**To restrict Calibration to testers again** (the 2026-10-02 posture): restore the tester-allowlist check in `server._calibration_allowed` (its docstring says how — `_load_tester_allowlist()` on the session user id / league user id), set `grading.blind` back to false, add each grader's account id to `config/tester_allowlist.json`, and deliver the flag per unit through a `calibration_rollout` experiment overlay — layer `operator`, account unit, full-range buckets, targeting only `{"is_tester_allowlist": true}`, one `treatment` variant with `client_config.flags = {"grading.blind": true}`, launched with `override_underpowered: true`; field-by-field reasons in [lld.md §8.2](plans/blind-grading/lld.md#82-the-calibration_rollout-overlay). `server._grading_flag_for_caller` still resolves the overlay, so nothing else changes; kill in that posture = stop the experiment (routes 404 within the 60 s experiment cache).

**Local dev.** `grading.blind` is off in `config/features.json` since 2026-11-25, so locally turn it on with `FTF_FLAGS='{"grading.blind": true}'` and put your session's user id in `FTF_TESTER_ALLOWLIST` (or run the overlay against a local experiments table). Two prerequisites, or creation fails: run `POST /api/cron/value-snapshot` (`X-Cron-Secret`) first so `player_value_history` has today's rows — with no consensus values every market is 0 and the value core returns too few trades, which surfaces as a `failed` session with `error.code = "value_core_too_few"`; and open Acquire for the league so a legacy deck with `model_arm` set exists (`deck.signal_v2`, `suggestion.telemetry` and `trade.bakeoff` on, as in `config/features.json`).

**Draft tab rollback.** `draft.tab` went false on 2026-10-02 so Calibration could take the third slot; the Draft tab's code is intact. To bring it back for everyone: `draft.tab` → `true` in `config/features.json` and the flags fixtures that mirror it (`test_rookie_ranks_editable.py` pins the mirror), deploy or `POST /api/feature-flags/reload`; it returns at each user's next launch — except while Calibration is on, which keeps the slot. The Draft Room is reachable throughout via League › Rookie draft (`draft.room`) and the Acquire mode strip's Draft chip.

## Debug log

In-memory ring buffer (last ~200 entries; requires `X-Cron-Secret` — it leaks
usernames/user_ids/tracebacks, so it's operator-only):
```
curl -H "X-Cron-Secret: $CRON_SECRET" .../api/debug/log?n=100
```

> **Test users:** the `test_user_fp_*` username login bypass (`/api/sleeper/user`)
> is disabled in any non-SQLite (prod) environment. Seed test users only work
> against the local SQLite dev DB.

---

## Verified-session grace monitoring (account-auth P1)

While `auth.enforce_verified_writes` is **false** (grace), every mutating request from an unverified session emits exactly one log line in this stable format:

```
AUTH-GRACE unverified_write user_id=<uid> method=<POST|PUT|DELETE> path=</api/...>
```

Denials (verified controller exists / enforcement / hard route) log `AUTH-DENY unverified_write … reason=<verified_controller_exists|enforcement|hard_route>`; first-time verifications log `AUTH-VERIFIED first verified controller user_id=… via=sleeper`.

**Read gate (P2.5):** board-content reads from an unverified session whose user_id has a verified controller are denied the same way and log `AUTH-DENY unverified_read … reason=verified_controller_exists`. There is no read grace and no `AUTH-GRACE` read line — reads with no controller are simply allowed, so read denials only ever mean "squatter/second-device session for a verified account." Gated-route matrix: [api-reference.md §"The read gate"](api-reference.md).

The grace funnel (plan §2d — how many real users would P3 block?): grep Render logs (or `/api/debug/log`) for `AUTH-GRACE`, count distinct `user_id`s, and compare against `AUTH-VERIFIED` conversions. Flip the flag to true only when the unverified-writer count is ~0 or squatter-shaped.

| Symptom | Likely cause | Fix |
|---|---|---|
| Client gets 403 `{error: verification_required}` on writes | The user_id has a verified controller and this session isn't it (squatter / second device), or enforcement is on, or it's a hard route (`/api/trades/propose`, `/api/account/reset-rankings`) | Legit owner: re-run Connect Sleeper (SleeperConnectScreen) to verify this session. Squatter: working as designed |
| Client gets 403 `verification_required` on **reads** (rankings/tiers/trades/trends screens show "Verify your account to view your data") | Read gate (P2.5): the user_id has a verified controller and this session isn't it. Only ever fires post-verification — never during onboarding | Mobile: the VerifyAccountBanner appears automatically → Verify routes into SleeperConnect. Web/extension: no verification flow yet — the owner must use the verified mobile session (known limitation, carried to P3) |
| Nobody ever gets `verified: true` from `POST /api/sleeper/link` | The oracle probe (`verify_token_live`) is failing — look for `sleeper_link oracle inconclusive` (network/Cloudflare 1010: check `_BROWSER_HEADERS` still clears it) vs `oracle rejected` (Sleeper changed token semantics) | Same debugging surface as Send-in-Sleeper propose failures — see the capture runbook §C2 |

---

## Common failure modes

| Symptom | Likely cause | Fix |
|---|---|---|
| Smart matchup returns boring pairs | `ANTHROPIC_API_KEY` not set, or `smart_matchup_enabled=0` | Set the env var; flip the config |
| Tier colors disagree across clients | Drift in tier color tokens | See [cross-client-invariants](cross-client-invariants.md) |
| Trade Finder still locked after many ranks | Per-position threshold not met (10 each) | Rank more of the missing position |
| Empty deck only when `trade_engine.v3` is on (v2 returns cards) | v3 enforces lineup feasibility (`_STARTER_NEED` QB1/RB2/WR2/TE1) all-or-nothing: a roster that can't field a full lineup at every position makes *every* trade infeasible → zero v3 cards | Confirm the roster covers all four positions; a thin/incomplete roster (or a player-pool sync gap dropping a position) yields no v3 trades by design (TC-ENG-002) |
| Mobile can't reach backend | Not on tunnel; backend on different network | Run Expo with `--tunnel` |
| Push notifications not arriving | No `device_tokens` row, or pref bucket off, or quiet hours active | Check `notification_prefs`, `device_tokens`, and `notification_queue` for the user |
| Queued pushes never deliver | Cron ticks not firing | Verify Render cron schedule hits `/api/cron/*-tick` |
| Duplicate pushes for same event | `dedup_key` not set or differs across calls | Ensure `_send_typed_push` is given a stable `dedup_key` |
| "Action failed" on Matches Accept (feedback #8 → #35/#36 → #77) | Mobile builds ≤1.3.0 render Accept/Decline on **every** match tile — including already-decided ones (list shows all statuses, tiles never show decision state) — and surface any non-2xx as a generic "Action failed" toast. First tap 200s; every later tap on the same match hit the route's blanket `409 already_decided`. (The 2026-06-08 FB-01 fix removed the 500/KeyError class; the 409 was the residual case.) | Fixed 2026-07-09 server-side so old clients heal without an app update: re-sending the *same* decision → idempotent `200` (no second ELO signal); only a *conflicting* decision → 409. Current clients replaced Accept/Decline with Dismiss + Send in Sleeper (c079c91), so the route now mainly serves old builds + web |
| "Awaiting them" segment always empty on Matches (found via feedback #91) | `load_awaiting_trades` ordered `trade_matches` by a nonexistent `created_at` column (its timestamp is `matched_at`) → `AttributeError` for any user with ≥1 like, which the `/api/trades/awaiting` route's blanket `except` swallowed into `[]`. Silent because the route logs only a warning and the empty state looks legitimate | Fixed 2026-07-10 (`order_by matched_at`). Lesson: a bare-array endpoint that catch-alls to `[]` hides hard failures — check server logs for `get_awaiting_trades error` before trusting an empty segment |
| Suggested/default tiers absurd — dozens of "Elite" players, or stars defaulting to Depth/Bench (feedback #60/#69, "44 elite QBs") | Three stacked causes: (1) FB-76 — SF boards bucketed with 1qb_ppr thresholds (fixed 81a1934/b11a3d1, 1.3.0); (2) `apply_reorder` respread the whole board **linearly** from pool max→min, flattening the convex consensus value curve so any full Manual Ranks session pushed the top third of a position above the Elite floor; (3) `tier_config.json` bands were never calibrated to the consensus seed scale (then `elo = 1200 + value/10000×600`; since 2026-07-12 `data_loader.seed_elo_for_value`) — DP values decay steeply, so Starter/Solid sat nearly empty and e.g. the consensus TE1 defaulted to "Depth" in SF | Fixed 2026-07-10: `apply_reorder` now permutes existing Elos (occupancy-invariant), and bands recalibrated per (format, position) to rank-count targets (Elite ≈ top 5). Guardrail: `backend/tests/test_tier_occupancy.py` pins per-position occupancy against a checked-in DP snapshot — if consensus drifts far, refresh the fixture and re-tune `tier_config.json` |
| League tab Pending/Accepted tiles disagree with the Matches list (feedback #91) | Tiles counted `trade_matches` rows split by disposition status (`pending`/`accepted`) and ignored per-user dismissal, while the Matches list shows all statuses minus dismissed — so one match could read as a "trade available" under both labels (e.g. a pending match you'd already accepted your side of + a dismissed accepted match) while the inbox showed one entry | Fixed 2026-07-10: tiles renamed to "Mutual matches" / "Awaiting them" and re-backed by `matches_mutual` / `matches_awaiting` in `/api/league/summary`, which mirror the Matches screen's segments exactly (see `test_league_summary_buckets.py`). Legacy keys still emitted for pre-1.4 builds |
| Trios keep serving the same top players (feedback #97, "Bijan/Gibbs/Jeanty way too frequently" — persisted after raising `trio_repeat_avoid` live to 8) | Selectors were deterministic *within* each strategy, and the top of the board is a tiny pool (elite ≈ 5 members; ~2+4 straddlers at the elite/starter edge within the ±60 margin): within-tier always took the tier's max/min-Elo (the #1 RB headlined every elite trio); the within-tier cursor started at *elite* on every service rebuild while anti-repeat state is in-memory (every app session opened on the same elite trio — no config value can fix a cross-restart repeat); small tiers fully inside the avoid window relaxed all-or-nothing and re-served the identical trio | Fixed 2026-07-10 (`ranking_service.py`): random cursor start per rebuild, extremes/straddlers sampled from the top-2 eligibles, partial avoid-relaxation (longest-unseen first), random edge tie-break; `trio_repeat_avoid` seeded default aligned to the live prod value (8). Live-tuning note: `trio_repeat_avoid` only suppresses repeats *within* one server lifetime — cross-session repetition is a code (selector-randomisation) concern, not a knob. Guardrail: FB #97 tests in `test_trio_variety.py` |
| Consensus QB values "look like the wrong format" (bugs #113 "1QB reflects SF valuations" / #106 "Maye QB2 in 1QB but QB9 in SF") | Investigated 2026-07-11: **not a mapping bug.** The whole pipeline (`data_loader.DP_SCORING_PARAM` → `_ensure_universal_pools` → `/api/trade/values` / `_consensus_pos_ranks`) was verified per-format end-to-end; the served numbers exactly mirror the DynastyProcess source (`value_1qb` / `value_2qb`), which is internally consistent with FantasyPros' own per-format ECR (Spearman 1.0). Maye QB2-in-1QB / QB9-in-SF is genuinely what FantasyPros' two dynasty expert pools say (they diverge on youth-vs-proven QB ordering) — an upstream data characteristic, not a crossed pool | To re-verify quickly: the cross-position fingerprint is decisive — a correct 1QB pool has ~1 QB in the overall top-20, a correct SF pool ~10. Hit `GET /api/trade/values?scoring_format=…` for both formats and count QBs in the top 20; also compare against the raw CSV columns at `dynastyprocess/data files/values-players.csv`. Guardrail: `backend/tests/test_dp_format_mapping.py` pins the column mapping, per-format column reads (mocked CSV), and the top-20 QB-share fingerprint of the checked-in snapshot |
| Every Find a Trade (including the automatic one at app open) ends in "Search failed"; server log shows `deck signal-v2 impression logging failed … SSL SYSCALL error: EOF detected` then `ValueError: owner_impression_unavailable`; Postgres log shows `client backend … was terminated by signal 9: Killed` and `the database system is in recovery mode` (2026-09-07, first owner-only activation) | The owner-only deck is uncapped (~1,000–1,500 cards) and every row carries ~21 KB of frozen evidence JSON. `save_deck_impressions` handed the whole deck to one executemany, which SQLAlchemy's insertmanyvalues renders as a single ~28 MB `INSERT … VALUES`; parsing it OOM-killed the backend on the 256 MB Postgres plan, the DB restarted, and exclusive mode correctly refuses to serve treatment cards without impressions — so the job failed | Fixed 2026-09-07: `save_deck_impressions` pages the insert (`DECK_IMPRESSION_INSERT_ROWS` = 100 rows ≈ 2 MB per statement, one transaction). Interim mitigation used before the fix deployed: `owner_pair_budget` 4096→300 and `owner_total_budget` 60000→3000 via `scripts/set_knob.py` (source `owner-only-oom-mitigation-20260907`), which cut decks to ~250 cards; restore both after the paged insert is live. Diagnose with the Render logs API: filter the web service for `bake-off run` / `impression logging failed`, and the Postgres resource for `signal 9`. Guardrail: `backend/tests/test_deck_impressions_paging.py` |
| Well-known players missing from `/api/trade/values` and the pool with no error; log shows `DP-JOIN-GAP: N of DynastyProcess's top 150 valued players did not join a Sleeper player` (2026-11-28) | The DP↔Sleeper join is by name + position. Sleeper began emitting generational suffixes in `full_name` ("James Cook III", "Kyle Pitts Sr.") while a hand-written `DP_TO_SLEEPER_NAME` map stripped DP's, so 46 valued players (Kenneth Walker III, James Cook III, …) silently missed the exact match | Fixed 2026-11-28: `data_loader.match_dp_names` ignores a trailing suffix on both sides (`dp_join_key`), prefers an exact hit, stays position-strict (#127); `DP_TO_SLEEPER_NAME` holds genuine aliases only. A name the warning lists is a new source rename (add an alias) or a position change (e.g. Travis Hunter is Sleeper `DB`, so he is outside the skill-position cache). `DP-JOIN-AMBIGUOUS` lists suffix-stripped names that matched more than one player and were left unjoined. Guardrail: `backend/tests/test_dp_suffix_join.py` |
| A scoring format serves no consensus values / trade values / tier seeds after a boot that coincided with a GitHub outage | `_ensure_universal_pools` used to cache a failed DynastyProcess CSV fetch as an empty pool (`{"players": [], "seed": {}}`) — the truthy dict passed the idempotency check, so the format stayed degraded until process restart | Fixed 2026-07-11: an empty DP values map is treated as fetch failure — nothing cached, retry allowed after a 60s backoff (`_DP_FETCH_RETRY_SECONDS` in `backend/server.py`), so the pool self-heals on a later request. `_get_universal_pool` also now logs an error for unknown format keys instead of silently serving the 1qb_ppr pool. Guardrail: `backend/tests/test_universal_pool_retry.py` |

---

## Cron schedule

External scheduler (Render cron) must hit:

| Endpoint | Recommended cadence |
|---|---|
| `POST /api/cron/realtime-tick` | every 1–5 min |
| `POST /api/cron/hourly-tick` | hourly (top of hour) |
| `POST /api/cron/daily-tick` | once daily |
| `POST /api/cron/value-snapshot` | once daily |
| `POST /api/cron/players-refresh` | once daily (see **Player-cache refresh** below) |

If these stop firing, queued pushes pile up in `notification_queue` and digests/re-engagement go silent.

**`daily-tick` runner (S3 fix, 2026-10-22, [scope](plans/daily-tick-fix/scope.md)) — replaces the *Known outage* note.**
- **What changed:**
  - **Before:** the tick ran every step inline on the request thread, past gunicorn's `--timeout 120`. From at least 2026-10-01 the worker was killed about 13:33 UTC every day (`WORKER TIMEOUT`, tick **500**): Wed–Sun inside `_run_weekly_replenishment` → `_kickoff_trade_job`, Mon–Tue most likely the re-engagement scan or the eval nightly. Every step after the kill never ran, and each kill restarted the single worker (clearing in-process caches).
  - **Now:** the handler authenticates, starts ONE single-flight runner thread (`backend/daily_tick.py`) and returns **202 `{"ok": true, "started": <bool>}`** at once. The steps run serially on that thread; each is isolated, so a raise is logged `outcome=error` and the next step still runs. The response no longer carries counters; they moved to the per-step log line.
  - **Order:** 1 `roster_snapshot` · 2 `usage_trends` · 3 `receipts_grade` · 4 `trade_outcomes` · 4b `sleeper_offers` (WS2b, flag `trade.sleeper_offer_import`; runs fifth, numbered 4b so the later numbers keep their meaning) · 5 `rookie_monitor` · 6 `players_guard` · 7 `reengagement` · 8 `replenishment` (**deferred**) · 9 `eval_nightly` · 10 `deletion_scrub` · 11 `value_model_refit`. Permanent-loss writers first, the CPU-heavy steps last. Each step reads its own gate at run time (gates: [api-reference](api-reference.md) § `daily-tick`).
  - **Step 8 is deferred (operator, 2026-10-23):** a hard skip that logs `outcome=skipped detail=deferred: C2` every day, until trades-eng's C2 (no evidence for unserved builds) and the replenishment self-renewal fix (`db-capacity.md` latent issue 1) land. It reads no flag, so `deck.replenishment` has no effect through the tick. See § Weekly deck replenishment below.
- **Reading the log:** Render logs for `srv-d7g37ftckfvc73a32gvg`, 13:30–14:30 UTC, search `daily-tick step=`:
  ```
  daily-tick step=<key> ms=<int> outcome=<ok|skipped|error> detail=<short>
  daily-tick done ms=<int> steps=11 errors=<k>
  ```
  - One line per step, in order 1→11, then one `done` line. `ms` is that step's wall time.
  - `skipped` = its gate was closed; `detail` says which (`flag off`, `weekday_gate=N`, `busy`, `in_flight`, `prod_env=False …`), or `deferred: C2` for step 8.
  - `error` = it raised (`detail` is the exception class and message; the traceback is the `daily-tick: step <key> raised` line just above it) or it reported a failure (players refresh, usage state read, refit).
  - `detail` carries what the response used to: the re-engagement counters, the roster sweep stats, the usage summary, the grading summary, the refit status. Replenish `eligible/generated/pushed/skipped_done/errors` come back only once step 8 is re-enabled.
  - `daily-tick: a run is already in flight (started Ns ago)` = a second POST arrived while a run was still going; it answered `started: false` and started nothing.
- **Liveness checks** (the first full UTC day after deploy, and again after the first Wednesday):
  1. Render logs, 13:30–14:30 UTC: `POST /api/cron/daily-tick` returns **202** and there is **no** `WORKER TIMEOUT`; eleven `daily-tick step=` lines appear in order 1→11, then `daily-tick done`; note every `ms=` value.
  2. Roster history (from Tuesday on, the weekday gate): `SELECT source, count(*), max(snapshot_at) FROM league_roster_history GROUP BY 1` shows `weekly` rows with a `snapshot_at` in this ISO week (§ roster-snapshot monitoring below).
  3. Usage Trends (from the first tick after Sleeper rolls `week`): `SELECT season, week, team_count, fetched_at FROM usage_week_loads ORDER BY season, week` shows the just-finished week with 26–32 teams and today's `fetched_at`, not a hand load.
  4. Value snapshots (hourly-tick guard, not a daily-tick step, but confirms the worker is no longer restarted daily): `player_value_history` has rows for today's UTC date.
  5. If `receipts.grading` is on: a `receipts_grade_runs` start/end pair with `trigger = 'daily_tick'` for today.
  6. Every day, the `replenishment` step logs `outcome=skipped detail=deferred: C2` and no `deck_replenish_log` row is written.
- **No scheduler of their own:** `POST /api/cron/players-refresh` and `POST /api/cron/receipts-grade` have no Render cron. Day to day they run as tick steps 6 and 3; their routes stay as manual levers.
- **Known limits:**
  - A hung step blocks the steps after it, and single-flight then blocks the next day's run too (the "already in flight" warning names its age). Every network call in the steps carries a timeout; restarting the worker clears it.
  - A worker restart mid-run (a deploy at 13:30, an OOM) loses the rest of that run. Each step is idempotent and the weekday gates are `>=`, so the next day retries.
  - The run shares the web worker's CPU and GIL with request traffic while it runs (one gunicorn worker, `--threads 4` since #398, `standard` plan since #376); the CPU-heavy steps (7 once re-enabled, 8) run last.
- **Until it is deployed,** the manual workarounds still apply. Usage Trends, weekly once Sleeper's state rolls over: `python3 scripts/refresh_usage_trends.py --remote`. Roster snapshots: `POST /api/cron/roster-snapshot`.

**Sweep scope (2026-09-03).** Both league sweeps are now bounded: the hourly draft-status queue and the weekly roster-snapshot work-list only return leagues whose `leagues.updated_at` is inside `database.ACTIVE_LEAGUE_WINDOW_DAYS` (30 — stamped by `upsert_league` on every `session_init`), so a league nobody opens any more stops costing platform reads. `POST /api/cron/roster-snapshot` passes `active_within_days=None` and still sweeps everything; per-league forcing is `_refresh_league_draft_status(league_id, force=True)`, which skips the cheap-skip entirely.

The `not_drafted` draft-status TTL is also season-gated: 3 h inside the rookie-draft window (`_ROOKIE_DRAFT_WINDOW_*`, Apr 1 – Sep 15 UTC — dynasty rookie drafts cluster May–Aug) and 24 h outside it, since an undrafted league cannot flip out of season. `drafted` (12 h) and `unknown` (1 h) are unchanged.

**`value-snapshot` monitoring (#57):** the daily job upserts ~1,369 rows (≈684 `1qb_ppr` + 685 `sf_tep`); the response is `{"ok": true, "snapshot_date": "...", "1qb_ppr": N, "sf_tep": N}`. A day with no row written is value-history permanently lost (the universal pool is rebuilt from the live DP CSV each boot, so there is no backfill). If the job misses a day, that gap stays a gap — accept it; do **not** fabricate history. Verify it's firing by checking `player_value_history` has rows for today's UTC date. Idempotent, so re-running same-day is safe. **2026-07-26 (market-data readiness):** the endpoint was never provisioned in `render.yaml`. A dedicated `value-snapshot-daily` cron was added but **broke Render blueprint sync** (new blueprint cron = new billable resource needing approval) and was removed same-day. The operative mechanism is the **`hourly-tick` idempotent fallback guard**: it writes today's snapshot whenever any format is missing (response gains a `value_snapshot` key when the fallback ran), so cadence is guaranteed by the existing hourly cron alone — a lost day requires hourly-tick down ~24h. If a dedicated cron is ever wanted, create it manually in the Render dashboard rather than via blueprint.

**Usage Trends weekly store (2026-10-10, [spec](plans/usage-trends/weekly-update.md)).** Runs as a `daily-tick` step while `usage_trends.enabled` is on. There is no new cron service. It costs one state call on a quiet day and loads each just-finished week on the first tick after Sleeper rolls `week` forward (Tue/Wed). It then re-checks that week about daily for 7 days to catch stat corrections, then freezes it.

- **Liveness:**
  ```sql
  SELECT season, week, team_count, player_count, fetched_at, changed_at FROM usage_week_loads ORDER BY season, week;
  ```
  Every completed week should be present, with 26–32 teams.
- **Backfill before launch, or after an outage:** `python3 scripts/refresh_usage_trends.py --remote` (works with the flag off).
- **A late stat correction** (after day 7): `--remote --weeks N --force`.
- **Results** are in the server log as `usage-refresh (daily_tick|cron_route): {…}`.
- **The daily-tick step has never completed in production**: see *Known outage* under Cron schedule. Weeks 5 and 6 were loaded by hand (2026-10-15, 2026-10-21); the tick still returned 500 on 2026-10-21.
- **If the store is behind,** the route serves the same numbers from a live fetch, so a stalled job degrades to the old behavior rather than an error.

**`roster-snapshot` monitoring (ADR-011, 2026-08-14):** the weekly league-state sweep (Writer B) rides `daily-tick` behind the `FTF_ROSTER_SNAPSHOT_WEEKDAY` `>=` gate; on-sync capture (Writer A) needs no scheduler at all. **The `source` column is the liveness instrument** — one week after ship, run:

```sql
SELECT source, count(*) FROM league_roster_history GROUP BY 1;
```

| Reading | Meaning | Action |
|---|---|---|
| `'weekly'` rows covering ≥95% of synced leagues, two consecutive weeks | Scheduled path proven live | Question retired. The manual route stays as the operator lever |
| **Zero `'weekly'` rows after one week** | `daily-tick` is not firing | Escalate the cron migration; until it lands, run `POST /api/cron/roster-snapshot` by hand weekly (CRON_SECRET). Writer A keeps capturing throughout |
| `'weekly'` present but <95% coverage | Sweep budget too small, or the daemon is dying | Read the per-league `roster-sweep: … fetch_ms=` log lines (emitted from day one) and raise `_ROSTER_SNAPSHOT_SWEEP_BUDGET`. **The budget and the daemon thread are a pair** — anyone removing the daemon must drop the budget to ~10 in the same change |

Same gap rule as value-snapshot: **a missed week stays a gap — never fabricate history** (and never write a snapshot from `league_members`, which is client-posted and possibly stale; the sweep fetches live). ESPN-private skips surface as `espn_reconnect` bell rows to the linking user plus `skips` counters in the sweep log — an expired cookie is a visible re-auth ask, not a silent hole.

---

## Weekly deck replenishment (F10, flag `deck.replenishment`, 2026-07-26)

Runs as `POST /api/cron/daily-tick` step 8 (`replenishment`) — no separate schedule.

- **Deferred since 2026-10-23 (operator: ship S3 without it):** step 8 is an unconditional hard skip. Every day it logs `outcome=skipped detail=deferred: C2` and does no work (no deck builds, no pushes, no inbox rows, no marker rows). It reads no flag, so `deck.replenishment` has **no effect through the tick**, on or off. It stays deferred until trades-eng's C2 (no evidence for unserved builds) and the self-renewal fix (`db-capacity.md` latent issue 1) land. **Re-enabling** = restoring the flag-gated call in `_daily_tick_replenishment` (`backend/server.py`; the docstring holds the exact lines). The bullets below describe the pass as it runs once re-enabled.

- **Weekly gate:** the pass unlocks when `now.weekday() >= replenish_weekday` (`model_config`, default `2` = Wednesday, chosen post-waivers). The gate is `>=` on purpose: a missed Wednesday cron run self-heals Thu–Sun. **Tune the day** by setting the `replenish_weekday` model_config key (0 = Monday … 6 = Sunday); no deploy needed.
- **Idempotency:** one `deck_replenish_log` row per (user, league, ISO week) is written *before* the push; reruns in the same week skip both regeneration and push. The `deck_replenished` dedup key (`{league_id}:{iso_week}`) is a second, independent 1/week/league backstop in `notification_events_log`.
- **Eligibility:** user-leagues with a trade disposition or deck generation in the trailing 30 days (`load_active_deck_user_leagues`). Everyone else is untouched — no zombie churn.
- **Generation:** the existing job machinery, run synchronously per pair — a live session is reused when present, otherwise a headless session is rebuilt from `league_members` + replayed swipes. Decks land in the normal 30-min pre-gen cache (`_PREGEN_TTL_SECONDS`), so a push tapped hours later triggers a normal fresh generation rather than serving the cached one — acceptable; the push copy claims inventory, not a frozen deck.
- **Push policy:** kind `deck_replenished`, **reengagement bucket** — with `notif.reengagement_default_off` on (the shipping default) users must have opted in. Empty decks write the marker but never push; the expired-card count appears in copy only when > 0.
- **Monitoring:** once re-enabled, the `daily-tick step=replenishment` log line's `detail` (`eligible / generated / pushed / skipped_done / errors`). `pushed` counts dispatcher *attempts* — preference-gated skips still decrement nothing there; check `notification_events_log` kind `deck_replenished` for actual sends. Sustained `errors` usually means a league whose `league_members` rosters were never persisted.

---

## Reset / wipe

```
POST /api/reset
```
Wipes the current user's `swipe_decisions`, `trade_decisions`, `member_rankings`.

---

## HTTP compression / encoding (OBS-API-02)

React Native's `fetch` auto-negotiates `Accept-Encoding: gzip, deflate, br` on every request. Cloudflare and Render both compress at the edge, so JSON responses are gzip-compressed in transit without any Flask-side configuration. The mobile app uses `/api/warm` (a lightweight ping) instead of fetching the full player payload on startup, so the largest payload (`/api/players`) is only fetched on first-run or after a 24-hour staleness. No additional Flask middleware is needed for current load; add `flask-compress` only if a new heavy endpoint is introduced that bypasses edge caching.

## Mobile UI-test harness (RETIRED 2026-08-15 — historical)

> **RETIRED (2026-08-15, D-056).** Maestro and the simulator are retired entirely: no flow
> authoring, no flow execution, no `screens/` captures, for any change in any pipeline.
> The `/maestro-test` skill is superseded and should not be invoked. Everything in this
> section is kept as a record of how the harness worked, not as instructions.
>
> **What to do instead:** structural `mobile/tests/check-*.js` suites + unit tests for
> anything mechanically checkable, a file:line-cited code-walk proof otherwise, and a
> manual TestFlight checklist when runtime proof matters. `mobile/scripts/testid-lint.sh`
> still runs in CI. See `docs/templates/feature-scope.md` §3.
>
> **Still live from this section:** the `testID` registry in
> `docs/plans/mobile-testing/lld.md` Appendix A, which `testid-lint.sh` reads.

Spec: `docs/plans/mobile-testing/` (plan/prd/hld/lld/test-cases). Day-to-day driver was the `/maestro-test` skill (`.claude/skills/maestro-test/SKILL.md`) — feature / page / whole-app scopes, encoded the traps below. Built so far: backend seams + blueprint (`backend/test_support.py`, seams in `server.py` — all env-gated, `pytest backend/tests/test_test_support.py` pins them incl. inertness), build contract (`mobile/app.config.js`), scripts (`mobile/scripts/sim-build.sh`, `sim-run.sh`, `testid-lint.sh`), S1-spike testIDs (SignIn + tab bar).

- **Test build:** `./mobile/scripts/sim-build.sh --env test` → Release sim app pointed at `http://127.0.0.1:5000`, Sentry DSN nulled, `resolved-config.json` emitted for the rails. `--env prod-check` statically asserts the shipping config (never builds).
- **Boot a hermetic cell:** `./mobile/scripts/sim-run.sh --udid <UDID> --app <path/to/.app> --profile standard` → seeds the profile, starts Flask in test mode, handshakes `/__test__/whoami`, erases+boots the sim, installs + launches. Without `--flow` it stops there (manual/S2 verification); with `--flow` it runs Maestro (once installed: `brew install maestro`).
- **Rails that fail closed:** backend won't START in test mode without `FTF_SLEEPER_FIXTURES_DIR` + `FTF_PLAYERS_CACHE_FILE`; a Sleeper fixture miss raises 599 (never a live call); `/api/trades/propose` returns 599 under test mode; `sim-run.sh` exits 3 on a non-localhost build, 4 if any guardrail counter is nonzero at run end, 5 on an unparseable `--flags` argument (inline JSON or `@file`; a missing/malformed file is a hard failure, never a warning), and 2 if the flags the run pins do not match what `/api/feature-flags` serves — the mismatch names the divergent keys. `--flags` **merges** over the profile's seeded flag map; it does not replace it.
- **Danger to know:** `FTF_PLAYERS_CACHE_FILE` exists because the default players-cache path (`data/.sleeper_players_cache.json`) is shared with real dev — never run the seeder or a test-mode Flask without it.
- Env vars: see `docs/config-reference.md`. Test-only routes: see `docs/api-reference.md` § Test support.

### Harness build gotchas (2026-07-11)
- **`Build input files cannot be found: …expo/node_modules/expo-font/…`** — stale Pods referencing a pre-dedupe node_modules layout. Fix: `cd mobile/ios && LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8 pod install`. The locale matters: CocoaPods crashes with `Unicode Normalization not appropriate for ASCII-8BIT` in non-UTF-8 (non-interactive/agent) shells.
- Release sim builds run `ONLY_ACTIVE_ARCH=YES ARCHS=arm64` (set in `sim-build.sh`) — the default Release config also builds x86_64, which is slower and unneeded for local sims.
- **`bash: /Users/…/Fantasy: No such file or directory` in the EXConstants "Generate app.config" phase** — the project path contains spaces ("Fantasy Trade Finder") and `EXConstants.podspec` builds an unquoted `bash -l -c` command. Fixed durably by the quoting hook in `mobile/ios/Podfile` `post_install`; re-runs of `pod install` keep the fix. If an expo-constants upgrade changes the phase, the hook no-ops (guarded) — re-check quoting.
- When wrapping `sim-build.sh` in a pipeline, capture its exit code directly — `… | tail` reports the pipe's status, not the build's (this bit us once: a "0" that was actually a failed build).

### Draft replay corpora (rookie-draft M1, 2026-08-06)

The same `FTF_SLEEPER_FIXTURES_DIR` seam backs the Draft Room's offline test matrix. Corpora + full inventory: `backend/tests/fixtures/draft/README.md`; replayer: `backend/tests/support/draft_replay.py`; tests: `backend/tests/test_draft_replay.py`.

- **Record mode refuses a non-empty dir.** `server.py` exits if `FTF_SLEEPER_RECORD=1` and the fixtures dir already holds any `**/*.json` — never a silent overwrite. So **record one corpus per directory**, into a fresh temp dir, then move it under `backend/tests/fixtures/draft/`. Record mode is deliberately live and cannot run with `FTF_TEST_MODE=1`.
- **Live-recorded corpora (2026-08-06):** Sleeper `lakeview-complete` (complete, 48 picks, real order) and `ffv3-predraft` (`draft_order:null` + the identity `slot_to_roster_id` trap); MFL `draftResults` grids for all four states — 0/60, 36/72, 30/30, and a 2-`draftUnit` 192/192. `startup-shaped`, `empty-drafts` and `players-bulk` are derived/authored and say so in their manifests.
- **MFL is a different seam.** No env fixture dir — `mfl_service` injects `_opener`, so MFL corpora are committed `draftResults.json` snapshots served by `draft_replay.mfl_opener()`. Any MFL path in `draft_board_service` must thread `_opener` all the way down or M5 becomes untestable.
- **`DraftReplay` mutates a temp copy**, never the committed cassettes (pinned by a test). `truncate_picks(k)` also moves `status`/`last_picked` on *both* copies of the draft object — the `/league/<id>/drafts` list and the `/draft/<id>` detail — because Sleeper serves the same draft twice and a fixture that lets them drift is a fixture that lies.
- **Sleeper picks have no timestamps** (live-verified). `last_picked` exists only on the detail object, so the replayer synthesises a monotonic ladder anchored to the recorded value; `truncate_picks(total)` reproduces the cassette byte-for-byte.
- **Known-red, on purpose:** `test_m1_04_bulk_players_fetch_is_intercepted_by_the_fixture_seam` is a `strict=True` xfail. `_ensure_sleeper_cache_populated` fetches the ~5 MB `/v1/players/nfl` dump with raw `urllib`, so the fixture seam cannot see it ([RV-3]). M0's one-line fix — route it through `_sleeper_get` — flips it to XPASS, which under `strict=True` fails the suite until the marker is deleted. That is the handoff, not a bug.

## Sign in with Apple — App Store Connect / Apple Developer setup (account-auth P2, 2026-07-11)

The `auth.accounts` surface ships dark. Before flipping the flag ON (and before any TestFlight build exercises the Apple button), the operator must complete these one-time steps — none of them are automatable from this repo:

1. **App ID capability** — [developer.apple.com](https://developer.apple.com/account) → Certificates, Identifiers & Profiles → Identifiers → `com.fantasytradefinder.app` → check **Sign In with Apple** (as primary App ID) → Save. Without this, `AppleAuthentication.signInAsync` fails with an entitlement error on device.
2. **Rebuild via EAS** — the `expo-apple-authentication` plugin + `ios.usesAppleSignIn: true` in `app.json` add the `com.apple.developer.applesignin` entitlement; EAS regenerates the provisioning profile automatically on the next `eas build` after step 1. No Services ID or Sign-in-with-Apple *key* is needed for the native-app flow (those are only for web/Android OAuth redirects).
3. **App Store Connect privacy** — App Privacy section: declare the new identifier data ("User ID" linked to the user) and update `web/privacy.html` to cover Apple/Google `sub` storage (plan §4 → #114 owner). The current privacy policy states "no email addresses" — we store only a SHA-256 `email_hash`, never the raw email; keep it that way or amend the policy.
4. **Guideline 4.8 pairing** — if Google sign-in ever ships (`GOOGLE_OAUTH_CLIENT_ID` + un-stubbing the mobile flow), Apple must be live in the same release.
5. **Account deletion review note** — Guideline 5.1.1(v): point the reviewer at Settings → Account → Delete account (works regardless of the `auth.accounts` flag).

Verification-by-hand after setup: TestFlight build → Sign in with Apple on the sign-in screen → link a Sleeper username → Settings shows "Signed in with Apple"; delete a throwaway account and confirm `DELETE /api/account` returns the per-table counts in the server log.
- **Port 5001, not 5000, for the harness** — macOS AirPlay Receiver (ControlCenter) listens on :5000; `run.py` now honors `PORT`. Test builds bake `http://127.0.0.1:5001`.
- **"no stored swipe history" against a freshly seeded DB** — a stale Flask (or one started mid-reseed) raced the seeder's atomic rename. Kill all `python3 run.py`, seed, THEN start Flask (sim-run.sh's order). Restarting cleared it in the S2 drill.
- **Sentry build phases** — test builds set `SENTRY_DISABLE_AUTO_UPLOAD=true` (sim-build.sh); the pbxproj bundling + debug-symbols phases carry space-in-path quoting fixes and a skip-branch bypass (see the `post_install` hook in mobile/ios/Podfile and the phase scripts — re-check after any `@sentry/react-native` upgrade or expo prebuild).
- **EXConstants embedded app.config** — the phase now calls `getAppConfig.js` directly (Podfile hook) because the stock script's unquoted `basename $PROJECT_DIR` silently no-ops on spaced paths, leaving the PROD apiBaseUrl in test builds. Verify after expo-constants upgrades: `find <app> -name app.config` must exist and carry the localhost URL.

## Pick-value tier ladder migration (2026-07-11)

The user-facing tier taxonomy changed from the abstract five (`elite/starter/solid/depth/bench`) to the six-tier **pick-value ladder** (`firsts_2plus / first_1 / second / third / fourth / bench` — labels "2+ 1sts" / "1st" / "2nd" / "3rd" / "4th" / "Bench"), bands uniform across positions/formats in Elo space (floors = anchor-ladder rungs; see `docs/cross-client-invariants.md`). **Superseded one day later by the 8-tier revision below** — kept for the mechanism notes, which still apply.

- **No DB migration ran and none is needed:** `users.tier_overrides` stores raw Elo per player (never tier keys), so every saved board re-buckets through the new `tier_config.json` walk on read. Zero data loss; a board saved under the old bands renders in the nearest pick-value tiers automatically.
- **Deploy ordering:** backend first is safe — old mobile builds that still POST old tier keys to `/api/tiers/save` get a silent no-op per unknown key (`apply_tiers` skips keys without a band). Ship the mobile/extension updates promptly so saves work again; web is served by the same deploy. Mobile's offline fallback bands are baked per build — pre-update apps show old labels until updated (cosmetic only; the live `/api/tier-config` fetch corrects bounds).
- **If occupancy ever looks wrong** (e.g. an empty "1st" tier for 1QB QBs): that can be correct — the ladder states real pick value and 1QB QBs are rarely worth a 1st. The guardrail is `backend/tests/test_tier_occupancy.py` against the checked-in DP snapshot.

## 8-tier ladder + consensus seed recalibration (2026-07-12, feedback #117/#118)

The ladder was revised to eight tiers (`firsts_4plus / firsts_3 / firsts_2 / first_1 / second / third / fourth / waivers` — "4+ 1sts" … "Waivers"; `firsts_2plus`→`firsts_2`, `bench`→`waivers`) **and** the DP→Elo consensus seed map was recalibrated in the same change. The old linear map (`elo = 1200 + dp/10000 × 600`) capped consensus at Elo 1800 ≈ 2.1 firsts — a calibration artifact that made the 3+/4-firsts rungs unreachable and priced a mid 1st at ~47% of the top asset (real dynasty markets: ~25–30%). The new map (`data_loader.seed_elo_for_value`) reads DP as a linear trade-value scale: DP maps affinely onto the value space (DP 0 → Elo 1200 unchanged; DP 10000, clamped, → the 4-firsts rung ≈ Elo 1927.3), then back through the exponential Elo↔value curve, which is untouched.

- **`player_value_history` WAS migrated** (`database._migrate_db`, one-time, marker-guarded via `model_config.value_history_seed_scale = 2.0`): pre-recalibration rows stored old-scale `consensus_elo`/`consensus_value`; the FB-61 30d trend baseline and the profile tier timeline would otherwise mix scales and emit garbage deltas. The old map is invertible, so rows were rescaled in place (recover DP from the linear map, re-apply the new map) inside a single transaction; the marker insert is the atomic claim, so concurrent boots can't double-apply. Chart continuity and all-time highs/lows are preserved on the new scale. If the migration ever needs a re-run (e.g. restored backup), delete the marker row first.
- **Personal `elo_history` rows were NOT rescaled** (watch item): personal Elo = seed + swipe deltas, which has no closed-form inverse. Personal risers/fallers deltas spanning the recalibration date are distorted for ~the trend window (30d) and then age out. Accepted; revisit only if users report nonsense trends past early August 2026.
- **Anchor scale default moved 2 → 4** (`ANCHOR_TOP_TIER_FIRSTS_DEFAULT`, γ = log 4 / log N): at the default the anchor Elos are byte-identical to before, so no user-facing pin moved; stored non-default `users.anchor_scale` values keep their meaning (see cross-client-invariants → Pick anchor keys).
- **Trade-engine side effects** (quantified in the #117 item folder): fairness is a consensus package-value ratio; player values are now affine (not exponential) in DP value, so mid-market 1-for-1s read fairer (e.g. dp 6000 vs 8000: 0.55 → 0.76) and low-end gaps read less fair (dp 500 vs 1500: 0.74 → 0.44) — both directions match market intuition. Fairness golden pins did not change (they are Elo-fixture-driven). Star tax now steps over 8 rungs (penalties bite sooner); `_TIER_ELITE/_TIER_STARTER` value bins in `analyze_roster_strengths` and the `_tier_mult_v2` Elo bands now bind at market-sane depths (they were nearly-empty under the old ceiling). Runtime knobs (`min_side_surplus`, `waiver_slot_cost`, `mutual_gain_cap`) were left as-is — retune via `model_config` if deck quality shifts.
- Same deploy-ordering + no-tier-overrides-migration properties as the 2026-07-11 section above.

## ESPN league linking — API fragility monitoring (`espn.link`, 2026-07-12)

Phase 1 reads ESPN's **unsanctioned** v3 API (`lm-api-reads.fantasy.espn.com`). Expect ~one breaking change per season (host moved silently in the 2023→2024 window; non-browser User-Agents get intermittently 403'd — `backend/espn_service.py` sends browser-signature headers, same lesson as the Sleeper Cloudflare-1010 fix). Full risk table: [plan §1](plans/espn-league-linking-plan-2026-07-11.md).

- **Symptoms of endpoint churn:** spike of `espn_unavailable` (502) responses or `espn fetch failed [http]` log lines on `/api/espn/link` / `/api/espn/import`. A sudden shift of everything to 403 (`espn_auth_required`) on previously-public leagues can also mean ESPN started auth-gating or UA-blocking us — probe by hand before blaming user cookies.
- **Hand probe:** `python3 -m backend.espn_service <league_id> [season]` (env `ESPN_S2`/`SWID` for private). Run this against a real public league **before every flag flip to ON** — the test suite runs on recorded fixtures and cannot see live endpoint changes. Note: 404 can be correct (ESPN purges old leagues each season, verified 2026-07-11).
- **Kill switch:** flip `espn.link` to `false` in `config/features.json` (or `FTF_FLAGS`) → all `/api/espn/*` routes 404 and the mobile affordance disappears (flag-gated client-side). Imported leagues stay inert in the DB; no cleanup needed.
- **Crosswalk staleness:** the DP `db_playerids.csv` crosswalk is cached in-memory for 24h with a bundled-snapshot fallback (`⚠️ DP crosswalk fetch failed` log line). Symptom of a stale crosswalk: fresh rookies show up in link responses' `report.unmatched`. Self-heals on the next successful fetch (hourly retry while on the snapshot).
- **Cookie expiry:** `espn_s2` lifetime is undocumented (~1yr community consensus). 401/403 on a `cookie`-mode league → client prompts a fresh paste; nothing to do server-side.
- **Stale Flask on the harness port answers the handshake convincingly** — profile/test-mode look right because the old instance was seeded the same way. `/__test__/whoami` now returns `pid`; `sim-run.sh` asserts it matches the process it spawned. Ad-hoc runs: `lsof -ti :5001 | xargs kill` BEFORE starting Flask (pkill by name missed a detached instance once, 2026-07-12).

## MFL + Fleaflicker league linking — monitoring (`mfl.link` / `fleaflicker.link`, 2026-07-18)

Both read **official/sanctioned** APIs (far lower churn risk than ESPN), zero-auth for public reads. Plan: [multi-platform-linking-plan-2026-07-17.md](plans/multi-platform-linking-plan-2026-07-17.md). Shared crosswalk staleness behaves exactly as ESPN's (same 24h cache + snapshot fallback; fresh rookies in `report.unmatched` = stale, self-heals).

- **MFL — the `wwwNN` host gotcha:** league-scoped calls must hit the league's assigned `wwwNN.myfantasyleague.com` host, **not** `api.` (which returns empty for `TYPE=league`). Resolution: parse the host from a pasted URL, else `api.myfantasyleague.com/{year}/home/{id}` 302-redirects to it (`Location` header). Symptom of a host regression: `mfl_league_not_found` (404) on a league you know is public → hand-probe `python3 -m backend.mfl_service <id> [year]` and check the "resolved host" line. **Rate limits:** MFL asks for ≥1s between requests (the service spaces its 4 live calls); registered clients get higher limits — set the registered UA in `MFL_USER_AGENT` after MFL client registration (plan §9 Q1).
- **Fleaflicker — sportradar dependency:** the crosswalk joins on `sportradar_id` (DP's `fleaflicker_id` column is a decoy). If match rate collapses, confirm the roster fetch still sends `external_id_type=SPORTRADAR` and that `externalIds` is populated. No published rate limits (poll politely). Hand-probe: `python3 -m backend.fleaflicker_service <id>` (or an email to list leagues).
- **Kill switch (either):** flip the flag to `false` → all `/api/{platform}/*` routes 404 and the mobile link option disappears. Imported leagues stay inert; no cleanup.
- **Future picks (MFL):** `futureDraftPicks` are stored raw in `leagues.platform_future_picks` (JSON), normalized into `draft_picks` by `_sync_mfl_owned_picks` (#158) and, since the #207/#228 parity fix, **re-fetched on the draft-status refresh cadence** (`_refresh_mfl_future_picks`) — one extra zero-auth export per refreshed MFL league, bounded by the same `_DRAFT_STATUS_SWEEP_BUDGET`. Symptom of an export regression: the log line `MFL futureDraftPicks unavailable for <id> — keeping the stored snapshot`. That is a *degradation*, not a fault: the stored snapshot is kept (never wiped — #220's lesson) and the verdict-gated current-season exclusion still hides a drafted season's picks on its own.
- **Franchise name color/formatting markup (#282, reopens #258):** MFL lets owners style their franchise name; the raw name string can carry inline markup like `<font color = Green>...</font color>` (sometimes malformed — a closing tag with no matching open, or `</font color>` carrying the attribute). This is entity-encoded on the wire (`&lt;font...`), which is why it only becomes literal `<font...>` after entity-decoding. `mfl_service._clean_text` strips a fixed tag allowlist (`b`, `i`, `u`, `strong`, `em`, `font`) after unescaping — if a future report shows leftover markup, it's most likely a tag outside that allowlist; extend `_MARKUP_TAG` rather than switching to a blanket `<[^>]*>` strip (that would mangle a team name with a literal `<`/`>`). `database._backfill_mfl_name_entities()` re-cleans stored rows on every boot using the same function, so a cleaner improvement alone (no separate migration) fixes both new imports and previously-stored names.

## ESPN/MFL sign-in temporarily refused (429 `too_many_attempts`) for one user (platform sign-in, 2026-10-27)

Platform sign-in (`POST /api/entry/platform`, [scope](plans/platform-sign-in/scope.md)) and the Settings MFL sign-in (`POST /api/mfl/auth-link`) share one in-process limiter on CREDENTIAL failures. The counted failures are an MFL bad login, the ESPN sign-in cookie read being refused, and `espn_unproven_pair`. Since the lockout fix (2026-10-27, `feat/mfl-auth-link-throttle`) every attempt is checked against three windows:

| Window | Key | Limit | `reason` when it refuses |
|---|---|---|---|
| Per client IP | the IP | 300 failures / 10 min (deliberately loose) | `ip_limit` |
| Per (subject, client IP) | ESPN SWID or MFL username **plus** the IP | 5 failures / 15 min | `subject_limit` |
| Per subject, any IP — **MFL only** | MFL username | 30 failures / hour | `subject_ceiling` |

A proven sign-in or a good auth-link login clears that subject's bucket for **its** IP and the subject-wide counter. It never clears the IP window or another IP's bucket.

- **Why the ceiling is MFL-only** (head-eng, 2026-10-27): an ESPN claim needs an `espn_s2` cookie, which can't be guessed, so for ESPN a ceiling guards nothing and only adds griefing surface. ESPN has just the first two windows.
- **Trusted IPs:** an IP that had a proven MFL sign-in or a good auth-link login for that username in the last 30 days (`_SIGNIN_TRUSTED_IP_DAYS`) is **exempt from the ceiling**. It is never exempt from its own (subject, IP) bucket or the IP window. So while someone guesses from elsewhere, the owner can still sign in from their usual network.
- **Trusted IPs reset on deploy.** The trusted-IP map is in-process ((username, IP) hash → last success, capped at `_SIGNIN_TRUSTED_IP_MAX_KEYS` = 50,000, oldest evicted) and is **cleared by every deploy or restart**. Right after a deploy, nobody is trusted until they sign in again: a user under a `subject_ceiling` lock right after a deploy is locked everywhere until the hour passes.

- **Cause and residual:**
  - **A single-IP griefer can no longer lock the victim out.** Before the fix, anyone who knew a person's SWID (visible to every leaguemate) or MFL username could spend that subject's 5 failed attempts and lock the person's ESPN/MFL sign-in, renewably. Now those 5 failures lock only the griefer's own (subject, IP) bucket. One IP can't reach the 30-per-hour subject-wide ceiling, because its own bucket caps it at 20 per hour.
  - **What can still lock an MFL username** is 30 failures within an hour across **two or more** IPs (password guessing, or a griefer with several addresses). That answers `reason=subject_ceiling` and clears an hour after the oldest of those failures, or on the subject's next proven sign-in. It locks only IPs the owner hasn't signed in from in the last 30 days (since the last deploy). An ESPN SWID can't be locked this way.
- **Impact:** a locked user can't sign in with ESPN/MFL from the locked IP (`subject_limit`), or with MFL from any IP they haven't recently signed in from (`subject_ceiling`), until the window clears. For MFL they also can't connect the MFL login in Settings: auth-link answers the same 429. An already-signed-in session is otherwise unaffected. **Don't steer them to Sign in with Apple as the fix.** Apple signs them into a **different, empty** account unless they set one up before.
- **Support:** for `subject_limit`, the user can simply try from another network (for example, cellular instead of Wi-Fi), or wait 15 minutes. For `subject_ceiling` (MFL), the user can sign in from a network they used in the last 30 days (unless there was a deploy since); otherwise escalate to eng. There is **no manual reset**: the limiter state is in-process, so the only reset is a **service restart** (any deploy also clears it), and eng restarts if needed.
- **Logs:**
  - Sign-in attempts show as `PLATFORM-SIGNIN provider=… outcome=limited reason=subject_limit|subject_ceiling|ip_limit`; refused auth-link logins show as `MFL-AUTH-LINK outcome=limited reason=…`. No ids are logged.
  - Many `subject_ceiling` lines for one provider point at distributed password guessing.
  - `ip_limit` firing for many users at once suggests a wrong `_SIGNIN_TRUSTED_PROXY_HOPS`: compare it with the temporary `PLATFORM-SIGNIN-XFF hops=N cf=0|1 tci=0|1` lines (hop count and header presence only, never an IP).
- **Known limit (post-launch item):** each limiter map (failures, in-flight, trusted IPs) is capped at 50,000 keys (`_SIGNIN_LIMITER_MAX_KEYS` / `_SIGNIN_TRUSTED_IP_MAX_KEYS`) and evicts the **oldest** key when full. A flood of counted failures on many distinct subjects could therefore evict a target's counters, or a trusted IP. head-eng accepted this at launch scale.
- **ESPN sign-in kill switch:** set `espn.signin` to `false` in `config/features.json` (or `FTF_FLAGS`). The whole ESPN entry branch then 404s `feature_disabled`, while MFL sign-in and Settings ESPN linking (`espn.link`) keep working.

## Bare workflow: `app.json` iOS config is silently ignored (feedback #131, 2026-07-12)

This repo uses the Expo **bare workflow** — `mobile/ios/` is tracked in git and `expo prebuild` is never run — so `app.json` iOS config plugins and `ios.usesAppleSignIn` are silently ignored at build time. The native files under `mobile/ios/` (entitlements, Info.plist, project.pbxproj) are the source of truth. Incident: #131 — `app.json` declared `"usesAppleSignIn": true` + the `expo-apple-authentication` plugin, but `mobile/ios/DTFDynastyTradeFinder/DTFDynastyTradeFinder.entitlements` never got the `com.apple.developer.applesignin` key, so builds 40/41 were signed without the capability and `signInAsync()` rejected (code 1000) on device. Fix: add the key to the entitlements file directly. A config-drift sweep found the Apple entitlement to be the only such drift. When changing iOS-native config, edit `mobile/ios/` — treat `app.json` entries as declared intent for a hypothetical future prebuild only.

- **Pinned failure copy:** the Maestro regression guard (`mobile/.maestro/flows/smoke/11-apple-entitlement.yaml`) asserts on error strings pinned from `expo-apple-authentication@8.0.8` (`ios/AppleAuthenticationExceptions.swift`); `package.json` floats `~8.0.8`, so re-verify those strings whenever that package is upgraded.

## Universal Links AASA is CDN-cached by Apple (feedback #239, 2026-08-02)

Apple fetches `/.well-known/apple-app-site-association` through its own CDN, not from the device, so AASA changes take up to ~24h to reach installed apps and MUST be deployed on Render **before** the next iOS build is installed (install-time is when iOS validates the entitlement against the live file); for immediate on-device testing, set Developer mode's "Associated Domains Development" toggle or use the `?mode=developer` entitlement suffix, and sanity-check the served file with an AASA validator (e.g. Branch's) after deploy.

**Ordering for the P0-3 invite join claim (`/app/league/join/*`, 2026-08-11).** The claim, the server 302 and both clients' parsers are **unflagged and already deployed**; only mobile's emitter is behind `growth.invite_join_link` (default OFF). Flip the flag in a **separate session, after on-device verification** — never as part of the build. The sequence, each step a gate on the next:

1. **Deploy** the backend carrying the AASA claim (already in `main`). Confirm `GET /.well-known/apple-app-site-association` returns 200 `application/json`, no redirect, and lists `/app/league/join/*` in both `components` and `paths`.
2. **Wait ≥24 h** for Apple's CDN. There is no way to shorten this for installed apps.
3. **Validate externally** — run the live URL through an AASA validator (Branch's). A validator failure here means stop; do not proceed.
4. **Ship an iOS build installed AFTER step 1's deploy.** iOS validates the entitlement against the live file at install time, so a build installed before the deploy will not have the claim regardless of what the file says now.
5. **Prove it on device:** tap a `https://<host>/app/league/join/<a real league id>?ref=<username>` link from Messages. It must open the app on the join screen, not Safari.
6. **Only then** flip `growth.invite_join_link` to `true`.
7. **If steps 2–5 fail, leave the flag OFF indefinitely.** That costs nothing: the legacy `/?league=<id>&ref=<u>` URL is still emitted, is parsed forever by both clients, and the whole invite loop already works through it. Flipping early is the only way to make things worse — every invite would open Safari for up to ~24 h.

**Rollback** is flipping the flag back to `false`. Links already shared in the new format keep working, because the 302 and the parsers are unflagged.

## Quick Set unlock backfill (P0-1, 2026-08-11)

**What runs.** `database.backfill_ranking_method_from_tiers()`, called from `_migrate_db()` — so it runs **at every Flask boot**, including the seeded UI-test backend.

**What it touches.** Two columns on `users`, in one `UPDATE` per row: `ranking_method` → `'quickset'`, and `unlocked_formats` merged with every qualifying format.

**Cohort.** `ranking_method IS NULL` (or `''`) **AND** all four of QB/RB/WR/TE present in `tiers_saved` for at least one scoring format. Users with a *partial* tier board are deliberately excluded: tagging them would move them from the trio unlock rule to the tiers rule and could **re-lock** them. Strictly improving for every row it does touch. **Idempotent by predicate** — after the first successful run the cohort is empty. Chunked at 500. Never raises; a failure prints and returns what it wrote, so it can never break boot.

**Expected one-time row count.** Small — the whole cohort is pre-fix TestFlight users who finished a Quick Set board. **Dry-run the count against a prod replica before merge** (pre-merge checklist item).

**Confirming query** (should return 0 after a successful run):

```sql
SELECT count(*) FROM users
WHERE (ranking_method IS NULL OR ranking_method = '')
  AND tiers_saved IS NOT NULL;
```

**The affected ids are printed to the boot log** — `[backfill] ranking_method: tagged N/M user(s) 'quickset' — cohort: [...]`. **That log line is what makes the undo expressible**; without it there is no way to scope a reversal. Capture it from the Render log on the first boot after deploy.

**Reversal** (scoped to the logged cohort, never blanket):

```sql
UPDATE users SET ranking_method = NULL WHERE sleeper_user_id IN (<ids from the boot log>);
```

Note this does **not** un-write `unlocked_formats` — that column is a monotonic floor by design and reversing it would take an unlock away from a user who can see it.

**The `unlocked_formats` pre-seed is fan-out suppression, not cosmetics.** The unlock ladder pushes a notification when a format transitions locked → unlocked. Without the pre-seed, a whole cohort transitions at once on the first boot after deploy and every one of them gets a retroactive push. Permanent consequence, accepted: those users never receive the "Trade Finder unlocked" push for the backfilled format.

**Seed-fixture interaction — the non-obvious one.** The backfill **rewrites the seeded `quickset-done` user on every UI-test boot**. That is why `backend/tests/fixtures/profiles/quickset-done.json` ships already in the *post*-backfill shape and `seed_ui_test_db.py`'s `_validate_quickset` guard asserts the unlocked state. A fixture written in the pre-fix shape will be silently mutated at boot and the flow asserting the old behaviour will fail with no obvious cause.

## Mobile UI-test identity seam — `FTFTestAppleSub` (P0-5, 2026-08-11)

Account-only sign-in cannot be driven by a UI test through real Sign in with Apple, so the harness substitutes an identity: `mobile/src/screens/SignInScreen.tsx` reads the launch argument `FTFTestAppleSub` (`testLaunchArg`) and, when present, posts `identityToken: "ftf-test-apple:<sub>"` instead of a real Apple token; `backend/server.py`'s `_test_mode_identity` accepts that prefix.

**Two production gates, both required — neither alone is sufficient:**

1. **Client:** `testLaunchArg` reads process launch arguments, which are only reachable from a simulator/`xcrun simctl` launch. A shipped build has no way to set one.
2. **Server:** `_test_mode_identity` is gated on `FTF_TEST_MODE=1`, which is never set in normal operation and never on Render.

A `ftf-test-apple:` token hitting a production server is rejected as a malformed Apple token. Empty/whitespace subs return `None` (covered by `backend/tests/test_account_only_harness.py`). The seam substitutes for `verify_apple_token` and **nothing else** — session creation, account linking and routing all run the real code paths.

**Why this is a runbook entry and not an api-reference row:** it adds no route and is unreachable in any deployed build.

## Onboarding test profile — become a new user, flip back (2026-11-11)

Operator tool: run onboarding as a brand-new user, then return to your real profile with no re-login.
- Server: `backend/test_profile.py`, `/api/test-profile/*` in `docs/api-reference.md`.
- Plan: `docs/plans/onboarding-test-profile/`.

**Enable it for one account** (needs both settings, server-side):
1. Find the account's real working key.
   - In the app: Settings → Account, while signed in as the real profile. `GET /api/account` returns `sleeper_user_id` for a Sleeper-linked account, else the working key is `acct_<account_id>`.
   - Without the app: run a read-only query in the production DB, `SELECT sleeper_user_id FROM users WHERE lower(username) = '<your sleeper username>'`.
   - Never paste the id into the repo, a doc or a commit.
2. Render → the web service → Environment: set `TEST_PROFILE_ACCOUNTS=<that key>` (comma-separate several). Save; Render redeploys.
3. Turn the flag on: set `"dev.test_profile": true` in `config/features.json` and deploy, or set it through the `FTF_FLAGS` env override on Render.

**Use it (TestFlight build that includes the client half):**
1. Settings → Testing → **Test onboarding as a new user** → Start.
   - The app stashes everything on the device under the real profile and swaps in a fresh test session.
   - It restarts at the sign-in screen as a first launch.
   - A **TEST PROFILE** bar stays at the top with **Reset** and **Back to my profile**.
2. Onboard as a new user through the **real** flows:
   - **Sleeper:** type your own Sleeper username. Another person's gets "Use your own Sleeper username".
   - **ESPN / MFL:** pick the platform on the landing screen. The league picker opens that platform's link sheet, and you sign in as a new user would.
   - **Apple / Google / demo:** "Not available in the test profile".
   - Linked leagues are stored under `qa_tp:<id>:`. Every league-mate appears as an opaque `qa_tpo_…` team, and nothing the test profile does notifies, matches or messages anyone. See plan §11–§12.
3. **Back to my profile** restores the real token, user, league and every device setting exactly as they were.
   - If your real ESPN or MFL link stopped working while you tested, the normal re-link prompt appears.
   - Signing in to ESPN/MFL again can end the platform's older session. You accepted that cost, and the prompt is the fix.
4. **Reset** wipes only the test profile's rows, including its platform credential rows and namespaced leagues, and starts onboarding again.
   - It first waits for the profile's in-flight work to finish, like account deletion. If that takes over 10 s it answers "Still finishing the last step"; tap Reset again.
5. The app reopens in whichever profile it was closed in.
   - The switch is crash-safe: a kill mid-switch is finished or undone at the next launch, so the phone is always fully in one profile.
6. **"TEST PROFILE ENDED"** on the bar means the server no longer accepts the test session: reset or exit on another device, the account removed from `TEST_PROFILE_ACCOUNTS`, or the flag turned off. Only "Back to my profile" is offered, and it restores the real profile from the device.

**What it cannot test:**
- Sending trades, free-agent moves, offer import and Sleeper JWT capture are refused by design. The "Verify Sleeper account" step a new user meets is therefore not exercised.
- Anything that needs a second real person: matches, league-mate notifications and the join fan-out are suppressed.
- Live per-league reads that reach Sleeper with a stored league id degrade for a test league rather than call Sleeper: lineup slots, roster limit, outlook, draft board, free agents, standings and roster refresh.

**Turn it off:** remove the key from `TEST_PROFILE_ACCOUNTS` (or the env var), or set the flag false.
- Every test-profile token then reads as expired.
- A phone still in the test profile keeps its banner. Tap **Back to my profile**: the real token is held on the device and is restored without the server.
- Leftover test rows: they are keyed `qa_tp_<id>` / `qa_tp:<id>:…` and every report and cron already ignores them. To remove them, run the delete through `backend.test_profile.reset_profile('qa_tp_<id>')` from a shell with the production `DATABASE_URL`. It refuses any id that is not a test profile.

## Operator-only onboarding test — `trades_first_operator_test` (P0-9, 2026-08-11)

**The full seven-step recipe — collision check, experiment body, the eight-key overlay, the pre-flight verification call and the one-call rollback — is in [`plans/audit-p0-remediation/prd-p0-8-9.md` §5](plans/audit-p0-remediation/prd-p0-8-9.md), with per-claim code citations in `lld-p0-8-9.md` §6.** It is reproduced there rather than here because it is a one-off operator procedure with a defined end state. The load-bearing points, so they are not lost if the plan folder is archived:

- **`CRON_SECRET` lives in `secrets.local.env`.** Read it from there; never paste it into chat.
- **Step 0 is a collision check, not a formality.** `validate_spec(for_launch=True)` rejects a launch whose buckets overlap any **running *or paused*** experiment in the same layer, and `onboarding_v2_rollout` occupies the whole `onboarding` range. If it is already running with a matching overlay, **create nothing** — skip to the device-id step.
- **`stopped` is a one-way door.** There is no `stopped → running` transition. Before stopping an incumbent, `GET /api/admin/experiments/<key>` and **save the full row** — that response is the only restore spec, and restarting means a `revise` to a new version plus a `transition`, with metrics reset.
- **Two non-obvious overlay values.** `onboarding.league_autoskip` must be **false** (with it on, a single-league user skips the picker and the `s1.1` beat is unreachable), and `landing.try_before_sync` must be **true** even though it is not an `onboarding.*` key — without it `/api/session/demo` 404s and the landing's demo link is a dead end.
- **Verify before touching the phone.** `GET /api/feature-flags` with `X-Device-Id: <id, no `device:` prefix>` must show `experiments.trades_first_operator_test == "treatment"` and the eight-key `configs` overlay. This one unauthenticated call proves allowlist match, layer salt, bucket resolution, targeting and variant config — **all of which otherwise fail silently.**
- **Device ids rotate.** `config/tester_allowlist.json` carries them (entries use the `device:` prefix; the header does not). The device pseudo-id is minted client-side into SecureStore, so a reinstall that clears the keychain rotates it. The file exists because Render does not apply `render.yaml` `envVars` to a dashboard-created service (observed 2026-07-19).
- **`reseed-layers` refuses once any experiment has assigned a unit** — run it *before* launching, never after.
- **Rollback is one call:** transition the experiment to `stopped`. No flag default changes, no deploy.

## Retiring the onboarding experiment overlay — open-access Phase A (2026-08-15)

**Context.** [`business/product/2026-08-14-open-access-onboarding.md`](business/product/2026-08-14-open-access-onboarding.md) §5 Phase A (operator-ratified, O-1): the built v2 onboarding flow ships as the **default**, so `onboarding.landing`, `onboarding.trades_first`, `onboarding.league_autoskip`, `onboarding.quickset_prompt`, `onboarding.apple_save_moment` and `landing.try_before_sync` are now **true in `config/features.json`**. Item 2 of that phase: *"the flow stops being an experiment overlay and becomes the product. The flags stay as revert levers."*

**Nothing in this section is a code change.** Experiments live in the DB (`experiments` table, created via the CRON-gated admin routes), so retirement is a **runtime operator action** performed against prod *after* the Phase A deploy.

### First, the correctness question: what does a stale running experiment do once the flags are globally true?

Short answer: **for `onboarding_v2_rollout` v1 as specified it is a value-level no-op, but it is NOT inert** — it keeps polluting analytics, and the overlay mechanism is fully capable of overriding a `true` flag back to `false`. Retire it rather than leave it running. Mechanics, cited:

1. **The server never mixes experiments into the flag map.** `GET /api/feature-flags` returns `{"flags": flags_dict(), "experiments": …, "configs": …}` (`backend/server.py:18510-18514`). `flags_dict()` is the global map; the per-unit variant data rides alongside it, untouched.
2. **The client merge is an unconditional overwrite, not an OR.** `mobile/src/api/flags.ts:56-60`:
   ```ts
   let merged = base;
   for (const key of Object.keys(configs)) {
     const overlay = configs[key]?.flags;
     if (overlay && typeof overlay === 'object' && !Array.isArray(overlay)) {
       merged = { ...merged, ...overlay };
   ```
   There is no "overlay may only turn flags **on**" semantic — `{...merged, ...overlay}` lets an overlay value of `false` win over a global `true`. **A running onboarding-layer experiment can therefore un-ship Phase A for the units it captures.**
3. **…but `onboarding_v2_rollout` v1 cannot, as currently specified.** Its treatment `client_config.flags` sets the ten `onboarding.*` keys **true** and its weights are `control 0bp / treatment 10000bp`, so a captured unit is *always* treatment ([`business/analytics/2026-07-18-onboarding-v2-rollout-experiment.md`](business/analytics/2026-07-18-onboarding-v2-rollout-experiment.md) Spec table). True-over-true is a no-op. Non-allowlisted units are excluded before any overlay exists: targeting is `{"is_tester_allowlist": true}`, and `_targeting_match` treats a missing/false attribute as **exclusion, never default-into-control** (`backend/experiments.py:219-238`, resolution at `:248`). So no unit's flag values change either way.
4. **The danger is a `revise`, not the current row.** `POST /api/admin/experiments/<key>/revise` mints a new version (`backend/experiments.py:585-589`) with arbitrary variants. Any future onboarding-layer experiment that gives **control** a `client_config.flags` block — the natural shape for a "hold back the new flow" arm — silently re-locks those users, and by (2) the client will obey it over the global `true`. Leaving a live overlay pointed at the flags Phase A just shipped is the hazard; the row itself is not.
5. **It is not analytics-inert.** Even as a value no-op, while `status='running'`: `_persist_assignment` keeps writing `experiment_assignments` rows (`backend/experiments.py:274-289`); `stamp_for_event` keeps stamping every funnel event with `{onboarding_v2_rollout: treatment}` (`:387-407`, funnel set at `:380-384`); and the client keeps emitting `experiment_exposed` for every overlaid flag key on first consumption (`mobile/src/state/useFeatureFlags.ts:132-149`, provenance built in `flags.ts:65-67`). That attributes now-default product behavior to an experiment and corrupts the plan's §8 pre/post activation seam — which is the whole measurement basis for the flip.

**Conclusion:** retire the experiment. `experiments.engine` itself stays **true** (`aggregate_tier_labels` / `trades_home_inline` depend on it — see `config-reference.md`).

### Deploy-day procedure (run AFTER the Phase A deploy is live; prod, operator-only)

`CRON_SECRET` lives in `secrets.local.env` — read it from there, never paste it into chat.

```bash
export CRON_SECRET="$(grep -E '^CRON_SECRET=' secrets.local.env | cut -d= -f2-)"
export FTF_PROD=https://fantasy-trade-finder.onrender.com
```

**Step 1 — discover what is actually running.** Do not assume `onboarding_v2_rollout` is the live row: `trades_first_operator_test` (P0-9, section above) occupies the same layer, and `validate_spec(for_launch=True)` forbids overlapping buckets in one layer (`backend/experiments.py:474-484`) — so launching that one required stopping this one.

```bash
curl -s "$FTF_PROD/api/admin/experiments" -H "X-Cron-Secret: $CRON_SECRET" | python3 -m json.tool
```
Expected: a JSON array of `{key, version, layer, status, primary_metric, created_at, started_at, decision}`. **Act only on rows whose `layer` is `onboarding` and whose `status` is `running` or `paused`.** Rows already `stopped` or `decided` need nothing.

**Step 2 — snapshot the full row before touching it.** `stopped` is a one-way door (no `stopped → running` edge, `backend/experiments.py:76-81`); this response is the only restore spec.

```bash
curl -s "$FTF_PROD/api/admin/experiments/onboarding_v2_rollout" -H "X-Cron-Secret: $CRON_SECRET" \
  | tee docs/business/analytics/2026-08-15-onboarding_v2_rollout-final-row.json | python3 -m json.tool
```
(Commit that snapshot — it sits next to the experiment's own doc and is the only restore spec. `docs/recovery/` is **not** the right home: that folder is for branch/worktree tip shas.)
Expected: the full row including `variants_json`, `targeting_json`, `bucket_start`/`bucket_end`, `status`, `version`. **Note the `version`** — the transition call needs it and defaults to `1`.

**Step 3 — stop it.** (`running|paused → stopped` are the legal edges, `backend/experiments.py:76-81`.)

```bash
curl -s -X POST "$FTF_PROD/api/admin/experiments/onboarding_v2_rollout/transition" \
  -H "X-Cron-Secret: $CRON_SECRET" -H "Content-Type: application/json" \
  -d '{"version": 1, "to": "stopped", "actor": "operator",
       "reason": "open-access Phase A: v2 onboarding shipped as the default in config/features.json; the overlay is retired, the flags are the revert lever"}'
```
Expected: `{"key":"onboarding_v2_rollout","version":1,"status":"stopped"}`. A `409` with `illegal_transition: <from> -> stopped` means it was already stopped — nothing to do.

**Step 4 — record the decision** (`stopped → decided`; `decide` refuses from any other status, `backend/experiments.py:568-571`). This is the audit trail for "we shipped it," not a no-op.

```bash
curl -s -X POST "$FTF_PROD/api/admin/experiments/onboarding_v2_rollout/decide" \
  -H "X-Cron-Secret: $CRON_SECRET" -H "Content-Type: application/json" \
  -d '{"version": 1, "decision": "ship",
       "rationale": "Shipped as product default (open-access plan §5 Phase A / O-1). v1 was an allowlist rollout, never a powered test — no readout drawn, per its own experiment doc."}'
```
Expected: `{"key":…,"version":1,"status":"decided","decision":"ship"}`.

**Step 5 — verify the overlay is gone.** Use the operator device id from `config/tester_allowlist.json`, **without** the `device:` prefix (the file stores the prefix; the header does not).

```bash
curl -s "$FTF_PROD/api/feature-flags" -H "X-Device-Id: dev_loc-mrpy6qog-2t72t6" | python3 -m json.tool
```
Expected: `"experiments": {}` and `"configs": {}` (or entries for *other* layers only — `aggregate_tier_labels` / `trades_home_inline` are account-unit and unaffected), while `flags` shows the six Phase A keys **true**. Allow up to **60 s** for the running-experiment cache to refresh (`_CACHE_TTL_S = 60.0`, `backend/experiments.py:82`); the `transition`/`decide` calls also invalidate it in-process (`:556`, `:581`), but only on the worker that served the request.

### What deliberately does NOT change

- **`config/tester_allowlist.json` is left intact.** It is not `onboarding_v2_rollout`'s private list: `load_tester_allowlist()` is the shared source for the `is_tester_allowlist` attribute used by `aggregate_tier_labels` and `trades_home_inline`, **and** for the `POST /api/test-users` stage-user spawner gate (`backend/server.py:19006,19018`; `backend/test_users.py`). Emptying it would silently break all three.
- **`experiments.engine` stays true** — other layers are live.
- **`onboarding.share_sheet`, `rank_routing`, `demo_bridge`, `guided_layer`, `keep_warm` stay false.** Not named in the plan's §5 flip list; not Phase A.

### Rollback

Config-only, no deploy: set any of the six keys back to `false` in `config/features.json`, then `POST /api/feature-flags/reload` with `X-Cron-Secret` (`backend/server.py:18517-18527`). Revert `onboarding.landing` and `landing.try_before_sync` **together** — `/api/session/demo` 404s without the latter (`backend/server.py:18929`). Restarting the retired experiment is *not* the rollback path: it needs a `revise` to a new version with metrics reset (Step 2's snapshot is the spec).

## Render cold starts — keep-warm cron (onboarding item 3, 2026-07-17)

Prod runs on Render's **free tier**, which spins the web service down after ~15 min idle; the next request pays a **30–60s cold start**. The onboarding redesign's <60s time-to-first-trade-card budget assumes a warm server, so a scheduled GitHub Actions workflow keeps it warm.

- **Where:** `.github/workflows/keep-warm.yml` — every 10 min, GETs `https://fantasy-trade-finder.onrender.com/api/feature-flags` (in-memory flag map, no DB or external calls) with User-Agent `ftf-keepwarm`. URL is overridable via the GitHub repo variable `FTF_PROD_URL`.
- **On/off switch:** the workflow itself — GitHub → Actions → "keep-warm" → "…" → Disable workflow. The `onboarding.keep_warm` feature flag does **not** gate this ping; it's reserved for future server-side warm affordances.
- **Expected effect:** the service should ~never idle out, so first onboarding requests land warm. Pings show in Render logs as `ftf-keepwarm` GETs on `/api/feature-flags`.
- **Caveat — best-effort, not a guarantee:** GitHub cron can drift by minutes or skip runs entirely under Actions load, and scheduled workflows are auto-disabled after 60 days of repo inactivity (re-enable in the Actions UI after quiet stretches). Onboarding UX must still mask a cold start; the always-on alternative (Render paid tier) is weighed in `docs/business/finance/2026-07-17-render-paid-tier-memo.md`.
- **Manual test:** Actions → keep-warm → "Run workflow" (workflow_dispatch), then check the job log for `HTTP 200`.

---

## KTC consensus blend — source fragility + kill switch (#145/#148, 2026-07-17)

The baseline consensus seeds are a **blend of DynastyProcess and KeepTradeCut** (`backend/data_loader._apply_consensus_blend`, applied at pool build inside `_fetch_dynasty_process`). DP remains the pool's spine — universe, crosswalk, and value scale are DP's; KTC contributes an ordering opinion (weighted `ktc_blend_weight`) and, for `sf_tep` TEs, a premium (`tep_te_uplift`). See [config-reference → Consensus seed blend](config-reference.md).

- **Sourcing mechanism (fragile — unsanctioned):** KTC has no official API. The fetcher GETs `https://keeptradecut.com/dynasty-rankings` once per boot (24h in-memory TTL, browser headers to clear Cloudflare — same lesson as the Sleeper 1010 / ESPN UA fixes) and extracts the embedded player list from the page HTML (`parse_ktc_players`): the `<script type="application/json" id="ktc-players">` element on current pages, else the legacy `var playersArray = [...]` literal. Each entry carries both formats plus TE-premium variants (`tep`/`tepp`/`teppp`); we read `oneQBValues.value` for `1qb_ppr` and `superflexValues.tep.value` for `sf_tep`. **Expect this to break without notice** — a page-markup change (variable renamed, array inlined differently, values moved behind XHR) or a Cloudflare block. It is a *scrape*, not a contract.
- **The 2026-10-29 break (fixed in the scraper PR of 2026-11-03):** KTC moved the list from the `var playersArray = [...]` literal into the `ktc-players` JSON element (the page now does `var playersArray = JSON.parse(document.getElementById('ktc-players').textContent)`). The old regex found nothing, so every load from at least 2026-10-29 02:16Z logged `KTC fetch failed (playersArray not found in KTC page)` and seeded DP-only. The fields and value paths didn't change. **While `ktc_blend_weight` is pinned to 0** (models-lead addendum R2), a fixed scraper changes nothing: weight 0 short-circuits before KTC is fetched. Restoring the blend is a separate, deliberate knob write (addendum R4).
- **Fail-soft (never blocks boot):** any KTC problem (fetch error, 403, player list not found, JSON change) is caught — `_ktc_consensus` logs `⚠️ KTC fetch failed …` and returns `{}`, and the blend then leaves the maps **DP-only**, exactly mirroring the DP CSV's own last-good/flat-Elo fallback. A failure is cached for the TTL so a broken endpoint isn't re-hammered by every pool rebuild in one process. Boot always succeeds.
- **Kill switch (no code change, no redeploy needed for the value knob):** set `ktc_blend_weight = 0` via `PUT /api/admin/config/ktc_blend_weight` (with `tep_te_uplift = 1` for a full revert). Weight 0 makes the seed pipeline **byte-identical to the pre-#145 DP-only baseline** and short-circuits before KTC is ever fetched. **Takes effect on the next boot / pool rebuild** — the universal pool is built once per boot, so bounce the service (or wait for the next daily rebuild) after flipping it. This is the lever to pull if KTC starts serving bad/garbage values (as opposed to being merely down, which already fails soft).
- **Symptoms of a silent KTC break:** the boot log shows `⚠️ KTC fetch failed` (down → DP-only, benign) OR — worse, if the markup changed but still parses — occupancy drift / weird top-of-board ordering with **no** warning.
- **The launch alert (S5, models-lead's launch plan):** every blend (once per format per pool rebuild, so at least daily with the 24 h KTC TTL) checks its own health and prints **one `🚨 KTC-BLEND-DEGRADED fmt=<format> reason=<…>` line** when it is off. A Render log alert on the text `KTC-BLEND-DEGRADED` is the alerting hook (release-lead owns the alert). The reasons:
  - `unavailable`: KTC returned nothing, so that format's seeds are DP-only;
  - `thin`: fewer than `KTC_MIN_MATCHED` (50) pool players matched, so a page change still parses but matches almost nothing. That format stays **DP-only**;
  - `partial`: 50+ matched, but they cover less of the pool than `KTC_MIN_COVERAGE`, overall (0.59) or for a position (QB 0.63, RB 0.59, WR 0.63, TE 0.47), each about 85% of the last healthy fetch's coverage (2026-07-17: 0.697 overall). That format stays **DP-only**, and the line names the short floors (`short=…`). models-lead addendum R5: the rank-normalization maps the matched set onto the top of the whole pool's DP curve, which is only right when the matched set covers most of the pool;
  - `disagrees`: KTC's ordering over the matched players has a Spearman rank correlation with DP's below `KTC_MIN_RANK_CORR` (0.7). On the real 2026-07-17 data it is 0.935 (1QB) and 0.959 (SF-TEP), so this flags garbage that still parses.

  `unavailable`, `thin` and `partial` keep that format DP-only (the line says so). On `disagrees` the blend still runs, and the line says "blended anyway". The lever is the kill switch below. `data_loader.KTC_BLEND_STATUS` holds the last state per format (`state`, `matched`, `coverage`, `short`, `rank_corr`, `checked_at`). **While KTC's fetch is failing (since at least 2026-10-29), this fires `unavailable` on every pool build once merged,** unless `ktc_blend_weight` is pinned to 0: weight 0 skips the blend and records nothing. In hermetic test runs the line appears only from tests that stub KTC out or build a 2–3-player pool (6 lines across the 17 loader test files, 2026-10-27); a blend over a real-size pool with the fixture prints nothing. **On an alert:** check the KTC page by hand (hand probe below), then, if the values are wrong rather than merely down, set `ktc_blend_weight = 0` and bounce. That is a model change (DP-only seeds), so tell models-lead. Guard: `backend/tests/test_ktc_blend.py` pins parse, blend-off byte identity, occupancy sanity, and the sf_tep TE≥1qb invariant against checked-in fixtures (network-free). To refresh after an intentional KTC data shift, re-dump `backend/tests/fixtures/ktc_rankings_snapshot_*.html` (trimmed page) and `ktc_blend_pipeline_*.json` (matched DP+KTC pool) and re-run the suite.
- **Value-history versioning — NO marker/rescale needed (unlike #117):** the daily `value-snapshot` cron writes whatever the current seed map holds, so post-#145 snapshots carry blended values while pre-#145 rows carry DP-only values. This is safe *without* a `value_history_seed_scale`-style migration because (a) both are on the **same 0–10k value scale and the same affine Elo map** — only the ordering/magnitude of individual players shifts slightly, not the scale — so the FB-61 30d-trend deltas stay meaningful (a player whose blended value rose reads as a riser, which is correct); and (b) the #117 rescale existed only because that change moved the *scale itself* (linear→affine), which is invertible; a blend is not a scale change and has no closed-form inverse. The 30d window self-heals as pre-blend rows age out. Accepted; revisit only if trend glyphs look wrong through mid-August 2026.
- **Hand probe:** `python3 -c "import backend.data_loader as d; print(len(d._ktc_consensus()))"` (prints the matched-row count, or 0 if KTC is down). Matching uses the DP `db_playerids.csv` crosswalk (`ktc_id`/`mfl_id` → DP name, position-strict per #127) with a name fallback; on the 2026-07-17 data 441/464 KTC players matched the DP pool (unmatched KTC players are ignored — universe unchanged).

---

## Analytics platform P0 — WAL, wrapped cutover, kill switches (2026-07-17)

ADR-007 / docs/plans/analytics-platform/lld.md. Operational facts:

- **SQLite WAL is now ON.** The product engine's on-connect listener sets `journal_mode=WAL`, `synchronous=NORMAL`, `busy_timeout=5000`, `wal_autocheckpoint=1000` (~4 MB). Expect `trade_finder.db-wal` / `-shm` sidecar files next to the DB — back up all three together (or use `sqlite3 .backup`). `GET /api/admin/analytics/health` (X-Cron-Secret) surfaces `wal` (must be `true` on SQLite; `null` = Postgres, fine), `event_id_index_present`, `wal_file_bytes` (should stay ≲ a few MB — a runaway means a stuck reader pinning the WAL), and the since-deploy ingest counters (`txn_failed` growing = look at DB lock contention).
- **wrapped_events cutover rollback = revert the deploy.** The cutover is the one non-flag-gated P0 change: the five wrapped writers now write `user_events`, and the boundary instant is `model_config` key `analytics.wrapped_cutover_at` (epoch seconds, seeded once at first boot). Rolling back the deploy restores the old writers and the old narrative reader; the key is INSERT-or-ignore so it survives the rollback and stays correct on roll-forward (events written to `user_events` during the rollback window are invisible to the legacy reader — an accepted, bounded gap). **Never edit the key by hand** — moving it double-counts or hides league-activity rows.
- **Pause vs engine-flag kill:** to stop client event ingestion, flip the `analytics.client_events` feature flag off (route 404s under the v0 contract; from P1 it answers `disposition:"disabled"` and clients stop flushing). That is the pause lever. Do NOT "kill" analytics by touching the engine wiring or dropping indexes — the ingest/ro engines are import-time constructs shared with boot checks, and the unique `event_id` index is the retry-idempotency keystone (dropping it turns every client retry into duplicate rows).

## Reading REAL analytics (prod, not dev) — 2026-08-05

`data/trade_finder.db` is the **local dev** DB and contains almost nothing but
test-suite artifacts (`caller_uid`, `user_anchor_test`, `stm_user` are pytest
fixtures). Any analytics run against it is measuring the test suite. Real usage
lives in Render Postgres.

```bash
python3 -m backend.tools.prod_analytics --diagnose          # eventing health
python3 -m backend.tools.prod_analytics --report overview --days 28
python3 -m backend.tools.prod_analytics --list
```

Read-only is enforced **server-side** (`default_transaction_read_only=on` +
`statement_timeout`), so the connection cannot write even if the code tries.
Credentials come from `DATABASE_URL_PROD` in `secrets.local.env` — never pass
them on the command line (shell history). Or just open
`https://fantasy-trade-finder.onrender.com/admin/analytics.html`.

**Latency caveat (2026-08-05):** `api_request_failed.ms` is **omitted** when a
request spanned a foreground exit (`bg: true`). Filter on "`ms` present";
averaging raw `ms` includes device-sleep time and is wrong.

## Analytics platform P1 — ingestion pipeline + kill-switch latency (2026-07-18)

The `/api/events` rewrite (`backend/analytics_ingest.py`) + mobile SDK rewrite. Operational facts:

- **Two flags, two jobs.** `analytics.ingest` = **server acceptance** (off → the endpoint answers `disposition:"disabled"`; P1+ clients retain their queue and back off, so no data is lost, it just doesn't land). `analytics.client_events` = **client emission** (off → SDKs stop `track()`-ing and stop flushing). To fully stop the flow fast, flip `analytics.ingest` off — one server reload, no client dependency. `analytics.client_events` off only stops *new* emission on clients that have fetched the flag.
- **Kill-switch latency, stated honestly.** Server flags take effect at the next `POST /api/feature-flags/reload` (operator-driven, ≤ minutes — there is no TTL). Clients pick up a flag flip at cold start OR the ≥30-min foreground config refetch that ships in the P1 binary (App.tsx `maybeRevalidateFlags`). **Binaries predating P1 only refetch flags at cold start** — their bound is next cold start, which for a backgrounded app can be long. This is why `analytics.ingest` (server-side) is the real kill lever.
- **Ingest never 4xx/429s.** Rate-limit / unknown-type / oversize are "accepted-and-dropped" (200). The dedicated `ingest_engine` runs each batch in one `BEGIN IMMEDIATE` transaction with a 150 ms lock budget; under DB contention (an NFL-Sunday burst) ingest sheds the batch (`disposition:"ok"`, `accepted:0`) and clients requeue — product-route latency is protected by design. A rising `txn_failed` counter on the health route = expected shedding under load, not a bug, unless product p95 also moves.
- **`quickrank_completed` is dark until a client ships** the `via:'quickrank'` reorder flag (in the P1 mobile build); the route wiring (`server.py`) is live and waiting.

## Render ignores render.yaml envVars on the dashboard-created web service (2026-07-19)

Adding `FTF_TESTER_ALLOWLIST` to `render.yaml` envVars and deploying did NOT set the variable — the web service was created via the dashboard, not the blueprint, so blueprint envVars never apply to it. Symptom: experiment targeting on `is_tester_allowlist` matched nobody after an apparently-successful deploy. Fix shipped: `backend/experiments.py` unions the env var with git-deployable `config/tester_allowlist.json` (commit b689f28). Rule of thumb: anything that must reach this service's environment goes in the dashboard by hand; anything that must be automatable goes in a config file.

## Offline eval harness — replay/IPS on the F1 impression spine (F8, 2026-07-26)

`backend/eval/` grades candidate deck rankers on logged data before any user sees them (docs/plans/tiktok-discovery/prds/F8-offline-eval.md). Read-only against product tables; only writes are JSON-lines run records under `data/eval_runs/` (gitignored).

- **Grade candidates:** `python3 -m backend.eval.replay --scorer base_score --scorer random` (default DB; `--db path.db` for a copy/snapshot — prefer grading a `sqlite3 .backup` copy on prod). Prints a markdown table (IPS/SNIPS, 95% cluster-bootstrap CI, ESS, verdict vs the `production` baseline) plus exclusion accounting: `null_propensity` / `never_viewed` / `undo_reversed` per card, then whole-deck reasons, each also counted in decks: `calibration_refresh` (a deck Calibration's targeted refresh built, `deck_source='grading_refresh'`; never shown in Trades, so it is out of replay, e(k) and calibration, ahead of every other reason) / `partial_run` (a card from a partial run, `evidence_tier='partial_run'`) / `in_flight` (its pack isn't final yet, unretired and within 25 h of the read's `as_of`, or a deck served at or after `backend/eval/data.PACK_REQUIRED_SINCE` has no pack yet within that window; it may still be live, so this is **not** an error) / `pack_integrity` (its pack fails its checksum, has an unknown version, or holds another run's cards) / `withdrawal_conflict` (a recorded never-delivered withdrawal's row has a `delivered_at`, or a withdrawal index is outside the deck) / `incomplete_deck` (a gap in its card indexes after the pack merge that no never-delivered withdrawal explains, an outcome past its pack's last recorded delivery, or a required pack missing past 25 h) / `no_delivery_evidence` (a paged deck, `page_store` marker or `evidence_tier`, with no pack and no `delivered_at` on any row) / `missing_scorer_inputs` (a card with neither `features_json` nor a compact block, C7 (iv)) / `scorer_error`. The counts must sum to the loaded total; a printed WARNING means a harness bug, file it. Any `pack_integrity`, `incomplete_deck`, `withdrawal_conflict` or `no_delivery_evidence` count is evidence loss: investigate the evidence writer. `withdrawn_removed_cards` is not an exclusion: it counts the never-delivered withdrawn cards (`deck_card_withdrawals`) removed from included decks, whose later cards move up to their displayed positions. `withdrawn_removed_by_reason` splits it by `reason` (`i1_dropped`, `disposition_cut`). `upgrade_misses` sums the packs' cause-coded upgrade misses (U4-R2) over every loaded deck; a line starting `ERROR U4-R2:` means `other` > 0, which must be 0: take it to models-lead. Every report and run record carries the eval-rule version (`replay.EXCLUSION_RULE_VERSION`, now 6: delivered-position exposure, the `as_of` read filter, the `calibration_refresh` exclusion, serve-time withdrawals at displayed positions, paged decks never legacy, in-flight packs, and serve-time display moves with the logged scorer ranking by displayed position); comparing runs across versions prints `RULE-MISMATCH`. **The read is settled by default:** without `--as-of`, it grades decks served before now minus `--settle-lag-days` (default 7), as of the window's last `served_at` plus the lag. Outcomes acted after `as_of` aren't read, so late views and proposes have time to land. Each record also carries the pinned V-vector and the `model_config` SHA-256 it was graded under (`config`). The rules are in `docs/plans/trade-time-to-suggestion/eng-evidence-contract.md` §8.
- **Sanity first, always:** `python3 -m backend.eval.replay --self-check` replays the logged policy against its own logs; the observed like/propose rate must fall inside the replayed CI (exit 1 otherwise). Run it before trusting any candidate readout — a self-check failure means the log or the estimator is broken, not the candidate.
- **`redacted_partners`** (models-lead E-b5) is the window's count of distinct account-deletion tokens (`redacted:…`) among the cards' partners. A refit that differs before and after a deletion is explained by it: a deleted user who reappears under their platform id splits that pair's history. It's a count only. No eval tool resolves a token, and none uses a hash that embeds the partner (`trade_hash` and the like) to work out whose a redacted record was (legal R28.20 (viii)).
- **Redacted decks (`partner_redacted`, models-lead addendum J1).** The deletion scrub nulls a deleted partner's cards' blended scores (`base_score`, `final_score`, `surplus_margin`), and a scorer would read them as 0 and sink the card. So the loader excludes any deck holding such a card (its `partner_user_id` is a `redacted:` token), below every integrity reason and below `partial_run`.
  - **Replay, e(k) and calibration** leave the deck out and never score it.
  - **The B-DK audit, G3's joins and the flip read's checks** keep it.
  - **The fit** (`value_model.build_training_rows`, and replay's `_fit_rows`) never trains on a redacted card; the model's `meta["exclusions"]` names the count.
  - **The trigger:** the replay report prints `partner_redacted (J1): n of N decks in the window excluded (x%)`. A calibration read gets the same from `data.partner_redacted_share(decks)`. **Above 5%, a read used for a gate goes to models-lead before it's used:** the excluded decks are selected by league.
  - Eval rules are version 7 from this change, so estimates aren't comparable with version 6 runs.
- **What the scrub cleared (models-lead G-a5)** prints once under the replay report, over every deck loaded:
  - the redacted cards;
  - those lacking each c2 field, today `likes_you`. Legal's uniformity rule strips it from every redacted card, true or not, so this is an upper bound and the true count is unknowable by design;
  - the decks whose pack carries a `redacted_at`, and how many of them were redacted since the previous persisted read of the same window (same `--db`, `--since`, `--until`, `--as-of`). Re-reads at one `as_of` stay stable only between redactions.
  - **Redacted decks are excluded, not compared (J2).** A replay difference on a clean deck is a defect.
- **The value-model store hook** (`eval/redaction.redact_model_store`, models-lead E-b3) applies legal R28.22 to every record's `partner_rates`: a key whose viewer is the deleted user (their own rates) is deleted, and a key whose partner is the deleted user takes the scrub's token. It drops a torn (unparseable) line that may hold a deleted id: the loader skips those lines anyway. It takes no lock, because `value_model.append_model` has none and that module is engine-hashed. A refit appended during the rewrite would be lost, so the scrub calls the hook in the daily tick before `nightly_refit`, never beside it. The daily tick is serial (`--workers 1`), so the only collision left is an operator refit: **never run `python3 -m backend.value_model --refit` while the daily tick runs.** The scrub retries the hook when it raises (the store kept changing). The hook refuses a mis-built token map (`ValueError`, no ids in the message): every value must start with `redacted:` and must not itself be a key. A symlinked store path is resolved to its target.
- **`UNRELIABLE` verdict** = ESS below the gate (`EVAL_ESS_MIN`, default 100). That is the harness refusing to bless the number, not a failure — collect more log or narrow the question. The `random` scorer is a permanent canary: it must grade worse than `production`; if it ever grades level on healthy volume, stop and debug the harness.
- **Trainable scorers (F6):** the harness enforces the time-ordered protocol — `--eval-start` is mandatory for any scorer with `fit()`; fitting sees only pre-split decks, scoring only post-split. There is deliberately no shuffled-CV mode.
- **Nightly re-runs:** `python3 -m backend.eval.nightly` (or `backend.eval.nightly.run_all()`) grades every registered scorer on the trailing 30d (the CLI grades the 30d ending `--settle-lag-days`, default 7, ago, as of its last served deck plus the lag; `run_all()` with no lag, as the daily tick calls it, grades up to now), idempotent per (UTC day, scorer, window) via `runs.jsonl` — safe to re-invoke. Per-scorer failures are recorded as `status:"error"` records and counted, never raised. **The `/api/cron/daily-tick` hook is NOT wired yet** (W4 handoff — F7 owned server.py that wave); until the lead pastes the snippet from `feedback-workspace/tiktok-discovery/build/W4-F8.md`, nightly runs are manual.
- **The gate (process):** no ranking-affecting change (F5 η's, F6, tweaks) graduates without (a) a replay win with adequate ESS, then (b) an interleaving/experiment win. Cite run records, not vibes.

## 200 ms flip: model-side 24 h read (2026-10-26)

After `trade.packed_evidence` and `trade.first_page_store` go on together, models-eng runs the model-side read over the first 24 h and posts the output; release-lead collects it for models-lead (`docs/plans/trade-time-to-suggestion/eng-evidence-contract.md` §8, "The 24 h flip read").

- **Run it read-only:** `python3 -m backend.eval.flip_read --db "$DATABASE_URL_PROD" --allow-postgres-readonly --since <flip time, ISO UTC> --as-of <flip + 24 h> --weekly` (add `--json` for a pasteable object). Load the URL from `secrets.local.env` without printing it. Without the flag a Postgres URL is refused; with it, every session is set read-only and must report `transaction_read_only = on` before anything reads. A SQLite copy needs no flag (`--db path.db` opens `mode=ro`).
- **The settle is built in:** `delivered_at` is stamped off the request thread, so a read as of "now" can catch an outcome before its card's stamp and show a live deck as `incomplete_deck` (a transient G2 FAIL). The tool applies the settle itself: its `as_of` is at most now minus 5 min (`STAMP_SETTLE`). That is the default, and an `--as-of` later than that (the command above, run right at flip + 24 h) is clamped to it, with a `flip_read: note:` line on stderr giving both values. Nothing to wait for or add by hand.
- **Reading it:** G1, G2, G3, G7, G8, G9 and G10 (at `--i1-mode` 0 or 1) are barred (PASS or FAIL). G2 bars `incomplete_deck` over the final packed decks and every pack-less (live-evidence) deck; its 10-deck minimum counts final packed decks only. G3 bars outcomes joining no card and, apart, outcomes on a ghost row (a ghost reached a client). G1 also FAILs on a pack whose whole `display_moves` record breaks the writer's contract (moves past `as_of` included; models-lead F1). Eval itself checks only the moves delivered by `as_of`, so a re-read stays stable while the writer is still flagged at once; that malformed-moves count comes to models-lead. G10 reports withdrawals by reason and is barred on `i1_dropped`: `--i1-mode` (default 1, the launch `trade_i1_mode`) makes any `i1_dropped` a G10 FAIL at 0 or 1, and only reported at 2; pass `--i1-mode 2` only for a window run at mode 2. `OVERALL: INSUFFICIENT` means fewer than 10 final packed decks: rerun with `--as-of` at flip + 48 h.
- **Exit status:** 0 = PASS; 1 = FAIL, or a `--weekly` ceiling OVER (either wins over INSUFFICIENT); 2 = a refused database or a `ReadOnlyViolation` mid-read (nothing on stdout), or a usage error, a malformed ISO 8601 `--since`, `--until` or `--as-of` included; 3 = INSUFFICIENT (nothing failed, but not a pass); 4 = the tool crashed (its traceback on stderr): not a verdict, take the traceback to models-eng. Exit 1 is only ever a verdict.
- **G7 (models-lead addendum C4):** `other` = 0 is the only bar.
  - `restart_split`, `evicted_split` and **row gone** are reported.
  - **Row gone** is the misses whose pack recorded a stored count above the card while its page row was gone (`upgrade_miss_row_gone`), how many of them are named (`upgrade_miss_cards`), and the C4 (d1) split: **replaced** (the row now holds a newer deck, explained), **no_row** (aged, over budget, or a bug) or unsplit. (d1)'s sub-count is the named one. A rising no_row is a page-store bug for trades-eng. The split needs #454's writer: before it, every entry reads unsplit; with it, an entry is unsplit only when its pack predates the page-store key, the key's read failed, or the deck's own row was back. A pack failing G1 is not read for row gone, and G1's `pack_integrity` decks don't count toward the G7 upgrade-miss sum either.
  - The U4-R4 sum (named misses / viewed cards) over the read window is **indicative only**.
  - The ceiling, `restart_split + evicted_split` ≤ 1% of viewed cards over any rolling 7 days, reported per cause and with row gone, is read with `--weekly`. Those two causes are named (`U4_R4_CAUSES`): `other` and any cause added later stay out of the sum.
- **Error output is redacted (exit 2, usage errors included, and exit 4):** every piece of a database URL on the command line after its scheme that is 3+ characters long, split on `: @ / ? & = # ,` and also percent-decoded (`+` read both as itself and as a space), becomes `***`, longest first. That covers:
  - a driver's connect error, which can echo a password with an unencoded `@` as part of a "host", or split a host list on `,`;
  - a URL parser's error;
  - a URL passed by mistake as a stray argument.

  1–2 character pieces aren't redacted, and harmless words in the URL (a username like `postgres`) are redacted along the way. A SQLite path isn't redacted. Percent-encode the password in `DATABASE_URL_PROD` anyway. Tests that build Render-shaped URLs use `.invalid` hosts: Render's wildcard DNS resolves made-up `*.render.com` names.
- **Stop rule (B3 (f4)):** if G1 fails or G3 has orphans (outcomes joining no card), that window's evidence is being lost. models-lead recommends the kill (`first_page_store_enabled` 0) at once, and the operator decides via release-lead. Any other failure goes to models-lead, an outcome on a ghost row included: that is a serve bug (a ghost reached a client), not lost data.
- **#535's decks in G3 (models-lead addendum G3):** release-lead copies every `deck-evidence <deck_job_id>: n delivered cards of a deck with no evidence` line in the read's window into the read (G3-a). Pass that file as `--no-evidence-log <file>` (bdk_audit takes the same file for its no-evidence bucket).
  - **What explains an orphan (G3-b, as corrected by I3-a):** its impression id's run is a captured `deck_job_id`, whatever its index. #535's n counts the cards actually sent, so a deck with a cut or a drop sends an index at or past it. Such orphans are reported as `explained: no-evidence deck` and don't FAIL. Those at or past the deck's logged count (its lines summed) are printed apart as `past the logged count: m`, and don't FAIL alone either. Both count toward G3-d's 1%.
  - **What still FAILs and recommends the kill:** any other orphan (G3-c), or explained outcomes above 1% of the window's outcomes on packed-admitted decks (G3-d).
  - **Without the file**, G3 says `none given` and no orphan can be explained.
  - **Any #535 deck in the lines** prints that trades-eng closes the path before the launch-week freeze, and mode 2 waits for that fix (G3-d).
- **Weekly:** the `--weekly` lines (U4-R4 named upgrade misses ≤ 1% of viewed cards, B4 disposition cuts ≤ 5% of delivered-range positions) ride the BL-001 monitor through head-bizops for the first 4 weeks. An OVER goes to models-lead.

## B-DK-4..7 production audit (2026-10-26)

`backend/eval/bdk_audit.py` counts served violations of `deck.quality_filters`' four rules against a bar of 0: B-DK-4 breakup, B-DK-5 filler, B-DK-6 redundant TE/QB, B-DK-7 repeat (models-lead-launch.md addendum C §C5). It's a prod read, run only on the operator's word: first on the post-flip window, then weekly with the readout. It isn't flip-gating; it's due before the launch-week freeze.

- **Run it read-only:** `python3 -m backend.eval.bdk_audit --db "$DATABASE_URL_PROD" --allow-postgres-readonly --since <window start, ISO UTC> [--until <end>]` (add `--json` for a pasteable object). Load the URL from `secrets.local.env` without printing it. It uses the flip read's read-only engine, error redaction and `as_of` settle (a `bdk_audit: note:` line on stderr when it clamps).
- **What it reads:** each Trades deck in the window: its first 30 cards by displayed position, plus every card with a `viewed` outcome. Calibration refresh decks are left out. `pack_integrity` and `withdrawal_conflict` decks are skipped and counted, since their displayed positions can't be trusted. A viewed card with no full row is reported by its pack's `upgrade_miss_cards` cause (U4-R3; no entry reads `other`).
- **Reading it:** each rule prints violations, audited cards, protected (exempt) cards, not-auditable cards, the bar and a status. `NOT_AUDITABLE` prints `n/a`, never 0.
  - **B-DK-4, B-DK-5 and B-DK-6 read the filter's own inputs (models-lead D2, #492).** The pack's `run["filter_inputs"]` records the market, positions, lineup slots, the viewer's and counterparties' QB/TE holdings, and the trade_hashes it protected. `valuation_json` is never read: approximate values can't certify a zero bar.
    - The `Filter inputs` line counts the audited decks by record state:
      - `recorded`;
      - `record_failed`: recording failed or the record is malformed;
      - `pack_without_record`: packed before #492;
      - `no_pack`: live evidence, meaning pinned, opponent, intent, presentation-exempt and demo decks, and any deck without a pack.
    - Only `recorded` decks are audited for B-DK-4..6; on the rest those rules are not auditable, so the read is `INCOMPLETE`, not a pass.
    - A deck whose record says `filter_ran: false` went out unfiltered. It's skipped for every rule and counted as `filter_not_run`.
    - A record value that's neither null nor a number makes the record `record_failed`.
    - **A card holding an asset in the record's `market_coerced`** (#515: the filter saw NaN or infinity and the record wrote null) is not auditable for breakup and filler. Those rules read such a value order-dependently. B-DK-6 still checks the card.
    - An asset the record never saw makes its card not auditable. A recorded null (or NaN) market goes to the rules as the filter saw it. An unknown lineup means the filter skipped B-DK-6, which reads as a pass.
    - From #515's `market_coerced` on, a null market not listed there is a genuinely unseeded asset and is audited exactly. On a v6 record written before `market_coerced` (#515 before `68d602f2`), check a filler FAIL on a card with a null-market asset by hand: a NaN seed may sit behind that null.
  - **Protection:** on a recorded deck it's the filter's own protected trade_hashes, so a fatigue retest card is handled correctly. On a deck without a record (B-DK-7 only), it comes from the row's flags. A fatigue retest isn't recorded there, so check a violation's `trade_hash` against `deck_suppressions.retest_trade_hash`.
  - **What a PASS certifies (models-lead F3):** zero violations among the non-protected audit-set cards, and no non-protected card left unchecked. The `exempt (protected) cards by deck` line splits B-DK-4..6's exemptions into recorded and no-record decks, so a PASS that rests on exemptions shows.
  - **`B-DK-7 decks with a serve-time cut in their first 30` (models-lead G-b4, replacing F4's line):** every deck with a never-delivered withdrawal inside its displayed first 30 lands in exactly one bucket:
    - `audited, packed`: D3 re-capped it, and a breach there may be explained by the response boundary (below).
    - `audited from rows, no pack`: S1b partial runs and lost or in-flight packs. D3 didn't run, so a breach is a violation.
    - `not checked, live evidence`: intent, pinned and opponent decks. B-DK-7 doesn't check them, so their window cards are not auditable (`live_cut`) and B-DK-7 can't PASS while this is above 0. **This is F4's trigger: send n to head-eng from the 24 h read and every weekly read before the freeze.** If it's above 0, trades-eng's extension lands before the freeze.
    - `not checked, no rows and no pack`: #535's decks, counted from the read's captured log lines. Pass them with `--no-evidence-log <file>`: release-lead's G3-a copy of every `deck-evidence <id>: n delivered cards of a deck with no evidence` line in the window. The count is an upper bound: every captured #535 deck, cut or not, since eval can't see their cuts (models-lead I3, M3). Without the file it prints `not read`.
  - **`B-DK-7 response boundary (models-lead G-b1)`:** a breach on a packed deck is explained as `boundary` only with both proofs, from the pack's `deliveries` and the deck's rows:
    - a recorded cut before the over-cap card whose displayed slot is inside the first 30;
    - re-running the cap inside the card's own response, with earlier responses fixed, leaves that response's order unchanged.
    - A missing row, a missing cut or no pack is a violation.
    - The line gives n, the decks, and their rate over audited packed decks, with up to 5 examples. **Above 1% in the 24 h read or any weekly read, (c) (hold the card back to the next response) is required before the launch-week freeze (G-b3).**
    - A B-DK-7 PASS with a boundary n above 0 says so in the report's first line (G-b2): it's a known residual the user saw, not a clean pass.
  - **`Not auditable, by cause (models-lead H-a2)` and `INCOMPLETE from redaction only: yes/no`:** each rule's unchecked cards split by cause (`redacted`, `no_full_row`, `no_filter_record`, `asset_not_recorded`, `market_coerced`, `live_cut`), and B-DK-7's incomplete decks too. `yes` means every unchecked card in every rule that isn't PASS is redacted and no deck was skipped. Under H-a3 such a read meets its bar when the checked cards have zero violations and redacted cards are at most 1% of the audit-set cards; the read then says `meets the bar: n redacted, not checked`. Anything else goes to models-lead.
  - **`Redacted partners (account deletion): n of N audit-set cards (x%)`:** the deletion scrub drops a deleted partner's `trade_hash`es from `filter_inputs.protected` and their `qb_te` entry, and may clear their rows' `likes_you`. So a card whose partner is a `redacted:` token has unknown protection and holdings, and it's not auditable for B-DK-4..6. For B-DK-7 its copies still count toward the cap for every other card (models-lead H-a1). Only its own over-cap verdict is unknown: such a breach is never a violation and never explained, and its deck is incomplete (`redacted`). Only the token marks the card, never a hash.
  - **A B-DK-7 breach** whose example shows ghost slots or withdrawn cards may come from the serve order, not the filter: the filter ran before those were removed.
  - **B-DK-7 explains three kinds of breach (the third, `boundary`, above)** (counted in `explained`, not violations; each example carries its `why`):
    - `protected`: every over-cap card is protected (they hold their positions).
    - `short_deck`: the deck had fewer than 30 cards the cap could keep, so the cards `_repeat_cap` deferred still sit inside the first 30. The audit re-runs `deck_quality._repeat_cap` itself on the deck's whole displayed order. If the order is unchanged (the filter could do no better), the breach is explained. That needs a full row for every displayed card; without one, the breach stays a violation. It also needs proof the loaded cards are the whole deck, so these breaches stay violations too:
      - a loader exclusion, except a packed deck that's only `in_flight` (a pack holds every built card). A pack-less `in_flight` deck, or a lost pack's `incomplete_deck`, holds just the first 30 and the viewed rows;
      - a `partial_run` deck (its delivered rows);
      - **a pack-less deck of 30 or more cards, never-delivered withdrawals included.** Owner and prepared decks publish in batches of 30 then 100, and one stopped after its first batch carries no marker. So a complete pack-less deck of 30 or more reads FAIL: the safe side.

      Also conservative: a packed deck has no rows for its unviewed cards past the first 30, so after the flip a short-deck-style breach on a deck of more than 30 cards reads FAIL, unless the record carries `repeat_head`. That's trades-eng's v6: the trade_hashes of the cards the cap kept, written only when it kept fewer than 30. Then the breach is explained when every unprotected over-cap card is one the cap deferred (not in `repeat_head`), and a `repeat_head` naming one is a violation. Without the field, check those examples by hand.
  - **A malformed row is not auditable, never a crash:** an `assets_json` side that's missing, empty or not a list.
  - Any FAIL goes to models-lead.
- **Exit status:** 0 = PASS; 1 = FAIL; 2 = a refused database or a `ReadOnlyViolation` (nothing on stdout), or a usage error; 3 = INCOMPLETE (nothing failed, but a rule couldn't check every card, or a deck was skipped: not a pass); 4 = the tool crashed (its redacted traceback on stderr): not a verdict, take it to models-eng.

## MFL numeric league ids wiped draft picks on session init (#200, 2026-07-27)

Operator report: "Draft picks are missing from league summary" (League Rankings, MFL league 62846 "The Dependables League"). Root cause: session-init's #158 owned-pick sync daemon gated the Sleeper grid rebuild on `str(league_id).isdigit()` alone — but MFL (and Fleaflicker) NATIVE ids are numeric too (the #149/#150 misroute class). For an MFL league the Sleeper traded-picks/rosters fetches came back empty, so `sync_draft_picks(roster_ids=[], …)` REPLACE-synced the league's `draft_picks` to an EMPTY grid — silently deleting the rows `_sync_mfl_owned_picks` normalized at link time. Every app open into the league re-wiped them, so `/api/league/power-rankings` served `picks: {count: 0}` and the client (correctly) hid the Picks pill/segment/drill-in.

- **Fix (2026-07-27):** the daemon now discriminates with `is_linked_platform_league(league_id)`: platform-linked numeric ids skip the Sleeper grid sync and re-run `_sync_mfl_owned_picks` instead (no network — reads `leagues.platform_future_picks`). This also **self-heals** previously clobbered leagues on their next session init; no manual data repair needed. Tests: `backend/tests/test_owned_picks.py::test_numeric_mfl_id_detected_as_platform_league`, `::test_mfl_renormalization_restores_clobbered_picks`.
- **Diagnosis pattern for "X missing from league summary":** check `draft_picks` rows for the ACTIVE league id first (`SELECT league_id, COUNT(*) FROM draft_picks GROUP BY league_id`) — the League Summary client renders picks only when the payload carries non-zero `teams[].picks`, and it degrades silently (no pill, no bar segment, no Draft capital section) when the league has no pick rows. The client had no bug here.
- **Watch item (updated 2026-10-27):** every Sleeper-only session-init daemon step now checks `is_linked_platform_league`, so a numeric MFL/ESPN/Fleaflicker id makes no Sleeper call. The scoring auto-detect meta fetch (`_fetch_sleeper_league_meta`) checks it itself, and the lineup-slot fetch (`_sleeper_lineup_slots`) reaches Sleeper only through that meta fetch. The last gap was trade capture: its `market.trade_capture` block gated on `isdigit()` alone, so a numeric MFL/ESPN id cost up to 18 Sleeper `transactions` reads per init; it now also checks `_platform_linked`. When adding a daemon step that calls Sleeper, give it the same guard: a step that gains a replace-style write without it would clobber a linked league's data, as in #200.

## Sleeper-flake still wiped draft picks after the #200 fix (#220, 2026-08-01)

Operator re-report post-#200: "Picks still not present on the bar chart" (League Rankings, v1.11.0). Honest re-root-cause: the #200 guard, the MFL self-heal, the `/api/league/power-rankings` picks group and the client bar segment were all verified working (the chart/pill/legend/drill-in render paths are live in 1.11.0; the picks group reproduced correctly against the operator's real Lakeview data; prod's 08:22Z init synced 192 Lakeview picks). What remained was the #200 runbook watch item made real **on the genuine-Sleeper path**: the daemon fed `sync_draft_picks` whatever the Sleeper reads returned — a flaked rosters read (`_fetch_league_rosters` → `None or []`) produced an EMPTY grid that the REPLACE-sync wrote over the league's picks, and a flaked meta read silently shrank the grid to 3 rounds / default season. One bad read on app open ⇒ no draft capital anywhere (chart, suggestions, calculator) until the next successful init — an intermittent, self-re-arming wipe.

- **Fix (2026-08-01):** the daemon step is extracted to `server._sync_sleeper_owned_picks`, which **skips the sync (keeps the prior snapshot)** whenever the rosters or league-meta read is unavailable, and `database.sync_draft_picks` no-ops on empty `roster_ids` (defense in depth for every caller). A skip logs `owned-pick sync skipped … (keeping prior snapshot)` and the next init retries. Tests: `backend/tests/test_owned_picks.py::test_sync_empty_roster_ids_keeps_prior_snapshot`, `::test_daemon_step_skips_when_sleeper_rosters_unavailable`, `::test_daemon_step_skips_when_league_meta_unavailable`.
- **Operational rule:** any daemon whose write is replace-style must treat "fetch came back empty" as SKIP, never as "the league truly has nothing" — the #200/#220 clobber class is exactly that conflation.

## Sleeper 429 / circuit open (S0, 2026-10-20)

Since S0, every server-side Sleeper **read** goes through one per-process circuit (`backend/sleeper_http.py`; rule
in `docs/integrations/sleeper.md` §4.1). A Sleeper `429` opens it for at least the `Retry-After` (else 2 s, doubling
per consecutive 429, with jitter; soft cap 600 s, hard ceiling 3,600 s).

- **Symptom:** Render logs show `sleeper 429: circuit open <s> league=<id> status=429 strikes=<n>`, then
  `sleeper circuit open: read skipped …` lines. While it's open:
  - `/api/session/init` for Sleeper leagues returns `503 league_data_unavailable`. The app keeps its token and any
    live server session, so taps keep working from stored state.
  - Sleeper sends are blocked with "couldn't confirm rosters" (the live roster check can't run), and the daemon's
    trade-block, pick and transaction syncs skip.
  - `league_roster_state` rows go `stale` with `last_error_code = 'rate_limited'`. That's a read,
    not a fix: no prod writes are needed.
- **What clears it:** time. The window ends on its own, and the next successful read resets the strike count.
  There's no manual reset in prod; a deploy or restart also clears it (it's in-process state). Don't restart to
  "fix" a 429: a fresh process that resumes full fan-out against a throttled IP just trips it again, with a
  shorter window.
- **Data safety:** while it's open, the owned-pick sync keeps the prior `draft_picks` snapshot, and the draft-status
  refresh keeps the cached verdict (both would otherwise act on reads that never happened; the #220 clobber
  class). No repair is needed afterwards.
- **If it recurs:** the per-init budget is ≤ 8 Sleeper calls (`test_session_init_sleeper_calls.py`). Check
  `api_events` for `service = 'sleeper'` with `status = 429` by endpoint class to find the hot path (read-only,
  through analytics-lead). A sustained ceiling (3,600 s windows) means Sleeper is throttling the IP, not one
  request: escalate to platforms-eng. Cloudflare 1010 is a separate failure (`blocked`, a 403); it doesn't open
  the circuit.

## Outlook result cache (2026-10-27)

`GET /api/league/outlook` keeps each computed sim result in process memory (`backend/outlook_result_cache.py`,
[scope](plans/outlook-result-cache/scope.md)). The response contract is unchanged.

- **It resets on every deploy or restart.** Nothing is persisted, and there's nothing to flush by hand. The key
  hashes every input the engine reads, so a roster, record, schedule, value-board or `model_config` change is a new
  entry, and old entries age out (6 h TTL, 256 entries).
- **Cold sims are expected.** The first League tab open per league after a restart, and the first after any input
  change (a week scores, a trade or waiver, a value refresh), runs the full sim: 0.3–3.5 s on an M1, likely more on
  Render. It holds the GIL against the other 3 request threads while it runs. Other opens of the same league during
  that run wait for it instead of starting their own.
- **Hits vs misses:** every lookup writes a debug line from logger `backend.outlook_result_cache`, e.g.
  `outlook result cache hit {'hits': 12, 'misses': 3, 'coalesced': 1, 'errors': 0}` (counts since process start).
  The lines reach stdout and the Render logs because `server.py` sets the root logger to DEBUG. They are not in
  `/api/debug/log`, whose ring buffer holds only the `trade_finder` logger, and never in an API response.
- **A result that looks stale** can't come from the cache unless an input the engine reads is missing from the key
  (the list is in the module docstring). Check that before restarting to clear it.

## Player-cache refresh (rookie-draft M0, 2026-08-06)

Until M0 the player pipeline had **no refresh path at all**: the only bulk fetch from `/v1/players/nfl` happened on a disk-cache MISS, the "24 h sync gate" re-synced the `players` table from that same stale file, and `_ensure_universal_pools` froze the ranking pool per-process. A new rookie class could therefore only appear via a redeploy — prod was fresh only by accident, on Render cold boots, and the dev cache was five months stale (dated Apr 11, pre-NFL-draft: 157 teamless "rookies", 2 of them with a team).

- **Trigger:** `POST /api/cron/players-refresh` (X-Cron-Secret, once daily). Render "cron" is an HTTP POST into the single-worker web service, so the handler **must not** fetch inline — it starts a daemon thread and returns **202 immediately**, always, including when nothing started. `?force=1` ignores the 20 h TTL. `POST /api/cron/daily-tick` carries an idempotent fallback guard (deployed envs only) so a missed dedicated run self-heals; provision the dedicated cron **by hand in the Render dashboard**, never via `render.yaml` — a new blueprint cron breaks blueprint sync (see the `value-snapshot` note above).
- **What the daemon does, in this order** (the order is load-bearing): fetch → **atomic** cache write (temp file in the SAME directory + `os.replace`; a `/tmp` staging file would silently degrade to a copy) → `_sleeper_cache` global → `sync_players` **directly**, past the 24 h gate → clear the DP value maps → rebuild the universal pools **build-new-then-rebind, never clear-in-place** → bump the pool generation. A cleared pool would hand a concurrent `session_init` an empty board; `_player_sync_lock` serialises writers but does not guard pool readers.
- **The generation is membership-only.** A bump makes the NEXT `session_init` rebuild that user's ranking services once; every pid present both before and after **carries its prior seed Elo forward** (rule G-SEED), so re-seeding stays on the user-change cadence and nothing moves mid-session. Expect exactly one extra rebuild per active session per refresh.
- **Everything fails soft.** A dead upstream, a DynastyProcess outage, or a build that yields no players leaves the previous cache, `players` table, pools **and generation** completely intact — the next tick retries. Last-run state is in `server._last_refresh_status` (`{at, ok, error, players, generation}`).
- **Kill switch:** `FTF_PLAYERS_REFRESH=0` (env, no deploy). M0 is deliberately not flag-gated — it has no user-visible surface — so this is the only lever. Set it if a bad Sleeper payload ever reshapes the pool.
- **Verifying it fired:** the log carries `players-refresh: DONE <n> players, generation=<g>`, and `players cache: <path> is <d> days old` on the next boot read. A refresh that runs but rebuilds nothing logs `no pool rebuilt — keeping the previous pools and generation entirely`.
- **Watch the latency claim, not just the logs.** The refresh holds `_pool_build_lock` for the whole DP re-fetch. That is deliberate — it is the single-flight guard that stops the daemon and a request worker each fanning out their own DynastyProcess fetch — and request threads never touch that lock while a pool is already built. `backend/tests/test_players_refresh.py::test_request_path_is_not_blocked_while_a_refresh_runs` is the pin: if anyone puts a lock on `pool_generation()` or on the `_ensure_universal_pools` fast path, that test is what catches it.

**Rookie class-load monitor.** `daily-tick` runs one indexed `COUNT` for `rookie_year == <next season>` and logs `CLASS-LOAD <year> rookie class has appeared` once per process the first time it is non-empty. Sleeper's dump carries **no** rows for a class until ~late April, so Feb–Apr is a structurally empty window the Draft Room has to design around; this log line is the only signal that the window closed. It uses the EXACT `rookie_year` test on purpose — the `years_exp == 0 AND team` proxy in THE rookie predicate is season-independent and would fire on day one.

**Measuring the class.** `python3 -m backend.scripts.measure_rookie_pool --refresh` runs a synchronous refresh, then writes `docs/plans/rookie-draft/measurement.md` with valued-rookie counts per scoring format × position plus the plan's abort criterion (any format under 15 valued rookies ⇒ rookie scope ships for Pick Anchors + Tiers only). Re-run it before any rookie UI wave — the numbers move as DynastyProcess picks up more of the class.

## Rookie-scope board restore (rookie-draft M2, 2026-08-06)

`users.tier_overrides` is a wholesale-overwritten JSON blob with **no history** — a prior filtering bug permanently destroyed a user's board, and `server.py` still carries the comment saying so. Rookie scope (`ranks.rookie_subset`) is the first feature that writes a **partial** board, so a one-time snapshot plus this procedure is a **precondition for flipping that flag**.

- **What is stored:** a sibling key `__pre_rookie_scope__` inside the same `tier_overrides` column — `{v:1, taken_at, reason:"pre_scope_v1", formats:{"1qb_ppr":{pid:elo}, "sf_tep":{…}}}`. No new table, no migration. `database.take_tier_override_snapshot(user_id)` writes it from `POST /api/tiers/save` **before any mutation**, only when `scope == "rookie"`. It is idempotent on purpose: the FIRST scoped save captures the pre-scope state and later saves never overwrite it with an already-damaged board.
- **What keeps it alive:** `database._parse_extra_keys`. `_parse_per_format_json` narrows to `SCORING_FORMATS`, so every writer that round-trips this column must merge non-format keys back (`{**extras, **all_overrides}`) or the very next save of either format silently deletes the snapshot. That merge is pinned by `backend/tests/test_rookie_scope.py::test_m2_01_sibling_key_survives_alternating_format_saves` — **if it ever goes red the restore path is gone and the flag must go back off.**

**Procedure:**

1. Confirm the damage window from the user's `via:'rookie_*'` rows in `user_events` (`rookie_tiers` / `rookie_quickset` / `rookie_anchors` — the forensic tags scoped saves carry).
2. Verify the snapshot predates that window:
   `python3 -c "from backend.database import load_tier_override_snapshot as l; print(l('<user_id>'))"`
3. Restore (both formats; pass a format string to restore just one):
   `python3 -c "from backend.database import restore_tier_overrides_from_snapshot as r; print(r('<user_id>'))"` → per-format counts. **Repeatable** — the restore does not consume the snapshot.
4. Have the user re-init their session (`POST /api/session/init`). In-memory `_elo_overrides` are only re-read at session init, so until they do, their live session still shows the damaged board.

**Known void:** `reset_user_rankings` (the "reset my rankings" action) sets `tier_overrides = NULL`, dropping the snapshot along with the board. That is correct — the user asked for a clean slate — but the restore path does **not** survive a self-service reset. There is no recovery after that point.

**Known, accepted cosmetic effect (RB-7):** because a merged-band save positions incumbents without rewriting them, a partial save can read as slightly out of order against stale neighbours until the next full-band save of that position. That is inherent to any partial save, not a bug to chase.

## Draft Room polling budget (rookie-draft M4, 2026-08-06)

The Draft Room is the first surface in the app that fetches on a timer. `refetchInterval` had **zero** occurrences in `mobile/` before it, and the app-wide default is `refetchOnWindowFocus: false`, so there is no established pattern to lean on — the budget below is the whole contract.

**Client → our server.** `DraftRoomScreen`'s query polls `GET /api/draft/board` every **15 s**, and only when ALL of: flag `draft.live_poll` is on · the screen is focused (`useIsFocused`) · the app is foregrounded (`useAppActive`, AppState `'active'`) · the board's own `state == "live"`. Anything else evaluates `refetchInterval` to `false`, which stops the timer rather than slowing it. `refetchIntervalInBackground: false` is set explicitly even though it is already the default.

- **The pass threshold for blurred or backgrounded is literally ZERO requests** — not "fewer", not "one straggler". Verify by instrumentation (a request counter or a proxy log), never by reading the code: the failure mode here is a timer that keeps firing invisibly and bills every user's battery.
- The manual **Refresh** control is present with the flag on or off. The room is fully usable dark; polling is an upgrade, not a dependency.

**Our server → the platform.** Independent of the client. `draft_board_service` keeps one shared entry per `(platform, league, draft)` with TTLs 20 s live / 5 min upcoming / 24 h complete, per-key single-flight (N simultaneous viewers of one draft ⇒ **one** upstream read), a rolling-60 s cap of **3** upstream cycles per draft, and a 3-failure / 120 s circuit breaker. Within a cycle it reads the 1.2 KB draft-detail object and fetches the 20 KB pick list **only when `last_picked` moves** — a direct `/picks` poll reads a complete draft's ~24 h CDN cache while believing it is live.

**If the fan-in guarantee has to be restated:** the ≤3 req/min/draft ceiling is **per process**. The Render upgrade (plan O8) that makes live polling viable also allows multiple workers — at that point the real ceiling is `3 × worker_count` per draft, and the number in the plan needs restating rather than re-deriving.

**Kill order, cheapest first:** flip `draft.live_poll` off (polling stops, manual Refresh survives, the room stays up) → flip `draft.room` off (the route 404s, the League tile reverts to the rookie-board sheet, nothing else in the app changes).

## Pick-assignment recovery (draft-extensions W3 M-A, 2026-08-08)

**Flag:** `picks.assign` (ships OFF). **Store:** `draft_picks` rows with `source='user'`. **Audit trail:** the `pick_assignment_changed` rows in `user_events` — there is no separate audit table, deliberately.

**Bug fixed 2026-08-08: "draft picks can't be created" (caller's own team missing).** `PickAssignmentScreen`'s setup step has no slots to read team names from before a board is first seeded, so it fell back to `GET /api/league/members` — the "Leaguemates" roster endpoint — for its round-1 id→name mapping. That endpoint deliberately **excludes the caller** (`_league_members_cached(..., exclude_user_id=g_user_id)` in `backend/server.py`'s `league_members_route`), because it powers a list that's supposed to be about everyone else. Reused as-is for pick assignment, the drag-order list the setup screen built was always missing the requesting user's own team, so the `order` it posted to `POST /api/league/pick-assignments/order` could never match the server's full membership set (`_assignment_members`, which correctly includes every team) and the seeder's `sorted(order) != sorted(member_ids)` check 400'd `bad_order` on every attempt — no board could ever be created for the affected user. **Fix:** `/api/league/members` gained an opt-in `include_self=1` query param (default behavior unchanged for every other caller); `mobile/src/api/league.ts`'s `getLeagueMembers()` takes an `{ includeSelf }` option, and `PickAssignmentScreen`'s setup-step query now passes `includeSelf: true`. Regression tests: `backend/tests/test_pick_assignment.py::test_league_members_excludes_caller_by_default`, `::test_league_members_include_self_returns_full_roster`, `::test_order_built_from_caller_excluded_roster_is_rejected`, `::test_order_built_from_include_self_roster_succeeds`.

**Kill switch.** Flip `picks.assign` off. The three routes 404, the ESPN Draft Room reverts to the byte-identical `platform_unsupported` payload, and **no data is lost** — the rows stay, and every existing read site was already taking `load_draft_picks`' platform-only default. There is nothing to roll back in the schema: all four columns are additive and nullable and nothing was backfilled.

**A league's grid looks wrong / a slot was mis-assigned.** Every write emits `pick_assignment_changed` with `{pick_id, season, round, original_team, old_owner, new_owner, actor}`, so the full history of a slot is one query:

```sql
SELECT occurred_at, user_id, props
FROM user_events
WHERE event_type = 'pick_assignment_changed'
  AND league_id = :league_id
ORDER BY occurred_at;          -- covered by ix_user_events_type_occurred
```

To rebuild a league's grid from scratch, replay those rows in `occurred_at` order over a fresh pristine seed (`POST /api/league/pick-assignments/order` with `reseed: true`, then one `PUT` per slot). Nothing else is needed — the audit trail is complete by construction, which is why the event is server-fired and must never be added to `ALLOWED_CLIENT_EVENTS`.

**A slot shows `contested: true`.** Two different members assigned it to two different owners. It is excluded from every priced payload until someone corrects it; correcting it (one more `PUT` agreeing with one of the two) does **not** clear the flag on its own, because the derivation reads the whole history. If the disagreement was resolved and the flag should clear, delete the losing `pick_assignment_changed` rows for that `pick_id` and call `database.invalidate_pick_assignment_cache(league_id)` — the memo is per-league with a 60 s TTL backstop, invalidated on every write.

**A slot shows `orphaned: true`.** The owner id is no longer a `league_members` row — usually a SWID rotation on an ESPN re-import, occasionally a manager who left. The slot is excluded from pricing and surfaced as a re-assign row; fix it with a `PUT` naming a current member. **Never** delete the row: a dropped slot is value that vanishes with no explanation, and no platform will ever contradict the grid.

**`PUT` returns 409 `stale_assignment`.** Working as designed — somebody else edited that slot since the client read it. The 409 body carries the whole current row, so the client re-reads nothing; retry with the `assigned_at` from `current`.

**Monitoring triggers (not ship gates).** Per plan §6.8: <50% of started grids reaching 100% within 72 h ⇒ do not open M-C; >5% of slots contested within 7 days ⇒ stop widening. Both are measured off `pick_assignment_changed` and the `progress` block.

## Pick-recording queue integrity (draft-extensions W3 M-D, 2026-08-08)

**Flag:** `draft.manual_picks` (ships OFF). **Store:** the new `recorded_picks` table ([data-dictionary](data-dictionary.md#recorded_picks)) — never `draft_picks`, never `leagues.draft_status*`. **Idempotency key:** `(league_id, season, overall)`, not `event_id` — two devices recording the same physical pick will not share a uuid, so the server key has to be the slot, not the client's queue entry.

**Zero-tolerance bar (plan §6.8).** Any duplicate or lost pick after an offline session reconnects is an idempotency bug, not a UX metric, and it takes recording off the allowlist — this is the one release gate in the wave that is not a monitoring threshold. `backend/tests/test_recorded_picks.py`'s replay tests assert a full batch survives being replayed **twice** with zero duplicate rows and a byte-identical board.

**Kill switch.** Flip `draft.manual_picks` off. Both routes 404, and `GET /api/draft/board`'s ESPN branch stops reading `recorded_picks` entirely — the flag gates the read, not only the writes, so a row already recorded is never lost and never leaks into a flag-off board; it simply stops rendering until the flag flips back on. Nothing to roll back in the schema: `recorded_picks` is a brand-new additive table.

**A pick was recorded for the wrong player.** Re-record the same `overall` with the correct `player_id` — `record_draft_picks` UPDATEs the row in place (a correction), never a second row.

**A pick needs to be undone.** `POST /api/league/recorded-picks/void` sets `voided_at`; it is **never a DELETE**. Re-recording the same `(league_id, season, overall)` later reverses the undo (`voided_at` resets to `NULL`) — there is no separate "revive" endpoint.

**A recorder tapped the wrong slot (off-by-one).** Recovery is **manual-cursor-only, no auto-shift** (the plan's binding decision, not a placeholder): tap the correct slot directly and record there. There is no "insert a skipped pick and shift everything after" mode — `overall` is the offline queue's idempotency key, and a shift operation would rewrite many rows' `overall` values, which is exactly the kind of write the idempotency contract cannot tolerate mid-replay.

**The client queue dropped something (`MAX_QUEUE` overflow).** `mobile/src/api/recordedPicks.ts` mirrors `mobile/src/api/events.ts`'s `MAX_QUEUE = 500` FIFO-trim contract (extracted shared primitives live in `mobile/src/api/_queue.ts`). A 192-slot draft cannot legitimately overflow it — a trim event is a client bug, not normal operation, and blocks the release per the zero-tolerance bar above.

**A recorded pick's team looks wrong even though the grid is right.** `recorded_picks.picking_team_id` is a **snapshot** taken at recording time, not a live join against the assignment grid (RC-7, plan §5.1) — the grid is truth for *ownership*, the recording is truth for *what happened*, and the two are deliberately not reconciled. If the grid was corrected after the pick was recorded, re-record the same `overall` (any `picking_team_id`, same or different `player_id`) to refresh the snapshot.

## Guided tour v2 — kill switches and flag preconditions (2026-08-15)

- **Kill the v2 layer only:** `onboarding.guide_v2 → false` (hot-reload via `POST /api/feature-flags/reload`, cron-secret gated). Restores the v1 tour graph: v1 beats (incl. `s6.1` toast + `s2.3`), no eligibility layer, no new beats. Copy trims persist (they ship in the binary, unconditionally).
- **Kill the whole tour:** `onboarding.guided_avatar → false`. **Reality check (PRD FR-E11):** the documented "falls back to the passive layer" claim is FALSE while `onboarding.guided_layer` is `false` — turning the avatar off today falls back to NOTHING. If a passive fallback is wanted, flip `onboarding.guided_layer → true` in the same change.
- **Guide flag preconditions** (beats fail closed when their owning feature flag is off — pulling one of these mid-season silently suppresses the beat, by design): `trade.outlook_direction` + `trades.edit_full_sheet` + `trades.finder_hub` → N2 · `deck.replenishment` + `trade.finder_targeting` + `trades.finder_hub` → N4 · `ranks.import` → N8 · `league.pos_candidates` (+ `league.player_trade_handoff` for the pin clause) → N5 · `trade.send_in_sleeper` → the send-teaching beats (N6.2/N3, Phase 2).

## Organic trade backfill (2026-08-16)

Two operator-run scripts (flag-independent — `market.trade_capture` only gates the
background daemon) populate the organic executed-trade corpus and its suggestion links.
Both are idempotent by construction (insert-only through the existing
`record_sleeper_trades` / `save_suggestion_trade_links` helpers), so re-running is
always safe; both take `--dry-run` and `--league <id>`.

```bash
# against prod (reads DATABASE_URL_PROD from secrets.local.env; quotes stripped):
export DATABASE_URL="$(grep '^DATABASE_URL_PROD=' secrets.local.env | cut -d= -f2- | sed "s/^['\"]//; s/['\"]$//")"
python3 scripts/backfill_sleeper_trades.py --dry-run     # inspect counts first
python3 scripts/backfill_sleeper_trades.py               # sweep every synced league + 3 prior seasons
python3 scripts/backfill_suggestion_links.py --dry-run
python3 scripts/backfill_suggestion_links.py             # retro-link pre-telemetry trades (exact-hash only)
unset DATABASE_URL                                       # don't leave the shell pointed at prod
```

**When to re-run:** `backfill_sleeper_trades.py` after new leagues are synced, at season
rollover (new `previous_league_id` hops appear), or if the capture daemon was dark for a
while — deeper history needs `--max-prior-seasons N`. `backfill_suggestion_links.py`
rarely — only if captured trades predating the telemetry era (first `assets_json`
impression, 2026-08-16) somehow lack link rows; telemetry-era trades are deliberately left
to the live matcher. First corpus report:
`docs/business/analytics/2026-08-16-organic-trade-corpus.md`; scope addendum:
`docs/plans/matchmaking-engine/backfill-scope.md`.
## Linked ESPN/MFL league missing for a user, or showing someone else's team (2026-11-11)

**Cause (before 2026-11-11):** "my team" in a linked ESPN / MFL / Fleaflicker league
was a league-level column, so a league-mate's link took the league away from the
first linker (unlisted, re-synced onto the other team, sends from the other team,
`wrong_account` on a cookie re-sync). Fixed by per-user bindings
(`platform_league_bindings`, [design](plans/platform-league-binding/design.md)).

**Count the damage:** the read-only aggregate query in
[design.md §7](plans/platform-league-binding/design.md#7-counting-the-damage-read-only-postgres)
(run through `backend/tools/prod_analytics.py`, which forces a read-only session).
After deploy, the boot log prints `[backfill] platform_league_bindings: {considered,
bound, has_binding, no_team, not_exactly_one_member, swid_conflict}`;
`not_exactly_one_member` + `swid_conflict` are leagues where someone may need to re-link.

**Repairing one user:** the user re-links the league from the league picker and picks
their team (ESPN sign-in re-proves the team for a cookie league). That writes their own
binding and nothing else. There is no data fix to run: a first linker whose binding was
overwritten before the fix left no record of their choice, and the backfill does not
guess. A cookie-league user who got "wrong ESPN account" on a re-sync after a
league-mate linked also signs in to ESPN again (their `verified_at` was nulled).

**Never** write `platform_league_bindings` by hand from `leagues.espn_my_team_id` /
`platform_my_team`: those hold whichever league-mate linked last.

## ESPN identity binding — one-time cohort re-sign-in (#321, 2026-08-16)

The identity-binding release (feedback #321) verifies WHOSE ESPN account a
captured cookie pair belongs to, not just that it works. Two support-visible
effects:

**1. Every ESPN-connected user is signed out of ESPN exactly once.** The
deploy runs a one-time migration (`_evict_prerelease_espn_verified_stamps`,
`backend/database.py`) that nulls every `espn_credentials.verified_at` stamp
minted before the release cutoff — **any vintage, including sign-ins that
were done correctly after the 2026-08-12 fixes** — because no pre-release
stamp proves *identity* (the pre-release oracles accepted any valid ESPN
session). Expected, deliberate, and resolved by one re-sign-in through
Settings / the send flow, which now verifies identity before storing. The
encrypted pair is kept (row not deleted); status simply reads *not
connected* until re-proven. The migration is idempotent (date-bounded +
NULL-fails-`<`), so re-deploys never re-sign anyone out.

**2. A new rejection users may ask about: "it says my account doesn't own
this team."** The wrong-account 403 copy is: *"That ESPN account can't open
your linked league, so nothing was saved. Sign in with the ESPN account
that owns your team."* It means the ESPN sign-in WORKED but belongs to a
different human than the linked league's bound team (the #321 bleed shape:
someone else signed in to ESPN on that device), or the user picked the
wrong team at import. Fix: sign in with the owning ESPN account — or
re-link the league and pick the right team. Wire code is still
`espn_bad_credentials`; the additive `reason: "wrong_account"` field is
what drives the dedicated mobile copy. Diagnosis from logs: grep
`identity mismatch` (store / team-binding / re-sync variants all log it).

## Trade-policy telemetry health (personal-market policy, 2026-09-04)

**Symptom:** a readout built on `deck_impressions.valuation_json` looks wrong, or coverage is below the 99% instrumentation bar.

`backend/trade_policy.HEALTH` is a process-local counter dict, reset on every deploy. Check it **before** trusting any analysis built on the snapshot:

| Counter | Means |
|---|---|
| `serialize_failures` | A snapshot could not be JSON-encoded. The column is left NULL and the job continues. |
| `snapshot_failures` | The evaluator raised while building a snapshot (deck, match or proposal). |
| `asset_mismatches` | A snapshot's asset ids/directions did not match the row's `assets_json`, so the column was deliberately left NULL. **This one is the serious signal** — it means a snapshot was built from a different package than the one served, which is worse than no snapshot. |
| `shadow_write_failures` | A `trade_policy_shadow` batch insert failed. The treatment's rejections for that job are lost from the denominator. |
| `proposal_write_failures` | A `trade_proposals` write failed after a **confirmed** provider send. The trade went out; the record did not. |

**Everything here is best-effort by design** — telemetry may never fail a trade job, so all five paths swallow and count. That is exactly why the counters have to be read rather than assumed: a silent zero in `trade_policy_shadow` is indistinguishable from "the policy rejected nothing", which is the precise misreading those rows exist to prevent.

**Guardrail tests:** `backend/tests/test_trade_policy_wiring.py::test_telemetry_failure_never_fails_the_job` (a raising snapshot builder still yields a completed job and a served deck) and `::test_a_failed_proposal_snapshot_still_records_the_send`.

**If coverage is low:** confirm `trade.valuation_telemetry` is actually on (`GET /api/feature-flags`), then that `_migrate_db()` ran on the instance — every reader uses `getattr(row, col, None)` so an instance one deploy behind the columns degrades silently rather than 500ing, which is safe but invisible.

### Roster gate rollout (built dark, 2026-09-04)

Begin with roster shadow on a staging/limited test cohort. Review status coverage, final-package rejection reasons and offline outcomes. Do not enable enforcement across estimated non-Sleeper lineups, unsupported slots or stale/missing availability: they intentionally yield short/empty decks. Roll back with `trade.roster_protection=false`; keep shadow only if its latency/telemetry is healthy. New deck requests invalidate cached results on safety-switch changes. Production activation, CI on the pushed SHA and the manual checklist in `docs/plans/post-trade-roster-evaluation/` remain release gates.

## Security hardening rollout and historical session tokens

The security-data-hardening change prevents new bearer tokens entering analytics. It does not erase historical copies or invalidate in-memory sessions by itself. No production remediation was performed during implementation.

1. Validate verified mobile sign-in, new Sleeper source proof/merge, co-owner league activation, ESPN/MFL imported league activation, account deletion and relaunch in TestFlight. Ship the matching browser extension and web recovery code together: browser Sleeper verification requires an installed extension and a signed-in Sleeper tab. ESPN/MFL browser entry directs users to the mobile app.
2. Stop every application worker/writer for maintenance. Use an explicitly selected database through an operator-provided maintenance environment variable; the script never loads secrets.local.env or a default production URL.
3. Preview `python3 scripts/remediate_analytics_tokens.py --database-url-env REMEDIATION_DB_URL`. Default mode is read-only; review event-row and exact affected-session counts. For an offline SQLite copy use `--database /absolute/offline.db`.
4. When authorized, repeat the same command with `--apply`. This scrubs identified legacy token values and deletes only matching durable session hashes in one transaction. Restart all workers after applying to clear in-memory tokens. Do not imply a completed database scrub has revoked running worker sessions.
5. Restrict/expire old database backups, exports and logs that may retain token values. After restoring an old backup, reapply revocation/cleanup before serving traffic. The validation harness executes cleanup, rollback, targeted revocation and concurrent writes against an isolated PostgreSQL database. Validate production maintenance access and take the service offline before applying to real data.

Analytics session IDs now use a domain-separated `analytics_v1:` SHA-256 representation (77 characters), distinct from authentication token hashes. Historical/raw and new/hashed identifiers do not correlate across the rollout boundary. The cleanup script prints counts only, never session tokens or database connection URLs.

Deletion now covers credentials, account aliases, durable sessions, linked anonymous events and newer private tables. Export version 2 covers the expanded private scope and excludes credential material. Submitted feedback notes are removed; public league records, global aggregates, published ranking snapshots and other managers’ records can remain. `user_data_lifecycle` drains active account work and rejects queued stale work in the deployed single-worker process. Deletion times out without deleting if work cannot drain in 10 seconds; retry after the operation finishes. Do not increase the worker count or introduce external direct writers without distributed fencing (ADR-017). Historical poisoned imported membership rows are not repaired by server-authoritative session initialization and need an operator-reviewed resync.

## Trade share links: enumeration fix (build O8, 2026-10-20)

**The hole.** `/s/trade/<x>` and `/og/trade/<x>.png` took the sequential `trade_matches.id` with no auth, and `og_image.render_trade_card` loaded the row directly. Anyone could walk the ids and read every mutual match's give/get and fairness verdict, across leagues.

**The fix.** Both routes now resolve only through `trade_share_tokens` (`docs/data-dictionary.md`): a 128-bit `token_urlsafe(16)` minted by `POST /api/share/trade` for a party to the match (30 new mints/user/hour, a re-share never counts; `growth.share_landing`-gated). A numeric id never resolves. Every miss (numeric id, unknown, revoked or malformed token, orphaned match) gets one generic "This trade link has expired." page (noindex) and PNG, status 200, identical bytes, so a miss can't be told from an expired link. There is no per-IP GET limiter by design: guessing in a 2^128 space is infeasible, and a left-most `X-Forwarded-For` hop is client-spoofable.

**Old links.** Every `/s/trade/<number>` link already shared, and every link an older TestFlight build still produces, now shows the expired page. That is intended (keeping them working would keep the hole open). The minimum-version gate (launch item 19) moves users onto a build that mints tokens. Nothing to migrate.

**Symptoms.** A user says a fresh share shows "expired": check that the link is `/s/trade/<22 chars>` (an older binary still shares numeric links), then that the row exists and `revoked_at` is NULL. The mobile client falls back to a `/s/p/<id>` package link when the mint fails or takes over 2 s, so a share can still carry a working landing while this route is broken. Never log or paste a token: it is a bearer secret.

**Logging.** The app never logs a token (the lookup and mint DB-error lines record only the exception type, because a DB error's text carries its bound parameters); the host's request log records request paths, so Render's access log holds every `/s/trade/<token>` and `/og/trade/<token>.png` request with its live token. Treat that log as holding working links.

**Revoking a link.** Nothing in v1 writes `revoked_at`. To kill one share (for example, a user asks for a posted link to stop working), set it on that row:

```sql
UPDATE trade_share_tokens SET revoked_at = '<ISO UTC now>' WHERE token = '<token>';
-- or every link to one match:
UPDATE trade_share_tokens SET revoked_at = '<ISO UTC now>' WHERE match_id = <id> AND revoked_at IS NULL;
```

The link shows the expired page on the next request (responses carry `Cache-Control: public, max-age=300`, so a cached copy can outlive it by up to 5 minutes). A re-share by the same user then mints a new token. **This is a production write: release-lead runs it, on the operator's go, never a build session.** Deleting the sharer's account also deletes their tokens.

## Database storage incident and compaction (2026-09-15)

The database was suspended at 98.3% of its 1 GB disk. The incident recovery
expanded only storage to 5 GB and resumed it; compute stayed Basic 256 MB,
autoscaling stayed off. Disk expansion is permanent. Recovery backup and PITR
were verified before maintenance. See [scope/evidence](plans/db-storage-reduction/scope.md).

New writes normalize the four large debug feature roots into
`deck_diagnostic_snapshots`; they do not cap generated cards, sample impressions,
change ranking, or remove valuations/outcomes. Inspect full diagnostics with
`database.load_deck_diagnostics(impression_id, user_id)`; it fetches only nodes
reachable from that owner's card. Missing/expired detail is explicitly marked.
Account exports include the scoped nodes for offline reconstruction.

Maintenance procedure:

1. Confirm Render database identity, available status, actual capacity/free disk,
   and recovery point. A full disk may require the minimal storage increase first.
2. Take a private `pg_dump --format=custom --no-owner` backup using environment
   credentials (never URLs in shell arguments), verify `pg_restore --list`, hash
   it, and rehearse conversion against a private local restore. Backups contain
   private user data: keep directories 0700/files 0600, outside version control.
3. Deploy the new writer after CI. Configure `DATABASE_URL` securely in the
   maintenance process; never call app init, seed scripts or tests on production.
4. `python3 scripts/compact_deck_diagnostics.py --max-batches 1` is a read-only
   dry run. Applying requires `--apply --backup-path <private-backup>
   --backup-sha256 <verified-hash>`. Start with one batch, verify, then use up to
   `--max-batches 2000`. Batches contain at most 100 rows. Resume using both
   `--after-job` and `--after` from the last successful progress record. It creates
   only the snapshot table if absent; no whole-app migration runs.
5. Each batch locks selected rows, verifies exact JSON reconstruction, writes
   snapshots and changes only features_json in one transaction. Optimistic
   content checks guard the update too. Reruns are idempotent. Errors roll back
   the batch and suppress SQL parameters/private payloads from console output.
6. Verify row counts, full valuations/core-field hashes, and reconstructed
   diagnostic samples. Measure BOTH relations and their indexes/TOAST. JSON
   byte savings are not equivalent to physical savings. Monitor new writer logs
   (`deck storage: rows=... inline_feature_bytes=...`) and cleanup failure logs.
7. Ordinary VACUUM makes obsolete versions reusable; it need not shrink disk
   files. Only after sufficient headroom, backup and verification, a separately
   controlled VACUUM FULL can reclaim the rewritten impression relation. It
   requires an exclusive lock and temporary disk space. Use a short lock_timeout,
   a bounded statement_timeout, and one table at a time; never retry indefinitely
   or run it reflexively on a full disk. Remeasure relation and Render disk bytes.

Rollback: old application readers of core fields remain compatible, but old
operator diagnostic queries require the new resolver. Before reverting storage
code, reconstruct diagnostics from retained snapshot nodes (or the verified
backup); pause expiry with FTF_DECK_DIAGNOSTIC_RETENTION_DAYS=0. Never wipe the
snapshot table as a rollback. Expiry does not delete impressions, labels,
valuations or receipts, and a paused policy cannot recover already-expired detail.

## Purge orphaned ESPN/MFL entry users (one-time, 2026-11)

**What:** the old unverified ESPN/MFL league-ID sign-in minted users keyed
`entry:espn:<SWID>`, `entry:espn:<league>.t<team>` and
`entry:mfl:<league>.f<franchise>`. Nobody can delete them (no account a person
can prove), and an ESPN one may carry a third person's identifier. Legal
(R28.12 row 2, R28.16) requires removing them through the full deletion path.
`scripts/purge_entry_users.py` does that: `accounts.delete_user_data`, one id
per call, which also anonymizes shared rows per privacy §6 (trade matches,
platform pick-grid owners, Fleeced-minted team ids on recorded picks, and
Fleeced-minted owners/actors in other users' `pick_assignment_changed` audit
events). It is never a bare row delete.

**What other members see:** a `leagues` row a purged entry user imported is
deleted, shared or not (main's behaviour). Another Fleeced member of that ESPN
or MFL league re-links it in Settings → Leagues and then owns the new row; a
Sleeper league is re-created by any member's next session start. (Keeping the
row with the importer anonymized was tried and reverted, #452: it stranded the
remaining member's linker routes and kept the importer's id in the league's
pick-assignment order.) Support line, if asked: "Re-link the league in
Settings → Leagues".

**Why it must finish first:** ESPN/MFL sign-in is coming back as a proof-based
sign-in. Its `platform_identity_in_use` check searches every user's
`espn_credentials` / `mfl_credentials`. A credential left on an entry user
would answer 409 to the real owner.

**When:** finished by 11-05, and before `landing.platform_options` goes back on
(operator ask 16).

**The prod run needs the operator's own word in the acting session.** Counts
only, everywhere: never paste an id, SWID, team or league name into a PR, log,
chat or this runbook. The script prints counts only; an unexpected error prints
only its type (exit 3) and the next move is a fresh dry run.

**Who runs what** (release-lead, 2026-10-26). A deletion has no rollback, so
**the operator runs step 5, `--execute`, themself.** release-lead may run the
read-only steps (the dry run, `--verify`), the flag flip, the Render restarts
and **takes the snapshot (step 4)** on the operator's word. Deleting a backup
destroys data permanently, the same class as `--execute`, so **the operator
deletes the snapshot, not release-lead**: release-lead records its deletion
due date in the step-8 record and reminds the operator before it. Nobody else
runs `--execute`. Pass **`--expect-db <the prod database's name>`** in every
command: the script refuses (exit 2) when the connected database's name
differs.

Point the script at prod with `DATABASE_URL` set in the acting shell from
`secrets.local.env` (`DATABASE_URL_PROD`), never typed into chat. Every mode
first prints the database identity (dialect, the host's first label, the
database name; never credentials), and it refuses a local SQLite database
unless `--allow-local` is passed (local test runs only).

**The prod count (counts only; legal R28.17).** analytics-lead ran it
read-only on 2026-10-27 at 13:04 UTC, against this script's selection at
`d1d540a4`:
- **2 entry users:**
  - 1 unverified `entry:espn` user: a normal target, and its 1
    `espn_credentials` row goes with it;
  - 1 verified, MFL-login-only `entry:mfl` user: skipped, and it holds 1
    `mfl_credentials` row.
- 0 bound to Apple or Google; 0 credential rows on ids with no users row.
- **Both are the operator's own test logins,** so no customer (and no Founder)
  is affected.

**Verified entry users keep their accounts but lose their ESPN/MFL credential
rows** (legal R28.17 A1; Product yes).
- `--delete-verified-credentials M` on the execute command deletes those rows
  and nothing else of theirs: users, accounts, sessions and entitlements all
  stay. It's part of the operator's step-5 run.
- That way one execute + verify passes both parts of R28.16's post-check:
  - **(1)** zero `entry:%` users without `verified_via`: `--verify` (g);
  - **(2)** zero `espn_credentials` / `mfl_credentials` rows on ANY `entry:%`
    user, verified or not: `--verify` (b).
- **The app then degrades readably.** The user's league still loads from the
  stored snapshot. Settings reports MFL as not connected, and a trade send
  shows "Sign in with MFL" instead of an error. This is pinned by
  `backend/tests/test_purge_mfl_reconnect.py` (server) and
  `mobile/tests/check-send-button-platform.js` (the alert).
- The SWID-bearing identity links and the MFL-login-only users stay at launch
  (R28.17 A3, A5). The step-6 restart drops any session-only copy of a cookie.

1. **Flip `landing.platform_options` OFF** (operator ask 12, release-lead's
   session), then **confirm it reads false via `GET /api/feature-flags`**.
2. **Restart the Render web service,** so live in-memory entry sessions can't
   re-create users. **Note the UTC time the restart completed: that is the
   `--cutoff`** (a full datetime with seconds and a timezone, e.g.
   `2026-10-26T14:00:00Z`). Using the restart, not the flag flip, puts any
   entry user minted in between among the targets, so the dry run doesn't stop
   for it. Entry users created before the cutoff are targets; at or after it,
   they are not.
3. **Dry run against prod:**
   `python3 scripts/purge_entry_users.py --cutoff <the step-2 time> --expect-db <prod db>`.
   - Check the printed **database identity** is prod.
   - Note the target count N. Targets are entry ids with a users row that is
     unverified (`verified_via` NULL) and created before the cutoff, plus entry
     ids with no users row at all. It also reports, and never touches,
     "skipped (verified or after cutoff)" (e.g. an MFL entry that proved an
     MFL login, `verified_via = 'mfl_login'`) and "skipped (no usable
     created_at)".
   - Note the "credential rows on verified entry users" count M; the count
     above says 1. **If "credential rows on other skipped entry users" isn't
     0, or "skipped (no usable created_at)" isn't 0, STOP and ask head-eng:**
     `--verify` would fail (b) or (g), and this procedure deletes neither.
   - **If "unverified created after cutoff" is non-zero** (decided in
     advance, so 11-05 isn't at risk): confirm the flag still reads false,
     restart once more, take that restart's completion time as the new cutoff,
     and repeat the dry run. If it's still non-zero, STOP and ask head-eng;
     the dry run prints no execute command until it's zero.
4. **Snapshot** the prod database (Render Postgres backup) and note its
   timestamp; don't run step 5 until it shows as complete. **Restoring it is a
   full restore that loses every write made after it**, every user's, not just
   the purge's: a last resort. **Delete it once step 7 passes, and in any case
   within 7 days** (privacy §5 promises deleted data leaves backups within 7
   days; a manual snapshot would otherwise outlive that). **The operator
   deletes it**; release-lead reminds them before the due date.
5. **Execute. The operator runs it, nobody else, after re-checking that the
   printed database identity is prod.** Copy the exact command the dry run
   printed under "next (the operator runs this exact command, after a DB
   snapshot)": it is pre-filled with the dry run's cutoff (UTC, microseconds
   kept), `--expect N`, `--expect-db` naming the database the dry run read
   and, when M > 0, `--delete-verified-credentials M`, e.g.
   `python3 scripts/purge_entry_users.py --cutoff 2026-10-26T14:00:00Z --execute --expect N --expect-db <prod db> --delete-verified-credentials M`.
   It refuses (exit 2, nothing deleted) if N or M no longer matches (re-run the
   dry run) or if a target's deletion would also remove a non-entry alias, such
   as a bound account (escalate to head-eng). It continues past a failing id and
   exits 1 if any failed. Keep the printed summed counts.
   - **The credential step comes after the purge's summary and fails closed.**
     - It runs only when every target was deleted cleanly.
     - It deletes exactly M rows or none.
     - Otherwise it prints `SKIPPED`, `ROLLED BACK` or `FAILED (<type>)`,
       exits 1 and changes nothing. Then dry-run again and run the command
       it prints, which will be `--expect 0` if the targets are gone.
6. **Restart the Render web service again.** The script deletes the durable
   session rows, but a live in-memory entry session survives in the running
   process until it restarts.
7. **Verify:** `… --cutoff <same> --verify --expect-db <prod db>`. **Check the
   printed database identity is prod first.** It exits 0 only if (a) no target
   id remains in any key column, (b) no `espn_credentials` / `mfl_credentials`
   row sits on any `entry:` id, skipped ones included, (c) no unverified
   entry user was created at or after the cutoff, (d) no removed entry id is
   still named in a `pick_assignment_changed` audit event (other users'
   events; a skipped, kept entry user may still appear), (e) the `users`
   table exists and isn't empty (an empty or wrong database fails), (f)
   no league's `pick_assignment_settings.order` still lists a removed entry id
   (other importers' rows included), and (g) no `entry:` user without
   `verified_via` remains. (g) and (b) are R28.16's two parts.
   - If (a) isn't clean, repeat steps 3–7, with a fresh snapshot.
   - A credential on a SKIPPED entry user has its own message. On a verified
     one, re-run the dry run and the command it prints (`--expect 0
     --delete-verified-credentials M`). On any other, a human looks (escalate
     to head-eng). Never delete one by hand.
   - If (g) fails, an unverified entry user is left that the purge skips (no
     usable `created_at`): STOP and ask head-eng.
   - If (c) fails, the flag or a restart wasn't done: investigate before
     re-running.
   - **If (e) fails, STOP: this is an empty or wrong database.** Check
     `DATABASE_URL` in the shell and the identity line against `--expect-db`.
     Never run `--execute` against it.
   - **If (d) or (f) fails, re-running won't help:** the dry run will show 0
     targets. The leftover is an entry id removed by a deletion that ran
     before these anonymizations existed, or an audit row written afterwards.
     Record the count only and escalate to head-eng; never hand-edit the rows.
     The fix is a one-off anonymization through `accounts`, needing its own
     ruling.
   - The info lines never fail the check: JSON mentions in
     `standing_offers.team_user_ids`, `leagues.opponent_data` and other event
     types' `user_events.props`, and overhaul references (the known general
     deletion gap, privacy §6 "not yet").
8. **Record counts only** (targets deleted, verified users' credential rows
   deleted, the verify lines), plus the snapshot's deletion due date (once step 7
   passes, and no later than 7 days after it was taken). **The operator
   deletes the snapshot**; release-lead records the due date here and reminds
   the operator before it. Send the purge date to head-bizops. Support uses
   it: "data from ESPN and MFL sign-ins made before <date> was deleted on that
   date".

Backups roll off within 7 days, so deleted rows can remain in a backup for up
to 7 days (privacy §5). There is no schema change, so no data-dictionary
update.

**Post-launch, owner head-eng (logged 2026-10-27, legal R28.17):**
- **A3:** re-key the SWID-bearing `entry:espn:<SWID>` users to `acct_*`, or
  delete them once no way in remains. The id can carry another person's
  member id. The prod count found 0 bound to Apple or Google.
- **A5:** delete the MFL-login-only verified `entry:mfl` users through
  `delete_user_data` once every session has ended. Saved sessions end after 90
  days unused (privacy §5). Until then, ops-support closes any request about
  such an account with D4.


## EAS build archive secret exclusions

The root `.easignore` repeats tracked `.gitignore` patterns for local credentials,
environment files, signing material, databases and QA scratch data. EAS stops
using `.gitignore` when `.easignore` exists. Keep sensitive file patterns
unanchored so nested local files are excluded too.

Before an EAS build, run `cd mobile && npm run test:easignore`; CI also runs that
guard. Its coverage check reads tracked ignore rules, not credential contents.
An exclusion change protects future uploads only. Previously exposed credentials
need their own authorized rotation; this guard neither reads nor rotates them.
See [O9 scope and evidence](plans/eas-build-secret-exclusions.md).

## Deletion scrub: other users' decks after an account deletion (legal R28.20 (ii), 2026-10-31)

`backend/deletion_scrub.py`; scope `docs/plans/trade-time-to-suggestion/scope-deletion-scrub.md`.
- **Each deletion** commits one `deletion_scrub_jobs` row, with a random token, the deleted ids and their leagues. The route then starts the DB pass off the request, and the cleanup loop retries any job past its 10-minute lease.
- **What a pass does:** the league pass, then a fallback scan of each whole store (deck rows, candidate sets) for leagues the person had left. The scan runs about 100k rows a cleanup tick and resumes from its cursor (`scan_json`). A job with a big table stays unfinished for some ticks, which is normal.
- **Second pass:** one more DB pass runs 6 h after the deletion, for decks that were in flight.
- **Daily tick:** step `deletion_scrub` redacts the value-model store, then deletes finished jobs.
- **Healthy:** `[scrub] job=<8 chars> db_done version=<n> counts={...}` after each pass, and `daily-tick step=deletion_scrub outcome=ok` daily. Log lines never carry an id.
- **The alert:** `[scrub] unfinished jobs=<n> oldest_h=<h>` at ERROR, from the tick.
  - Since stage 3 (`deletion_scrub.COMPLETE`), a job is deleted once its grace pass (6 h) and the model store are done. A job past 24 h therefore means a stuck job: a pass that keeps failing, or a model store that keeps raising. `last_error` on the row is the exception class.
  - **Past 30 days a job is escalated, never dropped** (legal R28.26 #8). The tick stamps `escalated_at` once and logs, every day, **`[scrub] escalated job=<8 chars> days=<n> stuck_at=<store>_scan|db_pass|grace_or_model_store last_error=<class>`** at ERROR. The row stays and is retried.
  - **What to do:**
    - Find the poison row in the store `stuck_at` names. Use the job's ids from its row, in the DB and never in a log or a ticket.
    - Fix or delete that one row by hand, then let the next pass finish the job.
    - **Tell head-bizops the same day:** that deletion has missed privacy §6's 30 days.
- **`[evidence] pack state reloaded after a redaction job=<deck>`** (INFO): a live writer's cached pack copy met a scrubbed pack and reloaded it before writing. Expected for a while after a deletion, and harmless.
- **A failing pass:** `[scrub] job=… db pass failed: <Class>` (the class only, since a DB error's text can quote an id). Read the row's `last_error` and `attempts`, fix the cause, and the next cleanup tick retries.
- **Pausing a runaway job:** don't delete its row. Legal R28.26 #8 keeps it until the scrub completes, because it holds the only record of what's left to redact. Pause it by holding its lease (`UPDATE deletion_scrub_jobs SET claimed_until = '9999-01-01' WHERE job_id = …`), tell head-eng, and set `claimed_until = NULL` to resume. The deletion itself is already committed. A paused job still escalates at 30 days.

### Launch disk alert (70%)

Use a Render token limited to reading metrics for the Fleeced database. Set GitHub Actions secret `FLEECED_RENDER_METRICS_READ` and repository variable `FLEECED_POSTGRES_ID`. Manually dispatch **Postgres disk alert** and check the percentage against the Render dashboard. Then set `FLEECED_DISK_ALERT_ENABLED=true` and enable failed Actions workflow notifications for the on-call account. Confirm delivery before relying on it. The hourly check fails at or above 70% and also fails if it cannot get a fresh matching pair of usage and capacity samples. It does not resize or write to the database. Disable scheduled checks by setting the enable variable to false.

## Playoff forecasts: a league's run stops, or needs re-running before its weekly slot (2026-11-11)

**Symptom:** a league's saved forecast reads stale or "update failed" and no outlook suggestion shows. `league_projection_runs.reason` on the target's last attempt says why.

| Reason | Meaning | Action |
|---|---|---|
| `player_team_changed` | Strict scoring only since D-231. In production (best-available scoring) a team-changed player is left unprojected instead. | None in production. If it appears, the scoring contract in `config/league_projections.json` has changed. |
| `missing_weekly_projections` | The weekly projection feed has no usable projection for anyone in an upcoming week (empty or not yet published). Since model v6 a team with no projected rostered player in an otherwise populated week is filled from free agents instead. | Wait for the feed; the next weekly run retries. Past scoring is never substituted. |
| `season_state_mismatch`, `unsupported_divisions_bestball_or_manual_seeding`, `unsupported_median_setting` | The league is outside what the model supports (another season; divisions, best ball or manual seeding; a `league_average_match` other than 0 or 1). League-median leagues are supported since 2026-11-11 ([scope](plans/league-projections/median-leagues-scope.md)). Runs saved before then carry the old string `unsupported_divisions_median_bestball_or_manual_seeding`; a median league that failed with it gets a forecast at its next weekly slot. | None. |
| `league_membership_changed` | The account no longer owns a team in that league. | None. |

**Incomplete estimates (model v6, 2026-11-11).** An open starting slot takes the best projected free agent, or scores zero, so it no longer marks a forecast `incomplete`. The one remaining cause is a starter who has already played without a recorded score; it clears once Sleeper records the score and the league is re-run. `coverage.fa_filled_slots` / `zero_filled_slots` count the fills. Before v6, four of six production forecasts were incomplete for a single RB slot whose only rostered RB had an empty feed row.

**What happened on 2026-11-11:** five rostered players changed NFL teams the day model v5 shipped. Sleeper's projection rows for weeks 11 to 14 still carried the old teams, and a guard from 2026-11-07 stopped every affected league's run. All six targets that had a forecast the day before produced none. Fixed by D-231.

**Re-running a baseline before its weekly slot.** `POST /api/cron/league-projections` with header `X-Cron-Secret` and body `{"retry_incomplete": true}` makes due now every target whose last attempt stopped `incomplete_projections` under the current model (and is not leased), then runs the normal weekly dispatch; the response's `retried` counts them. Other outcomes still wait for their weekly slot (or a model-version change). It queues at most the batch limit (4) a call and one pending run per account; the next 15-minute ticks pick up the rest. Never edit `next_due_at` by hand.

**After a rules change that newly supports a league format** (e.g. league-median leagues, 2026-11-11), leagues refused before the deploy keep their `unsupported_policy` attempt until their weekly slot. Right after the deploy, call the same route with `{"retry_unsupported": true}` (it can be combined with `retry_incomplete`): every unleased target whose last attempt was `unsupported_policy` under the current model is made due now; `retried_unsupported` counts them. A league still outside the model is refused once more and waits for its slot; scheduled ticks never retry it.

**After turning Max PF moves on** (`league.max_pf_moves`, D-259/D-260), every forecast saved earlier has no moves block, and the app says "They appear after the next update" until the league's weekly slot. To re-run now (`CRON_SECRET` from `secrets.local.env`):

```bash
curl -sS -X POST -H "X-Cron-Secret: $CRON_SECRET" -H "Content-Type: application/json" \
  -d '{"retry_missing_moves": true}' https://fantasy-trade-finder.onrender.com/api/cron/league-projections
```

`retried_missing_moves` counts the targets made due: those whose latest success is a current-model baseline with no computed block, not leased and with no attempt in flight. The same call queues up to the batch limit (4, `config/league_projections.json`) at one pending run per account; the rest are already due, and each 15-minute realtime tick queues up to 4 more, so **one call is enough** (call it again only to speed things up; a repeat never marks a target twice). Each re-run captures fresh, reuses the saved forecast when the league is unchanged, and adds only the block. **Finished** when a call made at least 10 minutes after the previous one returns `"queued": 0` and `"retried_missing_moves": 0`. A target whose block failed again (time budget) is marked again by the next call. `retried_missing_moves_skipped: "max_pf_moves_disabled"` means the flag is off and nothing was marked. Never edit `next_due_at` by hand.

**Re-running Playoff targets** (`league.playoff_targets`, D-273): forecasts saved before the flag went on have no targets block, and blocks saved before the threshold went from 0.01 to 0.02 (D-272) carry the old settings hash. Both wait for the league's weekly slot unless re-run:

```bash
curl -sS -X POST -H "X-Cron-Secret: $CRON_SECRET" -H "Content-Type: application/json" \
  -d '{"retry_missing_targets": true}' https://fantasy-trade-finder.onrender.com/api/cron/league-projections
```

`retried_missing_targets` counts the targets made due: latest success a current-model baseline whose block is absent, not computed (other than `not_eligible`, which is settled), or computed under other settings; not leased; no attempt in flight. Same batch limit, same one call is enough, same re-run behaviour as the Max PF one above. It can be sent with `"retry_missing_moves": true` in one body; a target missing both is counted once, under `retried_missing_moves`. **Finished** when a call made at least 10 minutes after the previous one returns `"queued": 0` and `"retried_missing_targets": 0`. `retried_missing_targets_skipped: "playoff_targets_disabled"` means the flag is off and nothing was marked.

**Guardrail tests:** `backend/tests/test_league_projection_best_available.py::test_team_changed_player_is_unpriced_and_stale_row_scores_nothing`, `::test_team_changed_player_alone_for_a_slot_leaves_it_unknown`, `::test_team_changed_player_on_new_team_bye_is_a_bye`, `::test_strict_contract_still_refuses_a_team_changed_player`.

## Fast deck: a 150-card page can leave an almost empty deck (2026-11-11)

**Symptom:** Find a Trade shows 1–2 cards, then "No trades found" after any rebuild, in a league that used to show dozens. `trades_generated.count` is tiny and `gen_ms` is about 5 s instead of 25–60 s.

**Cause:** with `trade.fast_deck` on, an interactive job builds only the proven first 150 cards (ADR-028). The deck quality filters and presentment rules run after that. On 2026-11-11 one production job logged `fast deck: served cards=150`, then `deck quality filters {'breakup': 23, 'filler': 99, 'redundant': 5, 'deferred': 0} served=2`. The same league got 66–94 cards from the full solve on 2026-11-05 to 2026-11-09. About 129 of the 150 reached the quality filters; the rest fell out at earlier steps. The filters are not new: on 2026-11-09 they removed 2,377 of the full solve's 2,444 cards (1,869 filler, 418 breakup, 90 redundant) and 67 survived, so about 3% survive in both modes and the full solve only fills a deck because it starts from thousands. The page's parity tests compare it with the full solve's first 150 cards, not with the deck that survives the filters.

**Confirm:** in the service logs, find the job's `fast deck: served cards=` line and the `deck quality filters … served=` line that follows it.

**Fix applied:** `trade.fast_deck` set false in `config/features.json` (2026-11-11). Kill without a deploy: set it false in `FTF_FLAGS` and `POST /api/feature-flags/reload`.

**Resolved by replacement (2026-11-11):** the 150-card fast deck is retired and its flags do nothing; rules-first construction (next section) builds the whole deck the filters would leave.

**Guardrail test:** `backend/tests/test_rules_first_deck.py::test_no_thin_deck_by_placement`.

## Rules-first deck (fast deck v2): kill switch, log lines, replay (2026-11-11)

**What it is:** with `deck.rules_first` on (ships on, ADR-030), an organic owner-only job (bilateral revision 1 or 2) decides each card's significance, breakup, filler and redundant rules *before* ranking and builds the whole admitted inventory with the page search (about 0.3 s of laptop CPU against 3–4 s for the full solve), falling back to the gated full solve. Pinned, opponent-scoped and intent requests keep the full solve. The served deck is the same set of cards as the old "full solve, then filters" pipeline on the recorded requests, except: a superset in leagues where the incumbent's budgets bind (16+ teams); up to 5 recently declined near-duplicates restored for a heavy-decline user at the suppression floor; the fatigue-retest grant can land on a different card. The order differs (first card the same about two times in three; ~25 of the first 30 shared). Liked trades are an overlay after generation: a liked mirror or standing offer the generator did not build is proven by the job's owner evaluator and served as a full engine card (today's bare consensus card if not eligible). Every rules-first card's Match strength reads 100 (`mismatch_score` = 300, constant), so the impression feature `surplus_margin` is constant on these rows: exclude them when training a value model on it.

**Log lines (one per job):**
- `trade-job <id> rules-first: {"budgets_bind": …, "cards": N, "fallback": null, "ms": …, "path": "page", "rules_rejected": {"filler": …, …}, "rules_version": "deck-rules-1", "verified": …}` (info): the normal case.
- `trade-job <id> rules-first: page search not proven (<reason>), served the gated full solve {…}` (warning): `over_limit` (more than 12,000 page evaluations), `unsupported_request`, or `error:<Type>`. Expected rarely, mostly in very large leagues; the deck is still complete (in leagues where the incumbent's budgets bind, the gated fallback is the budgeted search and can be smaller).
- `trade-job <id> rules-first construction failed (full solve)` (exception): an unexpected error; today's full solve served instead.
- `trade-job <id> rules-first: not built, generator <module> has no rules-first construction (full solve)` (info): expected when revision 3 or 4 is the selected generator; today's full solve, every job.
- `trade-job <id>: liked cards proven=N consensus=N errors=N ms=…` (info): the likes-you step proved N liked trades the generator did not build (full engine cards); `consensus` were not eligible for the viewer and kept today's bare card; `errors` hit an evaluator failure, each also logged as `liked card proof failed (consensus card): <Type>` (warning) and served as today's card. At most 3 evaluations per job.
- `trade-job <id> rules-first guard: significance|quality filters removed N admitted cards` (warning): **should never appear**. The downstream copies of the rules removed a card the gate admitted, so the two definitions disagree. Check the job's `deck quality filters {…}` line; consider the kill switch.
- The existing `deck quality filters {…} served=N` line now shows breakup / filler / redundant at 0 for rules-first decks (the filter follows the job's own capture of `deck.quality_filters`, so a reload mid-job does not change it); `deferred` (the repeat cap, 5 of the first 30) still counts.

**Kill switch (deploy-free):** set `deck.rules_first` false in `FTF_FLAGS` (or `config/features.json`) and `POST /api/feature-flags/reload`. New jobs run today's full solve, then the filters. The flag is in the owner-only safety signature, so cached jobs and stored first pages built with it on stop serving and rebuild once.

**Re-check offline (operator):** `PYTHONHASHSEED=0 python -m backend.eval.served_deck_replay --dir data/prod-requests [--latest] [--limit N]` replays recorded owner requests both ways in one process and prints aggregates only: served-set equality, first card the same, cards shared in the first 30, page = gated, served sizes, CPU per search for both paths, guard removals (must be 0) and fallbacks. Exit 0 when every request has the same served set and page = gated. It cannot replay decline-window suppression, dispositions, likes-you or revised-offer injection, so production serves fewer cards than it shows.

**Guardrail tests:** `backend/tests/test_rules_first_deck.py` (served-deck acceptance, predicate equivalence, page = gated) and `backend/tests/test_trade_fast_deck.py` (worker wiring, flag-off identity, fallback logging).

## Founders' review

**What it is:** the founder-only label review in Calibration ([design](plans/founder-review/design.md)). Three conditions, all server-side; any one missing ⇒ every `/api/founder/*` route 404s and the app shows no "Grading | Founders' review" control.

**Enable for an account (one-time):**

1. Find the account id — never put it in the repo. It is the session's `user_id` (the account's working key): your **Sleeper user id** when your account is bound to Sleeper (the usual case: `users.sleeper_user_id` for your `username`, or `accounts.sleeper_user_id`), else `accounts.account_user_id(<account_id>)` for an Apple-only account. Look it up read-only against production (`DATABASE_URL_PROD` in `secrets.local.env`; `backend/tools/prod_analytics.py` forces a read-only session), e.g. `select sleeper_user_id from users where username = '<your Sleeper username>'`. Then sign in on your device and make sure the session is **verified** (Sleeper link or Apple sign-in).
2. In the Render dashboard (web service → Environment), set `FOUNDER_ACCOUNTS=<account id>` (comma-separate several). Save; Render restarts the service. The value is read on every request.
3. Turn the flag on: `"founder.review": true` in `config/features.json` and deploy (or an `FTF_FLAGS` override plus `POST /api/feature-flags/reload`).
4. Open the app, Calibration tab: the control appears (the app asks `GET /api/founder/capability` each launch; force-quit if it was open).

**Symptoms:** no control → check all three (flag, env var spelled exactly, session verified; a username-only Sleeper sign-in is never a founder). Empty page "No saved season forecast…" → the league has no current saved forecast (run it from Standings › Projected); only Sleeper leagues have one.

**Undo an override:** move the player back to the band showing "engine: …" and Save (clears the row), or Reset to engine + Save for a position. Overrides reach users only once bilateral revision 5 serves (`owner_bilateral_revision_5_enabled` = 1).

**Trade rules (use case 2, the decline waterfall):** same gate; the "Player labels | Trade rules" choice appears inside Founders' review. **Read the founder's notes and questions** (engineering sessions): `curl -s -H "X-Cron-Secret: $CRON_SECRET" https://<render host>/api/admin/founder/rule-notes` (secret from `secrets.local.env`): every rule ever noted, its current note and every version, author always "founder". A run ("Run for this league") is a 10–20 s CPU, ~300–420 MB background job on the web process; one at a time (a second gets 409), capped at 60 s, never started by anything but the button. Results are in memory only: after a deploy the page shows no counts until the founder runs it again (notes are in the database and stay). "This league can't be measured" means that deck is not built rules-first (owner-only serving and `deck.rules_first`); "inputs changed" means the founder's rankings, settings or roster changed mid-run.

**Review pages (the operator's review documents):** same gate plus flag `founder.review_pages` (ships on). The choice "Review pages" appears in Founders' review only once at least one page is uploaded. Pages live in the database (`founder_pages`), never in the repo (it is public): keep the HTML outside the tree and upload it. Export the secret into your shell from `secrets.local.env` first (`set -a; . ./secrets.local.env; set +a`) so it never appears on a command line you paste; `HOST` is the Render web service's host.

- Upload or replace (cap 8 MiB; the body must start with `<!DOCTYPE html`; slug `[a-z0-9-]{1,64}`): `curl -sS -X PUT -H "X-Cron-Secret: $CRON_SECRET" -H "Content-Type: text/html" --data-binary @/path/outside/the/repo/review.html "https://$HOST/api/admin/founder-pages/<slug>?title=<url-encoded title>"` → `{slug, title, bytes, created, updated_at}`. A re-upload keeps the founders' comments (they are keyed by each box's `data-k`, so keep the keys stable between versions).
- List: `curl -sS -H "X-Cron-Secret: $CRON_SECRET" "https://$HOST/api/admin/founder-pages"` (bytes, updated time, total comments per page).
- Read the comments back: `curl -sS -H "X-Cron-Secret: $CRON_SECRET" "https://$HOST/api/admin/founder-pages/<slug>/notes"` → `{slug, notes: [{key, label, body, updated_at}]}` (one entry per founder per box; no account ids).
- Remove a page and its comments: `curl -sS -X DELETE -H "X-Cron-Secret: $CRON_SECRET" "https://$HOST/api/admin/founder-pages/<slug>"`.

Page contract: each comment box is a `textarea` with `data-k="<stable key>"` and optionally `data-label="<question>"`. In the app the page runs in a web view with no session, cookie or API URL; the app fills the boxes from the founder's saved comments and saves edits about a second after typing stops (the top bar shows Saving… / Saved / "Could not save, retrying"). `#exportBtn` and `#clearBtn`, if present, are hidden in the app. http(s) links open in the browser; nothing else navigates. **Symptoms:** no "Review pages" choice → no page uploaded, the flag off, or not a founder; 413 on upload → over 8 MiB; 400 `not_html` → the file does not start with the DOCTYPE.

