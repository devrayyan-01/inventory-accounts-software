"""Two independent browser contexts on synthetic acceptance site only. Run after candidate build.

Uses one login copied in memory to avoid invalidating a concurrent Administrator session.
Creates/deletes a synthetic Customer, never financial transactions. No credentials in output.
"""
import argparse
import json
from pathlib import Path
import re
import uuid
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

CHECK = 'startup'
REQUEST_ERRORS = []
BROWSER_STATE = {}


def main():
    global CHECK, BROWSER_STATE
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate', action='store_true', help='Override only the realtime bundle with local candidate source')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    password = (root / '.local/dev/acceptance.localhost.admin_password').read_text().strip()
    origin = 'http://acceptance.localhost:8090'
    checks, errors, names = {}, [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True)
        writer_context = browser.new_context(viewport={'width': 1440, 'height': 950})
        writer = writer_context.new_page()
        def candidate_bundle(page):
            if args.candidate:
                body = (root / 'apps/distribution_suite/distribution_suite/public/js/distribution_realtime.bundle.js').read_text(encoding='utf-8')
                page.route('**/distribution_realtime.bundle.*.js', lambda route: route.fulfill(body=body, content_type='application/javascript'))
        candidate_bundle(writer)
        CHECK = 'login'
        writer.goto(origin + '/login')
        writer.locator('#login_email').fill('Administrator')
        writer.locator('#login_password').fill(password)
        writer.locator('section.for-login').get_by_role('button', name='Continue', exact=True).click()
        writer.wait_for_url('**/desk**', timeout=120000)
        reader_context = browser.new_context(storage_state=writer_context.storage_state(), viewport={'width': 1440, 'height': 950})
        reader = reader_context.new_page()
        candidate_bundle(reader)
        def request_error(response):
            if response.status < 400:
                return
            path = urlsplit(response.url).path
            detail = {'status': response.status, 'path': path}
            if path.startswith('/api/method/frappe.client.'):
                try:
                    data = response.json()
                    detail['error_type'] = data.get('exc_type')
                    messages = [json.loads(entry).get('message', '') for entry in json.loads(data.get('_server_messages', '[]'))]
                    detail['message'] = re.sub('<[^>]+>', '', ' '.join(messages)).replace(password, '[redacted]')[:300]
                except Exception:
                    pass
            REQUEST_ERRORS.append(detail)
        for page in [reader, writer]:
            page.on('response', request_error)
        reader.on('pageerror', lambda error: errors.append({'type': type(error).__name__, 'message': str(error).splitlines()[0].replace(password, '[redacted]')[:200]}))
        reader.on('console', lambda message: errors.append({'type': 'socket_console', 'message': message.text.replace(password, '[redacted]')[:200]}) if message.type == 'error' and 'socket.io' in message.text else None)
        try:
            CHECK = 'native_permission_and_site_isolation'
            guest = browser.new_context()
            denied = guest.request.get(origin + '/api/method/frappe.realtime.has_permission', params={'doctype': 'Customer', 'name': ''})
            checks['native_socket_permission_check_denies_guest'] = denied.status in (401, 403)
            denied = guest.request.get(origin + '/api/method/distribution_suite.realtime.subscription_doctypes')
            checks['app_subscription_denies_guest'] = denied.status in (401, 403)
            guest.close()
            sid = next(cookie['value'] for cookie in writer_context.cookies(origin) if cookie['name'] == 'sid')
            isolation = p.request.new_context()
            replay = isolation.get('http://company-a.localhost:8090/api/method/frappe.auth.get_logged_user', headers={'Cookie': 'sid=' + sid})
            checks['cross_site_session_replay_rejected'] = replay.status in (401, 403)
            isolation.dispose()
            if not all(checks.values()):
                raise AssertionError('Native permission or site isolation check failed')
            CHECK = 'dashboard_setup'
            reader.goto(origin + '/desk/distribution-dashboard/dashboard-view/Accounts')
            reader.wait_for_function('!!frappe.dashboard?.number_card_group?.widgets_list?.length')
            reader.evaluate('frappe.after_ajax()')
            reader.wait_for_timeout(1000)
            CHECK = 'socket_ready'
            reader.wait_for_function('!!frappe.realtime.socket.connected && frappe.distribution_live?.ready', timeout=30000)
            reader.evaluate('''() => {
                window.liveProbe = {events: [], cards: 0, charts: 0, subscriptions: [], nativeEvents: []};
                frappe.realtime.socket.onAnyOutgoing((event, doctype) => {
                    if (doctype === 'Customer') liveProbe.subscriptions.push({event, at: Date.now()});
                });
                frappe.realtime.socket.onAny((event, data) => {
                    if (event === 'list_update' && data?.doctype === 'Customer') liveProbe.nativeEvents.push({event, at: Date.now()});
                });
                frappe.realtime.on('distribution_data_changed', data => liveProbe.events.push(data));
                for (const [group, method, key] of [
                    [frappe.dashboard.number_card_group, 'render_card', 'cards'],
                    [frappe.dashboard.chart_group, 'fetch_and_update_chart', 'charts']]) {
                    for (const widget of group?.widgets_list || []) {
                        const original = widget[method];
                        widget[method] = function(...args) { liveProbe[key]++; return original.apply(this, args); };
                    }
                }
            }''')
            CHECK = 'create_customer'
            name = writer.evaluate('''async label => {
                const [groups, territories] = await Promise.all(['Customer Group', 'Territory'].map(doctype =>
                    frappe.xcall('frappe.client.get_list', {doctype, filters:{is_group:0}, fields:['name'], limit_page_length:1})
                ));
                if (!groups.length || !territories.length) throw Error('Restore fixture needs non-group customer classification');
                const doc = await frappe.xcall('frappe.client.insert', {doc: {
                    doctype:'Customer', customer_name:label, customer_type:'Company',
                    customer_group:groups[0].name, territory:territories[0].name
                }});
                return doc.name;
            }''', 'Live read check ' + uuid.uuid4().hex[:12])
            names.append(name)
            CHECK = 'committed_dashboard_event'
            reader.wait_for_function('liveProbe.events.length > 0 && liveProbe.cards > 0', timeout=30000)
            checks['committed_customer_event_and_dashboard_read'] = True
            checks['doctype_only_event_payload'] = reader.evaluate("liveProbe.events.every(e => Object.keys(e).length === 1 && typeof e.doctype === 'string')")

            def update(label):
                writer.evaluate('''async args => { await frappe.xcall('frappe.client.set_value', {
                    doctype:'Customer', name:args.name, fieldname:'customer_name', value:args.label
                }); }''', {'name': name, 'label': label})

            # Deterministic visibility transition in headless Chromium.
            CHECK = 'hidden_tab_restore'
            reader.evaluate("Object.defineProperty(document, 'hidden', {configurable:true, value:true}); liveProbe.cards = 0")
            update('Live hidden check')
            reader.wait_for_timeout(1000)
            checks['hidden_tab_defers_dashboard'] = reader.evaluate('liveProbe.cards === 0')
            reader.evaluate("delete document.hidden; document.dispatchEvent(new Event('visibilitychange'))")
            reader.wait_for_function('liveProbe.cards > 0')
            checks['visibility_restoration_refreshes'] = True

            CHECK = 'reconnect'
            reader.evaluate('frappe.realtime.socket.disconnect(); liveProbe.cards = 0')
            update('Live reconnect check')
            reader.evaluate('frappe.realtime.socket.connect()')
            reader.wait_for_function('frappe.realtime.socket.connected && frappe.distribution_live?.ready && liveProbe.cards > 0', timeout=30000)
            checks['reconnect_reads_missed_change'] = True

            CHECK = 'native_list'
            reader.evaluate("frappe.set_route('List', 'Customer')")
            reader.wait_for_function("window.cur_list?.doctype === 'Customer' && !!cur_list.filter_area && cur_list.realtime_events_setup")
            reader.evaluate('frappe.after_ajax()')
            reader.evaluate('''async name => {
                const area = cur_list.filter_area;
                await area.clear(false);
                await area.add([['Customer','name','=',name]], false);
                // Finish the native filter debounce before testing a separate committed update.
                area.debounced_refresh_list_view.flush();
                await frappe.after_ajax();
                await cur_list.refresh();
            }''', name)
            reader.evaluate('frappe.after_ajax()')
            reader.wait_for_function('name => cur_list.data.some(row => row.name === name)', arg=name)
            reader.evaluate('liveProbe.listFilters = JSON.stringify(cur_list.filter_area.get())')
            reader.evaluate('''() => {
                liveProbe.listReads = [];
                const original = cur_list.refresh;
                cur_list.refresh = function(...args) {liveProbe.listReads.push(Date.now()); return original.apply(this,args);};
            }''')
            reader.evaluate('liveProbe.listUpdateAt = Date.now()')
            update('Live native list check')
            reader.wait_for_function("cur_list.data.some(row => row.customer_name === 'Live native list check')", timeout=15000)
            checks['native_list_live_update_preserves_filter'] = reader.evaluate('JSON.stringify(cur_list.filter_area.get()) === liveProbe.listFilters')
            reader.evaluate('cur_list.filter_area.clear()')
            reader.evaluate('frappe.after_ajax()')

            CHECK = 'query_report'
            reader.evaluate("frappe.set_route('query-report', 'General Ledger')")
            reader.wait_for_function("frappe.query_report?.report_name === 'General Ledger' && !!frappe.query_report.report_doc && frappe.query_report.filters?.length > 0")
            reader.evaluate('frappe.after_ajax()')
            reader.evaluate('''() => {
                liveProbe.reportFilters = JSON.stringify(frappe.query_report.get_filter_values(false));
                liveProbe.reports = 0;
                const report = frappe.query_report, original = report.refresh;
                report.refresh = function(...args) {liveProbe.reports++; return original.apply(this,args);};
            }''')
            update('Live report check')
            reader.wait_for_function('liveProbe.reports > 0', timeout=30000)
            reader.evaluate('frappe.after_ajax()')
            checks['report_keeps_native_filters'] = reader.evaluate('JSON.stringify(frappe.query_report.get_filter_values(false)) === liveProbe.reportFilters')

            CHECK = 'account_tree'
            reader.evaluate("frappe.set_route('Tree', 'Account')")
            reader.wait_for_function('!!window.cur_tree?.root_node && Object.keys(cur_tree.nodes).length > 1')
            reader.evaluate('frappe.after_ajax()')
            expanded = reader.evaluate('''async () => {
                const node = Object.values(cur_tree.nodes).find(n => !n.is_root && n.expandable);
                if (!node) return null;
                if (!node.expanded) await cur_tree.load_children(node);
                liveProbe.treeArgs = JSON.stringify(cur_tree.args); liveProbe.trees = 0;
                const tree = cur_tree, original = tree.render_node_children;
                tree.render_node_children = function(...args) {liveProbe.trees++; return original.apply(this,args);};
                tree.set_selected_node(tree.root_node); tree.select_link(tree.root_node);
                liveProbe.treeSelected = tree.root_node.label;
                return node.label;
            }''')
            if not expanded:
                raise AssertionError('Restore fixture needs an expandable account group')
            update('Live tree check')
            reader.wait_for_function('liveProbe.trees > 0')
            reader.evaluate('frappe.after_ajax()')
            checks['tree_preserves_expanded_group_and_filters'] = reader.evaluate('''label =>
                cur_tree.nodes[label]?.expanded && JSON.stringify(cur_tree.args) === liveProbe.treeArgs''', expanded)
            checks['tree_preserves_selection_highlight'] = reader.evaluate("cur_tree.selected_node.label === liveProbe.treeSelected && cur_tree.selected_node.$tree_link.hasClass('selected')")

            CHECK = 'tree_search_clear'
            tree_search = reader.locator('input[data-fieldname="tree_search"]:visible')
            tree_search.fill('asset')
            reader.wait_for_function("frappe.views.trees.Account.search_text === 'asset' && frappe.views.trees.Account.search_deep_loaded")
            reader.evaluate("""() => {
                liveProbe.treeSearchRendered = liveProbe.trees;
                liveProbe.treeSearchEvent = false;
                frappe.realtime.on('distribution_data_changed', ({doctype}) => {
                    if (doctype === 'Customer') liveProbe.treeSearchEvent = true;
                });
            }""")
            update('Live tree search check')
            reader.wait_for_function('liveProbe.treeSearchEvent')
            reader.wait_for_timeout(700)
            checks['tree_read_deferred_during_search'] = reader.evaluate('liveProbe.trees === liveProbe.treeSearchRendered')
            tree_search.fill('')
            reader.wait_for_function('liveProbe.trees > liveProbe.treeSearchRendered')
            checks['tree_catches_up_on_search_clear'] = reader.evaluate("frappe.views.trees.Account.search_text === ''")

            CHECK = 'tree_search_reload'
            tree_search.fill('asset')
            reader.wait_for_function("frappe.views.trees.Account.search_text === 'asset'")
            reader.evaluate('liveProbe.treeSearchEvent = false')
            update('Live tree reload check')
            reader.wait_for_function('liveProbe.treeSearchEvent')
            reader.wait_for_timeout(700)
            reader.evaluate('frappe.views.trees.Account.make_tree()')
            reader.wait_for_function("frappe.views.trees.Account.search_text === '' && !!cur_tree.root_node")
            reader.evaluate('frappe.after_ajax()')
            reader.evaluate("""() => {
                liveProbe.trees = 0;
                const original = cur_tree.render_node_children;
                cur_tree.render_node_children = function(...args) {liveProbe.trees++; return original.apply(this,args);};
            }""")
            update('Live tree after reload')
            reader.wait_for_function('liveProbe.trees > 0')
            checks['tree_reload_clears_stale_search_and_updates'] = True

            CHECK = 'dirty_form'
            reader.evaluate("args => frappe.set_route('Form', 'Customer', args)", name)
            reader.wait_for_function('name => window.cur_frm?.doc?.name === name', arg=name)
            reader.evaluate('frappe.after_ajax()')
            reader.evaluate("cur_frm.set_value('customer_name', 'Unsaved live read draft')")
            update('Live committed edit')
            reader.wait_for_timeout(1200)
            checks['unsaved_form_is_preserved'] = reader.evaluate("cur_frm.is_dirty() && cur_frm.doc.customer_name === 'Unsaved live read draft'")
            CHECK = 'delete_customer'
            reader.evaluate('cur_frm.reload_doc()')
            reader.evaluate("frappe.set_route('dashboard-view', 'Accounts')")
            reader.wait_for_function("frappe.get_route()[0] === 'dashboard-view'")
            reader.evaluate('frappe.after_ajax()')
            reader.wait_for_timeout(600)
            reader.evaluate('liveProbe.events = []')
            writer.evaluate("async name => {await frappe.xcall('frappe.client.delete', {doctype:'Customer', name});}", name)
            names.remove(name)
            reader.wait_for_function("liveProbe.events.some(e => e.doctype === 'Customer')")
            checks['committed_delete_emits_hint'] = True
            checks['no_browser_errors'] = not errors
        except Exception:
            try:
                server_label = writer.evaluate("async name => (await frappe.xcall('frappe.client.get_value',{doctype:'Customer',filters:{name},fieldname:'customer_name'}))?.customer_name", name) if names else None
                BROWSER_STATE = reader.evaluate('''() => ({
                    socket_connected: !!frappe.realtime?.socket?.connected,
                    socket_namespace: frappe.realtime?.socket?.nsp,
                    socket_host: frappe.realtime?.get_host(),
                    socket_manager_state: frappe.realtime?.socket?.io?._readyState,
                    socket_transport: frappe.realtime?.socket?.io?.engine?.transport?.name,
                    custom_event_listeners: frappe.realtime?.socket?.listeners('distribution_data_changed').length,
                    events_seen: window.liveProbe?.events?.length,
                    event_doctypes: window.liveProbe?.events?.map(e => e.doctype),
                    cards_refreshed: window.liveProbe?.cards,
                    charts_refreshed: window.liveProbe?.charts,
                    dashboard_card_count: frappe.dashboard?.number_card_group?.widgets_list?.length,
                    card_types: frappe.dashboard?.number_card_group?.widgets_list?.map(w => w.card_doc?.type),
                    customer_read_permission: frappe.model.can_read('Customer'),
                    boot_profile_present: !!frappe.boot?.distribution_navigation,
                    realtime_bundle_present: [...document.scripts].some(s => s.src.includes('distribution_realtime.bundle'))
                    ,route: frappe.get_route(), list_doctype: window.cur_list?.doctype,
                    list_rows: window.cur_list?.data?.length,
                    list_fields: window.cur_list?.data?.[0] ? Object.keys(cur_list.data[0]) : [],
                    list_customer_titles: window.cur_list?.doctype === 'Customer' ? cur_list.data?.map(row => row.customer_name) : [],
                    list_realtime_setup: window.cur_list?.realtime_events_setup,
                    list_realtime_handlers: frappe.realtime?.socket?.listeners('list_update').length,
                    list_pending_refreshes: window.cur_list?.pending_document_refreshes?.length,
                    list_filter_editing: window.cur_list?.filter_area?.is_being_edited?.(),
                    list_disable_auto_refresh: window.cur_list?.list_view_settings?.disable_auto_refresh,
                    native_list_checked_count: window.cur_list?.checked_docnames?.size,
                    native_list_disable_update: window.cur_list?.disable_list_update,
                    list_update_at: window.liveProbe?.listUpdateAt,
                    subscriptions: window.liveProbe?.subscriptions,
                    native_events: window.liveProbe?.nativeEvents
                    ,tree_search_text:frappe.views?.trees?.Account?.search_text, tree_input:frappe.views?.trees?.Account?.$search_input?.val(), tree_root:!!window.cur_tree?.root_node, tree_refreshes:window.liveProbe?.trees,
                    list_reads: window.liveProbe?.listReads,
                    list_filters: window.cur_list?.filter_area?.get(),
                    live_ready: frappe.distribution_live?.ready
                })''')
                BROWSER_STATE['synthetic_server_label'] = server_label
                BROWSER_STATE['page_errors'] = errors
                BROWSER_STATE['completed_checks'] = checks
            except Exception:
                BROWSER_STATE = {'probe_failed': True, 'page_errors': errors}
            raise
        finally:
            for name in names:
                writer.evaluate("async name => {await frappe.xcall('frappe.client.delete', {doctype:'Customer', name});}", name)
            reader_context.close()
            writer_context.close()
            browser.close()
    print(json.dumps({'checks': checks, 'passed': all(checks.values())}, indent=2))
    if not checks or not all(checks.values()):
        raise SystemExit(1)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Playwright exceptions can include filled input; print only the exception class.
        print(json.dumps({'passed': False, 'failed_check': CHECK, 'error_type': type(error).__name__, 'request_errors': REQUEST_ERRORS[-8:], 'browser_state': BROWSER_STATE}))
        raise SystemExit(1) from None
