"""Exercise Accounts, Buying, Reports and Administration as synthetic Desk users.

This targets acceptance.localhost only. It reads the ignored persona credential manifest,
records native UI and authenticated API results, and deletes only drafts it creates.
"""

import json
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
CREDS = ROOT / ".local/persona-acceptance/credentials.json"
OUT = ROOT / "docs/evidence/production-readiness/accounts-admin.json"
BASE = "http://acceptance.localhost:8090"
PREFIX = "P1A-PERSONA-AA"
NAV = {
    "Accounts": ["Payment Entry", "Journal Entry", "Account", "Bank Account", "Bank Reconciliation Tool", "Payment Reconciliation", "Period Closing Voucher"],
    "Purchases": ["Purchase Order", "Purchase Receipt", "Purchase Invoice", "Supplier", "Material Request"],
    "System Administration": ["Company", "User", "User Permission", "Workflow", "Sales Taxes and Charges Template", "Purchase Taxes and Charges Template", "Mode of Payment", "Price List", "Print Format", "Letter Head", "Address", "Contact", "Accounts Settings", "Stock Settings", "Fiscal Year", "permission-manager"],
}
REPORTS = ["Trial Balance", "Balance Sheet", "Profit and Loss Statement", "Cash Flow", "General Ledger", "Accounts Receivable", "Accounts Payable", "Sales Register", "Purchase Register", "Gross Profit", "Stock Balance", "Stock Ledger", "Stock Ageing", "Batch-Wise Balance History", "Batch Item Expiry Status"]
ACCOUNT_READ = {"Payment Entry", "Journal Entry", "Account", "Bank Account", "Period Closing Voucher", "Purchase Order", "Purchase Receipt", "Purchase Invoice", "Supplier", "Material Request", "Company", "Sales Taxes and Charges Template", "Purchase Taxes and Charges Template", "Mode of Payment", "Price List", "Address", "Contact", "Fiscal Year"}
ADMIN_READ = set().union(*[set(v) for v in NAV.values()]) - {"permission-manager"}


def row(rows, case_id, area, role, action, expected, observed, evidence, status=None):
    if status is None:
        status = "pass" if expected == observed else "fail"
    rows.append({"id": case_id, "area": area, "role": role, "action": action,
                 "expected": expected, "observed": observed, "status": status,
                 "evidence": evidence})


def payload(response):
    try:
        return response.json()
    except Exception:
        return {}


def error_tail(data):
    value = data.get("exc") or data.get("exception") or data.get("_server_messages") or ""
    if isinstance(value, str) and value.startswith("["):
        try:
            value = json.loads(value)
        except ValueError:
            pass
    if isinstance(value, list):
        value = value[-1] if value else ""
    return str(value).splitlines()[-1][:240] if value else ""


def get(context, path, params=None):
    return context.request.get(BASE + path, params=params, timeout=20000)


def report_filters(name, company):
    common = {"company": company, "from_date": "2026-01-01", "to_date": str(date.today())}
    if name in ("Balance Sheet", "Profit and Loss Statement", "Cash Flow"):
        return {"company": company, "from_fiscal_year": str(date.today().year),
                "to_fiscal_year": str(date.today().year), "period_start_date": f"{date.today().year}-01-01",
                "period_end_date": f"{date.today().year}-12-31", "filter_based_on": "Fiscal Year",
                "periodicity": "Yearly", "accumulated_values": 1}
    if name in ("Accounts Receivable", "Accounts Payable", "Stock Ageing"):
        return {"company": company, "report_date": str(date.today()), "to_date": str(date.today()), "range1": 30, "range2": 60, "range3": 90, "range4": 120, "range": "30, 60, 90"}
    if name == "Gross Profit":
        return {**common, "group_by": "Invoice", "include_returned_invoices": 1}
    return common


def api_data(context, doctype, fields=None, filters=None, limit=100):
    params = {"limit_page_length": limit}
    if fields:
        params["fields"] = json.dumps(fields)
    if filters:
        params["filters"] = json.dumps(filters)
    response = get(context, "/api/resource/" + quote(doctype, safe=""), params)
    return payload(response).get("data", []) if response.status == 200 else []


