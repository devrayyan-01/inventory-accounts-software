"""Committed two-writer duplicate-ID probe with explicit synthetic cleanup.

Run setup, two concurrent writers, verify, cleanup on acceptance.localhost only.
The four modes use separate bench processes and MariaDB connections.
"""

import json
import os
from uuid import uuid4

import frappe
from frappe.utils import nowdate


assert frappe.local.site == "acceptance.localhost", "Restricted to synthetic acceptance site"
mode = os.environ.get("BANK_RACE_MODE")
assert mode in ("setup", "writer", "verify", "cleanup")
bank = "P1A Concurrent Probe Bank"
bank_account_name = "P1A Concurrent Probe Account"
transaction_id = "P1A-CONCURRENT-BANK-2026-11-20"
company = "Phase 1 Evaluation A"
gl_bank = frappe.db.get_value("Account", {"company": company, "account_name": "P1A Synthetic Bank"}, "name")
assert gl_bank, "Synthetic bank GL absent"


def account():
    name = frappe.db.get_value("Bank Account", {"account_name": bank_account_name, "bank": bank}, "name")
    assert name, "Synthetic race Bank Account absent"
    return name


if mode == "setup":
    assert not frappe.db.exists("Bank", bank) and not frappe.db.exists("Bank Account", {"account_name": bank_account_name})
    assert not frappe.db.exists("Bank Transaction", {"transaction_id": transaction_id})
    frappe.get_doc({"doctype": "Bank", "bank_name": bank}).insert()
    created = frappe.get_doc({"doctype": "Bank Account", "account_name": bank_account_name, "bank": bank,
                              "account": gl_bank, "company": company, "is_company_account": 1}).insert()
    frappe.db.commit()
    print(json.dumps({"mode": mode, "bank_account": created.name}))
elif mode == "writer":
    try:
        account_name = account()
        transaction = frappe.get_doc({"doctype": "Bank Transaction", "date": nowdate(),
                                      "bank_account": account_name, "withdrawal": 10, "currency": "PKR",
                                      "description": "Synthetic concurrent writer", "transaction_id": transaction_id})
        # Avoid unrelated tabSeries contention between two new documents; this
        # probes the bank ID guard, not Frappe's naming-series row lock.
        transaction.name = f"P1A-BT-RACE-{uuid4().hex[:12]}"
        transaction.flags.name_set = True
        transaction.insert()
        transaction.submit()
        frappe.db.commit()
        print(json.dumps({"mode": mode, "outcome": "committed", "name": transaction.name}))
    except frappe.ValidationError as exc:
        frappe.db.rollback()
        assert "already exists" in str(exc), str(exc)
        print(json.dumps({"mode": mode, "outcome": "duplicate_denied"}))
elif mode == "verify":
    account_name = account()
    rows = frappe.get_all("Bank Transaction", filters={"bank_account": account_name, "transaction_id": transaction_id},
                          fields=["name", "docstatus"])
    assert len(rows) == 1 and rows[0].docstatus == 1, rows
    print(json.dumps({"mode": mode, "committed_rows": 1, "name": rows[0].name}))
else:
    account_name = account()
    names = frappe.get_all("Bank Transaction", filters={"bank_account": account_name, "transaction_id": transaction_id}, pluck="name")
    for name in names:
        transaction = frappe.get_doc("Bank Transaction", name)
        if transaction.docstatus == 1:
            transaction.cancel()
        frappe.delete_doc("Bank Transaction", name, ignore_permissions=True, force=True, delete_permanently=True)
    frappe.delete_doc("Bank Account", account_name, ignore_permissions=True, force=True, delete_permanently=True)
    frappe.delete_doc("Bank", bank, ignore_permissions=True, force=True, delete_permanently=True)
    frappe.db.commit()
    assert not frappe.db.exists("Bank", bank) and not frappe.db.exists("Bank Account", account_name)
    assert not frappe.db.exists("Bank Transaction", {"transaction_id": transaction_id})
    print(json.dumps({"mode": mode, "removed_transactions": len(names), "cleaned_up": True}))

globals().clear()
