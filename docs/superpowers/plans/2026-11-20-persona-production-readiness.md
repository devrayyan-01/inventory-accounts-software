# Multi-user production-readiness verification

> Execute with subagent-driven-development, systematic debugging, test-driven-development, security-audit, Graphify and verification-before-completion. The owner explicitly requested agents to use the whole app and a scored HTML report.

**Goal:** Exercise every retained business workflow with distinct users and publish an evidence-based local readiness report.

**Architecture:** Native Desk and accounting remain authoritative. Use the existing acceptance site for synthetic users/transactions; direct company login and separate databases remain. No additional Docker containers. The full Cloudflare source audit has a separate coverage ledger; security reproductions needing isolation are recorded as blocked until all required controls exist.

**Stack:** Pinned Frappe/ERPNext, Python acceptance runners, Playwright, existing Docker services, standalone HTML and JSON evidence.

**Spec:** Owner requests on 20 November; docs/operations/unfinished-work.md and docs/design/client-capabilities.md.

## Execution and ownership

- [x] Reproduce and fix immediate comment display; test socket interruption, normal post, delayed duplicate event and failed draft preservation.
- [x] Freeze and record tested source/image; checkpoint verified prior changes without including unfinished v2 activation.
- [ ] Inventory each retained navigation leaf and workflow in a machine-readable matrix. Include create/read/update/submit/cancel, validation, filters, print/export and expected denial where applicable. Mark missing implementation explicitly.
- [x] Create twelve synthetic users: three each for company admin, sales, warehouse and accounts. Distinguish temporary native baseline roles from intended client profiles. Record actual login and concurrent-session counts; no Administrator-only permission claims.
- [x] Agents used distinct browser sessions for bounded daily workflows, displayed results/server effects and allow/deny probes. Twelve logins and four concurrent reads verified; four role users received detailed browser scenarios. Exact synthetic records/users/sessions cleaned. This does not complete every requested workflow.
- [ ] Reconcile stock quantities/value, GL debit/credit, invoice outstanding and report totals after posting, returns, payments and cancellation.
- [ ] Verify collaboration, comment updates, permission revocation, dirty-form preservation, navigation, disconnect/reconnect and expiry of stale permissions across sessions.
- [ ] Complete source-first authentication/session, CSRF, authorization, tenant isolation, file/export, middleware, input validation, rate-limit, dependency and deployment review. Use four reconnaissance assignments, coverage-led hunters, independent validation and critics. Never stress the shared local app.
- [ ] Fix reproduced defects with regressions and repeat affected scenarios on the exact final image.
- [x] Generate standalone HTML report from retained JSON results, with searchable requirements/supporting observations, role matrix, scores, coverage and release blockers. Desktop/tablet/mobile layout, filters, score arithmetic and independent report review passed. Potential security leads receive no severity without confirmation.
- [ ] Refresh Graphify, update evidence and affected project memory, commit/push verified milestones, and hand off the HTML report.

## Scoring contract

Scores are readiness indices, not probability of safety. Each applicable check has weight 1 unless a higher risk weight is explicitly recorded before execution. Pass earns full weight; fail, blocked and untested earn zero. Report tested pass rate separately from readiness coverage. Category scores cover functionality, authorization/security, real-time/data integrity, usability, operations and production deployment. Overall is weighted by category (25%,25%,20%,10%,10%,10%). A critical/high unresolved security issue, failed accounting invariant, missing client-role enforcement or absent production restore/HTTPS prevents a production-ready verdict regardless of numerical score. Deferred provider dashboard and payroll/HR are excluded with reasons; production-host tests remain blocked, not excluded.

## Required evidence and report files

- `docs/evidence/production-readiness/results.json`: non-secret checks, role counts, image/source, evidence paths and limitations.
- `docs/evidence/production-readiness/report.html`: self-contained report generated from the same JSON; no external scripts, no credentials.
- `tests/acceptance/persona_*.py`: fixture and browser/API scenarios, cleanup limited to their synthetic records.
- `.local/security-audits/run-2/` in the canonical project vault: source-audit metadata, ledger, structured findings and reports, outside the active source worktree.

Hosting is not provisioned. Real tax/business configuration, external integrations and production failover cannot be marked passed from local synthetic tests.

## Bounded assessment outcome

See [readiness report](../../evidence/production-readiness/report.html) and [scope/evidence guide](../../evidence/production-readiness/README.md). The report milestone is not completion of every checkbox above. Forty-seven applicable requirements passed; ten failed, ten were blocked and seventeen remain untested. Three explicit product exclusions do not enter the denominator. Staff role rollout, remaining workflows and production controls require further implementation and verification.