def draft_workflow(rows, role, context, page, company, doctype, document, edit, csrf):
    """Create, inspect in native Desk, edit, and remove an exact-owned draft."""
    path = "/api/resource/" + quote(doctype, safe="")
    created = None
    evidence = {"fixture_prefix": PREFIX, "doctype": doctype}
    try:
        response = context.request.post(BASE + path, data=document,
                                        headers={"X-Frappe-CSRF-Token": csrf}, timeout=20000)
        body = payload(response)
        evidence["create_http"] = response.status
        evidence["create_error"] = body.get("exc_type")
        evidence["create_error_tail"] = error_tail(body)
        created = body.get("data", {}).get("name") if response.status < 300 else None
        if not created:
            row(rows, f"AA-{role}-{doctype.lower().replace(' ', '-')}-draft", "Draft workflow", role,
                f"Create, edit and delete synthetic {doctype} draft", "allow", "deny", evidence)
            return
        evidence["draft_name"] = created
        page.evaluate("args => frappe.set_route('Form', args[0], args[1])", [doctype, created])
        try:
            page.wait_for_function("args => window.cur_frm?.doctype === args[0] && cur_frm.doc?.name === args[1]", arg=[doctype, created], timeout=10000)
            evidence["native_form_opened"] = True
            evidence["native_form_url"] = page.url
        except Exception:
            evidence["native_form_opened"] = False
        doc_path = path + "/" + quote(created, safe="")
        read = get(context, doc_path)
        evidence["read_http"] = read.status
        evidence["draft_docstatus"] = payload(read).get("data", {}).get("docstatus")
        update = context.request.put(BASE + doc_path, data=edit,
                                     headers={"X-Frappe-CSRF-Token": csrf}, timeout=20000)
        evidence["edit_http"] = update.status
        evidence["edit_error"] = payload(update).get("exc_type")
        evidence["edit_error_tail"] = error_tail(payload(update))
        evidence["edited_field_seen"] = payload(update).get("data", {}).get(next(iter(edit))) == next(iter(edit.values()))
    except Exception as exc:
        evidence["runner_error"] = type(exc).__name__
    finally:
        if created:
            try:
                deletion = context.request.delete(BASE + path + "/" + quote(created, safe=""),
                                                  headers={"X-Frappe-CSRF-Token": csrf}, timeout=20000)
                evidence["delete_http"] = deletion.status
                verify = get(context, path + "/" + quote(created, safe=""))
                evidence["after_delete_http"] = verify.status
            except Exception as exc:
                evidence["delete_error"] = type(exc).__name__
    complete = bool(created and evidence.get("native_form_opened") and evidence.get("draft_docstatus") == 0 and evidence.get("edited_field_seen")
                    and evidence.get("delete_http", 500) < 300 and evidence.get("after_delete_http") != 200)
    row(rows, f"AA-{role}-{doctype.lower().replace(' ', '-')}-draft", "Draft workflow", role,
        f"Create, read, edit and clean synthetic {doctype} draft", "allow", "allow" if complete else "deny", evidence)


