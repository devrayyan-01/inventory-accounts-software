# Distributor workflows: local acceptance probe

20 November 2026. This is synthetic, transactional evidence on `acceptance.localhost` in the existing development backend. No Company A, Company B or Demo transaction was changed. The probe submits native ERPNext documents, reads native reports, and rolls back in `finally`. A second run succeeded with the same guarded identifiers, confirming that the first run did not retain them. The CLI's final commit follows the rollback and therefore has no probe records to commit.

Run from the active project worktree:

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T backend bench --site acceptance.localhost execute "__import__('runpy').run_path('/opt/acceptance/distribution_workflows.py')"
python -m unittest tests.test_distribution_policy -v
```

The first command exited 0 with this observed result:

```json
{"batch_reconciliation_differences": [], "delivery_batch_quantities": {"P1A-DIST-EARLY-PROBE": 20.0, "P1A-DIST-LATE-PROBE": 5.0}, "disabled_batch_excluded": true, "native_batch_report_document_types": ["Delivery Note", "Purchase Receipt", "Stock Entry"], "near_expiry_batches": ["P1A-DIST-EARLY-PROBE"], "purchase_order_received_percent": 100.0, "purchase_receipt_quantities": [20, 30], "quarantine_delivery_denied": true, "quarantine_quantity": 5, "quarantine_stock_invoice_denied": true, "return_batch_quantities": {"P1A-DIST-EARLY-PROBE": 5.0}, "saleable_late_batch_quantity": 20, "scoped_expiry_quantities": {"P1A-DIST-EARLY-PROBE": 5.0, "P1A-DIST-LATE-PROBE": 25.0}, "short_shelf_life_delivery_denied": true, "short_shelf_life_stock_invoice_denied": true, "site": "acceptance.localhost", "stock_balance_quantity": 30}
```

The six isolated policy unit tests passed. A later run against candidate image `3f71` exercised the configured policy through native document submission and the scoped expiry report. Both Delivery Note and stock-updating Sales Invoice rejected a 60-day batch under a temporary 90-day minimum, and both rejected an outward row from the quarantine warehouse. Each rejected attempt used a savepoint; the probe restored the three changed `frappe.conf` keys and rolled back the full transaction. A repeated run passed with the same guarded item and batch identifiers.

## Native behavior observed

| Case | Evidence |
| --- | --- |
| Partial purchase receipts and batches | A 50-unit Purchase Order mapped to receipts of 20 and 30 units in separate expiring batches; `per_received` reached 100%. |
| FEFO, two batches | With native Stock Settings `pick_serial_and_batch_based_on = Expiry`, a 25-unit Sales Order mapped to a Delivery Note that consumed 20 from the earlier batch and 5 from the later batch. The native bundle held both allocations. |
| Sales return | The mapped 5-unit return was submitted against the Delivery Note. Its native bundle returned 5 units to a batch in the original delivery, restoring total stock to 30. Return allocation selected the earlier batch; operators should inspect it for the actual goods returned. |
| Quarantine separation | A 5-unit native Material Transfer moved later-batch stock to a dedicated quarantine warehouse. Main warehouse later-batch quantity became 20; quarantine quantity became 5. The Serial and Batch Summary showed both warehouse legs. |
| Expiry and disabled batch | Native Batch Item Expiry Status returned the batch expiring within 90 days. Disabling the in-stock later batch removed it from the native available-batch query for normal outward allocation. |
| Trace and reconcile | Serial No and Batch Traceability linked the earlier batch to Purchase Receipt and Delivery Note. Native Stock Balance showed 30 before quarantine transfer. Stock Qty vs Batch Qty returned no discrepancy rows; this report intentionally emits mismatches only. |
| Scoped expiry reconciliation | The configured-company Batch Item Expiry Status adapter reported 5 units in the earlier batch and 25 in the later batch after the return and quarantine transfer. The 25 includes 20 saleable and 5 quarantined units; total 30 matches native stock. |

The pinned source shows that native available-batch selection excludes disabled and expired batches and sorts by expiry when configured (`.vendor/erpnext/erpnext/stock/doctype/serial_and_batch_bundle/serial_and_batch_bundle.py`, `get_available_batches` / `get_auto_batch_nos`). This is an observed query and source property, not a complete proof of every manual batch entry path.

## Opt-in policy guard prepared

`distribution_suite.distribution.policy.validate_outbound` is wired to `before_submit` on Delivery Note and stock-updating Sales Invoice in candidate image `3f71`. It reads site config `distribution_minimum_remaining_shelf_life_days` (integer, default 0) and `distribution_quarantine_warehouses` (list of exact warehouse names, default empty). Neutral defaults preserve the native flow. Invalid configuration, including a warehouse that does not belong to the transaction company, fails closed. When enabled, it checks explicit or bundle batch allocations, requires a dated batch for the shelf-life rule, and rejects outward stock from listed quarantine warehouses. It skips invoice-only records and inward returns. No real business threshold or warehouse name has been chosen; the test used temporary values and restored them.

## Remaining acceptance and policy decisions

- Set the minimum shelf-life threshold and quarantine warehouse list with the business owner. The two native submit paths were tested for explicit batch fields; generated bundle-only paths and positive submission under active policies remain to be verified.
- Native disabled-batch selection is covered. Explicit/manual expired or disabled batch submission, return into a disabled batch, and item-level minimum shelf life on purchase receipt have not been tested end to end.
- The dedicated warehouse separates stock. With the temporary opt-in policy, the submission hooks rejected both stock-moving sale paths from it. Role permissions and operational release/disposition steps need separate acceptance.
- Native stock and batch reports, plus configured-company expiry quantities, were reconciled for this single-company synthetic site. Cross-company report access is separate work. Currency valuation by batch, landed cost, supplier returns, purchase invoice matching, partial deliveries, approvals, concurrent last-unit allocation, and report print/export remain unverified here.
- No tax, licensing, or accountant policy has been inferred from this synthetic scenario.
