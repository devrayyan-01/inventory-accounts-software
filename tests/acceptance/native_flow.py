"""Synthetic ERPNext v16 native flow. Run only on the Phase 1 evaluation sites."""

import json
import os

import frappe
from frappe.utils import add_years, flt, getdate, nowdate

from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
from erpnext.setup.setup_wizard.setup_wizard import setup_complete
from erpnext.stock.doctype.batch.batch import get_batch_qty
from erpnext.stock.doctype.delivery_note.delivery_note import make_sales_invoice
from erpnext.stock.doctype.purchase_receipt.purchase_receipt import make_purchase_invoice


COMPANY = "Phase 1 Evaluation A"
ABBR = "P1A"
ITEM = "P1A-SYNTHETIC-BATCH-ITEM"
CUSTOMER = "P1A Synthetic Customer"
SUPPLIER = "P1A Synthetic Supplier"
BATCH = "P1A-SYNTHETIC-BATCH"
MARKER = "P1A-NATIVE-FLOW-2026"
TRANSACTIONS = ("Journal Entry", "Purchase Receipt", "Purchase Invoice", "Delivery Note", "Sales Invoice", "Payment Entry")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def account(name):
    result = frappe.db.get_value("Account", {"company": COMPANY, "account_name": name, "is_group": 0}, "name")
    require(result, f"Missing standard-chart account: {name}")
    return result


def marked_documents():
    return {
        doctype: frappe.get_all(doctype, filters={"company": COMPANY, "user_remark" if doctype == "Journal Entry" else "instructions" if doctype == "Delivery Note" else "remarks": ["like", f"%{MARKER}%"]}, pluck="name")
        for doctype in TRANSACTIONS
    }


def gl_balance(account_name):
    rows = frappe.get_all("GL Entry", filters={"company": COMPANY, "account": account_name, "is_cancelled": 0}, fields=["debit", "credit"])
    return flt(sum(row.debit - row.credit for row in rows), 2)


def statement_totals():
    roots = {row.name: row.root_type for row in frappe.get_all("Account", filters={"company": COMPANY}, fields=["name", "root_type"])}
    totals = {root: 0 for root in ("Asset", "Liability", "Equity", "Income", "Expense")}
    for row in frappe.get_all("GL Entry", filters={"company": COMPANY, "is_cancelled": 0}, fields=["account", "debit", "credit"]):
        root = roots.get(row.account)
        require(root in totals, f"GL account has no company root type: {row.account}")
        totals[root] += row.debit - row.credit if root in ("Asset", "Expense") else row.credit - row.debit
    return {root.lower(): flt(value, 2) for root, value in totals.items()}


