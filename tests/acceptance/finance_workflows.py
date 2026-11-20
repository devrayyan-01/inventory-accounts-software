"""Rollback-only synthetic finance and bank reconciliation probe."""

import json
from unittest.mock import patch

import frappe
from frappe.utils import flt, getdate, nowdate

from erpnext.accounts.doctype.bank_reconciliation_tool.bank_reconciliation_tool import reconcile_vouchers
from erpnext.accounts.doctype.bank_transaction.bank_transaction import BankTransaction, unreconcile_transaction
from distribution_suite.distribution.bank_import import create_bank_entries
from erpnext.accounts.report.trial_balance.trial_balance import execute as trial_balance


COMPANY = "Phase 1 Evaluation A"
SUPPLIER = "P1A Synthetic Supplier"
REFERENCE = "P1A-FINANCE-PROBE-2026"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def account(name):
    result = frappe.db.get_value("Account", {"company": COMPANY, "account_name": name, "is_group": 0}, "name")
    require(result, f"Missing account {name}")
    return result


def submit(document):
    document.insert()
    document.submit()
    return document


def trial_row(rows, name, *, allow_missing=False):
    matches = [row for row in rows if row.get("acc_name") == name and not row.get("is_group_account")]
    if not matches and allow_missing:
        return (0, 0)
    require(len(matches) == 1, f"Trial Balance row missing or duplicated: {name}")
    return (flt(matches[0].get("closing_debit"), 2), flt(matches[0].get("closing_credit"), 2))


