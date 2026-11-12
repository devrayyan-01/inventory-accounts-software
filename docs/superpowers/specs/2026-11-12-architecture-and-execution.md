# Architecture and execution design

Date: 12 November 2026.

## 1. Authority and scope

Confirmed: ERPNext, Docker, Pakistan pharmaceutical/surgical distribution, separate businesses with separate data/books, super admin/admin/member hierarchy, and phased delivery. The [handoff](../../reference/developer-handoff.md) contains the detailed functional requirements. This design selects the recommended implementation shape; recommendations remain labelled until the owner accepts them.

Owner clarification: initially two companies; country and province/state must be selectable. Both office-network and secure internet access are required. They may operate together against the same company databases. Selecting another country does not automatically provide that country's verified accounting/tax localisation. Network exposure is operator-controlled; ordinary company users cannot open host ports.

## 2. Architecture choice

Use a **modular monolith** for each company's business operations. Monolith describes the deployment and transaction boundary; modules describe internal organisation. They are compatible.

| Option | Advantage | Cost | Decision |
| --- | --- | --- | --- |
| Configure ERPNext only | Least custom code | Does not cover the whole requested platform and pharmaceutical policy layer | Use configuration wherever it suffices |
| ERPNext plus bounded custom modules | Shared stock/accounting transactions, clear responsibilities, manageable upgrades | Requires disciplined extensions and tests | Recommended |
| Split stock, accounting, sales, purchases into microservices | Independent deployment/scaling | Distributed consistency, retries, duplicate postings, reconciliation and infrastructure overhead | Do not introduce initially |

Container count is not the number of business services. Backend, workers, scheduler, database, Redis, and web gateway are process roles of the ERP deployment. All business modules use native ERP transactions and validation for a company.

## 3. Code and application boundaries

Proposed custom applications:

- `distribution_suite`: installed on company sites. Owns company permission profiles, distribution-specific validations, quality/recall processes, bank instrument extensions, reports and versioned configuration. Internally organise by access, inventory policy, purchasing, selling, quality, finance extensions, reporting and Pakistan integration. Create modules only when their phase needs them.
- `company_console`: installed on the administration site only. Owns company registry, provisioning job records, central memberships if selected, read-only summaries, platform audit and operational status.
- One evaluated FBR adapter, if suitable. Its boundary is company-local and its credentials are separate per company. Do not install competing adapters together.

ERPNext owns items, suppliers/customers, stock movements, accounts, ledgers, orders, receipts, deliveries, invoices and payments. Avoid duplicate ledgers or replacing native posting with custom arithmetic. Extend through supported hooks, permissions, DocTypes and APIs; document any unavoidable upstream patch with tests and an upgrade/removal plan.

The console never writes business journals directly. A company action must execute in the destination site under the appropriate actor and approval policy. Database root credentials and Docker socket access must not be available to the ordinary web application. Provisioning runs through a restricted operator job with an allowlisted interface and isolated privileges.

## 4. Company and database model

One business maps to one Frappe site/database. Branches and warehouses remain within that company's site. All companies may initially share compatible application images and infrastructure, but each has its own credentials, private files, settings, users, sequences, tax configuration and backup scope.

The administration site contains metadata and authorised summary snapshots, not a second general ledger. Include company ID, period, currency, calculation version, generated-at timestamp and refresh status on summaries. One unavailable company must not break all dashboard results.

