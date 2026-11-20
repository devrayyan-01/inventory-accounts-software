# Vendor update required

Checked 21 November 2026 against the [official Frappe advisory](https://github.com/frappe/frappe/security/advisories/GHSA-vwqr-4mjv-ffrm). The deployed Frappe 16.56.0 falls inside the listed affected range (16.0.0 through versions before 16.60.1). The vendor requires an upgrade for an email authorization correction; 16.60.1 is the first patched release on this branch.

This is a dependency-version finding, not a reproduction. No email was sent and no exploit test was performed. S16 remains failed until a maintained version is pinned, built, migrated with recovery available and functionally verified. A full advisory/dependency review remains incomplete. Keep this local development service unpublished while preparing that update.
