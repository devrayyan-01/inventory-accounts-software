/* Native form field properties only: values, validation and document events stay native. */
(() => {
	if (frappe.distribution_simple_forms_registered) return;
	frappe.distribution_simple_forms_registered = true;
	const hidden = {
		Company: ["default_holiday_list", "domain", "is_group", "parent_company", "fixed_asset_defaults", "budget_detail", "manufacturing_section", "deferred_accounting_section", "dashboard_tab"],
		Item: ["manufacturing", "variants_section", "quality_tab", "deferred_accounting_section", "is_fixed_asset", "auto_create_assets", "asset_category", "asset_naming_series", "dashboard_tab", "uom_help_html"],
		Customer: ["loyalty_program", "loyalty_program_tier", "lead_name", "opportunity_name"],
		"Sales Invoice": ["loyalty_points_redemption", "subscription_section", "is_pos", "project"],
		"Purchase Invoice": ["project", "subscription_section"],
		"Sales Order": ["project", "skip_delivery_note"],
		"Purchase Order": ["project", "is_subcontracted"],
		"Delivery Note": ["project"],
		"Purchase Receipt": ["project", "is_subcontracted"],
		"Stock Entry": ["work_order", "bom_no", "from_bom", "manufacturing_section", "project"],
		"Print Format": ["print_format_help"],
		"Accounts Settings": [],
		User: [],
	};
	for (const doctype of Object.keys(hidden)) {
		frappe.ui.form.on(doctype, {
			refresh(frm) {
				if (!frappe.boot.distribution_navigation) return;
				if (doctype === "Item") frm.set_df_property("is_stock_item", "description", "Track quantities and inventory value for this product.");
				if (doctype === "Stock Entry") {
					frm.set_query("stock_entry_type", () => ({filters: {purpose: ["in", ["Material Receipt", "Material Issue", "Material Transfer"]]}}));
				}
				for (const field of frm.meta.fields || []) {
					if (/docs\.(erpnext|frappe)|frappeframework\.com|erpnext\.com|youtube\.com|youtu\.be/i.test(field.description || "")) {
						frm.set_df_property(field.fieldname, "description", "");
					}
				}
				for (const name of hidden[doctype]) {
					const field = frm.get_docfield(name);
					if (field && !field.reqd) frm.set_df_property(name, "hidden", 1);
				}
				if (doctype === "Company") {
					frm.set_df_property("company_logo", "hidden", 0);
					frm.set_df_property("company_logo", "description", "Upload your company logo, then save. Remove it to leave the logo space empty.");
					// Keep the native attachment control in the visible Details section.
					frm.fields_dict.company_logo.$wrapper.insertAfter(frm.fields_dict.reporting_currency.$wrapper);
					const field = frm.get_docfield("registration_details");
					if (field && !frm.fields_dict.registration_details.distribution_compact) {
						field.fieldtype = "Small Text";
						field.options = "";
						frm.layout.replace_field("registration_details", field, true);
						frm.fields_dict.registration_details.distribution_compact = true;
					}
					frm.set_df_property("stock_tab", "label", "Inventory");
					frm.set_df_property("buying_and_selling_tab", "label", "Sales & purchases");
					frm.set_df_property("registration_info", "label", "Registration details");
					frm.set_df_property("registration_info", "collapsible", 1);
				}
				for (const tab of frm.layout.tabs || []) {
					if (hidden[doctype].includes(tab.df.fieldname)) tab.df.hidden = 1;
					if (doctype === "Company" && ["stock_tab", "buying_and_selling_tab"].includes(tab.df.fieldname)) {
						tab.label = tab.df.fieldname === "stock_tab" ? "Inventory" : "Sales & purchases";
						tab.tab_link.find(".nav-link").text(__(tab.label));
					}
					tab.refresh();
				}
				frm.layout.set_tab_as_active();
				frm.page.wrapper.addClass("distribution-simple-form");
				frm.page.add_inner_button(__("Details & attachments"), () => {
					frm.page.wrapper.toggleClass("distribution-details-open");
				});
			},
		});
	}
})();
