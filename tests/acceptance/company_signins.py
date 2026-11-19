"""Separate credentials and cookie sessions on the two company hosts; no data writes."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
sites = ['company-a.localhost', 'company-b.localhost']
passwords = [(root / f'.local/dev/{site}.admin_password').read_text().strip() for site in sites]
assert passwords[0] != passwords[1], 'Company passwords must differ'
with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge', headless=True,
                               args=['--host-resolver-rules=MAP *.localhost 127.0.0.1'])
    try:
        for index in [0, 1]:
            context = browser.new_context()
            own = f'http://{sites[index]}:8090'
            other = f'http://{sites[1-index]}:8090'
            response = context.request.post(own+'/api/method/login', form={'usr':'Administrator','pwd':passwords[index]})
            assert response.ok, 'Company login failed'
            assert context.request.get(own+'/api/method/frappe.auth.get_logged_user').ok
            assert context.request.get(other+'/api/method/frappe.auth.get_logged_user').status == 403, 'Session crossed company hosts'
            context.request.get(own+'/api/method/logout')
            context.close()
        print(json.dumps({'distinct_passwords':True, 'independent_sessions_both_directions':True}))
    except Exception as error:
        print(json.dumps({'failed':type(error).__name__}))
        raise SystemExit(1) from None
    finally:
        browser.close()
