import importlib
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import Mock, patch


APP = Path(__file__).resolve().parents[1] / "apps/distribution_suite/distribution_suite"


def load(name):
    sys.path.insert(0, str(APP.parent))
    return importlib.import_module(f"distribution_suite.access.{name}")


class AccessFixtureTests(unittest.TestCase):
    def test_matrix_is_conservative_and_separates_actions(self):
        matrix = load("matrix").CAPABILITIES
        self.assertEqual(set(matrix), {"Distribution Company Admin", "Distribution Member"})
        self.assertEqual(set(matrix["Distribution Company Admin"]), {"Customer", "Item"})
        self.assertEqual(set(matrix["Distribution Member"]), {"Customer"})
        self.assertEqual(matrix["Distribution Member"]["Customer"], frozenset({"read"}))
        self.assertEqual(matrix["Distribution Company Admin"]["Item"], frozenset({"read", "create", "write"}))
        for doctypes in matrix.values():
            for rights in doctypes.values():
                self.assertTrue(rights.isdisjoint({"submit", "cancel", "export", "print", "report", "share", "delete", "amend"}))

    def test_fixture_requires_administrator_and_explicit_site(self):
        fixture = load("fixture")
        frappe = SimpleNamespace(local=SimpleNamespace(site="isolated.local"), session=SimpleNamespace(user="staff@example.invalid"),
                                 db=SimpleNamespace(exists=Mock()))
        with patch.dict(sys.modules, {"frappe": frappe}):
            with self.assertRaises(PermissionError):
                fixture.apply("isolated.local")
            frappe.session.user = "Administrator"
            with self.assertRaises(ValueError):
                fixture.apply("another.local")
        frappe.db.exists.assert_not_called()

    def test_fixture_copies_existing_permissions_and_does_not_bind_users(self):
        fixture = load("fixture")
        events = []
        rollback_callbacks = []
        def exists(doctype, filters):
            if doctype == "Role":
                return False
            return None
        def get_doc(values):
            return SimpleNamespace(insert=lambda **kw: events.append((values.copy(), kw)),
                                   unlock=lambda: events.append(("unlock", values.get("role_profile"))))
        frappe = SimpleNamespace(local=SimpleNamespace(site="isolated.local"), session=SimpleNamespace(user="Administrator"),
                                 db=SimpleNamespace(exists=Mock(side_effect=exists),
                                                    after_rollback=SimpleNamespace(add=rollback_callbacks.append)), get_doc=get_doc,
                                 clear_cache=Mock())
        setup = Mock(side_effect=lambda doctype: events.append(("copy", doctype)))
        with patch.dict(sys.modules, {"frappe": frappe, "frappe.permissions": SimpleNamespace(setup_custom_perms=setup)}):
            fixture.apply("isolated.local")
        copies = [x for x in events if x[0] == "copy"]
        self.assertEqual(copies, [("copy", "Customer"), ("copy", "Item")])
        rows = [x[0] for x in events if isinstance(x[0], dict) and x[0]["doctype"] == "Custom DocPerm"]
        self.assertEqual(len(rows), 3)
        profiles = [x[0] for x in events if isinstance(x[0], dict) and x[0]["doctype"] == "Role Profile"]
        self.assertEqual({p["role_profile"] for p in profiles},
                         {"Distribution Company Admin Profile", "Distribution Member Profile"})
        self.assertTrue(all(len(p["roles"]) == 1 for p in profiles))
        self.assertEqual(len(rollback_callbacks), 2)
        for callback in rollback_callbacks:
            callback()
        self.assertEqual({name for event, name in events if event == "unlock"},
                         {"Distribution Company Admin Profile", "Distribution Member Profile"})
        self.assertTrue(all(r["parenttype"] == "DocType" and r["parentfield"] == "permissions" for r in rows))
        self.assertTrue(all(r["permlevel"] == 0 and r["if_owner"] == 0 for r in rows))
        self.assertTrue(all(r["export"] == 0 and r["print"] == 0 and r["share"] == 0 for r in rows))
        self.assertFalse(any(isinstance(x[0], dict) and x[0]["doctype"] == "User" for x in events))
        self.assertFalse(any(kw.get("ignore_permissions") for _, kw in events if isinstance(_, dict)))

    def test_existing_permission_row_is_never_overwritten(self):
        fixture = load("fixture")
        inserted = []
        frappe = SimpleNamespace(local=SimpleNamespace(site="isolated.local"), session=SimpleNamespace(user="Administrator"),
                                 db=SimpleNamespace(exists=lambda doctype, filters: "existing" if doctype == "Custom DocPerm" else False),
                                 get_doc=lambda values: SimpleNamespace(insert=lambda **kw: inserted.append(values)), clear_cache=Mock())
        with patch.dict(sys.modules, {"frappe": frappe, "frappe.permissions": SimpleNamespace(setup_custom_perms=Mock())}):
            with self.assertRaisesRegex(ValueError, "existing permission"):
                fixture.apply("isolated.local")
        self.assertEqual(inserted, [])

    def test_existing_role_cannot_gain_new_rights(self):
        fixture = load("fixture")
        inserted = []
        frappe = SimpleNamespace(local=SimpleNamespace(site="isolated.local"), session=SimpleNamespace(user="Administrator"),
                                 db=SimpleNamespace(exists=lambda doctype, filters: doctype == "Role"),
                                 get_doc=lambda values: SimpleNamespace(insert=lambda **kw: inserted.append(values)), clear_cache=Mock())
        setup = Mock()
        with patch.dict(sys.modules, {"frappe": frappe, "frappe.permissions": SimpleNamespace(setup_custom_perms=setup)}):
            with self.assertRaisesRegex(ValueError, "existing role"):
                fixture.apply("isolated.local")
        self.assertEqual(inserted, [])
        setup.assert_not_called()

    def test_existing_profile_is_not_overwritten(self):
        fixture = load("fixture")
        inserted = []
        frappe = SimpleNamespace(local=SimpleNamespace(site="isolated.local"), session=SimpleNamespace(user="Administrator"),
                                 db=SimpleNamespace(exists=lambda doctype, filters: doctype == "Role Profile"),
                                 get_doc=lambda values: SimpleNamespace(insert=lambda **kw: inserted.append(values)), clear_cache=Mock())
        with patch.dict(sys.modules, {"frappe": frappe, "frappe.permissions": SimpleNamespace(setup_custom_perms=Mock())}):
            with self.assertRaisesRegex(ValueError, "existing profile"):
                fixture.apply("isolated.local")
        self.assertEqual(inserted, [])
