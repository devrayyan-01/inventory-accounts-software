# Access foundation: limited native fixture and member management

Verified 20 November 2026 on the existing local backend image `1b974cf611e2`, acceptance.localhost. This is an opt-in source increment; no Company A/B user or permission was changed.

## Approved fixture scope

| Profile | Native DocType rights |
|---|---|
| Distribution Company Admin Profile | Customer and Item: read, create, write |
| Distribution Member Profile | Customer: read |

The fixture writes explicit zeroes for every other pinned DocPerm right, including export, print, report, share, select, mask, submit and cancel. It creates provider-owned roles/profiles only when invoked by Administrator with an exact site name. Existing roles and profiles are rejected. It is not bound to install, migration or a real company user. These rights are a narrow test capability set, not the full client feature matrix or purchased-feature policy.

## Guarded server operations

`distribution_suite.access.management` exposes authenticated list, create, approved-profile assignment and revoke methods. A Company Admin must have exactly its approved role and profile, with no extra role grants or external shares. It may create and manage only single-profile Members; self, provider, other-admin and unmanaged identities are denied. HTTP methods reject unexpected fields, including role arrays and alternate profiles. Native User insert/save validation and change tracking remain in use. Creation sends no welcome mail and sets no password. Revocation disables the user, removes API credentials, clears the user cache and invalidates sessions after commit. Revoked Members remain visible with `enabled: 0`; the API cannot reactivate them.

## Observed checks

- Host: 14 `tests.test_access_fixture` and `tests.test_access_management` tests passed; acceptance scripts compiled.
- Native, final image, sequential: `access_fixture.py` passed 22 checks and rolled back synthetic users, customer, roles and permission rows. `member_management.py` passed 10 checks and rolled back its synthetic users/profiles, including share and extra-grant denial. Running these consecutively also verified the Role Profile rollback-lock fix.
- Native committed synthetic revocation: `member_revocation.py` passed 13 checks. Local HTTP session and API key authenticated before revocation and both failed to authenticate as that Member afterward. The User was disabled, key and Sessions row removed, then synthetic users, roles, profiles, sessions and fixture permission rows were verified cleaned up.

The original rollback-only fixture exposed a Frappe Role Profile lock left by a queued update job whose transaction rolled back. The fixture now registers native `after_rollback` unlock callbacks; the final consecutive probes passed. No new Docker container was created.

## Remaining gates

The complete role and purchased-feature matrix, native report/export/print and file permission cases across the business workflows, Company A/B account creation, provider console, cross-site monitoring and rollout remain pending. No client privileges should be enabled from this evidence alone.
