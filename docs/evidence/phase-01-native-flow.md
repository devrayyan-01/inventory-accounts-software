# Native accounting and inventory baseline

Observed 13 November 2026 on isolated `acceptance.localhost`, Frappe 16.56.0 / ERPNext 16.55.0 / custom app 0.0.1. No sample transactions were inserted into user-configured Company A.

`tests/acceptance/native_flow.py` completed using native Company setup, Journal Entry, Purchase Receipt, mapped Purchase Invoice, Delivery Note, mapped Sales Invoice and linked Payment Entries. Initial execution identified the native batch activation setting; the failed run rolled back, verified by zero Company/master/transaction counts. The corrected script explicitly enables that setting and rejects existing unrelated activity.

| Check | Observed |
| --- | ---: |
| Capital contribution | PKR 20,000 |
| Purchase: 100 units at 100 | PKR 10,000 |
| Sale: 30 units at 150 | PKR 4,500 |
| Customer receipt / supplier payment | PKR 2,000 / 4,000 |
| Bank | PKR 18,000 |
| Closing stock | 70 units / PKR 7,000 |
| Receivables / payables | PKR 2,500 / 6,000 |
| Revenue / cost of goods sold | PKR 4,500 / 3,000 |
| Profit | PKR 1,500 |
| Assets / liabilities plus equity and current profit | PKR 27,500 / 27,500 |

The script verifies native document links, all expected company transaction-document sets, batch identity/expiry, serial-batch bundles, Bin and Stock Ledger records, seven named account balances and all active GL entries grouped by account root type. Extra documents or differences fail; expected values are not adjusted to fit output. Company B has zero synthetic company/master/transaction records.

`tests/acceptance/native_reports.py` also executed the actual native Trial Balance, Profit and Loss, Balance Sheet and Stock Ledger report functions with company/fiscal-year filters. Trial Balance closing debit and credit totals both equal PKR 30,500. P&L reports income 4,500, expense 3,000, profit 1,500. Balance Sheet reports assets 27,500, liabilities 6,000, capital 20,000 and provisional current profit 1,500. Stock Ledger shows +100/-30 and closing 70/7,000.

## Capability boundaries

| Requirement | Foundation finding |
| --- | --- |
| Batch/expiry, stock movements, valuation | Native and configuration-dependent; demonstrated for one synthetic batch |
| Receiving, delivery, invoicing and linked partial payments | Native; demonstrated end-to-end |
| GL, trial balance, P&L and balance sheet | Native; numerical report outputs reconciled |
| Separate company books | Separate native sites/databases; baseline login/data isolation checked |
| Simple custom interface and central company console | Native Desk customisation and central console work; the separate preview was removed |
| Hierarchy and granular operational permissions | Phase 2 configuration/custom policy and negative testing |
| Near-expiry allocation policies, recalls/claims, bank-instrument workflows | Later business phases; not proved by this baseline |
| Pakistan tax/FBR and banking integrations | Separate verified integration work; not installed by this foundation |

This baseline does not establish all return/tax/discount/valuation-method combinations or accountant approval of real opening balances.
