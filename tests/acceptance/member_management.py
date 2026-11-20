"""Rollback-only native probe for the guarded endpoints on acceptance.localhost.

Run from the existing backend: bench --site acceptance.localhost execute
"__import__('runpy').run_path('/opt/acceptance/member_management.py').get('RESULT')"
No real company identity is created or changed. Revocation is covered by host tests
until a disposable native site can verify its session-commit side effect.
"""

from uuid import uuid4

import frappe

from distribution_suite.access.fixture import apply
from distribution_suite.access import management


SITE = "acceptance.localhost"
assert frappe.local.site == SITE
assert frappe.session.user == "Administrator"

token = uuid4().hex[:12]
admin_email = f"management-admin-{token}@example.invalid"
member_email = f"management-member-{token}@example.invalid"
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


def denied(label, action):
    try:
        action()
    except frappe.PermissionError:
        checks.append(label)
    else:
        raise AssertionError(f"Unexpected management grant: {label}")


def as_user(email, action):
    frappe.set_user(email)
    try:
        return action()
    finally:
        frappe.set_user("Administrator")


try:
    apply(SITE)
    admin = frappe.get_doc({
        "doctype": "User", "email": admin_email, "first_name": "MANAGEMENT TEST",
        "enabled": 1, "user_type": "System User", "send_welcome_email": 0,
        "roles": [{"role": management.ADMIN_ROLE}],
        "role_profiles": [{"role_profile": management.PROFILES[management.ADMIN_ROLE]}],
    })
    admin.flags.no_welcome_mail = True
    admin.insert()

    as_user(admin_email, lambda: management.create_member(member_email, "MANAGEMENT TEST"))
    check("member_created_with_single_profile", [r.role_profile for r in frappe.get_doc("User", member_email).role_profiles]
          == [management.PROFILES[management.MEMBER_ROLE]])
    check("admin_lists_member", any(row["name"] == member_email for row in as_user(admin_email, management.list_members)))
    as_user(admin_email, lambda: management.assign_member(member_email, management.PROFILES[management.MEMBER_ROLE]))
    denied("admin_cannot_assign_admin_profile", lambda: as_user(admin_email, lambda:
           management.assign_member(member_email, management.PROFILES[management.ADMIN_ROLE])))
    denied("admin_cannot_change_self", lambda: as_user(admin_email, lambda: management.revoke_member(admin_email)))
    denied("member_cannot_manage", lambda: as_user(member_email, management.list_members))
    denied("provider_not_a_company_admin", management.list_members)

    frappe.share.add_docshare("User", admin_email, member_email, flags={"ignore_share_permission": True})
    denied("external_share_blocks_management", lambda: as_user(admin_email, lambda:
           management.assign_member(member_email, management.PROFILES[management.MEMBER_ROLE])))
    frappe.db.delete("DocShare", {"user": member_email, "share_doctype": "User", "share_name": admin_email})

    extra = frappe.get_doc({
        "doctype": "Custom DocPerm", "parent": "Supplier", "parenttype": "DocType",
        "parentfield": "permissions", "role": management.MEMBER_ROLE,
        "permlevel": 0, "if_owner": 0, "read": 1,
    })
    extra.insert()
    denied("extra_role_grant_blocks_management", lambda: as_user(admin_email, management.list_members))
    frappe.db.delete("Custom DocPerm", {"name": extra.name})
finally:
    frappe.set_user("Administrator")
    frappe.db.rollback()
    for profile in management.PROFILES.values():
        frappe.get_doc({"doctype": "Role Profile", "name": profile}).unlock()
    for email in (admin_email, member_email):
        frappe.clear_cache(user=email)
    for doctype in ("Customer", "Item"):
        frappe.clear_cache(doctype=doctype)

check("synthetic_users_rolled_back", not any(frappe.db.exists("User", email) for email in (admin_email, member_email)))
check("synthetic_profiles_rolled_back", not any(frappe.db.exists("Role Profile", profile)
      for profile in management.PROFILES.values()))
RESULT = {"passed": True, "checks": checks, "rolled_back": True}
