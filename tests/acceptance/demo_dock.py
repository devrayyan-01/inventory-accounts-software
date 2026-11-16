"""Pin only the core ERPNext modules for the demo Administrator's dock."""

import json

import frappe
from frappe.desk.doctype.dock.dock import get_app_base, get_user_dock, resolve_app_dock, save_user_dock


VISIBLE = ("Setup", "Accounts", "Selling", "Buying", "Stock")


def main():
    if frappe.local.site != "demo.localhost":
        raise RuntimeError("Demo dock configuration is restricted to demo.localhost")
    frappe.set_user("Administrator")
    base = get_app_base("erpnext")
    modules = [row["link_to"] for row in base if row["link_type"] == "Sidebar"]
    if not all(name in modules for name in VISIBLE):
        raise RuntimeError("The core ERPNext dock modules are missing")
    desired = [{"link_type": "Sidebar", "link_to": name, "hidden": int(name not in VISIBLE)} for name in modules]
    current = get_user_dock("erpnext")
    if not current:
        save_user_dock("erpnext", desired)
        frappe.db.commit()
    elif [(row["link_to"], row["hidden"]) for row in current] != [(row["link_to"], row["hidden"]) for row in desired]:
        raise RuntimeError("Demo Administrator changed the dock; inspect before replacing their preference")
    stored = get_user_dock("erpnext")
    visible = [row["link_to"] for row in resolve_app_dock("erpnext") if not row["hidden"]]
    if visible != list(VISIBLE) or len(stored) != len(modules) or get_app_base("erpnext") != base:
        raise RuntimeError("Demo dock did not persist or the application dock changed")
    print(json.dumps({"site": frappe.local.site, "user": frappe.session.user, "visible_dock": visible, "other_modules_hidden_from_dock": len(modules) - len(visible)}))


if __name__ == "<run_path>":
    main()
    globals().clear()
