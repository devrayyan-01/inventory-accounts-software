# Native Desk appearance implementation plan

Execute sequentially using the executing-plans workflow, with independent review before the checkpoint.

Goal: apply the approved Trivio appearance directly to existing ERPNext Desk, preserving every permission-allowed native module, submenu, form, list and report.

Architecture: distribution_suite app_include_css/app_include_js hooks; native Frappe components. No separate frontend, routing system, search engine or stock/accounting APIs. Specification: docs/design/simplified-navigation.md and the owner's explicit native-Desk instruction.

## Tasks

- [x] Remove the standalone preview, its Compose mount and obsolete links; recreate only the development frontend and verify the old URL is unavailable while Desk remains reachable.
- [x] Inspect the pinned sidebar, AwesomeBar, ThemeSwitcher and Company AttachImage interfaces. Record a baseline browser screenshot and native sidebar metadata before applying appearance changes.
- [x] Add an actual-browser acceptance check that initially fails for the absent floating appearance controls. Cover native search results, theme selection, sidebar collapse, navigation retention and narrow screens.
- [x] Add scoped theme tokens and styles, a small floating toolbar invoking the existing native controls, and a company identity using permission-filtered native Company reads. Open native Company settings from System Administration; use the existing Company Logo field.
- [x] Verify candidate assets in the authenticated native Desk before building. Do not change company transactions or create synthetic data on company A.
- [x] Build a new pinned local image; rehearse on the isolated restore environment. Retain the preceding digest for rollback. No schema migration is required for CSS/JS hooks.
- [x] Apply the verified image to the development stack, clear site asset/hook caches, and verify the same Desk URLs, module menus, native search/theme/dialog behavior, company identity and existing accounting acceptance.
- [ ] Refresh the custom-app Graphify graph, update checked project memory/evidence, inspect scope and secrets, commit and push to the configured private feature branch.

Company access controls and a cross-site super-admin console remain subsequent Phase 2 work. Appearance does not establish those permissions. Payroll/HR remain deferred. Keep all existing native menus; the old six-tab replacement proposal is superseded.
