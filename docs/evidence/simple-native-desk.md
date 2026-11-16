# Simplified native Desk verification

The 16 November [navigation corrections](navigation-controls.md) supersede this milestone's application image and scrollbar visibility. Its earlier business-data evidence remains historical evidence.

Verified 14 November 2026. The exact application image is `inventory-accounts@sha256:27aaca40d271570f9e402c6ca88ce04a97a028a90dcad8148b0038fff2ae414b`. The previous healthy image remains available as inventory-accounts:pre-simple and images.pre_simplification in versions.lock.json. Native records, identifiers, permissions, accounting calculation code and company setup completion were preserved.

## Changes

- Six business sections plus permitted System Administration. Native second sidebar opens on section click, dismisses after a link/outside/Escape, and the main floating rail collapses persistently. Reports/settings use collapsed groups. Legacy workspace routes redirect to native lists/dashboard, avoiding the old unrelated card grids.
- Permission-filtered native search and list report suggestions; unnecessary list view modes, report builders, dashboard editing/discovery and known manufacturing/project/asset/maintenance actions removed from the interface. Relevant product imagery and account/warehouse trees remain.
- Simplified Company/product/transaction forms and compact registration input; secondary attachments/activity available on demand. Hidden-tab bookmarks fall back to a visible tab. Stock Entry's native picker offers receipt/issue/transfer purposes. No document values are rewritten.
- Shared rounded surfaces, native account-tree groups and balance pills, menus/dialogs/forms/tables, taller slimmer floating rail, six accent choices, themed scrollbar handles and native Light/Dark/Automatic modes. Login retains the native form with custom logo, rounded styling and no upstream footer.
- Native onboarding/tutorial cards and promotions disabled through System Settings. Targeted tutorial descriptions removed. Source licences and technical identifiers retained.

## Evidence

- Host unittest discovery: 34 passed. JavaScript syntax checks and git diff --check passed.
- Exact-image simple_ui.py passed on restore.localhost before deployment, then demo.localhost and company-a.localhost, with zero browser JavaScript errors. Checks include six sections, native payment list/view choices, filtered search, click-only flyout, collapse persistence controls, company fields/details, hidden-tab bookmark, Chart of Accounts rows, legacy workspace redirects, native Trial Balance/menu, accent persistence, native theme switching, narrow-layout navigation and Escape dismissal. Dashboard widget counts remain stable after two Refresh All actions.
- Company B loaded branded login/shared assets with zero browser errors and still has its unfinished native setup wizard. No company profile was invented.
- demo_ui.py passed five loaded product images in native Image View and a populated native Accounts dashboard, with zero browser errors.
- Native terminology check passed seven labels, unchanged Stock Entry identifiers and unchanged Capital Stock terminology.
- Demo server verification: five illustrated products; one receipt/purchase invoice, one delivery note/sales invoice, one capital entry and two payments. PKR 40,615 inventory, 3,990 receivable, 33,500 payable, 2,605 profit and 86,105 assets still reconcile. No additional demo transactions were posted.
- Source Graphify refreshed using the shared AST-only launcher: 67 nodes, 62 edges. CSS/CSV and several hook files have no extracted symbols; the graph is not runtime evidence.
- Independent review identified and resolved dashboard Refresh All duplication by preserving the native existing-widget refresh behavior. A mobile click-away race caused by detached native dock rows was reproduced and fixed using the event's composed path.

## Operations and limits

An earlier candidate deployment combined the test env file with the development overlay, briefly recreating development app services. The mismatch was caught and the prior healthy development image restored; no schema or business-data changes were performed. The subsequent helper checks Compose project name and gateway before applying images. The runbook now explicitly pairs test with compose.test.yaml and development with compose.local.yaml.

This is an interface milestone, not server-enforced feature licensing or completed client role segregation. Native backend dependencies remain; Phase 2 must deny disabled features through direct URLs/APIs as well. Report filters and audit history remain available to avoid changing financial meaning. No claim of a full accessibility audit, every possible native/custom screen, or completed distribution-specific extensions is made. Earlier desk_ui.py describes the superseded full-menu baseline; simple_ui.py is the current navigation acceptance.

Local screenshots are in ignored .local/browser: demo-accounts-tree.png, demo-simple-company.png, demo-simple-menu.png, demo-colour-selector.png, demo-simple-mobile.png, demo-populated-dashboard.png and demo-inventory-images.png.
