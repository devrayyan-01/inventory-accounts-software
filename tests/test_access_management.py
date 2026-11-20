"""Guarded member management contract against a small native-Frappe double."""

import importlib
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch


APP = Path(__file__).resolve().parents[1] / "apps/distribution_suite/distribution_suite"
sys.path.insert(0, str(APP.parent))


class User:
    def __init__(self, email, role, profile, enabled=1):
        self.name = self.email = email
        self.roles = [SimpleNamespace(role=role)]
        self.role_profiles = [SimpleNamespace(role_profile=profile)]
        self.enabled = enabled
        self.user_type = "System User"
        self.flags = SimpleNamespace()
        self.saved = False

    def set(self, field, value):
        setattr(self, field, value)

    def save(self, **kwargs):
        self.saved = True

    def insert(self, **kwargs):
        self.saved = True


class ManagementTests(unittest.TestCase):
    def setUp(self):
        self.admin = User("admin@example.invalid", "Distribution Company Admin", "Distribution Company Admin Profile")
        self.member = User("member@example.invalid", "Distribution Member", "Distribution Member Profile")
        self.users = {u.name: u for u in (self.admin, self.member)}
        self.after_commit = []
        self.shares = set()
        self.extra_grants = []
        self.frappe = SimpleNamespace(
            PermissionError=PermissionError,
            local=SimpleNamespace(request=object(), form_dict={"cmd": "distribution_suite.access.management.create_member"}),
            session=SimpleNamespace(user=self.admin.name),
            db=SimpleNamespace(exists=self.exists, after_commit=SimpleNamespace(add=self.after_commit.append)),
            get_doc=self.get_doc, get_all=self.get_all, clear_cache=lambda **kwargs: None,
            whitelist=lambda **kwargs: lambda func: func,
        )
        self.patcher = patch.dict(sys.modules, {
            "frappe": self.frappe,
            "frappe.sessions": SimpleNamespace(clear_sessions=self.clear_sessions),
        })
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.module = importlib.import_module("distribution_suite.access.management")
        self.cleared = []

    def exists(self, doctype, filters):
        if doctype == "User":
            return filters in self.users
        if doctype == "DocShare":
            return filters["user"] in self.shares
        if doctype == "User Permission":
            return False
        return False

    def get_doc(self, doctype, name=None):
        if isinstance(doctype, dict):
            u = User(doctype["email"], doctype["roles"][0]["role"], doctype["role_profiles"][0]["role_profile"])
            self.users[u.name] = u
            return u
        if doctype == "User":
            return self.users[name]
        if doctype == "Role Profile":
            role = "Distribution Company Admin" if name == "Distribution Company Admin Profile" else "Distribution Member"
            return SimpleNamespace(roles=[SimpleNamespace(role=role)])
        raise AssertionError(doctype)

    def get_all(self, doctype, **kwargs):
        if doctype in ("DocPerm", "Custom DocPerm"):
            if doctype == "DocPerm":
                return self.extra_grants
            role = kwargs["filters"]["role"]
            grants = {"Distribution Company Admin": [("Customer", ("read", "create", "write")), ("Item", ("read", "create", "write"))],
                      "Distribution Member": [("Customer", ("read",))]}
            return [{"parent": parent, "role": role, "permlevel": 0, "if_owner": 0,
                     **{right: 1 for right in rights}} for parent, rights in grants[role]]
        if doctype == "User":
            return list(self.users) if kwargs.get("pluck") else [{"name": u.name} for u in self.users.values()]
        if doctype == "DocShare":
            return ([{"share_doctype": "User", "share_name": kwargs["filters"]["user"]}]
                    + ([{"share_doctype": "Customer", "share_name": "C-1"}]
                       if kwargs["filters"]["user"] in self.shares else []))
        raise AssertionError(doctype)

    def clear_sessions(self, user, force=False):
        self.cleared.append((user, force))

    def test_admin_can_list_only_managed_members(self):
        self.users["provider@example.invalid"] = User("provider@example.invalid", "System Manager", "System Manager")
        self.assertEqual([u["name"] for u in self.module.list_members()], [self.member.name])

    def test_member_and_extra_role_cannot_manage(self):
        self.frappe.session.user = self.member.name
        with self.assertRaises(PermissionError):
            self.module.list_members()
        self.frappe.session.user = self.admin.name
        self.admin.roles.append(SimpleNamespace(role="System Manager"))
        with self.assertRaises(PermissionError):
            self.module.list_members()

    def test_create_uses_approved_member_profile_without_email(self):
        result = self.module.create_member("new@example.invalid", "New")
        self.assertEqual(result["name"], "new@example.invalid")
        self.assertTrue(self.users[result["name"]].saved)
        self.assertEqual(self.users[result["name"]].role_profiles[0].role_profile, "Distribution Member Profile")
        self.assertEqual(self.users[result["name"]].roles[0].role, "Distribution Member")

    def test_create_rejects_unknown_fields_and_existing_user(self):
        self.frappe.local.form_dict["roles"] = ["System Manager"]
        with self.assertRaises(PermissionError):
            self.module.create_member("new@example.invalid", "New")
        self.frappe.local.form_dict.pop("roles")
        with self.assertRaises(PermissionError):
            self.module.create_member(self.member.name, "Duplicate")

    def test_cannot_change_self_provider_admin_or_unmanaged(self):
        self.users["provider@example.invalid"] = User("provider@example.invalid", "System Manager", "System Manager")
        self.users["unmanaged@example.invalid"] = User("unmanaged@example.invalid", "Distribution Member", "Other Profile")
        for email in (self.admin.name, "provider@example.invalid", "unmanaged@example.invalid"):
            with self.subTest(email=email), self.assertRaises(PermissionError):
                self.module.revoke_member(email)

    def test_assign_rejects_forbidden_profile_and_extra_grants(self):
        with self.assertRaises(PermissionError):
            self.module.assign_member(self.member.name, "Distribution Company Admin Profile")
        self.extra_grants = [{"parent": "Supplier", "role": "Distribution Member", "read": 1}]
        with self.assertRaises(PermissionError):
            self.module.assign_member(self.member.name, "Distribution Member Profile")
        self.extra_grants = [{"parent": "Supplier", "role": "Distribution Member", "select": 1}]
        with self.assertRaises(PermissionError):
            self.module.assign_member(self.member.name, "Distribution Member Profile")

    def test_share_and_identity_tampering_fail_closed(self):
        self.shares.add(self.member.name)
        with self.assertRaises(PermissionError):
            self.module.revoke_member(self.member.name)
        self.shares.clear()
        self.member.roles.append(SimpleNamespace(role="Accounts Manager"))
        with self.assertRaises(PermissionError):
            self.module.revoke_member(self.member.name)

    def test_revoke_disables_and_invalidates_sessions_after_commit(self):
        self.member.api_key = "test-key"
        self.member.api_secret = "test-secret"
        self.module.revoke_member(self.member.name)
        self.assertEqual(self.member.enabled, 0)
        self.assertIsNone(self.member.api_key)
        self.assertIsNone(self.member.api_secret)
        self.assertTrue(self.member.saved)
        self.assertEqual(self.cleared, [])
        for callback in self.after_commit:
            callback()
        self.assertEqual(self.cleared, [(self.member.name, True)])
        self.assertEqual(self.module.list_members()[0]["enabled"], 0)


if __name__ == "__main__":
    unittest.main()
