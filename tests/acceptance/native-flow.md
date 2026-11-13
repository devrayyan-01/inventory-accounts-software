# Phase 1 native ERPNext acceptance flow

This is a **synthetic evaluation only**. It must run on `acceptance.localhost`, a third isolated site/database in the development Compose project, after ERPNext is installed and before any company is configured. The script refuses other seed sites, existing companies, and pre-existing accounting or stock documents, including drafts. It never removes or amends a posted document. The user-configured `company-a.localhost` is outside this seed path. The separate test Compose project is reserved for `restore.localhost`. This flow uses ERPNext v16.55.0 with Frappe v16.56.0; source paths below are from the pinned `.vendor` trees.

## Source contract

- `erpnext/setup/setup_wizard/setup_wizard.py`: `setup_complete` installs fixtures, a PKR company with a standard chart and perpetual inventory, and defaults. `operations/install_fixtures.py` creates the fiscal year, price lists and named bank account.
- `erpnext/stock/doctype/batch/test_batch.py`: batched Item and Purchase Receipt with `batch_no` and `use_serial_batch_fields=1` use the native serial/batch bundle. The same fields are used on Delivery Note; expiry is checked by the native batch validation.
- `erpnext/stock/doctype/item/item.py`: enabling `has_batch_no` requires `Stock Settings.enable_serial_and_batch_no_for_item`. The script enables this native setting after setup and before creating the Item.
- `erpnext/stock/doctype/purchase_receipt/purchase_receipt.py`: `make_purchase_invoice` maps the receipt and item relationship.
- `erpnext/stock/doctype/delivery_note/delivery_note.py`: `make_sales_invoice` maps the delivery and item relationship without moving stock twice.
- `erpnext/accounts/doctype/payment_entry/payment_entry.py`: `get_payment_entry` builds a linked invoice payment. The scenario adjusts the native allocation to the required partial amount and sets distinct synthetic reference numbers/dates required for bank transactions before insertion and submission.
- `frappe/commands/utils.py`: `bench execute` resolves installed app methods first, then evaluates a Python expression. `__import__('runpy').run_path` is an explicit expression that works in this path; plain `runpy.run_path` is rejected by Frappe's installed-app check and is not imported for the expression fallback.

## Run

The development Compose backend mounts this directory read-only at `/opt/acceptance`. Run from the project root after creating `acceptance.localhost` in the development project. Do not run from the Frappe web console or on a live company.

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T backend bench --site acceptance.localhost execute "__import__('runpy').run_path('/opt/acceptance/native_flow.py')"
```

The first run creates and submits one capital Journal Entry, one Purchase Receipt and mapped Purchase Invoice, one Delivery Note and mapped Sales Invoice, and two linked Payment Entries. It prints a compact JSON summary with document IDs and balances. Repeating the same command performs read-only verification when the company already exists. A partial or altered flow fails with an error and requires manual investigation; do not delete records just to rerun it.

Read-only balance verification can be requested explicitly:

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T -e NATIVE_FLOW_MODE=verify backend bench --site acceptance.localhost execute "__import__('runpy').run_path('/opt/acceptance/native_flow.py')"
```

The same read-only `verify` mode may target `restore.localhost` after an isolated restore, using `.local/test/compose.env` and `deploy/compose.test.yaml` in that separate project. `run` is restricted to `acceptance.localhost` and `isolation` to `company-b.localhost`.

```powershell
docker compose --env-file .local/test/compose.env -f deploy/compose.yaml -f deploy/compose.test.yaml exec -T -e NATIVE_FLOW_MODE=verify backend bench --site restore.localhost execute "__import__('runpy').run_path('/opt/acceptance/native_flow.py')"
```

Verify site separation independently on B in the development project, whose backend must also mount this directory read-only:

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T -e NATIVE_FLOW_MODE=isolation backend bench --site company-b.localhost execute "__import__('runpy').run_path('/opt/acceptance/native_flow.py')"
```

## Expected observation

| Native result | PKR or quantity |
| --- | ---: |
| Capital contributed to bank | 20,000 |
| Purchase, 100 units at 100 | 10,000 |
| Sale, 30 units at 150 | 4,500 |
| Customer collection | 2,000 |
| Supplier payment | 4,000 |
| Bank balance | 18,000 |
| Stock quantity / value | 70 / 7,000 |
| Accounts receivable | 2,500 |
| Accounts payable | 6,000 |
| Sales less cost of goods sold | 1,500 |
| Assets / liabilities plus equity | 27,500 / 27,500 |

The script checks native GL Entries for the bank, inventory, debtor, creditor, capital, sales and cost of goods sold accounts. It also totals **all active GL Entries for the synthetic company** by their Account root type and rejects unexpected documents of any status among the six transaction types. This catches an extra posting to an otherwise unlisted asset or liability account. It checks Bin and batch quantities, Stock Ledger Entries, and invoice/payment/receipt/delivery links. Capture the JSON output and, during the Task 4 manual walkthrough, inspect the native General Ledger, Stock Ledger, Batch, Accounts Receivable/Payable, Profit and Loss, and Balance Sheet reports with company and date filters. Record actual outputs and discrepancies in `docs/evidence/phase-01-native-flow.md`. This script does not prove every report filter, authorization rule, or return workflow; record those separately in the native capability/gap matrix.

The final row is a balance check, not a substitute for the native Balance Sheet report. The expense and income accounts remain open in the current fiscal year, so the script adds the observed current profit to capital when reconciling liabilities and equity.
