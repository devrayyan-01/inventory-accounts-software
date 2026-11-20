"""Verify pinned Frappe rate policies using a fake clock and process-local cache."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe import auth, rate_limiter


class MemoryCache:
    def __init__(self):
        self.values = {}

    def make_key(self, key):
        return key

    def get(self, key):
        return self.values.get(key)

    def incrby(self, key, delta):
        self.values[key] = self.values.get(key, 0) + delta

    def expire(self, key, seconds):
        assert key in self.values and seconds > 0

    def hget(self, group, key):
        return self.values.get((group, key))

    def hset(self, group, key, value):
        self.values[group, key] = value

    def hdel(self, group, key):
        self.values.pop((group, key), None)


def verify():
    assert frappe.local.site == 'acceptance.localhost' and frappe.session.user == 'Administrator'
    limits = frappe.conf.rate_limit
    settings = frappe.get_single('System Settings')
    assert limits == {'window': 60, 'limit': 240}
    maximum, cooldown = settings.allow_consecutive_login_attempts, settings.allow_login_after_fail
    assert maximum > 0 and cooldown > 0

    cache = MemoryCache()
    seconds = 120.0
    clock = SimpleNamespace(time=lambda: seconds)
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    with patch.object(frappe, 'cache', cache), patch.object(rate_limiter, 'time', clock):
        limiter = rate_limiter.RateLimiter(limits['limit'], limits['window'])
        limiter.apply()
        assert limiter.respond() is None
        cache.values[limiter.key] = limiter.limit + 1
        exceeded = rate_limiter.RateLimiter(limits['limit'], limits['window'])
        try:
            exceeded.apply()
        except frappe.TooManyRequestsError:
            assert exceeded.respond().status_code == 429
            assert exceeded.headers()['Retry-After'] > 0
        else:
            raise AssertionError('Request budget was not enforced')
        seconds += limits['window']
        rate_limiter.RateLimiter(limits['limit'], limits['window']).apply()

    with patch.object(frappe, 'cache', MemoryCache()), patch.object(auth, 'get_datetime', lambda: now):
        tracker = auth.LoginAttemptTracker('synthetic-clock-only', maximum, cooldown)
        assert tracker.is_user_allowed()
        for _ in range(maximum + 1):
            tracker.add_failure_attempt()
        assert not tracker.is_user_allowed()
        now += timedelta(seconds=cooldown + 1)
        assert tracker.is_user_allowed()
        tracker.add_success_attempt()
        assert tracker.login_failed_count is None

    return {'request_budget': {'limit_seconds': limits['limit'], 'window_seconds': limits['window'],
                               'over_limit_status': 429, 'new_window_allowed': True},
            'login_tracker': {'configured_attempts': maximum, 'cooldown_seconds': cooldown,
                              'lock_and_recovery_verified': True},
            'method': 'Native classes with fake clock and process-local cache'}
