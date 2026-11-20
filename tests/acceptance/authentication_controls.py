"""Bounded functional checks of native authentication; no stress or brute-force test."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
BASE='http://acceptance.localhost:8090'

def run():
    manifest=json.loads((ROOT/'.local/persona-acceptance/credentials.json').read_text())
    assert manifest['site']=='acceptance.localhost'
    user=next(u for u in manifest['accounts'] if u['email']=='p1a-persona-sales-02@example.invalid')
    rows=[]
    def record(cid,title,passed,observation):
        rows.append(dict(id=cid,area='Authentication',role='Sales / Guest',action=title,status='pass' if passed else 'fail',expected='Native authentication boundary enforced',observed=observation,evidence='tests/acceptance/authentication_controls.py'))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True)
        try:
            guest=browser.new_context()
            r=guest.request.get(BASE+'/api/resource/Item?limit_page_length=1')
            record('AUTH-guest-read','Guest cannot list inventory',r.status in (401,403),f'Guest Item GET HTTP {r.status}')
            r=guest.request.post(BASE+'/api/method/login',form={'usr':user['email'],'pwd':'intentionally-invalid-synthetic-password'})
            record('AUTH-invalid-password','Single incorrect password denied',r.status in (401,403),f'One incorrect-password attempt HTTP {r.status}; no threshold attack')
            context=browser.new_context()
            page=context.new_page()
            page.goto(BASE+'/login',wait_until='domcontentloaded')
            page.locator('#login_email').fill(user['email'])
            page.locator('#login_password').fill(user['password'])
            page.locator('section.for-login').get_by_role('button',name='Continue',exact=True).click()
            page.wait_for_url('**/desk**',timeout=60000)
            page.wait_for_function('window.frappe?.csrf_token')
            token=page.evaluate('frappe.csrf_token')
            params={'doctype':'Customer','fields':['name'],'limit_page_length':1}
            bad=context.request.post(BASE+'/api/method/frappe.client.get_list',data=params,headers={'X-Frappe-CSRF-Token':'invalid-fixture-token'})
            good=context.request.post(BASE+'/api/method/frappe.client.get_list',data=params,headers={'X-Frappe-CSRF-Token':token})
            record('AUTH-csrf-negative','Incorrect CSRF token rejected',bad.status==400 and 'CSRFTokenError' in bad.text(),f'Cookie-auth POST with wrong CSRF token HTTP {bad.status}; class '+str(bad.json().get('exc_type')))
            record('AUTH-csrf-positive','Valid CSRF token permits allowed request',good.status==200,f'Same permitted Customer read POST with valid CSRF token HTTP {good.status}')
            saved=context.storage_state()
            logout=context.request.post(BASE+'/api/method/logout',headers={'X-Frappe-CSRF-Token':token})
            replay=browser.new_context(storage_state=saved)
            after=replay.request.get(BASE+'/api/resource/Customer?limit_page_length=1')
            record('AUTH-logout-replay','Logged-out session cannot be replayed',logout.status==200 and after.status in (401,403),f'Logout HTTP {logout.status}; old cookie replay Customer GET HTTP {after.status}')
        finally:browser.close()
    out=ROOT/'docs/evidence/production-readiness/authentication.json'
    out.write_text(json.dumps({'rows':rows,'limits':['Five bounded functional cases, not full security audit or rate-limit threshold testing. No account settings changed.']},indent=2),encoding='utf-8')
    print(json.dumps(rows,indent=2))

if __name__=='__main__':run()
