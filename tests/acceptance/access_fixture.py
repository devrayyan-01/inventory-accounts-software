"""Native, rollback-only permission probe on acceptance.localhost.

Run in the already-running backend after the app image contains access.fixture:
  bench --site acceptance.localhost execute "__import__('runpy').run_path('/opt/acceptance/access_fixture.py').get('RESULT')"

Uses synthetic users without passwords or email sends. It never commits. A final
rollback removes the users, customer, roles, permissions and settings written by
this process; no real client account is touched.
"""

from uuid import uuid4

import frappe
from frappe import client
from frappe.desk import query_report
from frappe.permissions import get_roles

from distribution_suite.access.fixture import apply
from distribution_suite.access.matrix import PROFILES


SITE = "acceptance.localhost"
assert frappe.local.site == SITE, "Refusing access probe on a non-acceptance site"
assert frappe.session.user == "Administrator", "Administrator bench context required"

token = uuid4().hex[:12]
admin_email = f"access-admin-{token}@example.invalid"
member_email = f"access-member-{token}@example.invalid"
customer_name = f"ACCESS TEST {token}"
checks = []
permission_before = {
    doctype: set(frappe.get_all("Custom DocPerm", filters={"parent": doctype}, pluck="name"))
    for doctype in ("Customer", "Item")
}
customer_id = None


def check(label, condition):
    assert condition, label
    checks.append(label)


def denied(label, action):
    try:
        action()
    except frappe.PermissionError:
        checks.append(label)
    else:
        raise AssertionError(f"Unexpected permission grant: {label}")


def as_user(user, action):
    frappe.set_user(user)
    try:
        return action()
    finally:
        frappe.set_user("Administrator")


def synthetic_user(email, role):
    user = frappe.get_doc({
        "doctype": "User", "email": email, "first_name": "ACCESS TEST",
        "enabled": 1, "send_welcome_email": 0, "user_type": "System User",
        "roles": [{"role": role}],
    })
    user.flags.no_welcome_mail = True
    user.insert()
    check(f"{role}:only_approved_role", set(get_roles(email, with_standard=False)) == {role})


original_user = frappe.session.user
try:
    # Explicit opt-in is limited to this disposable site. The entire transaction
    # is rolled back, including the native permission-copy operation.
    apply(SITE)
    synthetic_user(admin_email, "Distribution Company Admin")
    synthetic_user(member_email, "Distribution Member")

    group = frappe.db.get_value("Customer Group", {"is_group": 0}, "name")
    territory = frappe.db.get_value("Territory", {"is_group": 0}, "name")
    check("customer_dependencies_present", bool(group and territory))

    def admin_workflow():
        created = client.insert({"doctype": "Customer", "customer_name": customer_name,
                                 "customer_type": "Company", "customer_group": group,
                                 "territory": territory})
        check("admin_customer_create", created.customer_name == customer_name)
        check("admin_customer_list", any(row.name == created.name for row in
              client.get_list("Customer", filters={"name": created.name}, fields=["name"])))
        check("admin_customer_direct_read", client.get("Customer", created.name).customer_name == customer_name)
        edited = client.set_value("Customer", created.name, "customer_name", customer_name + " EDITED")
        check("admin_customer_edit", edited.customer_name == customer_name + " EDITED")
        denied("admin_supplier_create_denied", lambda: client.insert({"doctype": "Supplier", "supplier_name": customer_name}))
        denied("admin_company_create_denied", lambda: client.insert({"doctype": "Company", "company_name": customer_name}))
        denied("admin_user_role_edit_denied", lambda: client.set_value("User", member_email, "role_profile_name", "System Manager"))
        denied("admin_gl_report_denied", lambda: query_report.run("General Ledger", filters={}))
        return created.name

    customer_id = as_user(admin_email, admin_workflow)

    def member_workflow():
        check("member_customer_list", any(row.name == customer_id for row in
              client.get_list("Customer", filters={"name": customer_id}, fields=["name"])))
        check("member_customer_direct_read", client.get("Customer", customer_id).name == customer_id)
        denied("member_customer_edit_denied", lambda: client.set_value("Customer", customer_id, "customer_name", "FORBIDDEN"))
        denied("member_supplier_create_denied", lambda: client.insert({"doctype": "Supplier", "supplier_name": customer_name}))
        denied("member_company_create_denied", lambda: client.insert({"doctype": "Company", "company_name": customer_name}))
        denied("member_user_role_edit_denied", lambda: client.set_value("User", admin_email, "role_profile_name", "System Manager"))
        denied("member_gl_report_denied", lambda: query_report.run("General Ledger", filters={}))

    as_user(member_email, member_workflow)
finally:
    frappe.set_user(original_user)
    frappe.db.rollback()
    for profile in PROFILES.values():
        frappe.get_doc({"doctype": "Role Profile", "name": profile}).unlock()
    for user in (admin_email, member_email):
        frappe.clear_cache(user=user)
    for doctype in ("Customer", "Item"):
        frappe.clear_cache(doctype=doctype)

check("synthetic_users_rolled_back", not any(frappe.db.exists("User", user) for user in (admin_email, member_email)))
check("synthetic_roles_rolled_back", not any(frappe.db.exists("Role", role) for role in
      ("Distribution Company Admin", "Distribution Member")))
check("synthetic_customer_rolled_back", not customer_id or not frappe.db.exists("Customer", customer_id))
check("permission_rows_restored", all(
    set(frappe.get_all("Custom DocPerm", filters={"parent": doctype}, pluck="name")) == names
    for doctype, names in permission_before.items()
))
RESULT = {"passed": True, "checks": checks, "rolled_back": True}
