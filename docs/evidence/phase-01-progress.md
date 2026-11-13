# Phase 1 execution ledger

Plan: docs/superpowers/plans/2026-11-12-phase-01-docker-foundation.md

- [x] Isolated worktree on feat/phase-01-docker; original main preserved.
- [x] Reviewed pinned upstream Compose, layered build, entrypoints and licenses.
- [x] Source declarations: ERPNext 16.55.0 requires Frappe >=16.55,<17;
  Frappe 16.56.0 requires Python >=3.14,<3.15 and Node >=24.
- [x] Docker disk-space blocker resolved through separately authorised maintenance.
- [x] Build and record actual runtime compatibility.
- [x] Create isolated sites and generate/install custom app.
- [x] Run and reconcile the native accounting scenario and native reports.
- [x] Verify persistence, private attachment and isolated backup restore.
- [x] Graphify custom source: 43 nodes / 40 edges, AST-only, no semantic backend.
- [x] Independent review fixes and checked project memory.
- Git milestone and remote state are verified from Git at handoff.

Milestone `337c070` was committed after all 28 host tests, deployed Desk/browser,
native report/balance, cross-site session and rollback checks. Staged review
covered 71 files, parsed 23 Python files and checked 21 Markdown files; none of
the six local credential values or private-key markers appeared in the staged
content. Push to `origin/feat/phase-01-docker` succeeded. Main remains preserved.

Ruling: sequential foundation work remains with one implementer; the independent
native acceptance scenario can be authored against pinned source while images build.
Payroll/HR remains deferred. No new production exposure or business data is authorised.

Boundary review: Task 1 source/image contract feeds Tasks 2–5; candidate runtime
versions remain unverified until execution. Task 2 services and secret paths feed
site creation. Task 3 custom image feeds tests and restoration. Task 4 reconciled
state feeds Task 5 backup verification. No task is complete merely from static validation.

Ruling: the owner configured Company A through the UI. Preserve it and run the
synthetic baseline only on acceptance.localhost, a third separate site/database
behind the same development gateway. Reserve the separate test Compose project
for restore.localhost so restoration exercises independent storage and credentials.

Evidence: native scenario, Trial Balance, P&L, Balance Sheet and Stock Ledger pass;
restore completed in 120.36 seconds; post-restart balances, 70-unit batch stock,
private-file/encryption probe and installed-app versions pass. Restored login and
authenticated file access pass; anonymous private-file access returns 403.

Independent review fixed the acceptance import path, read-only mounts, bank
reference requirements, unsafe browser error diagnostics and verification of
extra documents/full GL roots. Final review requested a broader empty-target
restore guard; it now rejects selected business masters/drafts, attachments,
extra users and API keys before mutation. Independent re-review passed and all
28 host tests passed. This guard is for the prescribed fresh evaluation target,
not a universal proof that every ERPNext DocType is empty. Restored balances also
passed again after native migration.

Owner steering: simplified ERP/System Administration UI must retain the full
functional scope. The separate sample frontend and its gateway mount were removed at the owner's request.
The initial blue/dark-sidebar proposal is superseded by the owner's Trivio-style
light/dark floating dock, rounded surfaces and theme controls. Detailed tab mapping
and direct native Desk customisation are in docs/design/simplified-navigation.md. The six-tab replacement is superseded; preserve native modules and submenus.
