import copy
import importlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'apps/distribution_suite'))


class NavigationTests(unittest.TestCase):
    def test_catalogue_targets_exist_in_pinned_native_source(self):
        nav = importlib.import_module('distribution_suite.navigation')
        import json
        root = Path(__file__).resolve().parents[1] / '.vendor'
        if not (root / 'erpnext').is_dir():
            self.skipTest('Pinned upstream checkout is not present')
        native = set()
        fixture = (root / 'erpnext/erpnext/setup/setup_wizard/data/dashboard_charts.py').read_text()
        self.assertIn('"dashboard_name": "Accounts"', fixture)
        native.add(('Dashboard', 'Accounts'))  # Created by the native setup fixture, not a JSON export.
        wanted = {name.lower().replace(' ', '_').replace('-', '_') for _, _, _, _, entries in nav.SECTIONS for _, name, _ in entries}
        for repository in ('erpnext', 'frappe'):
            for path in (root / repository / repository).rglob('*.json'):
                if path.parent.parent.name not in ('doctype', 'page', 'report', 'dashboard'):
                    continue
                if path.stem not in wanted:
                    continue
                doc = json.loads(path.read_text(encoding='utf-8'))
                native.add((doc.get('doctype'), doc.get('name')))
        missing = [(kind, name) for _, _, _, _, entries in nav.SECTIONS for kind, name, _ in entries
                   if (kind, name) not in native]
        self.assertEqual(missing, [])

    def test_curated_sections_preserve_permissions_and_remove_unrelated_modules(self):
        nav = importlib.import_module('distribution_suite.navigation')
        user = {'can_read': ['Sales Invoice', 'Customer', 'Payment Entry', 'Company', 'Item', 'BOM'],
                'can_create': ['BOM', 'Sales Invoice']}
        boot = {'user': copy.deepcopy(user), 'module_sidebars': {}, 'allowed_reports': {},
                'app_data': [{'app_name': 'erpnext'}, {'app_name': 'frappe'}],
                'dock': {'erpnext': [{'link_to': 'Manufacturing'}]}, 'sysdefaults': {'setup_complete': 1}}
        nav.configure_navigation(boot)
        self.assertEqual(boot['user'], user)
        self.assertNotIn('Manufacturing', boot['module_sidebars'])
        self.assertNotIn('BOM', boot['distribution_navigation']['doctypes'])
        self.assertIn('Item', boot['distribution_navigation']['doctypes'])
        self.assertEqual([r['title'] for r in boot['dock']['erpnext']],
                         ['Sales', 'Inventory', 'Accounts', 'System Administration'])
        self.assertFalse(any(i['link_to'] == 'Purchase Invoice' for s in boot['module_sidebars'].values() for i in s['items']))

    def test_reports_only_include_agreed_and_permitted_reports(self):
        nav = importlib.import_module('distribution_suite.navigation')
        reports = {name: {'report_type': 'Script Report', 'ref_doctype': 'GL Entry'}
                   for name in ['General Ledger', 'Balance Sheet', 'Trial Balance', 'Production Planning Report']}
        boot = {'user': {'can_read': []}, 'module_sidebars': {}, 'allowed_reports': reports,
                'app_data': [{'app_name': 'erpnext'}], 'dock': {}, 'setup_complete': 1}
        nav.configure_navigation(boot)
        items = [item for item in boot['module_sidebars']['Distribution Reports']['items'] if item['type'] == 'Link']
        self.assertEqual({i['link_to'] for i in items}, {'General Ledger', 'Balance Sheet', 'Trial Balance'})
        self.assertTrue(all(i.get('report') for i in items))
        self.assertIn('Production Planning Report', reports)  # capability metadata is not a UI filter

    def test_incomplete_setup_is_not_replaced(self):
        nav = importlib.import_module('distribution_suite.navigation')
        boot = {'setup_complete': 0, 'app_data': []}
        nav.configure_navigation(boot)
        self.assertEqual(boot, {'setup_complete': 0, 'app_data': []})
