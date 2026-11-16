# Simplified native Desk

The application remains the native Desk, extended by distribution_suite. There is no separate frontend. Open the demo at http://demo.localhost:8090/desk; Company A at http://company-a.localhost:8090/desk and Company B at http://company-b.localhost:8090/desk. Company B retains its initial setup until actual business details are supplied.

## Navigation and appearance

Six business sections: Dashboard, Sales, Purchases, Inventory, Accounts and Reports. System Administration holds company settings and permitted configuration. The tall floating rail collapses to icons. Clicking a section opens its native submenu; choosing a destination, clicking outside or pressing Escape closes it. Reports and settings use collapsed groups. Former workspace URLs redirect to the relevant native list or dashboard, removing the large collections of unrelated links and tutorial cards.

Hover, focus or tap the top-centre handle for Sidebar, Search, Theme, Colours and company identity. Theme uses native Light/Dark/Automatic mode; Colours offers Rose, Violet, Ocean, Teal, Amber and Slate, saved per browser/site/user. Scroll handles follow the accent. The same rounded surfaces, compact typography, row spacing, menu/dialog styling and account-tree treatment apply across native screens. Images remain available in the native Product Image view.

Company Settings is under System Administration. On a Company form, Details & attachments reveals the native logo/attachment controls and activity history. Opening a Company record does not change accounting defaults. The toolbar uses the accessible default company or sole accessible company; ambiguous cases show Companies.

## Simplification boundaries

The catalogue filters native navigation/search/list report suggestions through existing permissions. It removes manufacturing, HR, projects, maintenance, assets and other unrelated module shortcuts. Known unrelated transaction creation buttons are omitted. Manufacturing/loyalty/subscription fields and tutorial text are hidden on targeted forms. Inventory Movement offers receipt, issue and transfer types. Values, ledgers, audit history and validation remain native. Report filters remain intact to avoid silently changing financial results; print/PDF/export remain permission-checked.

Native onboarding and product promotions are disabled. Website Settings and Navbar Settings display ERP System with the custom icon and no login footer. Upstream licences, internal identifiers, source attribution and necessary backend dependencies remain intact. This is presentation scope: purchased-feature authorization and client/provider role boundaries remain Phase 2.

## Deployment

Build from the active phase-01 worktree using deploy/Dockerfile. Pin the built digest in APP_IMAGE. Always inspect Compose config's name and gateway before applying:

- Test: .local/test/compose.env + deploy/compose.yaml + deploy/compose.test.yaml; inventory-accounts-test; port 8091.
- Development: .local/dev/compose.env + deploy/compose.yaml + deploy/compose.local.yaml; inventory-accounts-dev; port 8090.

Do not combine the test environment file with compose.local.yaml: that overlay selects the development project. Use up -d --wait and clear each site's cache after image changes. Apply presentation metadata with scripts/apply_terminology.py using its explicit container/site allowlist. after_install and after_migrate apply the same settings for future sites.

Verify tests/acceptance/simple_ui.py on the exact test image before the development rollout. Check demo, Company A and Company B afterward. The previous healthy image is retained as inventory-accounts:pre-simple and versions.lock.json images.pre_simplification. To roll back appearance, restore that APP_IMAGE, run the correct project-scoped up -d --wait and clear caches. Branding/onboarding single-setting changes persist across image rollback; they do not alter accounting records. No schema migration is required.

See ../evidence/simple-native-desk.md for the latest verification. The earlier trivio-desk-refinement.md records the preceding, superseded menu design.
