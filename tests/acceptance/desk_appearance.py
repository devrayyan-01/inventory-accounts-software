"""Exercise live Demo chart gradients and the Sales Register scroll grip."""

from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DEMO = "http://demo.localhost:8090"

GRADIENTS = """() => Array.from(document.querySelectorAll(
    'linearGradient[id^="distribution-chart-"] stop'
)).map(stop => stop.getAttribute('stop-color'))"""

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="msedge", headless=True,
                                         ignore_default_args=["--hide-scrollbars"])
    context = browser.new_context(viewport={"width": 1920, "height": 950})
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(type(error).__name__))
    try:
        password = (ROOT / ".local/dev/demo.localhost.admin_password").read_text().strip()
        assert context.request.post(f"{DEMO}/api/method/login", form={"usr": "Administrator", "pwd": password}).ok
        assert page.goto(f"{DEMO}/desk/distribution-dashboard/dashboard-view/Accounts").ok
        page.wait_for_function(f"({GRADIENTS})().length > 0", timeout=60000)
        preview = page.evaluate(GRADIENTS)
        page.locator(".distribution-tools-handle").hover()
        page.locator(".distribution-tool[aria-label=Colours]").click()
        theme = page.get_by_role("button", name="Match theme", exact=True)
        random = page.get_by_role("button", name="Random colours", exact=True)
        expect(theme).to_have_attribute("aria-pressed", "true")
        page.locator('button.distribution-colour-choice[data-colour="teal"]').click()
        assert page.evaluate(GRADIENTS) != preview
        theme_preview = page.evaluate(GRADIENTS)
        random.click()
        expect(random).to_have_attribute("aria-pressed", "true")
        assert page.evaluate(GRADIENTS) != theme_preview
        random_preview = page.evaluate(GRADIENTS)
        page.locator('button.distribution-colour-choice[data-colour="amber"]').click()
        assert page.evaluate(GRADIENTS) == random_preview
        theme.click()
        expect(theme).to_have_attribute("aria-pressed", "true")
        assert page.evaluate(GRADIENTS) != random_preview
        page.keyboard.press("Escape")

        print("Demo charts update gradients in both colour modes and keep random colours per chart.", flush=True)

        assert page.locator('link[href*="scroll_grips.css"]').count() == 1
        assert page.evaluate("""() => getComputedStyle(document.documentElement).getPropertyValue('--scroll-grip-colour').trim()
            === getComputedStyle(document.body).getPropertyValue('--distribution-accent-ink').trim()""")
        page.evaluate("""() => {
            const scrolling = [...document.querySelectorAll('body *')].filter(el => {
                const overflow = getComputedStyle(el).overflowY;
                return /auto|scroll/.test(overflow) && el.clientHeight > 250
                    && el.clientWidth > 400 && el.scrollHeight - el.clientHeight > 100;
            }).sort((a, b) => b.clientWidth - a.clientWidth);
            (scrolling[0] || document.scrollingElement).dataset.scrollGripCheck = 'true';
        }""")
        vertical = page.locator('[data-scroll-grip-check="true"]')
        vertical.hover()
        assert vertical.evaluate("el => getComputedStyle(el, '::-webkit-scrollbar-thumb').backgroundSize") == "4px 32px"
        assert vertical.evaluate("el => getComputedStyle(el).scrollbarColor") == "auto"
        assert vertical.evaluate("(el) => { el.scrollTo({top:200, behavior:'instant'}); return el.scrollTop; }") > 0
        print("Dashboard vertical scrollbar uses the same short grip and current theme accent.", flush=True)

        page.evaluate("frappe.set_route('query-report', 'Sales Register')")
        page.evaluate("frappe.after_ajax()")
        report = page.locator(".dt-scrollable:visible").first
        expect(report).to_be_visible(timeout=30000)
        page.wait_for_function("""() => Array.from(document.querySelectorAll('.dt-scrollable')).some(el =>
            el.offsetWidth > 0 && el.scrollWidth > el.clientWidth + 20)""")
        report.hover()
        styles = report.evaluate("""el => ({
            native: getComputedStyle(el).scrollbarColor,
            track: getComputedStyle(el, '::-webkit-scrollbar').height,
            buttons: getComputedStyle(el, '::-webkit-scrollbar-button').display,
            grip: getComputedStyle(el, '::-webkit-scrollbar-thumb').backgroundImage
        })""")
        assert styles["native"] == "auto", styles
        assert styles["track"] == "6px" and styles["buttons"] == "none" and "linear-gradient" in styles["grip"], styles
        page.wait_for_function("""() => Array.from(document.querySelectorAll('.dt-scrollable')).some(el => {
            if (!el.offsetWidth || el.scrollWidth <= el.clientWidth + 20) return false;
            el.scrollTo({left:260, behavior:'instant'});
            return el.scrollLeft > 0;
        })""")

        assert not errors, errors
        print("Sales Register uses the short hover grip and still scrolls horizontally.")
    finally:
        browser.close()
