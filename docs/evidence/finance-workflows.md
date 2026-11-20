# Finance workflow: synthetic local probe

20 November 2026. `tests/acceptance/finance_workflows.py` ran with exit 0 on `acceptance.localhost` against candidate image `inventory-accounts@sha256:0dec2fc1d675438e5d0adfad5a9f32e565970b20fcbc08688658f948b4525ce1`. It submits synthetic Journal Entries, Payment Entries and Bank Transactions, checks native Trial Balance and GL rows, then rolls back in `finally`. Repeated runs found no retained probe transaction ID or payment modes. Demo and Company A/B were untouched. No external bank action was attempted.

Run from the active worktree:

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T backend bench --site acceptance.localhost execute "__import__('runpy').run_path('/opt/acceptance/finance_workflows.py')"
```

## Verified native behavior

| Flow | Observed result |
| --- | --- |
| Capital and expense journals | Capital contribution PKR 1,000 (bank debit, capital credit) and ordinary expense PKR 50 (expense debit, bank credit) submitted. |
| Opening entry | A separate PKR 200 bank/capital Journal Entry with voucher type `Opening Entry` acquired `is_opening = Yes` both on the document and its GL Entry. This tests the native flag; it is not an accountant-approved opening import. |
| Cheque and pay order preparation | Two synthetic bank-type Mode of Payment records and two supplier Payment Entries for PKR 100 each retained distinct mode, reference number and reference date. These entries were bookkeeping records, not actual instrument issuance or bank execution. |
| Bank reconciliation | Two PKR 100 withdrawal Bank Transactions started unallocated, matched their Payment Entries, became Reconciled, and set clearance dates. Unreconciling the cheque removed its clearance and restored PKR 100 unallocated; matching again restored reconciliation. |
| Trial Balance and GL | Bank closing debit moved 18,000 → 18,950; capital closing credit 20,000 → 21,200; Creditors closing credit 6,000 → 5,800; Administrative Expenses closing debit 0 → 50. GL debits minus credits for the five synthetic vouchers summed to zero. |

## Duplicate statement-row finding and candidate fix

Before the candidate, the probe submitted a second Bank Transaction with the same bank account, date, withdrawal amount, currency and `transaction_id`. ERPNext accepted it under a different document name as Unreconciled. The pinned native `bank_transaction_upload.create_bank_entries` iterates statement rows using `insert()` and `submit()` with no duplicate-row check. `BankTransaction.validate_duplicate_references` checks duplicate **voucher allocations inside one transaction**, not duplicate imported transactions.

The candidate guard normalizes the ends of a statement ID, resolves the canonical Bank Account, excludes cancelled transactions, and uses one MariaDB advisory lock per bank account with a current `FOR UPDATE` read. The lock is released after commit or rollback. The import override retains native column mapping and permissions, and adds a savepoint around each row's insert and submit. Six host tests passed.

On the exact candidate image, direct duplicate submission was denied. The import adapter processed three synthetic mapped rows: one repeated cheque ID failed, one injected submit failure after insert failed and left no draft, and one distinct ID succeeded. The result was `success=1, errors=2`; the full transaction was rolled back. Two identical no-ID rows remained permitted, deliberately: date/amount alone cannot identify a duplicate reliably. A real CSV/XLSX upload UI was not exercised; the import function received the mapped columns and rows directly.

Separate bench processes also tested the advisory lock: the holder acquired it, a second connection failed closed after 5.02 seconds, and a later connection reacquired it after rollback. A committed two-writer probe used unique synthetic document names to avoid unrelated Frappe naming-series contention. Of two simultaneous writers using the same bank account and transaction ID, one committed and one was denied; verification found exactly one submitted row. The probe cancelled/deleted that row and its synthetic Bank Account and Bank, then verified cleanup. An initial run using the shared naming series produced one commit and one naming-series deadlock; its synthetic records were also cleaned before the isolated rerun.

## Limits and next decisions

- Cheque/pay-order lifecycle fields for issued, delivered, voided, expired, stop-payment, or bank-confirmed state were not observed in this native Payment Entry flow. A reference number and clearance date alone do not establish that lifecycle. Decide the business states and authorization before implementation.
- The duplicate rule depends on a stable bank-provided transaction ID. Blank IDs remain outside automatic deduplication and need import review. The candidate was tested with direct records, mapped import rows, lock contention and simultaneous writers; different database collations and long production imports remain untested.
- A native Period Closing Voucher requires a completed, fresh, company-wide Stock Closing Entry for its end date. Its submit path may generate a Process Period Closing Voucher or enqueue work for large GLs. Submitting one against the shared synthetic baseline could escape the rollback-only boundary, so closing and reversal were source-reviewed but not executed. Test in a dedicated disposable snapshot after accountant-approved policy and stock-closing preparation.
- Opening balances, expense classifications, bank statement format, reconciliation tolerances, authority to amend or unreconcile, and period correction rules need accountant and owner acceptance. This probe makes no tax or statutory claim.
