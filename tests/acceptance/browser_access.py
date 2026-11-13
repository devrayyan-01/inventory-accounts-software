"""Exercise the evaluation login and renamed Desk in installed Microsoft Edge."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

CHECK = "start"


def main():
    global CHECK
    root = Path(__file__).resolve().parents[2]
    password = (root / ".local/dev/company-a.localhost.admin_password").read_text().strip()
    output = root / ".local/browser"
    output.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            channel="msedge", headless=True,
            args=["--host-resolver-rules=MAP *.localhost 127.0.0.1"],
        )
        context = browser.new_context(viewport={"width": 1440, "height": 1000})
        page = context.new_page()
        CHECK = "login_page"
        page.goto("http://company-a.localhost:8090/login", wait_until="domcontentloaded")
        CHECK = "login_fields"
        page.locator("#login_email").fill("Administrator")
        page.locator("#login_password").fill(password)
        CHECK = "submit_login"
        page.locator("section.for-login").get_by_role("button", name="Continue", exact=True).click()
        CHECK = "desk_navigation"
        page.wait_for_url("**/desk**", timeout=120000)
        CHECK = "desk_boot"
        page.wait_for_function("window.frappe?.boot?.app_data?.length > 0", timeout=120000)
        labels = page.evaluate("Object.fromEntries(frappe.boot.app_data.map(app => [app.app_name, app.app_title]))")
        if labels.get("erpnext") != "ERP" or labels.get("frappe") != "System Administration":
            raise RuntimeError("Desk display names differ from approved names")
        user = page.evaluate("frappe.session.user")
        if user != "Administrator":
            raise RuntimeError("Browser did not authenticate")
        page.screenshot(path=str(output / "company-a-desk.png"), full_page=True)
        print(json.dumps({"authenticated": True, "site": "company-a.localhost", "labels": labels}))
        context.close()
        browser.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Playwright's call logs can include filled passwords; never print them.
        print(json.dumps({"authenticated": False, "failed_check": CHECK, "error_type": type(error).__name__}))
        raise SystemExit(1) from None
