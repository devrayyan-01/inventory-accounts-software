import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import launcher_admin


class CompanyDirectoryTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        defaults = self.root / "deploy/launcher"
        defaults.mkdir(parents=True)
        self.original = [{"name": "Company A", "host": "company-a.localhost"}]
        (defaults / "companies.json").write_text(json.dumps(self.original), encoding="utf-8")
        self.directory = self.root / ".local/launcher/companies.json"

    def test_publishes_after_site_readiness_and_preserves_previous_companies(self):
        def check_login(host):
            self.assertFalse(self.directory.exists())
            self.assertEqual(host, "company-wholesale.localhost")

        with patch.object(launcher_admin, "create_company_site", return_value=0) as create:
            with patch.object(launcher_admin, "check_login", side_effect=check_login):
                company = launcher_admin.create_company(self.root, "Wholesale & Co.", "wholesale", "fixture-password")
        create.assert_called_once_with(self.root, "company-wholesale.localhost", "fixture-password")
        self.assertEqual(json.loads(self.directory.read_text()), [*self.original, company])

    def test_does_not_publish_unready_site(self):
        with patch.object(launcher_admin, "create_company_site", return_value=1):
            with self.assertRaises(launcher_admin.ProvisioningError):
                launcher_admin.create_company(self.root, "Wholesale", "wholesale", "fixture-password")
        self.assertFalse(self.directory.exists())

    def test_preserves_directory_if_login_is_unavailable(self):
        self.directory.parent.mkdir(parents=True)
        original = json.dumps(self.original)
        self.directory.write_text(original, encoding="utf-8")
        with patch.object(launcher_admin, "create_company_site", return_value=0):
            with patch.object(launcher_admin, "check_login", side_effect=OSError):
                with self.assertRaises(OSError):
                    launcher_admin.create_company(self.root, "Wholesale", "wholesale", "fixture-password")
        self.assertEqual(self.directory.read_text(encoding="utf-8"), original)
        self.assertEqual(list(self.directory.parent.iterdir()), [self.directory])

    def test_retries_publication_without_recreating_site(self):
        host = "company-wholesale.localhost"
        password = self.root / ".local/dev" / f"{host}.admin_password"
        password.parent.mkdir(parents=True)
        password.write_text("fixture-password", encoding="utf-8")
        with patch.object(launcher_admin, "create_company_site", return_value=0) as create:
            with patch.object(launcher_admin, "check_login", side_effect=OSError):
                with self.assertRaises(OSError):
                    launcher_admin.create_company(self.root, "Wholesale", "wholesale", "fixture-password")
            with patch.object(launcher_admin, "check_login"):
                with self.assertRaises(ValueError):
                    launcher_admin.create_company(self.root, "Wholesale", "wholesale", "different-password")
                company = launcher_admin.create_company(self.root, "Wholesale", "wholesale", "fixture-password")
        create.assert_called_once()
        self.assertEqual(json.loads(self.directory.read_text()), [*self.original, company])

    def test_declines_existing_address_and_invalid_slug_before_provisioning(self):
        with patch.object(launcher_admin, "create_company_site") as create:
            for slug in ("a", "../wholesale", "wholesale.localhost", " bad"):
                with self.subTest(slug=slug), self.assertRaises(ValueError):
                    launcher_admin.create_company(self.root, "Wholesale", slug, "fixture-password")
            create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
