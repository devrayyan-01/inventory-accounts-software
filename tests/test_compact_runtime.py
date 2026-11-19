import configparser
import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "deploy/runtime"
PROCESSES = {"web", "websocket", "queue-short", "queue-long", "scheduler"}


class CompactRuntimeTests(unittest.TestCase):
    def config(self):
        config = configparser.ConfigParser(interpolation=None)
        self.assertTrue(config.read(RUNTIME / "supervisord.conf"), "Runtime configuration missing")
        return config

    def test_all_required_processes_restart_and_workers_stop_gracefully(self):
        config = self.config()
        programs = {name.removeprefix("program:") for name in config.sections()
                    if name.startswith("program:")}
        self.assertEqual(programs, PROCESSES)
        for name in programs:
            section = config[f"program:{name}"]
            self.assertEqual(section["autorestart"], "true")
            self.assertEqual(section["redirect_stderr"], "true")
            self.assertEqual(section["stdout_logfile_maxbytes"], "0")
        for name in ("queue-short", "queue-long"):
            section = config[f"program:{name}"]
            self.assertGreaterEqual(int(section["stopwaitsecs"]), 1800)
            self.assertEqual(section["stopasgroup"], "false")
            self.assertEqual(section["killasgroup"], "true")

    def test_supervisor_management_is_private(self):
        config = self.config()
        self.assertNotIn("inet_http_server", config)
        self.assertEqual(config["unix_http_server"]["chmod"], "0600")
        self.assertEqual(config["supervisord"]["nodaemon"], "true")

    def health(self):
        path = RUNTIME / "health.py"
        self.assertTrue(path.is_file(), "Runtime health check missing")
        spec = importlib.util.spec_from_file_location("compact_health", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_health_requires_all_processes_and_both_ports(self):
        health = self.health()
        output = "\n".join(f"{name} RUNNING pid 12, uptime 0:01:00" for name in PROCESSES)
        with patch.object(health.subprocess, "check_output", return_value=output), \
                patch.object(health.socket, "create_connection") as connect:
            self.assertTrue(health.healthy())
            self.assertEqual([call.args[0] for call in connect.call_args_list],
                             [("127.0.0.1", 8000), ("127.0.0.1", 9000)])

    def test_health_rejects_missing_stopped_or_unreachable_processes(self):
        health = self.health()
        for output in ("web RUNNING pid 12", "scheduler FATAL failed"):
            with patch.object(health.subprocess, "check_output", return_value=output):
                self.assertFalse(health.healthy())
        with patch.object(health.subprocess, "check_output",
                          side_effect=subprocess.CalledProcessError(3, "supervisorctl")):
            self.assertFalse(health.healthy())
        output = "\n".join(f"{name} RUNNING pid 12" for name in PROCESSES)
        with patch.object(health.subprocess, "check_output", return_value=output), \
                patch.object(health.socket, "create_connection", side_effect=OSError):
            self.assertFalse(health.healthy())


if __name__ == "__main__":
    unittest.main()
