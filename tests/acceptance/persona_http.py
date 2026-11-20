"""Read-only HTTP checks with 12 synthetic native-baseline users.

Run through bench execute with runpy.run_path(...)["run"](). Results contain
no credentials and are written to the acceptance site's private directory.
"""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from urllib.parse import quote

import frappe
import requests


SITE = "acceptance.localhost"
ROOT = Path(frappe.get_site_path("private"))
CREDS = ROOT / "p1a-persona-credentials.json"
RESULTS = ROOT / "p1a-persona-http-results.json"
SCENARIOS = Path("/opt/acceptance/persona_scenarios.json")
BASE = "http://127.0.0.1:8000"
HEADERS = {"Host": SITE}
COST_FIELDS = {"valuation_rate", "last_purchase_rate"}
COHORT_ORDER = ("admin", "sales", "warehouse", "accounts")


def _row(case_id, area, cohort, action, expected, observed, status, evidence):
    return {"id": case_id, "area": area, "role": cohort, "action": action,
            "expected": expected, "observed": observed, "status": status, "evidence": evidence}


def _json(response):
    try:
        return response.json()
    except ValueError:
        return {}


def _observe(session, action, item, company, targets):
    if action.startswith("list:"):
        doctype = action.split(":", 1)[1]
        response = session.get(BASE + "/api/resource/" + quote(doctype),
                               params={"limit_page_length": 1}, headers=HEADERS, timeout=15)
        payload = _json(response)
        records = payload.get("data")
        return response, "allow" if response.status_code == 200 and isinstance(records, list) else "deny", \
            {"returned_rows": len(records) if isinstance(records, list) else None}
    if action == "item-cost-fields":
        response = session.get(BASE + "/api/resource/Item/" + quote(item, safe=""),
                               headers=HEADERS, timeout=15)
        data = _json(response).get("data", {})
        present = sorted(COST_FIELDS.intersection(data))
        nonzero = sorted(field for field in present if isinstance(data[field], (int, float)) and data[field] != 0)
        return response, "allow" if present else "deny", {"fields_present": present, "nonzero_fields": nonzero}
    if action == "user-peer-fields":
        response = session.get(BASE + "/api/resource/User/" + quote(targets["peer"], safe=""),
                               headers=HEADERS, timeout=15)
        data = _json(response).get("data", {})
        return response, "allow" if response.status_code == 200 else "deny", \
            {"field_names": sorted(data) if isinstance(data, dict) else []}
    if action.startswith("permission:"):
        _, doctype, perm = action.split(":", 2)
        docname = {"User": targets["peer"], "Role": "Sales User",
                   "Purchase Receipt": targets["receipt"], "Payment Entry": targets["payment"]}[doctype]
        response = session.get(BASE + "/api/method/frappe.client.has_permission",
                               params={"doctype": doctype, "docname": docname, "perm_type": perm},
                               headers=HEADERS, timeout=15)
        granted = _json(response).get("message", {}).get("has_permission")
        return response, "allow" if granted else "deny", {"native_permission": granted}
    if action == "report:Gross Profit":
        response = session.get(BASE + "/api/method/frappe.desk.query_report.run",
                               params={"report_name": "Gross Profit", "filters": json.dumps({
                                   "company": company, "from_date": "2026-01-01", "to_date": "2026-12-31",
                                   "group_by": "Invoice", "include_returned_invoices": 1,
                               })},
                               headers=HEADERS, timeout=20)
        payload = _json(response)
        observed = "allow" if response.status_code == 200 and "message" in payload else "deny"
        trace = payload.get("exc", "")
        if isinstance(trace, str):
            try:
                trace = json.loads(trace)
            except ValueError:
                pass
        trace = trace[-1] if isinstance(trace, list) and trace else trace
        return response, observed, {
            "message_keys": sorted(payload.get("message", {})) if isinstance(payload.get("message"), dict) else [],
            "exception_type": str(payload.get("exc_type", ""))[:80],
            "exception_tail": str(trace).splitlines()[-1][:180] if trace else "",
        }
    raise ValueError(action)


