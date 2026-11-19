# Company selector and navigation details — 20 November 2026

The shared local entry is http://localhost:8090/. Choose Savtech (Company A) or Company B, then sign into that site's native login. Demo remains at http://demo.localhost:8090/login and is not listed in the client selector. Company B's initial setup remains unfinished. Existing independent credentials were retained, not reset.

Native Desk now has theme-aware separators below Notifications and above System Administration, parent/child connector lines in expanded folders, and a visible Product image attachment field beside the basic product details. Native upload permissions and validation remain. Default financial chart series use teal income/sales, orange expenses/purchases, green profit; ageing uses a cool-to-warm progression. Explicitly configured chart colours take precedence. Native purchase/customer-provided-item exclusion and stock-dependent field locks are unchanged.

System Administration sits at the bottom immediately above the profile, with the separator above it and a gap after Reports. Tabs use a flat underline instead of glowing borders; keyboard focus remains visible. Custom Item tags use distinct per-product hues in the native form and list. The page header has an internal Back action with Dashboard fallback; it skips native new-document route aliases. Customize Form's search icon has its own inset. Shared native comment editors have a 96px minimum height, aligned avatar, and lower-right submit button; native submission and keyboard behavior are unchanged.

## Verification

- 46 Python host tests and 8 targeted JavaScript tests passed (chart policy, direct entry and tag hues).
- Company selector checked at widths 390, 800 and 1440; both links opened native login pages; no browser errors.
- Company passwords confirmed distinct without printing them; session isolation verified in both directions.
- Exact-image Demo and Company A browser checks passed for both separators, expanded/collapsed rail, bottom administration placement, flat tabs, folder lines, internal Back and opening/closing the native image uploader. Demo also passed distinct form/list tag colours, comment editor/button alignment at 1440x1000 and 1280x720, and Customize Form search icon geometry. Zero JavaScript errors. Tag refresh was rendering-only, comment drafts were cleared without submitting, and Customize Form Update was not clicked; no business records were created by these checks.
- Company A login/root/desktop/deep-link navigation bypassed the old app grid with zero launcher requests and browser errors. Company B native setup preserved.
- Six login CSS/JS assets served successfully. Four site logins, unchanged core record counts, Socket.IO handshake and all five supervised processes verified.
- Still five Docker containers; only frontend publishes 127.0.0.1:8090. No test containers created.
- Focused review found custom chart colours were being overridden; regression reproduced and fixed before final rollout. Review also caught browser-history Back differing from the app route log; Back now follows the internal route. Browser acceptance caught a new-document alias loop, corrected before rollout. Source graph refreshed with the shared Graphify launcher (106 nodes/143 edges, code only, no paid extraction); graph includes earlier pending source work and remains outside this scoped commit.

## Artifact and recovery

Final image: `inventory-accounts@sha256:a6aa20eff825f868135ec50be0a410c0486148499ef84708c2076d3127d0d15b`.

Immediate recovery retaining the initial company selector: `inventory-accounts@sha256:efff05059205ab973fa5a83776d31cfc034a62583541d1c51a117e52779c4025` (`inventory-accounts:company-entry-recovery`).

Recovery: `inventory-accounts@sha256:8140eaa866deb01d0607d6a73e4f73eb887910489aea4fcc3a0661eabb673f14` (`inventory-accounts:compact-direct-entry`). No migrations or business-data changes were required. Restore `APP_IMAGE` in the ignored local Compose environment, run the same five-service Compose stack with `up -d --wait`, clear site caches, and verify login assets and tenant access. Data volumes remain intact.

An initial launcher config sorted before `frappe.conf`, becoming Nginx's default server and causing tenant login 404s. Post-deployment checks caught this; the previous image was restored and login assets verified. The corrected file is installed as `zz-company-launcher.conf`, retaining the native tenant server as default. Final browser checks passed after reapplication.

The incremental build is recorded in [company-entry.Dockerfile](../../deploy/company-entry.Dockerfile). It layers only this milestone onto the verified direct-entry image; older pending UI/realtime changes are not included. The full build uses the same source hooks/assets and [compact.Dockerfile](../../deploy/compact.Dockerfile) for the gateway directory. This is a local development directory: replace its fixed localhost company links/host names before an office-network or internet deployment. The broader security audit and Phase 2 permissions remain pending.
