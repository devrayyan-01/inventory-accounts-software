# Native Desk live refinements

> Use subagent-driven-development for the independent real-time task. Preserve the existing isolated worktree and native Desk components.

**Goal:** Finish the owner's requested navigation, colour, contrast, chart-card, scrolling and live-data refinements.

**Design:** Keep the approved rounded Trivio-inspired Desk. Use native folder navigation, native colour picker in a non-modal anchored popover, semantic theme tokens, native moving scrollbars, and compact rounded report chart cards. Opaque header surrounds prevent scrolled content showing through rounded corners. No new frontend.

**Global constraints:** Preserve separate site data, permissions, unsaved forms, filters, native accounting logic and Company B onboarding. No secrets in tracked files. No financial writes for testing outside the synthetic restore site. No new dependencies. Existing authorization covers these requested fixes and local Docker rollout.

### Task 1: Permission-scoped live read views

Files: create distribution_suite/realtime.py and public/js/distribution_realtime.bundle.js; modify hooks.py; add focused Python/Node tests and a two-browser acceptance test. All paths under apps/distribution_suite unless tests/.

- [x] Inspect native socketio_client, realtime publish, document hooks, list/form, Dashboard widgets and QueryReport/TreeView sources under .vendor/frappe.
- [x] Write failing checks for commit-only publication, doctype-only payload, permission-scoped rooms and safe coalesced refresh.
- [x] Publish distribution_data_changed after commit to explicit doctype rooms for curated business entities plus accounting/inventory ledgers. No record identifiers or values; no cross-site events. Skip install/migrate/patch. Confirm delete hooks.
- [x] Subscribe through native permission-checked doctype subscriptions. Use a separate event because native ListView removes list_update handlers. Refresh visible dashboard numbers/charts through their native methods preserving filters; active standard reports through native refresh; preserve native list/form real-time behavior and unsaved forms. Retain expanded account tree state. Debounce changes, avoid overlapping refreshes, refresh safely on reconnect/focus/visibility restoration. Do not treat prepared report snapshots as live or trigger financial writes.
- [x] Test reconnect, hidden tabs, dirty forms, filter retention, rollback/no event, and two contexts on restore. Write acceptance script but coordinate browser runs with root to avoid same-user session conflicts.
- [x] Report verified scope and limitations. Do not build/deploy Docker, stage/commit, edit memory, or touch root-owned UI files. Root integrates and checkpoints.

### Task 2: Native appearance and navigation

Root owns navigation.py, distribution_navigation.bundle.js, distribution_desk.bundle.js/CSS, colour helper and UI acceptance tests.
- [x] Folder headings expand without closing; real destinations close flyout. Use boxes Inventory icon.
- [x] Native scrollbar drag moves content; collapsed utilities/modules align.
- [x] Native colour picker + presets in dropdown; live contrast-safe custom accent, persisted per user/site.
- [x] Theme-readable native text/placeholder/chart tokens; preserve semantic status distinctions.
- [x] Compact rounded chart card and opaque sticky header surround, verified at scroll offsets.
- [x] Owner additions: generic Orange preset (white/black/orange) plus Savtech preset derived from savtechdigital.com (navy/violet/magenta/cyan). Latest instruction supersedes keeping the original name: rename Company A to Savtech through native linked-record rename, backed up first; set its default preset to Savtech. Remove previous company branding from active UI, preserve audit history and independent user preferences; other sites unchanged.

### Task 3: Verify and deliver

- [x] Host tests, browser checks, review; retain tagged rollback before build.
- [x] Test exact Docker artifact on 8091 then shared 8090; verify demo/A and preserve B setup.
- [x] Refresh scoped Graphify, evidence and affected memory, inspect staged secrets/scope, commit and push the authorized branch.
