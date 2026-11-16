"""Historical full-menu appearance baseline; use simple_ui.py for current navigation.

--candidate injects local assets into this browser only, before image deployment.
Company A/B business records are never written. The isolated restore target checks
a saved logo and restores it in finally. Theme preference is also restored.
Never print browser exceptions/passwords.
"""

import argparse
import json
import traceback
from pathlib import Path

from playwright.sync_api import sync_playwright

CHECK = "start"
SIDEBAR_SNAPSHOT = """() => JSON.stringify(Object.fromEntries(
    Object.entries(frappe.boot.module_sidebars).map(([name, data]) => [name, {
        label: data.label,
        items: (data.items || []).map(item => Object.fromEntries(
            ['label', 'type', 'link_type', 'link_to', 'route', 'parent', 'hidden'].map(key =>
                [key, typeof item[key] === 'object' ? null : item[key]])))
    }])
))"""


def main():
    global CHECK
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=("dev", "test", "company-b", "demo"), default="dev")
    parser.add_argument("--candidate", action="store_true")
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--diagnose", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    targets = {"dev": ("company-a.localhost", 8090, "dev"),
        "test": ("restore.localhost", 8091, "test"), "company-b": ("company-b.localhost", 8090, "dev"),
        "demo": ("demo.localhost", 8090, "dev")}
    site, port, environment = targets[args.target]
    password = (root / f".local/{environment}/{site}.admin_password").read_text().strip()
    out = root / ".local/browser"
    out.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True,
            args=["--host-resolver-rules=MAP *.localhost 127.0.0.1"])
        context = browser.new_context(viewport={"width": 1440, "height": 1000})
        page = context.new_page()
        if args.candidate:
            public = root / 'apps/distribution_suite/distribution_suite/public'
            page.route('**/distribution_desk.bundle.*.js', lambda route: route.fulfill(
                path=str(public / 'js/distribution_desk.bundle.js'), content_type='application/javascript'))
            page.route('**/distribution_desk.bundle.*.css', lambda route: route.fulfill(
                path=str(public / 'css/distribution_desk.bundle.css'), content_type='text/css'))
        errors = []
        page.on("pageerror", lambda error: errors.append({"type": type(error).__name__,
            "message": str(error).replace(password, '<redacted>')[:400],
            "stage": CHECK, "stack": (error.stack or '').replace(password, '<redacted>')[:900]}))
        CHECK = "login"
        page.goto(f"http://{site}:{port}/login", wait_until="domcontentloaded")
        page.locator("#login_email").fill("Administrator")
        page.locator("#login_password").fill(password)
        page.locator("section.for-login").get_by_role("button", name="Continue", exact=True).click()
        page.wait_for_url("**/desk**", timeout=120000)
        page.goto(f"http://{site}:{port}/desk/accounts/accounting", wait_until="domcontentloaded")
        CHECK = "desk_ready"
        if args.target == "company-b":
            page.wait_for_function("window.frappe?.boot && document.body.classList.contains('distribution-desk')", timeout=15000)
            if not page.evaluate("frappe.boot.setup_complete"):
                assert page.locator("#distribution-dock").count() == 0
                assert page.evaluate("getComputedStyle(document.body).getPropertyValue('--distribution-accent').trim()") in ("#e6007e", "#eb0d83")
                page.screenshot(path=str(out / 'company-b-onboarding.png'))
                print(json.dumps({"company_b_shared_design": True, "native_setup_required": True, "browser_errors": len(errors)}))
                assert not errors
                browser.close()
                return
        if args.diagnose:
            page.wait_for_function("window.frappe?.boot", timeout=15000)
            page.screenshot(path=str(out / f"{args.target}-desk-diagnostic.png"), full_page=True)
            print(json.dumps(page.evaluate("""() => ({
                setup:frappe.boot.setup_complete, route:location.pathname,
                app:!!frappe.app, sidebar:!!frappe.app?.sidebar,
                module:frappe.app?.sidebar?.current_module,
                scripts:Array.from(document.scripts).map(s=>s.src).filter(Boolean),
                body:document.body.innerText.slice(0,1500)
            })""")), flush=True)
            browser.close()
            return
        page.wait_for_function("window.frappe?.app?.sidebar?.current_module === 'Accounts'", timeout=60000)
        page.locator(".body-sidebar .sidebar-items").wait_for(state="visible")
        CHECK = "baseline"
        page.locator('.ce-block').first.wait_for(timeout=30000)
        CHECK = "native_display_names"
        assert page.evaluate("__('Stock')") == 'Inventory'
        assert page.evaluate("__('ERPNext')") == 'ERP System'
        assert page.evaluate("frappe.boot.app_data.find(app => app.app_name === 'erpnext').app_title") == 'ERP System'
        page.wait_for_function("[...document.images].some(img => img.src.endsWith('/erp-system.svg') && img.complete && img.naturalWidth > 0)")
        baseline = page.evaluate(SIDEBAR_SNAPSHOT)
        original_theme = page.evaluate("document.documentElement.getAttribute('data-theme-mode')")
        menu = page.locator(".body-sidebar .sidebar-items").inner_text()
        page.screenshot(path=str(out / f"{args.target}-desk-before.png"), full_page=True)
        if args.inspect:
            print(json.dumps(page.evaluate("""() => ({
                modules: Object.keys(frappe.boot.module_sidebars),
                links: Array.from(document.querySelectorAll('.body-sidebar a[href]')).map(a=>({text:a.textContent.trim(),href:a.getAttribute('href')})),
                dock: Array.from(document.querySelectorAll('.dock a[href]')).map(a=>({text:a.textContent.trim(),href:a.getAttribute('href')})),
                main: Array.from(document.querySelectorAll('.layout-main,.layout-main-section,.page-container,.page-head')).map(a=>({tag:a.tagName,cls:a.className})),
                defaults: {company:frappe.defaults.get_user_default('Company')}
            })""")))
            browser.close()
            return
        CHECK = "appearance_toolbar"
        page.locator("#distribution-dock").wait_for(state="visible", timeout=5000)
        CHECK = "native_navigation_preserved"
        assert page.evaluate(SIDEBAR_SNAPSHOT) == baseline
        assert page.locator(".body-sidebar .sidebar-items").inner_text() == menu
        def tool(name):
            page.locator(".distribution-tools-handle").focus()
            if page.locator('#distribution-tools-panel').evaluate('el=>el.inert'):
                page.locator('.distribution-tools-handle').click()
            return page.locator("#distribution-dock").get_by_role("button", name=name, exact=True)

        CHECK = "native_search_suggestions"
        tool("Search").click()
        page.locator("#navbar-search").fill("Sales Invoice", timeout=5000)
        page.wait_for_function("frappe.app.awesome_bar.options?.length > 0", timeout=10000)
        page.wait_for_function("frappe.app.awesome_bar.awesomplete?.ul?.textContent.replace(/\\s+/g,' ').includes('Sales Invoice')", timeout=10000)
        assert page.evaluate("frappe.app.awesome_bar.is_open()")
        page.locator('#navbar-search').fill('Inventory')
        page.wait_for_function("frappe.app.awesome_bar.awesomplete?.ul?.textContent.includes('Inventory')", timeout=10000)
        page.keyboard.press("Escape")
        page.evaluate("frappe.app.awesome_bar.close()")

        CHECK = "native_sidebar_toggle"
        expanded = page.evaluate("frappe.app.sidebar.sidebar_expanded")
        tool("Sidebar").click()
        page.wait_for_function("value => frappe.app.sidebar.sidebar_expanded !== value", arg=expanded)
        page.screenshot(path=str(out / f'{args.target}-sidebar-collapsed.png'))
        tool("Sidebar").click()
        page.wait_for_function("value => frappe.app.sidebar.sidebar_expanded === value", arg=expanded)

        CHECK = "native_theme_selection"
        try:
            for mode in ("Dark", "Light", "Automatic"):
                tool("Theme").click()
                page.get_by_role("button", name=mode, exact=True).click()
                page.wait_for_function("mode => document.documentElement.dataset.themeMode === mode", arg=mode.lower())
                page.evaluate("frappe.theme_switcher.hide()")
                page.wait_for_function("!document.querySelector('.modal.show, .modal-backdrop')")
                if mode != "Automatic":
                    page.wait_for_function("mode => document.documentElement.dataset.theme === mode", arg=mode.lower())
                    tool("Theme").focus()
                    page.screenshot(path=str(out / f"{args.target}-desk-{mode.lower()}.png"), full_page=True)
        finally:
            page.evaluate("""async mode => {
                document.documentElement.setAttribute('data-theme-mode', mode);
                await frappe.xcall('frappe.core.doctype.user.user.switch_theme', {theme: mode[0].toUpperCase()+mode.slice(1)});
            }""", original_theme or "light")

        CHECK = "company_settings"
        tool("System Administration").click()
        page.get_by_role("heading", name="System Administration", exact=True).wait_for()
        page.locator(".modal.show .distribution-company-links a").first.wait_for()
        page.locator(".modal.show .distribution-company-links a").first.click(timeout=5000)
        page.wait_for_function("window.cur_frm?.doctype === 'Company'")
        assert page.evaluate("cur_frm.meta.image_field === 'company_logo' && cur_frm.fields_dict.company_logo.df.fieldtype === 'Attach Image'")
        page.locator('.form-layout:visible').wait_for()
        page.screenshot(path=str(out / f'{args.target}-company-form.png'))

        # Exercise a real saved image only on the dedicated synthetic restore site.
        if args.target == "test":
            CHECK = "saved_company_logo"
            assert page.evaluate("cur_frm.doc.name") == "Phase 1 Evaluation A"
            logo_state = page.evaluate("({company:cur_frm.doc.name, original:cur_frm.doc.company_logo || ''})")
            uploaded = None
            try:
                uploaded = page.evaluate("""async company => {
                    const bytes = Uint8Array.from(atob('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a9ZkAAAAASUVORK5CYII='), c=>c.charCodeAt(0));
                    const data = new FormData();
                    data.append('file', new Blob([bytes], {type:'image/png'}), 'native-desk-logo-check.png');
                    data.append('doctype', 'Company'); data.append('docname', company);
                    data.append('is_private', '0');
                    const response = await fetch('/api/method/upload_file', {method:'POST', headers:{'X-Frappe-CSRF-Token':frappe.csrf_token}, body:data});
                    if (!response.ok) throw new Error('Logo fixture upload failed');
                    const result = (await response.json()).message;
                    return {name:result.name, url:result.file_url};
                }""", logo_state["company"])
                page.evaluate("""async data => await frappe.xcall('frappe.client.set_value', {
                    doctype:'Company',name:data.company,fieldname:'company_logo',value:data.url
                })""", {"company": logo_state["company"], "url": uploaded["url"]})
                page.evaluate("frappe.set_route('/desk/accounts/accounting')")
                page.wait_for_function("url => {const image=document.querySelector('.distribution-company-mark img');return image && new URL(image.src).pathname===url && image.complete && image.naturalWidth>0}", arg=uploaded["url"])
            finally:
                page.evaluate("""async data => await frappe.xcall('frappe.client.set_value', {
                    doctype:'Company',name:data.company,fieldname:'company_logo',value:data.original
                })""", logo_state)
                if uploaded:
                    page.evaluate("async name => await frappe.xcall('frappe.client.delete',{doctype:'File',name})", uploaded["name"])

        CHECK = "native_module_navigation"
        for module in ("Buying", "Selling", "Stock", "Accounts"):
            CHECK = 'native_module_navigation_' + module
            workspace = "accounting" if module == "Accounts" else module.lower()
            page.evaluate("async route => { await frappe.set_route(route); await frappe.after_ajax(); }", f"/desk/{module.lower()}/{workspace}")
            page.wait_for_function("module => frappe.app.sidebar.current_module === module", arg=module)
            page.locator('.page-container:visible .ce-block:visible').first.wait_for(timeout=30000)
            page.wait_for_function("frappe.workspace.editor.blocks.getBlocksCount() === frappe.workspace.content.length", timeout=30000)
            page.evaluate('frappe.after_ajax()')
            assert page.locator(".body-sidebar .sidebar-items a[href]").count() > 5
            assert page.locator("#distribution-dock").count() == 1
            if module == 'Stock':
                assert 'Inventory' in page.locator('.body-sidebar .sidebar-header').inner_text()
                assert all('stock' not in title.lower() for title in page.locator(
                    '.page-container:visible .onboarding-widget-box .widget-title').all_inner_texts())

        CHECK = "native_dashboard_and_list"
        page.evaluate("frappe.set_route('/desk/accounts/dashboard-view/Accounts')")
        page.locator('.page-container:visible .widget').first.wait_for(timeout=30000)
        page.locator('.distribution-tools-handle').focus()
        page.keyboard.press('Escape')
        page.mouse.move(900, 650)
        page.screenshot(path=str(out / f'{args.target}-accounts-dashboard.png'))
        page.evaluate("frappe.set_route('List', 'Sales Invoice', 'List')")
        page.locator('.frappe-list:visible').wait_for(timeout=30000)
        page.screenshot(path=str(out / f'{args.target}-sales-list.png'))
        page.evaluate("frappe.set_route('List', 'User', 'List')")
        page.locator('.frappe-list:visible').wait_for(timeout=30000)
        page.screenshot(path=str(out / f'{args.target}-administration-list.png'))
        CHECK = 'native_inventory_report'
        page.evaluate("frappe.set_route('query-report', 'Stock Balance')")
        page.wait_for_function("frappe.query_report?.report_name === 'Stock Balance'", timeout=30000)
        page.locator('.page-container:visible .page-head').get_by_text('Inventory Balance', exact=True).wait_for(timeout=30000)
        page.screenshot(path=str(out / f'{args.target}-inventory-report.png'))
        page.evaluate("async () => { await frappe.set_route('/desk/accounts/accounting'); await frappe.after_ajax(); }")
        CHECK = 'return_to_workspace'
        try:
            page.locator('.page-container:visible .ce-block:visible').first.wait_for(timeout=30000)
        except Exception:
            page.screenshot(path=str(out / f'{args.target}-workspace-return.png'))
            print(json.dumps(page.evaluate("""() => ({route:frappe.get_route(), module:frappe.app.sidebar.current_module,
                visiblePages:[...document.querySelectorAll('.page-container')].filter(e=>e.getBoundingClientRect().width).map(e=>({route:e.dataset.pageRoute, text:e.innerText.slice(0,300)}))})""")))
            raise

        CHECK = "workspace_content_bounds"
        assert page.locator('.page-container:visible .onboarding-step-media').evaluate_all("""elements => elements.every(el => {
            const box = el.getBoundingClientRect(), card = el.closest('.widget').getBoundingClientRect();
            return !box.width || (box.left >= card.left && box.right <= card.right + 1);
        })""")

        CHECK = "narrow_layout"
        for width in (390, 768):
            page.set_viewport_size({"width": width, "height": 900})
            tool("Theme").focus()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
            box = page.locator("#distribution-dock").bounding_box()
            assert box["x"] >= 0 and box["x"] + box["width"] <= width + 1
            page.screenshot(path=str(out / f"{args.target}-desk-{width}.png"), full_page=True)

        CHECK = "keyboard_controls"
        page.locator(".distribution-tools-handle").focus()
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.getAttribute('aria-label')") == "Sidebar"
        page.keyboard.press("Escape")
        assert page.locator("#distribution-tools-panel").evaluate("el=>el.inert")

        CHECK = "javascript_errors"
        if errors:
            print(json.dumps({'browser_errors': errors}))
        assert not errors, errors
        print(json.dumps({"toolbar": True, "native_display_names": True, "native_inventory_report": True, "native_sidebar_metadata_unchanged": True,
            "search_suggestions": True, "themes": 3, "sidebar_toggle": True,
            "company_native_image_field": True, "modules_navigated": 4,
            "narrow_widths": [390, 768], "keyboard_controls": True,
            "saved_logo": args.target == "test", "browser_errors": len(errors)}))
        page.screenshot(path=str(out / f"{args.target}-desk-styled.png"), full_page=True)
        browser.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"passed": False, "failed_check": CHECK, "error_type": type(error).__name__, "lines": [f.lineno for f in traceback.extract_tb(error.__traceback__) if f.filename == __file__]}))
        raise SystemExit(1) from None
