# Local development

Use PowerShell in this checkout. Docker Desktop must run Linux containers. These commands operate only on this project; do not prune shared Docker storage or remove volumes to restart the application.

Updated 20 November: the default runtime now has five containers and only gateway port 8090. Use [compact runtime](compact-runtime.md) for current process controls and recovery. The old separate test stack on 8091 has been removed; do not initialize or recreate it for routine tests. Historical test/restore references below apply only to a separately requested recovery exercise. Set APP_IMAGE in .local/dev/compose.env to the built compact image digest. Site creation now uses exec in the running backend and creates no temporary container.

## Build and configuration

```powershell
py -3 scripts/init_local.py dev
docker build --platform linux/amd64 --secret id=apps_json,src=deploy/apps.json --tag inventory-accounts:phase01 --file deploy/Dockerfile .
docker build -f deploy/compact.Dockerfile --build-arg APP_BASE=inventory-accounts:phase01 -t inventory-accounts:compact .
docker image inspect inventory-accounts:compact --format '{{.Id}} {{json .RepoDigests}}'
```

Initialization refuses existing directories so it cannot replace credentials. Run it once for dev. Passwords are not in source, image build arguments, or Compose interpolation. The ignored .local/dev/compose.env holds only an image reference, port and secret file path. After building, replace APP_IMAGE there with the inspected compact image digest; preserve all other values.

The source build follows pinned Frappe Docker resources. Unchanged entrypoint scripts and the upstream license are in `deploy/upstream`. Local differences are exact source/image pins, commit assertions, the custom distribution app, localhost publication, separate development/test project names and generated secrets. Build context is allowlisted and excludes local configuration, dependencies and graph outputs.

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml config --quiet
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml up -d
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml ps
```

The single development gateway is 127.0.0.1:8090; backend 8000/9000, MariaDB 3306 and Redis 6379 remain inside the Compose network. Company A and B use different hostnames on that gateway. The previously used separate test gateway on 8091 is no longer running.

Active named resources use the inventory-accounts-dev prefix. The sites volume contains site configuration and files; db-data stores databases; redis-queue-data stores queued work; logs stores framework logs. Only the database mounts the root-password file. The trusted local creation command sends credentials over stdin to an operator process in the running backend; ordinary web and worker processes receive no database root secret.

## Sites and checks

Follow [site setup](site-setup.md) before expecting a usable login page, then [native acceptance](../../tests/acceptance/native-flow.md). Site creation can take several minutes; a running backend is not proof that the site schema is ready.

```powershell
py -3 -B -m unittest discover -s tests -v
```

These host tests check local credential/setup logic and do not establish accounting correctness. The native scenario must execute in ERPNext.

The report recovery regression applies `deploy/upstream/query-report-load-failure.patch` to a temporary copy of the pinned `.vendor/frappe` source. `node --test tests/*.test.cjs tests/*.test.mjs` checks it alongside the app regressions. To verify the deployed native source, copy its `query_report.js` into ignored `.local/deployed_query_report.js`, set `FRAPPE_QUERY_REPORT_SOURCE` to that path, and rerun the same command. `deploy/readiness.Dockerfile` checks/applies this patch and rebuilds both native and app assets; do not replace the report bundle with unbuilt source.

The four local sites have the native `rate_limit` setting `{ "limit": 240, "window": 60 }`. This is an aggregate request processing-time budget of 240 seconds per site per 60-second window, not 240 requests per minute. It lives in each private site configuration and must be configured explicitly for a new site. Normal login responses expose the native budget/reset headers. The fake-clock limiter and login-tracker test uses process-local counters, without saturating a running site. Tune production budgets to expected traffic when hosting is available.

For source indexing, invoke the workspace `Graphify.ps1 update apps/distribution_suite --no-cluster`. It uses AST extraction with the semantic backend disabled. Output belongs to `apps/distribution_suite/graphify-out`; do not index `.local`, `.vendor` or the workspace as a whole. Graph edges describe source relationships, not runtime acceptance.

## Access and naming

Company A: `http://company-a.localhost:8090/login`; company B: `http://company-b.localhost:8090/login`. These are local evaluation sites. Internet and LAN exposure are later deployment work.

Owner-selected display names are **ERP** and **System Administration**. Internal application IDs remain `erpnext` and `frappe`, respectively. Technical instructions, upstream attribution and licenses retain the original names.

Historical test configuration/volumes remain for a separately requested restore exercise. An image build does not deploy running sites. Inspect the resolved project name, image and published port before applying any Compose change.
