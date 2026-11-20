# Current-company report boundary — 20 November 2026

## Exact local image and scope

Verified against backend image `sha256:0dec2fc1d675438e5d0adfad5a9f32e565970b20fcbc08688658f948b4525ce1` in the existing five-container local stack. Demo, Company A and Company B remain independent sites. Demo's configured current company is Demo Distribution; its additional `company 1` record was preserved. No production hosting or client role activation was part of this check.

The server binds the 15 curated reports, the two native Receivable/Payable Summary destinations, and the Budget Variance dashboard report to the configured or sole company. Unknown reports fail closed. Query-report API, foreground/background export, prepared-report creation and lookup, internal `Report.get_data`, and prepared-report document/list/file permission paths have dedicated guards. Batch Item Expiry Status uses company-filtered stock ledger quantities instead of shared `Batch.batch_qty`. Budget Variance retains native budget layout/calculation while filtering both Budget and GL Entry by company. The UI hides current-company and group-consolidation fields while keeping date, warehouse and party filters.

## Verification

- `python -m unittest tests.test_report_scope tests.test_company_scope -v`: 25 passed, including Budget Variance entrypoint and budget/GL company query predicates.
- `python -m compileall -q tests/acceptance/company_report_ui.py apps/distribution_suite/distribution_suite/report_scope.py`: passed.
- Native `bench --site acceptance.localhost execute` of `tests/acceptance/company_scope.py`: six checks passed; rollback confirmed. It exercised a foreign-company query report, internal `Report.get_data`, an unsupported report, scoped batch-expiry execution, and a synthetic legacy foreign-company Prepared Report whose owned File would be readable under pinned native File permission but was denied by the installed controller hook. The synthetic snapshot was rolled back and no job was queued.
- `python tests/acceptance/company_report_ui.py`: passed on Demo, Company A and Company B. All three settings links opened their exact current Company form. General Ledger, Trial Balance, Accounts Payable and Accounts Receivable returned HTTP 200 with result arrays under current-company filters; both native Summary buttons routed and returned HTTP 200. A direct foreign-company General Ledger API request was denied on each site. No browser page errors were observed.
- `python tests/acceptance/budget_variance_ui.py`: Demo's Budget Variance dashboard chart made two current-company report requests, both HTTP 200; the widget had no error. Demo has no persisted budgets, so it displayed the native empty-state message. Before this fix, the same report requests returned HTTP 403 and the chart could not load.
- Native `bench --site acceptance.localhost execute` of `tests/acceptance/budget_variance.py`: a synthetic submitted budget produced a populated row: budget 1,200,000, actual 3,000, variance 1,197,000. Scoped actual and variance matched pinned native report output. The probe rolled back the budget and asserted no record remained. This covers a populated path; it does not create a second-company GL fixture.

| Site | Current company | General Ledger | Trial Balance | Payable | Receivable | Payable Summary | Receivable Summary |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Demo | Demo Distribution | 17 | 24 | 2 | 2 | 2 | 2 |
| Company A | Savtech | 3 | 1 | 0 | 0 | 0 | 0 |
| Company B | TEST Company B - Not Production | 3 | 1 | 0 | 0 | 0 | 0 |

The earlier image returned HTTP 403 when the native Payable Summary button opened its report. The final image includes both Summary reports in the scoped allowlist; the browser test passed those exact routes.

## Boundary of this evidence

Pinned Frappe source shows `download_attachment` calls Prepared Report `has_permission("read")`, while CSV conversion and deletion call `check_permission("read")` before their work. For non-Administrator users, these pass through the installed Prepared Report controller hook. A separate File hook closes native File owner/share shortcuts for attached snapshots. The acceptance probe checked the installed controller path and rolled-back synthetic records; it did not perform HTTP downloads, deletion, conversion, or queued export delivery under a real client identity. Foreground/background export and snapshot checks also have host regression tests, but no end-to-end export-file comparison here.

Native Administrator short-circuits document permissions and is an operator account, not a client security test. The Budget Variance company predicates have a host query-construction test and a populated single-company native calculation check; a two-company ledger adversarial runtime fixture remains unrun. Generic Report Builder and business DocType exports are separate paths governed by native roles and user permissions; this report increment does not establish complete client data isolation across those APIs.