def run():
    require(frappe.local.site == "acceptance.localhost", "Restricted to synthetic acceptance site")
    require(frappe.db.exists("Company", COMPANY) and frappe.db.exists("Supplier", SUPPLIER), "Synthetic baseline absent")
    require(not frappe.db.exists("Bank Transaction", {"transaction_id": ("like", f"{REFERENCE}%")}), "Probe bank transaction already exists")
    frappe.set_user("Administrator")
    bank_gl = account("P1A Synthetic Bank")
    capital = account("Capital Stock")
    creditors = account("Creditors")
    expenses = frappe.get_all("Account", filters={"company": COMPANY, "root_type": "Expense", "is_group": 0}, fields=["name", "account_name", "account_type"])
    expense = next((row for row in expenses if not row.account_type and row.account_name != "Cost of Goods Sold"), None)
    require(expense, "No ordinary expense account available")
    year = str(getdate().year)
    fiscal = frappe.get_doc("Fiscal Year", year)
    tb_filters = frappe._dict({"company": COMPANY, "fiscal_year": year, "from_date": str(fiscal.year_start_date), "to_date": str(fiscal.year_end_date), "show_net_values": 1})
    _, before_rows = trial_balance(tb_filters)
    before = {name: trial_row(before_rows, name, allow_missing=True) for name in ("P1A Synthetic Bank", "Capital Stock", "Creditors", expense.account_name)}

    capital_entry = submit(frappe.get_doc({"doctype": "Journal Entry", "voucher_type": "Journal Entry", "company": COMPANY, "posting_date": nowdate(), "user_remark": REFERENCE + " CAPITAL", "accounts": [{"account": bank_gl, "debit_in_account_currency": 1000}, {"account": capital, "credit_in_account_currency": 1000}]}))
    expense_entry = submit(frappe.get_doc({"doctype": "Journal Entry", "voucher_type": "Journal Entry", "company": COMPANY, "posting_date": nowdate(), "user_remark": REFERENCE + " EXPENSE", "accounts": [{"account": expense.name, "debit_in_account_currency": 50}, {"account": bank_gl, "credit_in_account_currency": 50}]}))
    opening = submit(frappe.get_doc({"doctype": "Journal Entry", "voucher_type": "Opening Entry", "company": COMPANY, "posting_date": nowdate(), "user_remark": REFERENCE + " OPENING", "accounts": [{"account": bank_gl, "debit_in_account_currency": 200}, {"account": capital, "credit_in_account_currency": 200}]}))
    require(opening.is_opening == "Yes" and frappe.db.get_value("GL Entry", {"voucher_type": "Journal Entry", "voucher_no": opening.name}, "is_opening") == "Yes", "Opening Entry flag missing on journal or GL")

    bank_account = frappe.db.get_value("Bank Account", {"account": bank_gl, "is_company_account": 1}, "name")
    require(not bank_account, "Synthetic baseline now has a Bank Account; review import mapping before running probe")
    bank_name = "P1A Finance Probe Bank"
    require(not frappe.db.exists("Bank", bank_name), "Probe bank name already exists")
    mapping = [("Date", "date"), ("Withdrawal", "withdrawal"), ("Currency", "currency"),
               ("Description", "description"), ("Transaction ID", "transaction_id")]
    frappe.get_doc({"doctype": "Bank", "bank_name": bank_name, "bank_transaction_mapping": [
        {"file_field": file_field, "bank_transaction_field": field} for file_field, field in mapping
    ]}).insert()
    bank_account = frappe.get_doc({"doctype": "Bank Account", "account_name": "P1A Finance Probe Account", "bank": bank_name, "account": bank_gl, "company": COMPANY, "is_company_account": 1}).insert().name

    payments = []
    transactions = []
    for mode in ("Cheque", "Pay Order"):
        mode_name = f"P1A Probe {mode}"
        require(not frappe.db.exists("Mode of Payment", mode_name), "Probe payment mode already exists")
        frappe.get_doc({"doctype": "Mode of Payment", "mode_of_payment": mode_name, "type": "Bank"}).insert()
        payment = submit(frappe.get_doc({"doctype": "Payment Entry", "payment_type": "Pay", "company": COMPANY, "party_type": "Supplier", "party": SUPPLIER, "posting_date": nowdate(), "mode_of_payment": mode_name, "paid_from": bank_gl, "paid_to": creditors, "paid_amount": 100, "received_amount": 100, "reference_no": f"{REFERENCE}-{mode.upper().replace(' ', '-')}", "reference_date": nowdate()}))
        require(payment.reference_no and payment.reference_date and payment.mode_of_payment == mode_name, "Instrument reference missing")
        transaction = submit(frappe.get_doc({"doctype": "Bank Transaction", "date": nowdate(), "bank_account": bank_account, "withdrawal": 100, "currency": "PKR", "description": f"Synthetic {mode} clearing", "transaction_id": f"{REFERENCE}-{mode}"}))
        require(flt(transaction.unallocated_amount) == 100, "Bank transaction should start unreconciled")
        reconcile_vouchers(transaction.name, json.dumps([{"payment_doctype": "Payment Entry", "payment_name": payment.name, "amount": 100}]))
        transaction.reload()
        payment.reload()
        require(flt(transaction.unallocated_amount) == 0 and transaction.status == "Reconciled" and payment.clearance_date, f"{mode} reconciliation failed")
        payments.append(payment)
        transactions.append(transaction)

    unreconcile_transaction(transactions[0].name)
    transactions[0].reload()
    payments[0].reload()
    require(flt(transactions[0].unallocated_amount) == 100 and not payments[0].clearance_date, "Cheque unreconcile did not clear its match")
    reconcile_vouchers(transactions[0].name, json.dumps([{"payment_doctype": "Payment Entry", "payment_name": payments[0].name, "amount": 100}]))
    transactions[0].reload()
    payments[0].reload()
    require(transactions[0].status == "Reconciled" and payments[0].clearance_date, "Cheque re-reconciliation failed")

    frappe.db.savepoint("duplicate_bank_probe")
    try:
        submit(frappe.get_doc({"doctype": "Bank Transaction", "date": nowdate(), "bank_account": bank_account, "withdrawal": 100, "currency": "PKR", "description": "Synthetic duplicate statement row", "transaction_id": f" {REFERENCE}-Cheque  "}))
    except frappe.ValidationError as exc:
        require("already exists" in str(exc), f"Wrong duplicate denial: {exc}")
    else:
        raise AssertionError("Duplicate bank transaction ID was accepted")
    finally:
        frappe.db.rollback(save_point="duplicate_bank_probe")
    columns = json.dumps([{"content": name, "colIndex": index} for index, (name, _) in enumerate(mapping, start=1)])
    native_submit = BankTransaction.submit
    def submit_with_synthetic_failure(doc, *args, **kwargs):
        if doc.description == "FAIL AFTER INSERT":
            raise frappe.ValidationError("Synthetic submit failure after insert")
        return native_submit(doc, *args, **kwargs)
    with patch.object(BankTransaction, "submit", submit_with_synthetic_failure):
        imported = create_bank_entries(columns, json.dumps([
            [str(nowdate()), "100", "PKR", "Repeated cheque row", f" {REFERENCE}-Cheque  "],
            [str(nowdate()), "30", "PKR", "FAIL AFTER INSERT", f"{REFERENCE}-SUBMIT-FAIL"],
            [str(nowdate()), "50", "PKR", "New statement row", f"{REFERENCE}-IMPORT-NEW"],
        ]), bank_account)
    require(imported == {"success": 1, "errors": 2}, f"Bank import duplicate/submit failure result differs: {imported}")
    require(frappe.db.count("Bank Transaction", {"bank_account": bank_account, "transaction_id": f"{REFERENCE}-Cheque", "docstatus": 1}) == 1, "Duplicate cheque row persisted")
    require(not frappe.db.exists("Bank Transaction", {"bank_account": bank_account, "transaction_id": f"{REFERENCE}-SUBMIT-FAIL"}), "Failed submit left a draft bank transaction")
    require(frappe.db.count("Bank Transaction", {"bank_account": bank_account, "transaction_id": f"{REFERENCE}-IMPORT-NEW", "docstatus": 1}) == 1, "Distinct imported row missing")
    unkeyed = [submit(frappe.get_doc({"doctype": "Bank Transaction", "date": nowdate(), "bank_account": bank_account,
                                     "withdrawal": 25, "currency": "PKR", "description": "Statement row without stable ID"})) for _ in range(2)]
    require(unkeyed[0].name != unkeyed[1].name and not any(row.transaction_id for row in unkeyed), "No-ID statement row behavior changed")

    _, after_rows = trial_balance(tb_filters)
    after = {name: trial_row(after_rows, name) for name in before}
    require(after["P1A Synthetic Bank"][0] - before["P1A Synthetic Bank"][0] == 950, f"Bank Trial Balance delta differs: {before}, {after}")
    require(after["Capital Stock"][1] - before["Capital Stock"][1] == 1200, "Capital Trial Balance delta differs")
    require(after["Creditors"][1] - before["Creditors"][1] == -200, "Supplier advance Trial Balance delta differs")
    require(after[expense.account_name][0] - before[expense.account_name][0] == 50, "Expense Trial Balance delta differs")
    vouchers = [capital_entry.name, expense_entry.name, opening.name, *[payment.name for payment in payments]]
    gl = frappe.get_all("GL Entry", filters={"company": COMPANY, "voucher_no": ("in", vouchers), "is_cancelled": 0}, fields=["account", "debit", "credit"])
    require(gl and flt(sum(row.debit - row.credit for row in gl), 2) == 0, "Probe GL entries do not balance")
    return {"site": frappe.local.site, "capital_journal_pkr": 1000, "expense_journal_pkr": 50, "opening_journal_pkr": 200, "opening_flag": opening.is_opening, "instruments": [{"mode": payment.mode_of_payment, "reference": payment.reference_no, "cleared": bool(payment.clearance_date)} for payment in payments], "bank_transactions_reconciled": 2, "cheque_unreconcile_reconcile_passed": True, "duplicate_bank_transaction_denied": True, "import_distinct_row_success": 1, "import_duplicate_row_errors": 1, "import_submit_failure_errors": 1, "failed_import_draft_absent": True, "unkeyed_duplicate_rows_allowed": True, "trial_balance_before": before, "trial_balance_after": after, "gl_balanced": True}


try:
    print(json.dumps(run(), sort_keys=True, default=str))
finally:
    frappe.db.rollback()

globals().clear()
