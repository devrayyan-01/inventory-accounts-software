import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import types
import unittest
from unittest.mock import Mock, patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "restore_evaluation.py"
spec = importlib.util.spec_from_file_location("restore_evaluation", SCRIPT)
restore_evaluation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(restore_evaluation)


class RestoreEvaluationTests(unittest.TestCase):
    def prepare(self, root):
        local = root / ".local" / "test"
        local.mkdir(parents=True)
        (local / "compose.env").write_text("APP_IMAGE=fixture\n")
        (local / "db_root_password").write_text("test-root-secret")
        (local / "restore.localhost.admin_password").write_text("test-admin-secret")
        backup = root / ".local" / "backups" / "acceptance"
        backup.mkdir(parents=True)
        (backup / "fixture-database.sql.gz").write_bytes(b"\x1f\x8bfixture")
        for scope, filename in (("public", "fixture-files.tar"), ("private", "fixture-private-files.tar")):
            with tarfile.open(backup / filename, "w") as archive:
                member = tarfile.TarInfo(f"./acceptance.localhost/{scope}/files")
                member.type = tarfile.DIRTYPE
                archive.addfile(member)
        (backup / "fixture-site_config_backup.json").write_text(json.dumps({
            "db_name": "source-db-name", "db_password": "source-db-secret",
            "encryption_key": "source-encryption-secret", "backup_encryption_key": "source-backup-secret",
        }))
        return backup

    def test_paths_outside_local_backups_never_execute_or_write(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for candidate in ("../outside", ".local/dev", str(root.parent)):
                with self.subTest(candidate=candidate), patch.object(subprocess, "run") as run:
                    with self.assertRaises(ValueError):
                        restore_evaluation.restore_evaluation(root, candidate)
                    run.assert_not_called()
            self.assertEqual(list(root.iterdir()), [])

    def test_missing_or_ambiguous_artifacts_never_execute(self):
        for filename, duplicate in (("fixture-database.sql.gz", False), ("fixture-files.tar", False), ("fixture-private-files.tar", False), ("fixture-site_config_backup.json", False), ("fixture-database.sql.gz", True), ("fixture-files.tar", True), ("fixture-private-files.tar", True), ("fixture-site_config_backup.json", True)):
            with self.subTest(filename=filename, duplicate=duplicate), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                backup = self.prepare(root)
                file = backup / filename
                if duplicate:
                    (backup / ("extra-" + filename)).write_bytes(file.read_bytes())
                else:
                    file.unlink()
                with patch.object(subprocess, "run") as run:
                    with self.assertRaises(ValueError):
                        restore_evaluation.restore_evaluation(root)
                run.assert_not_called()

    def test_secrets_only_use_stdin_and_backups_are_mounted_read_only_in_test(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            backup = self.prepare(root)
            original = {path.name: path.read_bytes() for path in backup.iterdir()}
            with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
                self.assertEqual(restore_evaluation.restore_evaluation(root), 0)
            args, kwargs = run.call_args
            command = args[0]
            self.assertIn(str(root.resolve() / "deploy/compose.test.yaml"), command)
            self.assertNotIn(str(root.resolve() / "deploy/compose.local.yaml"), command)
            self.assertIn(backup.resolve().as_posix() + ":/opt/evaluation-backup:ro", command)
            self.assertIn("--no-deps", command)
            self.assertIn("-T", command)
            payload = json.loads(kwargs["input"])
            self.assertEqual(payload["site"], "restore.localhost")
            self.assertEqual(payload["db_root_password"], "test-root-secret")
            self.assertEqual(payload["admin_password"], "test-admin-secret")
            self.assertEqual(payload["encryption_key"], "source-encryption-secret")
            self.assertNotIn("db_name", payload)
            self.assertNotIn("db_password", payload)
            for secret in ("test-root-secret", "test-admin-secret", "source-encryption-secret", "source-db-secret", "source-backup-secret"):
                self.assertNotIn(secret, repr(command))
            self.assertNotIn("env", kwargs)
            self.assertFalse(kwargs.get("shell", False))
            self.assertEqual({path.name: path.read_bytes() for path in backup.iterdir()}, original)

    def test_process_failure_is_returned_with_sanitized_diagnostics(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            diagnostics = "safe failure test-root-secret test-admin-secret source-encryption-secret source-db-secret source-backup-secret"
            result = subprocess.CompletedProcess([], 19, stdout=diagnostics, stderr=diagnostics)
            out, error = io.StringIO(), io.StringIO()
            with patch.object(subprocess, "run", return_value=result):
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
                    self.assertEqual(restore_evaluation.restore_evaluation(root), 19)
            for text in (out.getvalue(), error.getvalue()):
                self.assertIn("safe failure", text)
                self.assertNotIn("secret", text)

    def test_bad_archive_members_are_rejected_before_docker(self):
        for name, kind in (("../../site_config.json", tarfile.REGTYPE), ("./source/site_config.json", tarfile.REGTYPE), ("./source/public/files/link", tarfile.SYMTYPE)):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                backup = self.prepare(root)
                with tarfile.open(backup / "fixture-files.tar", "w") as archive:
                    member = tarfile.TarInfo(name)
                    member.type = kind
                    member.linkname = "../../site_config.json" if kind == tarfile.SYMTYPE else ""
                    archive.addfile(member)
                with patch.object(subprocess, "run") as run:
                    with self.assertRaises(ValueError):
                        restore_evaluation.restore_evaluation(root)
                run.assert_not_called()

    def execute_container(self, *, site="restore.localhost", counts=None, apps=None, files=None, users=None):
        target_config = {"db_name": "target-db", "db_password": "target-password", "db_host": "db", "encryption_key": "old-target-key"}
        frappe = types.ModuleType("frappe")
        frappe.init = Mock()
        frappe.connect = Mock()
        frappe.destroy = Mock()
        frappe.db = Mock()
        files = files if files is not None else [{"is_folder": 1}, {"is_folder": 1}]
        users = users if users is not None else [{"name": "Administrator", "api_key": None}, {"name": "Guest", "api_key": ""}]

        def count(doctype, filters=None):
            if doctype == "File":
                return sum(row["is_folder"] == filters["is_folder"] for row in files) if filters else len(files)
            if doctype == "User":
                if filters == {"name": ["not in", ["Administrator", "Guest"]]}:
                    return sum(row["name"] not in ("Administrator", "Guest") for row in users)
                if filters == {"api_key": ["is", "set"]}:
                    return sum(bool(row.get("api_key")) for row in users)
                raise AssertionError("Unexpected User query in restore guard")
            return (counts or {}).get(doctype, 0)

        frappe.db.count.side_effect = count
        frappe.get_installed_apps = Mock(return_value=apps or ["frappe", "erpnext", "distribution_suite"])
        installer = types.ModuleType("frappe.installer")
        installer.update_site_config = Mock(side_effect=lambda key, value: target_config.update({key: value}))
        native = types.ModuleType("frappe.commands.site")
        native._restore = Mock()
        native.set_user_password = Mock()
        self.last_native = native
        self.last_installer = installer
        synchronization = types.ModuleType("frappe.utils.synchronization")
        synchronization.filelock = Mock(side_effect=lambda *args, **kwargs: contextlib.nullcontext())
        payload = {"site": site, "db_root_password": "test-root-secret", "admin_password": "test-admin-secret", "encryption_key": "source-encryption-secret", "database": "fixture-database.sql.gz", "public": "fixture-files.tar", "private": "fixture-private-files.tar"}
        modules = {"frappe": frappe, "frappe.installer": installer, "frappe.commands.site": native, "frappe.utils.synchronization": synchronization}
        with patch.dict(sys.modules, modules), patch("sys.stdin", io.StringIO(json.dumps(payload))):
            with patch("os.chdir"), patch.object(Path, "is_file", return_value=True):
                with patch.object(Path, "read_text", side_effect=lambda **kwargs: json.dumps(target_config)):
                    with contextlib.redirect_stdout(io.StringIO()):
                        exec(restore_evaluation.CONTAINER_CODE, {"__name__": "__main__"})
        return target_config, installer, native

    def test_native_restore_updates_only_encryption_key_and_preserves_target_db_config(self):
        config, installer, native = self.execute_container()
        self.assertEqual(config, {"db_name": "target-db", "db_password": "target-password", "db_host": "db", "encryption_key": "source-encryption-secret"})
        installer.update_site_config.assert_called_once_with("encryption_key", "source-encryption-secret")
        _, kwargs = native._restore.call_args
        self.assertEqual(kwargs["site"], "restore.localhost")
        self.assertFalse(kwargs["force"])
        self.assertIsNone(kwargs["encryption_key"])
        self.assertEqual(kwargs["sql_file_path"], "/opt/evaluation-backup/fixture-database.sql.gz")
        self.assertEqual(kwargs["with_public_files"], "/opt/evaluation-backup/fixture-files.tar")
        self.assertEqual(kwargs["with_private_files"], "/opt/evaluation-backup/fixture-private-files.tar")
        native.set_user_password.assert_called_once_with("restore.localhost", "Administrator", "test-admin-secret", logout_all_sessions=True)

    def test_container_refuses_nonempty_or_unapproved_target_before_native_restore(self):
        for options in ({"site": "company-a.localhost"}, {"counts": {"Company": 1}}, {"counts": {"Item": 1}}, {"counts": {"GL Entry": 1}}, {"counts": {"Stock Ledger Entry": 1}}, {"apps": ["frappe", "erpnext", "unapproved"]}):
            with self.subTest(options=options):
                with self.assertRaises(RuntimeError):
                    self.execute_container(**options)
                self.last_native._restore.assert_not_called()
                self.last_native.set_user_password.assert_not_called()
                self.last_installer.update_site_config.assert_not_called()

    def test_cli_suppresses_sensitive_exception_text(self):
        error = io.StringIO()
        with patch.object(restore_evaluation, "restore_evaluation", side_effect=ValueError("sensitive-fixture")):
            with contextlib.redirect_stderr(error):
                self.assertEqual(restore_evaluation.main([]), 1)
        self.assertNotIn("sensitive-fixture", error.getvalue())

    def assert_container_refused_without_mutation(self, **options):
        with self.assertRaises(RuntimeError):
            self.execute_container(**options)
        self.last_native._restore.assert_not_called()
        self.last_native.set_user_password.assert_not_called()
        self.last_installer.update_site_config.assert_not_called()

    def test_customer_only_target_is_refused_before_any_restore_mutation(self):
        self.assert_container_refused_without_mutation(counts={"Customer": 1})

    def test_attachment_only_target_is_refused_before_any_restore_mutation(self):
        self.assert_container_refused_without_mutation(files=[{"is_folder": 1}, {"is_folder": 0}])

    def test_business_masters_or_draft_transactions_are_refused_before_restore(self):
        for doctype in (
            "Supplier", "Batch", "Serial No", "Contact", "Address", "Bank Account",
            "Quotation", "Supplier Quotation", "Request for Quotation", "Sales Order", "Purchase Order",
            "Material Request", "Purchase Receipt", "Purchase Invoice", "Delivery Note", "Sales Invoice",
            "Payment Entry", "Journal Entry", "Stock Entry", "Stock Reconciliation",
            "Payment Request", "Payment Order", "Bank Transaction", "Payment Ledger Entry",
            "Serial and Batch Bundle", "Stock Reservation Entry",
        ):
            with self.subTest(doctype=doctype):
                self.assert_container_refused_without_mutation(counts={doctype: 1})

    def test_extra_users_or_api_keys_are_refused_before_any_restore_mutation(self):
        for users in (
            [{"name": "Administrator"}, {"name": "Guest"}, {"name": "operator@example.test"}],
            [{"name": "Administrator", "api_key": "api-key-fixture"}, {"name": "Guest"}],
        ):
            with self.subTest(users=users):
                self.assert_container_refused_without_mutation(users=users)


if __name__ == "__main__":
    unittest.main()
