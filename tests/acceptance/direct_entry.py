"""Host browser regression: enter Desk without loading the app launcher."""
import argparse
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", choices=["demo.localhost", "company-a.localhost", "company-b.localhost"],
                        default="demo.localhost")
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    password = (ROOT / f".local/dev/{args.site}.admin_password").read_text().strip()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True,
                                   args=["--host-resolver-rules=MAP *.localhost 127.0.0.1"])
        page = browser.new_page(viewport={"width":1440,"height":1000})
        errors, launchers = [], []
        page.on("pageerror", lambda e: errors.append((str(e) + " " + (e.stack or "")).replace(password, "[redacted]")[:700]))
        def request_seen(request):
            if "frappe.desk.desk_page.getpage" not in request.url:
                return
            params = parse_qs(urlparse(request.url).query)
            params.update(parse_qs(request.post_data or ""))
            if params.get("name") == ["desktop"]:
                launchers.append("desktop")
        page.on("request", request_seen)
        if args.candidate:
            source = (ROOT / "apps/distribution_suite/distribution_suite/public/js/direct_entry.bundle.js").read_text()
            def candidate(route):
                response = route.fetch()
                route.fulfill(response=response, body=source + "\n" + response.text())
            page.route("**/distribution_navigation.bundle.*.js", candidate)
        try:
            page.goto(f"http://{args.site}:8090/login")
            page.locator("#login_email").fill("Administrator")
            page.locator("#login_password").fill(password)
            page.locator("section.for-login").get_by_role("button",name="Continue",exact=True).click()
            page.wait_for_url("**/desk**",timeout=30000)
            if args.site == "company-b.localhost":
                page.wait_for_function("window.frappe?.boot && !frappe.boot.setup_complete",timeout=30000)
                assert not errors
                print(json.dumps({"site":args.site,"native_setup_preserved":True}))
                return
            for path in (None, "/desk", "/desk/desktop", "/desk/distribution-dashboard/dashboard-view/Accounts"):
                if path:
                    page.goto(f"http://{args.site}:8090{path}",wait_until="domcontentloaded")
                page.locator("#page-dashboard-view").wait_for(state="visible",timeout=30000)
                page.wait_for_timeout(1500)
                assert page.locator("#page-dashboard-view").is_visible(), "Dashboard replaced after navigation"
                assert not page.locator("#page-desktop").is_visible(), "Launcher remains visible"
            page.goto(f"http://{args.site}:8090/desk/stock/item",wait_until="domcontentloaded")
            page.wait_for_function("frappe.get_route?.()?.[0] === 'List' && frappe.get_route()?.[1] === 'Item'",timeout=30000)
            assert not launchers, "Launcher request started"
            assert not errors, "Browser errors"
            print(json.dumps({"site":args.site,"login_root_launcher_dashboard_inventory":True,
                              "launcher_requests":len(launchers),"browser_errors":errors}))
        except Exception as error:
            print(json.dumps({"site":args.site,"error_type":type(error).__name__,
                              "message":str(error).replace(password,"[redacted]")[:600],
                              "launcher_requests":len(launchers),"browser_errors":errors}))
            raise SystemExit(1) from None
        finally:
            browser.close()


if __name__ == "__main__":
    main()
