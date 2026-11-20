# Native trading workflows: synthetic local probe

20 November 2026. `tests/acceptance/trading_workflows.py` ran twice with exit 0 on `acceptance.localhost` in the existing development backend. It checks that its unique Item and UOM identifiers are absent, submits native transactions, asserts Stock Ledger, Bin and GL values, and rolls back in `finally`. The second successful run demonstrates that those identifiers were not retained. It did not write to Demo or Company A/B and did not start a container.

Run from the active project worktree:

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T backend bench --site acceptance.localhost execute "__import__('runpy').run_path('/opt/acceptance/trading_workflows.py')"
```

## Scenario and observed results

| Native document sequence | Checked result |
| --- | --- |
| Item UOM conversion and Purchase Order | One synthetic box equals 10 stock units. Order for 2 boxes maps to 20 units. |
| Purchase Receipt and mapped Purchase Invoice | Receipt held 20 paid units at PKR 100 each plus 2 separate bonus units at zero rate. Invoice total remained PKR 2,000; the bonus stock movement carried zero value. |
| Supplier return and debit note | Native return against the receipt removed 1 box (10 stock units, PKR 1,000 value). Native Purchase Invoice return against the original invoice created a PKR −1,000 debit note. Both return links were checked. |
| Partial deliveries and backorder | Sales Order for 8 units first delivered 3 (37.5%, 5 pending). The second mapped Delivery Note proposed exactly 5, then completed delivery to 100%. Mapped invoices were PKR 450 and 750. |
| Customer return and credit note | Native return against the second Delivery Note restored 2 units (PKR 200 stock value). Native Sales Invoice return against the second invoice created a PKR −300 credit note. Both return links were checked. |
| Final stock and books | Main item: 4 units / PKR 400. Bonus item: 2 units / PKR 0. Net debit balances: Debtors 900, Stock In Hand 400, Cost of Goods Sold 600. Net credit balances: Creditors 1,000, Sales 900. Each side sums to PKR 1,900. Six Stock Ledger movements match the expected quantities and values exactly. |

Native mappings used the pinned ERPNext `purchase_order.make_purchase_receipt`, `purchase_receipt.make_purchase_invoice`, `sales_order.make_delivery_note`, `delivery_note.make_sales_invoice`, and `sales_and_purchase_return.make_return_doc`. No distributor-specific business code was needed for these cases.

## Operational limits

- The stock return and credit/debit note are separate native documents linked to their original receipt/delivery and invoice. This probe made their quantities agree, but it did not prove a mandatory rule that prevents a mismatched note and physical return. Business reconciliation controls remain to be chosen.
- The free units used a separate zero-rate item and an explicit native zero-valuation allowance. A same-item bonus line, promotion rule, supplier claim, landed cost, and actual pricing policy were not tested.
- This covers one warehouse, one base currency, and no taxes. Credit/discount approval, delivery proof, concurrent last-unit allocation, print formats, and real customer/supplier acceptance remain open.
- A negative debit or credit note is a bookkeeping correction in this probe. It does not execute a bank payment or establish any tax treatment.
