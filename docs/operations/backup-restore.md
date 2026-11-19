# Evaluation backup and isolated restoration

Historical restore procedure: the separate test stack was removed on 20 November 2026. Its volumes remain, but routine verification must not recreate it. Starting that stack requires a separately requested recovery exercise. Native backup commands below still apply to the compact runtime.

Run only against the documented evaluation sites. Keep backups and encryption material under ignored, access-restricted `.local/backups`. A database dump without the site encryption key and files is not a complete recovery set.

1. Run the native scenario on `acceptance.localhost` and seed the private attachment/encrypted marker with `RESTORE_PROBE_MODE=seed` and `tests/acceptance/restore_probe.py` through `bench execute`.
2. Use native backup:

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T backend bench --site acceptance.localhost backup --with-files
```

3. Copy that single backup generation's database, public/private archives and site-config backup into `.local/backups/acceptance`. Do not collect mixed generations. That folder must contain exactly one native database/public/private/config artifact. Do not print or commit the config backup.
4. Start the independent test Compose environment using `.local/test/compose.env` and `deploy/compose.test.yaml`; run `py -3 scripts/create_site.py test restore.localhost` once to create an empty restore target.
5. Run `py -3 scripts/restore_evaluation.py`. The target is fixed to the test project and `restore.localhost`. It checks that Company/Item/GL/Stock Ledger tables are empty before native restoration. It mounts source backups read-only, copies only the source site encryption key, preserves the target database configuration and sets the target's generated Administrator password. Credentials travel via stdin and known values are redacted from diagnostics.
6. On the restored test site, execute native_flow with `NATIVE_FLOW_MODE=verify`, native_reports, and restore_probe with `RESTORE_PROBE_MODE=verify`. Run `py -3 tests/acceptance/http_restore.py` for login/private-file access. Restart only the test stack, wait for database/cache readiness and repeat verification to test persistence.

The native restore internally recreates the fixed, prechecked empty target database. Never point this operator at a live company. It refuses other paths/targets and does not expose a force option. It currently accepts unencrypted gzip SQL plus tar/tgz files from this pinned Frappe version; backup-at-rest encryption, off-host custody, rotation and automated recovery monitoring belong to deployment hardening.

For Windows/PowerShell, the tested invocation avoids JSON quote stripping:

```powershell
docker compose --env-file .local/test/compose.env -f deploy/compose.yaml -f deploy/compose.test.yaml exec -T -e NATIVE_FLOW_MODE=verify backend bench --site restore.localhost execute "__import__('runpy').run_path('/opt/acceptance/native_flow.py')"
```

A failed restore leaves source backups unchanged and may leave a partial target. Inspect before retrying. Do not delete volumes as a routine repair. The synthetic restore timing is evidence about this small sample only, not a production RTO/RPO commitment.
