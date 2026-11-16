"""Native colour dropdown, report chart card, contrast and sticky-header checks."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--target', choices=['test', 'demo', 'dev'], default='test')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    site, port, env = {'test': ('restore.localhost', 8091, 'test'), 'demo': ('demo.localhost', 8090, 'dev'),
                       'dev': ('company-a.localhost', 8090, 'dev')}[args.target]
    checks, errors = {}, []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True, ignore_default_args=['--hide-scrollbars'])
        page = browser.new_page(viewport={'width': 1440, 'height': 760})
        page.on('pageerror', lambda error: errors.append(str(error)))
        try:
            page.goto(f'http://{site}:{port}/login')
            page.locator('#login_email').fill('Administrator')
            page.locator('#login_password').fill((root / '.local' / env / f'{site}.admin_password').read_text().strip())
            page.locator('section.for-login').get_by_role('button', name='Continue', exact=True).click()
            page.wait_for_url('**/desk**', timeout=120000)
            page.goto(f'http://{site}:{port}/desk/distribution-reports/query-report/Accounts%20Payable')
            page.wait_for_function("document.body.classList.contains('distribution-simple') && !!frappe.query_report?.filters")
            page.evaluate('frappe.after_ajax()')
            if args.target == 'dev':
                checks['company_default_savtech'] = page.evaluate("frappe.boot.distribution_default_colour==='savtech' && document.body.dataset.distributionColour==='savtech'")
                checks['company_name_savtech'] = page.evaluate("frappe.defaults.get_default('company')==='Savtech'")
            old = page.evaluate("""() => { const key='distribution-colour:'+frappe.session.user+(frappe.boot.distribution_default_colour?':'+frappe.boot.distribution_default_colour:''); return {key,theme:document.documentElement.dataset.theme,colour:localStorage.getItem(key)}; }""")
            try:
                page.locator('.distribution-tools-handle').hover()
                page.get_by_role('button', name='Colours', exact=True).click()
                popup = page.locator('.distribution-colour-popover')
                popup.wait_for(state='visible')
                checks['non_modal_dropdown'] = page.locator('.modal:visible,.modal-backdrop').count() == 0
                popup.get_by_role('button', name='Savtech', exact=True).click()
                page.evaluate("document.documentElement.dataset.theme='dark'")
                checks['savtech_palette'] = page.evaluate("document.body.dataset.distributionColour==='savtech' && getComputedStyle(document.body).getPropertyValue('--distribution-page').trim()==='#0b0f26' && getComputedStyle(document.querySelector('#desk-dock')).backgroundColor==='rgb(16, 19, 41)'")
                page.screenshot(path=str(root / '.local/browser' / f'{args.target}-savtech-theme.png'))
                page.get_by_role('button', name='Orange', exact=True).click()
                page.evaluate("document.documentElement.dataset.theme='light'")
                checks['company_theme_palette'] = page.evaluate("document.body.dataset.distributionColour==='orange' && getComputedStyle(document.body).getPropertyValue('--distribution-surface').trim()==='#ffffff' && getComputedStyle(document.querySelector('#desk-dock')).backgroundColor==='rgb(23, 23, 23)'")
                page.screenshot(path=str(root / '.local/browser' / f'{args.target}-orange-theme.png'))
                page.get_by_role('button', name='Ocean', exact=True).click()
                checks['preset_preview'] = page.evaluate("document.body.dataset.distributionColour === 'blue'")
                page.locator('#distribution-custom-colour').fill('#ffff00')
                checks['custom_preview'] = page.evaluate("document.body.dataset.distributionColour === 'custom' && getComputedStyle(document.body).getPropertyValue('--distribution-accent').trim() === '#ffff00'")
                page.locator('#distribution-custom-colour').fill('#invalid')
                checks['invalid_rejected'] = page.evaluate("getComputedStyle(document.body).getPropertyValue('--distribution-accent').trim() === '#ffff00'")
                page.locator('#distribution-custom-colour').fill('#2563eb')
                page.screenshot(path=str(root / '.local/browser' / f'{args.target}-colour-dropdown.png'))
                picker = popup.locator('.color-map').bounding_box()
                page.mouse.click(picker['x'] + picker['width'] * .6, picker['y'] + picker['height'] * .4)
                checks['native_picker_changes_colour'] = page.locator('#distribution-custom-colour').input_value().lower() != '#2563eb'
                checks['toolbar_remains_visible'] = page.locator('#distribution-dock.is-open').count() == 1
                page.locator('#distribution-custom-colour').fill('#2563eb')
                page.keyboard.press('Escape')
                popup.wait_for(state='hidden')
                checks['escape_returns_focus'] = page.get_by_role('button', name='Colours', exact=True).evaluate('el=>el===document.activeElement')
                page.reload()
                page.wait_for_function("document.body.dataset.distributionColour === 'custom'")
                checks['custom_persisted'] = page.evaluate("getComputedStyle(document.body).getPropertyValue('--distribution-accent').trim() === '#2563eb'")
                page.evaluate('frappe.after_ajax()')
                checks['inventory_boxes_icon'] = page.locator('#desk-dock .dock-items [aria-label="Inventory"] use').get_attribute('href') == '#icon-boxes'
                for theme in ['light', 'dark']:
                    page.evaluate('(theme)=>document.documentElement.dataset.theme=theme', theme)
                    page.wait_for_timeout(100)
                    checks[theme+'_text_contrast'] = page.evaluate(r"""() => {
                      const rgb=s=>s.match(/[\d.]+/g).slice(0,3).map(Number);
                      const lum=s=>rgb(s).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
                      const ratio=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);
                      const input=[...document.querySelectorAll('.page-form input.form-control')].find(e=>e.offsetWidth);
                      const st=getComputedStyle(input);
                      const placeholder=getComputedStyle(input,'::placeholder');
                      return ratio(st.color,st.backgroundColor)>=4.5 && ratio(placeholder.color,st.backgroundColor)>=4.5;
                    }""")
                    chart=page.locator('.page-container:visible .chart-wrapper:visible')
                    if args.target in ('test', 'demo'):
                        chart.wait_for(state='visible')
                    if args.target in ('test', 'demo') or chart.count():
                        checks[theme+'_chart_card'] = chart.evaluate("e=>parseFloat(getComputedStyle(e).borderRadius)>=16 && getComputedStyle(e).borderTopStyle==='solid'")
                        checks[theme+'_slim_ageing'] = chart.evaluate("e=>!e.querySelector('.percentage-chart') || e.getBoundingClientRect().height<260")
                    head=page.locator('.page-container:visible .page-head')
                    page.set_viewport_size({'width':1440,'height':600})
                    page.locator('.main-section').evaluate('e=>e.scrollTop=e.scrollHeight')
                    checks[theme+'_header_opaque_surround'] = head.evaluate("e=>getComputedStyle(e,'::before').backgroundColor!=='rgba(0, 0, 0, 0)' && getComputedStyle(e,'::after').backgroundColor===getComputedStyle(e).backgroundColor && getComputedStyle(e).isolation==='isolate' && getComputedStyle(e).position==='sticky'")
                    page.screenshot(path=str(root / '.local/browser' / f'{args.target}-report-{theme}-scrolled.png'))
                    page.locator('.main-section').evaluate('e=>e.scrollTop=0')
                    page.set_viewport_size({'width':1440,'height':760})
                page.set_viewport_size({'width':390,'height':844})
                page.screenshot(path=str(root / '.local/browser' / f'{args.target}-report-mobile.png'))
                page.locator('.distribution-tools-handle').hover()
                page.get_by_role('button', name='Colours', exact=True).click()
                popup.wait_for(state='visible')
                r=popup.bounding_box()
                checks['mobile_dropdown_within_viewport'] = r['x']>=0 and r['x']+r['width']<=391
                page.keyboard.press('Escape')
            finally:
                page.evaluate("old=>{document.documentElement.dataset.theme=old.theme; if(old.colour===null)localStorage.removeItem(old.key);else localStorage.setItem(old.key,old.colour);}",old)
            checks['no_browser_errors'] = not errors
            print(json.dumps({'target':args.target,'checks':checks,'errors':errors,'passed':all(checks.values())}))
            assert all(checks.values())
        finally:
            browser.close()


if __name__ == '__main__':
    main()
