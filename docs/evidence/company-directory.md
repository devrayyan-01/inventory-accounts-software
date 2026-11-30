# Company launcher verification

Verified on 30 November 2026 at `http://localhost:8090/`. The local frontend layer is `inventory-accounts@sha256:ee5c9d9212b5cdf62115c1090383ae9e714052de81db03d9a1c2d2b46440fc27`. The preceding frontend image is `inventory-accounts@sha256:49ba605f79516ac9aa65e17b45ed88301d7ba33c1e7c5cc15f77de4cd31a6c7c`. The rollout recreated the frontend only. The existing backend, MariaDB and Redis containers stayed in use.

- Eighteen site creation, directory and Compose checks passed. The directory checks cover duplicate rejection, installation failure, login readiness, preservation of existing entries, and retrying publication after a temporary failure.
- The public directory and its fallback returned HTTP 200. Browser checks at 390, 800 and 1440 pixels passed. Savtech and Company B cards opened their own login pages with no browser exceptions. Direct login pages returned HTTP 200 for Company A, Company B, Demo and Acceptance.
- A logged-out operator request required authentication. After operator sign-in, the form created one synthetic site and returned HTTP 201. Its card appeared immediately and its native Administrator password worked. The five sites had distinct database names, database users and file directories. The synthetic site was archived and its card removed.
- Graphify indexed only the matching source and test files. The AST graph contains 73 nodes and 133 edges.

See the [local operator runbook](../operations/company-directory.md). This is a local development rollout. The launcher and its provisioning service live on the same workstation as the application.
