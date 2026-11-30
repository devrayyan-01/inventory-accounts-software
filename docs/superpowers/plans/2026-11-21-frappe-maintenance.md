# Frappe maintenance implementation plan

> **For agentic workers:** Use executing-plans to implement this maintenance plan with verification at each gate.

**Goal:** Replace Frappe 16.56.0 with official 16.61.0 while preserving the current native Desk, company data and five-container layout.

**Architecture:** Build from the immutable verified recovery image, replace only the pinned Frappe checkout and its required dependencies, reapply the report recovery patch and rebuild assets. Keep ERPNext 16.55.0 and app source unchanged for this maintenance step. Site migration requires fresh recoverable backups and synthetic verification before broader local rollout.

**Tech stack:** Frappe, ERPNext, MariaDB, Redis, Docker, Python/Node tests.

**Spec:** [vendor update requirement](../../evidence/production-readiness/vendor-update-required.md).

## Constraints

- Exactly the existing five local services; no Docker test containers or public exposure.
- Current recovery: `inventory-accounts@sha256:49ba605f79516ac9aa65e17b45ed88301d7ba33c1e7c5cc15f77de4cd31a6c7c`.
- Candidate Frappe tag `v16.61.0`, commit `8b19f8c8e334b48e14ecee7231a1a98774c2ebd5`. The 30 November review selected this release to include later fixes to form tables and permissions. [Vendor release notes](https://github.com/frappe/frappe/releases/tag/v16.61.0).
- Preserve pending staged work and unfinished access policy. No real company business writes, external email, banking or exploit tests.
- Failed migration cannot be recovered by image rollback alone: retain native database/config/public/private backups and verify restoration before migration.

## Tasks

- [x] Read the official release/advisory, compare native schema/patches and check the report patch on the fetched candidate source with `git apply --check`. All 47 JavaScript tests passed using `FRAPPE_QUERY_REPORT_SOURCE` against the patched 16.61.0 source. The 110 Python tests also passed.
- [x] Build and inspect the 16.61.0 candidate. `deploy/vendor-maintenance-base.Dockerfile` records the completed 16.60.1 intermediate build recipe. `deploy/vendor-maintenance.Dockerfile` reuses that layer, pins the official 16.61.0 commit, reapplies the native report patch, and checks the rebuilt asset manifest. Candidate `inventory-accounts@sha256:676f6dfc2c33cc8c6607e2d835d57015cd7937fdb35c10cdbe94d02131995336` passed import checks and the full Python dependency consistency check. The company services still use `49ba605`.
- [x] Take fresh `bench --site <site> backup --with-files` backups of Acceptance, Demo, Company A and Company B. The 30 November generation of all four SQL backups restored into a clean temporary database in the existing MariaDB service. Compare business record counts, extracted file hashes and configuration keys. Each temporary database was removed after checking. Application login on a restored site remains a separate rehearsal step.
- [ ] Record the intended image, migration scope, health checks and recovery commands. Run security-preflight and preserve existing authorization. Stop before migration if recovery verification or compatibility fails.
- [ ] Migrate the synthetic site first using native `bench --site acceptance.localhost migrate`, with background writes controlled. Run native finance rollback tests, current-company reports, comment/live-view browser tests and staff report recovery. Keep real sites in maintenance until their migration can be verified; do not serve upgraded code against unmigrated sites.
- [ ] Complete local company migrations only after synthetic checks pass. Verify direct sign-ins, shared design, counts, settings, reports and service health on all four sites. Remove only manifest-owned synthetic users and drafts.
- [ ] Update `deploy/versions.lock.json`, readiness evidence/report and affected Memory notes. Run host tests, refresh Graphify if app structure changed, request independent functional review, scan exact milestone contents and commit/push. Do not mark full dependency review or production acceptance complete from one vendor update.

## Shared-backend migration gate

The independent review identified this as a required rollout gate; a per-site migration alone cannot isolate shared running code.

1. Finish and inspect the candidate image first. Require all four preflight backup/restore results. The running sites stay on image `49ba605` during preparation.
2. Stop the existing frontend, stop the scheduler and wait for active jobs to finish. Stop the two queue workers through native Supervisor. Record the pending Redis job IDs with workers stopped. Save the original maintenance and read-during-maintenance flags for each site, then set `maintenance_mode=1` and `allow_reads_during_maintenance=0` on all four sites. Take a new complete native backup generation **after** writes are stopped. Validate the four config, database and file sets and retain their manifests before changing the image. Matching record counts alone cannot detect edits to existing records.
3. Prepare a temporary Compose override (no new services): backend starts a Supervisor configuration with only web/socket autostart enabled; its temporary health check checks those two listeners. Frontend mounts an exact-host nginx server at `00-maintenance-block.conf` (before the existing root redirect) that returns static HTTP 503 for Company A, B, Demo, localhost and 127.0.0.1. Only Acceptance is eligible for normal routing. Verify resolved project, five services, localhost port and read-only bind paths before applying it. Start the gate first on the old image and confirm nginx syntax, stopped jobs and all five host 503 responses before changing the image.
4. Change only `APP_IMAGE` to the inspected candidate and apply the same gated configuration. Assert the candidate digest, web and socket readiness, and all three background processes STOPPED. Native site maintenance stays set. Use `bench --site acceptance.localhost migrate --skip-search-index` so Frappe does not queue index jobs during migration. Clear Acceptance's maintenance flag and run its functional checks. Company host routes remain blocked.
5. If Acceptance passes, migrate the other sites with `--skip-search-index` and check counts and configuration through CLI while company HTTP routes and jobs remain blocked. Stop at the first failed patch or migration. Compare pending Redis job IDs with the saved baseline and identify any jobs created by the candidate before restoring workers. Rebuild search indexes on the verified version after reopening.
6. After every migration passes, stop frontend, apply the normal five-service configuration using the same image, require normal five-process health, restore the saved site flags and reopen frontend. Recheck all direct sign-ins and company UI. The global scheduler process was running before preparation and returns to RUNNING; preserve each site's original scheduler enable/pause settings instead of enabling scheduled jobs on a site where they were disabled.
7. On failure, stop frontend and background jobs and retain logs. Cancel only identified migration-owned jobs from the queued job delta and preserve pre-existing jobs. Restore affected sites from the verified backup generation taken during the write freeze using private stdin credentials. Select image `49ba605`, restore original flags and verify the normal app before reopening. Frappe schema changes require data restoration as part of rollback.

The local override and helpers are in ignored `.local/maintenance-gate` and `.local`. The previous private backups are retained under `.local/backups/pre-maintenance-20261121`. The 30 November generation is stored under `.local/backups/pre-maintenance-20261130`. In the sites volume, use `private/maintenance-backups/<generation>` for backup directories. Frappe's normal `private/backups` cleanup expects files directly inside that directory.
