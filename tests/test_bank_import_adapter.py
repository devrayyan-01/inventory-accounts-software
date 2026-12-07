"""Import rows remain atomic when native Bank Transaction submit fails."""

import runpy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "apps/distribution_suite/distribution_suite/distribution/bank_import.py"


class FakeDB:
    def __init__(self):
        self.rows = []
        self.snapshots = {}

    def savepoint(self, name):
        self.snapshots[name] = list(self.rows)

    def rollback(self, *, save_point):
        self.rows = list(self.snapshots[save_point])


class BankImportAdapterTests(unittest.TestCase):
    def test_submit_failure_leaves_no_draft_and_next_row_succeeds(self):
        db = FakeDB()
        permissions = []
        errors = []

        class Transaction:
            def __init__(self):
                self.fields = {}

            def update(self, values):
                self.fields.update(values)

            @property
            def date(self):
                return self.fields.get("date")

            @date.setter
            def date(self, value):
                self.fields["date"] = value

            @property
            def bank_account(self):
                return self.fields.get("bank_account")

            @bank_account.setter
            def bank_account(self, value):
                self.fields["bank_account"] = value

            def insert(self):
                db.rows.append(self.fields)

            def submit(self):
                if self.fields["description"] == "FAIL":
                    raise ValueError("synthetic submit failure")
                self.fields["docstatus"] = 1

        frappe = SimpleNamespace(
            db=db,
            whitelist=lambda **kwargs: lambda fn: fn,
            has_permission=lambda *args, **kwargs: permissions.append((args, kwargs)),
            get_doc=lambda values: Transaction(),
            log_error=lambda message: errors.append(message),
        )
        mapping = SimpleNamespace(get_header_mapping=lambda columns, bank: {"date": 1, "withdrawal": 2, "description": 3})
        modules = {
            "frappe": frappe,
            "frappe.utils": SimpleNamespace(getdate=lambda date: date),
            "frappe.utils.dateutils": SimpleNamespace(parse_date=lambda date: date),
            "erpnext.accounts.doctype.bank_transaction.bank_transaction_upload": mapping,
        }
        with patch.dict(sys.modules, modules):
            create = runpy.run_path(str(SOURCE))["create_bank_entries"]
            result = create("[]", '[["2026-11-20", "10", "FAIL"], ["2026-11-20", "20", "OK"]]', "BANK")
        self.assertEqual(result, {"success": 1, "errors": 1})
        self.assertEqual(db.rows, [{"date": "2026-11-20", "withdrawal": "20", "description": "OK", "bank_account": "BANK", "docstatus": 1}])
        self.assertEqual(len(errors), 1)
        self.assertEqual(permissions[0][0][:2], ("Bank Transaction", "create"))


if __name__ == "__main__":
    unittest.main()
