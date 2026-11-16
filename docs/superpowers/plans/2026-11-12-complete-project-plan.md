# Inventory Accounts Software — Complete Phased Project Plan

> **For agentic workers:** Use `subagent-driven-development` for approved independent implementation tasks, or `executing-plans` for sequential execution. Read the specification and the current phase's task plan first. Checkboxes record evidence-backed completion, not intent.

**Goal:** Deliver a Docker-based ERPNext distribution and accounting system for two initial independent companies, with granular permissions, batch/expiry stock, full agreed finance workflows and central super-admin monitoring.

**Architecture:** Modular monolith per company using native ERPNext stock/accounting transactions. Separate company sites/databases and a separate administration app/site. Modules divide business responsibilities; Docker services divide runtime process responsibilities.

**Tech stack:** ERPNext/Frappe, Python, MariaDB, Redis, native Desk, Vue/Frappe UI for custom interfaces, official Frappe Docker custom images and Compose, Linux containers.

**Spec:** [Architecture and execution](../specs/2026-11-12-architecture-and-execution.md) and [detailed developer handoff](../../reference/developer-handoff.md).

## Global constraints

- ERPNext and Docker are selected by the owner; do not reopen repository selection without a concrete technical blocker.
- Initially two independent businesses, with separate data and books.
- Country and province/state selectable per company; Pakistan is the initial localisation. Other countries need separately verified tax/localisation support.
- Support office-network and secure internet access, separately or together, against the same authoritative company database. Offline multi-server synchronisation is not implied.
- Super admin, company admin and member hierarchy; company admins cannot grant platform authority.
- Do not replace native stock or financial ledgers.
- All stock/accounting/access effects must be checked on the server, including custom APIs and jobs.
- Every new visual direction requires owner choice before applying it.
- No secrets, production exports, databases or private customer documents in Git.
- Preserve unrelated projects and Docker workloads; unique project names, volumes and ports.
- Every milestone includes relevant tests, review, a focused commit, a push to the approved private remote, and checked project-memory updates.
- Create the project Graphify source graph at the first substantive code milestone and refresh after structural changes; exclude secrets, dependencies and generated data.
- Exact releases, hosting size, recovery targets and schedules require evidence; no unverified production claims.

## 1. Current state and authorisation

The owner approved starting the project, selected ERPNext/Docker, requested this complete phased plan, confirmed the folder name and company separation, and requested creation of private `devrayyan-01/inventory-accounts-software`. Architecture and execution recommendations are presented for review in this planning milestone. Business software implementation starts with Phase 1 after this plan is accepted; existing approvals are carried forward.

Phase 0 covers the project folder, Git, memory, copied handoff, plans and environment inspection. Actual phase status must be recorded in `docs/evidence/phase-status.md`.

## 2. Phase overview

| Phase | Outcome | Depends on | Demonstration / exit gate |
| --- | --- | --- | --- |
| 0 | Project and agreed phased design | Owner request | Documents, decision register, private repo, verified setup |
| 1 | Reproducible Docker foundation | 0 | Custom apps supported; synthetic sites start, persist, back up and restore |
| 2 | Company isolation and access | 1 | Two companies plus administration site; permission leakage tests pass |
| 3 | Masters, units and opening books | 2 | Correct opening stock/AR/AP/GL and selectable company location |
| 4 | Complete purchase-to-payment and sale-to-collection flow | 3 | Balanced numerical end-to-end demonstration with batch/expiry |
| 5 | Distribution exceptions and pharmaceutical quality | 4 | Returns, transfers, counts, claims, quarantine and recall reconcile |
| 6 | Financial breadth and statements | 4, selected 5 flows | Payments/instruments, assets, capital, reconciliation and close validated |
| 7 | Pakistan localisation and FBR | 4, 6, confirmed tax setup | Relevant sandbox scenarios and uncertain-result recovery pass |
| 8 | Central dashboard, usability and final documents | 2, 5, 6, 7 | Accurate permitted reports, stale-site handling, approved UI/prints |
| 9 | Office/internet deployment and operational hardening | 1–8 | Both access modes tested; load, backups, upgrade/recovery evidence |
| 10 | Migration, training and pilot go-live | 9 | Accountant/owner acceptance, reconciled migration, restore rehearsal |
| 11 | Stabilisation and agreed extensions | 10 | Production findings closed; separately scoped additions |

Build accounting with operational transactions from Phase 4 onward. Phase 6 expands coverage rather than introducing ledger correctness late. Establish security and backup basics in Phase 1/2, then deepen them in Phase 9.

