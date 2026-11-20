"""Check an ordinary report denial in the synthetic Accounts session."""
import json
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from persona_accounts_admin import BASE, CREDS, ROOT


def run():
    manifest = json.loads(CREDS.read_text(encoding='utf-8'))
    assert manifest['site'] == 'acceptance.localhost' and manifest['policy'] == 'native-baseline'
    account = next(row for row in manifest['accounts'] if row['cohort'] == 'accounts')
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge', headless=True)
        try:
            context = browser.new_context()
            page = context.new_page()
            page.goto(BASE + '/login', wait_until='domcontentloaded')
            page.locator('#login_email').fill(account['email'])
            page.locator('#login_password').fill(account['password'])
            page.locator('section.for-login').get_by_role('button', name='Continue', exact=True).click()
            page.wait_for_url('**/desk**', timeout=30000)
            page.wait_for_function('window.frappe?.app && frappe.boot?.distribution_current_company')
            assert page.evaluate('frappe.boot.distribution_current_company') == 'Phase 1 Evaluation A'
            errors, exceptions, requests = [], [], []
            cdp = context.new_cdp_session(page)
            cdp.send('Runtime.enable')
            def exception(event):
                data = event['exceptionDetails']
                exceptions.append({
                    'text': data['text'],
                    'frames': [{
                        'function': frame['functionName'], 'path': urlsplit(frame['url']).path,
                        'line': frame['lineNumber'], 'column': frame['columnNumber'],
                    } for frame in data.get('stackTrace', {}).get('callFrames', [])[:8]],
                })
            cdp.on('Runtime.exceptionThrown', exception)
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('response', lambda response: requests.append({
                'status': response.status, 'path': urlsplit(response.url).path,
            }) if '/api/method/' in response.url and response.status >= 400 else None)
            with page.expect_response(lambda response: 'query_report.get_script' in response.url or
                                      'query_report.get_report_doc' in response.url, timeout=20000):
                page.evaluate("() => frappe.set_route('query-report', 'Stock Ledger')")
            page.wait_for_function("frappe.get_route()[1] === 'Stock Ledger'")
            page.wait_for_timeout(1000)
            state = page.evaluate("""() => ({route:frappe.get_route(), title:frappe.query_report?.page_title,
                dialogs:[...document.querySelectorAll('.modal.show, .modal.in')].map(el => el.innerText.slice(0,400))})""")
        finally:
            browser.close()
    result = {'site': manifest['site'], 'state': state, 'page_errors': errors,
              'exceptions': exceptions, 'failed_requests': requests}
    (ROOT/'.local/denied-report-recheck.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    run()
