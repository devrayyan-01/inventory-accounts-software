"""Read-only native report proof for the Phase 1 synthetic company."""

import json

import frappe
from frappe.utils import flt, getdate

from erpnext.accounts.report.balance_sheet.balance_sheet import execute as balance_sheet
from erpnext.accounts.report.profit_and_loss_statement.profit_and_loss_statement import execute as profit_and_loss
from erpnext.accounts.report.trial_balance.trial_balance import execute as trial_balance
from erpnext.stock.report.stock_ledger.stock_ledger import execute as stock_ledger


COMPANY = "Phase 1 Evaluation A"
ITEM = "P1A-SYNTHETIC-BATCH-ITEM"
MARKER = "P1A-NATIVE-FLOW-2026"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def amounts(rows):
    return [flt(row["value"], 2) for row in rows]


def main():
    require(frappe.local.site in ("acceptance.localhost", "restore.localhost"), "Wrong site for native report proof")
    company = frappe.db.get_value("Company", COMPANY, ["abbr", "country", "default_currency", "default_warehouse"], as_dict=True)
    require(company and (company.abbr, company.country, company.default_currency) == ("P1A", "Pakistan", "PKR"), "Expected synthetic company is absent or differs")
    posting_date = frappe.db.get_value("Journal Entry", {"company": COMPANY, "user_remark": MARKER, "docstatus": 1}, "posting_date")
    require(posting_date, "Synthetic capital journal is absent")
    fiscal_year_name = str(getdate(posting_date).year)
    fiscal_year = frappe.get_doc("Fiscal Year", fiscal_year_name)
    require(getdate(fiscal_year.year_start_date) <= getdate(posting_date) <= getdate(fiscal_year.year_end_date), "Posting date is outside its fiscal year")
    start, end = str(fiscal_year.year_start_date), str(fiscal_year.year_end_date)

    tb_filters = frappe._dict({"company": COMPANY, "fiscal_year": fiscal_year_name, "from_date": start, "to_date": end, "show_net_values": 1})
    _, tb_rows = trial_balance(tb_filters)
    expected = {
        "P1A Synthetic Bank": (18000, 0),
        "Stock In Hand": (7000, 0),
        "Debtors": (2500, 0),
        "Creditors": (0, 6000),
        "Capital Stock": (0, 20000),
        "Sales": (0, 4500),
        "Cost of Goods Sold": (3000, 0),
    }
    for account_name, (debit, credit) in expected.items():
        matches = [row for row in tb_rows if row.get("acc_name") == account_name and not row.get("is_group_account")]
        require(len(matches) == 1, f"Trial Balance account missing or duplicated: {account_name}")
        require((flt(matches[0].get("closing_debit"), 2), flt(matches[0].get("closing_credit"), 2)) == (debit, credit), f"Trial Balance differs for {account_name}")
    tb_total = tb_rows[-1]
    require((flt(tb_total.get("closing_debit"), 2), flt(tb_total.get("closing_credit"), 2)) == (30500, 30500), "Trial Balance total differs")

    financial_filters = frappe._dict({"company": COMPANY, "from_fiscal_year": fiscal_year_name, "to_fiscal_year": fiscal_year_name, "period_start_date": start, "period_end_date": end, "filter_based_on": "Fiscal Year", "periodicity": "Yearly", "accumulated_values": 1})
    pl_result = profit_and_loss(frappe._dict(financial_filters))
    require(pl_result and len(pl_result) >= 5, "Profit and Loss report missing")
    pl = amounts(pl_result[4])
    require(pl == [4500, 3000, 1500], f"Profit and Loss summary differs: {pl}")
    bs_result = balance_sheet(frappe._dict(financial_filters))
    require(bs_result and len(bs_result) >= 5, "Balance Sheet report missing")
    bs = amounts(bs_result[4])
    require(bs == [27500, 6000, 20000, 1500] and bs[0] == sum(bs[1:]), f"Balance Sheet summary differs: {bs}")

    stock_filters = frappe._dict({"company": COMPANY, "item_code": [ITEM], "warehouse": company.default_warehouse, "from_date": start, "to_date": end})
    _, stock_rows = stock_ledger(stock_filters)
    movements = [row for row in stock_rows if row.get("voucher_type") in ("Purchase Receipt", "Delivery Note")]
    require(len(movements) == 2, f"Expected two native Stock Ledger movements; found {len(movements)}")
    require(
        [(row.voucher_type, flt(row.actual_qty, 2), flt(row.stock_value_difference, 2)) for row in movements]
        == [("Purchase Receipt", 100, 10000), ("Delivery Note", -30, -3000)],
        "Stock Ledger movement differs",
    )
    require((flt(movements[-1].qty_after_transaction, 2), flt(movements[-1].stock_value, 2)) == (70, 7000), "Stock Ledger closing balance differs")

    print(json.dumps({"site": frappe.local.site, "fiscal_year": fiscal_year_name, "trial_balance_debit_credit_pkr": [30500, 30500], "profit_and_loss_pkr": pl, "balance_sheet_pkr": bs, "stock_closing_qty_value_pkr": [70, 7000]}, sort_keys=True))


main()
globals().clear()