Owner update, 13 November 2026: customise the existing ERPNext Desk early alongside Phase 2; keep all native modules and submenus instead of replacing them with six tabs. The separate frontend preview was removed. Use native components, floating theme/search controls, a slim collapsible sidebar, company logos and the approved Trivio style. Company Settings belongs inside System Administration. Only provider staff receive platform super-admin access; client admins manage their own users within a provider-controlled feature profile. Phase 2 must enforce enabled features on the server as well as in navigation. See [native Desk design](../../design/simplified-navigation.md). Phase 8 remains final report/dashboard/print refinement.

## 3. Recommended repository structure

These are planned ownership paths. Create source/configuration files only when their phase needs them; the planning milestone contains documentation and memory only.

```text
Inventory Accounts Software/
  README.md
  AGENTS.md
  Memory/
  docs/
    reference/developer-handoff.md
    decisions/decision-register.md
    superpowers/specs/
    superpowers/plans/
    evidence/
    operations/
  deploy/
    compose.yaml
    compose.local.yaml
    compose.test.yaml
    compose.office.yaml
    compose.internet.yaml
    versions.lock.json
    apps.json
    .env.example
  apps/
    distribution_suite/
    company_console/
  scripts/
    environment/
    validation/
    backup/
    migration/
  tests/
    acceptance/
    fixtures/synthetic/
  graphify-out/
```

Deploy files adapt pinned upstream resources. Version lock stores public refs/digests and compatibility evidence, not credentials. Secret values live outside tracked files; generated Compose output can contain expanded secrets and must not be committed. Graphify outputs follow project privacy and repository policies.

## 4. Phase 0 — project setup and design

- [ ] Create the requested direct-child folder and initialise standard project memory.
- [ ] Initialise independent Git, copy the original handoff, and record ERPNext/Docker selection.
- [ ] Record separate businesses, initial two companies, configurable locations and both access modes.
- [ ] Save architecture, phased plan, Phase 1 task plan and outstanding decisions.
- [ ] Verify Docker client/engine and Compose availability without changing existing containers.
- [ ] Review requirements coverage and documentation links; inspect staged scope and secrets.
- [ ] Create the authorised private GitHub repository and push the verified planning milestone.

Completion evidence: repository URLs/commit IDs, file and memory checks, environment version evidence. Actual app startup is not part of this phase.

## 5. Phase 1 — Docker and compatibility foundation

Use [Phase 1 task plan](2026-11-12-phase-01-docker-foundation.md).

Deliverables: pinned upstream source/image/dependency versions, project-scoped Compose configuration, custom-app-capable image workflow, synthetic two-company evaluation sites, test environment isolation, backup/restore proof and operator commands.

- [ ] Inspect supported upstream releases and resolve a tested compatible ERPNext/Frappe pairing.
- [ ] Build/adapt the official production-capable custom image composition.
- [ ] Start an isolated local environment with generated credentials outside Git.
- [ ] Prove installed application versions, healthy worker/scheduler behaviour and persistence through restart.
- [ ] Run synthetic native purchasing/sales/accounting smoke checks.
- [ ] Restore a database and private-file backup to an isolated site.
- [ ] Record limitations, measurements and exact reproduction commands.

Exit: another clean environment can reproduce the installation using the lock and instructions; no other project resources are changed. Do not count an upstream disposable demo as completion.

## 6. Phase 2 — company lifecycle, identity and permissions

Planned files: `apps/company_console/company_console/`, `apps/distribution_suite/distribution_suite/access/`, `tests/acceptance/company_isolation/`, and `docs/operations/company-lifecycle.md`. Native DocType-generated paths are fixed in the phase task plan after source inspection.

- [ ] Define company registry and lifecycle states: provisioning, setup, active, restricted, archived and failed.
- [ ] Create two independent company sites/databases and a separate admin site.
- [ ] Choose supported central identity/SSO or separate company login after owner workflow review.
- [ ] Map super admin, company admin and member profiles to least-privilege native permissions.
- [ ] Implement read/create/edit/submit/approve/reverse/import/export/print/cost-visibility rights.
- [ ] Restrict warehouse/branch access and monetary approvals; prevent self-elevation.
- [ ] Implement membership revocation and audited platform access.
- [ ] Design provisioning with allowlisted operations, restricted operator execution and retryable state.
- [ ] Verify URL/Host routing, private files, reports, searches, exports, prints and background jobs cannot leak company data.

