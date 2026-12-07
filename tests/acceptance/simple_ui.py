"""Read-only browser acceptance for the simplified native Desk. No credential output."""
import argparse
import json
from pathlib import Path
import traceback
from playwright.sync_api import sync_playwright

CHECK = 'start'


def main():
    global CHECK
    parser = argparse.ArgumentParser()
    parser.add_argument('--target', choices=['test', 'demo', 'dev', 'company-b'], default='test')
    parser.add_argument('--candidate', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    site, port, env = {'test': ('restore.localhost', 8091, 'test'),
                       'demo': ('demo.localhost', 8090, 'dev'),
                       'dev': ('company-a.localhost', 8090, 'dev'),
                       'company-b': ('company-b.localhost', 8090, 'dev')}[args.target]
    password = (root / '.local' / env / f'{site}.admin_password').read_text().strip()
    out = root / '.local/browser'
    out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True,
                                    args=['--host-resolver-rules=MAP *.localhost 127.0.0.1'])
        page = browser.new_page(viewport={'width': 1440, 'height': 1000})
        if args.candidate:
            public = root / 'apps/distribution_suite/distribution_suite/public'
            for name, kind, mime in [('distribution_desk', 'js', 'application/javascript'),
                                      ('distribution_navigation', 'js', 'application/javascript'),
                                      ('distribution_desk', 'css', 'text/css')]:
                path = public / kind / (name + '.bundle.' + kind)
                body = path.read_text(encoding='utf-8')
                if name == 'distribution_navigation':
                    body += '\n' + (public / 'js/simple_forms.js').read_text(encoding='utf-8')
                page.route('**/' + name + '.bundle.*.' + kind,
                           lambda route, request, body=body, mime=mime: route.fulfill(body=body, content_type=mime))
        errors = []
        original_theme = None
        page.on('pageerror', lambda e: errors.append({'message':str(e).replace(password, '<redacted>')[:250], 'stack': (e.stack or '').replace(password, '<redacted>')[:1000]}))
        try:
            CHECK = 'login'
            page.goto(f'http://{site}:{port}/login')
            if not args.candidate:
                assert 'ERPNext' not in page.locator('body').inner_text()
                assert 'Frappe' not in page.locator('body').inner_text()
                assert page.locator('section.for-login img.app-logo').get_attribute('src').startswith('/assets/distribution_suite/')
            page.locator('#login_email').fill('Administrator')
            page.locator('#login_password').fill(password)
            page.locator('section.for-login').get_by_role('button', name='Continue', exact=True).click()
            page.wait_for_url('**/desk**', timeout=120000)
            page.goto(f'http://{site}:{port}/desk/accounts/dashboard-view/Accounts')
            page.wait_for_function('window.frappe?.boot', timeout=30000)
            original_theme = page.evaluate("document.documentElement.dataset.themeMode || 'automatic'")
            if args.target == 'company-b' and not page.evaluate('frappe.boot.setup_complete'):
                assert not errors, errors
                print(json.dumps({'company_b_setup_preserved': True, 'errors': errors}))
                return
            CHECK = 'simple_navigation_ready'
            page.wait_for_function("document.body.classList.contains('distribution-simple')", timeout=30000)
            page.wait_for_function('!frappe.app.sidebar.sidebar_expanded')
            page.evaluate('frappe.after_ajax()')
            CHECK = 'dashboard_refresh'
            page.wait_for_function('!!frappe.dashboard?.number_card_group')
            cards_before = page.locator('.number-widget-box').count()
            assert cards_before > 0
            page.evaluate("() => { const original = frappe.dashboard.page.add_menu_item; let refresh; frappe.dashboard.page.add_menu_item = (label, action) => { if(label === 'Refresh All') refresh=action; }; frappe.dashboard.set_dropdown(); frappe.dashboard.page.add_menu_item=original; refresh(); refresh(); frappe.dashboard.set_dropdown(); }")
            page.evaluate('frappe.after_ajax()')
            assert page.locator('.number-widget-box').count() == cards_before
            titles = page.locator('#desk-dock .dock-items .dock-item').all_text_contents()
            titles = [' '.join(t.split()) for t in titles]
            assert titles == ['Dashboard', 'Sales', 'Purchases', 'Inventory', 'System Administration', 'Accounts', 'Reports'], titles
            CHECK = 'accounts_click_only_menu'
            before = page.url
            page.locator('#desk-dock .dock-items').get_by_role('button', name='Accounts', exact=True).click()
            page.wait_for_function("frappe.app.sidebar.sidebar_expanded && frappe.app.sidebar.current_module === 'Accounts'")
            assert page.url == before
            menu = page.locator('.body-sidebar .sidebar-items').inner_text()
            assert 'Trial Balance' not in menu and 'Sales Invoice' not in menu and 'Subscription' not in menu
            page.screenshot(path=str(out / f'{args.target}-simple-menu.png'))
            CHECK = 'native_payment_list'
            page.locator('.body-sidebar .sidebar-items').get_by_text('Receipts & payments', exact=True).click()
            page.wait_for_function("frappe.get_route()[1] === 'Payment Entry' && !frappe.app.sidebar.sidebar_expanded")
            page.evaluate('frappe.after_ajax()')
            assert page.evaluate("!Object.keys(cur_list.views_list.get_views()).some(v => ['Dashboard','Kanban','Calendar','Gantt'].includes(v))")
            CHECK = 'collapse_main_rail'
            page.get_by_role('button', name='Collapse sidebar', exact=True).click()
            assert page.evaluate("document.body.classList.contains('distribution-rail-small')")
            page.get_by_role('button', name='Expand sidebar', exact=True).click()
            CHECK = 'search_scope'
            assert page.evaluate("frappe.search.utils.get_doctypes('BOM').length") == 0
            assert page.evaluate("frappe.search.utils.get_doctypes('Sales Invoice').length") > 0
            CHECK = 'company_form'
            companies = page.evaluate("async () => (await frappe.db.get_list('Company', {fields:['name'], limit:1})).map(c => c.name)")
            assert companies
            page.evaluate("name => frappe.set_route('Form','Company',name)", companies[0])
            page.wait_for_function("window.cur_frm?.doctype === 'Company' && !!cur_frm.fields_dict.registration_details")
            page.locator('.distribution-simple-form:visible .form-layout').wait_for()
            page.evaluate('frappe.after_ajax()')
            assert page.evaluate("cur_frm.fields_dict.default_holiday_list.df.hidden")
            assert page.evaluate("cur_frm.fields_dict.manufacturing_section.df.hidden")
            assert page.evaluate("cur_frm.fields_dict.registration_details.df.fieldtype") == 'Small Text'
            assert page.locator('.page-container:visible .layout-side-section').is_hidden()
            CHECK = 'hidden_tab_bookmark'
            page.goto(page.url.split('#')[0] + '#dashboard_tab')
            page.wait_for_function("window.cur_frm?.doctype === 'Company' && cur_frm.layout.tabs.some(t => t.tab_link.find('.nav-link.active:visible').length)")
            CHECK = 'hover_handles_preserve_scrolling'
            page.set_viewport_size({'width': 1440, 'height': 600})
            page.evaluate("""() => {
                const candidates = [...document.querySelectorAll('*')].filter(el => {
                    const rect = el.getBoundingClientRect();
                    return rect.width > 200 && rect.height > 100 && el.scrollHeight > el.clientHeight + 30 &&
                        (['auto','scroll'].includes(getComputedStyle(el).overflowY) || el === document.scrollingElement);
                }).sort((a,b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight);
                if (!candidates.length) throw new Error('No overflowing native form container');
                candidates[0].dataset.scrollProbe = 'true'; candidates[0].tabIndex = 0; candidates[0].scrollTop = 0;
            }""")
            scroller = page.locator('[data-scroll-probe=true]')
            page.mouse.move(20, 20)
            assert scroller.evaluate("el => getComputedStyle(el).scrollbarColor") == 'rgba(0, 0, 0, 0) rgba(0, 0, 0, 0)'
            scroller.hover()
            assert scroller.evaluate("el => getComputedStyle(el).scrollbarColor") != 'rgba(0, 0, 0, 0) rgba(0, 0, 0, 0)'
            page.mouse.wheel(0, 400)
            page.wait_for_function("document.querySelector('[data-scroll-probe=true]').scrollTop > 0")
            scroller.focus()
            page.keyboard.press('Home')
            page.wait_for_function("document.querySelector('[data-scroll-probe=true]').scrollTop === 0")
            page.keyboard.press('PageDown')
            page.wait_for_function("document.querySelector('[data-scroll-probe=true]').scrollTop > 0")
            scroller.evaluate("el => {el.scrollTop=0; el.removeAttribute('tabindex'); el.removeAttribute('data-scroll-probe');}")
            page.set_viewport_size({'width': 1440, 'height': 1000})
            page.screenshot(path=str(out / f'{args.target}-simple-company.png'), full_page=True)
            CHECK = 'details_on_demand'
            details = page.locator('button:visible').filter(has_text='Details & attachments')
            details.click()
            assert page.locator('.page-container:visible .layout-side-section').is_visible()
            details.click()
            CHECK = 'chart_of_accounts'
            page.evaluate("frappe.set_route('Tree','Account')")
            page.locator('.tree-rows .tree-link').first.wait_for()
            page.evaluate('frappe.after_ajax()')
            assert page.locator('.tree-rows .tree-link').first.bounding_box()['height'] >= 44
            page.screenshot(path=str(out / f'{args.target}-accounts-tree.png'))
            CHECK = 'workspace_redirects'
            for shell in ['buying', 'selling', 'stock', 'accounts/accounting']:
                page.goto(f'http://{site}:{port}/desk/{shell}')
                page.wait_for_function("document.body.classList.contains('distribution-simple') && frappe.get_route()[0] !== 'Workspaces'")
                assert page.locator('.onboarding-widget-box:visible, iframe[src*=youtube]:visible').count() == 0
            CHECK = 'reports_native'
            page.locator('#desk-dock .dock-items').get_by_role('button', name='Reports', exact=True).click()
            page.locator('.body-sidebar .sidebar-items').get_by_text('Trial balance', exact=True).click()
            page.wait_for_function("frappe.get_route()[0] === 'query-report' && frappe.get_route()[1] === 'Trial Balance'")
            page.wait_for_function("frappe.views.QueryReport?.prototype.distribution_simple")
            page.evaluate('frappe.after_ajax()')
            assert page.evaluate("frappe.query_report.get_menu_items().every(x => ['Refresh','Print','PDF','Export'].includes(x.label))")
            CHECK = 'colour_and_mode'
            page.locator('.distribution-tools-handle').hover()
            page.locator('#distribution-dock').get_by_role('button', name='Colours', exact=True).click()
            page.get_by_role('button', name='Ocean', exact=True).click()
            assert page.evaluate("document.body.dataset.distributionColour") == 'blue'
            page.screenshot(path=str(out / f'{args.target}-colour-selector.png'))
            page.keyboard.press('Escape')
            page.locator('.distribution-tools-handle').hover()
            page.locator('#distribution-dock').get_by_role('button', name='Theme', exact=True).click()
            page.get_by_role('button', name='Dark', exact=True).click()
            page.wait_for_function("document.documentElement.dataset.theme === 'dark'")
            page.evaluate('frappe.theme_switcher.hide()')
            page.wait_for_function("!document.querySelector('.modal.show, .modal-backdrop')")
            page.screenshot(path=str(out / f'{args.target}-simple-dark.png'))
            page.reload()
            page.wait_for_function("document.body.dataset.distributionColour === 'blue' && document.body.classList.contains('distribution-simple')")
            CHECK = 'narrow_navigation'
            page.set_viewport_size({'width': 390, 'height': 844})
            page.locator('#desk-dock .dock-items').get_by_role('button', name='Inventory', exact=True).click()
            page.locator('.body-sidebar .sidebar-items').get_by_text('Products', exact=True).wait_for(state='visible')
            page.screenshot(path=str(out / f'{args.target}-simple-mobile.png'))
            page.keyboard.press('Escape')
            assert page.evaluate('!frappe.app.sidebar.sidebar_expanded')
            CHECK = 'browser_errors'
            assert not errors, errors
            print(json.dumps({'target': args.target, 'six_sections_and_admin': True, 'click_only_flyout': True,
                              'native_forms_reports_search': True, 'collapsed_company_details': True,
                              'main_rail_collapse': True, 'mobile_escape': True, 'browser_errors': errors}))
        except Exception as error:
            page.screenshot(path=str(out / f'{args.target}-simple-failure.png'), full_page=True)
            print(json.dumps({'stage': CHECK, 'error': str(error).replace(password, '<redacted>')[:800], 'browser_errors': errors, 'route': page.url,
                              'menu': page.locator('#desk-dock .dock-items').all_text_contents(),
                              'boot': page.evaluate("({setup:frappe.boot.setup_complete, profile:!!frappe.boot.distribution_navigation, shells:Object.keys(frappe.boot.module_sidebars || {}), app:!!frappe.app, sidebar:!!frappe.app?.sidebar?.wrapper, current:frappe.app?.sidebar?.current_module, expanded:frappe.app?.sidebar?.sidebar_expanded, selected:frappe.app?.sidebar?.distribution_menu_shell, scripts:[...document.scripts].map(s=>s.src).filter(s=>s.includes('distribution'))})")}))
            raise
        finally:
            if original_theme:
                page.evaluate("async mode => await frappe.xcall('frappe.core.doctype.user.user.switch_theme', {theme:mode[0].toUpperCase()+mode.slice(1)})", original_theme)
            browser.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'passed': False, 'check': CHECK, 'error_type': type(error).__name__,
                          'lines': [f.lineno for f in traceback.extract_tb(error.__traceback__) if f.filename == __file__]}))
        raise SystemExit(1) from None
