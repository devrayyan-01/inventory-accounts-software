import copy
import csv
import importlib.util
from pathlib import Path
import re
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


APP = Path(__file__).resolve().parents[1] / "apps/distribution_suite/distribution_suite"


class DeskBrandingTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.dict(sys.modules, {"frappe": SimpleNamespace(conf={})})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_company_theme_is_site_scoped_and_validated(self):
        extend = runpy.run_path(str(APP / 'branding.py'))['extend_bootinfo']
        for configured, expected in [('savtech', 'savtech'), ('orange', 'orange'), ('unknown', None), (None, None)]:
            with patch.dict(sys.modules, {'frappe': SimpleNamespace(conf={'distribution_default_colour': configured})}):
                boot = {}
                extend(boot)
                self.assertEqual(boot.get('distribution_default_colour'), expected)

    def test_onboarding_title_metadata_update_is_guarded_and_idempotent(self):
        hooks = runpy.run_path(str(APP / "hooks.py"))
        self.assertEqual(hooks["after_install"], "distribution_suite.branding.apply_terminology_metadata")
        self.assertEqual(hooks["after_migrate"], "distribution_suite.branding.apply_terminology_metadata")
        branding = runpy.run_path(str(APP / "branding.py"))
        update = branding["apply_terminology_metadata"]
        db = SimpleNamespace(get_value=Mock(return_value="Keep track of your stock"), set_value=Mock(), set_single_value=Mock(), commit=Mock())
        clear_document_cache = Mock()
        with patch.dict(sys.modules, {"frappe": SimpleNamespace(db=db, clear_document_cache=clear_document_cache,
                        get_meta=Mock(return_value=SimpleNamespace(has_field=lambda field: True)), clear_cache=Mock())}):
            update()
            db.set_value.assert_called_once_with("Module Onboarding", "Stock Onboarding", "title", "Keep track of your inventory")
            clear_document_cache.assert_any_call("Module Onboarding", "Stock Onboarding")
            db.set_single_value.assert_any_call("Website Settings", "app_name", "ERP System")
            db.set_single_value.assert_any_call("System Settings", "enable_onboarding", 0)
            db.commit.assert_not_called()
            db.get_value.return_value = "Keep track of your inventory"
            update()
            db.get_value.return_value = "Custom title"
            update()
            db.get_value.return_value = None
            update()
        db.set_value.assert_called_once()
        self.assertEqual(sum(c.args == ("Module Onboarding", "Stock Onboarding") for c in clear_document_cache.call_args_list), 1)

    def test_registered_hook_preserves_filtered_navigation_and_other_boot_data(self):
        hooks = runpy.run_path(str(APP / "hooks.py"))
        hook = hooks.get("extend_bootinfo")
        self.assertIsNotNone(hook, "Desk branding must be registered with extend_bootinfo")
        module_name, function_name = hook.rsplit(".", 1)
        module_path = APP.parent / Path(*module_name.split(".")).with_suffix(".py")
        spec = importlib.util.spec_from_file_location(module_name, module_path)
        branding = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(branding)
        extend_bootinfo = getattr(branding, function_name)

        bootinfo = {
            "app_data": [
                {
                    "app_name": "erpnext",
                    "app_title": "ERPNext",
                    "on_apps_screen": True,
                    "sequence_id": 10,
                    "app_route": "/desk",
                    "desk_route": "",
                    "app_logo_url": "/assets/erpnext/images/erpnext-logo.svg",
                    "dock": [{"type": "Sidebar", "name": "Accounts"}],
                },
                {
                    "app_name": "frappe",
                    "app_title": "Framework",
                    "on_apps_screen": False,
                    "sequence_id": 1000,
                    "app_route": "",
                    "desk_route": "",
                    "app_logo_url": "/assets/frappe/images/frappe-framework-logo.svg",
                    "dock": [],
                },
                {"app_name": "another_app", "app_title": "ERPNext"},
            ],
            "user": {"name": "restricted@example.invalid", "can_read": ["Item"]},
            "module_app": {"accounts": "erpnext", "core": "frappe"},
            "versions": {"frappe": "16", "erpnext": "16"},
        }
        expected = copy.deepcopy(bootinfo)
        expected["app_data"][0]["app_title"] = "ERP System"
        expected["app_data"][0]["app_logo_url"] = "/assets/distribution_suite/images/erp-system.svg"
        expected["app_data"][1]["app_title"] = "System Administration"

        extend_bootinfo(bootinfo=bootinfo)
        self.assertEqual(bootinfo, expected)
        extend_bootinfo(bootinfo=bootinfo)
        self.assertEqual(bootinfo, expected)

        for empty_bootinfo in ({}, {"app_data": []}):
            with self.subTest(empty_bootinfo=empty_bootinfo):
                expected_empty = copy.deepcopy(empty_bootinfo)
                extend_bootinfo(bootinfo=empty_bootinfo)
                self.assertEqual(empty_bootinfo, expected_empty)

    def test_native_english_catalog_uses_inventory_and_erp_system_labels(self):
        catalog = APP / "translations/en.csv"
        with catalog.open(encoding="utf-8", newline="") as source:
            translations = {row[0]: row[1] for row in csv.reader(source)}
        for source, label in {
            "Stock": "Inventory",
            "Stock Entry": "Inventory Movement",
            "Stock Balance": "Inventory Balance",
            "Stock Ledger": "Inventory Ledger",
            "Stock Reconciliation": "Inventory Reconciliation",
            "ERPNext": "ERP System",
            "Framework": "System Administration",
            "Buying": "Purchases",
            "Selling": "Sales",
            "Keep track of your stock": "Keep track of your inventory",
            "Stock Onboarding": "Inventory Onboarding",
            "Check your stock levels": "Check your inventory levels",
        }.items():
            with self.subTest(source=source):
                self.assertEqual(translations[source], label)
        self.assertNotIn("Capital Stock", translations)
        self.assertNotIn("Stockholder", translations)
        self.assertNotIn("Sub-domain provided by erpnext.com", translations)
        self.assertFalse(any('doctype == "Stock Entry"' in source for source in translations))
        self.assertFalse(any('sender=ERPNext' in source for source in translations))
        for source, label in translations.items():
            with self.subTest(source=source[:80]):
                self.assertEqual(re.findall(r"https?://[^\s\"<>]+", source), re.findall(r"https?://[^\s\"<>]+", label))
                self.assertEqual(re.findall(r"\berpnext\.com\b", source, flags=re.I), re.findall(r"\berpnext\.com\b", label, flags=re.I))
                self.assertEqual(re.findall(r"\{[0-9]+\}", source), re.findall(r"\{[0-9]+\}", label))
                self.assertNotRegex(label, r"\ba inventory\b")
                self.assertNotRegex(label, r"\ba ERP System\b")


if __name__ == "__main__":
    unittest.main()
