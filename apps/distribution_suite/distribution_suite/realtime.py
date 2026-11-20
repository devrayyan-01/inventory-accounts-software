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


@frappe.whitelist()
def subscription_doctypes():
    """One authenticated permission read for the app's fixed live-update scope."""
    if frappe.session.user == "Guest" or frappe.get_cached_value("User", frappe.session.user, "user_type") != "System User":
        raise frappe.PermissionError
    return sorted(doctype for doctype in BUSINESS_DOCTYPES if frappe.has_permission(doctype, ptype="read"))


def notify_data_changed(doc, method=None):
    if doc.doctype not in BUSINESS_DOCTYPES or any(
        getattr(frappe.flags, flag, False)
        for flag in ("in_install", "in_migrate", "in_patch", "in_import")
    ):
        return

    # Dedicated rooms cannot be left by native ListView navigation.
    # Frappe deduplicates these hints per transaction and clears them on rollback.
    frappe.publish_realtime(
        "distribution_data_changed",
        {"doctype": doc.doctype},
        room=f"distribution:doctype:{doc.doctype}",
        after_commit=True,
    )
