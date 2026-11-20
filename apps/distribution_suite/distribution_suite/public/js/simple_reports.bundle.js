/* Load the native report class before routing; leave calculations and filters native. */
(() => {
	if (!frappe.boot.distribution_navigation) return;
	function simplify() {
		const report = frappe.views.QueryReport?.prototype;
		if (!report || report.distribution_simple) return;
		report.distribution_simple = true;
		// The native singleton can retain a throttled refresh while changing reports.
		const setup_filters = report.setup_filters, refresh = report.refresh;
		report.setup_filters = function (...args) {
			this.distribution_filter_report = null;
			const company = frappe.boot.distribution_current_company;
			if (company && this.report_settings?.filters) {
				this.report_settings.filters = this.report_settings.filters.map(df => {
					if (["company", "from_company", "to_company"].includes(df.fieldname))
						return { ...df, default: company, hidden: 1, read_only: 1 };
					if (df.fieldname === "accumulated_in_group_company")
						return { ...df, default: 0, hidden: 1, read_only: 1 };
					return df;
				});
			}
			const result = setup_filters.apply(this, args);
			this.distribution_filter_report = this.report_name;
			return result;
		};
		report.refresh = function (...args) {
			if (this._no_refresh || this.distribution_filter_report !== this.report_name) return Promise.resolve();
			return refresh.apply(this, args);
		};
		const items = report.get_menu_items;
		report.get_menu_items = function () {
			return items.call(this).filter(item => ["Refresh", "Print", "PDF", "Export"].some(label => item.label === __(label)));
		};
		report.add_card_button_to_toolbar = function () {};
		report.add_chart_buttons_to_toolbar = function () {};
	}
	frappe.require("report.bundle.js").then(simplify);
})();
