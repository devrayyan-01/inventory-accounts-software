"""Focused native form save/read-back probes using synthetic persona accounts."""

import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
DATA = json.loads((ROOT / ".local/persona-acceptance/credentials.json").read_text(encoding="utf-8"))
OUT = ROOT / "docs/evidence/production-readiness/sales-inventory.json"
PREFIX = "P1A-PERSONA-SI-WF-" + str(int(time.time()))
BASE = "http://acceptance.localhost:8090"


def observe(page, role, doctype, fields, rows):
    page.evaluate("([type]) => frappe.set_route('Form',type,'new-'+type.toLowerCase().replaceAll(' ','-'))", [doctype])
    page.wait_for_function("([type]) => window.cur_frm?.doctype === type && !!cur_frm.doc", arg=[doctype], timeout=15000)
    before = page.evaluate("() => ({create:!!cur_frm.perm?.[0]?.create,save:!![...document.querySelectorAll('.primary-action')].find(e=>e.offsetParent && !e.classList.contains('hide'))})")
    if not before["create"] or not before["save"]:
        rows.append({"id": f"SI-{role}-{doctype.lower().replace(' ','-')}-save", "area": "Workflow", "role": role, "action": f"Save native {doctype} draft", "expected": "Create/edit draft under proposed client policy", "observed": f"Native role lacks create or Save: {before}", "status": "fail", "evidence": page.url})
        return None
    item = fields.pop("_item", None)
    if doctype == "Customer":
        page.locator('[data-fieldname="customer_name"] input').fill(fields.pop("customer_name"))
        page.locator('[data-fieldname="customer_name"] input').press("Tab")
    page.evaluate("([values]) => cur_frm.set_value(values)", [fields])
    if doctype in ("Quotation", "Sales Order", "Stock Entry"):
        page.evaluate("([item]) => {let row=cur_frm.doc.items?.[0] || frappe.model.add_child(cur_frm.doc,cur_frm.fields_dict.items.df.options,'items'); Object.assign(row,item); cur_frm.refresh_field('items')}", [item])
    if page.locator('.modal:visible').count():
        rows.append({"id": f"SI-{role}-{doctype.lower().replace(' ','-')}-pre-save-modal", "area": "Validation", "role": role, "action": f"Inspect {doctype} pre-save dialog", "expected": "No blocking dialog", "observed": " | ".join(page.locator('.modal:visible').all_inner_texts())[:300], "status": "fail", "evidence": page.url})
        page.locator('.modal:visible .btn-modal-close').first.click()
    page.locator('.page-container:visible .primary-action').click()
    page.wait_for_timeout(2300)
    after = page.evaluate("() => ({name:cur_frm.doc.name,is_new:!!cur_frm.is_new(),message:[...document.querySelectorAll('.modal .msgprint')].filter(e=>e.offsetParent).map(e=>e.innerText).join(' | ').slice(0,300)})")
    name = after["name"] if not after["is_new"] else None
    rows.append({"id": f"SI-{role}-{doctype.lower().replace(' ','-')}-save", "area": "Workflow", "role": role, "action": f"Save native {doctype} draft", "expected": "Synthetic draft persists with non-provider role", "observed": json.dumps(after), "status": "pass" if name else "blocked" if "mandatory fields" in after["message"] else "fail", "evidence": page.url})
    return name


