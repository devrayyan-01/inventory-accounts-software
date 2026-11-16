/* Retain the native dashboard widgets; remove dashboard builders and discovery. */
(() => {
	if (!frappe.boot.distribution_navigation) return;
	const load = frappe.pages["dashboard-view"].on_page_load;
	frappe.pages["dashboard-view"].on_page_load = function (wrapper) {
		load.call(this, wrapper);
		frappe.dashboard.set_dropdown = function () {
			this.page.clear_menu();
			this.page.add_menu_item(__("Refresh All"), () => {
				this.chart_group?.widgets_list.forEach(chart => chart.refresh());
				this.number_card_group?.widgets_list.forEach(card => card.render_card());
			});
		};
		frappe.dashboard.set_breadcrumbs = function () {
			this.page.set_breadcrumbs([{label:__("Dashboard")}]);
		};
	};
})();
