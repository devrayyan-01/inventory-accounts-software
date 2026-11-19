"""Host-only check of the public company selector and separate login destinations."""
import json
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge', headless=True,
                               args=['--host-resolver-rules=MAP *.localhost 127.0.0.1'])
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto('http://localhost:8090/')
    page.get_by_role('heading', name='Choose your company').wait_for(timeout=10000)
    links = page.locator('main a')
    assert links.count() == 2
    targets = [links.nth(i).get_attribute('href') for i in range(2)]
    assert targets == ['http://company-a.localhost:8090/login', 'http://company-b.localhost:8090/login']
    for width in [390, 800, 1440]:
        page.set_viewport_size({'width':width, 'height':900})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=f'.local/company-launcher-{width}.png')
    for target in targets:
        page.goto(target)
        page.locator('#login_password').wait_for(state='visible')
        assert page.url == target
    assert not errors, errors
    print(json.dumps({'company_links':targets, 'responsive_widths':[390,800,1440], 'browser_errors':errors}))
    browser.close()
