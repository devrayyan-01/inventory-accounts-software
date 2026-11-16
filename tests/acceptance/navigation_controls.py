"""Exercise native navigation controls with real pointer movement and browser layout."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--target', choices=['test', 'demo', 'dev'], default='test')
    parser.add_argument('--candidate', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    site, port, env = {'test': ('restore.localhost', 8091, 'test'),
                       'demo': ('demo.localhost', 8090, 'dev'),
                       'dev': ('company-a.localhost', 8090, 'dev')}[args.target]
    password = (root / '.local' / env / f'{site}.admin_password').read_text().strip()
    checks, errors = {}, []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True, ignore_default_args=['--hide-scrollbars'])
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.on('pageerror', lambda e: errors.append(type(e).__name__))
        if args.candidate:
            public = root / 'apps/distribution_suite/distribution_suite/public'
            for name, kind, mime in [('distribution_desk', 'js', 'application/javascript'),
                                      ('distribution_navigation', 'js', 'application/javascript'),
                                      ('distribution_desk', 'css', 'text/css')]:
                body = (public / kind / (name + '.bundle.' + kind)).read_text(encoding='utf-8')
                page.route('**/' + name + '.bundle.*.' + kind,
                           lambda route, request, body=body, mime=mime: route.fulfill(body=body, content_type=mime))
        try:
            page.goto(f'http://{site}:{port}/login')
            page.locator('#login_email').fill('Administrator')
            page.locator('#login_password').fill(password)
            page.locator('section.for-login').get_by_role('button', name='Continue', exact=True).click()
            page.wait_for_url('**/desk**', timeout=120000)
            page.goto(f'http://{site}:{port}/desk/distribution-dashboard/dashboard-view/Accounts')
            page.wait_for_function("document.body.classList.contains('distribution-simple')")
            page.wait_for_function('!!frappe.dashboard?.number_card_group')
            page.evaluate('frappe.after_ajax()')
            rail = page.locator('#desk-dock .dock-items')
            if page.locator('body.distribution-rail-small').count():
                page.get_by_role('button', name='Expand sidebar', exact=True).click()
            # Move through the gap slowly: a click/locator jump would miss the reported bug.
            page.locator('.distribution-tools-handle').hover()
            page.wait_for_timeout(180)
            target = page.get_by_role('button', name='Colours', exact=True).bounding_box()
            page.mouse.move(target['x'] + target['width']/2, target['y'] + target['height']/2, steps=20)
            page.wait_for_timeout(300)
            checks['hover_bar_stays_open'] = page.locator('#distribution-dock.is-open').count() == 1
            page.mouse.move(1300, 300)
            page.wait_for_timeout(400)
            checks['hover_bar_closes_on_leave'] = page.locator('#distribution-dock.is-open').count() == 0
            # Dashboard must reset the highlighted section even when already at its route.
            for section in ['Reports', 'System Administration', 'Accounts']:
                rail.get_by_role('button', name=section, exact=True).click()
                page.wait_for_function('frappe.app.sidebar.sidebar_expanded')
                checks[section + '_one_panel'] = page.locator('.body-sidebar:visible').count() == 1
                anchors = page.locator('.body-sidebar .sidebar-items .item-anchor:visible')
                checks[section + '_icons'] = anchors.evaluate_all("els => els.every(el => !!el.querySelector('.sidebar-item-icon svg'))")
                if section != 'Accounts':
                    before_count = anchors.count()
                    page.locator('.body-sidebar .section-item .item-anchor').first.click()
                    checks[section + '_folder_stays_open'] = page.evaluate('frappe.app.sidebar.sidebar_expanded')
                    checks[section + '_child_icons'] = anchors.count() > before_count and anchors.evaluate_all("els => els.every(el => !!el.querySelector('.sidebar-item-icon svg'))")
                rail.get_by_role('button', name='Dashboard', exact=True).click()
                page.wait_for_function("frappe.get_route()[0] === 'dashboard-view'")
                page.evaluate('frappe.after_ajax()')
                checks[section + '_dashboard_reset'] = page.evaluate("!frappe.app.sidebar.sidebar_expanded && !frappe.app.sidebar.distribution_menu_shell && document.querySelector('#desk-dock .dock-items .active')?.getAttribute('aria-label') === 'Dashboard'")
            page.evaluate("frappe.set_route('List','Payment Entry')")
            page.wait_for_function("frappe.get_route()[1] === 'Payment Entry'")
            page.evaluate('frappe.after_ajax()')
            rail.get_by_role('button', name='Dashboard', exact=True).click()
            page.wait_for_function("frappe.get_route()[0] === 'dashboard-view'")
            checks['dashboard_from_list'] = True
            checks['utilities_aligned'] = page.evaluate("""() => {
                const center = el => { const r=el.getBoundingClientRect(); return r.x+r.width/2; };
                const x=center(document.querySelector('#desk-dock .dock-items .dock-item-icon'));
                return [...document.querySelectorAll('#desk-dock .dock-utilities .dock-item-icon')].every(el=>Math.abs(center(el)-x)<1);
            }""")
            checks['rounded_heading'] = page.locator('.page-container:visible .page-head').evaluate("el=>parseFloat(getComputedStyle(el).borderTopLeftRadius)>=16")
            for collapsed in [False, True]:
                if collapsed:
                    page.get_by_role('button', name='Collapse sidebar', exact=True).click()
                avatar = page.locator('#desk-dock .dock-user-button .avatar').bounding_box()
                checks['avatar_square_' + str(collapsed)] = abs(avatar['width']-avatar['height'])<1 and avatar['width']>=28
            page.get_by_role('button', name='Expand sidebar', exact=True).click()
            # Small viewport forces real rail overflow; invisible thumbs must retain wheel scrolling.
            page.set_viewport_size({'width':1440, 'height':600})
            page.mouse.move(1300, 300)
            scroller = page.locator('#desk-dock .dock-items')
            thumb = "el=>getComputedStyle(el,'::-webkit-scrollbar-thumb').backgroundColor"
            checks['scrollbar_idle_hidden'] = scroller.evaluate(thumb) == 'rgba(0, 0, 0, 0)'
            scroller.hover()
            checks['scrollbar_hover_visible'] = scroller.evaluate(thumb) != 'rgba(0, 0, 0, 0)'
            page.mouse.wheel(0, 400)
            page.wait_for_function("document.querySelector('#desk-dock .dock-items').scrollTop>0")
            checks['wheel_scroll'] = True
            page.get_by_role('button', name='Collapse sidebar', exact=True).click()
            checks['collapsed_overflow_icons_aligned'] = page.evaluate("""() => {
                const center = el => {const r=el.getBoundingClientRect(); return r.x+r.width/2;};
                const x=center(document.querySelector('#desk-dock .dock-user-button .avatar'));
                return [...document.querySelectorAll('#desk-dock .dock-item-icon')].every(el=>Math.abs(center(el)-x)<1);
            }""")
            scroller.evaluate('el=>el.scrollTop=0')
            scroller.hover()
            track = scroller.bounding_box()
            metrics = scroller.evaluate('el=>({height:el.clientHeight,extent:el.scrollHeight})')
            thumb_height = metrics['height'] ** 2 / metrics['extent']
            x = track['x'] + track['width'] - 3
            page.mouse.move(x, track['y'] + thumb_height / 2)
            page.screenshot(path=str(root / '.local/browser' / (args.target + '-rail-drag-start.png')))
            page.mouse.down()
            page.mouse.move(x, track['y'] + track['height'] - 2, steps=12)
            page.mouse.up()
            page.wait_for_function("document.querySelector('#desk-dock .dock-items').scrollTop>0")
            checks['scrollbar_drag_down'] = True
            page.screenshot(path=str(root / '.local/browser' / (args.target + '-rail-bottom.png')))
            page.mouse.move(x, track['y'] + track['height'] - thumb_height / 2)
            page.mouse.down()
            page.mouse.move(x, track['y'] + 2, steps=12)
            page.mouse.up()
            page.wait_for_function("document.querySelector('#desk-dock .dock-items').scrollTop<2")
            checks['scrollbar_drag_up'] = True
            page.screenshot(path=str(root / '.local/browser' / (args.target + '-rail-top.png')))
            page.get_by_role('button', name='Expand sidebar', exact=True).click()
            page.set_viewport_size({'width':1440, 'height':900})
            rail.get_by_role('button', name='Reports', exact=True).click()
            page.screenshot(path=str(root / '.local/browser' / (args.target + '-navigation-controls.png')))
            logout = page.get_by_role('button', name='Sign out', exact=True)
            checks['signout_present'] = logout.count() == 1
            if checks['signout_present']:
                logout.click()
                page.locator('.modal:visible').get_by_role('button', name='Yes', exact=True).click()
                page.wait_for_url('**/login**', timeout=30000)
                checks['native_signout'] = page.locator('#login_email').is_visible()
            checks['no_browser_errors'] = not errors
            print(json.dumps({'target':args.target, 'checks':checks, 'passed':all(checks.values())}))
            assert all(checks.values()), 'Navigation checks failed'
        except Exception:
            print(json.dumps({'checks_before_failure':checks, 'url':page.url,
                              'rail':page.locator('#desk-dock').inner_text() if page.locator('#desk-dock').count() else None}),flush=True)
            page.screenshot(path=str(root / '.local/browser' / (args.target + '-controls-failure.png')))
            raise
        finally:
            browser.close()


if __name__ == '__main__':
    main()