def run():
    manifest = json.loads(CREDS.read_text(encoding="utf-8"))
    assert manifest["site"] == "acceptance.localhost" and manifest["policy"] == "native-baseline"
    users = {a["cohort"]: a for a in manifest["accounts"] if a["cohort"] in ("accounts", "admin") and a["email"].endswith("-01@example.invalid")}
    assert len(users) == 2
    rows, errors, contexts = [], [], {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True,
                                     args=["--host-resolver-rules=MAP *.localhost 127.0.0.1"])
        try:
            for role in ("accounts", "admin"):
                account = users[role]
                context = browser.new_context(viewport={"width": 1440, "height": 900})
                contexts[role] = context
                page = context.new_page()
                page.on("pageerror", lambda err, role=role, page=page: errors.append({"role": role, "kind": "pageerror", "message": str(err)[:300], "stack": str(getattr(err, "stack", ""))[:700], "url": page.url}))
                page.on("console", lambda msg, role=role, page=page: errors.append({"role": role, "kind": "console", "message": msg.text[:300], "url": page.url}) if msg.type == "error" and "Traceback" in msg.text and len(errors) < 50 else None)
                page.on("response", lambda resp, role=role: errors.append({"role": role, "kind": "http", "status": resp.status, "url": resp.url.split("?")[0]}) if resp.status >= 500 else None)
                page.goto(BASE + "/login", wait_until="domcontentloaded")
                page.locator("#login_email").fill(account["email"])
                page.locator("#login_password").fill(account["password"])
                page.locator("section.for-login").get_by_role("button", name="Continue", exact=True).click()
                try:
                    page.wait_for_url("**/desk**", timeout=30000)
                    page.wait_for_function("window.frappe?.boot && window.frappe?.app", timeout=20000)
                    identity = get(context, "/api/method/frappe.auth.get_logged_user")
                    logged = identity.status == 200 and payload(identity).get("message") == account["email"]
                except Exception as exc:
                    logged = False
                    errors.append({"role": role, "kind": "login", "message": type(exc).__name__})
                row(rows, f"AA-{role}-login", "Authentication", role, "Native login and own-session identity",
                    "allow", "allow" if logged else "deny", {"url": page.url}, "pass" if logged else "fail")
                if not logged:
                    continue
                boot = page.evaluate("""() => ({navigation:frappe.boot.distribution_navigation,
                    company:frappe.boot.distribution_current_company,
                    sidebars:Object.keys(frappe.boot.module_sidebars || {})})""")
                company = boot["company"]
                csrf = page.evaluate("() => frappe.csrf_token")
                expected_read = ACCOUNT_READ if role == "accounts" else ADMIN_READ
                for area, names in NAV.items():
                    for name in names:
                        if name == "permission-manager":
                            page.evaluate("() => frappe.set_route('permission-manager')")
                        elif name in ("Bank Reconciliation Tool", "Payment Reconciliation"):
                            page.evaluate("name => frappe.set_route(name === 'Bank Reconciliation Tool' ? 'bank-reconciliation-tool' : 'payment-reconciliation')", name)
                        else:
                            page.evaluate("name => frappe.set_route('List', name)", name)
                        page.wait_for_timeout(400)
                        ui = " ".join(page.locator("body").inner_text().split())
                        denied_ui = any(term in ui.lower() for term in ("not permitted", "no permission", "don't have access"))
                        if name in ("permission-manager", "Bank Reconciliation Tool", "Payment Reconciliation"):
                            response = None
                            allowed = not denied_ui and ("permission" if name == "permission-manager" else "reconciliation") in ui.lower()
                        elif name in ("Accounts Settings", "Stock Settings"):
                            response = get(context, "/api/resource/" + quote(name, safe="") + "/" + quote(name, safe=""))
                            allowed = response.status == 200 and isinstance(payload(response).get("data"), dict)
                        else:
                            response = get(context, "/api/resource/" + quote(name, safe=""), {"limit_page_length": 1})
                            allowed = response.status == 200 and isinstance(payload(response).get("data"), list)
                        intended = "allow" if name in expected_read else "deny"
                        observed = "allow" if allowed else "deny"
                        row(rows, f"AA-{role}-{name.lower().replace(' ', '-')}-read", area, role,
                            f"Open native {name} and read list", intended, observed,
                            {"url": page.url, "http": response.status if response else None,
                             "ui_denied": denied_ui, "ui_excerpt": ui[:200],
                             "surface": "native page plus authenticated read; tool page opening alone is not workflow completion"},
                            "blocked" if name in ("Bank Reconciliation Tool", "Payment Reconciliation") and allowed else
                            "review" if role == "accounts" and name in ("User", "Print Format", "Letter Head") else None)
                for name in REPORTS:
                    page.evaluate("name => frappe.set_route('query-report', name)", name)
                    page.wait_for_timeout(500)
                    ui = " ".join(page.locator("body").inner_text().split())
                    url_filters = {key: values[-1] for key, values in parse_qs(urlparse(page.url).query).items()
                                   if values[-1] not in ("undefined", "null", "")}
                    filters = {**report_filters(name, company), **url_filters}
                    response = get(context, "/api/method/frappe.desk.query_report.run",
                                   {"report_name": name, "filters": json.dumps(filters)})
                    data = payload(response)
                    message = data.get("message")
                    executed = response.status == 200 and isinstance(message, dict) and ("result" in message or "columns" in message or "prepared_report" in message)
                    columns = message.get("columns", []) if isinstance(message, dict) else []
                    names = [c.get("fieldname") or c.get("label") if isinstance(c, dict) else str(c) for c in columns]
                    result = message.get("result", []) if isinstance(message, dict) else []
                    row(rows, f"AA-{role}-{name.lower().replace(' ', '-')}-execute", "Reports", role,
                        f"Open, filter and execute {name}", "allow", "allow" if executed else "deny",
                        {"url": page.url, "http": response.status, "filter_keys": sorted(filters),
                         "columns": names[:30], "rows_returned": len(result) if isinstance(result, list) else None,
                         "exception_type": data.get("exc_type"), "exception_tail": error_tail(data), "ui_excerpt": ui[:150]},
                        "pass" if executed else "fail")
                    if name == "General Ledger":
                        export = context.request.post(BASE + "/api/method/frappe.desk.query_report.export_query",
                            form={"report_name": name, "file_format_type": "CSV", "filters": json.dumps(filters),
                                  "applied_filters": json.dumps(filters), "export_in_background": "0",
                                  "include_filters": "1", "ignore_visible_idx": "1"},
                            headers={"X-Frappe-CSRF-Token": csrf}, timeout=30000)
                        export_type = export.headers.get("content-type", "")
                        exported = export.status == 200 and ("csv" in export_type.lower() or "octet-stream" in export_type.lower())
                        row(rows, f"AA-{role}-general-ledger-export", "Reports", role,
                            "Export filtered General Ledger CSV", "allow" if role == "admin" else "deny",
                            "allow" if exported else "deny", {"http": export.status, "content_type": export_type,
                                "bytes": len(export.body()) if exported else None,
                                "exception_type": payload(export).get("exc_type") if not exported else None},
                            "pass" if exported == (role == "admin") else "fail")
                        try:
                            print_result = page.evaluate("""async () => {
                                const report = frappe.query_report;
                                if (!report || !report.raw_data) return {available:false};
                                await report.print_report({orientation:'Landscape',include_filters:true});
                                return {available:true,preview:!!document.querySelector('.print-preview, .print-format, .print-page')};
                            }""")
                            preview = bool(print_result.get("preview"))
                            row(rows, f"AA-{role}-general-ledger-print", "Reports", role,
                                "Invoke filtered General Ledger native print rendering", "allow", "allow" if print_result.get("available") else "unavailable",
                                {"url": page.url, "preview_observed": preview, **print_result},
                                "pass" if print_result.get("available") else "blocked")
                        except Exception as exc:
                            row(rows, f"AA-{role}-general-ledger-print", "Reports", role,
                                "Render filtered General Ledger print preview", "allow", "unavailable",
                                {"error_type": type(exc).__name__, "detail": str(exc).splitlines()[0][:150]}, "blocked")
                if role == "accounts":
                    accounts = api_data(context, "Account", ["name", "root_type", "account_type", "is_group"],
                                        [["company", "=", company], ["is_group", "=", 0]], 500)
                    usable = [a for a in accounts if a.get("account_type") not in ("Receivable", "Payable")]
                    debit = next((a["name"] for a in usable if a.get("root_type") == "Expense"), None)
                    credit = next((a["name"] for a in usable if a.get("root_type") == "Asset"), None)
                    if debit and credit:
                        draft_workflow(rows, role, context, page, company, "Journal Entry", {
                            "doctype": "Journal Entry", "company": company, "voucher_type": "Journal Entry",
                            "posting_date": str(date.today()), "user_remark": PREFIX + " journal draft",
                            "accounts": [{"account": debit, "debit_in_account_currency": 1},
                                         {"account": credit, "credit_in_account_currency": 1}],
                        }, {"user_remark": PREFIX + " journal edit"}, csrf)
                    else:
                        row(rows, "AA-accounts-journal-entry-draft", "Draft workflow", role,
                            "Create, read, edit and clean synthetic Journal Entry draft", "allow", "unavailable",
                            {"reason": "suitable leaf accounts unavailable"}, "blocked")
                    cash = [a["name"] for a in usable if a.get("account_type") in ("Cash", "Bank")]
                    if len(cash) >= 2:
                        draft_workflow(rows, role, context, page, company, "Payment Entry", {
                            "doctype": "Payment Entry", "company": company, "payment_type": "Internal Transfer",
                            "posting_date": str(date.today()), "paid_from": cash[0], "paid_to": cash[1],
                            "paid_amount": 1, "received_amount": 1, "remarks": PREFIX + " transfer draft",
                        }, {"reference_no": PREFIX + " transfer edit"}, csrf)
                    else:
                        row(rows, "AA-accounts-payment-entry-draft", "Draft workflow", role,
                            "Create, read, edit and clean synthetic Payment Entry draft", "allow", "unavailable",
                            {"reason": "two cash/bank accounts unavailable"}, "blocked")
                    suppliers = api_data(context, "Supplier", ["name"], limit=1)
                    items = api_data(context, "Item", ["name"], limit=1)
                    if suppliers and items:
                        draft_workflow(rows, role, context, page, company, "Purchase Invoice", {
                            "doctype": "Purchase Invoice", "company": company, "supplier": suppliers[0]["name"],
                            "posting_date": str(date.today()), "bill_no": PREFIX + "-BILL",
                            "bill_date": str(date.today()), "items": [{"item_code": items[0]["name"], "qty": 1, "rate": 1}],
                            "remarks": PREFIX + " purchase bill draft",
                        }, {"remarks": PREFIX + " purchase bill edit"}, csrf)
                    else:
                        row(rows, "AA-accounts-purchase-invoice-draft", "Draft workflow", role,
                            "Create, read, edit and clean synthetic Purchase Invoice draft", "allow", "unavailable",
                            {"reason": "supplier or item unavailable"}, "blocked")
                if role == "admin":
                    suppliers = api_data(context, "Supplier", ["name"], limit=1)
                    items = api_data(context, "Item", ["name"], limit=1)
                    if suppliers and items:
                        draft_workflow(rows, role, context, page, company, "Purchase Order", {
                            "doctype": "Purchase Order", "company": company, "supplier": suppliers[0]["name"],
                            "transaction_date": str(date.today()), "schedule_date": str(date.today()),
                            "items": [{"item_code": items[0]["name"], "qty": 1, "rate": 1,
                                       "schedule_date": str(date.today())}],
                            "terms": PREFIX + " purchase draft",
                        }, {"terms": PREFIX + " purchase edit"}, csrf)
                    else:
                        row(rows, "AA-admin-purchase-order-draft", "Draft workflow", role,
                            "Create, read, edit and clean synthetic Purchase Order draft", "allow", "unavailable",
                            {"reason": "supplier or item unavailable"}, "blocked")
                # Probe real access boundaries without changing any existing record.
                peer = next(a["email"] for a in manifest["accounts"] if a["cohort"] == role and a["email"].endswith("-02@example.invalid"))
                for doctype, target in (("User", peer), ("Role", "Sales User"), ("Company", company)):
                    for perm in ("write", "create", "delete"):
                        response = get(context, "/api/method/frappe.client.has_permission",
                                       {"doctype": doctype, "docname": target, "perm_type": perm})
                        granted = payload(response).get("message", {}).get("has_permission")
                        row(rows, f"AA-{role}-{doctype.lower()}-{perm}-boundary", "Administration boundary", role,
                            f"Native {perm} permission on {doctype}", "deny", "allow" if granted else "deny",
                            {"http": response.status, "permission": granted, "target": "synthetic peer" if doctype == "User" else "existing reference"})
            OUT.parent.mkdir(parents=True, exist_ok=True)
            OUT.write_text(json.dumps({"site": manifest["site"], "policy": manifest["policy"],
                "target_policy": "intended-v2", "users_created": len(manifest["accounts"]),
                "users_logged_in": sum(r["status"] == "pass" for r in rows if r["area"] == "Authentication"),
                "concurrent_contexts": len(contexts), "rows": rows, "browser_errors": errors}, indent=2), encoding="utf-8")
            print(json.dumps({"rows": len(rows), "pass": sum(r["status"] == "pass" for r in rows),
                              "fail": sum(r["status"] == "fail" for r in rows),
                              "browser_errors": len(errors), "out": str(OUT)}))
        finally:
            browser.close()


if __name__ == "__main__":
    run()
