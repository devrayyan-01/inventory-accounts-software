# Report and live-view recovery checkpoint

Verified 21 November 2026 on `inventory-accounts@sha256:49ba605f79516ac9aa65e17b45ed88301d7ba33c1e7c5cc15f77de4cd31a6c7c`. Only the existing five local services were used; no database migration occurred. The previous `db6542d22bc80b0d9a303d89956352328bd611da69ec0e8b1c3d221fc59fbb31` image is retained for recovery.

The pinned native report loader previously left an unhandled rejection and stale report content after denied metadata. The build patch returns and handles its own load promise, clears the failed report state and allows a fresh load on revisit. It retains native server authorization. The Accounts browser opened General Ledger before and after two expected Inventory Ledger denials; both allowed reads returned HTTP 200, both denials HTTP 403, with no browser exceptions. See [retained result](report-denial-recovered.json).

Live tree refresh previously discarded updates while search was active. It now coalesces them until search clears or native tree reload resets the input, then reads current data while retaining expansion/selection state. The final two-browser suite passed all 18 checks, including reconnect/visibility catch-up, filtered lists, reports, search-clear, reload and dirty-form preservation, with no browser errors. See [retained result](live-recovery-recheck.json). It creates and removes synthetic Customers only.

Host verification: 110 Python tests and 47 JavaScript tests passed, including the three native report-loader regressions. The report test applies the actual checked-in patch to a temporary vendor source copy by default; setting `FRAPPE_QUERY_REPORT_SOURCE` checks an extracted deployed file instead. Native gateway syntax and backend health passed. Independent functional review found no remaining material report/tree issue after its two findings were corrected.

The 12-user HTTP rerun and native limit checks were run on the earlier image named in their own evidence. All twelve temporary users and sessions were removed after the final Accounts browser check. The finance rollback probe ran on image `125f88a7c6fcf408704694c551e8d767cc6e5ec60a274cc6ee5aa97b2812d49a`; its [result](finance-recheck.json) covers journals, bank imports/reconciliation and balanced ledger deltas, not the full instrument lifecycle.

The same scoring rubric remains in effect. Client profiles, approvals, prepared snapshots/custom widgets, remaining workflows, vendor maintenance and production checks are open. Passing these targeted regressions does not complete the full simulation or security review.
