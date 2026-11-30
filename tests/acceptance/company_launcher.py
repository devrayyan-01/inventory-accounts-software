"""Check the local launcher and theme controls in the host's Edge browser."""
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
URL = "http://localhost:8090/"
LOGO_ROUTE = "/api/method/distribution_suite.company_branding.company_logo"


def check_directory(page):
    expect(page.locator('link[href="/scroll-grips.css"]')).to_have_count(1)
    heading = page.get_by_role("heading", name="Choose your company")
    expect(heading).to_be_visible()
    brand = page.locator(".product-brand").bounding_box()
    title = heading.bounding_box()
    assert brand and title and abs(brand["x"] - title["x"]) <= 1
    for name, host in (("Savtech", "company-a.localhost"), ("Company B", "company-b.localhost")):
        card = page.get_by_role("link", name=name)
        expect(card).to_be_visible()
        expect(card).to_have_attribute("href", f"http://{host}:8090/login")
        logo = page.request.get(f"http://{host}:8090{LOGO_ROUTE}", max_redirects=0)
        if logo.status == 302:
            expect(card.locator(".company-mark img")).to_be_visible()
        else:
            assert logo.status == 204
            expect(card.locator(".company-mark img")).to_have_count(0)
    expect(page.get_by_role("link", name="New Company")).to_have_attribute("href", "http://127.0.0.1:8092/")
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")


def check_loading_markup(page, host):
    response = page.request.get(f"http://{host}:8090/login")
    assert "/assets/distribution_suite/css/scroll_grips.css" in response.text()
    _, start, markup = response.text().partition('class="centered splash"')
    assert start, f"Missing loading screen in {host} login"
    splash = markup.split("</div>", 1)[0]
    assert "Loading workspace" in splash and "erpnext-logo" not in splash
    logo = page.request.get(f"http://{host}:8090{LOGO_ROUTE}", max_redirects=0)
    if logo.status == 302:
        assert urlsplit(logo.headers["location"]).path in splash
    else:
        assert logo.status == 204 and "<img" not in splash


def check_desktop(context):
    page = context.new_page()
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    assert page.goto(URL).status == 200
    check_directory(page)
    assert page.evaluate(
        "async () => { await document.fonts.ready; "
        "return [...document.fonts].some(font => font.family === 'Inter' && font.status === 'loaded'); }"
    )
    handle = page.get_by_role("button", name="Appearance", exact=True)
    handle.hover()
    theme = page.get_by_role("button", name="Theme", exact=True)
    theme.hover()
    expect(theme).to_be_visible()
    theme.click()
    page.locator('[data-mode="dark"]').click()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")

    colours = page.get_by_role("button", name="Colours", exact=True)
    colours.click()
    for preset in ("savtech", "orange", "pink", "violet", "blue", "teal", "amber", "slate"):
        expect(page.locator(f'button[data-colour="{preset}"]')).to_be_visible()
    savtech = page.locator('button[data-colour="savtech"]')
    savtech.click()
    navy_background = page.locator("body").evaluate("(body) => getComputedStyle(body).backgroundColor")
    page.locator('button[data-colour="orange"]').click()
    orange_background = page.locator("body").evaluate("(body) => getComputedStyle(body).backgroundColor")
    assert navy_background != orange_background
    custom = page.get_by_label("Custom colour", exact=True)
    custom.fill("#008977")
    expect(custom).to_have_value("#008977")
    colour_map = page.locator("#colour-map")
    expect(colour_map).to_be_visible()
    hue = page.locator("#colour-hue")
    expect(hue).to_be_visible()
    assert page.locator("html").evaluate("(el) => getComputedStyle(el).getPropertyValue('--accent').trim()") == "#008977"
    colour_map.click(position={"x": 53, "y": 39})
    assert custom.input_value() != "#008977"
    custom.fill("#616161")
    hue.press("ArrowRight")
    assert hue.input_value() != "0"
    custom.fill("#008977")
    page.keyboard.press("Escape")
    expect(custom).not_to_be_visible()
    page.keyboard.press("Escape")
    expect(handle).to_have_attribute("aria-expanded", "false")
    expect(handle).to_be_focused()

    page.reload()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    handle.click()
    colours.click()
    expect(custom).to_have_value("#008977")
    theme.click()
    page.locator('[data-mode="light"]').click()
    expect(page.locator("html")).to_have_attribute("data-theme", "light")
    if theme.get_attribute("aria-expanded") == "false":
        theme.click()
    page.locator('[data-mode="automatic"]').click()
    page.emulate_media(color_scheme="light")
    expect(page.locator("html")).to_have_attribute("data-theme", "light")
    page.emulate_media(color_scheme="dark")
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.mouse.click(8, 760)
    expect(handle).to_have_attribute("aria-expanded", "false")
    page.get_by_role("link", name="Savtech").click()
    page.wait_for_url("http://company-a.localhost:8090/login")
    expect(page.locator("#login_email")).to_be_visible()
    page.go_back()
    page.get_by_role("link", name="Company B").click()
    page.wait_for_url("http://company-b.localhost:8090/login")
    expect(page.locator("#login_email")).to_be_visible()
    for host in ("company-a.localhost", "company-b.localhost"):
        check_loading_markup(page, host)
    assert not errors, errors


def check_touch(context):
    page = context.new_page()
    page.goto(URL)
    check_directory(page)
    handle = page.get_by_role("button", name="Appearance", exact=True)
    handle.tap()
    colours = page.get_by_role("button", name="Colours", exact=True)
    colours.tap()
    custom = page.get_by_label("Custom colour", exact=True)
    expect(custom).to_be_visible()
    box = custom.bounding_box()
    assert box and box["x"] >= 0 and box["x"] + box["width"] <= 390
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.touchscreen.tap(8, 820)
    expect(handle).to_have_attribute("aria-expanded", "false")
    page.set_viewport_size({"width": 390, "height": 360})
    handle.tap()
    colours.tap()
    menu = page.locator("#colours-menu").bounding_box()
    assert menu and menu["y"] + menu["height"] <= 360
    page.locator("#colour-hue").scroll_into_view_if_needed()
    expect(page.locator("#colour-hue")).to_be_in_viewport()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True,
                                             args=["--host-resolver-rules=MAP *.localhost 127.0.0.1"])
        try:
            check_desktop(browser.new_context(viewport={"width": 1440, "height": 980}))
            check_touch(browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True,
                                            is_mobile=True))
        finally:
            browser.close()
    print("Launcher appearance, preferences, pointer, touch and separate login links passed.")
