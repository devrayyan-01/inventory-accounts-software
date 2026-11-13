# Phase 1 Docker Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `executing-plans` for the sequential foundation work, with `subagent-driven-development` for genuinely independent approved tasks/review. Track steps with checkboxes. Read the linked specification before executing.

**Goal:** Prove a reproducible, custom-app-capable ERPNext environment in Docker with isolated evaluation sites, persistence and restoration evidence.

**Architecture:** Pinned official Frappe Docker resources; modular ERPNext application in Linux containers; project-scoped databases, sites, volumes and network. No production data or public exposure in this phase.

**Tech stack:** Docker/Compose, ERPNext/Frappe, MariaDB, Redis, Git. Host PowerShell orchestrates; Linux runtime commands execute inside the documented containers.

**Spec:** [Architecture](../specs/2026-11-12-architecture-and-execution.md), [complete plan](2026-11-12-complete-project-plan.md).

## Global constraints

- Two independent businesses, separate sites/databases.
- No credentials, site configurations, databases or expanded secret-bearing Compose output in Git.
- Unique Compose project `inventory-accounts-dev`; use a separate project for tests and restoration.
- Bind initial gateway to localhost only; assess available ports before choosing one.
- Do not stop, prune, reset or reuse another project's containers/volumes.
- Exact version lock follows compatibility proof, not an untested `latest` tag.
- Do not mount the Docker socket into a business application.
- No synthetic test claims before actual command output is recorded.

## Task 1 — inspect source and establish the version contract

**Files:** create `deploy/versions.lock.json` and `docs/evidence/phase-01-compatibility.md`; upstream checkout goes in ignored `.vendor/frappe_docker/`.

**Consumes:** official repository URLs in the architecture spec and local Docker capability evidence.
**Produces:** exact tested source references, image digests, compatible component versions and service names used by later tasks.

- [x] Create an isolated feature branch/worktree following the installed worktree skill.
- [x] Check Docker engine/Compose and available resources without changing other workloads:

```powershell
docker version
docker compose version
docker ps --format '{{.Names}}\t{{.Ports}}'
git status --short
```

- [x] Fetch upstream refs and inspect the selected `frappe_docker` revision's README, build docs, Compose resources, dependency requirements and license before executing its build commands. Record the chosen SHA using `git rev-parse HEAD` in that checkout.
- [x] Resolve a supported ERPNext/Frappe pairing, starting with the v16 family. Inspect source dependency declarations and any minimum runtime requirements.
- [x] Record public repository URL, exact ref/SHA, image digest when built, Python/Node/MariaDB/Redis versions and evidence for compatibility in the lock file. Record failures and the reason for any changed candidate.
- [x] Validate the JSON syntax:

```powershell
py -3 -m json.tool deploy/versions.lock.json
```

Expected: valid JSON and precise public references. This validates syntax only; compatibility is established by Tasks 2–4.

## Task 2 — reproduce the upstream services with project isolation

**Files:** create `deploy/compose.yaml`, `deploy/compose.local.yaml`, `deploy/compose.test.yaml`, `deploy/.env.example`, `deploy/apps.json`, `docs/operations/local-development.md`.

**Consumes:** Task 1 version contract and inspected upstream service definitions.
**Produces:** repeatable custom-image build and startup commands, with documented service names and volume/network ownership.

- [x] Adapt the reviewed upstream Compose/build workflow rather than inventing a replacement runtime. Document upstream provenance and each local change.
- [x] Configure backend, frontend, websocket, workers, scheduler, configurator, MariaDB and Redis from the selected revision.
- [x] Use generated runtime credentials in ignored configuration and appropriate build secret mounts. The tracked example contains field names and safe non-secret defaults only.
- [x] Select a free local gateway port; publish no database/cache ports. Set named volumes and explicit project isolation.
- [x] Validate configuration without printing interpolated secrets:

```powershell
docker compose -p inventory-accounts-dev -f deploy/compose.yaml -f deploy/compose.local.yaml config --quiet
```

Expected: exit code 0 with all required inputs supplied securely. Run negative configuration cases for absent required credentials and port conflicts; document the actual failure behaviour.
- [x] Build the pinned image using the reviewed upstream procedure. Capture image digest and installed source versions. Then start only this project:

```powershell
docker compose -p inventory-accounts-dev -f deploy/compose.yaml -f deploy/compose.local.yaml up -d
docker compose -p inventory-accounts-dev -f deploy/compose.yaml -f deploy/compose.local.yaml ps
```

