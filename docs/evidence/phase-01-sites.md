# Site and gateway evidence

Observed 13 November 2026.

- `company-a.localhost`, `company-b.localhost` and `acceptance.localhost` run in `inventory-accounts-dev`. A read-only check asserted three distinct database names and three distinct database passwords without printing them.
- Company A was configured through the running interface as Company A/CA/PKR. It was preserved. A test guard refused to insert synthetic transactions there. The native accounting scenario was moved to the separate acceptance site/database.
- Company A/B login pages and authenticated Desk pages return HTTP 200. Both identities are Administrator. The parsed Desk boot site matches each Host header. Replaying A's session on B and B's session on A returns HTTP 401.
- Actual headless Microsoft Edge completed Company A's login and loaded Desk. The custom app supplied `ERP` and `System Administration` display titles through supported `extend_bootinfo`; routes and permission-filtered metadata remain unchanged. Some upstream default-app metadata and workspace refresh paths retain upstream naming; this is not complete white-labelling.
- Foundation verification recorded six development application process roles using application digest `4996b5e0d86524ef3df77b89d501db94a9f459a04ea7822868b50f5f053472b1`. The custom app is included in the image and installed on A/B/acceptance. The later native Desk release uses the current application digest in deploy/versions.lock.json; see native-desk-appearance.md.
- Development has only one host mapping: `127.0.0.1:8090 -> frontend:8080`. Database/cache ports are internal. Missing secret configuration is rejected by Compose; an attempted temporary container binding occupied 8090 is rejected without stopping the gateway.
- A sample UI was previously served through a read-only mount. The owner rejected the separate frontend approach; its source and development mount have been removed. The existing native Desk remains the application interface.

Checks: `tests/acceptance/http_access.py`, `tests/acceptance/browser_access.py`, safe database-identity assertions and project-filtered Docker process inspection. The test environment uses its own network/volumes/credentials and port 8091. Granular super-admin/admin/member enforcement and broad export/attachment/job isolation are Phase 2 work; these baseline checks do not establish that entire policy.
