# Native Desk refinement verification

Historical 13 November checkpoint. Menu retention and onboarding/video presentation below are superseded by [the simplified Desk](simple-native-desk.md).

The owner requested a fuller redesign after the first appearance pass. The reference was Trivio's actual compact-experience styles, with Sav Live's restrained navigation spacing also inspected read-only. All implementation remains in the distribution_suite custom app.

## Candidate checks

- Native Inter typography retained; 12px navigation and control labels, 39px rounded navigation rows, stronger active state, compact headings and four-column desktop metric groups. Native module labels are visible on desktop instead of requiring icon recognition.
- Workspaces use the available width with consistent gutters, separate bordered cards and compact onboarding. Native onboarding content, actions and video remain available.
- Shared treatment covers native dashboard cards, form fields/sections, lists, dialogs and menus. Native semantic status/destructive colours and table geometry remain native.
- Edge candidate checks passed native search suggestions, sidebar toggle, three themes, Company image field, Accounts/Buying/Selling/Stock navigation, keyboard controls and 390/768px widths. Dashboard, Company form, Sales Invoice list and User list screenshots were inspected.
- The first candidate exposed an onboarding media overflow caused by the native fixed media width. The media width and mobile row placement were corrected. A subsequent check verified the media remains within its card.
- Independent read-only review found no concrete high/medium regression. This is not a full accessibility audit or verification of every business workflow.

## Navigation and populated-chart regression

The expanded browser check uses the native workspace editor's loaded content, including workspaces whose completed onboarding block is hidden. It waits for module content before moving to the next route. The previous selector incorrectly required the first block to be visible.

Testing a populated chart exposed a native Frappe Charts ResizeObserver error during sidebar resizing: entry animation temporarily replaces the SVG, while BaseChart.makeChartArea tries to remove the original SVG. The custom app keeps the native chart factory and data/interaction code but passes its supported `animate: false` and `disableEntryAnimation: true` options. Sidebar resizing is also instant, matching the reference. The previously failing complete test then passed with zero JavaScript errors, including native Inventory Balance, translated search, three themes, collapse/expand, four modules, forms, saved logo and narrow layouts.

The Docker build now registers the custom app in the build-time apps list before native asset linking. A build assertion verifies its public ES icon is included; the browser verifies that image actually loads.

## Deployed verification

Verified 13 November 2026. The test and development stacks use `inventory-accounts@sha256:ebe2afd236bedb5436b6957bfad1f2d82246c99b0259b9fbbdb008a30e845e49`. All six running development application roles reported that image. The preceding healthy image is retained in versions.lock.json and as the pre-refinement tag. No company financial records were migrated.

- Exact built-image acceptance passed on restore.localhost before rollout; the live Company A check then passed with zero JavaScript errors. Native search, Inventory Balance labels/routes, native module metadata, three themes, collapsed navigation, Company form/logo controls, lists, keyboard and narrow layouts passed.
- Company B loaded the shared design with zero browser errors and retains its incomplete setup wizard. The company profile was not invented or changed.
- Native server checks passed seven labels plus unchanged Stock Entry identifiers and Capital Stock semantics. The one standard onboarding heading that bypasses translation was updated through an exact-old-value guard on the local sites. Custom titles are preserved. Reviewed CSV exclusions protect executable examples, domains and URLs.
- Both company logins/Desk requests returned 200; cross-site session replay was rejected with 401 in both directions. Restored private-file access remained 200 authenticated and 403 anonymous.
- Demo browser checks loaded all five Item images through native Image View, showed populated native Accounts metrics/charts, and reported zero JavaScript errors. The demo dock has Setup, Accounts, Sales, Purchases and Inventory; hidden extra dock entries remain permission-available through native navigation.
- Demo verification under the deployed image reconciled PKR 40,615 inventory value, PKR 3,990 receivables, PKR 33,500 payables, PKR 2,605 profit and PKR 86,105 assets. Repeated seed execution did not duplicate transactions. Company A/B received no demo records.
- Host tests: 30 passed. JavaScript syntax and diff checks passed. Source Graphify refreshed with AST-only extraction: 46 nodes, 43 edges. CSS and CSV are outside the extractor's symbol model.

Local browser evidence is in the ignored .local/browser directory, including demo-populated-dashboard.png and demo-inventory-images.png. Full role/feature-profile enforcement remains Phase 2, and no full accessibility audit was claimed.
