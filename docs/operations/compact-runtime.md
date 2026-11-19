# Compact local runtime

The default Compose layout has five containers: frontend, backend, MariaDB, Redis cache, and Redis queue. Only frontend publishes a host port, bound to 127.0.0.1:8090. Both company sites use that gateway with independent site databases, files and logins.

Backend runs five processes under Supervisor 4.3.0: Gunicorn, Socket.IO, short/default worker, long/default/short worker, and scheduler. Supervisor restarts exited processes. Its management socket is private to the container; it has no TCP listener. Docker health requires all processes to be running and ports 8000/9000 to accept connections. A persistent startup failure is reported as unhealthy; Docker does not automatically restart a container solely because it is unhealthy.

Cache and queue retain separate Redis services and their existing persistence policies. MariaDB and all existing named volumes are retained. Consolidation reduces container count, not the number of processes needed for accounting jobs and live updates. Backend image changes restart those processes together.

## Build

Build the application using deploy/Dockerfile, then add the small runtime layer:

```powershell
docker build -f deploy/compact.Dockerfile --build-arg APP_BASE=inventory-accounts:phase01 -t inventory-accounts:compact .
docker image inspect inventory-accounts:compact --format '{{.Id}} {{json .RepoDigests}}'
```

APP_BASE must refer to the intended, locally verified application image. Set APP_IMAGE in the ignored .local/dev/compose.env to the resulting immutable inventory-accounts digest. Never replace its password-file path or use another project's environment file.

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml up -d --wait
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T backend env/bin/supervisorctl -c /opt/distribution-runtime/supervisord.conf status
```

Use exec for maintenance/site creation, rather than starting temporary containers. Do not run a second scheduler or workers alongside the supervised backend. Worker shutdown allows 30 minutes for an in-flight long job; Docker allows 31 minutes. Do not force-stop while business jobs are executing.

## Tests

```powershell
py -3 -m unittest discover -s tests -p 'test_*.py' -v
node --test tests/realtime.test.cjs tests/realtime_socket.test.cjs tests/report_loading.test.cjs tests/theme_colour.test.mjs
```

These execute on the host. Compose layout tests only render configuration; they do not start containers. Functional checks may use the existing synthetic acceptance/demo sites. Never put test transactions in company A or B. The removed inventory-accounts-test stack is not part of routine development. Its retained data volumes and historical restoration instructions are for explicitly scheduled recovery exercises.

## Recovery

Before changing the layout, retain the previous image digest, ignored Compose environment file and native site backups. The legacy layout is deploy/compose.legacy.yaml. It must use the prior application image, not a partially changed environment.

Stop compact frontend/backend, restore the saved APP_IMAGE, then apply the legacy file with compose.local.yaml. Its configurator restores the old service settings; queue workers, scheduler and Socket.IO return to separate containers. Existing named volumes stay attached to inventory-accounts-dev. Never use down -v or Docker prune as a recovery step.

For a future transition from legacy to compact: stop the old frontend/backend/workers/scheduler/WebSocket services first, then apply compact Compose with --remove-orphans. Inspect the project name and data volumes before doing so. This avoids duplicate workers/schedulers.

The 20 November rollout's ignored recovery material is in .local/compact-recovery. It contains local configuration and must not be committed. Deployment evidence is in [compact-runtime.md](../evidence/compact-runtime.md).
