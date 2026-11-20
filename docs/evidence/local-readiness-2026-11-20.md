# Local readiness checkpoint — 20 November 2026

Running image: `inventory-accounts@sha256:0dec2fc1d675438e5d0adfad5a9f32e565970b20fcbc08688658f948b4525ce1`.
Recovery image: `inventory-accounts@sha256:8804f2ec537770eddbb0c96b5b24954fdbd175a28c63bfb1fb9c6a45a7d6f784`.

The existing five-container development stack was updated. Only frontend port 127.0.0.1:8090 is published. No test container, database migration or real-company permission change was introduced. Use the existing Compose configuration and the recovery digest to roll back the application image; retain all data volumes. The local recovery procedure was previously exercised during the sidebar repair.

## Verified behaviour

- Company B's native setup is complete as **TEST Company B - Not Production**, with 96 accounts, five warehouses and no financial transactions. Native setup flags were completed on B and the acceptance site without changing GL/SLE/User counts. Real legal, location and opening data are still required.
- Company settings links open the site's current Company form. Demo remains explicitly scoped to Demo Distribution; its additional `company 1` record is preserved.
- The native company/report browser check passed Demo, A and B: General Ledger, Trial Balance, receivables/payables and both Summary button routes return data successfully; company selectors are hidden and foreign-company requests denied. See [company boundary evidence](company-report-boundary.md).
- Company logo upload, saved-logo propagation to another open tab, clear-without-fallback, themed section headings and flat form tabs passed. Existing explicit Savtech logos on A/Demo remain. Eight palettes passed light/dark selection, soft sidebar accents and Slate logo/palette persistence. Tests wait for native transitions and asynchronous company-logo loading.
- Expanded/collapsed sidebar identity passed on Demo/A: logo dimensions, no logo/collapse divider, retained utility/admin separators, correct section order and Administration above profile. The previously verified four-pixel extra workspace gap remains.
- Shared native navigation checks passed on B after onboarding; Demo/A navigation and product image/tag/form-builder checks passed during the sidebar repair. No replacement frontend was added.
- Exact final image comment check passed: independent View/Close comments, aligned caret, Enter posts once, Shift+Enter creates a line, mention selection does not post, and no public publication actions. The synthetic comment was deleted.
- Exact final image live read-view check passed committed customer changes, filtered lists, dashboard/report refresh, hidden-tab recovery, reconnect catch-up, expanded/selected account-tree state, dirty-form protection, guest and cross-site rejection. No browser errors were recorded.
- Exact final image transaction check passed: a draft payment leaves outstanding 2,500; submission changes the other browser to 2,493; cancellation restores 2,500. Filters remain intact. Synthetic payment cleanup restored the original accounting setting.
- Native checkbox/list/report-filter checks passed Company, Item, Customer, Supplier, invoices, Payment Entry, receivables/payables, Trial Balance and Inventory Balance on the preceding integration with unchanged control code.
- [Access foundation](access-foundation.md): 22 native fixture, 10 guarded-management and 13 actual session/API-key revocation checks passed on the final image, with synthetic users/profiles/roles/sessions and permission rows removed/restored. The fixture is deliberately narrow and opt-in.
- [Distributor workflow probe](distribution-workflows.md): partial receipts, two-batch FEFO, linked return, quarantine transfer, traceability and quantity reconciliation passed. Native Delivery Note and stock-updating Sales Invoice submissions rejected short-dated/quarantine inventory when those policies were configured. Policies and synthetic records were rolled back.

Host verification: 102 Python and 40 JavaScript tests passed. Graphify refreshed the app's code-only corpus to 219 nodes and 333 edges, without semantic extraction. Builds preserved native Desk/login assets. Sandbox process/temp restrictions were resolved by rerunning the checks with platform approval; those infrastructure failures were not reported as passing tests.

## Limits

This checkpoint does not complete the whole project. The limited access fixture is not a usable full business-role configuration. Purchased-feature enforcement across all native entry points, remaining trading/finance/recall/instrument workflows and operational alerts are still being implemented. Prepared snapshots and arbitrary custom widgets do not regenerate automatically. Real business/tax configuration, production hosts/domains, off-server recovery and owner/accountant acceptance remain outstanding. Administrator is an operator bypass, never a client permission test identity.

## Final local regression corrections

Budget Variance now returns HTTP 200 with an honest empty state when there are no budgets. A rollback-only populated probe matched native totals (budget 1,200,000; actual 3,000; variance 1,197,000). Company/report browser checks passed Demo/A/B on this image.

Comments now render the confirmed HTTP save immediately instead of depending on a document socket event. Exact-image normal and disconnected-socket checks passed, including delayed-event deduplication, retained draft on a denied save, keyboard/mentions and cleanup. No page reopening is needed. A lost HTTP response after a committed save remains an ambiguous-delivery case; no automatic retry is performed.

Bank direct/import duplicate IDs are rejected under a per-bank database advisory lock. Import rows use savepoints so post-insert submit failure leaves no draft. Native finance, bounded separate-connection lock timeout/release and simultaneous same-ID writers passed; exactly one row committed, and owned synthetic data was cleaned. See finance-workflows.md.

Provider oversight dashboard is deferred by the owner in favour of direct company URLs. The new whole-app multi-user simulation and scored HTML report are in progress, not completed. Production hosting remains unprovisioned.
