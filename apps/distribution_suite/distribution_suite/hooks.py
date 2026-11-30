app_name = "distribution_suite"
app_title = "Distribution Suite"
app_publisher = "devrayyan-01"
app_description = "Pharmaceutical and surgical distribution extensions"
app_email = "development@example.invalid"
app_license = "gpl-3.0"

extend_bootinfo = "distribution_suite.branding.extend_bootinfo"
after_install = "distribution_suite.branding.apply_terminology_metadata"
after_migrate = "distribution_suite.branding.apply_terminology_metadata"
jinja = {"methods": ["distribution_suite.company_branding.get_company_splash_brand"]}

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "distribution_suite",
# 		"logo": "/assets/distribution_suite/logo.png",
# 		"title": "Distribution Suite",
# 		"route": "/distribution_suite",
# 		"has_permission": "distribution_suite.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `distribution_suite/dock/distribution_suite/distribution_suite.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
_scroll_grips_css = "/assets/distribution_suite/css/scroll_grips.css"
app_include_css = ["distribution_desk.bundle.css", "navigation_details.bundle.css", _scroll_grips_css]
web_include_css = ["/assets/distribution_suite/css/login.css", _scroll_grips_css]
app_include_js = ["direct_entry.bundle.js", "distribution_desk.bundle.js", "distribution_navigation.bundle.js", "simple_reports.bundle.js", "distribution_realtime.bundle.js", "navigation_details.bundle.js"]
doc_events = {"*": {event: "distribution_suite.realtime.notify_data_changed" for event in (
    "on_update", "on_cancel", "on_update_after_submit", "on_change", "after_delete",
)}, "Company": {"before_insert": "distribution_suite.company_scope.prevent_extra_company"},
    "Prepared Report": {"validate": "distribution_suite.report_scope.guard_prepared_report"},
    "Delivery Note": {"before_submit": "distribution_suite.distribution.policy.validate_outbound"},
    "Sales Invoice": {"before_submit": "distribution_suite.distribution.policy.validate_outbound"},
    "Bank Transaction": {"validate": "distribution_suite.distribution.bank_import.reject_duplicate_transaction"}}
permission_query_conditions = {
    "Company": "distribution_suite.company_scope.company_query_condition",
    "Prepared Report": "distribution_suite.report_scope.prepared_report_query_condition",
    "File": "distribution_suite.report_scope.prepared_file_query_condition",
}
has_permission = {
    "Company": "distribution_suite.company_scope.company_has_permission",
    "Prepared Report": "distribution_suite.report_scope.prepared_report_has_permission",
    "File": "distribution_suite.report_scope.prepared_file_has_permission",
}
override_whitelisted_methods = {
    "erpnext.accounts.doctype.bank_transaction.bank_transaction_upload.create_bank_entries": "distribution_suite.distribution.bank_import.create_bank_entries",
    "frappe.desk.query_report.run": "distribution_suite.report_scope.run",
    "frappe.desk.query_report.export_query": "distribution_suite.report_scope.export_query",
    "frappe.core.doctype.prepared_report.prepared_report.make_prepared_report": "distribution_suite.report_scope.make_prepared_report",
    "frappe.core.doctype.prepared_report.prepared_report.get_reports_in_queued_state": "distribution_suite.report_scope.get_reports_in_queued_state",
}
extend_doctype_class = {"Report": ["distribution_suite.report_scope.ReportCompanyScope"]}
doctype_js = {name: "public/js/simple_forms.js" for name in [
    "Company", "Item", "Customer", "Sales Invoice", "Purchase Invoice", "Sales Order",
    "Purchase Order", "Delivery Note", "Purchase Receipt", "Print Format", "Accounts Settings", "User", "Stock Entry",
]}
page_js = {"dashboard-view": "public/js/simple_dashboard.js"}

# include js, css files in header of web template
# web_include_css = "/assets/distribution_suite/css/distribution_suite.css"
# web_include_js = "/assets/distribution_suite/js/distribution_suite.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "distribution_suite/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "distribution_suite/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "distribution_suite.utils.jinja_methods",
# 	"filters": "distribution_suite.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "distribution_suite.install.before_install"
# after_install = "distribution_suite.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "distribution_suite.uninstall.before_uninstall"
# after_uninstall = "distribution_suite.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "distribution_suite.utils.before_app_install"
# after_app_install = "distribution_suite.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "distribution_suite.utils.before_app_uninstall"
# after_app_uninstall = "distribution_suite.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "distribution_suite.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "distribution_suite.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "distribution_suite.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["distribution_suite.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"distribution_suite.tasks.all"
# 	],
# 	"daily": [
# 		"distribution_suite.tasks.daily"
# 	],
# 	"hourly": [
# 		"distribution_suite.tasks.hourly"
# 	],
# 	"weekly": [
# 		"distribution_suite.tasks.weekly"
# 	],
# 	"monthly": [
# 		"distribution_suite.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "distribution_suite.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "distribution_suite.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "distribution_suite.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "distribution_suite.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["distribution_suite.utils.before_request"]
# after_request = ["distribution_suite.utils.after_request"]

# Job Events
# ----------
# before_job = ["distribution_suite.utils.before_job"]
# after_job = ["distribution_suite.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"distribution_suite.auth.validate"
# ]

# on_social_login = "distribution_suite.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []
