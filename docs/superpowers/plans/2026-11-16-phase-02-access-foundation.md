# Phase 2 access foundation implementation plan

> Execute with the installed implementation and independent review workflows. Existing owner authorization covers the phased project; do not enable client privileges until native denial tests pass.

**Goal:** Establish provider-controlled company access using native permissions, without treating hidden navigation as a security boundary.

**Architecture:** Separate company sites, databases, files and sign-ins. The owner confirmed on 16 November that these are independent businesses at different physical locations, not branches. Location is configured separately on each company; no shared inventory, chart of accounts or user directory is inferred. Platform oversight is provider-only and a later separate console increment.

**Stack:** Pinned Frappe 16.56.0/ERPNext 16.55.0, custom Python app, native Role/Role Profile/DocPerm, existing Docker gateway. Preserve the current native Desk and all business data.

**Spec:** [Project architecture](../specs/2026-11-12-architecture-and-execution.md), [full phased plan](2026-11-12-complete-project-plan.md), and [client feature boundaries](../../design/simplified-navigation.md).

## Verified source constraints

- Administrator bypasses permission evaluation. It is an operator account, never a client login.
- Document has_permission hooks do not cover every DocType-level creation, list or report check. Query conditions do not constrain raw-SQL reports and can be bypassed by internal permission-free queries. Do not implement purchased-feature enforcement using either hook alone.
- Native User validation derives roles from Role Profiles. Unrestricted User/Role/Profile writes could elevate a client. Company Admin must not receive System Manager, Role Manager, or arbitrary role/profile editing.
- Native report permission checks are distinct from list query conditions; test actual list, document, create, report, export and HTTP endpoints under a non-Administrator identity.
- Native get_all and application code using ignore_permissions require an explicit preceding authorization check. Sharing and background jobs are separate acceptance cases.

Source audit: .vendor/frappe/frappe/permissions.py, model/db_query.py, api/v1.py, desk/query_report.py, core/doctype/user/user.py and core/doctype/role_profile/role_profile.py. Source findings are not runtime proof.

## Increment A: approved capability matrix and native fixture

- [ ] Define a minimal per-site capability matrix for Company Admin and Member. Separate read, create, edit, submit, cancel, export, print and cost access; retain required dependency reads. Avoid broad built-in manager roles as a shortcut.
- [ ] Implement provider-only fixture/configuration in distribution_suite/access/ using native Role and permission records. Keep installation opt-in until the isolated site verifies it. Preserve existing operator accounts and all existing company records.
- [ ] Create only synthetic users on isolated test sites. Prove native permitted workflows work and disabled feature actions fail through list, direct document, create and report APIs. Include shares and pre-existing role grants in adversarial cases.
- [ ] Review the matrix against actual business workflows before enabling client users. No Company A/B user creation or privilege alteration as a side effect of an image update.

## Increment B: guarded Company Admin member management

- [ ] Expose small authenticated endpoints for listing managed members, assigning approved profiles and revocation. Provider-owned policy bounds every requested profile and action.
- [ ] Reject changes to self, provider accounts, other admins and unmanaged accounts; reject unknown fields, role arrays and forbidden profiles. Native User/Role/Profile/Permission pages remain provider-only.
- [ ] Use native validation/audit/password/session APIs. No plaintext credentials in logs or source, no custom token protocol, no email sends during fixtures.
- [ ] Test revocation of existing sessions/API access, identity tampering, stale role caches and profile-change propagation. Add simple native management controls only after server tests pass.

## Increment C: site and provider boundary

- [ ] Repeat membership tests with differing grants on two synthetic sites. Reject cross-site session replay, record/file access, report/print/export and background-job leakage.
- [ ] Build the separate provider console/registry with allowlisted site mapping and audited company lifecycle actions. Keep provisioning secrets inaccessible to client processes.
- [ ] Add authenticated company summaries with currency/date/freshness/error fields. A location or a company label never authorizes cross-site access.

## Acceptance and rollout

Each increment gets a failing test, implementation, isolated native test, independent security review, evidence, scoped graph/memory update and private Git checkpoint. Build an immutable Docker image and test it at 8091 before any authorized 8090 activation. Keep the preceding image and operator access for recovery. Do not call Phase 2 complete until all boundary tests and central oversight gates pass.

Current status: source audit and identity/location decisions complete; runtime permission implementation has not started. The 16 November scrollbar refinement is a separate UI milestone.
