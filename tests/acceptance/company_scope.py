"""Rollback-only native company-report probe for acceptance.localhost after image build.

Run inside the existing backend with bench --site acceptance.localhost execute
"__import__('runpy').run_path('/opt/acceptance/company_scope.py').get('RESULT')".
Synthetic Prepared Report rows are rolled back; no jobs are enqueued.
"""

import json
from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.core.doctype.file.file import has_permission as native_file_permission
from frappe.core.doctype.prepared_report.prepared_report import PreparedReport
from frappe.permissions import has_controller_permissions

from distribution_suite import report_scope


assert frappe.local.site == "acceptance.localhost", "Refusing to probe another site"
assert frappe.session.user == "Administrator", "Use the existing operator bench context"

companies = frappe.get_all("Company", filters={"is_group": 0}, pluck="name", limit_page_length=2)
assert companies, "Acceptance site needs a company"
company = frappe.conf.get("distribution_company") or companies[0]
assert frappe.db.exists("Company", company), "Configured company is absent"
other = next((name for name in companies if name != company), "OTHER COMPANY")
original = frappe.conf.get("distribution_company")
checks = []


def denied(label, action):
    try:
        action()
    except frappe.PermissionError:
        checks.append(label)
    else:
        raise AssertionError(f"Unexpected grant: {label}")


try:
    frappe.conf["distribution_company"] = company
    hooks = frappe.get_hooks("override_whitelisted_methods")
    assert "distribution_suite.report_scope.run" in hooks["frappe.desk.query_report.run"]
    checks.append("native_run_hook")

    denied("other_company_query_report", lambda: report_scope.run("General Ledger", {"company": other}))
    denied("other_company_internal_report", lambda: frappe.get_doc("Report", "General Ledger").get_data({"company": other}))
    unsupported = next((name for name in ("Consolidated Trial Balance", "Stock Ledger Variance")
                        if name not in report_scope.COMPANY_REPORTS and frappe.db.exists("Report", name)), None)
    assert unsupported, "Acceptance site needs an unreviewed standard report"
    denied("unsupported_report", lambda: report_scope.run(unsupported, {"company": company}))

    result = report_scope.run("Batch Item Expiry Status", {
        "from_date": "2026-01-01", "to_date": "2026-12-31", "company": company,
    })
    assert "columns" in result and "result" in result
    checks.append("scoped_batch_expiry_executes")

    # Simulate a legacy foreign-company snapshot. The native File hook grants
    # its owner read access before consulting its parent Prepared Report.
    with patch.object(PreparedReport, "after_insert", lambda self: None):
        snapshot = frappe.get_doc({"doctype": "Prepared Report", "report_name": "General Ledger",
                                   "filters": json.dumps({"company": company})}).insert(ignore_permissions=True)
    probe_user = "company-scope-probe@example.invalid"
    frappe.db.set_value("Prepared Report", snapshot.name,
                        {"owner": probe_user, "filters": json.dumps({"company": other})},
                        update_modified=False)
    owned_file = SimpleNamespace(doctype="File", name="synthetic-file", owner=probe_user,
                                 is_private=1, attached_to_doctype="Prepared Report",
                                 attached_to_name=snapshot.name)
    assert native_file_permission(owned_file, "read", user=probe_user)
    assert not has_controller_permissions(owned_file, "read", user=probe_user)
    checks.append("foreign_snapshot_file_owner_denied")
finally:
    frappe.conf["distribution_company"] = original
    frappe.db.rollback()

RESULT = {"passed": True, "checks": checks, "rolled_back": True}
