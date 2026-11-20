"""Submit/cancel a small native payment; verify another browser updates its receivable."""
import json
import subprocess
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[2]
origin='http://acceptance.localhost:8090'
company='Phase 1 Evaluation A'
checks={}
payment_name=None
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    context=browser.new_context(viewport={'width':1440,'height':950})
    writer=context.new_page()
    writer.goto(origin+'/login')
    writer.locator('#login_email').fill('Administrator')
    writer.locator('#login_password').fill((root/'.local/dev/acceptance.localhost.admin_password').read_text().strip())
    writer.locator('section.for-login').get_by_role('button',name='Continue',exact=True).click()
    writer.wait_for_url('**/desk**',timeout=120000)
    def call(method,args):
        return writer.evaluate('async p=>frappe.xcall(p.method,p.args)',{'method':method,'args':args})
    reader_context=browser.new_context(storage_state=context.storage_state(),viewport={'width':1440,'height':950})
    reader=reader_context.new_page()
    try:
        invoices=call('frappe.client.get_list',{'doctype':'Sales Invoice','filters':{'company':company,'docstatus':1,'remarks':'P1A-NATIVE-FLOW-2026'},'fields':['name','outstanding_amount'],'limit_page_length':2})
        assert len(invoices)==1 and invoices[0]['outstanding_amount']==2500,invoices
        invoice=invoices[0]['name']
        reader.goto(origin+'/desk/distribution-reports/query-report/Accounts%20Receivable')
        reader.wait_for_function('frappe.distribution_live?.ready && frappe.query_report?.distribution_filter_report==="Accounts Receivable"')
        reader.evaluate('frappe.after_ajax()')
        def balance(amount):
            reader.wait_for_function('p=>frappe.query_report.data?.some(r=>r.voucher_no===p.invoice && r.outstanding===p.amount)',arg={'invoice':invoice,'amount':amount},timeout=20000)
            reader.locator('.datatable:visible .dt-cell__content').filter(has_text=f'{amount:,.2f}').first.wait_for(state='visible')
        balance(2500)
        filters=reader.evaluate('JSON.stringify(frappe.query_report.get_filter_values(false))')
        payment=call('erpnext.accounts.doctype.payment_entry.payment_entry.get_payment_entry',{'dt':'Sales Invoice','dn':invoice,'bank_account':'P1A Synthetic Bank - P1A'})
        marker='LIVE-PAYMENT-'+uuid4().hex[:12]
        payment.update({'paid_amount':7,'received_amount':7,'reference_no':marker,'reference_date':payment['posting_date'],'custom_remarks':1,'remarks':marker})
        for reference in payment['references']:reference['allocated_amount']=7
        payment=call('frappe.client.insert',{'doc':payment})
        payment_name=payment['name']
        balance(2500)
        checks['draft_does_not_post']=call('frappe.client.get_value',{'doctype':'Sales Invoice','filters':{'name':invoice},'fieldname':'outstanding_amount'})['outstanding_amount']==2500
        call('frappe.client.submit',{'doc':payment})
        balance(2493)
        checks['submitted_payment_updates_other_browser']=True
        call('frappe.client.cancel',{'doctype':'Payment Entry','name':payment_name})
        balance(2500)
        checks['cancellation_restores_other_browser']=True
        checks['report_filters_preserved']=reader.evaluate('JSON.stringify(frappe.query_report.get_filter_values(false))')==filters
        assert all(checks.values()),checks
    finally:
        if payment_name:
            current=call('frappe.client.get',{'doctype':'Payment Entry','name':payment_name})
            if current['docstatus']==1:call('frappe.client.cancel',{'doctype':'Payment Entry','name':payment_name})
            if current['docstatus']==0:
                call('frappe.client.delete',{'doctype':'Payment Entry','name':payment_name})
            else:
                subprocess.run(['docker','compose','--env-file','.local/dev/compose.env','-f','deploy/compose.yaml','-f','deploy/compose.local.yaml','exec','-T','-e','LIVE_TEST_PAYMENT_NAME='+payment_name,'backend','bench','--site','acceptance.localhost','execute',"__import__('runpy').run_path('/opt/acceptance/cleanup_live_payment.py').get('RESULT')"],cwd=root,check=True)
        browser.close()
    print(json.dumps({'checks':checks,'passed':all(checks.values())}),flush=True)
