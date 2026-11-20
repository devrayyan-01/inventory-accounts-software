"""Browser observation of native Sales and Inventory personas on acceptance.localhost."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
CREDS = ROOT / ".local/persona-acceptance/credentials.json"
OUT = ROOT / "docs/evidence/production-readiness/sales-inventory.json"
BASE = "http://acceptance.localhost:8090"
DOCS = {
    "Sales": ["Sales Invoice", "Sales Order", "Delivery Note", "Quotation", "Customer", "Item Price", "Pricing Rule"],
    "Inventory": ["Item", "Batch", "Stock Entry", "Stock Reconciliation", "Warehouse", "Item Group", "UOM", "Manufacturer"],
}
REPORTS = ["Sales Register", "Gross Profit", "Stock Balance", "Stock Ledger", "Stock Ageing", "Batch-Wise Balance History", "Batch Item Expiry Status"]
EXPECTED_READ = {
    "sales": {"Sales Invoice", "Sales Order", "Delivery Note", "Quotation", "Customer", "Item", "Batch", "Warehouse", "Item Group", "UOM", "Manufacturer"},
    "warehouse": {"Sales Order", "Delivery Note", "Customer", "Item", "Batch", "Stock Entry", "Stock Reconciliation", "Warehouse", "Item Group", "UOM", "Manufacturer"},
}


def slug(name):
    return name.lower().replace(" ", "-")


def run():
    manifest = json.loads(CREDS.read_text(encoding="utf-8"))
    assert manifest["site"] == "acceptance.localhost" and manifest["policy"] == "native-baseline"
    users = {row["cohort"]: row for row in manifest["accounts"] if row["email"].endswith("-01@example.invalid") and row["cohort"] in ("sales", "warehouse")}
    assert len(users) == 2
    rows, errors, contexts = [], [], {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True, args=["--host-resolver-rules=MAP *.localhost 127.0.0.1"])
        try:
            for role, user in users.items():
                context = browser.new_context(viewport={"width": 1440, "height": 900})
                contexts[role] = context
                page = context.new_page()
                page.on("pageerror", lambda err, role=role, page=page: errors.append({"role": role, "kind": "pageerror", "message": str(err)[:300], "stack": (getattr(err, "stack", None) or "")[:700], "url": page.url}))
                page.on("response", lambda resp, role=role: errors.append({"role": role, "kind": "http", "status": resp.status, "url": resp.url.split("?")[0]}) if resp.status >= 500 else None)
                page.goto(BASE + "/login", wait_until="domcontentloaded")
                page.locator("#login_email").fill(user["email"])
                page.locator("#login_password").fill(user["password"])
                page.locator("section.for-login").get_by_role("button", name="Continue", exact=True).click()
                try:
                    page.wait_for_url("**/desk**", timeout=30000)
                    observed = "Desk opened; " + page.title()
                    status = "pass"
                except Exception:
                    observed = "Desk login did not complete; " + page.locator("body").inner_text()[:250]
                    status = "fail"
                rows.append({"id": f"SI-{role}-login", "area": "Authentication", "role": role, "action": "Log in through native form", "expected": "Persona reaches permitted Desk", "observed": observed, "status": status, "evidence": page.url})
                if status != "pass":
                    continue
                for area, names in DOCS.items():
                    for name in names:
                        page.goto(BASE + "/desk/" + slug(name), wait_until="domcontentloaded")
                        try:
                            page.wait_for_function("window.frappe?.boot && window.frappe?.app", timeout=12000)
                            page.wait_for_timeout(600)
                            text = page.locator("body").inner_text()[:1000]
                            present = name.lower() in text.lower() or page.locator(".list-row-container, .list-row, .form-layout").count() > 0
                            denied = any(term in text.lower() for term in ("not permitted", "no permission", "insufficient permission"))
                            status = "fail" if denied else "pass" if present else "blocked"
                            observed = ("Permission denied: " if denied else "Native page displayed: " if present else "No recognizable native page: ") + " ".join(text.split())[:250]
                        except Exception as exc:
                            status, observed = "blocked", f"Navigation timeout: {type(exc).__name__}"
                        rows.append({"id": f"SI-{role}-{slug(name)}-list", "area": area, "role": role, "action": f"Open {name} native list", "expected": "Read if granted by native role", "observed": observed, "status": status, "evidence": page.url})
                for name in REPORTS:
                    page.goto(BASE + "/desk/query-report/" + name.replace(" ", "%20"), wait_until="domcontentloaded")
                    page.wait_for_timeout(900)
                    text = " ".join(page.locator("body").inner_text().split())[:350]
                    rows.append({"id": f"SI-{role}-{slug(name)}-report", "area": "Reports", "role": role, "action": f"Open {name} report", "expected": "Only quantity-safe reports for default Sales/Inventory client policy; native baseline recorded", "observed": text, "status": "blocked" if "not permitted" in text.lower() else "pass" if name.lower() in text.lower() else "blocked", "evidence": page.url})
                for doctype in (("Customer", "Quotation", "Sales Order", "Delivery Note") if role == "sales" else ("Item", "Batch", "Stock Entry", "Stock Reconciliation")):
                    page.evaluate("([type]) => frappe.set_route('Form', type, 'new-' + type.toLowerCase().replaceAll(' ', '-'))", [doctype])
                    try:
                        page.wait_for_function("([type]) => window.cur_frm?.doctype === type && !!cur_frm.doc", arg=[doctype], timeout=10000)
                        details = page.evaluate("""() => ({name:cur_frm.doc.name, is_new:cur_frm.is_new(), can_create:cur_frm.perm?.[0]?.create,
                            visible_required:[...document.querySelectorAll('.frappe-control.reqd')].filter(e=>e.offsetParent).map(e=>e.dataset.fieldname).filter(Boolean).slice(0,20),
                            save:!![...document.querySelectorAll('.primary-action')].find(e=>e.offsetParent)})""")
                        observed = json.dumps(details)
                        status = "pass" if details["is_new"] and details["can_create"] else "fail"
                    except Exception as exc:
                        observed, status = f"Native new form unavailable: {type(exc).__name__}: {str(exc)[:180]}", "fail"
                    rows.append({"id": f"SI-{role}-{slug(doctype)}-create-form", "area": "Draft creation", "role": role, "action": f"Open new {doctype} form", "expected": "Native create form with role grant; save/validation remains untested", "observed": observed, "status": status, "evidence": page.url})
                # Match outcomes to the proposed client policy; native baseline grants are only a diagnostic.
                for row in (r for r in rows if r["role"] == role and r["area"] in DOCS):
                    name = row["action"].removeprefix("Open ").removesuffix(" native list")
                    should_read = name in EXPECTED_READ[role]
                    denied = "Permission denied:" in row["observed"]
                    row["expected"] = "Allow read" if should_read else "Deny read"
                    row["status"] = ("pass" if row["status"] == "pass" else "fail" if denied else "blocked") if should_read else ("pass" if denied else "blocked")
                for row in (r for r in rows if r["role"] == role and r["area"] == "Reports"):
                    denied = "don't have access to report" in row["observed"].lower()
                    if row["action"] == "Open Gross Profit report":
                        row["expected"] = "Deny cost and margin report"
                        row["status"] = "pass" if denied else "blocked"
                    elif denied:
                        row["status"] = "blocked"  # Report access policy is not installed.
                    else:
                        row["status"] = "blocked"  # Opening a report does not prove safe columns/data.
            OUT.parent.mkdir(parents=True, exist_ok=True)
            OUT.write_text(json.dumps({"site": manifest["site"], "policy": manifest["policy"], "users_created": len(manifest["accounts"]), "users_logged_in": sum(r["status"] == "pass" for r in rows if r["area"] == "Authentication"), "concurrent_contexts": len(contexts), "rows": rows, "browser_errors": errors}, indent=2), encoding="utf-8")
            print(json.dumps({"rows": len(rows), "login": [r["status"] for r in rows if r["area"] == "Authentication"], "browser_errors": len(errors), "out": str(OUT)}))
        finally:
            browser.close()


if __name__ == "__main__":
    run()
