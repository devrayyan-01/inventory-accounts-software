"""Explicitly labelled local test onboarding, never overwrites an existing business."""
import frappe
from frappe.utils import getdate
from erpnext.setup.setup_wizard.setup_wizard import setup_complete

assert frappe.local.site == 'company-b.localhost'
name = 'TEST Company B - Not Production'
companies = frappe.get_all('Company', pluck='name')
if companies:
    assert companies == [name], 'Existing company found; refusing to overwrite it'
else:
    assert not frappe.db.count('GL Entry') and not frappe.db.count('Stock Ledger Entry')
    frappe.set_user('Administrator')
    year = getdate().year
    setup_complete(frappe._dict(company_name=name, company_abbr='TCB', country='Pakistan',
        currency='PKR', chart_of_accounts='Standard', fy_start_date=f'{year}-01-01',
        fy_end_date=f'{year}-12-31', domain='Distribution', bank_account='TEST Bank'))
    frappe.db.commit()
assert frappe.db.exists('Company', name)
assert not frappe.db.count('GL Entry') and not frappe.db.count('Stock Ledger Entry')
RESULT = {'company':name, 'test_only':True, 'accounts':frappe.db.count('Account', {'company':name}),
    'warehouses':frappe.db.count('Warehouse', {'company':name}), 'financial_transactions':0}
