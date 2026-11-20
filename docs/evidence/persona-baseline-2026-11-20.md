# Synthetic persona baseline — 20 November 2026

This is native ERPNext role behavior on `acceptance.localhost`. The proposed v2 functional/cost policy is **not installed**. No Company A, Company B, or Demo identities or permissions were changed.

The guarded fixture created 12 synthetic users: three each for Admin (`Sales User`, `Stock User`, `Accounts User`), Sales (`Sales User`), Warehouse (`Stock User`), and Accounts (`Accounts User`). Effective roles were the assigned roles plus Frappe's `All`, `Guest`, and `Desk User`; no staff user had `System Manager` or `Administrator`. Native welcome mail was disabled. After the UI scenarios, all 12 synthetic users and their sessions were removed. Credentials were kept only in an ignored local file and were never committed; these accounts are no longer usable.

Actual HTTP against the existing backend: 12/12 accounts logged in and returned their own identity; four distinct sessions completed one synchronized Customer list read. Across 44 non-login scenarios, 32 passed, five failed the intended policy, and seven directory-visibility scenarios require policy review. The 56 machine-readable rows, including the 12 login checks, are in [http-personas.json](production-readiness/http-personas.json) with `id`, `area`, `role`, `action`, `expected`, `observed`, `status`, and `evidence`. The runner reported 44 passes, five failures, seven review/blocked rows in total.

| Intended-policy gap | Native HTTP evidence |
| --- | --- |
| Sales default must hide purchase cost | Direct Item JSON HTTP 200 included nonzero `last_purchase_rate` and `valuation_rate` fields. |
| Warehouse default must hide purchase cost | Same direct Item JSON exposure. |
| Warehouse cannot post or cancel a Purchase Receipt | `frappe.client.has_permission` returned true for both submit and cancel on a seeded receipt. This is a permission check, not a committed transaction attempt. |
| Accounts cannot post a Payment Entry without Admin approval | Native permission method returned true for submit on a seeded payment. This is a permission check, not a committed transaction attempt. |

Sales and Warehouse received HTTP 403 for Gross Profit with the native UI's required filters; Admin and Accounts received HTTP 200. All cohorts could call a limited User list; Admin and Accounts could call a limited Role list. These are marked for review, not as security failures: peer User direct read returned HTTP 403, and native User/Role write permission checks were false. The probe did not try arbitrary User/Role mutations.

The fixture and runner are [`persona_fixture.py`](../../tests/acceptance/persona_fixture.py), [`persona_http.py`](../../tests/acceptance/persona_http.py), and [`persona_scenarios.json`](../../tests/acceptance/persona_scenarios.json). The runner made no business document writes. UI workflow, field-level cost enforcement on every resource/report/export, actual submit/cancel denial, cross-site isolation under these personas, and release readiness still require broader acceptance. Cleanup completed after coordinated UI testing; see [cleanup evidence](production-readiness/cleanup.json). The detailed bounded browser outcomes and unresolved workflows are in [the readiness report](production-readiness/report.html).
