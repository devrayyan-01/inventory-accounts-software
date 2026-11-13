"""Enable native Desk on the already-configured synthetic restore fixture only.

The accounting acceptance seed calls ERPNext's business setup directly; that does
not mark the interactive setup wizard complete. This fixture changes only setup
flags on restore.localhost, never the user's company sites or financial records.
"""
import json

import frappe
from frappe.desk.page.setup_wizard.setup_wizard import (
    disable_future_access,
    enable_setup_wizard_complete,
)


def main():
    if frappe.local.site != "restore.localhost":
        raise RuntimeError("Desk fixture is restricted to the synthetic restore site")
    if frappe.get_all("Company", pluck="name") != ["Phase 1 Evaluation A"]:
        raise RuntimeError("Expected only the synthetic evaluation company")
    for app in ("frappe", "erpnext"):
        enable_setup_wizard_complete(app)
    disable_future_access()
    frappe.db.commit()
    frappe.clear_cache()
    assert frappe.is_setup_complete()
    print(json.dumps({"synthetic_restore_desk_enabled": True}))


if __name__ == "<run_path>":
    main()
    globals().clear()
