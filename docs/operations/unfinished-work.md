# Requested work still unfinished

This checklist reconciles the owner's requests, the phase plan, current source changes and recorded acceptance evidence. Native ERP forms being available does not mean the complete business workflow has been configured or verified. Items below are pending unless explicitly marked otherwise. Historical plans that still prescribe a company launcher are superseded by direct company URLs and separate production hosting.

## Current delivery

- Launcher removal: implemented in this milestone; see [direct-login evidence](../evidence/direct-login.md).
- Company A/B already have separate local sites, databases, files and sign-ins. Separate production hosting has not been provisioned.
- Native purchasing, selling, stock and accounting have a reconciled synthetic baseline. This is not acceptance of every requested business case.

## Latest UI changes prepared but awaiting final release/verification

- Comments: standard caret inset; Enter posts, Shift+Enter inserts a line; independent View comments / Close comments control; hide Publish/Unpublish actions; native @mentions. Candidate checks exist, but the latest code is not included in the launcher-only release.
- Brighter semantic chart colours, green profit/red loss including changing values, and restrained chart-only glow. Candidate checks exist; release pending.
- Keep the secondary sidebar open when following sub-items, and align Refresh with header actions. Candidate checks exist; release pending.
- Earlier Back-on-right and shorter scrollbar changes are in the inherited running image; reconcile their source/evidence into a verified milestone with the remaining UI work.
- Final shared-UI sweep: Slate logo colouring, Orange accents, readable theme text, page-tab highlighting, checkboxes/filters, company logo save/clear and live propagation, form-section styling, comment/dialog spacing, and sidebar/profile/sign-out alignment. Some fixes and tests exist; confirm the exact deployed build across themes and non-Administrator users before closing these requests.
- Product images, unique product tag colours, sidebar separators and parent-child lines have earlier evidence. Include regression coverage when releasing the pending navigation changes.

## Company and permission behaviour

- Company settings must open only the current company's settings, without a company list/create-another-company workflow for clients.
- Remove redundant cross-company selectors from reports and enforce the current company on the server, including direct API requests. Keep useful warehouse/date/customer filters.
- Ctrl+K/search must show only permitted records in the current site. The old request to expose other accounting companies in Demo search is superseded by independent company deployments.
- Preserve the additional `company 1` record created inside Demo. It is not an isolated site; any transfer to its own installation needs a migration decision and reconciliation, not deletion.
- Provider-only Super Admin, least-privilege Company Admin and Member roles; guarded user management and approval permissions.
- Server-enforced enabled-feature profiles: client users cannot regain hidden/unpurchased modules through URLs, APIs, searches, exports or jobs.
- Provider oversight dashboard across separately hosted companies, with authorised summaries, audit/backup/health status and explicit unavailable/stale-site indicators.
- Complete Company B onboarding with real business details; collect users, warehouses, countries/provinces and business policies.

## Real-time behaviour and audit

- Release and verify the pending list-update/subscription fixes, navigation recovery, reconnect/hidden-tab catch-up and permission revocation.
- Verify submitted and cancelled transactions update dashboard totals, inventory, outstanding amounts and relevant open reports without overwriting dirty forms.
- Define refresh behaviour for prepared report snapshots and custom widgets; these are not automatically covered by standard report refresh.
- Finish the security audit: boot/navigation, attachments/files, reports/exports, role boundaries, jobs and restore coverage. Validate the socket availability lead before calling it a vulnerability.
- Finish report visibility-condition, selected-marker and tree-refresh-during-search regressions. A broad 'all bugs fixed' claim is not justified.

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

- Payroll/HR remains deferred by the owner.
- Separate frontend/Next.js app remains superseded by the native Desk approach.
- Company launcher, username-based cross-host routing and public automatic company creation are superseded by direct URLs and separate hosting.
- Always-visible scrollbar handles are superseded by hover visibility; glowing button/tab borders remain excluded. Soft chart glow is a separate approved request.

Source evidence: [phase status](../evidence/phase-status.md), [full plan](../superpowers/plans/2026-11-12-complete-project-plan.md), and the pending functional-live audit working document. Complete Phase 2 access controls before treating Administrator-only demonstrations as client-ready delivery.
