const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = () => fs.readFileSync('apps/distribution_suite/distribution_suite/public/js/distribution_realtime.bundle.js', 'utf8');

function desk(route = ['dashboard-view', 'Accounts']) {
  const events = {}, dom = {}, win = {}, timers = new Map(), subscriptions = [], warnings = [], outgoing = [];
  let id = 0, currentRoute = route;
  const document = {hidden: false, body: {contains: () => true}, addEventListener: (e, fn) => dom[e] = fn};
  const window = {addEventListener: (e, fn) => win[e] = fn};
  const frappe = {
    boot: {distribution_navigation: {}},
    realtime: {socket: {onAnyOutgoing: fn => outgoing.push(fn)}, on: (e, fn) => events[e] = fn, doctype_subscribe: dt => subscriptions.push(dt)},
    router: {on: (e, fn) => events.route = fn},
    get_route: () => currentRoute, after_ajax: () => Promise.resolve(),
    model: {can_read: () => true}, request: {ajax_count: 0},
  };
  const context = {frappe, document, window, console: {...console, warn: message => warnings.push(message)},
    setTimeout: fn => {timers.set(++id, fn); return id;}, clearTimeout: i => timers.delete(i), queueMicrotask,
    $: () => ({on: () => {}})};
  vm.runInNewContext(source(), context);
  return {frappe, context, document, window, events, dom, win, subscriptions, warnings, outgoing,
    route: r => {currentRoute = r;},
    flush: async () => {const batch = [...timers.values()]; timers.clear(); for(const fn of batch) await fn(); await new Promise(resolve => setImmediate(resolve));},
    change: dt => events.distribution_data_changed({doctype: dt}), timers};
}

test('uses permission-checked subscriptions and reconnects without replacing native handlers', async () => {
  const d = desk();
  assert.ok(d.subscriptions.includes('GL Entry'));
  assert.ok(d.subscriptions.includes('Stock Ledger Entry'));
  assert.equal(d.events.list_update, undefined);
  const before = d.subscriptions.length;
  d.events.connect();
  assert.ok(d.subscriptions.length > before);
});

test('retains custom room ownership after a delayed native list unsubscribe', async () => {
  const d = desk(); const before = d.subscriptions.length;
  for (const listener of d.outgoing) listener('doctype_unsubscribe', 'Customer');
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(d.subscriptions.length, before + 1);
  assert.equal(d.subscriptions.at(-1), 'Customer');
  assert.ok(d.timers.size > 0);
  for (const listener of d.outgoing) listener('doctype_unsubscribe', 'User');
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(d.subscriptions.length, before + 1);
});

test('coalesces events, retains chart filters and avoids concurrent refresh', async () => {
  const d = desk(); let cards = 0, charts = 0, finish;
  const filters = {company: 'A', from_date: '2026-01-01'};
  const chart = {chart_doc: {}, widget: {is: () => true}, filters, fetch_and_update_chart() {charts++; assert.equal(this.filters, filters);}};
  d.frappe.dashboard = {chart_group: {widgets_list: [chart]}, number_card_group: {widgets_list: [
    {card_doc: {type: 'Document Type'}, widget: {is: () => true}, render_card: () => {cards++; return new Promise(r => finish = r);}}
  ]}};
  d.change('Sales Invoice'); d.change('GL Entry');
  const first = d.flush(); await new Promise(r => setImmediate(r));
  d.change('Sales Invoice'); await d.flush();
  assert.equal(cards, 1); assert.equal(charts, 1);
  finish(); await first;
  assert.ok(d.timers.size > 0);
});

test('continuous events keep the first bounded refresh deadline', async () => {
  const d = desk(['query-report', 'General Ledger']); let calls = 0;
  d.frappe.query_report = {report_name:'General Ledger', report_doc:{is_standard:'Yes'}, refresh:async () => calls++};
  d.change('GL Entry'); const deadline = [...d.timers.keys()][0];
  for (let i = 0; i < 100; i++) d.change('GL Entry');
  assert.deepEqual([...d.timers.keys()], [deadline]);
  await d.flush(); assert.equal(calls, 1);
});

test('defers hidden tabs and refreshes on visibility restoration and focus', async () => {
  const d = desk(['query-report', 'General Ledger']); let calls = 0;
  d.frappe.query_report = {report_name: 'General Ledger', report_doc: {is_standard: 'Yes'}, refresh: async () => calls++};
  d.document.hidden = true; d.change('GL Entry'); await d.flush(); assert.equal(calls, 0);
  d.document.hidden = false; d.dom.visibilitychange(); await d.flush(); assert.equal(calls, 1);
  d.win.focus(); await d.flush(); assert.equal(calls, 2);
});

