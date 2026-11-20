# Access foundation fixture

This is an **opt-in, provider-run fixture for an isolated test site**. No install, migration, boot, or navigation hook calls it. It creates only two native roles and their `Custom DocPerm` rows; it never creates or modifies a User, Role Profile, Company, business record, or share.

| Role | DocType | Read | Create | Edit draft | Submit | Cancel | Export | Print | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Distribution Company Admin | Customer | Yes | Yes | Yes | No | No | No | No | Not applicable |
| Distribution Company Admin | Item | Yes | Yes | Yes | No | No | No | No | **Visible** in native Item fields |
| Distribution Member | Customer | Yes | No | No | No | No | No | No | No Item access |

Every unlisted DocType and action receives **no grant from these roles**. `read` is the only required native dependency for the Member's Customer list/document view. Company Admin receives no `User`, `Role`, `Role Profile`, `System Manager`, or `Role Manager` privilege. The fixture does not grant sales, purchase, stock, accounting, report, approval, sharing, or platform administration workflows. Broader operational profiles need separate design and native runtime validation.

Native `Custom DocPerm` rows replace the base permission set for a DocType. `apply()` calls Frappe's `setup_custom_perms()` for each touched DocType, which copies existing standard rows only when custom rows do not exist. It leaves already customized rows intact and refuses pre-existing role names or permission rows, so existing users and conflicting provider policies cannot silently gain rights. The fixture is intentionally one-shot; a later policy change needs a separate reviewed migration.

From an **Administrator** session on a disposable, backed-up site with the app installed, invoke `distribution_suite.access.fixture.apply(expected_site)` with the exact active site name. Review the resulting roles and permission rows before binding any synthetic user. There is intentionally no activation command here for Company A or B.

## Required gate before client use

These additive grants are **not an entitlement boundary**. Frappe combines a user's other roles, and document shares can grant access independently. Item cost fields are at native permission level zero, so a Member with any other Item-read role/share could see cost. Do not bind a client account or enable purchased-feature access until an isolated native test has checked the user's full effective roles, shares, list and direct-document APIs, create and report endpoints, export/print, and denied actions. The current host tests verify fixture calls and policy shape only; they do not prove native runtime permission behavior. The Phase 2 plan also requires synthetic-site tests and a provider-owned feature boundary before rollout.
