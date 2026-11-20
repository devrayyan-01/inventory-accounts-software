"""Finish native onboarding markers for existing, explicitly labelled local fixtures."""
import frappe
from frappe.desk.page.setup_wizard.setup_wizard import (
    enable_setup_wizard_complete, run_post_setup_complete, update_system_settings,
)

COMPANIES = {
    'company-b.localhost': 'TEST Company B - Not Production',
    'acceptance.localhost': 'Phase 1 Evaluation A',
}
assert frappe.local.site in COMPANIES, 'Local test sites only'
company = COMPANIES[frappe.local.site]
assert frappe.db.exists('Company', company)
assert frappe.db.count('Company') == 1
assert frappe.db.count('Account', {'company': company}) >= 90
assert frappe.db.count('Warehouse', {'company': company}) >= 1
assert frappe.db.get_value('Company', company, 'default_currency') == 'PKR'
before = {doctype: frappe.db.count(doctype) for doctype in ('GL Entry', 'Stock Ledger Entry', 'User')}
frappe.set_user('Administrator')
if not frappe.is_setup_complete():
    update_system_settings(frappe._dict(country='Pakistan', language='English', timezone='Asia/Karachi'))
    for app in ('frappe', 'erpnext'):
        assert frappe.db.exists('Installed Application', {'app_name': app})
        enable_setup_wizard_complete(app)
    run_post_setup_complete(frappe._dict())
    frappe.db.commit()
assert frappe.is_setup_complete()
assert before == {doctype: frappe.db.count(doctype) for doctype in before}
RESULT = {'site': frappe.local.site, 'company': company, 'setup_complete': True,
          'ledger_and_user_counts_unchanged': True}
