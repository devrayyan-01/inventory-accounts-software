"""Synthetic native-role personas for acceptance.localhost; never run on a company site.

Run through bench execute with runpy.run_path(...)["setup"]() or ["cleanup"]().
Credentials live only in the site's private runtime file, copied to an ignored
host .local directory for browser agents. No v2 access policy is installed.
"""

import json
import os
from pathlib import Path
from secrets import token_urlsafe

import frappe


SITE = "acceptance.localhost"
PREFIX = "P1A-PERSONA"
RUNTIME = Path(frappe.get_site_path("private", "p1a-persona-credentials.json"))
COHORTS = {
    "admin": ("Sales User", "Stock User", "Accounts User"),
    "sales": ("Sales User",),
    "warehouse": ("Stock User",),
    "accounts": ("Accounts User",),
}


def _guard():
    assert frappe.local.site == SITE, "Persona fixture is acceptance-site only"
    assert frappe.session.user == "Administrator", "Provider session required"


def _accounts():
    return [
        {"cohort": cohort, "email": f"p1a-persona-{cohort}-{index:02d}@example.invalid",
         "name": f"{PREFIX} {cohort.upper()} {index:02d}", "roles": roles}
        for cohort, roles in COHORTS.items() for index in range(1, 4)
    ]


def setup():
    _guard()
    accounts = _accounts()
    if RUNTIME.exists():
        existing = json.loads(RUNTIME.read_text(encoding="utf-8"))
        assert {row["email"] for row in existing["accounts"]} == {row["email"] for row in accounts}
        assert all(frappe.db.exists("User", row["email"]) for row in accounts)
        return {"site": SITE, "created": 0, "ready": readiness()["ready"], "runtime": str(RUNTIME)}
    assert not any(frappe.db.exists("User", row["email"]) for row in accounts), "Existing persona identity needs manual review"
    assert all(frappe.db.exists("Role", role) for roles in COHORTS.values() for role in roles)
    credentials = []
    try:
        for row in accounts:
            password = token_urlsafe(40) + "Aa1!"
            user = frappe.get_doc({
                "doctype": "User", "email": row["email"], "first_name": row["name"],
                "enabled": 1, "user_type": "System User", "send_welcome_email": 0,
                "new_password": password, "roles": [{"role": role} for role in row["roles"]],
            })
            user.flags.no_welcome_mail = True
            user.insert()
            credentials.append({**row, "password": password})
        RUNTIME.parent.mkdir(parents=True, exist_ok=True)
        old_umask = os.umask(0o077)
        try:
            RUNTIME.write_text(json.dumps({"site": SITE, "policy": "native-baseline", "accounts": credentials}), encoding="utf-8")
        finally:
            os.umask(old_umask)
        frappe.db.commit()
    except Exception:
        frappe.db.rollback()
        RUNTIME.unlink(missing_ok=True)
        raise
    return {"site": SITE, "created": len(accounts), "ready": len(accounts), "runtime": str(RUNTIME)}


def readiness():
    _guard()
    common = {"All", "Guest", "Desk User"}
    anomalies = []
    for row in _accounts():
        email = row["email"]
        if not frappe.db.exists("User", email):
            anomalies.append({"cohort": row["cohort"], "issue": "missing"})
        elif set(frappe.get_roles(email)) != set(row["roles"]) | common:
            anomalies.append({"cohort": row["cohort"], "issue": "unexpected-effective-role"})
    return {"site": SITE, "ready": 12 - len(anomalies), "anomalies": anomalies,
            "persona_policy": "native-baseline"}


def cleanup():
    _guard()
    assert RUNTIME.exists(), "No runtime manifest; refusing name-only deletion"
    recorded = json.loads(RUNTIME.read_text(encoding="utf-8"))
    assert recorded["site"] == SITE and recorded["policy"] == "native-baseline"
    expected = {row["email"] for row in _accounts()}
    assert {row["email"] for row in recorded["accounts"]} == expected
    for row in recorded["accounts"]:
        email = row["email"]
        assert row["name"].startswith(PREFIX) and email.startswith("p1a-persona-")
        if frappe.db.exists("User", email):
            assert frappe.db.get_value("User", email, "first_name") == row["name"]
            frappe.delete_doc("User", email, ignore_permissions=True, force=True, delete_permanently=True)
        frappe.db.delete("Sessions", {"user": email})
    frappe.db.commit()
    assert not any(frappe.db.exists("User", email) for email in expected)
    assert not any(frappe.db.exists("Sessions", {"user": email}) for email in expected)
    RUNTIME.unlink()
    return {"site": SITE, "removed": len(expected), "sessions_removed": True}