def verify():
    require(frappe.db.exists("Company", COMPANY), "Synthetic company is absent")
    docs = marked_documents()
    require([len(docs[k]) for k in TRANSACTIONS] == [1, 1, 1, 1, 1, 2], f"Incomplete or duplicate native flow: {docs}")
    for doctype, names in docs.items():
        require(frappe.db.count(doctype, {"company": COMPANY}) == len(names), f"Unexpected {doctype} records, including drafts or cancellations")
        for name in names:
            require(frappe.db.get_value(doctype, name, "docstatus") == 1, f"{doctype} {name} is not submitted")

    receipt = frappe.get_doc("Purchase Receipt", docs["Purchase Receipt"][0])
    purchase = frappe.get_doc("Purchase Invoice", docs["Purchase Invoice"][0])
    delivery = frappe.get_doc("Delivery Note", docs["Delivery Note"][0])
    sale = frappe.get_doc("Sales Invoice", docs["Sales Invoice"][0])
    require(receipt.items[0].item_code == ITEM and receipt.items[0].qty == 100 and receipt.items[0].rate == 100, "Purchase receipt differs")
    require(purchase.items[0].purchase_receipt == receipt.name and purchase.grand_total == 10000, "Purchase invoice link/amount differs")
    require(delivery.items[0].item_code == ITEM and delivery.items[0].qty == 30 and delivery.items[0].rate == 150, "Delivery differs")
    require(sale.items[0].delivery_note == delivery.name and sale.grand_total == 4500, "Sales invoice link/amount differs")
    for row in (receipt.items[0], delivery.items[0]):
        require(row.serial_and_batch_bundle, "Native serial/batch bundle missing")
        bundle = frappe.get_doc("Serial and Batch Bundle", row.serial_and_batch_bundle)
        require(any(entry.batch_no == BATCH for entry in bundle.entries), "Wrong batch in native bundle")
    require(flt(purchase.outstanding_amount, 2) == 6000 and flt(sale.outstanding_amount, 2) == 2500, "Invoice outstanding balances differ")
    for payment_name in docs["Payment Entry"]:
        payment = frappe.get_doc("Payment Entry", payment_name)
        expected = 2000 if payment.payment_type == "Receive" else 4000
        target = sale.name if payment.payment_type == "Receive" else purchase.name
        require(payment.paid_amount == expected and payment.received_amount == expected, "Payment amount differs")
        require(payment.reference_no == f"{MARKER}-{payment.payment_type.upper()}" and payment.reference_date, "Bank payment reference differs")
        require(any(row.reference_name == target and row.allocated_amount == expected for row in payment.references), "Payment invoice link differs")

    bank = account("P1A Synthetic Bank")
    stock = account("Stock In Hand")
    receivable = account("Debtors")
    payable = account("Creditors")
    capital = account("Capital Stock")
    sales = account("Sales")
    cogs = account("Cost of Goods Sold")
    warehouse = frappe.db.get_value("Company", COMPANY, "default_warehouse")
    require(warehouse and frappe.db.get_value("Warehouse", warehouse, "company") == COMPANY, "Synthetic warehouse missing")
    bin_row = frappe.db.get_value("Bin", {"item_code": ITEM, "warehouse": warehouse}, ["actual_qty", "stock_value"], as_dict=True)
    require(bin_row and flt(bin_row.actual_qty, 2) == 70 and flt(bin_row.stock_value, 2) == 7000, "Stock bin differs")
    require(flt(get_batch_qty(BATCH, warehouse), 2) == 70, "Batch quantity differs")
    require(frappe.db.get_value("Batch", BATCH, "item") == ITEM and getdate(frappe.db.get_value("Batch", BATCH, "expiry_date")) > getdate(), "Batch/expiry differs")
    balances = {
        "bank": gl_balance(bank),
        "stock": gl_balance(stock),
        "receivable": gl_balance(receivable),
        "payable": -gl_balance(payable),
        "capital": -gl_balance(capital),
        "sales": -gl_balance(sales),
        "cost_of_goods_sold": gl_balance(cogs),
    }
    require({k: balances[k] for k in ("bank", "stock", "receivable", "payable", "capital", "sales", "cost_of_goods_sold")} == {"bank": 18000, "stock": 7000, "receivable": 2500, "payable": 6000, "capital": 20000, "sales": 4500, "cost_of_goods_sold": 3000}, f"GL balances differ: {balances}")
    totals = statement_totals()
    require(totals == {"asset": 27500, "liability": 6000, "equity": 20000, "income": 4500, "expense": 3000}, f"Statement root totals differ: {totals}")
    profit = totals["income"] - totals["expense"]
    liabilities_and_equity = totals["liability"] + totals["equity"] + profit
    require(profit == 1500 and totals["asset"] == liabilities_and_equity, "Balance sheet does not reconcile")
    require(frappe.db.count("Stock Ledger Entry", {"item_code": ITEM, "is_cancelled": 0}) >= 2, "Native stock ledger missing")
    return {"site": frappe.local.site, "company": COMPANY, "documents": docs, "batch": BATCH, "warehouse": warehouse, "balances_pkr": balances, "statement_roots_pkr": totals, "profit_pkr": profit, "assets_pkr": totals["asset"], "liabilities_and_equity_pkr": liabilities_and_equity}


def assert_empty_site():
    require(not frappe.db.exists("Company", COMPANY), "Synthetic company exists without a complete flow; inspect manually")
    require(not frappe.db.exists("Item", ITEM) and not frappe.db.exists("Batch", BATCH), "Synthetic item/batch exists without a complete flow")
    require(not frappe.db.exists("Customer", CUSTOMER) and not frappe.db.exists("Supplier", SUPPLIER), "Synthetic parties exist without a complete flow")
    require(not frappe.get_all("Company", pluck="name"), "Evaluation A site already has a company; use a fresh empty site")
    for doctype in TRANSACTIONS:
        require(not frappe.db.count(doctype), f"Evaluation A site already contains {doctype} records")


