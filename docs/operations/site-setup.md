# Evaluation site setup

Start the compact stack using [local development](local-development.md) and wait for backend health. Backend startup performs configuration; there is no separate configurator container. Site creation executes in that running backend. The commands below are for empty sites only.

```powershell
py -3 scripts/create_site.py dev company-a.localhost
py -3 scripts/create_site.py dev company-b.localhost
```

Run sequentially: native site creation holds a bench-level installation lock. Each command installs Frappe and ERPNext and creates a separate randomly named database/user. The local operator uses the pinned native `new-site` Click command with default parameters supplied in memory. Root/admin passwords travel over stdin, not process arguments or environment variables. Diagnostic output redacts those exact values. No `--force` is used.

Log in as `Administrator`. Each generated administrator password is saved exclusively in `.local/dev/<site>.admin_password`; open it locally when needed. Never copy it to Git or a handoff document. Existing password files refuse automatic reruns. A failed installation retains that file: inspect the site/database and failure before any manual recovery, and never delete real records to retry a setup test.

Install the custom app through supported tooling:

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T backend bench --site company-a.localhost install-app distribution_suite
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T backend bench --site company-b.localhost install-app distribution_suite
```

The skeleton was generated with `bench new-app distribution_suite --no-git` in the pinned runtime image. Selected metadata: Distribution Suite; pharmaceutical/surgical extensions; GPL-3.0; publisher devrayyan-01; reserved placeholder maintainer address development@example.invalid; no generated GitHub workflow. Do not treat that placeholder address as an operational contact. The generated app source is checked into this repository and baked into the Docker image, not installed solely into a running container.

Company A was configured through the running UI and must be preserved. Create the third, isolated evaluation site with `py -3 scripts/create_site.py dev acceptance.localhost`, and install `distribution_suite` there using the same supported command. The native acceptance script permits seeding only that hostname. It shares the development gateway but has its own database, administrator password and files. B is independently checked for absence of the synthetic records. The separate test Compose project is reserved for restoration into `restore.localhost`, with distinct volumes and credentials. Do not insert synthetic accounting transactions into company-a or company-b.
