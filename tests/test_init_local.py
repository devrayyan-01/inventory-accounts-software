import importlib.util
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "init_local.py"
spec = importlib.util.spec_from_file_location("init_local", SCRIPT)
init_local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(init_local)


class LocalConfigurationTests(unittest.TestCase):
    def test_generates_separate_secrets_and_loopback_ports(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for environment, port in (("dev", 8090), ("test", 8091)):
                init_local.initialize(root, environment)
                secret = root / ".local" / environment / "db_root_password"
                self.assertRegex(secret.read_text(), r"\A[0-9a-f]{64}\Z")
                configuration = (secret.parent / "compose.env").read_text()
                self.assertIn(f"HTTP_PORT={port}", configuration)
                self.assertIn(secret.resolve().as_posix(), configuration)
                self.assertNotIn(secret.read_text(), configuration)
            self.assertNotEqual(
                (root / ".local/dev/db_root_password").read_bytes(),
                (root / ".local/test/db_root_password").read_bytes(),
            )

    def test_refuses_to_overwrite_existing_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            init_local.initialize(root, "dev")
            secret = root / ".local/dev/db_root_password"
            original = secret.read_bytes()
            with self.assertRaises(FileExistsError):
                init_local.initialize(root, "dev")
            self.assertEqual(secret.read_bytes(), original)

    def test_rejects_unknown_environment_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(ValueError):
                init_local.initialize(root, "../outside")
            self.assertEqual(list(root.iterdir()), [])

    def test_refuses_partial_existing_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            existing = root / ".local/dev"
            existing.mkdir(parents=True)
            (existing / "compose.env").write_text("existing configuration")
            with self.assertRaises(FileExistsError):
                init_local.initialize(root, "dev")
            self.assertEqual((existing / "compose.env").read_text(), "existing configuration")
            self.assertFalse((existing / "db_root_password").exists())


if __name__ == "__main__":
    unittest.main()
