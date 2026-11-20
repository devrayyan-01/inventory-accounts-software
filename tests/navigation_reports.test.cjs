const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function loadNavigation(canGetReport) {
  class ListViewSelect {
    get_views() {
      return { List: { condition: true }, Report: { condition: canGetReport }, Calendar: { condition: true } };
    }
    get_reports() {
      return [
        { title: 'Stock Balance', name: 'Inventory Balance', route: '/inventory-balance' },
        { title: 'Stock Audit', name: 'Inventory Audit', route: '/inventory-audit' },
      ];
    }
    get_report_items() {
      return [
        { label: 'Standard Report' },
        { group: 'Related Reports', options: this.get_reports().map(report => ({
          label: report.name,
          href: report.route,
          selected: report.title === 'Stock Balance',
        })) },
      ];
    }
  }
  const frappe = {
    boot: { distribution_navigation: { reports: ['Stock Balance'] } },
    views: { ListViewSelect },
    form: { formatters: {} },
    ui: {
      form: { Form: class {}, Dashboard: class {} },
      Sidebar: class {}, SidebarHeader: class {}, sidebar_item: { TypeLink: class {} },
    },
    search: { utils: {} },
    tags: {},
  };
  vm.runInNewContext(fs.readFileSync('apps/distribution_suite/distribution_suite/public/js/distribution_navigation.bundle.js', 'utf8'), {
    frappe, document: {}, $: () => ({ on() {} }),
  });
  return new ListViewSelect();
}

test('native permission still controls the Report dropdown', () => {
  assert.equal(loadNavigation(false).get_views().Report.condition, false);
  assert.equal(loadNavigation(true).get_views().Report.condition, true);
});

test('the curated report menu retains the native selected marker', () => {
  const items = loadNavigation(true).get_report_items();
  assert.equal(items.length, 1);
  assert.equal(items[0].label, 'Inventory Balance');
  assert.equal(items[0].selected, true);
});