Exit demo: the same person has different permissions in companies A and B; forbidden actions fail via both UI and API. Company A cannot retrieve any company B test record. Cover handoff AT-01, AT-02 and AT-03. Company administration must not expose arbitrary code execution or host provisioning credentials.

## 7. Phase 3 — master data, location and opening migration

Planned ownership: `distribution_suite/setup/`, versioned fixtures/customisations, `scripts/migration/`, synthetic import fixtures and `docs/operations/opening-balances.md`.

- [ ] Provide company country and province/state selection with country-dependent options and validated address data.
- [ ] Keep tax/localisation capability explicit; selecting a country does not imply statutory support for that country.
- [ ] Configure accounts, fiscal years, PKR defaults, warehouses, cost centres, banks and numbering.
- [ ] Configure customers, suppliers/principals, products, units and pack conversion precision.
- [ ] Record manufacture/batch/expiry and appropriate surgical serial/warranty fields.
- [ ] Agree inventory valuation, bonus costing and customer shelf-life policy using examples.
- [ ] Implement validated imports with row-level errors and duplicate-safe retry.
- [ ] Import synthetic opening stock, outstanding invoices, advances and other GL balances.
- [ ] Reconcile inventory-to-GL, AR/AP-to-GL and opening trial balance without duplicate control-account entries.

Exit: a balanced company with independently traceable opening stock and outstanding customer/supplier invoices. Cover AT-16 and AT-21. Preserve history when unit definitions or batch metadata change.

## 8. Phase 4 — first complete trading workflow

Planned ownership: native buying/selling configuration, `distribution_suite/purchasing/`, `distribution_suite/selling/`, `distribution_suite/inventory_policy/`, acceptance tests and print fixtures.

- [ ] Demonstrate purchase request/quotation/order, partial receipt and supplier invoice matching.
- [ ] Capture paid/bonus quantities, batch/expiry, rejected goods, freight and landed costs.
- [ ] Demonstrate quotation/order, credit checks, reservations and earliest eligible expiry picking.
- [ ] Support partial delivery, backorders, challans, invoicing and applicable issue-date rules.
- [ ] Record partial customer collections, supplier payments, advances and allocations.
- [ ] Verify orders do not double as ledger postings and receipt/delivery/invoice stock effects are not duplicated.
- [ ] Protect concurrent allocation and repeated posting requests.
- [ ] Generate transaction-linked stock reports and ledgers.
- [ ] Execute the handoff's PKR 20,000 capital / 100-unit purchase / 30-unit sale example and reconcile every report.

Exit: live synthetic demonstration from purchase to settled/partly settled invoices; expected bank PKR 18,000, stock PKR 7,000, AR PKR 2,500, AP PKR 6,000 and profit PKR 1,500. Cover AT-04–09 and AT-13. This is the first business acceptance milestone.

## 9. Phase 5 — returns, quality and stock exceptions

Planned ownership: `distribution_suite/quality/`, inventory policy and principal-claim DocTypes/reports.

- [ ] Separate customer return receipt, quality release and financial credit decisions.
- [ ] Track supplier returns, expiry-return windows, replacement goods and principal claims through actual settlement.
- [ ] Implement warehouse dispatch/transit/receipt and count variance approval.
- [ ] Block expired, recalled, quarantine and otherwise ineligible stock for UI/API/import paths.
- [ ] Implement configurable near-expiry alerts with authorised recipients.
- [ ] Implement approved stock write-off/destruction evidence and appropriate postings.
- [ ] Track temperature exceptions for applicable products; determine sensor integrations separately.
- [ ] Implement recall notice, affected stock block, recipient trace, recovery reconciliation and final disposition.
- [ ] Verify serial/batch history through receipt, transfer, sale, return and disposal.

Exit: mock recall identifies every recipient and accounts for recovered/remaining quantities; a returned item cannot become saleable without release. Cover AT-06, AT-10, AT-11 and AT-12.

## 10. Phase 6 — complete agreed finance workflows

Planned ownership: native accounting/asset configuration, `distribution_suite/finance_extensions/`, instrument registers and reconciliation tests.

