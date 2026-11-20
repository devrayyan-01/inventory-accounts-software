"""Bank statement ID guard against a fake transactional MariaDB connection."""

import runpy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "apps/distribution_suite/distribution_suite/distribution/bank_import.py"


class Callbacks:
    def __init__(self):
        self.items = []

    def add(self, fn):
        self.items.append(fn)

    def run(self):
        for fn in self.items:
            fn()
        self.items.clear()


class FakeDB:
    cur_db_name = "acceptance_db"

    def __init__(self):
        self.after_commit = Callbacks()
        self.after_rollback = Callbacks()
        self.sql_calls = []
        self.lock_result = 1
        self.existing = None

    def sql(self, query, values):
        self.sql_calls.append((query, values))
        if "GET_LOCK" in query:
            return [(self.lock_result,)]
        if "RELEASE_LOCK" in query:
            return [(1,)]
        raise AssertionError(query)

    def get_value(self, doctype, filters, field, *, for_update=False):
        if doctype == "Bank Account":
            assert field == "name" and not for_update
            return {"Bank A": "Bank A", "bank a": "Bank A", "Bank B": "Bank B"}.get(filters)
        assert doctype == "Bank Transaction" and field == "name" and for_update
        self.filters = filters
        return self.existing


class BankImportTests(unittest.TestCase):
    def load(self):
        db = FakeDB()
        frappe = SimpleNamespace(db=db, local=SimpleNamespace(), whitelist=lambda **kwargs: lambda fn: fn,
                                 throw=lambda message: (_ for _ in ()).throw(ValueError(message)))
        with patch.dict(sys.modules, {"frappe": frappe}):
            guard = runpy.run_path(str(SOURCE))["reject_duplicate_transaction"]
        return guard, db, frappe

    def document(self, identifier="  AB   123  ", account="Bank A", name="BT-NEW"):
        return SimpleNamespace(transaction_id=identifier, bank_account=account, name=name)

    def test_normalizes_id_and_rejects_non_cancelled_duplicate(self):
        guard, db, _ = self.load()
        db.existing = "BT-OLD"
        doc = self.document()
        with self.assertRaisesRegex(ValueError, "already exists"):
            guard(doc)
        self.assertEqual(doc.transaction_id, "AB   123")
        self.assertEqual(db.filters["bank_account"], "Bank A")
        self.assertEqual(db.filters["transaction_id"], "AB   123")
        self.assertEqual(db.filters["docstatus"], ("!=", 2))
        self.assertEqual(db.filters["name"], ("!=", "BT-NEW"))
        self.assertEqual(len([q for q, _ in db.sql_calls if "GET_LOCK" in q]), 1)
        db.after_rollback.run()
        self.assertEqual(len([q for q, _ in db.sql_calls if "RELEASE_LOCK" in q]), 1)

    def test_distinct_accounts_have_distinct_locks_but_ids_share_bank_lock(self):
        guard, db, _ = self.load()
        guard(self.document(account="Bank A"))
        guard(self.document(account="Bank B"))
        guard(self.document(identifier="AB 124"))
        guard(self.document(account="bank a", identifier="ab 123"))
        keys = [values[0] for query, values in db.sql_calls if "GET_LOCK" in query]
        self.assertEqual(len(set(keys)), 2)
        guard(self.document(identifier=" \t "))
        self.assertEqual(len([q for q, _ in db.sql_calls if "GET_LOCK" in q]), 2)
        db.after_commit.run()
        self.assertEqual(len([q for q, _ in db.sql_calls if "RELEASE_LOCK" in q]), 2)

    def test_reuses_same_lock_in_one_transaction_and_fails_closed_on_timeout(self):
        guard, db, _ = self.load()
        guard(self.document())
        guard(self.document(name="BT-OTHER"))
        self.assertEqual(len([q for q, _ in db.sql_calls if "GET_LOCK" in q]), 1)
        db.after_rollback.run()
        db.lock_result = 0
        with self.assertRaisesRegex(ValueError, "lock"):
            guard(self.document())

    def test_id_requires_bank_account(self):
        guard, db, _ = self.load()
        with self.assertRaisesRegex(ValueError, "bank account"):
            guard(self.document(account=None))
        self.assertEqual(db.sql_calls, [])

    def test_new_document_without_name_omits_name_filter(self):
        guard, db, _ = self.load()
        guard(self.document(name=None))
        self.assertNotIn("name", db.filters)


if __name__ == "__main__":
    unittest.main()
