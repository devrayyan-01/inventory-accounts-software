import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


APP = Path(__file__).resolve().parents[1] / "apps/distribution_suite/distribution_suite"


class CompanyBrandingTests(unittest.TestCase):
    def setUp(self):
        self.scope = SimpleNamespace(get_current_company=lambda: None)
        frappe = SimpleNamespace(whitelist=lambda **options: lambda method: method)
        specs = importlib.util.spec_from_file_location("company_branding", APP / "company_branding.py")
        self.branding = importlib.util.module_from_spec(specs)
        modules = patch.dict(sys.modules, {"frappe": frappe, "distribution_suite.company_scope": self.scope})
        modules.start()
        self.addCleanup(modules.stop)
        specs.loader.exec_module(self.branding)

    def test_uses_the_current_company_mark_and_label(self):
        self.scope.get_current_company = lambda: {"name": "Trade & Co", "company_logo": "/files/Trade%20Mark.png"}
        self.assertEqual(self.branding.get_company_splash_brand(), {
            "name": "Trade &amp; Co", "logo": "/files/Trade%20Mark.png",
        })

    def test_missing_company_has_neutral_label_and_empty_logo(self):
        self.assertEqual(self.branding.get_company_splash_brand(), {"name": "ERP System", "logo": None})

    def test_no_private_external_or_ambiguous_file_paths_can_be_used(self):
        for value in (None, "/private/files/mark.png", "https://example.com/mark.png",
                      "//example.com/mark.png", "/files/%2e%2e%2fmark.png", "/files/sub/mark.png",
                      "/files/%255Cmark.png", "/files/mark.png?company=other"):
            with self.subTest(value=value):
                self.scope.get_current_company = lambda: {"name": "Company", "company_logo": value}
                self.assertIsNone(self.branding.get_company_splash_brand()["logo"])

    def test_splash_values_are_safe_in_the_native_login_template_literal(self):
        self.scope.get_current_company = lambda: {
            "name": "` ${label} </script> \\",
            "company_logo": "/files/mark-`-${x}.png",
        }
        brand = self.branding.get_company_splash_brand()
        self.assertEqual(brand["name"], "&#96; &#36;{label} &lt;/script&gt; &#92;")
        self.assertEqual(brand["logo"], "/files/mark-%60-%24%7Bx%7D.png")


if __name__ == "__main__":
    unittest.main()
