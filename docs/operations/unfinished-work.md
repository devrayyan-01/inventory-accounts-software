# Requested work still unfinished

This checklist reconciles the owner's requests, the phase plan, current source changes and recorded acceptance evidence. Native ERP forms being available does not mean the complete business workflow has been configured or verified. Items below are pending unless explicitly marked otherwise. Historical plans that still prescribe a company launcher are superseded by direct company URLs and separate production hosting.

## Current delivery

- Launcher removal: implemented in this milestone; see [direct-login evidence](../evidence/direct-login.md).
- Company A/B already have separate local sites, databases, files and sign-ins. Separate production hosting has not been provisioned.
- Native purchasing, selling, stock and accounting have a reconciled synthetic baseline. This is not acceptance of every requested business case.

## Completed local checkpoint — 20 November 2026

Evidence and exact image: [local readiness](../evidence/local-readiness-2026-11-20.md).

- [x] Native comments: aligned caret, Enter/Shift+Enter, independent View/Close control, mention selection, removed publication actions.
- [x] Semantic chart colours, green profit/red loss and chart-only glow; actual rendered Demo bars checked after animation.
- [x] Shared navigation, secondary folders, right-side Back/Refresh alignment, product images/tags and flat tabs; preserve repaired sidebar order and saved logos, remove only the logo/collapse divider, add the requested small workspace gap.
- [x] Eight light/dark palette checks, Slate logo persistence, native checkbox/report filters, company logo save/clear/live propagation and themed section headings. Remaining non-Administrator business UI coverage belongs to the client-profile rollout.
- [x] Company B native onboarding with explicitly labelled test settings; no real business opening transactions.
- [x] Current-company settings shortcut, hidden report company selectors, server company boundary for curated reports and native receivable/payable summaries. Saved-report/file guards added; see their coverage limits in the evidence.
- [x] Live native list/report/tree/dashboard recovery and dirty-form protection; real submit/cancel payment reflected in a second browser.
- [x] Limited opt-in access fixture plus guarded member APIs; native session/API-key revocation and cleanup verified. This is not the full client capability matrix.
- [x] Native partial receipts, multi-batch FEFO, returns, quarantine transfer, traceability and quantity reconciliation; opt-in outbound shelf-life/quarantine validation.
- [x] Native pack conversion, zero-value bonus units, supplier return/debit note, partial delivery/backorder and customer return/credit note reconciled in rollback-only tests. Physical returns and financial notes still need operational matching controls.

## Company and permission behaviour

- Complete native list/search/create controls for client Company access, beyond the verified direct settings shortcut and query-report boundary.
- Ctrl+K/search must show only permitted records in the current site. The old request to expose other accounting companies in Demo search is superseded by independent company deployments.
- Preserve the additional `company 1` record created inside Demo. It is not an isolated site; any transfer to its own installation needs a migration decision and reconciliation, not deletion.
- Provider-only Super Admin, least-privilege Company Admin and Member roles; guarded user management and approval permissions.
- Server-enforced enabled-feature profiles: client users cannot regain hidden/unpurchased modules through URLs, APIs, searches, exports or jobs.
- Replace Company B's labelled test settings with real business details later; collect users, warehouses, countries/provinces and business policies.

## Real-time behaviour and audit

- Extend the verified live-update baseline to remaining business workflows and final non-Administrator profiles; inventory and accounting calculations remain native and transaction-driven.
- Define refresh behaviour for prepared report snapshots and custom widgets; these are not automatically covered by standard report refresh.
- Finish the security audit: boot/navigation, attachments/files, reports/exports, role boundaries, jobs and restore coverage. Validate the socket availability lead before calling it a vulnerability.
- Report visibility/selected-marker regressions and tree refresh during search are now verified; report denial/revisit recovery also passed. See [21 November recovery checkpoint](../evidence/production-readiness/recovery-checkpoint.md). Full staff-workflow coverage remains open.
- Upgrade the pinned Frappe vendor version to include the maintained email authorization correction; see [vendor update requirement](../evidence/production-readiness/vendor-update-required.md).

## Business workflows and acceptance still required

- Masters/openings: selectable location, products/manufacturers, pack/unit conversions, price policies, opening stock by batch/expiry, opening capital/GL and customer/supplier balances.
- Purchases: orders, partial receipts/GRN, batches and minimum shelf life, bonus units, landed costs, invoice matching, supplier returns/debit notes and claims.
- Sales: quotations/orders, partial deliveries/backorders and challans, delivery proof/status, multi-batch FEFO, credit/discount approvals, returns/credit notes and allocated collections.
- Inventory: multiple warehouses, transfers/counts, reorder and expiry alerts, quarantine, damaged/expired disposition, recalls and traceability; validate batch quantity/value reports and concurrent last-unit allocation.
- Finance: accountant-approved opening imports/policies, expenses/capital, receivables/payables, cheque/pay-order preparation and lifecycle, bank reconciliation/duplicate imports, period closing/corrections. Actual bank execution needs a separate integration.
- Reports: full trial balance, balance sheet, profit/loss, cash flow, ageing, margins, sales/purchases and batch/expiry reconciliation; historical date behaviour, cost visibility, authorised print/export and final invoice/challan formats.
- Pakistan localisation: applicable tax/licensing requirements, invoice formats and FBR integration/sandbox acceptance where applicable. Country/province selectors alone do not establish statutory support.
- Operational dashboards: low inventory, near expiry, pending deliveries/approvals and relevant quick actions.

## Production and rollout

- Separate hosting per company, company-specific domains and HTTPS. Current Docker deployment is local and shared; no VPS purchase or production migration has occurred.
- Office-only and internet access configuration; sizing/load checks, monitoring, update/rollback procedures, off-server backups and restore drills. Agree downtime and data-loss targets.
- Company-data migration, accountant reconciliation, user training, pilot acceptance and post-launch stabilisation.

## Deferred or superseded

- Provider oversight dashboard is deferred by the owner (20 November): use each company's direct URL and separate sign-in. Keep each site's operational dashboard and System Administration.
- Payroll/HR remains deferred by the owner.
- Separate frontend/Next.js app remains superseded by the native Desk approach.
- Company launcher, username-based cross-host routing and public automatic company creation are superseded by direct URLs and separate hosting.
- Always-visible scrollbar handles are superseded by hover visibility; glowing button/tab borders remain excluded. Soft chart glow is a separate approved request.

Source evidence: [phase status](../evidence/phase-status.md), [full plan](../superpowers/plans/2026-11-12-complete-project-plan.md), and the pending functional-live audit working document. Complete Phase 2 access controls before treating Administrator-only demonstrations as client-ready delivery.
