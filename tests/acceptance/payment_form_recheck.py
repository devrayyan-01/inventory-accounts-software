"""Open a saved Payment Entry draft on the synthetic site and retain form diagnostics."""
import json
from datetime import date
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from persona_accounts_admin import BASE, CREDS, PREFIX, ROOT, api_data, draft_workflow


def run():
    manifest = json.loads(CREDS.read_text(encoding='utf-8'))
    assert manifest['site'] == 'acceptance.localhost' and manifest['policy'] == 'native-baseline'
    account = next(row for row in manifest['accounts']
                   if row['cohort'] == 'accounts' and row['email'].endswith('-01@example.invalid'))
    rows, errors, failed_requests = [], [], []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge', headless=True)
        try:
            context = browser.new_context()
            page = context.new_page()
            page.on('pageerror', lambda error: errors.append({'message': str(error), 'stack': error.stack}))
            page.on('response', lambda response: failed_requests.append({
                'status': response.status, 'path': urlsplit(response.url).path,
            }) if response.status >= 400 else None)
            page.goto(BASE + '/login', wait_until='domcontentloaded')
            page.locator('#login_email').fill(account['email'])
            page.locator('#login_password').fill(account['password'])
            page.locator('section.for-login').get_by_role('button', name='Continue', exact=True).click()
            page.wait_for_url('**/desk**', timeout=30000)
            page.wait_for_function('window.frappe?.app && frappe.boot?.distribution_current_company')
            company = page.evaluate('frappe.boot.distribution_current_company')
            assert company == 'Phase 1 Evaluation A', 'Only the synthetic company is allowed'
            accounts = api_data(context, 'Account', ['name', 'account_type'], {'company': company, 'is_group': 0})
            cash = [row['name'] for row in accounts if row['account_type'] in ('Cash', 'Bank')]
            assert len(cash) >= 2
            draft_workflow(rows, 'accounts', context, page, company, 'Payment Entry', {
                'doctype': 'Payment Entry', 'company': company, 'payment_type': 'Internal Transfer',
                'posting_date': str(date.today()), 'paid_from': cash[0], 'paid_to': cash[1],
                'paid_amount': 1, 'received_amount': 1, 'remarks': PREFIX + ' transfer draft',
            }, {'reference_no': PREFIX + ' transfer edit'}, page.evaluate('frappe.csrf_token'))
            diagnostic = page.evaluate("""() => ({route:frappe.get_route(), form:window.cur_frm && {
                doctype:cur_frm.doctype, name:cur_frm.doc?.name,
                visible:cur_frm.wrapper?.is?.(':visible') ?? null,
            }})""")
        finally:
            browser.close()
    result = {'site': manifest['site'], 'rows': rows, 'form': diagnostic,
              'page_errors': errors, 'failed_requests': failed_requests}
    destination = ROOT / 'docs/evidence/production-readiness/payment-form-recheck.json'
    destination.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result))
    assert rows and rows[0]['evidence'].get('after_delete_http') == 404, 'Draft cleanup must be verified'


if __name__ == '__main__':
    run()
