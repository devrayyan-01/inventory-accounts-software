"""Resolve the company belonging to this site without guessing on Demo."""

import frappe


def _company(name):
	if not isinstance(name, str) or not name.strip():
		return None
	company = frappe.db.get_value("Company", name, ["name", "is_group", "company_logo"], as_dict=True)
	return company if company and not company["is_group"] else None


def get_current_company():
	"""Return the site-configured or sole non-group company; otherwise None."""
	configured = frappe.conf.get("distribution_company")
	if configured:
		return _company(configured)  # A bad site setting must not fall through to another company.
	companies = frappe.get_all("Company", filters={"is_group": 0}, fields=["name", "company_logo"], limit_page_length=2)
	return _company(companies[0]["name"]) if len(companies) == 1 else None


def require_current_company(requested=None):
	"""Reject ambiguous sites and mismatched report/API company filters."""
	company = get_current_company()
	if not company or (requested and requested != company["name"]):
		frappe.throw("Current company is not configured or the requested company differs.", frappe.PermissionError)
	if not frappe.has_permission("Company", ptype="read", doc=company["name"]):
		frappe.throw("Company is not accessible.", frappe.PermissionError)
	return company["name"]


def company_query_condition(user=None, doctype=None):
	"""Narrow native Company lists only on explicitly configured sites."""
	configured = frappe.conf.get("distribution_company")
	if not configured:
		return None
	company = _company(configured)
	return "`tabCompany`.`name` = " + frappe.db.escape(company["name"]) if company else "1=0"


def company_has_permission(doc, ptype=None, user=None, debug=False):
	"""Deny another company; True continues into native role and user checks."""
	if ptype == "create":
		return True  # Company creation is guarded separately and only on opted-in sites.
	configured = frappe.conf.get("distribution_company")
	if not configured:
		return True
	company = _company(configured)
	if not company or doc.name != company["name"]:
		return False
	return True


@frappe.whitelist()
def get_current_company_info():
	"""Return only a readable company for the direct settings shortcut."""
	company = get_current_company()
	if not company:
		return None
	if not frappe.has_permission("Company", ptype="read", doc=company["name"]):
		frappe.throw("Company is not accessible.", frappe.PermissionError)
	return {"name": company["name"], "company_logo": company["company_logo"]}


def prevent_extra_company(doc, method=None):
	"""Optional site-level guard; leave setup and migrations unrestricted by default."""
	if frappe.conf.get("distribution_limit_company_creation") not in (True, 1):
		return
	if frappe.get_all("Company", filters={"is_group": 0}, fields=["name"], limit_page_length=2):
		frappe.throw("Company creation is disabled for this site.", frappe.PermissionError)