def run():
    assert DATA["site"] == "acceptance.localhost" and DATA["policy"] == "native-baseline"
    print(json.dumps({"fixture_prefix": PREFIX}), flush=True)
    rows, created, errors = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True, args=["--host-resolver-rules=MAP *.localhost 127.0.0.1"])
        try:
            for role in (("warehouse",) if "--stock-only" in sys.argv else ("sales", "warehouse")):
                user = next(x for x in DATA["accounts"] if x["cohort"] == role and x["email"].endswith("-01@example.invalid"))
                context = browser.new_context()
                page = context.new_page()
                page.on("pageerror", lambda err, role=role, page=page: errors.append({"role": role, "message": str(err)[:300], "stack": (getattr(err, "stack", None) or "")[:700], "url": page.url}))
                page.goto(BASE + "/login")
                page.locator("#login_email").fill(user["email"])
                page.locator("#login_password").fill(user["password"])
                page.locator("section.for-login").get_by_role("button", name="Continue", exact=True).click()
                page.wait_for_url("**/desk**")
                if role == "sales":
                    page.evaluate("() => frappe.set_route('Form','Customer','P1A Synthetic Customer')")
                    page.wait_for_function("window.cur_frm?.doc?.name === 'P1A Synthetic Customer'")
                    refs = page.evaluate("() => ({customer_group:cur_frm.doc.customer_group,territory:cur_frm.doc.territory})")
                    customer = observe(page, role, "Customer", {"customer_name": PREFIX, **refs}, rows)
                    if customer:
                        created.append({"doctype": "Customer", "name": customer, "role": role})
                        page.locator('[data-fieldname="alias"] input').fill(PREFIX + "-EDIT")
                        page.locator('[data-fieldname="alias"] input').press("Tab")
                        page.locator('.page-container:visible .primary-action').click()
                        page.wait_for_timeout(1700)
                        page.evaluate("() => cur_frm.reload_doc()")
                        page.wait_for_timeout(700)
                        alias = page.evaluate("cur_frm.doc.alias")
                        rows.append({"id": "SI-sales-customer-edit", "area": "Workflow", "role": role, "action": "Edit Customer alias and reload", "expected": PREFIX + "-EDIT", "observed": alias, "status": "pass" if alias == PREFIX + "-EDIT" else "fail", "evidence": page.url})
                    for doctype in ("Quotation", "Sales Order"):
                        vals = {"company": "Phase 1 Evaluation A", "_item": {"item_code": "P1A-SYNTHETIC-BATCH-ITEM", "item_name": "P1A-SYNTHETIC-BATCH-ITEM", "qty": 1, "rate": 150, "uom": "Nos", "stock_uom": "Nos", "conversion_factor": 1}}
                        if doctype == "Quotation":
                            vals.update({"quotation_to": "Customer", "party_name": customer or "P1A Synthetic Customer"})
                        else:
                            vals["customer"] = customer or "P1A Synthetic Customer"
                        if doctype == "Sales Order":
                            vals["delivery_date"] = page.evaluate("frappe.datetime.add_days(frappe.datetime.get_today(),7)")
                            vals["_item"]["delivery_date"] = vals["delivery_date"]
                        # Leave native naming series and validation active.
                        name = observe(page, role, doctype, vals, rows)
                        if name:
                            created.append({"doctype": doctype, "name": name, "role": role})
                else:
                    item = observe(page, role, "Item", {"item_code": PREFIX, "item_name": PREFIX}, rows)
                    if item:
                        created.append({"doctype": "Item", "name": item, "role": role})
                    warehouse = page.evaluate("() => frappe.call({method:'frappe.client.get_value',args:{doctype:'Company',filters:{name:'Phase 1 Evaluation A'},fieldname:'default_warehouse'}}).then(r=>r.message.default_warehouse)")
                    vals = {"company": "Phase 1 Evaluation A", "stock_entry_type": "Material Issue", "_item": {"item_code": "P1A-SYNTHETIC-BATCH-ITEM", "item_name": "P1A-SYNTHETIC-BATCH-ITEM", "qty": 1, "uom": "Nos", "stock_uom": "Nos", "conversion_factor": 1, "s_warehouse": warehouse}}
                    name = observe(page, role, "Stock Entry", vals, rows)
                    if name:
                        created.append({"doctype": "Stock Entry", "name": name, "role": role})
                context.close()
        finally:
            browser.close()
    data = json.loads(OUT.read_text(encoding="utf-8"))
    data["rows"].extend(rows)
    data["browser_errors"].extend(errors)
    data["workflow_fixture_prefix"] = PREFIX
    data["workflow_created"] = created
    OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(json.dumps({"rows": len(rows), "created": created, "errors": len(errors)}))


if __name__ == "__main__":
    run()
