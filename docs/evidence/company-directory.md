# Company launcher verification

Verified on 30 November 2026 at `http://localhost:8090/`. The local frontend layer is `inventory-accounts@sha256:ee5c9d9212b5cdf62115c1090383ae9e714052de81db03d9a1c2d2b46440fc27`. The preceding frontend image is `inventory-accounts@sha256:49ba605f79516ac9aa65e17b45ed88301d7ba33c1e7c5cc15f77de4cd31a6c7c`. The rollout recreated the frontend only. The existing backend, MariaDB and Redis containers stayed in use.

- Eighteen site creation, directory and Compose checks passed. The directory checks cover duplicate rejection, installation failure, login readiness, preservation of existing entries, and retrying publication after a temporary failure.
- The public directory and its fallback returned HTTP 200. Browser checks at 390, 800 and 1440 pixels passed. Savtech and Company B cards opened their own login pages with no browser exceptions. Direct login pages returned HTTP 200 for Company A, Company B, Demo and Acceptance.
- A logged-out operator request required authentication. After operator sign-in, the form created one synthetic site and returned HTTP 201. Its card appeared immediately and its native Administrator password worked. The five sites had distinct database names, database users and file directories. The synthetic site was archived and its card removed.
- Graphify indexed only the matching source and test files. The AST graph contains 73 nodes and 133 edges.

See the [local operator runbook](../operations/company-directory.md). This is a local development rollout. The launcher and its provisioning service live on the same workstation as the application.

## Matching the Desk appearance

The updated launcher is running on frontend image `inventory-accounts@sha256:c08106191b179a6700ceee90330006449d2720643d540fba5647bae89971859d`. It serves the same Inter font and custom accent calculation as Desk. The appearance bar opens on hover, focus or touch. Theme mode and colour apply in the launcher and persist across reload.

`python -B tests/acceptance/company_launcher.py` passed against the running image. It exercised the hover path, Escape and focus return, Light/Dark/Automatic, live custom colour and hue, preferences after reload, touch controls in a short viewport, and both company login links. Seven shared theme tests passed. A browser regression caught stale hex text after selecting a colour with the picker while the text field had focus. The fixed build passed the same check.

## Company branding and Desk controls

Local frontend and backend image `inventory-accounts@sha256:f67630708d98976c3d3fd7b788fab6539ba404d0c400721cbb516e4f817835c0` serves the aligned launcher, native company splash, chart colour preference, sidebar disclosures and shared scroll grips. The recovery image is `inventory-accounts@sha256:12e2f3fcb562c15e29b61d37f9b06a49f74c235b8f604f01c34d68a7c8de5c7b`. The rollout reused the five existing services and involved no schema migrations.

- Savtech's saved logo appears on its launcher card and startup screen. Company B has no saved public logo, so its startup screen shows its name. Browser checks verified both company login templates and authenticated first paint. Launcher widths of 390, 800 and 1440 pixels passed.
- The Desk **Colours** menu offers **Match theme** and **Random colours** under **Chart colours**. Live Demo checks verified gradients rotate with the active theme in Match theme mode and stay stable across accent changes in Random colours mode. Profit, losses, ageing and explicitly configured chart colours retain their meanings.
- Sales and Reports secondary headers toggle their links. Browser checks also covered repeated main-tab clicks and nested groups.
- Desk, the launcher and native sign-in load one stylesheet for both scroll directions. On Chromium desktop it paints a 32-by-4-pixel accent grip on hover and preserves the native drag target. The live browser verified the horizontal grip in Sales Register and the vertical grip on the Dashboard with its active accent. Focused checks covered dragging, keyboard, wheel and forced colours.
- Twenty-three JavaScript tests and eight Python branding tests passed. Graphify refreshed the scoped AST graph to 196 nodes and 327 edges.
