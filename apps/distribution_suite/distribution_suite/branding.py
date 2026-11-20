"""Display names for the permission-filtered desk app metadata."""


def extend_bootinfo(bootinfo):
	import frappe
	default_colour = frappe.conf.get("distribution_default_colour")
	if default_colour in {"orange", "savtech"}:
		bootinfo["distribution_default_colour"] = default_colour
	app_titles = {"erpnext": "ERP System", "frappe": "System Administration"}
	for app in bootinfo.get("app_data", []):
		if app.get("app_name") in app_titles:
			app["app_title"] = app_titles[app["app_name"]]
		if app.get("app_name") == "erpnext":
			app["app_logo_url"] = "/assets/distribution_suite/images/savtech.svg"
	if bootinfo.get("setup_complete", bootinfo.get("sysdefaults", {}).get("setup_complete")):
		from distribution_suite.company_scope import get_current_company
		company = get_current_company()
		bootinfo["distribution_current_company"] = (company["name"] if company and frappe.has_permission(
			"Company", ptype="read", doc=company["name"]) else None)
		from distribution_suite.navigation import configure_navigation
		configure_navigation(bootinfo)


def apply_terminology_metadata():
	"""Update only the upstream-authored onboarding heading, preserving custom titles."""
	import frappe

	if frappe.db.get_value("Module Onboarding", "Stock Onboarding", "title") == "Keep track of your stock":
		frappe.db.set_value("Module Onboarding", "Stock Onboarding", "title", "Keep track of your inventory")
		frappe.clear_document_cache("Module Onboarding", "Stock Onboarding")

	# Shared product presentation; company records and setup completion stay untouched.
	logo = "/assets/distribution_suite/images/savtech.svg"
	for doctype, values in {
		"Website Settings": {"app_name": "ERP System", "app_logo": logo, "favicon": logo,
			"show_footer_on_login": 0, "footer_powered": "ERP System"},
		"System Settings": {"app_name": "ERP System", "enable_onboarding": 0, "disable_product_suggestion": 1},
		"Navbar Settings": {"app_logo": logo},
	}.items():
		for field, value in values.items():
			if frappe.get_meta(doctype).has_field(field):
				frappe.db.set_single_value(doctype, field, value)
		frappe.clear_document_cache(doctype, doctype)
	frappe.clear_cache()
