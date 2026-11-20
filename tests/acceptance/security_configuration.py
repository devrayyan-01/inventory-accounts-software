"""Read an explicit non-secret operational configuration allowlist."""
import frappe

def observe():
    assert frappe.local.site in {'acceptance.localhost','demo.localhost','company-a.localhost','company-b.localhost'}
    assert frappe.session.user=='Administrator'
    settings=frappe.get_single('System Settings')
    keys=('allow_consecutive_login_attempts','allow_login_after_fail','minimum_password_score','enable_two_factor_auth','session_expiry','logout_on_password_reset')
    return {'site':frappe.local.site,'system_settings':{k:settings.get(k) for k in keys},'rate_limit_configured':bool(frappe.conf.get('rate_limit')),'ignore_csrf':bool(frappe.conf.get('ignore_csrf')),'limit_company_creation':bool(frappe.conf.get('distribution_limit_company_creation'))}
