"""Rollback-only populated Budget Variance probe on acceptance.localhost."""

from uuid import uuid4

import frappe
from frappe.utils import nowdate

from distribution_suite import report_scope
from erpnext.accounts.report.budget_variance_report import budget_variance_report as native
from erpnext.accounts.utils import get_fiscal_year


assert frappe.local.site == "acceptance.localhost", "Refusing to probe another site"
assert frappe.session.user == "Administrator", "Use the operator bench context"
company = report_scope.require_current_company()
fiscal_year = get_fiscal_year(nowdate(), company=company)[0]
accounts = frappe.get_all("Account", filters={"company": company, "is_group": 0, "root_type": "Expense"},
                          pluck="name", limit_page_length=20)
cost_centers = frappe.get_all("Cost Center", filters={"company": company, "is_group": 0},
                              pluck="name", limit_page_length=20)
assert accounts and cost_centers, "Acceptance site needs an expense account and leaf cost center"
pair = next(((account, cost_center) for account in accounts for cost_center in cost_centers
             if not frappe.db.exists("Budget", {"company": company, "account": account,
                                                "cost_center": cost_center, "docstatus": 1})), None)
assert pair, "Acceptance site needs an unused account/cost center budget pair"
account, cost_center = pair
token = uuid4().hex[:8]
amount = 1200000
budget_name = None
try:
    budget = frappe.get_doc({
        "doctype": "Budget", "company": company, "account": account,
        "cost_center": cost_center, "budget_against": "Cost Center",
        "from_fiscal_year": fiscal_year, "to_fiscal_year": fiscal_year,
        "budget_amount": amount, "distribution_frequency": "Yearly", "distribute_equally": 1,
        "action_if_annual_budget_exceeded": "Ignore",
        "action_if_accumulated_monthly_budget_exceeded": "Ignore",
        "description": "BUDGET PROBE " + token,
    }).insert()
    budget_name = budget.name
    budget.submit()

    filters = frappe._dict({"company": company, "from_fiscal_year": fiscal_year,
                            "to_fiscal_year": fiscal_year, "period": "Monthly",
                            "budget_against": "Cost Center", "budget_against_filter": [cost_center]})
    scoped = report_scope.run("Budget Variance Report", filters=filters)["result"]
    native_rows = native.execute(filters)[1]
    scoped_row = next(row for row in scoped if row["account"] == account and row["budget_against"] == cost_center)
    native_row = next(row for row in native_rows if row["account"] == account and row["budget_against"] == cost_center)
    assert scoped_row["total_budget"] == native_row["total_budget"] == amount
    assert scoped_row["total_actual"] == native_row["total_actual"]
    assert scoped_row["total_variance"] == native_row["total_variance"]
    RESULT = {"passed": True, "checks": ["submitted_budget_row", "budget_total_matches",
                                          "native_actual_parity", "native_variance_parity"],
              "budget": scoped_row["total_budget"], "actual": scoped_row["total_actual"],
              "variance": scoped_row["total_variance"], "rolled_back": True}
finally:
    frappe.db.rollback()

assert not budget_name or not frappe.db.exists("Budget", budget_name), "Synthetic budget survived rollback"
