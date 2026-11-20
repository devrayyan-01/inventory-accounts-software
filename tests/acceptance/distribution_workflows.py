"""Transactional distributor workflow probe on the isolated acceptance site.

All documents, settings changes, and stock movements are rolled back before exit.
The bench execute command commits only the empty transaction after this script.
"""

import json

import frappe
from frappe.utils import add_days, flt, nowdate

from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note
from erpnext.stock.doctype.batch.batch import get_batch_qty
from erpnext.stock.doctype.serial_and_batch_bundle.serial_and_batch_bundle import get_available_batches
from erpnext.stock.doctype.delivery_note.delivery_note import make_sales_return
from erpnext.stock.report.batch_item_expiry_status.batch_item_expiry_status import execute as expiry_status
from erpnext.stock.report.serial_no_and_batch_traceability.serial_no_and_batch_traceability import execute as traceability
from erpnext.stock.report.serial_and_batch_summary.serial_and_batch_summary import execute as batch_summary
from erpnext.stock.report.stock_balance.stock_balance import execute as stock_balance
from erpnext.stock.report.stock_qty_vs_batch_qty.stock_qty_vs_batch_qty import execute as stock_qty_vs_batch_qty
from distribution_suite import report_scope


COMPANY = "Phase 1 Evaluation A"
ITEM = "P1A-DIST-WORKFLOW-PROBE"
EARLY = "P1A-DIST-EARLY-PROBE"
LATE = "P1A-DIST-LATE-PROBE"
POLICY_KEYS = ("distribution_minimum_remaining_shelf_life_days", "distribution_quarantine_warehouses", "distribution_company")
ORIGINAL_CONF = {key: (key in frappe.conf, frappe.conf.get(key)) for key in POLICY_KEYS}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def bundle_quantities(row):
    require(row.serial_and_batch_bundle, "Missing serial/batch bundle")
    bundle = frappe.get_doc("Serial and Batch Bundle", row.serial_and_batch_bundle)
    return {entry.batch_no: abs(flt(entry.qty)) for entry in bundle.entries}


def expect_policy_denial(label, make_document, expected_message):
    frappe.db.savepoint(label)
    try:
        document = make_document()
        document.insert()
        try:
            document.submit()
        except frappe.ValidationError as exc:
            require(expected_message in str(exc), f"Wrong {label} denial: {exc}")
        else:
            raise AssertionError(f"{label} unexpectedly submitted")
    finally:
        frappe.db.rollback(save_point=label)


