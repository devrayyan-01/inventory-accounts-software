"""Authenticated, provider-bounded member operations for an explicitly prepared site."""

import frappe

from .matrix import CAPABILITIES, PROFILES, RIGHTS


ADMIN_ROLE = "Distribution Company Admin"
MEMBER_ROLE = "Distribution Member"


def _request_fields(*fields):
    # frappe.call discards unknown keyword arguments before calling whitelisted methods.
    if getattr(frappe.local, "request", None) and set(frappe.local.form_dict) - {"cmd", *fields}:
        raise frappe.PermissionError("Unexpected member management field")


def _identity(user, role, *, allow_disabled=False):
    return (
        (user.enabled or allow_disabled)
        and user.user_type == "System User"
        and {entry.role for entry in user.roles} == {role}
        and {entry.role_profile for entry in user.role_profiles} == {PROFILES[role]}
        and len(user.roles) == len(user.role_profiles) == 1
    )


def _has_external_share(email):
    # Native User.on_update grants each account a share on its own User record.
    return any(row["share_doctype"] != "User" or row["share_name"] != email for row in
               frappe.get_all("DocShare", filters={"user": email}, fields=["share_doctype", "share_name"]))


def _policy_is_intact():
    for role, profile in PROFILES.items():
        if {row.role for row in frappe.get_doc("Role Profile", profile).roles} != {role}:
            return False
        grants = []
        for doctype in ("DocPerm", "Custom DocPerm"):
            grants.extend(frappe.get_all(doctype, filters={"role": role}, fields=["parent", "role", "permlevel", "if_owner", *RIGHTS]))
        actual = {}
        for row in grants:
            enabled = {right for right in RIGHTS if row.get(right)}
            if not enabled:
                continue
            if row.get("permlevel") != 0 or row.get("if_owner") or row["parent"] in actual:
                return False
            actual[row["parent"]] = enabled
        if actual != {doctype: set(rights) for doctype, rights in CAPABILITIES[role].items()}:
            return False
    return True


def _admin():
    name = frappe.session.user
    if name in ("Guest", "Administrator") or not _policy_is_intact():
        raise frappe.PermissionError("Member management is unavailable")
    user = frappe.get_doc("User", name)
    if not _identity(user, ADMIN_ROLE) or _has_external_share(name):
        raise frappe.PermissionError("Company Admin profile required")
    return user


def _member(email, *, allow_disabled=False):
    if not isinstance(email, str) or not email or email == frappe.session.user or email in ("Guest", "Administrator"):
        raise frappe.PermissionError("Member cannot be managed")
    user = frappe.get_doc("User", email)
    if not _identity(user, MEMBER_ROLE, allow_disabled=allow_disabled):
        raise frappe.PermissionError("Member cannot be managed")
    if _has_external_share(email) or frappe.db.exists("User Permission", {"user": email}):
        raise frappe.PermissionError("Member has unmanaged grants")
    return user


def _invalidate_after_commit(email):
    # Native clear_sessions commits internally; wait until the User write commits.
    from frappe.sessions import clear_sessions

    frappe.db.after_commit.add(lambda: clear_sessions(user=email, force=True))


@frappe.whitelist(methods=["GET"])
def list_members():
    _request_fields()
    _admin()
    names = frappe.get_all("User", filters={"user_type": "System User"}, pluck="name")
    members = []
    for name in names:
        try:
            user = _member(name, allow_disabled=True)
        except frappe.PermissionError:
            continue
        members.append({"name": user.name, "email": user.email, "enabled": user.enabled})
    return members


@frappe.whitelist(methods=["POST"])
def create_member(email, first_name):
    _request_fields("email", "first_name")
    _admin()
    if not isinstance(email, str) or not isinstance(first_name, str) or not first_name.strip() or frappe.db.exists("User", email):
        raise frappe.PermissionError("Invalid member")
    user = frappe.get_doc({
        "doctype": "User", "email": email, "first_name": first_name.strip(),
        "enabled": 1, "user_type": "System User", "send_welcome_email": 0,
        "roles": [{"role": MEMBER_ROLE}],
        "role_profiles": [{"role_profile": PROFILES[MEMBER_ROLE]}],
    })
    user.flags.no_welcome_mail = True
    user.insert(ignore_permissions=True)
    return {"name": user.name, "email": user.email, "enabled": user.enabled}


@frappe.whitelist(methods=["POST"])
def assign_member(email, profile):
    _request_fields("email", "profile")
    _admin()
    if profile != PROFILES[MEMBER_ROLE]:
        raise frappe.PermissionError("Profile is not approved for members")
    user = _member(email)
    user.set("role_profiles", [{"role_profile": profile}])
    user.set("roles", [{"role": MEMBER_ROLE}])
    user.save(ignore_permissions=True)
    frappe.clear_cache(user=email)
    _invalidate_after_commit(email)
    return {"name": user.name, "profile": profile}


@frappe.whitelist(methods=["POST"])
def revoke_member(email):
    _request_fields("email")
    _admin()
    user = _member(email)
    user.enabled = 0
    user.api_key = None
    user.api_secret = None
    user.save(ignore_permissions=True)
    frappe.clear_cache(user=email)
    _invalidate_after_commit(email)
    return {"name": user.name, "enabled": 0}
