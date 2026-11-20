"""Host checks for the notification hook; native transaction queue is exercised below."""
import ast
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'apps/distribution_suite/distribution_suite'


class RealtimeTests(unittest.TestCase):
    def load(self, flags=None):
        self.frappe = SimpleNamespace(flags=SimpleNamespace(**(flags or {})), publish_realtime=Mock(),
            whitelist=lambda: lambda fn: fn, session=SimpleNamespace(user='member@example.invalid'),
            get_cached_value=lambda *args: 'System User', PermissionError=PermissionError,
            has_permission=lambda doctype, ptype: doctype == 'Customer')
        with patch.dict(sys.modules, {'frappe': self.frappe}):
            return runpy.run_path(str(APP / 'realtime.py'))

    def test_notification_is_commit_only_explicit_room_and_no_record_data(self):
        module = self.load()
        module['notify_data_changed'](SimpleNamespace(doctype='Sales Invoice', name='PRIVATE', total=900))
        self.frappe.publish_realtime.assert_called_once_with(
            'distribution_data_changed', {'doctype': 'Sales Invoice'},
            room='distribution:doctype:Sales Invoice', after_commit=True)

    def test_subscription_returns_only_readable_business_types(self):
        module = self.load()
        self.assertEqual(module['subscription_doctypes'](), ['Customer'])
        self.frappe.session.user = 'Guest'
        with self.assertRaises(PermissionError):
            module['subscription_doctypes']()
        self.frappe.session.user = 'member@example.invalid'
        self.frappe.get_cached_value = lambda *args: 'Website User'
        with self.assertRaises(PermissionError):
            module['subscription_doctypes']()

    def test_only_curated_business_documents_and_no_install_migrate_patch_events(self):
        for flag in ['in_install', 'in_migrate', 'in_patch', 'in_import']:
            module = self.load({flag: True})
            module['notify_data_changed'](SimpleNamespace(doctype='GL Entry'))
            self.frappe.publish_realtime.assert_not_called()
        module = self.load()
        module['notify_data_changed'](SimpleNamespace(doctype='User'))
        self.frappe.publish_realtime.assert_not_called()

    def test_native_transaction_queue_deduplicates_and_rollback_discards(self):
        module = self.load()
        # Run Frappe's actual queue functions without importing its database/Redis stack.
        source = ast.parse((ROOT / '.vendor/frappe/frappe/realtime/__init__.py').read_text(encoding='utf-8'))
        names = {'publish_realtime', 'flush_realtime_log', 'clear_realtime_log'}
        code = ast.Module(body=[n for n in source.body if isinstance(n, ast.FunctionDef) and n.name in names], type_ignores=[])
        commit, rollback, emitted = [], [], []
        self.frappe.local = SimpleNamespace()
        self.frappe.db = SimpleNamespace(after_commit=SimpleNamespace(add=commit.append), after_rollback=SimpleNamespace(add=rollback.append))
        self.frappe.realtime = SimpleNamespace(emit_via_redis=lambda *args: emitted.append(args))
        namespace = {'frappe': self.frappe}
        exec(compile(code, '<native-realtime>', 'exec'), namespace)
        self.frappe.publish_realtime = namespace['publish_realtime']
        doc = SimpleNamespace(doctype='GL Entry')
        module['notify_data_changed'](doc)
        module['notify_data_changed'](doc)
        self.assertEqual(emitted, [])
        rollback[0]()
        commit[0]()
        self.assertEqual(emitted, [])
        module['notify_data_changed'](doc)
        module['notify_data_changed'](doc)
        commit[-1]()
        self.assertEqual(emitted, [('distribution_data_changed', {'doctype': 'GL Entry'}, 'distribution:doctype:GL Entry')])

    def test_registered_save_cancel_submit_update_after_submit_and_delete_hooks(self):
        hooks = runpy.run_path(str(APP / 'hooks.py'))
        self.assertIn('distribution_realtime.bundle.js', hooks['app_include_js'])
        events = hooks.get('doc_events', {}).get('*', {})
        for event in ['on_update', 'on_cancel', 'on_update_after_submit', 'on_change', 'after_delete']:
            self.assertEqual(events.get(event), 'distribution_suite.realtime.notify_data_changed')


if __name__ == '__main__':
    unittest.main()
