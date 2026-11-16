import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "create_site.py"
spec = importlib.util.spec_from_file_location("create_site", SCRIPT)
create_site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(create_site)


class CreateSiteTests(unittest.TestCase):
    def prepare(self, root, environment="dev"):
        local = root / ".local" / environment
        local.mkdir(parents=True)
        (local / "db_root_password").write_text("root-secret-fixture\n")
        (local / "compose.env").write_text("APP_IMAGE=fixture\n")
        return local

    def test_only_allowed_environment_site_pairs_can_execute_or_write(self):
        invalid = (
            ("prod", "company-a.localhost"),
            ("../dev", "company-a.localhost"),
            ("dev", "restore.localhost"),
            ("test", "acceptance.localhost"),
            ("test", "company-a.localhost"),
            ("test", "arbitrary.localhost"),
            ("dev", "../company-a.localhost"),
            ("dev", "company-c.localhost"),
        )
        for environment, site in invalid:
            with self.subTest(environment=environment, site=site):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    with patch.object(subprocess, "run") as run:
                        with self.assertRaises(ValueError):
                            create_site.create_site(root, environment, site)
                    run.assert_not_called()
                    self.assertEqual(list(root.iterdir()), [])

    def test_secrets_travel_only_over_stdin_and_password_is_saved_exclusively(self):
        for environment, site, overlay in (
            ("dev", "company-a.localhost", "local"),
            ("dev", "company-b.localhost", "local"),
            ("test", "restore.localhost", "test"),
            ("dev", "acceptance.localhost", "local"),
            ("dev", "demo.localhost", "local"),
        ):
            with self.subTest(environment=environment, site=site):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    local = self.prepare(root, environment)
                    with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
                        self.assertEqual(create_site.create_site(root, environment, site), 0)
                    password = (local / f"{site}.admin_password").read_text()
                    self.assertRegex(password, r"\A[0-9a-f]{64}\Z")
                    args, kwargs = run.call_args
                    command = args[0]
                    self.assertEqual(command[:3], ["docker", "compose", "--env-file"])
                    self.assertIn(str((local / "compose.env").resolve()), command)
                    self.assertIn(str(root.resolve() / "deploy" / "compose.yaml"), command)
                    self.assertIn(str(root.resolve() / "deploy" / f"compose.{overlay}.yaml"), command)
                    self.assertEqual(command[-10:-1], [
                        "run", "--rm", "--no-deps", "-T", "--entrypoint", "env",
                        "backend", "env/bin/python", "-c",
                    ])
                    payload = json.loads(kwargs["input"])
                    self.assertEqual(payload, {
                        "site": site, "db_root_password": "root-secret-fixture", "admin_password": password,
                    })
                    self.assertNotIn("root-secret-fixture", repr(command))
                    self.assertNotIn(password, repr(command))
                    self.assertNotIn("env", kwargs)
                    self.assertTrue(kwargs["capture_output"])
                    self.assertFalse(kwargs.get("shell", False))

    def test_missing_or_empty_root_secret_never_creates_admin_password(self):
        for contents in (None, "\n"):
            with self.subTest(contents=contents):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    local = self.prepare(root)
                    secret = local / "db_root_password"
                    if contents is None:
                        secret.unlink()
                    else:
                        secret.write_text(contents)
                    with patch.object(subprocess, "run") as run:
                        with self.assertRaises((FileNotFoundError, ValueError)):
                            create_site.create_site(root, "dev", "company-a.localhost")
                    run.assert_not_called()
                    self.assertFalse((local / "company-a.localhost.admin_password").exists())

    def test_missing_compose_configuration_never_creates_admin_password(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local = self.prepare(root)
            (local / "compose.env").unlink()
            with patch.object(subprocess, "run") as run:
                with self.assertRaises(FileNotFoundError):
                    create_site.create_site(root, "dev", "company-a.localhost")
            run.assert_not_called()
            self.assertFalse((local / "company-a.localhost.admin_password").exists())

    def test_existing_admin_password_is_preserved_and_execution_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local = self.prepare(root)
            password = local / "company-a.localhost.admin_password"
            password.write_text("preserve-existing-password")
            with patch.object(subprocess, "run") as run:
                with self.assertRaises(FileExistsError):
                    create_site.create_site(root, "dev", "company-a.localhost")
            run.assert_not_called()
            self.assertEqual(password.read_text(), "preserve-existing-password")

    def test_container_failure_is_propagated_and_saved_password_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local = self.prepare(root)
            with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 23)):
                self.assertEqual(create_site.create_site(root, "dev", "company-a.localhost"), 23)
            self.assertTrue((local / "company-a.localhost.admin_password").is_file())

    def test_container_diagnostics_are_printed_with_both_passwords_redacted(self):
        def docker_result(command, **kwargs):
            payload = json.loads(kwargs["input"])
            return subprocess.CompletedProcess(
                command, 5,
                stdout=f"Safe progress {payload['db_root_password']}\n",
                stderr=f"Safe failure {payload['admin_password']}\n",
            )

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local = self.prepare(root)
            out, err = io.StringIO(), io.StringIO()
            with patch.object(subprocess, "run", side_effect=docker_result):
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    self.assertEqual(create_site.create_site(root, "dev", "company-a.localhost"), 5)
            combined = out.getvalue() + err.getvalue()
            self.assertIn("Safe progress [REDACTED]", out.getvalue())
            self.assertIn("Safe failure [REDACTED]", err.getvalue())
            self.assertNotIn("root-secret-fixture", combined)
            self.assertNotIn((local / "company-a.localhost.admin_password").read_text(), combined)

    def test_container_command_supplies_click_defaults_and_never_forces_existing_site(self):
        command = Mock()
        module = types.ModuleType("frappe.commands.site")
        module.new_site = command
        payload = {"site": "company-a.localhost", "db_root_password": "fixture-root", "admin_password": "fixture-admin"}
        with patch.dict(sys.modules, {"frappe.commands.site": module}):
            with patch("sys.stdin", io.StringIO(json.dumps(payload))), patch("os.chdir") as chdir:
                exec(create_site.CONTAINER_CODE, {"__name__": "__main__"})
        chdir.assert_called_once_with("/home/frappe/frappe-bench/sites")
        _, kwargs = command.main.call_args
        self.assertEqual(kwargs["default_map"], {"db_root_password": "fixture-root", "admin_password": "fixture-admin"})
        args = kwargs["args"]
        self.assertEqual(args[0], "company-a.localhost")
        self.assertEqual(args[args.index("--install-app") + 1], "erpnext")
        self.assertNotIn("--force", args)
        self.assertNotIn("fixture-root", args)
        self.assertNotIn("fixture-admin", args)

    def test_redaction_handles_a_root_password_contained_in_the_admin_password(self):
        admin_password = "abc" + "d" * 61
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local = self.prepare(root)
            (local / "db_root_password").write_text("abc")
            out = io.StringIO()
            result = subprocess.CompletedProcess([], 0, stdout=admin_password, stderr="")
            with patch.object(create_site.secrets, "token_hex", return_value=admin_password):
                with patch.object(subprocess, "run", return_value=result), contextlib.redirect_stdout(out):
                    create_site.create_site(root, "dev", "company-a.localhost")
            self.assertEqual(out.getvalue(), "[REDACTED]")

    def test_cli_propagates_container_exit_code_with_recovery_guidance(self):
        error = io.StringIO()
        with patch.object(create_site, "create_site", return_value=17):
            with contextlib.redirect_stderr(error):
                self.assertEqual(create_site.main(["dev", "company-a.localhost"]), 17)
        self.assertIn("retained", error.getvalue())

    def test_cli_reports_existing_password_without_printing_exception_details(self):
        error = io.StringIO()
        with patch.object(create_site, "create_site", side_effect=FileExistsError("sensitive-error-fixture")):
            with contextlib.redirect_stderr(error):
                self.assertEqual(create_site.main(["dev", "company-a.localhost"]), 1)
        self.assertIn("creation refused", error.getvalue())
        self.assertNotIn("sensitive-error-fixture", error.getvalue())


if __name__ == "__main__":
    unittest.main()
