"""Initial provider-owned grants. Missing rights and DocTypes are intentionally ungranted."""

CAPABILITIES = {
    "Distribution Company Admin": {
        "Customer": frozenset({"read", "create", "write"}),
        "Item": frozenset({"read", "create", "write"}),
    },
    "Distribution Member": {
        "Customer": frozenset({"read"}),
    },
}

PROFILES = {
    "Distribution Company Admin": "Distribution Company Admin Profile",
    "Distribution Member": "Distribution Member Profile",
}

RIGHTS = ("select", "read", "create", "write", "delete", "submit", "cancel", "amend", "mask",
          "report", "export", "import", "share", "print", "email")
