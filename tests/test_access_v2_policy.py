"""Provider-bounded v2 profile decisions; no live role fixture is installed."""

import importlib
import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/distribution_suite"))
policy = importlib.import_module("distribution_suite.access.v2_policy")


class ProfilePolicyTests(unittest.TestCase):
    def test_company_admin_assigns_only_provider_allowed_staff_profile(self):
        allowed = frozenset({"Distribution Sales Profile", "Distribution Inventory Profile"})
        self.assertEqual(policy.role_for_assignment("Distribution Company Admin Profile",
                                                   "Distribution Sales Profile", allowed), "Distribution Sales")
        with self.assertRaises(PermissionError):
            policy.role_for_assignment("Distribution Company Admin Profile", "Distribution Sales Cost Profile", allowed)
        with self.assertRaises(PermissionError):
            policy.role_for_assignment("Distribution Sales Profile", "Distribution Inventory Profile", allowed)
        with self.assertRaises(PermissionError):
            policy.role_for_assignment("Distribution Company Admin Profile", "Distribution Company Admin Profile", allowed)

    def test_raw_roles_unknown_profiles_and_missing_entitlement_fail_closed(self):
        for requested in (["System Manager"], "System Manager", "Distribution Unknown Profile"):
            with self.subTest(requested=requested), self.assertRaises(PermissionError):
                policy.role_for_assignment("Distribution Company Admin Profile", requested,
                                           frozenset({"Distribution Sales Profile"}))
        with self.assertRaises(PermissionError):
            policy.role_for_assignment("Distribution Company Admin Profile", "Distribution Sales Profile", None)

    def test_cost_variants_need_explicit_provider_entitlement(self):
        default = frozenset({"Distribution Sales Profile", "Distribution Inventory Profile"})
        self.assertFalse(policy.cost_access_approved("Distribution Sales Profile", default))
        self.assertFalse(policy.cost_access_approved("Distribution Inventory Profile", default))
        self.assertFalse(policy.cost_access_approved("Distribution Sales Cost Profile", default))
        self.assertTrue(policy.cost_access_approved("Distribution Sales Cost Profile", default |
                                                    {"Distribution Sales Cost Profile"}))
        self.assertTrue(policy.cost_access_approved("Distribution Company Admin Profile",
                                                    {"Distribution Company Admin Profile"}))
        self.assertTrue(policy.cost_access_approved("Distribution Accounts Profile",
                                                    {"Distribution Accounts Profile"}))

    def test_unverified_cost_surfaces_are_denied_to_default_members(self):
        allowed = {"Distribution Sales Profile", "Distribution Inventory Profile"}
        for surface in ("erpnext.stock.get_item_details.get_item_details",
                        "erpnext.stock.get_item_details.get_valuation_rate",
                        "erpnext.stock.utils.get_stock_balance",
                        "Stock Balance", "Gross Profit", "custom-print"):
            with self.subTest(surface=surface):
                self.assertFalse(policy.can_use_cost_surface("Distribution Sales Profile", allowed, surface))
                self.assertFalse(policy.can_use_cost_surface("Distribution Inventory Profile", allowed, surface))
        self.assertTrue(policy.can_use_cost_surface("Distribution Sales Cost Profile",
                                                   allowed | {"Distribution Sales Cost Profile"}, "Gross Profit"))

    def test_cost_field_candidates_exist_at_native_level_zero(self):
        for doctype, fields in policy.COST_FIELD_CANDIDATES.items():
            file = next((ROOT / ".vendor/erpnext/erpnext").glob(
                f"**/doctype/{doctype.lower().replace(' ', '_')}/{doctype.lower().replace(' ', '_')}.json"))
            native = {row["fieldname"]: row.get("permlevel", 0) for row in json.loads(file.read_text(encoding="utf-8"))["fields"]
                      if row.get("fieldname")}
            for field in fields:
                with self.subTest(doctype=doctype, field=field):
                    self.assertEqual(native[field], 0)


if __name__ == "__main__":
    unittest.main()