def seed():
    assert_empty_site()
    frappe.set_user("Administrator")
    year = getdate().year
    setup_complete(frappe._dict({"company_name": COMPANY, "company_abbr": ABBR, "country": "Pakistan", "currency": "PKR", "chart_of_accounts": "Standard", "fy_start_date": f"{year}-01-01", "fy_end_date": f"{year}-12-31", "domain": "Distribution", "bank_account": "P1A Synthetic Bank"}))
    bank = account("P1A Synthetic Bank")
    warehouse = frappe.db.get_value("Company", COMPANY, "default_warehouse")
    require(warehouse, "Company did not create a default warehouse")
    stock_settings = frappe.get_doc("Stock Settings")
    stock_settings.enable_serial_and_batch_no_for_item = 1
    stock_settings.save()
    frappe.get_doc({"doctype": "Supplier", "supplier_name": SUPPLIER, "supplier_group": "Pharmaceutical", "supplier_type": "Company"}).insert()
    frappe.get_doc({"doctype": "Customer", "customer_name": CUSTOMER, "customer_group": "Commercial", "territory": "Pakistan", "customer_type": "Company"}).insert()
    frappe.get_doc({"doctype": "Item", "item_code": ITEM, "item_name": ITEM, "item_group": "Products", "stock_uom": "Nos", "is_stock_item": 1, "has_batch_no": 1, "create_new_batch": 0, "is_purchase_item": 1, "is_sales_item": 1}).insert()
    frappe.get_doc({"doctype": "Batch", "batch_id": BATCH, "item": ITEM, "expiry_date": add_years(nowdate(), 2)}).insert()

    journal = frappe.get_doc({"doctype": "Journal Entry", "voucher_type": "Journal Entry", "company": COMPANY, "posting_date": nowdate(), "user_remark": MARKER, "accounts": [{"account": bank, "debit_in_account_currency": 20000}, {"account": account("Capital Stock"), "credit_in_account_currency": 20000}]}).insert()
    journal.submit()

    receipt = frappe.get_doc({"doctype": "Purchase Receipt", "company": COMPANY, "supplier": SUPPLIER, "posting_date": nowdate(), "remarks": MARKER, "items": [{"item_code": ITEM, "qty": 100, "rate": 100, "warehouse": warehouse, "batch_no": BATCH, "use_serial_batch_fields": 1}]}).insert()
    receipt.submit()
    purchase = make_purchase_invoice(receipt.name)
    purchase.remarks = MARKER
    purchase.insert()
    purchase.submit()

    delivery = frappe.get_doc({"doctype": "Delivery Note", "company": COMPANY, "customer": CUSTOMER, "posting_date": nowdate(), "instructions": MARKER, "items": [{"item_code": ITEM, "qty": 30, "rate": 150, "warehouse": warehouse, "batch_no": BATCH, "use_serial_batch_fields": 1}]}).insert()
    delivery.submit()
    sale = make_sales_invoice(delivery.name)
    sale.remarks = MARKER
    sale.insert()
    sale.submit()

    for invoice, amount in ((sale, 2000), (purchase, 4000)):
        payment = get_payment_entry(invoice.doctype, invoice.name, bank_account=bank)
        payment.reference_no = f"{MARKER}-{payment.payment_type.upper()}"
        payment.reference_date = nowdate()
        payment.custom_remarks = 1
        payment.remarks = MARKER
        payment.paid_amount = amount
        payment.received_amount = amount
        for row in payment.references:
            row.allocated_amount = amount
        payment.insert()
        payment.submit()
    result = verify()
    frappe.db.commit()
    return result


def main():
    mode = os.environ.get("NATIVE_FLOW_MODE", "run")
    require(mode in ("run", "verify", "isolation"), "NATIVE_FLOW_MODE must be run, verify or isolation")
    allowed_sites = {"run": ("acceptance.localhost",), "verify": ("acceptance.localhost", "restore.localhost"), "isolation": ("company-b.localhost",)}
    require(frappe.local.site in allowed_sites[mode], "Wrong evaluation site")
    if mode == "isolation":
        found = {doctype: frappe.db.count(doctype, {"company": COMPANY}) for doctype in TRANSACTIONS}
        found.update({doctype: bool(frappe.db.exists(doctype, name)) for doctype, name in (("Company", COMPANY), ("Item", ITEM), ("Batch", BATCH), ("Customer", CUSTOMER), ("Supplier", SUPPLIER))})
        require(not any(found.values()), f"Company A synthetic data found in company B: {found}")
        result = {"site": frappe.local.site, "company_a_synthetic_records": 0}
    elif mode == "verify":
        result = verify()
    elif frappe.db.exists("Company", COMPANY):
        result = verify()
    else:
        result = seed()
    print(json.dumps(result, sort_keys=True, default=str))


main()
# bench execute prints a truthy runpy return value; keep its output to the JSON line above.
globals().clear()
