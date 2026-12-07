"""Fixed main tabs, retained utilities and theme-responsive brand mark."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--target',choices=['test','demo','dev'],default='test')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]
    site,port,env={'test':('restore.localhost',8091,'test'),'demo':('demo.localhost',8090,'dev'),'dev':('company-a.localhost',8090,'dev')}[args.target]
    checks,errors={},[]
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='msedge',headless=True,ignore_default_args=['--hide-scrollbars'])
        page=browser.new_page(viewport={'width':1440,'height':900})
        page.on('pageerror',lambda e:errors.append(type(e).__name__))
        try:
            page.goto(f'http://{site}:{port}/login')
            page.locator('#login_email').fill('Administrator')
            page.locator('#login_password').fill((root/'.local'/env/f'{site}.admin_password').read_text().strip())
            page.locator('section.for-login').get_by_role('button',name='Continue',exact=True).click()
            page.wait_for_url('**/desk**',timeout=120000)
            page.wait_for_function("document.body.classList.contains('distribution-simple')")
            page.evaluate('frappe.after_ajax()')
            head=page.locator('.page-container:visible .page-head')
            checks['sidebar_utilities_retained']=page.locator('#desk-dock .distribution-rail-toggle').count()==1 and page.locator('#desk-dock .sidebar-notification').count()==1
            for route in [['List','Item'],['Tree','Account'],['query-report','Trial Balance'],['dashboard-view','Accounts']]:
                page.evaluate('(route)=>frappe.set_route(...route)',route)
                page.evaluate('frappe.after_ajax()')
                page.locator('#desk-dock .distribution-rail-toggle').wait_for(state='visible')
            checks['controls_survive_routes']=True
            titles=page.locator('#desk-dock .dock-items .dock-item').evaluate_all('els=>els.map(e=>e.getAttribute("aria-label"))')
            checks['admin_above_accounts']=titles.index('System Administration')+1==titles.index('Accounts')
            checks['utility_separator']=page.locator('#desk-dock .dock-utilities').evaluate('e=>getComputedStyle(e).borderBottomWidth==="1px"')
            page.locator('#desk-dock .sidebar-notification').click()
            page.locator('.sidebar-panel:visible').wait_for()
            checks['native_notifications_open']=True
            page.keyboard.press('Escape')
            if page.locator('body.distribution-rail-small').count(): page.locator('.distribution-rail-toggle').click()
            rail=page.locator('#desk-dock .dock-items')
            for height in [900,650,600]:
                page.set_viewport_size({'width':1440,'height':height})
                checks[f'all_controls_in_view_{height}']=page.locator('#desk-dock .dock-item').evaluate_all('els=>els.every(e=>{const r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight;})')
                checks[f'all_tabs_fit_{height}']=rail.evaluate('e=>e.scrollHeight<=e.clientHeight+1')
                before=rail.get_by_role('button',name='Dashboard',exact=True).bounding_box()
                rail.hover(); page.mouse.wheel(0,350); page.wait_for_timeout(100)
                after=rail.get_by_role('button',name='Dashboard',exact=True).bounding_box()
                checks[f'tabs_static_{height}']=abs(before['y']-after['y'])<1
            checks['expanded_signout_text']=page.locator('.distribution-signout .dock-item-label').is_visible()
            page.locator('.distribution-rail-toggle').click()
            checks['collapsed_signout_icon_only']=not page.locator('.distribution-signout .dock-item-label').is_visible()
            checks['sidebar_collapses']=page.locator('body.distribution-rail-small').count()==1
            for collapsed in [True,False]:
                if not collapsed: page.get_by_role('button',name='Expand sidebar',exact=True).click()
                checks[f'logo_aligned_{collapsed}']=page.evaluate('''() => {
                    const center=e=>{const r=e.getBoundingClientRect();return r.x+r.width/2;};
                    const logo=document.querySelector('#desk-dock .header-logo img');
                    return Math.abs(center(logo)-center(document.querySelector('#desk-dock .dock-items .dock-item-icon')))<1 && Math.abs(logo.width-logo.height)<1;
                }''')
            page.set_viewport_size({'width':1440,'height':900})
            page.locator('.distribution-tools-handle').hover()
            page.get_by_role('button',name='Colours',exact=True).click()
            popup=page.locator('.distribution-colour-popover')
            popup.get_by_role('button',name='Orange',exact=True).click()
            page.keyboard.press('Escape')
            page.evaluate("document.documentElement.dataset.theme='light'")
            page.wait_for_function("getComputedStyle(document.querySelector('#desk-dock .dock-items .active')).backgroundColor==='rgb(249, 115, 22)'")
            checks['orange_selected_tab']=page.locator('#desk-dock .dock-items .active').evaluate("e=>getComputedStyle(e).backgroundColor==='rgb(249, 115, 22)' && getComputedStyle(e).color==='rgb(23, 23, 23)'")
            logo=page.locator('#desk-dock .header-logo img')
            checks['orange_active_icon_contrast']=page.locator('#desk-dock .dock-items .active svg').first.evaluate("e=>getComputedStyle(e).stroke==='rgb(23, 23, 23)'")
            checks['rail_title_readable']=page.locator('#desk-dock .header-title').evaluate("e=>getComputedStyle(e).color==='rgb(250, 250, 250)'")
            checks['savtech_logo']=logo.evaluate("e=>e.src.includes('/savtech.svg') && e.complete && e.naturalWidth>0")
            orange_filter=logo.evaluate('e=>getComputedStyle(e).filter')
            page.screenshot(path=str(root/'.local/browser'/f'{args.target}-header-orange.png'))
            page.locator('.distribution-tools-handle').hover()
            page.get_by_role('button',name='Colours',exact=True).click()
            popup.get_by_role('button',name='Savtech',exact=True).click()
            page.keyboard.press('Escape')
            checks['logo_tracks_theme']=logo.evaluate('e=>getComputedStyle(e).filter')!=orange_filter
            page.mouse.click(1200, 300)
            tree_styles=[]
            for doctype in ['Account','Item Group']:
                page.evaluate('(doctype)=>frappe.set_route("Tree",doctype)',doctype)
                page.evaluate('frappe.after_ajax()')
                tree=page.locator('.page-container:visible .tree.tree-rows')
                tree.wait_for(state='visible')
                row=tree.locator('.tree-link').first
                tree_styles.append(row.evaluate('e=>{const s=getComputedStyle(e);return [s.minHeight,s.borderRadius,s.paddingTop];}'))
                expand=page.locator('.page-container:visible').get_by_role('button',name='Expand/Collapse',exact=True)
                expand.click()
                page.get_by_role('menuitem',name='Collapse All',exact=True).wait_for(state='visible')
                checks['native_tree_menu_'+doctype]=True
                page.keyboard.press('Escape')
                page.screenshot(path=str(root/'.local/browser'/f'{args.target}-tree-{doctype.replace(" ","-")}.png'))
            checks['shared_tree_row_style']=tree_styles[0]==tree_styles[1]
            page.set_viewport_size({'width':390,'height':844})
            checks['mobile_utilities_fit']=page.locator('#desk-dock .dock-utilities .dock-item').evaluate_all('els=>els.length===2 && els.every(e=>{const r=e.getBoundingClientRect();return r.x>=0&&r.right<=innerWidth&&r.width>=32;})')
            page.screenshot(path=str(root/'.local/browser'/f'{args.target}-header-mobile.png'))
            checks['no_browser_errors']=not errors
            print(json.dumps({'target':args.target,'checks':checks,'passed':all(checks.values())}))
            assert all(checks.values()),checks
        finally: browser.close()


if __name__=='__main__': main()
