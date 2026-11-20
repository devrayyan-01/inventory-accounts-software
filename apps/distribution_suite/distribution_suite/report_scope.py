"""Company boundary for the curated native query reports and their exports."""

import json
from collections import defaultdict

import frappe
from frappe.core.doctype.prepared_report import prepared_report
from frappe.desk import query_report
from frappe.desk.utils import pop_csv_params, send_report_email

from distribution_suite.company_scope import require_current_company


# The pinned v16 reports use company filters, except batch expiry, adapted below.
COMPANY_REPORTS = frozenset({
	"Trial Balance", "Balance Sheet", "Profit and Loss Statement", "Cash Flow",
	"General Ledger", "Accounts Receivable", "Accounts Payable",
	"Accounts Receivable Summary", "Accounts Payable Summary",
	"Sales Register", "Purchase Register", "Gross Profit",
	"Stock Balance", "Stock Ledger", "Stock Ageing",
	"Batch-Wise Balance History", "Batch Item Expiry Status",
	"Budget Variance Report",
})


def _allowed_filters(filters, company, *, require_company=False):
	if not isinstance(filters, dict) or (require_company and filters.get("company") != company):
		return False
	return (
		all(not filters.get(field) or filters[field] == company for field in ("company", "from_company", "to_company"))
		and (not filters.get("companies") or filters["companies"] == [company])
		and not filters.get("accumulated_in_group_company")
	)


def _scope(report_name, filters):
	"""Authorize the report first, then bind its filters to the site company."""
	query_report.get_report_doc(report_name)
	if report_name not in COMPANY_REPORTS:
		frappe.throw("This report has not been verified for company isolation.", frappe.PermissionError)
	company = require_current_company()
	if isinstance(filters, str):
		filters = json.loads(filters)
	if filters is None:
		filters = {}
	if not isinstance(filters, dict):
		frappe.throw("Invalid report filters.", frappe.PermissionError)
	filters = dict(filters)
	if not _allowed_filters(filters, company):
		frappe.throw("The report requests another company.", frappe.PermissionError)
	if snapshot := filters.pop("prepared_report_name", None):
		stored = frappe.db.get_value(
			"Prepared Report", snapshot, ["report_name", "filters", "owner"], as_dict=True
		)
		if not stored or stored["report_name"] != report_name or stored["owner"] != frappe.session.user:
			frappe.throw("Prepared report is not accessible.", frappe.PermissionError)
		stored_filters = json.loads(stored["filters"] or "{}")
		if not _allowed_filters(stored_filters, company, require_company=True):
			frappe.throw("Prepared report belongs to another company.", frappe.PermissionError)
		filters["prepared_report_name"] = snapshot
	filters["company"] = company
	return filters


@frappe.whitelist()
@frappe.read_only()
def run(report_name, filters=None, **kwargs):
	filters = _scope(report_name, filters)
	# Native custom defaults replace caller filters; these reports use their supplied filters.
	kwargs["are_default_filters"] = False
	return query_report.run(report_name, filters, **kwargs)


@frappe.whitelist()
def export_query():
	form_params = frappe._dict(frappe.local.form_dict)
	csv_params = pop_csv_params(form_params)
	query_report.clean_params(form_params)
	query_report.parse_json(form_params)
	report_name = form_params.report_name
	form_params.filters = _scope(report_name, form_params.filters)
	frappe.permissions.can_export(
		frappe.get_cached_value("Report", report_name, "ref_doctype"), raise_exception=True
	)
	if int(form_params.export_in_background or 0):
		user_email = frappe.get_cached_value("User", frappe.session.user, "email")
		frappe.enqueue(
			"distribution_suite.report_scope.run_export_query_job",
			user_email=user_email, form_params=form_params, csv_params=csv_params,
			queue="long", now=frappe.flags.in_test,
		)
		frappe.msgprint("Your report is being generated in the background.")
		return
	return query_report._export_query(form_params, csv_params)


def run_export_query_job(user_email, form_params, csv_params):
	# Workers execute under the enqueuing user in pinned Frappe. Recheck persisted arguments.
	form_params.filters = _scope(form_params.report_name, form_params.filters)
	report_name, extension, content = query_report._export_query(
		form_params, csv_params, populate_response=False
	)
	send_report_email(user_email, report_name, extension, content, attached_to_name=form_params.report_name)


@frappe.whitelist()
def make_prepared_report(report_name, filters=None):
	return prepared_report.make_prepared_report(report_name, _scope(report_name, filters))


@frappe.whitelist()
def get_reports_in_queued_state(report_name, filters):
	return prepared_report.get_reports_in_queued_state(report_name, _scope(report_name, filters))


