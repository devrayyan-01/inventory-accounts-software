# Compact runtime verification — 20 November 2026

Target: inventory-accounts-dev, local gateway 127.0.0.1:8090.

- Previous application: inventory-accounts@sha256:218541e31af3e6513bc10e9550c759f63e93d647a19fe7ecddf17030b39a75de.
- Initial compact image: inventory-accounts@sha256:8981699b39495f6d5523696a10d2494e639fd162a8e16f9463b1d5938f3f29d3.
- Compact image layers Supervisor 4.3.0 and runtime configuration onto the previous live image. Pending UI/audit changes were not included.
- Exactly five project containers remain: frontend, backend, db, redis-cache, redis-queue. Only frontend publishes 127.0.0.1:8090. The stopped scaffold container had no mounts and was removed.
- Removed test stack: ten containers and its network; its four named volumes were retained. No replacement test container was created.
- Rendered configurations confirmed identical data services and volume names. Legacy layout was successfully reapplied as a recovery readiness check. Ignored recovery configuration/counts are retained under .local/compact-recovery.
- Native backups with files completed for company A, company B, demo and acceptance before rollout.
- Company, Account, Item, GL Entry, Stock Ledger Entry, Sales Invoice, Purchase Invoice and Payment Entry counts matched the baseline on all four sites afterward.
- Four login pages returned HTTP 200. Socket.IO handshake through the frontend succeeded.
- All five supervised processes were RUNNING; Docker backend health passed.
- Native timestamp jobs executed on short/default/long queues on the synthetic acceptance site, then probe jobs were removed. Scheduler held its native lock.
- WebSocket recovered automatically after TERM, followed by a successful gateway handshake.
- Host verification: 44 Python tests passed, then two additional Compose-layout tests passed; 25 JavaScript tests passed. Configuration tests only render Compose locally.
- Independent scoped code review found no blocking issue.

Limits: no new business posting/permission suite was run for this deployment-only change. No database migration or company setup change was performed. Interruption of an active long accounting job was not exercised. The broader audit and earlier pending frontend fixes remain unfinished.

## Direct entry follow-up

The user reported the native launcher remaining visible after clicking ERP System. A host browser regression reproduced a launcher request and failure to show the dashboard. A small PageView wrapper now redirects empty/desktop entry to the first permitted curated landing before the asynchronous launcher request starts. Deep links retain native handling; incomplete setup is preserved.

The first incremental image lacked the core asset manifest and browser verification caught missing login JavaScript/CSS. It was rolled back to the verified compact image; six login assets then served successfully. The corrected build copies the existing asset tree before building the additional bundle and asserts that frappe-web, desk, login CSS and the direct-entry bundle remain mapped.

Final image: inventory-accounts@sha256:8140eaa866deb01d0607d6a73e4f73eb887910489aea4fcc3a0661eabb673f14. The default full source build includes the new bundle through hooks.py; the deployed incremental image includes only that file/hook change on the compact base, excluding unrelated pending UI changes.

Final host tests: 46 Python tests passed; the existing 25 JavaScript tests plus three new direct-entry tests passed. Exact deployed browser checks passed for demo and Company A: login, /desk, /desk/desktop, direct dashboard and Inventory links, zero launcher requests and zero browser errors. Company B's native incomplete setup was preserved. Both the compact runtime and routing fix received independent scoped source review.