- [ ] Agree chart of accounts and journal/control-account restrictions with the accountant.
- [ ] Complete general/party ledgers, trial balance, cash/bank books, receivable/payable ageing and statements.
- [ ] Implement internal payment orders separately from bank pay orders and cheques.
- [ ] Track requested/issued/delivered/settled/cancelled/refunded instrument states and bank charges without double payment.
- [ ] Support bank-statement import, duplicate detection, matching, exceptions and reviewed reconciliation.
- [ ] Configure capital/drawings, loans, expenses, recurring entries, accruals and prepayments.
- [ ] Configure assets/depreciation/disposal and foreign currency if confirmed in scope.
- [ ] Produce P&L/income statement, balance sheet, cash flow and equity movements with drill-down.
- [ ] Implement period locks, controlled reopening, corrections and stock valuation reconciliation.
- [ ] Demonstrate historical as-of reporting and cost/financial-data export permissions.

Exit: accountant-reviewed expected postings and financial reports, with no unexplained inventory/AR/AP control differences. Cover AT-15, AT-17 and AT-18. Group consolidation remains a separately defined feature; ordinary cross-company summaries are included in Phase 8.

## 11. Phase 7 — Pakistan localisation and digital invoicing

Planned ownership: `distribution_suite/pakistan/` or one vetted adapter, integration tests and non-secret scenario fixtures.

- [ ] Confirm applicable registrations, tax/withholding scenarios and integrator arrangement per company.
- [ ] Configure effective-dated classifications and HS/UOM/reference data.
- [ ] Evaluate the handoff's FBR adapter candidates for supported version, license, secret handling, test coverage and correction logic.
- [ ] Choose one adapter or implement a bounded connector if neither satisfies the acceptance cases.
- [ ] Separate sandbox/production settings and tokens per company.
- [ ] Specify posting/submission/acknowledgement states and the legally appropriate issue sequence.
- [ ] Handle rejection, uncertain timeout, duplicate risk, status reconciliation and supported corrections.
- [ ] Produce required identifiers/verification fields and integration exception reports.
- [ ] Run applicable sandbox scenarios and retain redacted evidence.

Exit: accepted sandbox results and recoverable failure paths for the agreed scenarios; production activation waits for actual onboarding and release authorisation. Cover AT-14 and relevant AT-13/21. Country/province configuration is general; verified statutory integrations are specific to the supported localisation.

## 12. Phase 8 — dashboards, reports, user experience and documents

Planned ownership: `distribution_suite/reporting/`, `company_console` summary endpoints/UI, versioned print formats and browser tests.

- [ ] Build company dashboards with role-appropriate stock, sales, AR/AP, expiry and approval widgets.
- [ ] Build central company-wise summaries with timestamps, currency/period scope and failed/stale-company indicators.
- [ ] Provide authorised drill-down and audit platform access.
- [ ] Complete item/warehouse/batch/expiry/principal value reports and label their cost basis.
- [ ] Provide purchase/sales registers, unbilled movements, claims, recall, instruments and control reports.
- [ ] Present visual style previews and apply the owner's selected style.
- [ ] Test fast keyboard/barcode entry, accessible controls, company visibility, loading/errors and duplicate-submit prevention.
- [ ] Finalise company-specific quotation/order/receipt/challan/invoice/return/payment/statement templates.
- [ ] Verify PDF/print/export permissions and cancelled/amended/reprint identification.

Exit: each handoff report category has a tested report or documented accepted scope decision. Compare dashboard totals to source reports and handle a deliberately unavailable company. Cover AT-19 and UI/API permissions.

## 13. Phase 9 — office/internet modes and operational hardening

Planned files: `deploy/compose.office.yaml`, `deploy/compose.internet.yaml`, `docs/operations/access-modes.md`, backup/upgrade runbooks and performance evidence.

- [ ] Office mode: bind gateway to the approved LAN interface/address, restrict firewall access, define LAN naming and secure authentication.
- [ ] Internet mode: configure domain, TLS, gateway, privileged MFA, rate limits and authorised access; keep database/cache private.
- [ ] Combined mode: route office and remote users to the same authoritative system; validate session/hostname behaviour.
- [ ] Make mode selection an operator-controlled deployment configuration with a status screen, not an unprivileged company toggle that opens network ports.
- [ ] Explain that Internet mode needs a reachable host/domain/network arrangement; software alone cannot bypass office firewall/ISP constraints.
- [ ] Measure representative concurrency, posting, search/report performance and queue backlog for both initial companies.
- [ ] Agree and prove recovery targets; test encrypted off-server backups and file/key recovery.
- [ ] Rehearse migrations/upgrades and data-safe recovery; verify all tenants on each release.
- [ ] Review dependency/secret handling, audit retention, session revocation and sensitive exports.
- [ ] Document monitoring, incident response and operational ownership.

