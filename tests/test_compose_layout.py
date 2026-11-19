"""Render Compose locally; these checks never create or start containers."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ComposeLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as directory:
            secret = Path(directory) / "placeholder"
            secret.write_text("fixture")
            env = dict(os.environ, APP_IMAGE="inventory-accounts:compact", HTTP_PORT="8090",
                       DB_ROOT_PASSWORD_FILE=secret.as_posix())
            cls.configs = []
            for filename in ("compose.yaml", "compose.legacy.yaml"):
                output = subprocess.check_output(
                    ["docker", "compose", "-f", f"deploy/{filename}",
                     "-f", "deploy/compose.local.yaml", "config", "--format", "json"],
                    cwd=ROOT, env=env, text=True,
                )
                cls.configs.append(json.loads(output))

    def test_exactly_five_services_and_only_loopback_frontend_published(self):
        config, _ = self.configs
        self.assertEqual(set(config["services"]),
                         {"frontend", "backend", "db", "redis-cache", "redis-queue"})
        ports = [(name, port) for name, svc in config["services"].items()
                 for port in svc.get("ports", [])]
        self.assertEqual(len(ports), 1)
        self.assertEqual(ports[0][0], "frontend")
        self.assertEqual(ports[0][1]["host_ip"], "127.0.0.1")
        self.assertEqual(str(ports[0][1]["published"]), "8090")
        frontend = config["services"]["frontend"]
        self.assertEqual(frontend["environment"]["SOCKETIO"], "backend:9000")
        self.assertEqual(frontend["depends_on"]["backend"]["condition"], "service_healthy")

    def test_existing_storage_and_data_services_preserved(self):
        config, old = self.configs
        self.assertEqual(config["name"], old["name"])
        self.assertEqual(config["volumes"], old["volumes"])
        for name in ("db", "redis-cache", "redis-queue"):
            self.assertEqual(config["services"][name], old["services"][name])
        self.assertEqual(config["services"]["backend"]["stop_grace_period"], "31m0s")


if __name__ == "__main__":
    unittest.main()
