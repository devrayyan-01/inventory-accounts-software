"""Public branding for the current site's launcher card and startup screen."""

from html import escape
import re
from urllib.parse import quote, unquote

import frappe


def _public_logo(value):
    if value == "/assets/distribution_suite/images/savtech.svg":
        return value
    if not isinstance(value, str) or not value.startswith("/files/"):
        return None
    name = unquote(value.removeprefix("/files/"))
    if not name or name in {".", ".."} or re.search(r"[/\\%?#\x00-\x1f\x7f]", name):
        return None
    return f"/files/{quote(name, safe='')}"


def _current_brand():
    from distribution_suite.company_scope import get_current_company

    company = get_current_company() or {}
    return company.get("name") or "ERP System", _public_logo(company.get("company_logo"))


def get_company_splash_brand():
    name, logo = _current_brand()
    # Native login also inserts this HTML inside a JavaScript template literal.
    name = escape(name).translate(str.maketrans({"`": "&#96;", "$": "&#36;", "\\": "&#92;"}))
    return {"name": name, "logo": logo}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def company_logo():
    from werkzeug.utils import redirect
    from werkzeug.wrappers import Response

    _, logo = _current_brand()
    response = redirect(logo) if logo else Response(status=204)
    response.headers["Cache-Control"] = "no-store"
    return response
