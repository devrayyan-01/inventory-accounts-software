"""Verify that a main tab toggles its secondary navigation panel."""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=["demo", "dev"], default="demo")
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    site = "demo.localhost" if args.target == "demo" else "company-a.localhost"
    password = (root / ".local" / "dev" / f"{site}.admin_password").read_text().strip()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True)
        try:
            page = browser.new_page()
            if args.candidate:
                script = (root / "apps/distribution_suite/distribution_suite/public/js/"
                          "distribution_navigation.bundle.js").read_text(encoding="utf-8")
                page.route(
                    "**/distribution_navigation.bundle.*.js",
                    lambda route: route.fulfill(body=script, content_type="application/javascript"),
                )
            page.goto(f"http://{site}:8090/login")
            page.locator("#login_email").fill("Administrator")
            page.locator("#login_password").fill(password)
            page.locator("section.for-login").get_by_role(
                "button", name="Continue", exact=True
            ).click()
            page.wait_for_url("**/desk**", timeout=120000)
            page.wait_for_function("document.body.classList.contains('distribution-simple')")
            sales = page.locator("#desk-dock .dock-items").get_by_role(
                "button", name="Sales", exact=True
            )
            sales.click()
            page.wait_for_function("frappe.app.sidebar.sidebar_expanded")
            header = page.locator(".body-sidebar .sidebar-header")
            links = page.locator(".body-sidebar .body-sidebar-top")
            assert links.is_visible()
            header.locator(".drop-icon").click()
            assert not links.is_visible(), "Sales header should collapse its links"
            assert header.get_attribute("aria-expanded") == "false"
            assert page.evaluate("frappe.app.sidebar.sidebar_expanded")
            header.locator(".drop-icon").click()
            assert links.is_visible(), "Sales header should reopen its links"
            assert header.get_attribute("aria-expanded") == "true"
            assert page.evaluate("frappe.app.sidebar.sidebar_expanded")
            header.evaluate("el => el.setAttribute('aria-expanded', 'false')")
            header.locator(".drop-icon").click()
            assert not links.is_visible(), "Visible links should collapse after header redraw"
            header.locator(".drop-icon").click()
            assert links.is_visible()
            for expanded in (False, True):
                sales.click()
                page.wait_for_function(
                    "value => frappe.app.sidebar.sidebar_expanded === value",
                    arg=expanded,
                )
                assert sales.get_attribute("aria-expanded") == str(expanded).lower()
                assert page.locator(".body-sidebar").is_visible() == expanded
                if expanded:
                    assert page.evaluate("frappe.app.sidebar.current_module") == "Selling"
            page.locator("#desk-dock .dock-items").get_by_role(
                "button", name="Reports", exact=True
            ).click()
            page.wait_for_function("frappe.app.sidebar.current_module === 'Distribution Reports'")
            header = page.locator(".body-sidebar .sidebar-header")
            links = page.locator(".body-sidebar .body-sidebar-top")
            header.locator(".drop-icon").click()
            assert not links.is_visible()
            header.locator(".drop-icon").click()
            assert links.is_visible()
            folder = page.locator(".body-sidebar .section-item").first
            folder.locator(":scope > .standard-sidebar-item > .item-anchor").click()
            assert folder.locator(":scope > .nested-container").is_visible()
        finally:
            browser.close()


if __name__ == "__main__":
    main()
