# Native Desk themes and live read views

16 November 2026. Verified exact application artifact: `inventory-accounts@sha256:2d7b5e75f566b1dcede84a3780790b39b64a8f69684112fd5b7c13f8f98c32be`, deployed on isolated test 8091 and the shared development gateway 8090.

## Scope

The native Desk retains its forms, permission checks and accounting logic. Folder headings expand their children without dismissing the secondary menu; actual destinations close it. Inventory uses the native boxes icon. The sidebar keeps a native moving scrollbar, hidden at rest and visible on hover, with space reserved to keep collapsed icons aligned. Browser automation must disable Playwright's default hide-scrollbars flag to exercise the real thumb.

The floating toolbar now hosts a non-modal colour dropdown with native Frappe colour-map/hue controls, presets and validated custom hex input. Changes preview immediately and persist per user/site. The picker is reused because its native implementation installs document drag listeners without a destroy API. Text, placeholders, status values and chart legends use readable theme tokens. Percentage ageing charts have compact rounded containers; sticky heading surrounds are opaque so scrolling content does not show through rounded corners.

## Savtech branding

The owner's final instruction replaces the earlier company-name choices with **Savtech** on company-a.localhost. Native Company rename was used after a database/files backup, preserving abbreviation CA, 95 accounts, warehouse count, zero GL entries and zero inventory ledger entries. Linked company references follow the native rename. Audit history and private backups remain intact. Company B and the synthetic demo/restore companies retain their identities.

The Savtech preset uses the [supplied website](https://www.savtechdigital.com/) as its palette reference: navy #0b0f26 / #101329, violet #7535f9, magenta #bf2aed and cyan #0eaced. It adapts those colours to light/dark operational surfaces with a navy sidebar and readable selected states. The white/black/orange preset remains generically named Orange. Site config distribution_default_colour=savtech makes Savtech the Company A default; independent user choices are retained. Other sites keep their existing defaults. The prior personal company branding is absent from active custom source and the selector.

## Live data and transport

Business documents and native accounting/inventory ledgers publish a doctype-only invalidation after commit into permission-checked doctype rooms. Native Frappe deduplicates transaction hints and clears them on rollback. No document identifiers, amounts or cross-company summaries are broadcast. Maintenance/import operations omit event storms.

The client coalesces changes with a bounded initial delay, avoids overlapping reads and defers hidden tabs. Native dashboard cards/charts retain filters; standard reports refresh current filters; account trees retain expanded branches and selected nodes. Failed tree reads release the refresh lock, and active tree searches remain intact. Dirty forms are never reloaded. Reconnect, focus and visibility restoration catch up missed changes.

The socket server previously attempted authentication through browser-facing localhost ports from inside its container. Compose now sets native webserver_host=backend and webserver_port=8000; the site header still selects the tenant. No additional host port is exposed. A delayed native ListView unsubscribe could remove a shared room after navigation; the independent subscription observes that outgoing event and rejoins via the native permission-checked API without replacing native methods or handlers.

Prepared report snapshots and custom server-method widgets are not automatically generated/refreshed. Raw SQL or db_update calls that bypass document hooks need a later focus/reconnect refresh. This is not a claim that every external integration is instantaneous. Provider-only Super Admin/client entitlements remain Phase 2 work; Administrator acceptance does not establish those boundaries.

## Verification and recovery

The exact final image passed native UI, navigation, theme and two-context live-update checks on restore before shared-gateway rollout. After rollout, demo and Savtech passed native UI/navigation/theme checks; Company B passed its unfinished-onboarding preservation check. All reported zero JavaScript errors. Savtech company-name/default-theme checks passed. Host checks passed: 39 Python tests and 14 Node tests. Exact test-image UI verification passed 21 theme/layout checks and 29 navigation checks with zero JavaScript errors. Theme tests include light/dark/sidebar contrast, custom values, persistence, native picker, mobile bounds and rounded chart/header surfaces. Independent source review has no remaining must-fix findings. Impeccable polish/colorize guidance was applied; its mechanical changed-file detector returned no findings before the final theme additions, with rendered browser inspection and contrast checks covering those additions.

Scoped Graphify AST output contains 87 nodes / 95 edges / 21 communities; this describes source structure rather than runtime proof. The staged source scan found no known local credentials or malformed Python/JSON/Markdown links.

Retained recovery tag: inventory-accounts:pre-live-refinement, digest 8977d3db1ee3103700bb3e9989626a9045f35313d9a63c1e1d02187cba338d25. Restore the project-scoped APP_IMAGE to that digest, run Compose up -d --wait, and clear each site's cache. No schema migration accompanies this release. Company name and theme site configuration persist across an application-image rollback; reverting the name requires a separate native rename or appropriate backup recovery, not an unrelated database restore. The old image ignores the new default-theme boot key.

Browser screenshots and sensitive configuration/backups remain in ignored local storage. Impeccable 4.9.2 was installed at shared workspace scope from pinned source d41d9860b0094dcb68030657da63461212835aaa, with engine 0.1.25 checksum verification; no automatic hooks or external AI calls were enabled.

Live acceptance passed all 14 checks: native Guest socket permission denial, cross-site session replay rejection, committed doctype-only dashboard hint, hidden-tab deferral/restoration, reconnect catch-up, native list/filter retention, General Ledger filters, account-tree expansion/selection, dirty draft preservation, committed delete hint and no JavaScript errors. Synthetic Customer fixtures were cleaned up. The test explicitly completes native filter debouncing before its separate writer operation; an earlier run exposed this fixture timing race. The obsolete query_report.bundle.js request was corrected to the pinned native report.bundle.js. Final checks use compiled assets without browser overrides. Windows sandbox temporary-directory denial required an escalated Python rerun, which passed all 39 tests.
