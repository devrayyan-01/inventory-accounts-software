"""Server report entrypoints must carry the configured company into every execution."""
import importlib.util
import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "apps/distribution_suite/distribution_suite/report_scope.py"


class ReportScopeTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.queued = []
        self.form = {}
        self.configured = "Savtech"
        self.permission = True
        self.snapshots = {}
        self.frappe = SimpleNamespace(
            conf={"distribution_company": "Savtech"},
            session=SimpleNamespace(user="member@example.invalid"),
            local=SimpleNamespace(form_dict=self.form),
            flags=SimpleNamespace(in_test=False),
            PermissionError=PermissionError,
            DoesNotExistError=LookupError,
            whitelist=lambda: lambda fn: fn,
            read_only=lambda: lambda fn: fn,
            permissions=SimpleNamespace(can_export=lambda *args, **kwargs: None),
            throw=lambda message, exc=None: (_ for _ in ()).throw((exc or RuntimeError)(message)),
            _dict=lambda value: SimpleDict(value),
            parse_json=json.loads,
            get_cached_value=lambda doctype, name, field: "member@example.invalid" if doctype == "User" else "Sales Invoice",
            db=SimpleNamespace(get_value=self.get_value, escape=lambda value: "'" + value.replace("'", "''") + "'"),
            get_doc=lambda doctype, name: self.snapshots[name],
            enqueue=lambda path, **kwargs: self.queued.append((path, kwargs)),
            msgprint=lambda *args, **kwargs: None,
        )
        self.native = SimpleNamespace(
            get_report_doc=lambda name: self.check_permission(name),
            run=lambda name, filters=None, **kwargs: self.calls.append(("run", name, filters, kwargs)) or filters,
            _export_query=lambda params, csv, populate_response=True: self.calls.append(("export", params.filters, populate_response)) or params.filters,
        )
        self.native.clean_params = lambda params: None
        self.native.parse_json = lambda params: None
        self.utils = SimpleNamespace(
            pop_csv_params=lambda params: {},
            send_report_email=lambda *args, **kwargs: self.calls.append(("email", args)),
        )
        self.company = SimpleNamespace(require_current_company=self.require_company)
        self.prepared = SimpleNamespace(
            make_prepared_report=lambda name, filters=None: self.calls.append(("prepare", name, filters)) or filters,
            get_reports_in_queued_state=lambda name, filters: self.calls.append(("queued", name, filters)) or filters,
        )
        spec = importlib.util.spec_from_file_location("report_scope_test", SOURCE)
        self.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {
            "frappe": self.frappe,
            "frappe.desk": SimpleNamespace(query_report=self.native),
            "frappe.desk.query_report": self.native,
            "frappe.desk.utils": self.utils,
            "frappe.core": SimpleNamespace(doctype=SimpleNamespace(prepared_report=SimpleNamespace(prepared_report=self.prepared))),
            "frappe.core.doctype": SimpleNamespace(prepared_report=SimpleNamespace(prepared_report=self.prepared)),
            "frappe.core.doctype.prepared_report": SimpleNamespace(prepared_report=self.prepared),
            "frappe.core.doctype.prepared_report.prepared_report": self.prepared,
            "distribution_suite": SimpleNamespace(company_scope=self.company),
            "distribution_suite.company_scope": self.company,
        }):
            spec.loader.exec_module(self.module)

    def check_permission(self, name):
        if not self.permission:
            raise PermissionError("native report permission")
        return SimpleNamespace(name=name)

    def require_company(self, requested=None):
        if self.configured is None:
            raise PermissionError("ambiguous company")
        if requested and requested != self.configured:
            raise PermissionError("other company")
        return self.configured

    def get_value(self, doctype, name, fields, as_dict=False):
        assert doctype == "Prepared Report"
        return self.snapshots.get(name)

    def test_run_injects_company_and_rejects_another_company(self):
        result = self.module.run("General Ledger", '{"from_date":"2026-01-01"}')
        self.assertEqual(result, {"from_date": "2026-01-01", "company": "Savtech"})
        self.assertFalse(self.calls[-1][3]["are_default_filters"])
        with self.assertRaises(PermissionError):
            self.module.run("General Ledger", {"company": "company 1"})
        self.assertEqual(len(self.calls), 1)

    def test_native_permission_precedes_snapshot_lookup(self):
        self.permission = False
        with self.assertRaises(PermissionError):
            self.module.run("General Ledger", {"prepared_report_name": "foreign"})
        self.assertEqual(self.snapshots, {})

    def test_owned_snapshot_must_have_current_company_filters(self):
        self.snapshots["foreign"] = {"report_name": "General Ledger", "owner": "member@example.invalid", "filters": '{"company":"company 1"}'}
        with self.assertRaises(PermissionError):
            self.module.run("General Ledger", {"prepared_report_name": "foreign"})
        self.snapshots["current"] = {"report_name": "General Ledger", "owner": "member@example.invalid", "filters": '{"company":"Savtech"}'}
        self.assertEqual(self.module.run("General Ledger", {"prepared_report_name": "current"})["company"], "Savtech")
        self.snapshots["group"] = {"report_name": "Balance Sheet", "owner": "member@example.invalid",
                                   "filters": '{"company":"Savtech","accumulated_in_group_company":1}'}
        with self.assertRaises(PermissionError):
            self.module.run("Balance Sheet", {"prepared_report_name": "group"})

    def test_export_background_job_rechecks_scope_and_preserves_user(self):
        self.form.update(report_name="General Ledger", filters='{"from_date":"2026-01-01"}', export_in_background="1")
        self.module.export_query()
        path, kwargs = self.queued[0]
        self.assertEqual(path, "distribution_suite.report_scope.run_export_query_job")
        self.assertEqual(kwargs["form_params"].filters["company"], "Savtech")
        self.assertEqual(kwargs["user_email"], "member@example.invalid")
        kwargs["form_params"].filters["company"] = "company 1"
        with self.assertRaises(PermissionError):
            self.module.run_export_query_job(kwargs["user_email"], kwargs["form_params"], {})
        self.assertEqual(self.calls, [])

    def test_prepared_report_creation_and_queue_lookup_are_scoped(self):
        self.assertEqual(self.module.make_prepared_report("Stock Balance", {"warehouse": "Main"})["company"], "Savtech")
        with self.assertRaises(PermissionError):
            self.module.get_reports_in_queued_state("Stock Balance", {"company": "company 1"})
        self.assertEqual(len(self.calls), 1)

    def test_unknown_report_denied_and_unconfigured_sole_company_is_scoped(self):
        with self.assertRaises(PermissionError):
            self.module.run("Unreviewed Report", {})
        self.assertEqual(self.calls, [])
        self.frappe.conf["distribution_company"] = None
        self.assertEqual(self.module.run("General Ledger", {})["company"], "Savtech")
        self.configured = None
        with self.assertRaises(PermissionError):
            self.module.run("General Ledger", {})

    def test_native_receivable_and_payable_summary_buttons_keep_current_company(self):
        for report in ("Accounts Receivable Summary", "Accounts Payable Summary"):
            self.assertEqual(self.module.run(report, {})["company"], "Savtech")
            with self.assertRaises(PermissionError):
                self.module.run(report, {"company": "company 1"})

    def test_budget_variance_chart_uses_company_scoped_execution(self):
        class BaseReport:
            def execute_module(self, filters):
                return "native unscoped"

        class Report(self.module.ReportCompanyScope, BaseReport):
            name = "Budget Variance Report"

        with patch.object(self.module, "_budget_variance", lambda filters: filters, create=True):
            self.assertEqual(self.module.run("Budget Variance Report", {"period": "Monthly"})["company"], "Savtech")
            self.assertEqual(Report().execute_module({"company": "Savtech"})["company"], "Savtech")
        with self.assertRaises(PermissionError):
            self.module.run("Budget Variance Report", {"company": "company 1"})

    def test_budget_variance_actual_query_filters_both_budget_and_gl_company(self):
        class Term:
            def __init__(self, value):
                self.value = value

            def __getattr__(self, name):
                return Term(self.value + "." + name)

            def __getitem__(self, name):
                return getattr(self, name)

            def __and__(self, other):
                return Term(f"({self.value} AND {other.value})")

            def __or__(self, other):
                return Term(f"({self.value} OR {other.value})")

            def __eq__(self, other):
                return Term(f"{self.value}={getattr(other, 'value', other)}")

            def __ne__(self, other):
                return Term(f"{self.value}!={getattr(other, 'value', other)}")

            def __ge__(self, other):
                return Term(f"{self.value}>={getattr(other, 'value', other)}")

            def __le__(self, other):
                return Term(f"{self.value}<={getattr(other, 'value', other)}")

            def isin(self, values):
                return Term(f"{self.value} in {values}")

            def isnull(self):
                return Term(f"{self.value} is null")

            def as_(self, alias):
                return self

        class Query:
            def __init__(self):
                self.conditions = []

            def where(self, condition):
                self.conditions.append(condition.value)
                return self

            def run(self, **kwargs):
                return []

            def __getattr__(self, name):
                return lambda *args, **kwargs: self

        query = Query()
        self.frappe.qb = SimpleNamespace(DocType=lambda name: Term(name), from_=lambda *args: query)
        self.frappe.scrub = lambda value: value.lower().replace(" ", "_")
        self.frappe.get_cached_value = lambda *args: None
        native = SimpleNamespace(get_cost_center_with_children=lambda names: names)
        packages = {
            "frappe.query_builder": SimpleNamespace(CustomFunction=lambda *args: lambda field: Term("MONTHNAME")),
            "frappe.utils": SimpleNamespace(cstr=lambda value: value or ""),
            "erpnext": SimpleNamespace(accounts=SimpleNamespace(report=SimpleNamespace(budget_variance_report=SimpleNamespace(budget_variance_report=native)))),
            "erpnext.accounts": SimpleNamespace(report=SimpleNamespace(budget_variance_report=SimpleNamespace(budget_variance_report=native))),
            "erpnext.accounts.report": SimpleNamespace(budget_variance_report=SimpleNamespace(budget_variance_report=native)),
            "erpnext.accounts.report.budget_variance_report": SimpleNamespace(budget_variance_report=native),
        }
        with patch.dict(sys.modules, {"frappe": self.frappe, **packages}):
            self.module._budget_actual_transactions("Cost Center A", SimpleDict({
                "company": "Savtech", "budget_against": "Cost Center",
                "from_fiscal_year": "2026", "to_fiscal_year": "2026",
            }))
        self.assertTrue(any("Budget.company=Savtech" in condition and "GL Entry.company=Savtech" in condition
                            for condition in query.conditions))

    def test_internal_report_get_data_cannot_use_other_company(self):
        class BaseReport:
            def get_data(self, filters=None, **kwargs):
                return filters

        class Report(self.module.ReportCompanyScope, BaseReport):
            name = "General Ledger"

        with self.assertRaises(PermissionError):
            Report().get_data({"company": "company 1"})
        self.assertEqual(Report().get_data({"account": "Cash"}), {"account": "Cash", "company": "Savtech"})

    def test_direct_prepared_report_insert_cannot_store_other_company(self):
        doc = SimpleNamespace(report_name="Stock Balance", filters='{"company":"company 1"}')
        with self.assertRaises(PermissionError):
            self.module.guard_prepared_report(doc)
        doc.filters = '{"warehouse":"Main"}'
        self.module.guard_prepared_report(doc)
        self.assertEqual(json.loads(doc.filters)["company"], "Savtech")

    def test_batch_expiry_uses_scoped_adapter_and_group_consolidation_is_denied(self):
        class BaseReport:
            def get_data(self, filters=None, **kwargs):
                return filters

            def execute_module(self, filters):
                return "native unscoped"

        class Report(self.module.ReportCompanyScope, BaseReport):
            name = "Batch Item Expiry Status"

        with patch.object(self.module, "_batch_expiry", lambda filters: filters):
            self.assertEqual(Report().execute_module({"company": "Savtech"})["company"], "Savtech")
        with self.assertRaises(PermissionError):
            Report().get_data({"company": "company 1"})
        with self.assertRaises(PermissionError):
            self.module.run("Balance Sheet", {"accumulated_in_group_company": 1})

    def test_existing_foreign_prepared_report_denies_document_and_file_read(self):
        foreign = SimpleNamespace(doctype="Prepared Report", owner="other@example.invalid",
                                  report_name="General Ledger", filters='{"company":"company 1"}')
        self.assertFalse(self.module.prepared_report_has_permission(foreign, "read", "member@example.invalid"))
        foreign.owner = "member@example.invalid"
        self.assertFalse(self.module.prepared_report_has_permission(foreign, "read", "member@example.invalid"))
        foreign.owner = "other@example.invalid"
        foreign.filters = '{"company":"Savtech"}'
        self.assertFalse(self.module.prepared_report_has_permission(foreign, "read", "member@example.invalid"))
        own = SimpleNamespace(doctype="Prepared Report", owner="member@example.invalid",
                              report_name="General Ledger", filters='{"company":"Savtech"}')
        self.assertTrue(self.module.prepared_report_has_permission(own, "read", "member@example.invalid"))
        self.assertIn("`tabPrepared Report`.`owner`", self.module.prepared_report_query_condition("member@example.invalid"))

    def test_hooks_cover_native_report_and_saved_result_paths(self):
        hooks = runpy.run_path(str(SOURCE.with_name("hooks.py")))
        self.assertEqual(hooks["extend_doctype_class"]["Report"], ["distribution_suite.report_scope.ReportCompanyScope"])
        self.assertEqual(hooks["has_permission"]["Prepared Report"],
                         "distribution_suite.report_scope.prepared_report_has_permission")
        self.assertEqual(hooks["has_permission"]["File"],
                         "distribution_suite.report_scope.prepared_file_has_permission")
        self.assertEqual(hooks["doc_events"]["Prepared Report"]["validate"],
                         "distribution_suite.report_scope.guard_prepared_report")
        self.assertEqual(hooks["override_whitelisted_methods"]["frappe.desk.query_report.export_query"],
                         "distribution_suite.report_scope.export_query")

    def test_prepared_attachment_file_owner_cannot_bypass_snapshot_scope(self):
        self.snapshots["foreign"] = SimpleNamespace(doctype="Prepared Report", owner="member@example.invalid",
                                                    report_name="General Ledger", filters='{"company":"company 1"}',
                                                    has_permission=lambda *args, **kwargs: True)
        file = SimpleNamespace(doctype="File", owner="member@example.invalid", attached_to_doctype="Prepared Report",
                               attached_to_name="foreign")
        self.assertFalse(self.module.prepared_file_has_permission(file, "read", "member@example.invalid"))
        self.assertIn("EXISTS", self.module.prepared_file_query_condition("member@example.invalid"))
        self.assertTrue(self.module.prepared_file_has_permission(SimpleNamespace(attached_to_doctype="Sales Invoice")))


class SimpleDict(dict):
    __getattr__ = dict.get
    __setattr__ = dict.__setitem__


if __name__ == "__main__":
    unittest.main()