class ReportCompanyScope:
	"""Cover native internal Report.get_data calls, including scheduled email reports."""

	def get_data(self, filters=None, **kwargs):
		return super().get_data(filters=_scope(self.name, filters), **kwargs)

	def execute_module(self, filters):
		if self.name == "Batch Item Expiry Status":
			return _batch_expiry(filters)
		if self.name == "Budget Variance Report":
			return _budget_variance(filters)
		return super().execute_module(filters)


def _budget_variance(filters):
	"""Run native budget formatting with company-scoped actual GL entries."""
	from frappe.utils import flt
	from erpnext.accounts.report.budget_variance_report import budget_variance_report as native
	from erpnext.accounts.utils import get_fiscal_year

	filters = frappe._dict(filters)
	native.validate_filters(filters)
	columns = native.get_columns(filters)
	if filters.get("budget_against_filter"):
		dimensions = filters.budget_against_filter
		if filters.get("budget_against") == "Cost Center":
			dimensions = native.get_cost_center_with_children(dimensions)
	else:
		dimensions = native.get_budget_dimensions(filters)
	dimensions = native.get_permitted_dimensions(filters.get("budget_against"), dimensions)
	if not dimensions:
		return columns, [], None, None

	budget_map = {}
	for budget in native.get_budget_records(filters, dimensions):
		actual = _budget_actual_transactions(budget.dimension, filters)
		budget_map.setdefault(budget.dimension, {}).setdefault(budget.account, {})
		for row in native.get_budget_distributions(budget):
			if not row.start_date or not row.end_date:
				continue
			months = native.get_months_in_range(row.start_date, row.end_date)
			if not months:
				continue
			monthly_budget = flt(row.amount) / len(months)
			for month_date in months:
				fiscal_year = get_fiscal_year(month_date)[0]
				month = month_date.strftime("%B")
				period = budget_map[budget.dimension][budget.account].setdefault(fiscal_year, {}).setdefault(
					month, {"budget": 0, "actual": 0}
				)
				period["budget"] += monthly_budget
				for transaction in actual.get(budget.account, []):
					if transaction.month_name == month and transaction.fiscal_year == fiscal_year:
						period["actual"] += flt(transaction.debit) - flt(transaction.credit)

	data = native.build_report_data(budget_map, filters)
	return columns, data, None, native.build_comparison_chart_data(filters, columns, data)


def _budget_actual_transactions(dimension_name, filters):
	from frappe.query_builder import CustomFunction
	from frappe.utils import cstr
	from erpnext.accounts.report.budget_variance_report import budget_variance_report as native

	budget_against = frappe.scrub(filters.get("budget_against"))
	monthname = CustomFunction("MONTHNAME", ["date"])
	gle = frappe.qb.DocType("GL Entry")
	budget = frappe.qb.DocType("Budget")
	query = (
		frappe.qb.from_(gle).from_(budget)
		.select(gle.account, gle.debit, gle.credit, gle.fiscal_year,
		        monthname(gle.posting_date).as_("month_name"), budget[budget_against].as_("budget_against"))
		.where(
			(budget.docstatus == 1) & (budget.company == filters.company)
			& (budget.account == gle.account) & (gle.company == filters.company)
			& (gle.fiscal_year >= filters.from_fiscal_year) & (gle.fiscal_year <= filters.to_fiscal_year)
			& (gle.is_cancelled == 0) & (gle.voucher_type != "Period Closing Voucher")
			& (budget[budget_against] == dimension_name)
		)
		.groupby(gle.name).orderby(gle.fiscal_year)
	)
	finance_book = frappe.get_cached_value("Company", filters.company, "default_finance_book")
	query = query.where(gle.finance_book.isin(["", cstr(finance_book)]) | gle.finance_book.isnull())
	if filters.get("budget_against") == "Cost Center" and dimension_name:
		cost_centers = native.get_cost_center_with_children([dimension_name])
		query = query.where(gle.cost_center.isin(cost_centers))
	else:
		query = query.where(budget[budget_against] == gle[budget_against])
	actual = {}
	for transaction in query.run(as_dict=True):
		actual.setdefault(transaction.account, []).append(transaction)
	return actual


