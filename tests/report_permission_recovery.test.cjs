const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const os = require('node:os');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

function reportSource() {
  if (process.env.FRAPPE_QUERY_REPORT_SOURCE) return fs.readFileSync(process.env.FRAPPE_QUERY_REPORT_SOURCE, 'utf8');
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), 'erp-report-test-'));
  try {
    const relative = 'frappe/public/js/frappe/views/reports/query_report.js';
    const target = path.join(directory, relative);
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.copyFileSync(path.join('.vendor/frappe', relative), target);
    const patch = path.resolve('deploy/upstream/query-report-load-failure.patch');
    execFileSync('git', ['apply', '--check', patch], { cwd: directory });
    execFileSync('git', ['apply', patch], { cwd: directory });
    return fs.readFileSync(target, 'utf8');
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
}
const implementation = reportSource().replace(/^import DataTable .*;$/m, '');

async function loadReport(getSettings, changeRoute = false) {
  let active = ['query-report', 'Stock Ledger'];
  let pending;
  let reportVisible = true;
  const calls = [];
  const frappe = {
    provide() {}, standard_pages: {}, views: { BaseList: class {} },
    get_route: () => active, get_route_str: () => active.join('/'),
    run_serially(tasks) {
      pending = tasks.reduce((previous, task) => previous.then(task), Promise.resolve());
      pending.catch(() => {});
      return pending;
    },
  };
  vm.runInNewContext(implementation, { frappe, window: {}, DataTable: {}, __: value => value, clearInterval });
  const report = new frappe.views.QueryReport();
  Object.assign(report, {
    page: {
      clear_inner_toolbar() {}, clear_menu() {}, clear_actions: () => calls.push('clear actions'),
      clear_fields: () => calls.push('clear fields'), set_title: title => calls.push(title),
    },
    get_menu_items() {}, get_report_doc() {}, get_report_settings: getSettings,
    add_translate_data_checkbox() {}, setup_progress_bar() {}, setup_page_head() {},
    refresh_report: () => calls.push('refresh'),
    add_chart_buttons_to_toolbar() {}, add_card_button_to_toolbar() {},
    toggle_report: enabled => { reportVisible = enabled; },
    toggle_message: (visible, message) => { if (visible) calls.push(message); },
    hide_loading_screen: () => calls.push('hide loading'),
  });
  const result = report.load_report({});
  if (changeRoute) active = ['List', 'Item'];
  await (result ?? pending?.catch(() => {}));
  return { calls, reportVisible, reportName: report.report_name, returnedPromise: !!result?.then };
}

test('a report metadata rejection is handled and clears stale report state', async () => {
  const result = await loadReport(() => Promise.reject());
  assert.equal(result.returnedPromise, true);
  assert.equal(result.reportVisible, false);
  assert.equal(result.reportName, null, 'reopening the failed report must start a complete load');
  assert.deepEqual(result.calls, ['hide loading', 'clear fields', 'clear actions', 'Stock Ledger', 'This report could not be opened.']);
});

test('an allowed report completes native refresh', async () => {
  const result = await loadReport(() => Promise.resolve());
  assert.deepEqual(result.calls, ['refresh']);
});

test('a response for an abandoned route does not replace the current view', async () => {
  const result = await loadReport(() => Promise.reject(), true);
  assert.deepEqual(result.calls, []);
});
