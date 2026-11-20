"""Read-only Budget Variance dashboard chart and report boundary probe."""

import json
from pathlib import Path
from urllib.parse import parse_qs
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
SITE = "demo.localhost"
ORIGIN = "http://demo.localhost:8090"

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    report_responses = []
    def capture_report(response):
        if "frappe.desk.query_report.run" not in response.url:
            return
        params = parse_qs(response.request.post_data or response.url.split("?", 1)[-1])
        if params.get("report_name") == ["Budget Variance Report"]:
            report_responses.append(response.status)

    page.on("response", capture_report)
    try:
        page.goto(ORIGIN + "/login", wait_until="domcontentloaded")
        page.locator("#login_email").fill("Administrator")
        page.locator("#login_password").fill(
            (ROOT / ".local/dev" / f"{SITE}.admin_password").read_text().strip()
        )
        page.locator("section.for-login").get_by_role("button", name="Continue", exact=True).click()
        page.wait_for_url("**/desk**", timeout=120000)
        page.goto(ORIGIN + "/desk/distribution-dashboard/dashboard-view/Accounts")
        page.wait_for_function("frappe.dashboard?.chart_group?.widgets_list?.some(w => w.chart_name === 'Budget Variance')", timeout=45000)
        page.wait_for_timeout(3000)
        widget = page.evaluate("""() => {
            const w = frappe.dashboard.chart_group.widgets_list.find(w => w.chart_name === 'Budget Variance');
            return {report:w.chart_doc?.report_name, error:w.error_state?.text()?.trim() || '',
                    empty:w.empty?.text()?.trim() || ''};
        }""")
        print(json.dumps({"chart": widget, "report_statuses": report_responses}))
        assert report_responses and all(status == 200 for status in report_responses), report_responses
        assert not widget["error"], widget
    finally:
        browser.close()
