"""Display names for the permission-filtered desk app metadata."""


def extend_bootinfo(bootinfo):
	app_titles = {"erpnext": "ERP", "frappe": "System Administration"}
	for app in bootinfo.get("app_data", []):
		if app.get("app_name") in app_titles:
			app["app_title"] = app_titles[app["app_name"]]
