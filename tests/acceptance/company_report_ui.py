"""Read-only company settings and report smoke on the existing local sites."""

import json
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
SITES = ("demo.localhost", "company-a.localhost", "company-b.localhost")
REPORTS = ("General Ledger", "Trial Balance", "Accounts Payable", "Accounts Receivable")
results = {}


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="msedge", headless=True)
    try:
        for site in SITES:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            errors = []
            page.on("pageerror", lambda error: errors.append(type(error).__name__))
            origin = f"http://{site}:8090"
            try:
                page.goto(origin + "/login", wait_until="domcontentloaded")
                page.locator("#login_email").fill("Administrator")
                page.locator("#login_password").fill(
                    (ROOT / ".local/dev" / f"{site}.admin_password").read_text().strip()
                )
                page.locator("section.for-login").get_by_role("button", name="Continue", exact=True).click()
                page.wait_for_url("**/desk**", timeout=120000)
                page.wait_for_function("frappe.boot?.distribution_current_company && frappe.boot?.module_sidebars")
                company = page.evaluate("frappe.boot.distribution_current_company")
                settings = page.evaluate("""() => frappe.boot.module_sidebars['System Administration']
                    ?.items.find(item => item.link_to === 'Company')""")
                assert settings and settings["url"] == "/desk/company/" + quote(company, safe="")
                page.goto(origin + settings["url"], wait_until="domcontentloaded")
                page.wait_for_function("frappe.get_route()?.length >= 3")
                route = page.evaluate("frappe.get_route()")
                assert route[-2:] == ["Company", company], (site, route)

                report_results = {}
                for name in REPORTS:
                    page.evaluate("name => frappe.set_route('query-report', name)", name)
                    page.wait_for_function("name => frappe.query_report?.report_name === name && frappe.query_report?.distribution_filter_report === name", arg=name, timeout=45000)
                    state = page.evaluate("""() => ({
                        fields: frappe.query_report.report_settings.filters
                            .filter(df => ['company','companies','from_company','to_company','accumulated_in_group_company'].includes(df.fieldname))
                            .map(df => ({name:df.fieldname, hidden:Boolean(df.hidden), readonly:Boolean(df.read_only)})),
                        filters: frappe.query_report.get_filter_values(false)
                    })""")
                    assert all(field["hidden"] and field["readonly"] for field in state["fields"]), (site, name, state)
                    assert state["filters"].get("company") == company, (site, name, state)
                    assert not state["filters"].get("accumulated_in_group_company"), (site, name, state)

                    payload = page.evaluate("""async ({name, filters}) => {
                        const url = '/api/method/frappe.desk.query_report.run?report_name=' +
                            encodeURIComponent(name) + '&filters=' + encodeURIComponent(JSON.stringify(filters));
                        const response = await fetch(url, {credentials:'same-origin'});
                        return {status:response.status, body:await response.json()};
                    }""", {"name": name, "filters": state["filters"]})
                    assert payload["status"] == 200, (site, name, payload["status"])
                    data = payload["body"]["message"]
                    assert isinstance(data.get("columns"), list) and isinstance(data.get("result"), list), (site, name)
                    report_results[name] = len(data["result"])

                if site == "demo.localhost":
                    assert all(report_results[name] > 0 for name in ("General Ledger", "Trial Balance", "Accounts Payable"))

                for base, summary in (("Accounts Payable", "Accounts Payable Summary"),
                                      ("Accounts Receivable", "Accounts Receivable Summary")):
                    page.evaluate("name => frappe.set_route('query-report', name)", base)
                    page.wait_for_function("name => frappe.query_report?.distribution_filter_report === name", arg=base)
                    page.get_by_role("button", name=summary, exact=True).click()
                    page.wait_for_function("name => frappe.query_report?.distribution_filter_report === name", arg=summary)
                    summary_state = page.evaluate("""() => ({
                        company: frappe.query_report.report_settings.filters.find(df => df.fieldname === 'company'),
                        filters: frappe.query_report.get_filter_values(false)
                    })""")
                    filters = summary_state["filters"]
                    assert summary_state["company"]["hidden"] and summary_state["company"]["read_only"], (site, summary)
                    assert filters.get("company") == company, (site, summary, filters)
                    payload = page.evaluate("""async ({name, filters}) => {
                        const url = '/api/method/frappe.desk.query_report.run?report_name=' +
                            encodeURIComponent(name) + '&filters=' + encodeURIComponent(JSON.stringify(filters));
                        const response = await fetch(url, {credentials:'same-origin'});
                        return {status:response.status, body:await response.json()};
                    }""", {"name": summary, "filters": filters})
                    assert payload["status"] == 200, (site, summary, payload["status"])
                    assert isinstance(payload["body"]["message"].get("result"), list)
                    report_results[summary] = len(payload["body"]["message"]["result"])

                foreign = "company 1" if site == "demo.localhost" else "FOREIGN COMPANY"
                denied = page.evaluate("""async ({foreign}) => {
                    const url = '/api/method/frappe.desk.query_report.run?report_name=General%20Ledger&filters=' +
                        encodeURIComponent(JSON.stringify({company:foreign}));
                    const response = await fetch(url, {credentials:'same-origin'});
                    return response.status;
                }""", {"foreign": foreign})
                assert denied != 200, (site, "foreign company report granted")
                assert not errors, (site, errors)
                results[site] = {"company": company, "settings_direct": True,
                                 "reports": report_results, "foreign_denied": True, "browser_errors": 0}
            finally:
                page.close()
    finally:
        browser.close()

print(json.dumps({"passed": True, "sites": results}))
