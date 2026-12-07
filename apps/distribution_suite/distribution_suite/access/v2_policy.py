"""Candidate provider-owned v2 profile decisions; not installed or wired to endpoints."""

from types import MappingProxyType


PROFILE_ROLES = MappingProxyType({
    "Distribution Company Admin Profile": "Distribution Company Admin",
    "Distribution Sales Profile": "Distribution Sales",
    "Distribution Sales Cost Profile": "Distribution Sales Cost",
    "Distribution Inventory Profile": "Distribution Inventory",
    "Distribution Inventory Cost Profile": "Distribution Inventory Cost",
    "Distribution Accounts Profile": "Distribution Accounts",
})
STAFF_PROFILES = frozenset(PROFILE_ROLES) - {"Distribution Company Admin Profile"}
COST_PROFILES = frozenset({
    "Distribution Company Admin Profile", "Distribution Accounts Profile",
    "Distribution Sales Cost Profile", "Distribution Inventory Cost Profile",
})

# Source-audited level-0 fields reached by proposed Sales/Inventory reads. This
# is a candidate Property Setter set, not sufficient cost enforcement by itself.
COST_FIELD_CANDIDATES = MappingProxyType({
    "Item": frozenset({"valuation_rate", "last_purchase_rate"}),
    "Quotation Item": frozenset({"valuation_rate", "gross_profit"}),
    "Sales Order Item": frozenset({"valuation_rate", "gross_profit"}),
    "Delivery Note Item": frozenset({"incoming_rate"}),
    "Sales Invoice Item": frozenset({"incoming_rate"}),
    "Stock Entry": frozenset({"total_incoming_value", "total_outgoing_value", "value_difference",
                               "additional_costs", "total_additional_costs"}),
    "Stock Entry Detail": frozenset({"basic_rate", "basic_amount", "additional_cost", "amount",
                                      "valuation_rate", "landed_cost_voucher_amount", "customer_provided_item_cost"}),
    "Stock Reconciliation Item": frozenset({"valuation_rate", "amount", "current_valuation_rate",
                                              "current_amount", "amount_difference"}),
})

# Each path requires a server decision before dispatch; no native override is
# installed here. Unlisted reports/print formats stay unavailable to default members.
COST_SENSITIVE_SURFACES = frozenset({
    "erpnext.stock.get_item_details.get_item_details",
    "erpnext.stock.get_item_details.get_valuation_rate",
    "erpnext.stock.utils.get_stock_balance",
    "Stock Balance", "Stock Ledger", "Gross Profit", "Sales Register", "Purchase Register",
    "custom-print",
})


def _entitled(profile, provider_allowed_profiles):
    return (isinstance(profile, str)
            and isinstance(provider_allowed_profiles, (set, frozenset, list, tuple))
            and profile in provider_allowed_profiles)


def role_for_assignment(actor_profile, requested_profile, provider_allowed_profiles):
    """Accept only one staff profile explicitly entitled by this site's provider."""
    if (actor_profile != "Distribution Company Admin Profile"
            or not _entitled(requested_profile, provider_allowed_profiles)
            or requested_profile not in STAFF_PROFILES):
        raise PermissionError("Profile is not assignable on this site")
    return PROFILE_ROLES[requested_profile]


def cost_access_approved(profile, provider_allowed_profiles):
    return _entitled(profile, provider_allowed_profiles) and profile in COST_PROFILES


def can_use_cost_surface(profile, provider_allowed_profiles, surface):
    """Default deny for unverified paths; callers still need native permissions."""
    return surface in COST_SENSITIVE_SURFACES and cost_access_approved(profile, provider_allowed_profiles)
