"""Current company resolution stays explicit on multi-company sites."""
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "apps/distribution_suite/distribution_suite/company_scope.py"
sys.path.insert(0, str(SOURCE.parents[1]))


class FakeDB:
    def __init__(self, companies):
        self.companies = companies

    def get_value(self, doctype, name, fields, as_dict=False):
        assert doctype == "Company" and as_dict
        company = self.companies.get(name)
        return dict(company) if company else None

    def get_all(self, doctype, filters, fields, limit_page_length):
        assert doctype == "Company" and filters == {"is_group": 0} and limit_page_length == 2
        return [dict(c) for c in self.companies.values() if not c["is_group"]][:2]

    def escape(self, value):
        return "'" + value.replace("'", "''") + "'"


class CompanyScopeTests(unittest.TestCase):
    def load(self, companies, configured=None, default=None, creation=False):
        conf = {"distribution_company": configured, "distribution_limit_company_creation": creation}
        frappe = SimpleNamespace(
            conf=conf, db=FakeDB(companies),
            get_all=FakeDB(companies).get_all,
            defaults=SimpleNamespace(get_user_default=lambda key: default if key == "Company" else None),
            whitelist=lambda: lambda fn: fn,
            has_permission=lambda *args, **kwargs: True,
            PermissionError=PermissionError,
            throw=lambda message, exc=None: (_ for _ in ()).throw((exc or RuntimeError)(message)),
        )
        with patch.dict(sys.modules, {"frappe": frappe}):
            methods = runpy.run_path(str(SOURCE))
        return methods, frappe

    def test_ambiguous_multi_company_site_does_not_choose_first(self):
        methods, _ = self.load({"A": {"name": "A", "is_group": 0, "company_logo": None},
                                "company 1": {"name": "company 1", "is_group": 0, "company_logo": None}})
        self.assertIsNone(methods["get_current_company"]())
        with self.assertRaises(PermissionError):
            methods["require_current_company"]("A")

    def test_configured_company_takes_precedence_and_invalid_configuration_fails_closed(self):
        companies = {name: {"name": name, "is_group": 0, "company_logo": None} for name in ("A", "company 1")}
        methods, _ = self.load(companies, configured="A", default="company 1")
        self.assertEqual(methods["get_current_company"]()["name"], "A")
        self.assertEqual(methods["require_current_company"]("A"), "A")
        with self.assertRaises(PermissionError):
            methods["require_current_company"]("company 1")
        methods, _ = self.load(companies, configured="Missing", default="company 1")
        self.assertIsNone(methods["get_current_company"]())

    def test_mutable_default_cannot_select_between_companies(self):
        companies = {name: {"name": name, "is_group": 0, "company_logo": None} for name in ("A", "company 1")}
        methods, _ = self.load(companies, default="company 1")
        self.assertIsNone(methods["get_current_company"]())
        with self.assertRaises(PermissionError):
            methods["require_current_company"]("company 1")
        methods, _ = self.load({"A": companies["A"]}, default="Missing")
        self.assertEqual(methods["get_current_company"]()["name"], "A")

    def test_required_company_checks_native_company_read(self):
        methods, frappe = self.load({"A": {"name": "A", "is_group": 0, "company_logo": None}})
        frappe.has_permission = lambda *args, **kwargs: False
        with self.assertRaises(PermissionError):
            methods["require_current_company"]("A")

    def test_explicit_site_company_limits_company_list_and_record_access(self):
        companies = {name: {"name": name, "is_group": 0, "company_logo": None} for name in ("A", "B")}
        methods, _ = self.load(companies, configured="A")
        self.assertEqual(methods["company_query_condition"]("member@example.invalid", doctype="Company"), "`tabCompany`.`name` = 'A'")
        self.assertTrue(methods["company_has_permission"](SimpleNamespace(name="A"), ptype="read", user="member@example.invalid", debug=False))
        self.assertFalse(methods["company_has_permission"](SimpleNamespace(name="B"), ptype="write", user="member@example.invalid", debug=False))
        self.assertTrue(methods["company_has_permission"](SimpleNamespace(name="B"), ptype="create", user="member@example.invalid", debug=False))
        methods, _ = self.load(companies)
        self.assertIsNone(methods["company_query_condition"]("member@example.invalid", doctype="Company"))
        self.assertTrue(methods["company_has_permission"](SimpleNamespace(name="B"), ptype="read", user="member@example.invalid", debug=False))
        methods, _ = self.load(companies, configured="Missing")
        self.assertEqual(methods["company_query_condition"]("member@example.invalid", doctype="Company"), "1=0")
        self.assertFalse(methods["company_has_permission"](SimpleNamespace(name="A"), ptype="read", user="member@example.invalid", debug=False))

    def test_company_hooks_keep_existing_realtime_notifications(self):
        hooks = runpy.run_path(str(SOURCE.with_name("hooks.py")))
        self.assertEqual(hooks["doc_events"]["Company"]["before_insert"],
                         "distribution_suite.company_scope.prevent_extra_company")
        self.assertIn("on_update", hooks["doc_events"]["*"])
        self.assertEqual(hooks["permission_query_conditions"]["Company"],
                         "distribution_suite.company_scope.company_query_condition")
        self.assertEqual(hooks["has_permission"]["Company"],
                         "distribution_suite.company_scope.company_has_permission")

    def test_navigation_company_settings_links_to_current_form(self):
        nav = runpy.run_path(str(SOURCE.with_name("navigation.py")))
        boot = {"setup_complete": 1, "user": {"can_read": ["Company"]}, "module_sidebars": {},
                "allowed_reports": {}, "app_data": [], "distribution_current_company": "A & B"}
        nav["configure_navigation"](boot)
        item = boot["module_sidebars"]["System Administration"]["items"][0]
        self.assertEqual((item["link_type"], item["url"]), ("URL", "/desk/company/A%20%26%20B"))
        unresolved = {"setup_complete": 1, "user": {"can_read": ["Company"]}, "module_sidebars": {},
                      "allowed_reports": {}, "app_data": [], "distribution_current_company": None}
        nav["configure_navigation"](unresolved)
        self.assertNotIn("System Administration", unresolved["module_sidebars"])

    def test_boot_advertises_only_readable_current_company(self):
        methods, frappe = self.load({"A": {"name": "A", "is_group": 0, "company_logo": None}})
        from importlib.util import spec_from_file_location, module_from_spec
        spec = spec_from_file_location("distribution_suite.company_scope", SOURCE)
        module = module_from_spec(spec)
        with patch.dict(sys.modules, {"frappe": frappe, "distribution_suite.company_scope": module}):
            spec.loader.exec_module(module)
            branding = runpy.run_path(str(SOURCE.with_name("branding.py")))
            boot = {"setup_complete": 1, "user": {"can_read": ["Company"]}, "module_sidebars": {},
                    "allowed_reports": {}, "app_data": []}
            branding["extend_bootinfo"](boot)
            self.assertEqual(boot["distribution_current_company"], "A")
            frappe.has_permission = lambda *args, **kwargs: False
            boot = {"setup_complete": 1, "user": {"can_read": ["Company"]}, "module_sidebars": {},
                    "allowed_reports": {}, "app_data": []}
            branding["extend_bootinfo"](boot)
            self.assertIsNone(boot["distribution_current_company"])

    def test_company_info_obeys_document_read_permission(self):
        methods, frappe = self.load({"A": {"name": "A", "is_group": 0, "company_logo": "/files/logo.png"}})
        self.assertEqual(methods["get_current_company_info"](), {"name": "A", "company_logo": "/files/logo.png"})
        frappe.has_permission = lambda *args, **kwargs: False
        with self.assertRaises(PermissionError):
            methods["get_current_company_info"]()

    def test_creation_guard_requires_site_opt_in(self):
        companies = {"A": {"name": "A", "is_group": 0, "company_logo": None}}
        methods, _ = self.load(companies)
        methods["prevent_extra_company"](SimpleNamespace(name="B"))
        methods, _ = self.load(companies, creation=True)
        with self.assertRaises(PermissionError):
            methods["prevent_extra_company"](SimpleNamespace(name="B"))
        methods, _ = self.load({}, creation=True)
        methods["prevent_extra_company"](SimpleNamespace(name="A"))


if __name__ == "__main__":
    unittest.main()
