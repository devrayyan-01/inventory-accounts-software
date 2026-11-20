import json
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge', headless=True, args=['--host-resolver-rules=MAP *.localhost 127.0.0.1'])
    for site in ['demo.localhost', 'company-a.localhost']:
        page = browser.new_page(viewport={'width':1440,'height':1000})
        password = (root / f'.local/dev/{site}.admin_password').read_text().strip()
        page.goto(f'http://{site}:8090/login')
        page.locator('#login_email').fill('Administrator')
        page.locator('#login_password').fill(password)
        page.locator('section.for-login').get_by_role('button',name='Continue',exact=True).click()
        page.wait_for_function("window.frappe?.boot", timeout=60000)
        page.wait_for_function("document.querySelector('#desk-dock .dock-logo')",timeout=60000)
        page.evaluate('frappe.after_ajax()')
        page.wait_for_function("document.querySelector('#desk-dock .header-logo img')?.naturalWidth > 0")
        assert page.locator('#desk-dock [data-distribution-module]').evaluate_all("els=>els.map(e=>e.dataset.distributionModule)") == ['Distribution Dashboard','Selling','Buying','Stock','Accounts','Distribution Reports','System Administration']
        for small in [False, True]:
            page.evaluate('(small)=>document.body.classList.toggle("distribution-rail-small",small)',small)
            logo = page.locator('#desk-dock .dock-logo')
            assert logo.evaluate("el=>getComputedStyle(el).borderBottomWidth") == '0px'
            assert page.locator('#desk-dock .dock-utilities').evaluate("el=>getComputedStyle(el).borderBottomWidth") == '1px'
            assert page.locator('#desk-dock [data-distribution-module="System Administration"]').evaluate("el=>getComputedStyle(el,'::before').height") == '1px'
            logo_box=page.locator('#desk-dock .header-logo img').bounding_box()
            assert logo_box['width'] == logo_box['height'] == 32
            active=page.locator('#desk-dock .dock-item.active')
            assert active.evaluate("e=>getComputedStyle(e).backgroundColor !== getComputedStyle(document.body).getPropertyValue('--distribution-accent').trim()")
            admin=page.locator('#desk-dock [data-distribution-module="System Administration"]').bounding_box()
            reports=page.locator('#desk-dock [data-distribution-module="Distribution Reports"]').bounding_box()
            profile=page.locator('#desk-dock .dock-user').bounding_box()
            assert admin['y']>reports['y']+reports['height']
            assert 0 <= profile['y']-(admin['y']+admin['height']) <=20
            page.screenshot(path=str(root/f'.local/sidebar-repaired-{site}-{small}.png'))
        print(json.dumps({'site':site,'logo_divider':'removed','other_separators':'retained','expanded_and_collapsed':'passed'}),flush=True)
        page.close()
    browser.close()
