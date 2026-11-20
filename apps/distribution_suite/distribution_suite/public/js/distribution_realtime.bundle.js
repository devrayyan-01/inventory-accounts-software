/* Invalidate visible native reads after committed changes without replacing form handlers. */
(() => {
	if (!frappe.boot?.distribution_navigation) return;
	const doctypes = new Set([
		"Company", "Item", "Item Price", "Price List", "Batch", "Warehouse", "Bin",
		"Customer", "Supplier", "Contact", "Address", "Account", "Bank Account",
		"Sales Order", "Sales Invoice", "Delivery Note", "Quotation",
		"Purchase Order", "Purchase Invoice", "Purchase Receipt", "Supplier Quotation",
		"Stock Entry", "Stock Reconciliation", "Payment Entry", "Journal Entry",
		"Payment Reconciliation", "Bank Transaction", "GL Entry", "Stock Ledger Entry",
		"Payment Ledger Entry", "Serial and Batch Bundle",
	]);
	let timer, running = false, pending = false, started = false;
	let joining = false, retry, retry_delay = 1000, generation = 0;
	const deferred_tree_searches = new WeakSet();
	const live = frappe.distribution_live = {ready: false};
	const route_key = () => JSON.stringify(frappe.get_route());
	const visible = widget => widget.widget?.is(":visible") && !widget.in_customize_mode;
	function subscribe() {
		if (joining || !frappe.realtime.socket.connected) return;
		clearTimeout(retry);
		joining = true;
		const current = generation;
		frappe.realtime.socket.timeout(10000).emit("distribution_subscribe", (error, result) => {
			if (current !== generation) return;
			joining = false;
			live.ready = !error && result?.ok === true;
			if (!live.ready) {
				retry = setTimeout(subscribe, retry_delay);
				retry_delay = Math.min(retry_delay * 2, 30000);
				return;
			}
			retry_delay = 1000;
			// Join acknowledgement precedes this read, closing the missed-event window.
			schedule();
		});
	}
	function schedule() {
		pending = true;
		if (!timer) timer = setTimeout(refresh, 400);
	}
	async function read_tree_node(tree, node, key) {
		// Native get_nodes/load_children has a resolve-only callback; await the rejecting
		// native request instead so a failed read always releases our refresh lock.
		const result = await frappe.call({method: tree.method, args: {
			...tree.args, parent: node.data.value, is_root: node.is_root,
		}});
		if (route_key() !== key) return;
		tree.on_get_node?.(result.message);
		tree.render_node_children(node, result.message);
		tree.set_selected_node(node);
		tree.on_node_render?.(node, false);
	}
	async function refresh_tree(tree, key) {
		if (!tree?.root_node || !tree.nodes) return;
		const depth = node => node.parent_node ? 1 + depth(node.parent_node) : 0;
		const expanded = Object.values(tree.nodes)
			.filter(node => node.expanded && !node.is_root)
			.sort((a, b) => depth(a) - depth(b)).map(node => node.label);
		const selected = tree.selected_node?.label;
		await read_tree_node(tree, tree.root_node, key);
		for (const label of expanded) {
			if (route_key() !== key) return;
			const node = tree.nodes[label];
			if (node?.expandable && (!node.$tree_link || document.body.contains(node.$tree_link[0]))) {
				await read_tree_node(tree, node, key);
			}
		}
		const node = tree.nodes[selected];
		if (route_key() === key && node && (!node.$tree_link || document.body.contains(node.$tree_link[0]))) {
			tree.set_selected_node(node);
			tree.select_link(node);
		}
	}
	function defer_tree_refresh(view, key) {
		if (deferred_tree_searches.has(view) || typeof view.apply_search !== "function") return;
		deferred_tree_searches.add(view);
		const apply_search = view.apply_search, reset_search = view.reset_search;
		function resume() {
			view.apply_search = apply_search;
			if (reset_search) view.reset_search = reset_search;
			deferred_tree_searches.delete(view);
			if (route_key() === key) schedule();
		}
		view.apply_search = function (...args) {
			const result = apply_search.apply(this, args);
			if (!this.search_text) resume();
			return result;
		};
		if (reset_search) view.reset_search = function (...args) {
			const result = reset_search.apply(this, args);
			this.search_text = "";
			resume();
			return result;
		};
	}
	async function refresh() {
		timer = undefined;
		if (!pending || running || document.hidden) return;
		// Do not interrupt an existing native refresh or a dialog being edited.
		if (frappe.request.ajax_count || window.cur_dialog) { schedule(); return; }
		pending = false;
		running = true;
		try {
			const route = frappe.get_route(), key = route_key(), jobs = [];
			const dashboard = route[0] === "dashboard-view" ? frappe.dashboard :
				route[0] === "List" && route[2] === "Dashboard" ? window.cur_list : null;
			if (dashboard && !dashboard.in_customize_mode) {
				for (const card of dashboard.number_card_group?.widgets_list || []) {
					// Custom cards can execute arbitrary methods; only known native reads are live.
					if (visible(card) && ["Document Type", "Report"].includes(card.card_doc?.type)) jobs.push(card.render_card());
				}
				for (const chart of dashboard.chart_group?.widgets_list || []) {
					if (visible(chart) && chart.chart_doc && chart.chart_doc.chart_type !== "Custom") {
						// refresh() rebuilds controls; this native method retains the current filters/range.
						chart.fetch_and_update_chart();
					}
				}
			} else if (route[0] === "List") {
				const list = window.cur_list;
				if (list?.doctype === route[1]) {
					if (list.checked_docnames?.size || list.avoid_realtime_update?.()) schedule();
					else {
						// A committed change invalidates BaseList's three-second same-query throttle.
						list.last_args = null;
						jobs.push(list.refresh());
					}
				}
			} else if (route[0] === "query-report") {
				const report = frappe.query_report;
				if (report?.report_name === route[1] && report.report_doc?.is_standard === "Yes" &&
					!report.prepared_report && !report.prepared_report_name &&
					(!report.report_doc.prepared_report || report.ignore_prepared_report)) {
					// Native refresh reads current filters and does not rebuild or generate a snapshot.
					report.refresh()?.catch(() => {});
				}
			} else if (route[0] === "Tree") {
				const tree = window.cur_tree, view = frappe.views?.trees?.[route[1]];
				// Refresh only after native search finishes using the existing nodes.
				if (view?.search_text && view.$search_input?.val() === "") view.search_text = "";
				if (view?.search_text) defer_tree_refresh(view, key);
				else if (!tree?.args?.doctype || tree.args.doctype === route[1]) jobs.push(refresh_tree(tree, key));
			}
			await Promise.all(jobs);
			// Chart refresh does not return its AJAX promise in the pinned native API.
			await frappe.after_ajax();
		} catch (_) {
			// A failed read can be retried by the next event or native Refresh action.
			console.warn("Live view refresh could not complete.");
		} finally {
			running = false;
			if (pending && !document.hidden) schedule();
		}
	}
	function start() {
		if (started || !frappe.realtime.socket) return;
		started = true;
		frappe.realtime.on("distribution_data_changed", data => { if (doctypes.has(data?.doctype)) schedule(); });
		frappe.realtime.on("connect", subscribe);
		frappe.realtime.on("distribution_subscription_expired", () => { live.ready = false; subscribe(); });
		frappe.realtime.on("disconnect", () => {
			generation++; joining = false; live.ready = false; clearTimeout(retry);
		});
		frappe.router.on("change", () => {
			frappe.after_ajax(schedule);
		});
		window.addEventListener("focus", () => { subscribe(); schedule(); });
		document.addEventListener("visibilitychange", () => {
			if (!document.hidden) { subscribe(); schedule(); }
		});
		subscribe();
	}
	$(document).on("app_ready", start);
	start();
})();
