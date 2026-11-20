"""Reject duplicate bank statement IDs without guessing when an ID is absent."""

import json
from hashlib import sha256

import frappe


def _lock_name(bank_account):
    database = frappe.db.cur_db_name
    if not database:
        frappe.throw("Cannot identify the bank transaction database")
    digest = sha256(f"{database}\0{bank_account}".encode("utf-8")).hexdigest()
    return "dist-bank:" + digest[:54]  # MariaDB advisory lock names are limited to 64 bytes.


def _hold_lock(lock_name):
    held = getattr(frappe.local, "distribution_bank_import_locks", None)
    if held is None:
        held = frappe.local.distribution_bank_import_locks = set()
    if lock_name in held:
        return
    result = frappe.db.sql("SELECT GET_LOCK(%s, %s)", (lock_name, 5))
    if not result or result[0][0] != 1:
        frappe.throw("Bank transaction duplicate-check lock is unavailable")
    held.add(lock_name)

    def release():
        if lock_name in held:
            try:
                frappe.db.sql("SELECT RELEASE_LOCK(%s)", (lock_name,))
            finally:
                held.discard(lock_name)

    frappe.db.after_commit.add(release)
    frappe.db.after_rollback.add(release)


def reject_duplicate_transaction(doc, method=None):
    """Validate direct entry and native import under one lock per bank account."""
    if doc.transaction_id is None:
        return
    transaction_id = str(doc.transaction_id).strip()
    doc.transaction_id = transaction_id
    if not transaction_id:
        return
    bank_account = frappe.db.get_value("Bank Account", doc.bank_account, "name") if doc.bank_account else None
    if not bank_account:
        frappe.throw("A valid bank account is required for a statement transaction ID")
    doc.bank_account = bank_account
    _hold_lock(_lock_name(bank_account))
    filters = {"bank_account": bank_account, "transaction_id": transaction_id, "docstatus": ("!=", 2)}
    if doc.name:
        filters["name"] = ("!=", doc.name)
    existing = frappe.db.get_value(
        "Bank Transaction",
        filters,
        "name", for_update=True,
    )
    if existing:
        frappe.throw(f"Bank Transaction with statement ID {transaction_id} already exists for this bank account")


@frappe.whitelist(methods=["POST"])
def create_bank_entries(columns, data, bank_account):
    """Native statement mapping with a savepoint around each imported row."""
    from frappe.utils import getdate
    from frappe.utils.dateutils import parse_date
    from erpnext.accounts.doctype.bank_transaction.bank_transaction_upload import get_header_mapping

    frappe.has_permission("Bank Transaction", "create", throw=True)
    frappe.has_permission("Bank Account", doc=bank_account, throw=True)
    header_map = get_header_mapping(columns, bank_account)
    success = errors = 0
    for values in json.loads(data):
        if all(value is None for value in values):
            continue
        frappe.db.savepoint("distribution_bank_import_row")
        try:
            fields = {field: values[int(index) - 1] for field, index in header_map.items()}
            transaction = frappe.get_doc({"doctype": "Bank Transaction"})
            transaction.update(fields)
            transaction.date = getdate(parse_date(transaction.date))
            transaction.bank_account = bank_account
            transaction.insert()
            transaction.submit()
            success += 1
        except Exception:
            frappe.db.rollback(save_point="distribution_bank_import_row")
            frappe.log_error("Bank entry creation failed")
            errors += 1
    return {"success": success, "errors": errors}