test('leaves dirty forms, native lists, custom methods and prepared snapshots untouched', async () => {
  const d = desk(['Form', 'Sales Invoice', 'DRAFT']); let calls = 0;
  d.context.cur_frm = {is_dirty: () => true, reload_doc: () => calls++};
  d.change('Sales Invoice'); await d.flush(); assert.equal(calls, 0);
  d.route(['List', 'Sales Invoice']); d.window.cur_list = {refresh: () => calls++};
  d.change('Sales Invoice'); await d.flush(); assert.equal(calls, 0);
  d.route(['query-report', 'General Ledger']);
  for(const flag of ['prepared_report', 'prepared_report_name']) {
    d.frappe.query_report = {report_name: 'General Ledger', report_doc: {is_standard: 'Yes'}, [flag]: true, refresh: () => calls++};
    d.change('GL Entry'); await d.flush();
  }
  assert.equal(calls, 0);
  d.route(['dashboard-view', 'Accounts']);
  d.frappe.dashboard = {number_card_group: {widgets_list: [{card_doc: {type: 'Custom'}, widget: {is: () => true}, render_card: () => calls++}]}};
  d.change('GL Entry'); await d.flush(); assert.equal(calls, 0);
});

test('refreshes account tree through native reads and restores expanded branches', async () => {
  const d = desk(['Tree', 'Account']); const loaded = [];
  const root = {label: 'root', is_root: true, expanded: true};
  const child = {label: 'Assets', parent_node: root, expanded: true, expandable: true};
  const nested = {label: 'Cash', parent_node: child, expanded: true, expandable: true};
  const tree = {root_node: root, nodes: {root, Assets: child, Cash: nested}, selected_node: child,
    load_children: async node => {loaded.push(node.label);},
    render_node_children: node => {loaded.push(node.label); tree.highlighted = node.label;},
    set_selected_node: node => {tree.selected_node = node;}, select_link: node => {tree.highlighted = node.label;}};
  root.data = {value:'root'}; child.data = {value:'Assets'}; nested.data = {value:'Cash'};
  d.frappe.call = async () => ({message: []});
  d.window.cur_tree = tree;
  d.change('Account'); await d.flush();
  assert.deepEqual(loaded, ['root', 'Assets', 'Cash']);
  assert.equal(tree.selected_node.label, 'Assets');
  assert.equal(tree.highlighted, 'Assets');
});

test('failed tree read releases refresh lock so a later event retries', async () => {
  const d = desk(['Tree', 'Account']); let calls = 0, fail = true;
  const root = {label:'root', data:{value:'root'}, is_root:true};
  d.frappe.call = async options => {
    calls++;
    assert.equal(options.method, 'native.read');
    assert.equal(options.args.parent, 'root'); assert.equal(options.args.doctype, 'Account');
    if (fail) throw Error('read failed'); return {message:[]};
  };
  d.window.cur_tree = {root_node:root, nodes:{root}, args:{doctype:'Account'}, method:'native.read',
    load_children: () => new Promise(() => {}), render_node_children: () => {},
    set_selected_node: () => {}, select_link: () => {}};
  d.change('Account'); const first = d.flush();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(calls, 1);
  await first;
  assert.equal(d.warnings.length, 1);
  fail = false; d.change('Account'); await d.flush();
  assert.equal(calls, 2);
});

test('active native tree search defers live reads without changing search state', async () => {
  const d = desk(['Tree', 'Account']); let calls = 0;
  d.frappe.views = {trees: {Account: {search_text:'Cash', search_deep_loaded:true}}};
  d.window.cur_tree = {root_node:{}, nodes:{}, load_children:async () => calls++};
  d.change('Account'); await d.flush();
  assert.equal(calls, 0);
  assert.equal(d.frappe.views.trees.Account.search_text, 'Cash');
  assert.equal(d.frappe.views.trees.Account.search_deep_loaded, true);
});

test('waits for existing native requests and ignores unrelated invalidations', async () => {
  const d = desk(['query-report', 'Stock Balance']); let calls = 0;
  d.frappe.query_report = {report_name: 'Stock Balance', report_doc: {is_standard: 'Yes'}, refresh: async () => calls++};
  d.change('User'); await d.flush(); assert.equal(calls, 0);
  d.frappe.request.ajax_count = 1; d.change('Stock Ledger Entry'); await d.flush(); assert.equal(calls, 0);
  d.frappe.request.ajax_count = 0; await d.flush(); assert.equal(calls, 1);
  d.frappe.query_report.report_doc.prepared_report = true;
  d.change('Stock Ledger Entry'); await d.flush(); assert.equal(calls, 1);
});
