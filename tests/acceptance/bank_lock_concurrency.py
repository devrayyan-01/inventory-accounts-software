"""Two-connection advisory-lock probe. Use holder, contender, then after modes.

Each bench execute invocation owns a separate MariaDB connection. The holder
keeps the lock for 22 seconds; a contender started after 10 seconds must time
out within the guard's five-second wait. Both invocations roll back.
"""

import json
import os
import time

import frappe

from distribution_suite.distribution.bank_import import _hold_lock, _lock_name


assert frappe.local.site == "acceptance.localhost", "Restricted to synthetic acceptance site"
mode = os.environ.get("BANK_LOCK_MODE")
assert mode in ("holder", "contender", "after")
lock_name = _lock_name("P1A-CONCURRENCY-PROBE-ACCOUNT")

try:
    if mode == "holder":
        _hold_lock(lock_name)
        print(json.dumps({"mode": mode, "lock_acquired": True}), flush=True)
        time.sleep(22)
    elif mode == "contender":
        started = time.monotonic()
        try:
            _hold_lock(lock_name)
        except frappe.ValidationError as exc:
            elapsed = time.monotonic() - started
            assert "lock is unavailable" in str(exc) and 4 <= elapsed < 10, (str(exc), elapsed)
            print(json.dumps({"mode": mode, "timeout_denied": True, "elapsed_seconds": round(elapsed, 2)}))
        else:
            raise AssertionError("Concurrent connection acquired held bank lock")
    else:
        _hold_lock(lock_name)
        print(json.dumps({"mode": mode, "lock_reacquired_after_rollback": True}))
finally:
    frappe.db.rollback()

globals().clear()
