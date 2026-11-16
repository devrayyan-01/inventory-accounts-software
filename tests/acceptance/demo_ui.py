"""Read-only checks of the illustrated demo through native Desk screens."""

import json
from pathlib import Path
import traceback

from playwright.sync_api import sync_playwright

CHECK = "start"


def main():
    global CHECK
    root = Path(__file__).resolve().parents[2]
    password = (root / '.local/dev/demo.localhost.admin_password').read_text().strip()
    out = root / '.local/browser'
    out.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge', headless=True,
            args=['--host-resolver-rules=MAP *.localhost 127.0.0.1'])
        page = browser.new_page(viewport={'width': 1440, 'height': 1000})
        errors = []
        page.on('pageerror', lambda error: errors.append(type(error).__name__))
        CHECK = 'login'
        page.goto('http://demo.localhost:8090/login')
        page.locator('#login_email').fill('Administrator')
        page.locator('#login_password').fill(password)
        page.locator('section.for-login').get_by_role('button', name='Continue', exact=True).click()
        page.wait_for_url('**/desk**', timeout=120000)
        page.wait_for_function('window.frappe?.boot && frappe.boot.setup_complete')

        CHECK = 'native_product_images'
        page.evaluate("frappe.set_route('/desk/stock/stock')")
        page.wait_for_function("frappe.app?.sidebar?.current_module === 'Stock'")
        page.evaluate("frappe.set_route('List', 'Item', 'Image')")
        page.wait_for_function("frappe.get_route().includes('Image')")
        page.wait_for_function("[...document.querySelectorAll('.page-container img')].filter(img => img.src.includes('/files/dmd-') && img.complete && img.naturalWidth > 0).length === 5", timeout=30000)
        assert page.evaluate("frappe.get_route().includes('Item')")
        page.screenshot(path=str(out / 'demo-inventory-images.png'))

        CHECK = 'native_dashboard'
        page.evaluate("frappe.set_route('/desk/accounts/dashboard-view/Accounts')")
        page.locator('.page-container:visible .number-widget-box').first.wait_for()
        page.wait_for_function("[...document.querySelectorAll('.page-container .number-widget-box .number')].some(el => /[1-9]/.test(el.textContent))", timeout=30000)
        page.wait_for_function("[...document.querySelectorAll('.page-container .chart-loading-state')].every(el => el.getBoundingClientRect().width === 0)", timeout=30000)
        page.screenshot(path=str(out / 'demo-populated-dashboard.png'))
        CHECK = 'javascript_errors'
        assert not errors, errors
        print(json.dumps({'native_item_image_view': True, 'loaded_product_images': 5,
            'populated_dashboard': True, 'browser_errors': len(errors)}))
        browser.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'passed': False, 'failed_check': CHECK, 'error_type': type(error).__name__,
            'lines': [frame.lineno for frame in traceback.extract_tb(error.__traceback__) if frame.filename == __file__]}))
        raise SystemExit(1) from None
