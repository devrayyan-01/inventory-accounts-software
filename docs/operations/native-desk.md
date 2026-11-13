# Native Desk appearance

Use the existing app: Company A at http://company-a.localhost:8090/desk/accounts/accounting and Company B at http://company-b.localhost:8090/desk. Both use the same image/custom app and separate site databases/files. Company B still requires its own native onboarding.

Hover over, focus, or tap the small top-centre handle to reveal Sidebar, Search, Theme, company identity and authorised System Administration controls. Theme opens the native Light/Dark/Automatic selector. Search uses native ERPNext suggestions. Existing module menus, submenus, lists, forms and reports remain available according to native permissions.

For a company logo, open System Administration, then Company Settings, choose the company, use its native image/avatar attachment control and save. Returning to another Desk page reloads the saved company identity. The toolbar uses the accessible default company or the sole accessible company; ambiguous cases show Companies rather than guessing an active company. Opening a Company record does not silently change accounting defaults. Cross-site company switching is later console work.

CSS and JavaScript live in distribution_suite/public/css/distribution_desk.bundle.css and public/js/distribution_desk.bundle.js. app_include_css/app_include_js load their content-hashed native bundles. Do not edit ERPNext/Frappe core assets or introduce a second frontend.

Build using the existing local-development runbook, tag inventory-accounts:native-desk, inspect its immutable digest, update only APP_IMAGE in the ignored environment file, run the corresponding Compose up -d --wait, and run bench --site <site> clear-cache. All application roles must use the same digest. Verify in the independent test environment before updating development.

Rollback: replace APP_IMAGE with the pre_native_desk digest from deploy/versions.lock.json, run the same project-scoped Compose up -d --wait, clear each site's cache and verify login/Desk. Keep volumes and credentials intact. This image rollback was rehearsed on the test stack; it is not a database restore. The appearance release contains no schema migration.

Active local source/runtime checkout: Inventory Accounts Software/.local/worktrees/phase-01 on feat/phase-01-docker. The root checkout remains on main; use the active worktree for local Docker commands until integration.
