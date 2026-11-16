"""Commit-only invalidation hints. All data reads remain native permission-checked reads."""
import frappe


BUSINESS_DOCTYPES = frozenset({
    "Company", "Item", "Item Price", "Price List", "Batch", "Warehouse", "Bin",
    "Customer", "Supplier", "Contact", "Address", "Account", "Bank Account",
    "Sales Order", "Sales Invoice", "Delivery Note", "Quotation",
    "Purchase Order", "Purchase Invoice", "Purchase Receipt", "Supplier Quotation",
    "Stock Entry", "Stock Reconciliation", "Payment Entry", "Journal Entry",
    "Payment Reconciliation", "Bank Transaction", "GL Entry", "Stock Ledger Entry",
    "Payment Ledger Entry", "Serial and Batch Bundle",
})


def notify_data_changed(doc, method=None):
    if doc.doctype not in BUSINESS_DOCTYPES or any(
        getattr(frappe.flags, flag, False)
        for flag in ("in_install", "in_migrate", "in_patch", "in_import")
    ):
        return

    # Explicit room is required: doctype= alone falls back to the site-wide room.
    # Frappe deduplicates these hints per transaction and clears them on rollback.
    frappe.publish_realtime(
        "distribution_data_changed",
        {"doctype": doc.doctype},
        room=f"doctype:{doc.doctype}",
        after_commit=True,
    )
