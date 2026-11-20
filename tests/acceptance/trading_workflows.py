"""Rollback-only native trading probe on acceptance.localhost."""

import json

import frappe
from frappe.utils import add_days, flt, nowdate

from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note
from erpnext.stock.doctype.purchase_receipt.purchase_receipt import make_purchase_invoice, make_purchase_return
from erpnext.stock.doctype.delivery_note.delivery_note import make_sales_invoice, make_sales_return
from erpnext.controllers.sales_and_purchase_return import make_return_doc


COMPANY = "Phase 1 Evaluation A"
ITEM = "P1A-TRADING-PACK-PROBE"
BONUS = "P1A-TRADING-BONUS-PROBE"
SUPPLIER = "P1A Synthetic Supplier"
CUSTOMER = "P1A Synthetic Customer"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def submit(document):
    document.insert()
    document.submit()
    return document


def item_row(document, code):
    rows = [row for row in document.items if row.item_code == code]
    require(len(rows) == 1, f"Expected one {code} line in {document.doctype}")
    return rows[0]


def run():
    require(frappe.local.site == "acceptance.localhost", "Restricted to synthetic acceptance site")
    require(frappe.db.exists("Company", COMPANY), "Synthetic company absent")
    require(not frappe.db.exists("Item", ITEM) and not frappe.db.exists("Item", BONUS), "Probe items already exist")
    frappe.set_user("Administrator")
    warehouse = frappe.db.get_value("Company", COMPANY, "default_warehouse")
    require(warehouse and frappe.db.exists("Supplier", SUPPLIER) and frappe.db.exists("Customer", CUSTOMER), "Synthetic masters absent")
    uom = "P1A Probe Box"
    require(not frappe.db.exists("UOM", uom), "Probe UOM already exists")
    frappe.get_doc({"doctype": "UOM", "uom_name": uom}).insert()
    frappe.get_doc({"doctype": "Item", "item_code": ITEM, "item_name": ITEM, "item_group": "Products", "stock_uom": "Nos", "is_stock_item": 1, "is_purchase_item": 1, "is_sales_item": 1, "uoms": [{"uom": uom, "conversion_factor": 10}]}).insert()
    frappe.get_doc({"doctype": "Item", "item_code": BONUS, "item_name": BONUS, "item_group": "Products", "stock_uom": "Nos", "is_stock_item": 1, "is_purchase_item": 1, "is_sales_item": 1}).insert()

    po = submit(frappe.get_doc({"doctype": "Purchase Order", "company": COMPANY, "supplier": SUPPLIER, "schedule_date": add_days(nowdate(), 7), "items": [{"item_code": ITEM, "qty": 2, "uom": uom, "conversion_factor": 10, "rate": 1000, "warehouse": warehouse, "schedule_date": add_days(nowdate(), 7)}]}))
    require(flt(po.items[0].stock_qty) == 20, "Order pack conversion did not produce 20 units")
    receipt = make_purchase_receipt(po.name)
    receipt.append("items", {"item_code": BONUS, "qty": 2, "rate": 0, "warehouse": warehouse, "allow_zero_valuation_rate": 1})
    submit(receipt)
    require(flt(item_row(receipt, ITEM).stock_qty) == 20 and flt(item_row(receipt, BONUS).amount) == 0, "Packed or bonus receipt differs")
    purchase = submit(make_purchase_invoice(receipt.name))
    require(flt(purchase.grand_total, 2) == 2000, "Zero-rate bonus changed purchase amount")

    supplier_return = make_purchase_return(receipt.name)
    supplier_return.set("items", [item_row(supplier_return, ITEM)])
    item_row(supplier_return, ITEM).qty = -1
    submit(supplier_return)
    require(supplier_return.is_return and supplier_return.return_against == receipt.name, "Supplier return link absent")
    debit = make_return_doc("Purchase Invoice", purchase.name)
    debit.set("items", [item_row(debit, ITEM)])
    item_row(debit, ITEM).qty = -1
    submit(debit)
    require(debit.is_return and debit.return_against == purchase.name and flt(debit.grand_total, 2) == -1000, "Debit note link or amount differs")

    so = submit(frappe.get_doc({"doctype": "Sales Order", "company": COMPANY, "customer": CUSTOMER, "delivery_date": add_days(nowdate(), 7), "items": [{"item_code": ITEM, "qty": 8, "rate": 150, "warehouse": warehouse, "delivery_date": add_days(nowdate(), 7)}]}))
    first = make_delivery_note(so.name)
    first.items[0].qty = 3
    submit(first)
    so.reload()
    require(flt(so.per_delivered) == 37.5 and flt(so.items[0].delivered_qty) == 3, "Partial delivery did not leave 5 on backorder")
    first_invoice = submit(make_sales_invoice(first.name))
    second = make_delivery_note(so.name)
    require(flt(second.items[0].qty) == 5, "Second delivery did not map pending 5")
    submit(second)
    second_invoice = submit(make_sales_invoice(second.name))
    so.reload()
    require(flt(so.per_delivered) == 100 and flt(so.items[0].delivered_qty) == 8, "Backorder not completed")
    require((flt(first_invoice.grand_total), flt(second_invoice.grand_total)) == (450, 750), "Sales invoices differ")

    customer_return = make_sales_return(second.name)
    customer_return.items[0].qty = -2
    submit(customer_return)
    credit = make_return_doc("Sales Invoice", second_invoice.name)
    credit.items[0].qty = -2
    submit(credit)
    require(customer_return.return_against == second.name and credit.return_against == second_invoice.name and flt(credit.grand_total, 2) == -300, "Credit note or return link differs")

    bin_rows = {code: frappe.db.get_value("Bin", {"item_code": code, "warehouse": warehouse}, ["actual_qty", "stock_value"], as_dict=True) for code in (ITEM, BONUS)}
    require((flt(bin_rows[ITEM].actual_qty), flt(bin_rows[ITEM].stock_value, 2)) == (4, 400)
            and (flt(bin_rows[BONUS].actual_qty), flt(bin_rows[BONUS].stock_value, 2)) == (2, 0), f"Closing stock quantity/value differs: {bin_rows}")
    vouchers = [receipt.name, supplier_return.name, first.name, second.name, customer_return.name, purchase.name, debit.name, first_invoice.name, second_invoice.name, credit.name]
    gl = frappe.get_all("GL Entry", filters={"company": COMPANY, "voucher_no": ("in", vouchers), "is_cancelled": 0}, fields=["account", "debit", "credit"])
    require(gl and flt(sum(row.debit - row.credit for row in gl), 2) == 0, "Probe GL entries do not balance")
    balances = {}
    for row in gl:
        label = frappe.db.get_value("Account", row.account, "account_name")
        balances[label] = balances.get(label, 0) + row.debit - row.credit
    balances = {name: flt(value, 2) for name, value in balances.items() if flt(value, 2)}
    require(balances == {"Stock In Hand": 400, "Creditors": -1000, "Debtors": 900, "Sales": -900, "Cost of Goods Sold": 600}, f"Trading GL account reconciliation differs: {balances}")
    sle = frappe.get_all("Stock Ledger Entry", filters={"item_code": ("in", [ITEM, BONUS]), "is_cancelled": 0}, fields=["item_code", "voucher_type", "voucher_no", "actual_qty", "stock_value_difference"])
    require(flt(sum(row.actual_qty for row in sle if row.item_code == ITEM)) == 4 and flt(sum(row.actual_qty for row in sle if row.item_code == BONUS)) == 2, "Stock ledger quantities differ")
    movements = sorted((row.voucher_type, row.item_code, flt(row.actual_qty), flt(row.stock_value_difference, 2)) for row in sle)
    require(movements == sorted([
        ("Purchase Receipt", ITEM, 20, 2000), ("Purchase Receipt", ITEM, -10, -1000),
        ("Purchase Receipt", BONUS, 2, 0), ("Delivery Note", ITEM, -3, -300),
        ("Delivery Note", ITEM, -5, -500), ("Delivery Note", ITEM, 2, 200),
    ]), f"Stock ledger movement reconciliation differs: {movements}")
    return {"site": frappe.local.site, "pack_units": 10, "purchased_units": 20, "bonus_units": 2, "supplier_return_units": 10, "partial_deliveries": [3, 5], "customer_return_units": 2, "closing_units": {ITEM: 4, BONUS: 2}, "purchase_net_pkr": 1000, "sales_net_pkr": 900, "gl_balances_pkr": balances, "stock_ledger_movements": movements}


try:
    print(json.dumps(run(), sort_keys=True, default=str))
finally:
    frappe.db.rollback()

globals().clear()
