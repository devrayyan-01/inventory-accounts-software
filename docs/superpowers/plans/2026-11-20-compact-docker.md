# Compact Docker implementation plan

> Execute inline with Executing Plans. User authorized consolidation, retaining MariaDB, and project-folder tests without extra test containers.

**Goal:** Five persistent containers in the existing dev project, with only frontend port 8090 published.

**Architecture:** Frontend nginx proxies HTTP and Socket.IO to a supervised backend. The backend runs Gunicorn, Socket.IO, two queue workers and one scheduler. MariaDB, Redis cache and durable Redis queue retain their existing services and named volumes. Supervisor uses a private Unix socket; no management port is published.

**Stack:** Existing pinned application image, Supervisor 4.3.0, Docker Compose, MariaDB and Redis.

## Decisions and limits

- Keep independent cache and queue Redis services to preserve their persistence and reset boundaries.
- Keep the existing live application digest as the base; do not mix pending UI/audit fixes into this deployment.
- Bundle initialization into backend startup, eliminating the leftover configurator container.
- Retain the old Compose layout for recovery. No schema migration, database replacement, volume deletion or site creation.
- Grouped backend processes restart independently under Supervisor, but backend image updates restart all five processes. Horizontal scaling can later use the retained separate-process topology.
- Health must require every child to be running and both application ports to listen.
- Workers receive graceful TERM and have 30 minutes to finish; Docker allows 31 minutes before forced termination.
- Tests run on the host from this repository. Runtime health checks use the actual app; no separate test containers.

## Tasks

- [x] Add host tests for required processes, graceful shutdown, private management socket, and degraded health detection; run and observe failure.
- [x] Add compact image layer, startup, supervision and health files; reduce default Compose to five services; preserve legacy Compose for recovery.
- [x] Update site creation to exec in the running backend, avoiding temporary containers; check its existing credential/redaction tests.
- [x] Run host tests and rendered Compose checks: service count, sole published port, unchanged volume names, backend health dependency and WebSocket target.
- [x] Build the compact image from the exact live digest; save resolved old config and image reference in ignored local recovery storage.
- [x] Roll out to inventory-accounts-dev on 8090, retaining all data services and volumes; remove obsolete app processes only after stopping them.
- [x] Verify child process states, all site HTTP responses, Socket.IO through the gateway, background queue execution, and unchanged site/record counts. Exercise process recovery and backend restart.
- [ ] Record evidence, update affected memory and Graphify deployment relationships, commit only this milestone's files and push the existing branch.

## Recovery

Stop compact frontend/backend, restore the saved image reference, then apply deploy/compose.legacy.yaml with compose.local.yaml. Legacy configurator restores the previous common configuration. Existing db, redis-cache, redis-queue, sites and logs remain attached to the same project. Verify HTTP and Socket.IO after recovery. No database restore is needed because this change introduces no schema or data migration.
