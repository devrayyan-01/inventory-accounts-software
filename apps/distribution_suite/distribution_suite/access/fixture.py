"""Provider-invoked role fixture for an isolated site; no user or hook binding."""

from .matrix import CAPABILITIES, PROFILES, RIGHTS


def apply(expected_site):
    import frappe

    if frappe.session.user != "Administrator":
        raise PermissionError("Administrator is required to apply the access fixture")
    if not expected_site or expected_site != frappe.local.site:
        raise ValueError("Explicit site must match the active Frappe site")
    from frappe.permissions import setup_custom_perms

    # Existing custom rows might be a deliberate provider policy: never silently widen them.
    for role, doctypes in CAPABILITIES.items():
        if frappe.db.exists("Role", role):
            raise ValueError(f"existing role: {role}")
        if frappe.db.exists("Role Profile", PROFILES[role]):
            raise ValueError(f"existing profile: {PROFILES[role]}")
        for doctype in doctypes:
            if frappe.db.exists("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0}):
                raise ValueError(f"existing permission for {role} on {doctype}")

    for role in CAPABILITIES:
        frappe.get_doc({"doctype": "Role", "role_name": role, "is_custom": 1, "desk_access": 1}).insert()
        profile = frappe.get_doc({"doctype": "Role Profile", "role_profile": PROFILES[role],
                                  "roles": [{"role": role}]})
        # Native RoleProfile.on_update locks before enqueue_after_commit; rollback has no worker to unlock it.
        frappe.db.after_rollback.add(profile.unlock)
        profile.insert()

    for doctype in sorted({doctype for doctypes in CAPABILITIES.values() for doctype in doctypes}):
        setup_custom_perms(doctype)  # Native helper retains every existing permission row.

    for role, doctypes in CAPABILITIES.items():
        for doctype, rights in doctypes.items():
            frappe.get_doc({
                "doctype": "Custom DocPerm",
                "parent": doctype,
                "parenttype": "DocType",
                "parentfield": "permissions",
                "role": role,
                "permlevel": 0,
                "if_owner": 0,
                **{right: int(right in rights) for right in RIGHTS},
            }).insert()

    for doctype in {doctype for doctypes in CAPABILITIES.values() for doctype in doctypes}:
        frappe.clear_cache(doctype=doctype)
