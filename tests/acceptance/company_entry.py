"""Host-only check: direct company login, no public company selector."""
import json
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True,
        args=["--host-resolver-rules=MAP *.localhost 127.0.0.1"])
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    for path in ("/", "/companies", "/desk", "/login"):
        page.goto("http://localhost:8090" + path)
        page.locator("#login_password").wait_for(state="visible")
        assert page.url == "http://company-a.localhost:8090/login"
        assert page.get_by_role("heading", name="Choose your company").count() == 0
    assert page.request.get("http://localhost:8090/launcher.css").status == 404
    for site in ("company-a.localhost", "company-b.localhost", "demo.localhost"):
        page.goto(f"http://{site}:8090/login")
        page.locator("#login_password").wait_for(state="visible")
        assert page.url == f"http://{site}:8090/login"
    assert not errors, errors
    print(json.dumps({"direct_company_logins": 3, "local_redirects": 4,
        "launcher_removed": True, "browser_errors": errors}))
    browser.close()