Exit: agreed access modes and measured workload pass; restoration and upgrade recovery are demonstrated. Cover AT-20/22. Switching modes does not create divergent databases. Offline synchronisation would require a separate project decision.

## 14. Phase 10 — migration, training and pilot

- [ ] Collect approved master/opening data with an agreed cutover date.
- [ ] Rehearse imports in staging; deliver error and reconciliation reports.
- [ ] Confirm country/province details and tax configuration for each live company.
- [ ] Train each user role on normal flows, returns, corrections, recalls and failed integrations.
- [ ] Run all applicable AT-01–22 scenarios with evidence and accountant/owner acceptance.
- [ ] Prepare exact release target, image versions, backup, migration, rollback/recovery and monitoring plan.
- [ ] Obtain production release approval for that concrete deployment.
- [ ] Pilot one company, reconcile daily, then activate the second company after the pilot criteria pass.

Exit: reconciled live openings, accepted reports, working access, restoration evidence, trained operators and recorded support ownership. Do not mark a failed acceptance scenario complete because a deadline was reached.

## 15. Phase 11 — stabilisation and additional modules

Reconcile production exceptions, monitor stock/AR/AP/GL and integration failures, and close observed defects. Review requests for tenders, commission schemes, import/LC, consignment, payroll, retail POS, offline mobile, customer portals or formal consolidation as explicit additions with their own design, tests and estimates. Existing required handoff features must not be reclassified as optional to finish early.

## 16. Execution and checkpoint contract

For each phase, create a source-specific implementation plan with exact file ownership, interfaces, executable test commands and expected outcomes. Decompose into independently reviewable tasks. Do not write guessed implementation code for uninspected upstream internals.

Each task ends with:

1. Requirement/acceptance mapping and meaningful test evidence.
2. Scope/secret review of staged changes.
3. Independent review for finance/security or significant custom behaviour.
4. Focused commit and push to the approved private repository.
5. Checked updates to affected Memory notes and phase status.
6. Graphify refresh when the intended source corpus materially changes.

Use one active implementer for shared code. Delegate disjoint tasks or reviews only with explicit file ownership and applicable skill authorisation. Resume the same implementer for findings. Parallel work must not modify the same schemas or migrations concurrently.

Questions are asked at the dependency boundary: before a choice changes data meaning, access, compliance, UI direction or release risk. Routine implementation choices stay with the implementer and are documented. A phase demonstration is a useful review point, not a request to re-authorise every already agreed task.

## 17. Requirements coverage

| Handoff sections | Main delivery phases |
| --- | --- |
| 1–3 purpose, requirements, scope | 0 and all phase scope reviews |
| 4 repository alternatives | Resolved: owner chose ERPNext; FBR add-on evaluation in 7 |
| 5 stack | 1 and 9 |
| 6–7 company isolation and roles | 2 |
| 8–9 openings and master data | 3 and 10 |
| 10 inventory rules and valuation | 3–5 |
| 11–12 purchases/sales/challans | 4 |
| 13–15 returns, stock exceptions, recall | 5 |
| 16–17 accounting, payments, instruments | 4 and 6 |
| 18 reports | 4, 6, 7, 8 |
| 19 dashboards | 8 |
| 20 Pakistan | 3 location configuration; 7 verified localisation |
| 21–22 lifecycle, automation, data interfaces | 2 and each domain phase |
| 23 security, backups, operations | 1, 2, 9 |
| 24 UI/print | 4 provisional functional documents; 8 approved final style |
| 25 migration | 3 tools; 10 rollout |
| 26 acceptance tests | Distributed phases, full applicable suite in 10 |
| 27 delivery | This plan supersedes preliminary numbering |
| 28 questions | Decision register and phase dependency checkpoints |
| 29 recommendation | ERPNext selected; documented evidence limits continue |

## 18. Evidence required to call the project complete

All required scope has passed acceptance; two company boundaries are proven; stock and books reconcile; selected access modes work; the applicable Pakistan integration is approved and verified; the owner/accountant accept openings and statements; backups restore; updates have a recovery path; source and documentation are pushed; known limitations and operational ownership are explicit. A running login screen alone is not completion.

Owner clarification, 16 November 2026: the initial companies are independent businesses at different locations, not branches. Use separate sign-ins initially. The current six-section native interface supersedes the earlier keep-all-submenus instruction. Continue Phase 2 with 2026-11-16-phase-02-access-foundation.md; full server permission enforcement and provider console remain unimplemented.
