"""Outbound business policy guards, isolated from Frappe runtime."""

import runpy
import sys
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "apps/distribution_suite/distribution_suite/distribution/policy.py"


class FakeDB:
    def get_value(self, doctype, name, field):
        if doctype == "Item" and field == "has_batch_no":
            return 1
        if doctype == "Batch" and field == "expiry_date":
            return {"EARLY": date(2026, 12, 1), "LATE": date(2027, 5, 1), "NOEXPIRY": None}[name]
        if doctype == "Warehouse" and field == "company":
            return "Company" if name == "Quarantine" else None
        raise AssertionError((doctype, name, field))


class PolicyTests(unittest.TestCase):
    def load(self, config):
        frappe = SimpleNamespace(
            conf=config,
            db=FakeDB(),
            get_doc=lambda doctype, name: SimpleNamespace(entries=[SimpleNamespace(batch_no="EARLY", warehouse="Saleable")]),
            throw=lambda message: (_ for _ in ()).throw(ValueError(message)),
        )
        utils = SimpleNamespace(getdate=lambda value: value if isinstance(value, date) else date.fromisoformat(value))
        with patch.dict(sys.modules, {"frappe": frappe, "frappe.utils": utils}):
            methods = runpy.run_path(str(SOURCE))
        return methods["validate_outbound"], frappe

    def doc(self, *, batch="EARLY", warehouse="Saleable", doctype="Delivery Note", update_stock=1, is_return=0):
        return SimpleNamespace(doctype=doctype, company="Company", update_stock=update_stock, is_return=is_return, posting_date="2026-11-20", items=[SimpleNamespace(item_code="ITEM", warehouse=warehouse, batch_no=batch, serial_and_batch_bundle=None)])

    def test_neutral_policy_preserves_native_flow(self):
        validate, _ = self.load({})
        validate(self.doc())

    def test_minimum_remaining_shelf_life_blocks_short_or_missing_expiry(self):
        validate, _ = self.load({"distribution_minimum_remaining_shelf_life_days": 30})
        with self.assertRaisesRegex(ValueError, "remaining shelf life"):
            validate(self.doc())
        with self.assertRaisesRegex(ValueError, "expiry date"):
            validate(self.doc(batch="NOEXPIRY"))
        validate(self.doc(batch="LATE"))

    def test_quarantine_source_is_blocked(self):
        validate, _ = self.load({"distribution_quarantine_warehouses": ["Quarantine"]})
        with self.assertRaisesRegex(ValueError, "quarantine warehouse"):
            validate(self.doc(warehouse="Quarantine"))
        validate(self.doc())

    def test_bundle_allocation_is_validated(self):
        validate, frappe = self.load({"distribution_minimum_remaining_shelf_life_days": 30})
        doc = self.doc(batch=None)
        doc.items[0].serial_and_batch_bundle = "BUNDLE"
        with self.assertRaisesRegex(ValueError, "remaining shelf life"):
            validate(doc)
        validate, frappe = self.load({"distribution_quarantine_warehouses": ["Quarantine"]})
        frappe.get_doc = lambda doctype, name: SimpleNamespace(entries=[SimpleNamespace(batch_no="LATE", warehouse="Quarantine")])
        with self.assertRaisesRegex(ValueError, "quarantine warehouse"):
            validate(doc)

    def test_non_stock_invoice_and_inbound_return_are_exempt(self):
        validate, _ = self.load({"distribution_minimum_remaining_shelf_life_days": 30, "distribution_quarantine_warehouses": ["Quarantine"]})
        validate(self.doc(doctype="Sales Invoice", update_stock=0, warehouse="Quarantine"))
        validate(self.doc(is_return=1, warehouse="Quarantine"))

    def test_invalid_policy_fails_closed(self):
        validate, _ = self.load({"distribution_minimum_remaining_shelf_life_days": -1})
        with self.assertRaisesRegex(ValueError, "configuration"):
            validate(self.doc())
        validate, _ = self.load({"distribution_quarantine_warehouses": ["Misspelled"]})
        with self.assertRaisesRegex(ValueError, "configuration"):
            validate(self.doc())


if __name__ == "__main__":
    unittest.main()
