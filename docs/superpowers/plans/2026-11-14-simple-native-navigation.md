# Simple native navigation implementation plan

Goal: implement the owner's requested six-section interface in the existing Desk, removing unrelated navigation and settings from the working experience.

Design authority: the owner explicitly requested Dashboard, Sales, Purchases, Inventory, Accounts and Reports, Company Settings under System Administration, native components, the previously approved rounded Trivio/Sav Live style, a collapsible main rail and a second sidebar opened by a section click. This supersedes retaining every native submenu. No new visual direction or separate frontend.

Architecture: a custom-app navigation catalogue shapes the permission-filtered native boot payload. Native Sidebar/Dock, forms, reports, search and charts remain the renderers. No business records or upstream code are deleted. Removing presentation is not a substitute for the separately planned server-enforced client feature entitlements.

## Tasks

- [x] Add navigation catalogue and unit coverage for six sections, permission intersection, report grouping, absence of manufacturing/HR/assets/projects, and unchanged accounting permissions. Register through existing boot hook. Keep required master data/settings available under their appropriate section.
- [x] Reuse native Sidebar/Dock methods for click-to-open section menus, close-on-selection/outside/Escape, persistent main-rail collapse, correct focus and narrow layouts. Filter native search suggestions through the catalogue without modifying permission arrays. Redirect old workspace home links into the relevant native list/dashboard rather than expose large upstream workspace grids.
- [x] Simplify Company and product forms through native field properties: remove unrelated feature fields/tabs, retain required financial/inventory fields and values, collapse secondary information, use a compact registration text input. Keep native logo controls, search, themes, document actions and audit data.
- [x] Run host checks and real browser navigation/form/report/search/theme/collapse/keyboard checks. Build pinned Docker image, test at 8091 before shared 8090 rollout, retain previous image for rollback. Verify both company sites and isolated demo; preserve Company B setup state.
- [x] Record evidence, refresh scoped AST graph and affected memory, inspect secrets/scope, commit and push verified milestone.

Acceptance: exactly six business sections plus permission-allowed System Administration; no unrelated modules in the rail or search; Accounts has no duplicate sales/purchase links or expanded report tree; native submenu hidden on load and after choosing a link; main rail has an explicit collapse button; Company profile has no Manufacturing or holiday/parent-company clutter; demo transactions and images remain intact. Administrator is still an operator account; do not claim client role enforcement or new distribution workflows are complete.

Latest requested refinements: full-height floating slim rail, rounded native account-tree rows and balance columns, shared menu/dialog/list polish, accent-coloured scroll handles and six colour choices in the floating toolbar. Audit extends to login branding, native onboarding/promotions, tutorial descriptions, list report selectors, dashboard builders and unrelated form actions. Retain report filters to preserve financial meaning, and preserve upstream licensing/source identifiers. No new component library or frontend migration.
