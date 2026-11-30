/* Curated navigation using the native Dock, Sidebar, route and search components. */
(() => {
	const profile = frappe.boot?.distribution_navigation;
	if (!profile) return;
	const allowed = (key, name) => (profile[key] || []).includes(name);
	// Formatted values are read-only; reserve checkbox controls for editable fields and selection.
	frappe.form.formatters.Check = value => frappe.utils.escape_html(__(cint(value) ? "Yes" : "No"));
	// Native list views retain images and account/warehouse trees, with scoped reports.
	const list = frappe.views.ListViewSelect?.prototype;
	if (list) {
		const reports = list.get_reports, views = list.get_views;
		const report_items = list.get_report_items;
		list.get_reports = function () { return reports.call(this).filter(r => allowed("reports", r.title)); };
		list.get_report_items = function () {
			// The curated list only shows report rows from the native saved/related groups.
			return report_items.call(this).flatMap(item => item.options || []);
		};
		list.get_views = function () {
			const result = views.call(this);
			for (const name of Object.keys(result)) {
				if (!["List", "Tree", "Image", "Report"].includes(name)) delete result[name];
			}
			if (result.Report) result.Report.condition = result.Report.condition && this.get_reports().length > 0;
			return result;
		};
	}
	// Keep native transaction actions; omit workflows outside distribution scope.
	const excluded_actions = {
		"Sales Order": ["Work Order", "Project", "Maintenance Visit", "Maintenance Schedule"],
		Customer: ["Opportunity"], "Sales Invoice": ["Maintenance Schedule"],
		"Purchase Receipt": ["Asset", "Asset Movement"],
	};
	const add_button = frappe.ui.form.Form.prototype.add_custom_button;
	frappe.ui.form.Form.prototype.add_custom_button = function (label, ...args) {
		if ((excluded_actions[this.doctype] || []).some(name => label === __(name))) return;
		return add_button.call(this, label, ...args);
	};
	const workspace_shells = { Accounting: "Accounts", Selling: "Selling", Buying: "Buying", Stock: "Stock", Setup: "System Administration" };
	function permitted_result(result) {
		const route = result.route;
		if (result.type === "New") return allowed("doctypes", result.match);
		if (!Array.isArray(route)) return false;
		if (["List", "Form", "Tree"].includes(route[0])) return allowed("doctypes", route[1]);
		if (route[0] === "query-report") return allowed("reports", route[1]);
		if (route[0] === "dashboard-view") return allowed("dashboards", route[1]);
		return allowed("pages", route[0]);
	}
	// Filter returned suggestions, not can_read/can_create (those are also used by forms).
	for (const name of ["get_creatables", "get_search_in_list", "get_doctypes", "get_reports", "get_pages", "get_dashboards", "get_recent_pages", "get_frequent_links"]) {
		const original = frappe.search.utils[name];
		frappe.search.utils[name] = function (...args) { return original.apply(this, args).filter(permitted_result); };
	}
	frappe.search.utils.get_workspaces = () => [];
	for (const [owner, method] of [[frappe.search.utils, "get_global_results"], [frappe.tags.utils, "get_tag_results"]]) {
		const original = owner?.[method];
		if (original) owner[method] = async function (...args) {
			return (await original.apply(this, args)).filter(set => allowed("doctypes", set.title));
		};
	}
	const search_class = frappe.search.SearchDialog;
	if (search_class?.prototype.ensure_global_search_allowed_doctypes) {
		const original = search_class.prototype.ensure_global_search_allowed_doctypes;
		search_class.prototype.ensure_global_search_allowed_doctypes = async function () {
			this._cached_global_search_allowed = (await original.call(this)).filter(name => allowed("doctypes", name));
			return this._cached_global_search_allowed;
		};
	}

	const original_open = frappe.ui.Sidebar.prototype.open_dock_entry;
	// Our composed-path handler below also handles dock rows replaced during a click.
	frappe.ui.Sidebar.prototype.setup_click_away = function () {};
	const original_shell = frappe.ui.Sidebar.prototype.shell_for_route;
	const original_current_shell = frappe.ui.Sidebar.prototype.shell_for_current_route;
	frappe.ui.Sidebar.prototype.shell_for_current_route = function (route) {
		if (this.sidebar_expanded && this.distribution_menu_shell) return this.distribution_menu_shell;
		return original_current_shell.call(this, route);
	};
	frappe.ui.Sidebar.prototype.shell_for_route = function (route) {
		const owner = frappe.boot.entity_module[this.entity_from_route(route)];
		return owner || original_shell.call(this, route);
	};
	function set_section_links_expanded(sidebar, expanded) {
		const $header = sidebar.$sidebar.find(".sidebar-header");
		$header.removeAttr("aria-haspopup").attr({"role": "button", "tabindex": "0", "aria-expanded": String(expanded)})
			.find(".drop-icon").attr("aria-label", __(expanded ? "Collapse links" : "Expand links"))
			.find("svg").css("transform", expanded ? "rotate(180deg)" : "");
		sidebar.$sidebar.find(".body-sidebar-top").toggle(expanded).attr("aria-hidden", String(!expanded));
	}
	frappe.ui.Sidebar.prototype.open_dock_entry = function (entry) {
		if (!entry?.module || !frappe.boot.module_sidebars[entry.module]) return original_open.call(this, entry);
		if (entry.module === "Distribution Dashboard") {
			this.distribution_menu_shell = null;
			this.close();
			original_open.call(this, entry);
			// The current dashboard route may not fire page-change again.
			this.refresh_dock();
			update_expanded();
			return;
		}
		if (this.sidebar_expanded && this.current_module === entry.module) {
			this.close();
		} else {
			this.distribution_menu_shell = entry.module;
			this.select_shell(entry.module);
			this.open();
			this.refresh_dock();
			set_section_links_expanded(this, true);
			this.$sidebar.find(".sidebar-items a:visible").first().trigger("focus");
		}
		update_expanded();
	};
	// Menu editing and app discovery would restore the very features this profile omits.
	frappe.ui.SidebarHeader.prototype.menu_items = () => [];
	// Native indented groups suppress icons, including their children's authored icons.
	const make_item = frappe.ui.sidebar_item.TypeLink.prototype.make;
	frappe.ui.sidebar_item.TypeLink.prototype.make = function () {
		make_item.call(this);
		const $anchor = this.wrapper?.find(".item-anchor").first();
		if (!$anchor?.length || this.item.type === "Spacer" || $anchor.find(".sidebar-item-icon").length) return;
		$('<span class="sidebar-item-icon" aria-hidden="true"></span>')
			.html(frappe.utils.icon(this.item.icon || "list", "sm")).prependTo($anchor);
	};
	frappe.ui.Sidebar.prototype.create_user_menu = function ({ parent, button, side = "top", align = "start" }) {
		new frappe.ui.Dropdown({ trigger: button, side, align, options: [{group:"", options:[
			{name:"profile", label:__("My profile"), icon:"user", onclick:() => frappe.set_route("Form", "User", frappe.session.user)},
			{name:"logout", label:__("Log out"), icon:"log-out", onclick:() => frappe.app.logout()},
		]}], on_open:() => button.addClass("user-menu-active"), on_close:() => button.removeClass("user-menu-active") });
	};
	const filter_connections = frappe.ui.form.Dashboard.prototype.filter_permissions;
	frappe.ui.form.Dashboard.prototype.filter_permissions = function () {
		filter_connections.call(this);
		this.data.transactions = (this.data.transactions || []).map(group => ({...group,
			items: (group.items || []).filter(name => allowed("doctypes", name))})).filter(group => group.items.length);
		this.data.reports = (this.data.reports || []).filter(report => allowed("reports", report.name || report));
	};

	function update_expanded() {
		const sidebar = frappe.app?.sidebar;
		if (!sidebar?.dock) return;
		for (const entry of sidebar.collect_dock_entries(sidebar.dock.app)) {
			sidebar.dock.$items.find(".dock-item").filter((_, el) => el.getAttribute("aria-label") === entry.label)
				.attr("aria-expanded", String(sidebar.sidebar_expanded && sidebar.current_module === entry.module));
		}
	}
	function route_changed() {
		const sidebar = frappe.app?.sidebar;
		if (!sidebar?.wrapper) return;
		if (!sidebar.sidebar_expanded) sidebar.distribution_menu_shell = null;
		update_expanded();
		const route = frappe.get_route();
		if (route[0] === "Workspaces" || !route.length) {
			const shell = workspace_shells[route[route.length - 1]] || frappe.boot.home_shell;
			const target = sidebar.module_landing_route(shell);
			if (target) { frappe.route_flags.replace_route = true; frappe.set_route(target); }
		}
	}
	function setup() {
		const sidebar = frappe.app?.sidebar;
		if (!sidebar?.wrapper) return;
		if (/^\/desk\/?$/.test(location.pathname)) {
			const target = sidebar.module_landing_route(frappe.boot.home_shell);
			if (target) { frappe.route_flags.replace_route = true; frappe.set_route(target); }
			return;
		}
		if (!sidebar.dock?.$dock || document.body.classList.contains("distribution-simple")) return;
		$(document).off(".sidebar-click-away");
		document.body.classList.add("distribution-simple");
		document.addEventListener("click", event => {
			const header = event.target.closest?.(".body-sidebar .sidebar-header");
			if (!header || !sidebar.sidebar_expanded || !sidebar.distribution_menu_shell) return;
			event.preventDefault();
			event.stopImmediatePropagation();
			set_section_links_expanded(sidebar, !sidebar.$sidebar.find(".body-sidebar-top").is(":visible"));
		}, true);
		document.addEventListener("keydown", event => {
			if (sidebar.sidebar_expanded && sidebar.distribution_menu_shell &&
				event.target.matches?.(".body-sidebar .sidebar-header") && ["Enter", " "].includes(event.key)) {
				event.preventDefault();
				event.stopImmediatePropagation();
				set_section_links_expanded(sidebar, !sidebar.$sidebar.find(".body-sidebar-top").is(":visible"));
			}
		}, true);
		sidebar.dock?.set_pinned(true);
		sidebar.close();
		const $toggle = $('<button type="button" class="dock-item distribution-rail-toggle"></button>')
			.append(frappe.utils.icon("panel-left", "sm"))
			.append($('<span class="dock-item-label"></span>').text(__("Collapse sidebar")));
		function collapse(value) {
			document.body.classList.toggle("distribution-rail-small", value);
			$toggle.attr({"aria-label": __(value ? "Expand sidebar" : "Collapse sidebar"), "aria-expanded": String(!value)})
				.find(".dock-item-label").text(__(value ? "Expand sidebar" : "Collapse sidebar"));
			try { localStorage.setItem("distribution-rail-small", value ? "1" : "0"); } catch (_) { /* Private browsing. */ }
			window.dispatchEvent(new Event("resize"));
		}
		$toggle.on("click", () => collapse(!document.body.classList.contains("distribution-rail-small")));
		sidebar.dock?.$dock.find(".dock-logo").after($toggle);
		$('<button type="button" class="dock-item distribution-signout"></button>')
			.attr({"aria-label": __("Sign out"), title: __("Sign out")})
			.append(frappe.utils.icon("log-out", "sm"))
			.on("click", () => frappe.app.logout())
			.append($('<span class="dock-item-label"></span>').text(__("Sign out")))
			.appendTo(sidebar.dock.$dock.find(".dock-user"));
		sidebar.dock.$dock.find(".dock-utilities .dock-item").each((_, el) => {
			$('<span class="dock-item-label"></span>').text(el.getAttribute("aria-label")).appendTo(el);
		});
		let saved = false;
		try { saved = localStorage.getItem("distribution-rail-small") === "1"; } catch (_) { /* Default expanded. */ }
		collapse(saved);
		$(document).on("click.distributionNavigation", (event) => {
			// Native dock refresh replaces its clicked row. The event path still retains
			// the original dock ancestor after that row is detached from the document.
			const inside = event.originalEvent?.composedPath().some(el => el.matches?.(".body-sidebar, .dock, #distribution-dock, .sidebar-panel"));
			if (!inside) {
				sidebar.close(); update_expanded();
			}
		}).on("keydown.distributionNavigation", (event) => {
			if (event.key === "Escape" && sidebar.sidebar_expanded) {
				sidebar.close(); update_expanded();
				sidebar.dock?.$items.find(".dock-item.active").first().trigger("focus");
			}
		});
		$(document).on("page-change.distributionNavigation", () => queueMicrotask(route_changed));
		route_changed();
	}
	$(document).on("app_ready.distributionNavigation page-change.distributionNavigation", () => queueMicrotask(setup));
	$(function () { queueMicrotask(setup); });
})();
