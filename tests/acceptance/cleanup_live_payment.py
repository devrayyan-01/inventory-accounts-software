"""Remove only the cancelled PKR7 browser-test payment on the isolated acceptance fixture."""
import os
import re
import frappe

assert frappe.local.site=='acceptance.localhost'
name=os.environ['LIVE_TEST_PAYMENT_NAME']
doc=frappe.get_doc('Payment Entry',name)
assert doc.company=='Phase 1 Evaluation A' and doc.docstatus==2
assert re.fullmatch(r'LIVE-PAYMENT-[0-9a-f]{12}',doc.remarks or '')
assert doc.reference_no==doc.remarks and doc.paid_amount==doc.received_amount==7
assert not frappe.db.exists('GL Entry',{'voucher_type':'Payment Entry','voucher_no':name,'is_cancelled':0})
old=frappe.db.get_single_value('Accounts Settings','delete_linked_ledger_entries')
try:
    # Same native cleanup option used by upstream payment tests; restore before committing.
    frappe.db.set_single_value('Accounts Settings','delete_linked_ledger_entries',1,update_modified=False)
    frappe.delete_doc('Payment Entry',name)
    frappe.db.set_single_value('Accounts Settings','delete_linked_ledger_entries',old,update_modified=False)
    assert not frappe.db.exists('Payment Entry',name)
    assert frappe.db.get_single_value('Accounts Settings','delete_linked_ledger_entries')==old
    frappe.db.commit()
except Exception:
    frappe.db.rollback()
    raise
print('Synthetic payment removed; original accounting setting restored.')
RESULT={'cleanup':True,'accounting_setting_restored':True}
