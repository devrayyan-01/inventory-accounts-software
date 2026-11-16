# Native navigation corrections

16 November 2026. Application artifact: `inventory-accounts@sha256:8977d3db1ee3103700bb3e9989626a9045f35313d9a63c1e1d02187cba338d25`.

## Scope and root causes

- Floating controls: the closed toolbar intentionally ignores pointer events outside its handle, but that rule also left a non-interactive gap while open. The open container now receives pointer events, with a short dismiss delay for diagonal movement. Hover, keyboard focus, click pinning and Escape remain supported.
- Dashboard: selecting it on an already open dashboard did not trigger another page-change, leaving the previous submenu selection behind. Its handler now clears that state and refreshes the native dock immediately.
- Native grouped navigation deliberately suppresses indented group/child icons. The custom app restores icons through the native item renderer without replacing the menu, route or permission machinery.
- Search and notification rows now share module icon alignment and show text when expanded. Removed an obsolete desktop-only row rule that overrode padding by two pixels.
- The native avatar no longer shrinks in a narrow flex row. Sign-out sits alongside it when expanded and below it in the narrow rail, invoking native logout confirmation and session termination. The user menu is triggered by the avatar button rather than the whole footer.
- Page headings use rounded surfaces. Scroll handles stay transparent at rest and reveal the theme accent on hover; native overflow, wheel and keyboard scrolling remain unchanged.

No schema, document values, accounting code, user roles or backend permissions were changed. The same app image serves all development sites.

## Verification

The new browser regression script first reproduced failures for hover transfer, Dashboard state reset, group icons, utility alignment, avatar aspect ratio, header rounding, idle scrollbar visibility and absent sign-out on the old deployed UI. The candidate then passed all checks. The built image passed `simple_ui.py` and `navigation_controls.py` on the isolated restore site before development rollout.

After rollout, both suites passed on demo.localhost and company-a.localhost with zero JavaScript errors. Company B's branded login/shared assets passed its setup-preservation check; its unfinished onboarding remains unchanged, so its completed Desk was not exercised. All development application services report the artifact above, with the gateway on 8090.

Checks cover real multi-step pointer movement through the toolbar gap; leave dismissal; returning to Dashboard from Reports, Administration, Accounts and a payment list; one visible secondary panel; group and expanded-child icons; icon coordinates; round headers; expanded/collapsed avatar dimensions; hidden/hover scrollbar colours; wheel scrolling; native logout confirmation and return to login; and zero browser JavaScript errors. The existing native UI suite also checks Home/PageDown scrolling in an overflowing Company form, reports, search, mobile menus, Escape, colours, themes, account trees and repeated dashboard refresh.

Host tests: 34 passed. Both changed JavaScript bundles passed syntax checks. Source graph refreshed using AST only: 67 nodes and 62 edges. Staged changes were checked for known local credentials, Python/JSON syntax and Markdown links. Independent review traced the connected native components; its focus-visible scrollbar suggestion was not applied because the owner explicitly requested hover-only handles. Keyboard scrolling remains tested; this is not a full accessibility audit.

## Recovery and limits

Guarded deployment checks Compose project names and ports before changing application images: restore test on 8091, development on 8090. No migration or database restore is needed for this presentation-only release. The retained previously verified recovery image is `inventory-accounts:pre-simple`, digest `ebe2afd236bedb5436b6957bfad1f2d82246c99b0259b9fbbdb008a30e845e49`, recorded as `images.navigation_recovery`. Recovery restores the earlier native appearance. The immediately preceding `27aaca...` image was no longer addressable after the mutable build tag changed; do not use it as a runnable rollback reference. Retain a dedicated image tag before future rebuilds.

The supplied stitched screenshots showed repeated panels; live DOM checks found one visible secondary panel. No duplicate panel was removed on an unsupported assumption. Phase 2 server-enforced client permissions and feature entitlements remain separate pending work.

Local browser screenshots are retained under ignored `.local/browser/`, including `test-navigation-controls.png`, `demo-navigation-controls.png` and `dev-navigation-controls.png`.
