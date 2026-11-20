"""Preset selection, soft accents, matching logo tint and persistence on the test site."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[2]
checks={}
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge',headless=True)
    page=b.new_page(viewport={'width':1440,'height':950})
    page.goto('http://acceptance.localhost:8090/login')
    page.locator('#login_email').fill('Administrator')
    page.locator('#login_password').fill((root/'.local/dev/acceptance.localhost.admin_password').read_text().strip())
    page.locator('section.for-login').get_by_role('button',name='Continue',exact=True).click()
    page.wait_for_url('**/desk**',timeout=120000)
    page.goto('http://acceptance.localhost:8090/desk/system-administration/company/Phase%201%20Evaluation%20A')
    page.wait_for_function('cur_frm?.doctype==="Company" && frappe.distribution_live?.ready')
    page.evaluate('frappe.after_ajax()')
    original_logo=page.evaluate("cur_frm.doc.company_logo || ''")
    def menu():
        page.locator('.distribution-tools-handle').hover()
        page.get_by_role('button',name='Colours',exact=True).click()
        return page.locator('.distribution-colour-popover')
    try:
        page.evaluate("async ()=>{const url='/assets/distribution_suite/images/savtech.svg';if(cur_frm.doc.company_logo===url)return;await cur_frm.set_value('company_logo',url);await cur_frm.save();}")
        page.wait_for_function("document.querySelector('#desk-dock .header-logo img')?.naturalWidth > 0")
        for mode in ['light','dark']:
            page.evaluate('mode=>document.documentElement.dataset.theme=mode',mode)
            popup=menu()
            for name in ['savtech','orange','pink','violet','blue','teal','amber','slate']:
                popup.locator(f'button[data-colour="{name}"]').click()
                checks[mode+'_'+name+'_selected']=page.evaluate('name=>document.body.dataset.distributionColour===name',name)
                page.wait_for_timeout(250)  # Native colour transition must finish before comparison.
                checks[mode+'_'+name+'_soft_active_accent']=page.locator('#desk-dock .dock-items .active').evaluate('''e=>{
                    const s=getComputedStyle(e), probe=document.createElement('span');
                    probe.style.color=s.getPropertyValue('--distribution-accent-soft');e.appendChild(probe);
                    const accent=getComputedStyle(probe).color;probe.remove();
                    return s.backgroundColor===accent;
                }''')
                if name=='slate':
                    checks[mode+'_slate_neutral_logo']=page.locator('#desk-dock .header-logo img').evaluate('e=>getComputedStyle(e).filter==="grayscale(1)"')
                    checks[mode+'_toolbar_logo_matches']=page.locator('.distribution-company-mark img').evaluate('e=>getComputedStyle(e).filter==="grayscale(1)"')
            page.keyboard.press('Escape')
            page.mouse.click(1200,110)
            page.wait_for_function('getComputedStyle(document.querySelector(".distribution-tools-panel")).opacity==="0"')
            page.screenshot(path=str(root/'.local/browser'/f'slate-{mode}.png'),full_page=True)
        page.reload()
        page.wait_for_function('frappe.distribution_live?.ready')
        page.locator('#desk-dock .header-logo img[data-company-logo]').wait_for()
        checks['slate_persisted']=page.evaluate('document.body.dataset.distributionColour==="slate"')
        checks['logo_persisted']=page.locator('#desk-dock .header-logo img').evaluate('e=>getComputedStyle(e).filter==="grayscale(1)"')
        print(json.dumps({'checks':checks,'passed':all(checks.values())}),flush=True)
        assert all(checks.values()),checks
    finally:
        page.evaluate("async logo=>frappe.xcall('frappe.client.set_value',{doctype:'Company',name:'Phase 1 Evaluation A',fieldname:'company_logo',value:logo})",original_logo)
        b.close()