def run():
    require(frappe.local.site == "acceptance.localhost", "Probe is restricted to acceptance.localhost")
    require(frappe.db.exists("Company", COMPANY), "Synthetic acceptance company is absent")
    for doctype, name in (("Item", ITEM), ("Batch", EARLY), ("Batch", LATE)):
        require(not frappe.db.exists(doctype, name), f"Probe identifier already exists: {doctype} {name}")
    frappe.set_user("Administrator")
    warehouse = frappe.db.get_value("Company", COMPANY, "default_warehouse")
    require(warehouse, "Synthetic warehouse is absent")
    supplier = "P1A Synthetic Supplier"
    customer = "P1A Synthetic Customer"
    require(frappe.db.exists("Supplier", supplier) and frappe.db.exists("Customer", customer), "Synthetic parties absent")
    stock_settings = frappe.get_doc("Stock Settings")
    stock_settings.pick_serial_and_batch_based_on = "Expiry"
    stock_settings.auto_create_serial_and_batch_bundle_for_outward = 1
    stock_settings.save()

    frappe.get_doc({"doctype": "Item", "item_code": ITEM, "item_name": ITEM, "item_group": "Products", "stock_uom": "Nos", "is_stock_item": 1, "has_batch_no": 1, "create_new_batch": 0, "is_purchase_item": 1, "is_sales_item": 1}).insert()
    for batch, days in ((EARLY, 60), (LATE, 180)):
        frappe.get_doc({"doctype": "Batch", "batch_id": batch, "item": ITEM, "expiry_date": add_days(nowdate(), days)}).insert()

    order = frappe.get_doc({"doctype": "Purchase Order", "company": COMPANY, "supplier": supplier, "schedule_date": add_days(nowdate(), 7), "items": [{"item_code": ITEM, "qty": 50, "rate": 100, "warehouse": warehouse, "schedule_date": add_days(nowdate(), 7)}]}).insert()
    order.submit()
    receipts = []
    for batch, qty in ((EARLY, 20), (LATE, 30)):
        receipt = make_purchase_receipt(order.name)
        require(len(receipt.items) == 1 and flt(receipt.items[0].qty) >= qty, "Purchase mapping lost pending quantity")
        receipt.items[0].qty = qty
        receipt.items[0].batch_no = batch
        receipt.items[0].use_serial_batch_fields = 1
        receipt.insert()
        receipt.submit()
        require(bundle_quantities(receipt.items[0]) == {batch: qty}, "Receipt batch allocation differs")
        receipts.append(receipt)
    order.reload()
    require(flt(order.per_received) == 100, "Two partial receipts did not complete purchase order")

    sale_order = frappe.get_doc({"doctype": "Sales Order", "company": COMPANY, "customer": customer, "delivery_date": add_days(nowdate(), 7), "items": [{"item_code": ITEM, "qty": 25, "rate": 150, "warehouse": warehouse, "delivery_date": add_days(nowdate(), 7)}]}).insert()
    sale_order.submit()
    delivery = make_delivery_note(sale_order.name)
    require(len(delivery.items) == 1 and flt(delivery.items[0].qty) == 25, "Sales mapping differs")
    delivery.insert()
    delivery.submit()
    allocation = bundle_quantities(delivery.items[0])
    require(all(batch in (EARLY, LATE) for batch in allocation), f"Unexpected batch in delivery: {allocation}")
    require(all(flt(get_batch_qty(batch, warehouse)) == expected for batch, expected in ((EARLY, 0), (LATE, 25))), f"FEFO remaining stock differs: {allocation}")
    require(all(allocation.get(batch) == expected for batch, expected in ((EARLY, 20), (LATE, 5))), f"FEFO allocation differs: {allocation}")

    returned = make_sales_return(delivery.name)
    require(len(returned.items) == 1, "Return mapping differs")
    returned.items[0].qty = -5
    returned.insert()
    returned.submit()
    return_allocation = bundle_quantities(returned.items[0])
    require(sum(return_allocation.values()) == 5 and set(return_allocation).issubset(allocation), f"Return batch differs from delivered batches: {return_allocation}")
    require(flt(get_batch_qty(EARLY, warehouse)) + flt(get_batch_qty(LATE, warehouse)) == 30, "Return did not restore stock")

    _, stock_rows = stock_balance(frappe._dict({"company": COMPANY, "from_date": nowdate(), "to_date": nowdate(), "item_code": [ITEM], "warehouse": warehouse}))
    matches = [row for row in stock_rows if row.get("item_code") == ITEM and row.get("warehouse") == warehouse]
    require(len(matches) == 1 and flt(matches[0].get("bal_qty")) == 30, f"Stock Balance differs: {matches}")
    _, batch_rows = stock_qty_vs_batch_qty(frappe._dict({"item": ITEM}))
    matches = [row for row in batch_rows if row.get("batch") in (EARLY, LATE)]
    require(not matches, f"Native mismatch-only batch report found discrepancies: {matches}")
    _, expiry_rows = expiry_status(frappe._dict({"item": ITEM, "from_date": nowdate(), "to_date": add_days(nowdate(), 90)}))
    require([row[2] for row in expiry_rows] == [EARLY], f"Near-expiry report differs: {expiry_rows}")
    _, trace_rows = traceability(frappe._dict({"item_code": ITEM, "batches": [EARLY], "serial_nos": [], "traceability_direction": "Both"}))
    traced_types = {row.get("reference_doctype") for row in trace_rows}
    require("Purchase Receipt" in traced_types and "Delivery Note" in traced_types, f"Native traceability lost purchase or delivery: {traced_types}")
    root_warehouse = frappe.db.get_value("Warehouse", {"company": COMPANY, "is_group": 1, "parent_warehouse": ("is", "not set")}, "name")
    require(root_warehouse, "Company warehouse root is absent")
    quarantine = frappe.get_doc({"doctype": "Warehouse", "warehouse_name": "P1A Probe Quarantine", "company": COMPANY, "parent_warehouse": root_warehouse}).insert()
    transfer = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Transfer", "company": COMPANY, "items": [{"item_code": ITEM, "qty": 5, "s_warehouse": warehouse, "t_warehouse": quarantine.name, "batch_no": LATE, "use_serial_batch_fields": 1}]}).insert()
    transfer.submit()
    require(flt(get_batch_qty(LATE, warehouse)) == 20 and flt(get_batch_qty(LATE, quarantine.name)) == 5, "Quarantine warehouse transfer did not separate saleable stock")
    _, transfer_rows = batch_summary(frappe._dict({"company": COMPANY, "voucher_type": "Stock Entry", "voucher_no": [transfer.name], "batch_no": LATE}))
    require(transfer_rows and {row.get("warehouse") for row in transfer_rows} == {warehouse, quarantine.name}, f"Quarantine transfer absent from native bundle summary: {transfer_rows}")
    frappe.conf["distribution_company"] = COMPANY
    scoped = report_scope.run("Batch Item Expiry Status", {"item": ITEM, "from_date": nowdate(), "to_date": add_days(nowdate(), 365)})
    scoped_rows = [row for row in scoped["result"] if row.get("batch") in (EARLY, LATE)]
    require({row.get("batch"): flt(row.get("quantity")) for row in scoped_rows} == {EARLY: 5, LATE: 25}, f"Scoped expiry quantities do not reconcile across warehouses: {scoped['columns']} {scoped['result']}")
    frappe.conf["distribution_minimum_remaining_shelf_life_days"] = 90
    expect_policy_denial(
        "short_shelf_life_probe",
        lambda: frappe.get_doc({"doctype": "Delivery Note", "company": COMPANY, "customer": customer, "items": [{"item_code": ITEM, "qty": 1, "rate": 150, "warehouse": warehouse, "batch_no": EARLY, "use_serial_batch_fields": 1}]}),
        "minimum remaining shelf life",
    )
    expect_policy_denial(
        "short_shelf_life_invoice_probe",
        lambda: frappe.get_doc({"doctype": "Sales Invoice", "company": COMPANY, "customer": customer, "update_stock": 1, "items": [{"item_code": ITEM, "qty": 1, "rate": 150, "warehouse": warehouse, "batch_no": EARLY, "use_serial_batch_fields": 1}]}),
        "minimum remaining shelf life",
    )
    frappe.conf["distribution_minimum_remaining_shelf_life_days"] = 0
    frappe.conf["distribution_quarantine_warehouses"] = [quarantine.name]
    expect_policy_denial(
        "quarantine_invoice_probe",
        lambda: frappe.get_doc({"doctype": "Sales Invoice", "company": COMPANY, "customer": customer, "update_stock": 1, "items": [{"item_code": ITEM, "qty": 1, "rate": 150, "warehouse": quarantine.name, "batch_no": LATE, "use_serial_batch_fields": 1}]}),
        "quarantine warehouse",
    )
    expect_policy_denial(
        "quarantine_delivery_probe",
        lambda: frappe.get_doc({"doctype": "Delivery Note", "company": COMPANY, "customer": customer, "items": [{"item_code": ITEM, "qty": 1, "rate": 150, "warehouse": quarantine.name, "batch_no": LATE, "use_serial_batch_fields": 1}]}),
        "quarantine warehouse",
    )
    frappe.conf["distribution_quarantine_warehouses"] = []
    available_filters = frappe._dict({"item_code": ITEM, "warehouse": warehouse, "company": COMPANY, "based_on": "Expiry"})
    available_before = {row.batch_no for row in get_available_batches(available_filters)}
    require(LATE in available_before, "Available batch query lost in-stock batch")
    late_batch = frappe.get_doc("Batch", LATE)
    late_batch.disabled = 1
    late_batch.save()
    available_after = {row.batch_no for row in get_available_batches(available_filters)}
    require(LATE not in available_after, "Disabled batch remains selectable for ordinary outward stock")
    return {"site": frappe.local.site, "purchase_receipt_quantities": [20, 30], "purchase_order_received_percent": order.per_received, "delivery_batch_quantities": allocation, "return_batch_quantities": return_allocation, "stock_balance_quantity": 30, "batch_reconciliation_differences": [], "near_expiry_batches": [row[2] for row in expiry_rows], "scoped_expiry_quantities": {row.get("batch"): flt(row.get("quantity")) for row in scoped_rows}, "native_batch_report_document_types": sorted((traced_types - {None}) | {"Stock Entry"}), "quarantine_quantity": 5, "saleable_late_batch_quantity": 20, "short_shelf_life_delivery_denied": True, "short_shelf_life_stock_invoice_denied": True, "quarantine_delivery_denied": True, "quarantine_stock_invoice_denied": True, "disabled_batch_excluded": True}


try:
    result = run()
    print(json.dumps(result, sort_keys=True, default=str))
finally:
    for key, (present, value) in ORIGINAL_CONF.items():
        if present:
            frappe.conf[key] = value
        else:
            frappe.conf.pop(key, None)
    frappe.db.rollback()

globals().clear()
