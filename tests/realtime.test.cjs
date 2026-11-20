const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = () => fs.readFileSync('apps/distribution_suite/distribution_suite/public/js/distribution_realtime.bundle.js', 'utf8');

function desk(route = ['dashboard-view', 'Accounts']) {
  const events = {}, dom = {}, win = {}, timers = new Map(), subscriptions = [], warnings = [], outgoing = [], acknowledgements = [];
  let id = 0, currentRoute = route;
  const document = {hidden: false, body: {contains: () => true}, addEventListener: (e, fn) => dom[e] = fn};
  const window = {addEventListener: (e, fn) => win[e] = fn};
  const frappe = {
    boot: {distribution_navigation: {}},
    realtime: {socket: {connected:true, onAnyOutgoing: fn => outgoing.push(fn), timeout: () => ({emit:(event,callback)=>{
      subscriptions.push(event); acknowledgements.push(callback);
    }})}, on: (e, fn) => events[e] = fn, doctype_subscribe: dt => subscriptions.push(dt)},
    router: {on: (e, fn) => events.route = fn},
    get_route: () => currentRoute, after_ajax: () => Promise.resolve(),
    model: {can_read: () => true}, request: {ajax_count: 0},
  };
  const context = {frappe, document, window, console: {...console, warn: message => warnings.push(message)},
    setTimeout: fn => {timers.set(++id, fn); return id;}, clearTimeout: i => timers.delete(i), queueMicrotask,
    $: () => ({on: () => {}})};
  vm.runInNewContext(source(), context);
  return {frappe, context, document, window, events, dom, win, subscriptions, warnings, outgoing, acknowledgements,
    route: r => {currentRoute = r;},
    flush: async () => {const batch = [...timers.values()]; timers.clear(); for(const fn of batch) await fn(); await new Promise(resolve => setImmediate(resolve));},
    change: dt => events.distribution_data_changed({doctype: dt}), timers};
}

test('waits for server acknowledgement, retries failures and catches up after joining', async () => {
  const d = desk(['List','Customer','List']); let reads=0;
  d.window.cur_list={doctype:'Customer',refresh:async()=>reads++};
  assert.deepEqual(d.subscriptions,['distribution_subscribe']);
  assert.equal(d.frappe.distribution_live.ready,false);
  d.acknowledgements.shift()(Error('timeout')); await d.flush();
  assert.equal(d.subscriptions.length,2); assert.equal(reads,0);
  d.acknowledgements.shift()(null,{ok:true,doctypes:['Customer']}); await d.flush();
  assert.equal(d.frappe.distribution_live.ready,true); assert.equal(reads,1);
});

test('ignores stale acknowledgements after disconnect and joins again', async () => {
  const d=desk(), old=d.acknowledgements.shift();
  d.frappe.realtime.socket.connected=false; d.events.disconnect();
  old(null,{ok:true,doctypes:['Customer']});
  assert.equal(d.frappe.distribution_live.ready,false);
  d.frappe.realtime.socket.connected=true; d.events.connect();
  assert.equal(d.subscriptions.length,2);
  d.acknowledgements.shift()(null,{ok:true,doctypes:['Customer']});
  assert.equal(d.frappe.distribution_live.ready,true);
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

test('leaves dirty forms, custom methods and prepared snapshots untouched', async () => {
  const d = desk(['Form', 'Sales Invoice', 'DRAFT']); let calls = 0;
  d.context.cur_frm = {is_dirty: () => true, reload_doc: () => calls++};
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

test('list catch-up retains native state and defers while selecting or editing', async()=>{
  const d=desk(['List','Customer','List']); let reads=0, editing=true;
  const filters={name:'customer'}, selected=new Set();
  d.window.cur_list={doctype:'Customer',checked_docnames:selected,avoid_realtime_update:()=>editing,
    filters,refresh:async()=>{reads++; assert.equal(d.window.cur_list.filters,filters);}};
  d.change('Customer'); await d.flush(); assert.equal(reads,0);
  editing=false; selected.add('customer'); await d.flush(); assert.equal(reads,0);
  selected.clear(); await d.flush(); assert.equal(reads,1);
});

test('committed list invalidation bypasses native identical-request throttle', async()=>{
  const d=desk(['List','Customer','List']); let reads=0;
  d.window.cur_list={doctype:'Customer',last_args:'same recent request',refresh:async function(){
    if(this.last_args) return;
    reads++;
  }};
  d.change('Customer'); await d.flush(); assert.equal(reads,1);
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

test('active native tree search coalesces live reads and resumes when cleared', async () => {
  const d = desk(['Tree', 'Account']);
  const view = {search_text: 'Cash', search_deep_loaded: true, apply_search(text) { this.search_text = text; }};
  const root = {label: 'root', is_root: true, data: {value: 'root'}};
  let reads = 0;
  d.frappe.views = {trees: {Account: view}};
  d.frappe.call = async () => {reads++; return {message: []};};
  d.window.cur_tree = {root_node: root, nodes: {root}, render_node_children() {}, set_selected_node() {}};
  d.change('Account'); await d.flush();
  d.change('Account'); await d.flush();
  assert.equal(reads, 0);
  assert.equal(view.search_text, 'Cash');
  assert.equal(view.search_deep_loaded, true);
  assert.equal(d.timers.size, 0, 'a visible search does not poll');
  view.apply_search('Cash at bank'); await d.flush();
  assert.equal(reads, 0);
  view.apply_search(''); await d.flush();
  assert.equal(reads, 1, 'clearing search applies the pending refresh without another socket event');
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


test('native tree reload clears deferred search and permits later updates', async () => {
  const d = desk(['Tree', 'Account']);
  const view = {search_text: 'Cash', apply_search(text) {this.search_text = text;}, reset_search() {this.input = '';}};
  const root = {label: 'root', is_root: true, data: {value: 'root'}};
  let reads = 0;
  d.frappe.views = {trees: {Account: view}};
  d.frappe.call = async () => {reads++; return {message: []};};
  d.window.cur_tree = {root_node: root, nodes: {root}, render_node_children() {}, set_selected_node() {}};
  d.change('Account'); await d.flush();
  view.reset_search(); await d.flush();
  assert.equal(view.search_text, '');
  assert.equal(reads, 1);
  d.change('Account'); await d.flush();
  assert.equal(reads, 2);
});


test('tree reload before deferred refresh trusts the cleared native input', async () => {
  const d = desk(['Tree', 'Account']);
  const view = {search_text: 'Cash', $search_input: {val: () => ''}, apply_search() {}};
  const root = {label: 'root', is_root: true, data: {value: 'root'}};
  let reads = 0;
  d.frappe.views = {trees: {Account: view}};
  d.frappe.call = async () => {reads++; return {message: []};};
  d.window.cur_tree = {root_node: root, nodes: {root}, render_node_children() {}, set_selected_node() {}};
  d.change('Account'); await d.flush();
  assert.equal(reads, 1);
  assert.equal(view.search_text, '');
});