def _batch_expiry(filters):
	"""Use company ledger quantities; Batch.batch_qty is shared across companies."""
	from frappe.core.doctype.user_permission.user_permission import get_user_permissions
	from frappe.permissions import get_allowed_docs_for_doctype
	from frappe.query_builder.functions import IfNull, Sum
	from frappe.utils import date_diff, flt, today
	from erpnext.accounts.report.utils import validate_date_range
	from erpnext.stock.doctype.company_restriction.company_restriction import get_allowed_masters_condition
	from erpnext.stock.report.batch_item_expiry_status import batch_item_expiry_status as native

	validate_date_range(filters)
	native.validate_filters(filters)
	batch = frappe.qb.DocType("Batch")
	query = (
		frappe.qb.from_(batch)
		.select(batch.name, batch.creation, batch.expiry_date, batch.item, batch.item_name, batch.stock_uom)
		.where((batch.disabled == 0) & (batch.expiry_date >= filters["from_date"])
		       & (batch.expiry_date <= filters["to_date"]))
		.orderby(batch.expiry_date).orderby(batch.creation)
	)
	if filters.get("item"):
		query = query.where(batch.item == filters["item"])
	if condition := get_allowed_masters_condition(batch.item, "Item"):
		query = query.where(condition)
	batches = query.run(as_dict=True)
	if not batches:
		return native.get_columns(), []

	sle = frappe.qb.DocType("Stock Ledger Entry")
	entry = frappe.qb.DocType("Serial and Batch Entry")
	condition = (sle.is_cancelled == 0) & (sle.company == filters["company"])
	warehouse_permissions = get_user_permissions().get("Warehouse", [])
	if warehouse_permissions:
		warehouses = get_allowed_docs_for_doctype(warehouse_permissions, "Stock Ledger Entry")
		if not warehouses:
			return native.get_columns(), []
		condition &= sle.warehouse.isin(warehouses)
	batch_nos = [row.name for row in batches]
	bundle_qty = (
		frappe.qb.from_(sle).inner_join(entry).on(entry.parent == sle.serial_and_batch_bundle)
		.select(entry.batch_no, Sum(entry.qty))
		.where(condition & entry.batch_no.isin(batch_nos)).groupby(entry.batch_no).run()
	)
	ledger_qty = (
		frappe.qb.from_(sle).select(sle.batch_no, Sum(sle.actual_qty))
		.where(condition & sle.batch_no.isin(batch_nos) & (IfNull(sle.serial_and_batch_bundle, "") == ""))
		.groupby(sle.batch_no).run()
	)
	quantities = defaultdict(float)
	for batch_no, quantity in [*bundle_qty, *ledger_qty]:
		quantities[batch_no] += flt(quantity)
	data = [
		[row.item, row.item_name, row.name, row.stock_uom, quantities[row.name], row.expiry_date,
		 date_diff(row.expiry_date, today()) if row.expiry_date else None]
		for row in batches if quantities[row.name] > 0
	]
	return native.get_columns(), data


def guard_prepared_report(doc, method=None):
	"""Protect direct Prepared Report inserts and later filter edits."""
	doc.filters = json.dumps(_scope(doc.report_name, doc.filters), separators=(",", ":"))


def prepared_report_has_permission(doc, ptype=None, user=None, debug=False):
	"""Native report permission alone does not isolate saved result attachments."""
	user = user or frappe.session.user
	if doc.owner != user or doc.report_name not in COMPANY_REPORTS:
		return False
	try:
		company = require_current_company()
		filters = json.loads(doc.filters or "{}")
	except (ValueError, TypeError, frappe.PermissionError):
		return False
	return _allowed_filters(filters, company, require_company=True)


def prepared_report_query_condition(user=None, doctype=None):
	user = user or frappe.session.user
	company = require_current_company()
	return _prepared_sql_condition(user, company)


def _prepared_sql_condition(user, company):
	reports = ", ".join(frappe.db.escape(name) for name in sorted(COMPANY_REPORTS))
	return (
		"`tabPrepared Report`.`owner` = " + frappe.db.escape(user)
		+ " AND `tabPrepared Report`.`report_name` IN (" + reports + ")"
		+ " AND CASE WHEN JSON_VALID(`tabPrepared Report`.`filters`) "
		"THEN JSON_UNQUOTE(JSON_EXTRACT(`tabPrepared Report`.`filters`, '$.company')) "
		"END = " + frappe.db.escape(company)
	)


def prepared_file_has_permission(doc, ptype=None, user=None, debug=False):
	if doc.attached_to_doctype != "Prepared Report":
		return True
	if not doc.attached_to_name:
		return False
	try:
		prepared = frappe.get_doc("Prepared Report", doc.attached_to_name)
	except frappe.DoesNotExistError:
		return False
	permission = "read" if ptype in ("read", "select") else "write"
	return prepared_report_has_permission(prepared, permission, user=user) and prepared.has_permission(permission, user=user)


def prepared_file_query_condition(user=None, doctype=None):
	user = user or frappe.session.user
	company = require_current_company()
	return (
		"(`tabFile`.`attached_to_doctype` IS NULL OR `tabFile`.`attached_to_doctype` != 'Prepared Report' "
		"OR EXISTS (SELECT 1 FROM `tabPrepared Report` WHERE `tabPrepared Report`.`name` = `tabFile`.`attached_to_name` "
		"AND " + _prepared_sql_condition(user, company) + "))"
	)
