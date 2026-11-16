"""Read-only native server translation and identifier compatibility checks."""
import json

import frappe


def main():
    if frappe.local.site not in {'restore.localhost', 'demo.localhost', 'company-a.localhost', 'company-b.localhost'}:
        raise RuntimeError('Terminology check is limited to local development sites')
    labels = {'Stock': 'Inventory', 'Stock Balance': 'Inventory Balance',
        'Stock Entry': 'Inventory Movement', 'ERPNext': 'ERP System',
        'Framework': 'System Administration', 'Buying': 'Purchases', 'Selling': 'Sales'}
    for original, expected in labels.items():
        assert frappe._(original, lang='en') == expected, original
    assert frappe._('Capital Stock', lang='en') == 'Capital Stock'
    assert frappe.db.exists('DocType', 'Stock Entry')
    assert not frappe.db.exists('DocType', 'Inventory Entry')
    print(json.dumps({'server_labels': len(labels), 'native_identifiers_preserved': True,
        'share_capital_unchanged': True}))


if __name__ == '<run_path>':
    main()
    globals().clear()