- [x] Confirm the same application digest is used by backend and workers. Record startup and readiness evidence; a running container is not proof of a usable ERP site.

## Task 3 — synthetic sites and custom application capability

**Files:** create `docs/evidence/phase-01-sites.md` and `docs/operations/site-setup.md`; generate the initial `apps/distribution_suite/` skeleton through the pinned Frappe tooling only when the approved source-level bootstrap instructions are documented.

**Consumes:** running isolated Compose services and version contract.
**Produces:** two synthetic company sites, verified distinct databases, and proof that our custom app can be installed/upgraded in the chosen image workflow.

- [x] Inspect `bench new-site --help` and the selected release's app build/install instructions inside the appropriate development container. Use secure password entry; do not paste secret-bearing commands into tracked docs.
- [x] Create `company-a.localhost` and `company-b.localhost` using synthetic identities and separate databases. Install ERPNext and verify each site lists expected applications/versions.
- [x] Verify hostname routing to each site and authenticated browser access. Direct host-header changes must not authenticate into the other site.
- [x] Bootstrap and install the custom-app skeleton using supported tooling; build it into a reproducible image rather than relying on an untracked running-container edit.
- [x] Run the framework's generated app checks as applicable; document exact test commands against the observed paths. Do not fabricate business tests for an empty skeleton.
- [x] Rebuild/restart and prove installed app/version persistence. At this first code milestone, use the shared Graphify launcher on the custom source corpus only.

## Task 4 — native operational compatibility proof

**Files:** create `tests/acceptance/native-flow.md` as a repeatable scenario and `docs/evidence/phase-01-native-flow.md` as results; add an executable integration test only after inspecting the actual release's native test helpers and document constructors.

**Consumes:** synthetic sites with ERPNext and known application versions.
**Produces:** observed native capability/gap matrix and reconciled baseline numbers for Phase 2–4.

- [x] On the separate acceptance.localhost site (preserving user-configured Company A), configure one product, warehouse, customer, supplier and required default accounts using synthetic data.
- [x] Execute handoff section 26.1: PKR 20,000 capital, 100 units purchased at 100, 30 units sold at 150, customer collection 2,000 and supplier payment 4,000.
- [x] Check bank 18,000; stock 70 units/value 7,000; AR 2,500; AP 6,000; profit 1,500; assets and liabilities/equity both 27,500.
- [x] Inspect generated stock/GL records, report filters, batch/expiry behaviour and document relationships. Classify each required behaviour as native, configurable, custom, or integration-dependent.
- [x] Verify company B contains none of company A's synthetic business records. Full privilege testing belongs to Phase 2.
- [x] Record actual commands/actions, report outputs and discrepancies. Do not change expected totals to hide a posting problem.

## Task 5 — persistence, restore and release checkpoint

**Files:** create `docs/operations/backup-restore.md`, `docs/evidence/phase-01-restore.md`; update phase status, lock and current memory.

**Consumes:** Task 4 synthetic state and supported backup/restore tooling from the pinned release.
**Produces:** repeatable restoration procedure, immutable image/version record and reviewed foundation milestone.

- [x] Create a small private attachment on acceptance.localhost, then create its supported database/files backup. Keep backups outside tracked source.
- [x] Restart only this Compose project without removing volumes; verify balances and attachment persist.
- [x] Restore into an isolated restore/test site with separate credentials/volumes. Do not overwrite the original site.
- [x] Verify user access, files, installed applications, quantities, financial balances and required encrypted settings/key handling.
- [x] Record elapsed restore time and recoverable data point; do not claim a production RTO/RPO from an unrepresentative sample.
- [x] Review deployment boundaries and secret handling independently; resolve findings.
- [x] Run applicable configuration/app checks, inspect staged changes and secret patterns, commit and push to the approved private remote.
- [x] Update checked memory and phase-status evidence. Present the working environment and native gap matrix for the next phase.

## Phase 1 completion criteria

The environment supports custom applications; exact versions are reproducible; two evaluation sites have separate databases; the baseline accounting demonstration reconciles; persistent data survives restart; an isolated restore recovers data/files; no other project workload was modified; code/configuration and reproduction instructions are reviewed and pushed.

This plan deliberately starts with source inspection. Exact native constructor/test code belongs in the task plan once the selected release is checked out; the task does not authorise guessing ERP internals. No business implementation is claimed by this planning document.

Execution adjustment: synthetic posting/backup used acceptance.localhost; Company A was configured by the owner and preserved. Consult the evidence ledger and Git for the actual milestone and remote state.
