# Local development

Use PowerShell in this checkout. Docker Desktop must run Linux containers. These commands operate only on this project; do not prune shared Docker storage or remove volumes to restart the application.

## Build and configuration

```powershell
py -3 scripts/init_local.py dev
py -3 scripts/init_local.py test
docker build --platform linux/amd64 --secret id=apps_json,src=deploy/apps.json --tag inventory-accounts:phase01 --file deploy/Dockerfile .
docker image inspect inventory-accounts:phase01 --format '{{.Id}} {{json .RepoDigests}}'
```

Initialization refuses existing directories so it cannot replace credentials. Run it once per environment. `.local/dev` and `.local/test` contain independent database passwords and Compose environment files. Passwords are not in source, image build arguments, or Compose interpolation. The Compose environment file holds only an image reference, port and secret file path. After building, replace `APP_IMAGE` in both local files with the inspected immutable repository digest; preserve all other values.

The source build follows pinned Frappe Docker resources. Unchanged entrypoint scripts and the upstream license are in `deploy/upstream`. Local differences are exact source/image pins, commit assertions, the custom distribution app, localhost publication, separate development/test project names and generated secrets. Build context is allowlisted and excludes local configuration, dependencies and graph outputs.

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml config --quiet
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml up -d
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml ps
```

The single development gateway is `127.0.0.1:8090`; backend 8000, websocket 9000, MariaDB 3306 and Redis 6379 remain inside the Compose network. Company A and B use different hostnames on the same gateway. Test/restoration uses its own project, volumes, credentials and gateway at `127.0.0.1:8091`; it is a separate environment, not another port required by a business user.

Named resources use the `inventory-accounts-dev` or `inventory-accounts-test` prefix. `sites` contains site configuration and private/public files; `db-data` stores databases; `redis-queue-data` stores queued work; `logs` stores framework logs. All application process roles use the same image reference. Only the database mounts the root-password file. The trusted local creation command sends credentials to a temporary operator process via stdin; ordinary web and worker containers receive no database root secret.

## Sites and checks

Follow [site setup](site-setup.md) before expecting a usable login page, then [native acceptance](../../tests/acceptance/native-flow.md). Site creation can take several minutes; a running backend is not proof that the site schema is ready.

```powershell
py -3 -B -m unittest discover -s tests -v
```

These host tests check local credential/setup logic and do not establish accounting correctness. The native scenario must execute in ERPNext.

For source indexing, invoke the workspace `Graphify.ps1 update apps/distribution_suite --no-cluster`. It uses AST extraction with the semantic backend disabled. Output belongs to `apps/distribution_suite/graphify-out`; do not index `.local`, `.vendor` or the workspace as a whole. Graph edges describe source relationships, not runtime acceptance.

## Access and naming

Company A: `http://company-a.localhost:8090/login`; company B: `http://company-b.localhost:8090/login`. These are local evaluation sites. Internet and LAN exposure are later deployment work.

Owner-selected display names are **ERP** and **System Administration**. Internal application IDs remain `erpnext` and `frappe`, respectively. Technical instructions, upstream attribution and licenses retain the original names.

For the isolated test stack, always use deploy/compose.test.yaml with .local/test/compose.env. The local overlay selects the development project even if a test env file is supplied. Inspect config --format json and verify project name and published port before up. The image build alone does not deploy any running site.
