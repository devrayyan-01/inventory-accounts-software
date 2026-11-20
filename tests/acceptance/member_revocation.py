"""Committed synthetic revocation probe on acceptance.localhost only.

Run in the already-running backend after the candidate image is loaded:
  bench --site acceptance.localhost execute "__import__('runpy').run_path('/opt/acceptance/member_revocation.py').get('RESULT')"

This intentionally commits temporary synthetic identity/session records so HTTP
authentication can be verified. Finally removes only records this probe created.
Do not use on a company site or alongside another access fixture probe.
"""

from secrets import token_urlsafe
from uuid import uuid4

import requests
import frappe

from distribution_suite.access.fixture import apply
from distribution_suite.access import management


SITE = "acceptance.localhost"
assert frappe.local.site == SITE
assert frappe.session.user == "Administrator"
assert not any(frappe.db.exists("Role", role) or frappe.db.exists("Role Profile", profile)
               for role, profile in management.PROFILES.items()), "Access fixture already exists"

token = uuid4().hex[:12]
admin_email = f"revoke-admin-{token}@example.invalid"
member_email = f"revoke-member-{token}@example.invalid"
password = token_urlsafe(40) + "Aa1!"
checks = []
created_perms = {"Customer": set(), "Item": set()}
setup_committed = False
before_perms = {dt: set(frappe.get_all("Custom DocPerm", filters={"parent": dt}, pluck="name"))
                for dt in created_perms}
base = "http://127.0.0.1:8000/api/method/"
headers = {"Host": SITE}


def check(label, condition):
    assert condition, label
    checks.append(label)


def synthetic_user(email, name, role, secret=None):
    user = frappe.get_doc({
        "doctype": "User", "email": email, "first_name": name,
        "enabled": 1, "user_type": "System User", "send_welcome_email": 0,
        "roles": [{"role": role}],
        "role_profiles": [{"role_profile": management.PROFILES[role]}],
        **({"new_password": secret} if secret else {}),
    })
    user.flags.no_welcome_mail = True
    user.insert()


def identity(response):
    try:
        return response.json().get("message")
    except ValueError:
        return None


try:
    apply(SITE)
    for dt in created_perms:
        created_perms[dt] = set(frappe.get_all("Custom DocPerm", filters={"parent": dt}, pluck="name")) - before_perms[dt]
    synthetic_user(admin_email, "REVOCATION TEST ADMIN", management.ADMIN_ROLE)
    synthetic_user(member_email, "REVOCATION TEST MEMBER", management.MEMBER_ROLE, password)
    from frappe.core.doctype.user.user import generate_keys

    keys = generate_keys(member_email)
    frappe.db.commit()
    for profile in management.PROFILES.values():
        frappe.get_doc({"doctype": "Role Profile", "name": profile}).unlock()
    setup_committed = True

    browser = requests.Session()
    login = browser.post(base + "login", data={"usr": member_email, "pwd": password}, headers=headers, timeout=10)
    check("synthetic_member_login", login.status_code == 200 and bool(browser.cookies.get("sid")))
    check("session_before_revoke", identity(browser.get(base + "frappe.auth.get_logged_user", headers=headers, timeout=10)) == member_email)
    api_headers = {**headers, "Authorization": "token " + keys["api_key"] + ":" + keys["api_secret"]}
    check("api_key_before_revoke", identity(requests.get(base + "frappe.auth.get_logged_user", headers=api_headers, timeout=10)) == member_email)

    frappe.set_user(admin_email)
    management.revoke_member(member_email)
    frappe.set_user("Administrator")
    frappe.db.commit()
    check("member_disabled", frappe.db.get_value("User", member_email, "enabled") == 0)
    check("api_key_removed", not frappe.db.get_value("User", member_email, "api_key"))
    check("sessions_removed", not frappe.db.exists("Sessions", {"user": member_email}))
    check("old_session_rejected", identity(browser.get(base + "frappe.auth.get_logged_user", headers=headers, timeout=10)) != member_email)
    check("old_api_key_rejected", identity(requests.get(base + "frappe.auth.get_logged_user", headers=api_headers, timeout=10)) != member_email)
finally:
    frappe.set_user("Administrator")
    if not setup_committed:
        frappe.db.rollback()
    # Native User deletion may commit while clearing sessions; cleanup is explicit.
    for email in (member_email, admin_email):
        if frappe.db.exists("User", email):
            frappe.delete_doc("User", email, ignore_permissions=True, force=True, delete_permanently=True)
    for dt, names in created_perms.items():
        for name in names:
            frappe.db.delete("Custom DocPerm", {"name": name})
    for profile in management.PROFILES.values():
        if frappe.db.exists("Role Profile", profile):
            frappe.delete_doc("Role Profile", profile, ignore_permissions=True, force=True, delete_permanently=True)
    for role in management.PROFILES:
        if frappe.db.exists("Role", role):
            frappe.delete_doc("Role", role, ignore_permissions=True, force=True, delete_permanently=True)
    frappe.db.commit()
    for email in (admin_email, member_email):
        frappe.clear_cache(user=email)
    for dt in created_perms:
        frappe.clear_cache(doctype=dt)

check("synthetic_users_removed", not any(frappe.db.exists("User", email) for email in (admin_email, member_email)))
check("synthetic_roles_removed", not any(frappe.db.exists("Role", role) for role in management.PROFILES))
check("synthetic_profiles_removed", not any(frappe.db.exists("Role Profile", profile)
      for profile in management.PROFILES.values()))
check("synthetic_sessions_removed", not frappe.db.exists("Sessions", {"user": member_email}))
check("permission_rows_restored", all(
    set(frappe.get_all("Custom DocPerm", filters={"parent": dt}, pluck="name")) == names
    for dt, names in before_perms.items()))
RESULT = {"passed": True, "checks": checks, "cleaned_up": True}