def run():
    assert frappe.local.site == SITE and frappe.session.user == "Administrator"
    manifest = json.loads(SCENARIOS.read_text(encoding="utf-8"))
    credentials = json.loads(CREDS.read_text(encoding="utf-8"))
    assert manifest["site"] == credentials["site"] == SITE
    assert credentials["policy"] == "native-baseline"
    item = frappe.db.get_value("Item", {}, "name")
    company = frappe.db.get_value("Company", {}, "name")
    receipt = frappe.db.get_value("Purchase Receipt", {}, "name")
    payment = frappe.db.get_value("Payment Entry", {}, "name")
    assert item and company and receipt and payment, "Acceptance seed records required"
    rows = []
    sessions = {}
    try:
        for account in credentials["accounts"]:
            cohort = account["cohort"]
            session = requests.Session()
            response = session.post(BASE + "/api/method/login",
                                    data={"usr": account["email"], "pwd": account["password"]},
                                    headers=HEADERS, timeout=15)
            who = session.get(BASE + "/api/method/frappe.auth.get_logged_user",
                              headers=HEADERS, timeout=15) if response.status_code == 200 else None
            passed = bool(who and who.status_code == 200 and _json(who).get("message") == account["email"])
            rows.append(_row(f"login-{cohort}-{account['email'].split('-')[-1].split('@')[0]}",
                             "identity", cohort, "login", "allow", "allow" if passed else "deny",
                             "pass" if passed else "fail",
                             {"login_http": response.status_code, "identity_http": who.status_code if who else None}))
            if passed and cohort not in sessions:
                sessions[cohort] = session
            else:
                session.close()
        for case in manifest["scenarios"]:
            cohort = case["cohort"]
            session = sessions.get(cohort)
            if not session:
                rows.append(_row(case["id"], case["area"], cohort, case["action"], case["expected"],
                                 "unavailable", "blocked", {"reason": "cohort login failed"}))
                continue
            try:
                peer = next(row["email"] for row in credentials["accounts"]
                            if row["cohort"] == cohort and row["email"].endswith("-02@example.invalid"))
                response, observed, extra = _observe(session, case["action"], item, company,
                                                     {"peer": peer, "receipt": receipt, "payment": payment})
                evidence = {"http": response.status_code, **extra}
                rows.append(_row(case["id"], case["area"], cohort, case["action"], case["expected"],
                                 observed, "blocked" if case["expected"] == "review" else
                                 "pass" if observed == case["expected"] else "fail", evidence))
            except requests.RequestException as exc:
                rows.append(_row(case["id"], case["area"], cohort, case["action"], case["expected"],
                                 "unavailable", "blocked", {"error_type": type(exc).__name__}))
        if len(sessions) == len(credentials["accounts"]) // 3:
            gate = Barrier(4)

            def concurrent_read(cohort):
                gate.wait(timeout=10)
                response = sessions[cohort].get(BASE + "/api/resource/Customer",
                                                params={"limit_page_length": 1}, headers=HEADERS, timeout=15)
                return cohort, response.status_code, isinstance(_json(response).get("data"), list)

            with ThreadPoolExecutor(max_workers=4) as pool:
                for cohort, http, has_rows in pool.map(concurrent_read, COHORT_ORDER):
                    observed = "allow" if http == 200 and has_rows else "deny"
                    rows.append(_row(f"concurrent-customer-{cohort}", "concurrency", cohort,
                                     "four-session-customer-list", "allow", observed,
                                     "pass" if observed == "allow" else "fail",
                                     {"http": http, "barrier_parties": 4}))
    finally:
        for session in sessions.values():
            session.close()
    result = {"site": SITE, "policy_under_test": "native-baseline", "target_policy": "intended-v2",
              "accounts_created": len(credentials["accounts"]),
              "login_tested": sum(row["action"] == "login" for row in rows),
              "login_passed": sum(row["action"] == "login" and row["status"] == "pass" for row in rows),
              "concurrent_users_tested": 4 if len(sessions) == 4 else 0, "rows": rows}
    RESULTS.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return {"accounts_created": result["accounts_created"], "login_tested": result["login_tested"],
            "login_passed": result["login_passed"], "scenarios": len(rows) - result["login_tested"],
            "concurrent_users_tested": result["concurrent_users_tested"],
            "pass": sum(row["status"] == "pass" for row in rows),
            "fail": sum(row["status"] == "fail" for row in rows),
            "blocked": sum(row["status"] == "blocked" for row in rows), "results": str(RESULTS)}
