"""Exercise native list selection, boolean displays and report filters on test fixtures."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[2]
checks={}
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1440,'height':950})
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error).splitlines()[0]))
    page.goto('http://acceptance.localhost:8090/login')
    page.locator('#login_email').fill('Administrator')
    page.locator('#login_password').fill((root/'.local/dev/acceptance.localhost.admin_password').read_text().strip())
    page.locator('section.for-login').get_by_role('button',name='Continue',exact=True).click()
    page.wait_for_url('**/desk**',timeout=120000)
    try:
        for doctype in ['Company','Item','Customer','Supplier','Sales Invoice','Purchase Invoice','Payment Entry']:
            page.evaluate('doctype=>frappe.set_route("List",doctype)',doctype)
            page.wait_for_function('doctype=>cur_list?.doctype===doctype',arg=doctype)
            page.evaluate('frappe.after_ajax()')
            row=page.locator('.page-container:visible .list-row-checkbox').first
            row.wait_for(state='visible')
            row.check()
            page.wait_for_timeout(700)
            checks[doctype+'_selection_retained']=row.is_checked() and page.evaluate('cur_list.checked_docnames.size>0')
            row.focus();page.keyboard.press('Space')
            checks[doctype+'_keyboard_unchecks']=not row.is_checked()
            checks[doctype+'_read_only_values_not_fake_controls']=page.locator('.page-container:visible .list-row input[type="checkbox"]:disabled').count()==0
            if doctype=='Company':
                page.evaluate("cur_list.filter_area.add([[cur_list.doctype,'is_group','=',1]])")
                page.wait_for_function('cur_list.data.length===0')
                page.evaluate('frappe.after_ajax()')
                checks['company_filter_excludes_non_groups']=page.locator('.page-container:visible .list-row-checkbox').count()==0
                page.evaluate('cur_list.filter_area.clear()')
                page.evaluate('frappe.after_ajax()')
                row.wait_for(state='visible')
                checks['company_filter_clear_restores_rows']=True
        for report in ['Accounts Payable','Accounts Receivable','Trial Balance','Stock Balance']:
            page.evaluate('report=>frappe.set_route("query-report",report)',report)
            page.wait_for_function('report=>frappe.query_report?.report_name===report && frappe.query_report.filters?.length>0',arg=report)
            page.evaluate('frappe.after_ajax()')
            page.wait_for_function('report=>frappe.query_report.distribution_filter_report===report',arg=report)
            for field in page.locator('.page-form input[type="checkbox"]:visible:not(:disabled)').evaluate_all('es=>es.map(e=>e.dataset.fieldname)'):
                box=page.locator(f'.page-form input[data-fieldname="{field}"]')
                before=box.is_checked()
                box.click()
                page.evaluate('frappe.after_ajax()')
                checks[report+'_'+field]=box.is_checked()!=before and page.evaluate('field=>Boolean(frappe.query_report.get_filter_value(field))',field)==box.is_checked()
                box.set_checked(before)
                page.evaluate('frappe.after_ajax()')
        checks['no_browser_errors']=not errors
        print(json.dumps({'checks':checks,'errors':errors,'passed':all(checks.values())}),flush=True)
        assert all(checks.values()),checks
    finally:
        if not all(checks.values()):
            print(json.dumps({'completed_checks':checks,'messages':page.locator('.modal:visible').all_inner_texts()}),flush=True)
        browser.close()
