"""Require all supervised services and both internal listeners to be available."""
import socket
import subprocess

EXPECTED = {"web", "websocket", "queue-short", "queue-long", "scheduler"}


def healthy():
    try:
        output = subprocess.check_output(
            ["/home/frappe/frappe-bench/env/bin/supervisorctl", "-c",
             "/opt/distribution-runtime/supervisord.conf", "status"],
            text=True, stderr=subprocess.DEVNULL, timeout=5,
        )
        states = [line.split() for line in output.splitlines() if line.strip()]
        if {parts[0] for parts in states} != EXPECTED:
            return False
        if any(len(parts) < 2 or parts[1] != "RUNNING" for parts in states):
            return False
        for port in (8000, 9000):
            with socket.create_connection(("127.0.0.1", port), timeout=2):
                pass
        return True
    except (OSError, subprocess.SubprocessError):
        return False


if __name__ == "__main__":
    raise SystemExit(0 if healthy() else 1)
