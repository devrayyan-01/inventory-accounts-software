import copy
import importlib.util
from pathlib import Path
import runpy
import unittest


APP = Path(__file__).resolve().parents[1] / "apps/distribution_suite/distribution_suite"


class DeskBrandingTests(unittest.TestCase):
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
        expected["app_data"][0]["app_title"] = "ERP"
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


if __name__ == "__main__":
    unittest.main()
