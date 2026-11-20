"""Opt-in outbound stock policies for company-specific site configuration.

Native ERPNext still owns quantity, batch availability, expiry, and ledger validation.
"""

import frappe
from frappe.utils import getdate


def _settings():
    days = frappe.conf.get("distribution_minimum_remaining_shelf_life_days", 0)
    warehouses = frappe.conf.get("distribution_quarantine_warehouses", [])
    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        frappe.throw("Invalid distribution minimum remaining shelf life configuration")
    if not isinstance(warehouses, list) or any(not isinstance(value, str) or not value for value in warehouses):
        frappe.throw("Invalid distribution quarantine warehouse configuration")
    return days, set(warehouses)


def _allocations(row):
    if row.serial_and_batch_bundle:
        bundle = frappe.get_doc("Serial and Batch Bundle", row.serial_and_batch_bundle)
        return [(entry.batch_no, entry.warehouse or row.warehouse) for entry in bundle.entries]
    return [(row.batch_no, row.warehouse)] if row.batch_no else []


def validate_outbound(doc, method=None):
    """Reject configured short-dated or quarantined outward stock before submission.

    Hook on Delivery Note and Sales Invoice before_submit. An invoice against a
    delivery has no additional stock movement; an inward customer return is exempt.
    """
    if doc.doctype == "Sales Invoice" and not doc.update_stock:
        return
    if doc.is_return:
        return
    days, quarantine = _settings()
    if not days and not quarantine:
        return
    for warehouse in quarantine:
        if frappe.db.get_value("Warehouse", warehouse, "company") != doc.company:
            frappe.throw(f"Invalid distribution quarantine warehouse configuration: {warehouse}")
    for row in doc.items:
        allocations = _allocations(row)
        if row.warehouse in quarantine:
            frappe.throw(f"Item {row.item_code} cannot leave quarantine warehouse {row.warehouse}")
        if days and frappe.db.get_value("Item", row.item_code, "has_batch_no") and not allocations:
            frappe.throw(f"Item {row.item_code} has no batch allocation for remaining shelf life validation")
        for batch, warehouse in allocations:
            if warehouse in quarantine:
                frappe.throw(f"Item {row.item_code} cannot leave quarantine warehouse {warehouse}")
            if not days or not batch:
                continue
            expiry = frappe.db.get_value("Batch", batch, "expiry_date")
            if not expiry:
                frappe.throw(f"Batch {batch} requires an expiry date for remaining shelf life validation")
            if (getdate(expiry) - getdate(doc.posting_date)).days < days:
                frappe.throw(f"Batch {batch} does not meet the {days}-day minimum remaining shelf life")