Source basis: Frappe documents its site-per-tenant model and per-site databases. This proposed composition and privilege model are project design decisions. [Frappe sites](https://docs.frappe.io/framework/user/en/basics/sites).

Strict isolation tests include lists, direct IDs, reports, search, exports, attachments, queued jobs, print views and APIs. Separate databases alone do not guarantee isolation when application infrastructure is shared.

## 5. Docker topology

Use the official Frappe Docker custom-image workflow, pinned to a reviewed revision. Services:

| Service | Responsibility |
| --- | --- |
| Frontend/gateway | Serve assets and route approved site hostnames |
| Backend | Frappe/ERPNext HTTP and business transactions |
| Websocket | Framework realtime events |
| Short/long workers | Queued tasks using the same pinned application image |
| Scheduler | Scheduled jobs and reminders |
| MariaDB | Separate company databases and restricted database users |
| Redis | Cache/queues according to the pinned upstream configuration |
| Configurator / explicit migration job | Initial configuration and controlled schema updates |

Local and test stacks have distinct Compose project names, ports and named volumes. Never reuse another workspace project's volumes or stop its containers. Choose an available localhost port during Phase 1. Keep database/Redis ports internal by default. Treat internet exposure as a separate deployment decision.

Build one immutable application image and run the same digest for backend and worker roles. Keep secrets outside Git and out of Docker build arguments/layers. Use supported build secret mounts for private dependency access. Test backup/restore early. Never use volume deletion as a routine restart or upgrade step.

Sources: [official Docker repository](https://github.com/frappe/frappe_docker), [custom image build guidance](https://github.com/frappe/frappe_docker/blob/main/docs/02-setup/02-build-setup.md), [base service composition](https://github.com/frappe/frappe_docker/blob/main/compose.yaml). The disposable demo setup is not the production/custom-app foundation.

## 6. Version policy

Evaluate a supported ERPNext/Frappe v16 pairing first. The release page reviewed during planning listed ERPNext v16.55.0; that is an observed candidate, not a tested version lock. Record exact source commits, dependency versions, container digests, license inventory and compatibility evidence in Phase 1. A failed compatibility test requires a documented choice of another supported pairing, not a hidden downgrade or `latest` tag.

[Official releases](https://github.com/frappe/erpnext/releases).

## 7. Stock and financial consistency

Physical picking uses earliest eligible expiry. Financial valuation uses the accountant-approved engine policy. Batch values must reconcile to book inventory; label allocated valuation versus actual acquisition cost accurately.

Post stock and related GL entries through native operations. Requests must be safe against duplicate submissions, retries and concurrent allocation. No permission bypass for background jobs. Preserve return, reversal and correction references. Lock closed periods. Reconcile inventory/AR/AP to the general ledger at every relevant milestone.

External FBR/bank calls cannot be treated as part of a local database transaction. Track durable attempts and uncertain outcomes, reconcile before retry, and avoid duplicate internal posting. Issuing an internal payment instruction does not execute a bank transfer.

## 8. Interfaces between applications

Specify these contracts before implementation in Phase 2; version the API and verify permission rules:

- Company registry: stable platform company ID, approved site mapping, lifecycle state and non-secret operational metadata.
- Company summary: authenticated read, date/currency scope, server-computed totals, generation time and error/freshness status.
- Provisioning request: operation ID, approved company profile, desired application version and state; no client-selected command or arbitrary host/database path.
- Provisioning result: state, successful steps, safe failure reason and recovery action. Retries reuse the operation ID.
- Company access: identity-to-company membership plus local permission checks. Client company IDs never establish access.

Whether central login uses SSO is a discovery decision. Do not manufacture a custom token protocol before evaluating native supported identity integration.

## 9. Best execution method

Use short, complete business flows within ordered phases. One primary implementer owns shared posting, tenancy and migration code at a time. Use independent reviewers for security/accounting changes and task-scoped subagents for independent work once the relevant phase plan is approved and execution begins. A reviewer verifies both the requirements and connected code, not just the diff.

Sequence per task: read the spec and pinned source; define observable acceptance; write a meaningful failing test for business logic; implement the smallest compatible change; run affected tests and reconciliation; review; fix findings; inspect staged scope/secrets; commit and push to the agreed remote. Configuration/document-only work uses direct validation rather than artificial failing tests.

Work in an isolated feature branch/worktree for code. Maintain a task ledger so resumed sessions do not repeat completed tasks. Parallelise disjoint reports/docs or isolated review only after shared interfaces are stable. Do not have multiple agents modify the same posting or permission module concurrently.

At each phase, demonstrate the working outcome and record evidence. Ask for business inputs when they affect the next work; do not repeatedly request approval for routine authorised tasks. New visual style requires the owner's choice; production release requires a concrete deployment review.

## 10. Planning granularity

The complete plan maps the entire handoff to phases and acceptance evidence. Phase 1 has a task-level execution plan now. Later phases receive source-specific test/code instructions immediately before execution, after the earlier phase establishes actual APIs, versions and gaps. This prevents guessed file names or untested ERP hooks from being treated as implementation facts.

No estimates are commitments until company/user/transaction scale and the conditional modules are agreed. Progress is measured by accepted outcomes, not generated file count.
