/* Load the native report class before routing; leave calculations and filters native. */
(() => {
	if (!frappe.boot.distribution_navigation) return;
	function simplify() {
		const report = frappe.views.QueryReport?.prototype;
		if (!report || report.distribution_simple) return;
		report.distribution_simple = true;
		const items = report.get_menu_items;
		report.get_menu_items = function () {
			return items.call(this).filter(item => ["Refresh", "Print", "PDF", "Export"].some(label => item.label === __(label)));
		};
		report.add_card_button_to_toolbar = function () {};
		report.add_chart_buttons_to_toolbar = function () {};
	}
	frappe.require("query_report.bundle.js").then(simplify);
})();
