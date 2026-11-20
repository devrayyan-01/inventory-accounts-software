"""Exact cleanup for the Sales persona's browser-created acceptance Customer."""

import frappe


NAME = "P1A-PERSONA-SI-SALES-1795195395"
PENDING = ("P1A-PERSONA-SI-WF-1795195670", "P1A-PERSONA-SI-WF-1795195725", "P1A-PERSONA-SI-WF-1795195775", "P1A-PERSONA-SI-WF-1795195868")
TRANSACTIONS = (("Sales Order", "SAL-ORD-2026-00001"), ("Quotation", "SAL-QTN-2026-00001"))
STOCK_ENTRY = "MAT-STE-2026-00001"


def verify_absence():
    assert frappe.local.site == "acceptance.localhost"
    names = [("Customer", NAME), *(("Customer", name) for name in PENDING), *TRANSACTIONS, ("Stock Entry", STOCK_ENTRY)]
    remaining = [f"{doctype}:{name}" for doctype, name in names if frappe.db.exists(doctype, name)]
    assert not remaining, remaining
    return {"checked": len(names), "remaining": 0}


def inspect_pending():
    assert frappe.local.site == "acceptance.localhost"
    return {name: frappe.db.get_value("Customer", name, ["owner", "docstatus"], as_dict=True) for name in PENDING}


def cleanup_pending():
    assert frappe.local.site == "acceptance.localhost"
    removed = []
    for name in PENDING:
        if not frappe.db.exists("Customer", name):
            continue
        doc = frappe.get_doc("Customer", name)
        assert doc.name == doc.customer_name == name and doc.owner == "p1a-persona-sales-01@example.invalid" and doc.docstatus == 0
        frappe.delete_doc("Customer", name, ignore_permissions=True, force=True)
        removed.append(name)
    frappe.db.commit()
    assert not any(frappe.db.exists("Customer", name) for name in PENDING)
    return {"removed": removed}


def cleanup_workflow():
    assert frappe.local.site == "acceptance.localhost"
    customer = PENDING[-1]
    removed = []
    for doctype, name in TRANSACTIONS:
        doc = frappe.get_doc(doctype, name)
        party = doc.customer if doctype == "Sales Order" else doc.party_name
        assert doc.docstatus == 0 and doc.owner == "p1a-persona-sales-01@example.invalid" and party == customer
        frappe.delete_doc(doctype, name, ignore_permissions=True, force=True)
        removed.append(f"{doctype}:{name}")
    doc = frappe.get_doc("Customer", customer)
    assert doc.customer_name == customer and doc.owner == "p1a-persona-sales-01@example.invalid" and doc.docstatus == 0
    frappe.delete_doc("Customer", customer, ignore_permissions=True, force=True)
    removed.append(f"Customer:{customer}")
    frappe.db.commit()
    assert all(not frappe.db.exists(doctype, name) for doctype, name in TRANSACTIONS)
    assert not frappe.db.exists("Customer", customer)
    return {"removed": removed}


def cleanup_stock_entry():
    assert frappe.local.site == "acceptance.localhost"
    doc = frappe.get_doc("Stock Entry", STOCK_ENTRY)
    assert doc.owner == "p1a-persona-warehouse-01@example.invalid" and doc.company == "Phase 1 Evaluation A" and doc.docstatus == 0
    assert len(doc.items) == 1 and doc.items[0].item_code == "P1A-SYNTHETIC-BATCH-ITEM" and doc.items[0].qty == 1
    frappe.delete_doc("Stock Entry", STOCK_ENTRY, ignore_permissions=True, force=True)
    frappe.db.commit()
    assert not frappe.db.exists("Stock Entry", STOCK_ENTRY)
    return {"removed": f"Stock Entry:{STOCK_ENTRY}"}


def inspect():
    assert frappe.local.site == "acceptance.localhost"
    doc = frappe.get_doc("Customer", NAME)
    return {"name": doc.name, "customer_name": doc.customer_name, "alias": doc.alias,
            "owner": doc.owner, "docstatus": doc.docstatus}


def run():
    assert frappe.local.site == "acceptance.localhost"
    doc = frappe.get_doc("Customer", NAME)
    assert doc.customer_name == NAME and doc.owner == "p1a-persona-sales-01@example.invalid" and doc.docstatus == 0
    frappe.delete_doc("Customer", NAME, ignore_permissions=True, force=True)
    frappe.db.commit()
    assert not frappe.db.exists("Customer", NAME)
    return {"removed": NAME}
