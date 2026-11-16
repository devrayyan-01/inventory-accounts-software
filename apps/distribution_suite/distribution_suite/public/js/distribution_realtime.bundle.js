/* Invalidate visible read views; native ListView and Form own their realtime handlers. */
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
	const route_key = () => JSON.stringify(frappe.get_route());
	const visible = widget => widget.widget?.is(":visible") && !widget.in_customize_mode;
	function subscribe() {
		for (const doctype of doctypes) {
			// Boot is only a request filter; the socket server checks permission before joining.
			if (frappe.model.can_read(doctype)) frappe.realtime.doctype_subscribe(doctype);
		}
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
			} else if (route[0] === "query-report") {
				const report = frappe.query_report;
				if (report?.report_name === route[1] && report.report_doc?.is_standard === "Yes" &&
					!report.prepared_report && !report.prepared_report_name &&
					(!report.report_doc.prepared_report || report.ignore_prepared_report)) {
					// Native refresh reads current filters and does not rebuild or generate a snapshot.
					report.refresh()?.catch(() => {});
				}
			} else if (route[0] === "Tree") {
				const tree = window.cur_tree;
				// Search applies styles to the current nodes and may deep-load extra branches.
				// Keep that native result intact until search clears and the next invalidation.
				if (!frappe.views?.trees?.[route[1]]?.search_text &&
					(!tree?.args?.doctype || tree.args.doctype === route[1])) jobs.push(refresh_tree(tree, key));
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
		// A previous ListView may leave its room from a delayed refresh after navigation.
		// Rejoin our independent subscription after that leave without replacing native APIs.
		frappe.realtime.socket.onAnyOutgoing((event, doctype) => {
			if (event === "doctype_unsubscribe" && doctypes.has(doctype)) {
				queueMicrotask(() => {
					if (frappe.model.can_read(doctype)) {
						frappe.realtime.doctype_subscribe(doctype);
						// Recover any invalidation arriving during the permission-checked rejoin.
						schedule();
					}
				});
			}
		});
		frappe.realtime.on("distribution_data_changed", data => { if (doctypes.has(data?.doctype)) schedule(); });
		frappe.realtime.on("connect", () => { subscribe(); schedule(); });
		frappe.router.on("change", () => {
			// Native lists may leave a shared doctype room when switching views.
			frappe.after_ajax(() => { subscribe(); schedule(); });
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
