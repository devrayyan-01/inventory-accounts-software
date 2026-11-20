"""Check an ordinary report denial in the synthetic Accounts session."""
import argparse
import json
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright

from persona_accounts_admin import BASE, CREDS, ROOT


def open_general_ledger(page):
    with page.expect_response(lambda response: (
        urlsplit(response.url).path.endswith('query_report.run')
        and parse_qs(urlsplit(response.url).query).get('report_name') == ['General Ledger']
    ), timeout=30000) as fetched:
        page.evaluate("() => frappe.set_route('query-report', 'General Ledger')")
    assert fetched.value.status == 200, 'Accounts must retain its allowed report'
    page.wait_for_function("frappe.query_report?.report_name === 'General Ledger' && frappe.query_report.$report.is(':visible')")
    return fetched.value.status


def run(expect_recovered=False):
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
            general_ledger = []
            if expect_recovered:
                general_ledger.append(open_general_ledger(page))
            allowlist = page.evaluate("() => Object.hasOwn(frappe.boot.allowed_reports, 'Stock Ledger')")
            with page.expect_response(lambda response: 'query_report.get_script' in response.url or
                                      'query_report.get_report_doc' in response.url, timeout=20000):
                page.evaluate("() => frappe.set_route('query-report', 'Stock Ledger')")
            page.wait_for_function("frappe.get_route()[1] === 'Stock Ledger'")
            if expect_recovered:
                page.get_by_text('This report could not be opened.', exact=True).wait_for(state='visible')
            else:
                page.wait_for_timeout(1000)
            state = page.evaluate("""() => ({route:frappe.get_route(), title:frappe.query_report?.page_title,
                reportVisible:frappe.query_report?.$report.is(':visible'),
                dialogs:[...document.querySelectorAll('.modal.show, .modal.in')].map(el => el.innerText.slice(0,400))})""")
            if expect_recovered:
                page.keyboard.press('Escape')
                page.evaluate("() => frappe.set_route('List', 'Customer')")
                page.wait_for_function("frappe.get_route()[0] === 'List'")
                with page.expect_response(lambda response: 'query_report.get_script' in response.url, timeout=20000):
                    page.evaluate("() => frappe.set_route('query-report', 'Stock Ledger')")
                page.get_by_text('This report could not be opened.', exact=True).wait_for(state='visible')
                page.keyboard.press('Escape')
                general_ledger.append(open_general_ledger(page))
        finally:
            browser.close()
    result = {'site': manifest['site'], 'state': state, 'page_errors': errors,
              'exceptions': exceptions, 'failed_requests': requests,
              'stock_ledger_in_boot': allowlist, 'allowed_report_statuses': general_ledger}
    (ROOT/'.local/denied-report-recheck.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result))
    if expect_recovered:
        assert not errors and not exceptions, 'Report denial left an unhandled browser error'
        assert not state['reportVisible'], 'Previous report remained visible'
        assert any(row['status'] == 403 and row['path'].endswith('query_report.get_script') for row in requests)
        assert general_ledger == [200, 200]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--expect-recovered', action='store_true')
    run(parser.parse_args().expect_recovered)
