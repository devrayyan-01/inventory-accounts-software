# Proposed client capability matrix

Design candidate, 20 November 2026. This maps the [curated native Desk](simplified-navigation.md) to the pinned ERPNext 16.55.0/Frappe 16.56.0 workflows. It is a **proposal for isolated native acceptance**, not an enabled policy. The owner approved hidden purchase costs and margins by default for Sales and Inventory members, with an explicit optional cost-access assignment; Company Admin and Accounts have cost access by default. The current opt-in fixture grants only Company Admin Customer/Item draft actions and Member Customer read; it cannot run the workflows below.

Each company is a separate site. A provider-owned site feature profile caps the roles available there. An account receives one approved functional Role Profile, with no extra native roles, DocShares or user-level grants unless the provider explicitly reviews them. `Administrator` and platform Super Admin stay provider-only. Company Admin uses guarded member endpoints; native User, Role, Role Profile, User Permission and Permission Manager writes stay provider-only.

## Actions and approval line

`R` read/list/direct document; `C` create draft; `W` edit draft; `S` submit/post; `X` cancel submitted document; `E` data export; `P` print. A dash means no grant. `S` and `X` are separate native DocPerm rights. A member's draft can be reviewed and submitted by Company Admin. Reversal and returns use native documents and require the same role/approval checks; `X` is reserved to Company Admin. `E` is off for members until field and report leakage is tested. `P` is granted for the limited customer-facing documents indicated below, subject to verified print formats. Cost visibility is discussed separately; a DocPerm action code does not imply cost masking.

| Native workflow / DocType | Company Admin | Sales member | Inventory member | Accounts member |
| --- | --- | --- | --- | --- |
| Customer; Address; Contact | R C W E P | R; guarded customer/contact C W | R | R |
| Quotation; Sales Order | R C W S X E P | R C W S P | R (fulfilment reference) | R |
| Delivery Note (challan, return) | R C W S X E P | R C W P | R | R |
| Sales Invoice (invoice, credit note) | R C W S X E P | R C W P | R | R |
| Item Price; Pricing Rule | R C W E | selling-price endpoint only | — | R |
| Supplier | R C W E | — | R | R |
| Purchase Order | R C W S X E P | — | R (receiving reference) | R |
| Purchase Receipt (GRN, return) | R C W S X E P | — | R C W P | R |
| Purchase Invoice (bill, debit note) | R C W S X E P | — | R | R C W P |
| Material Request | R C W S X E P | — | R C W S P | R |
| Item; Item Group; UOM; Manufacturer | R C W E | R | R C W | R |
| Batch; Warehouse | R C W E | R (available stock reference) | R C W | R |
| Stock Entry (transfer, damage, adjustment) | R C W S X E P | — | R C W P | R |
| Stock Reconciliation (count, opening stock) | R C W S X E P | — | R C W P | R |
| Payment Entry; Journal Entry | R C W S X E P | — | — | R C W P |
| Account; Bank Account; Fiscal Year | R C W E | — | R (only required links) | R |
| Period Closing Voucher | R C W S X E P | — | — | R (closing status) |
| Company; taxes; numbering; print templates; settings | R; scoped settings endpoint | — | — | R (required links only) |
| Members and functional profiles | guarded list/create/assign/revoke | — | — | — |

The Company Admin `S`/`X` cells are the approval boundary for stock, invoice, payment and ledger posting. Native DocPerm alone cannot express a separate reviewer, amount threshold, a particular Stock Entry purpose, or different rules for returns; add a reviewed Workflow or server policy before delegating those powers. Company Admin receives no general `Company.write`, unrestricted `User` CRUD or system settings permission from this table. A buying staff profile is a later, separately approved profile; Company Admin handles purchasing until then.

## Reports, export, print and cost

| Surface | Company Admin | Sales member | Inventory member | Accounts member |
| --- | --- | --- | --- | --- |
| Trial Balance, Balance Sheet, P&L, Cash Flow, General Ledger, payables/receivables | R E P | — | — | R P; E only after report acceptance |
| Sales Register, Purchase Register, Gross Profit | R E P | Sales Register R only after column review | — | R P; E only after report acceptance |
| Stock Balance/Ledger/Ageing, batch balance/expiry | R E P | Quantity/expiry view only through verified safe report | Quantity/expiry view only through verified safe report | R P; E only after report acceptance |
| Cost, valuation, purchase rates, margin | Yes | Hidden by default; explicit Cost profile option | Hidden by default; explicit Cost profile option | Yes |

Default cost denial for Sales and Inventory is a **rollout gate**, not a current guarantee. Pinned `Item.valuation_rate`, `Sales Invoice Item.incoming_rate`, `Delivery Note Item.incoming_rate`, `Purchase Receipt Item.rate`/`valuation_rate` and `Stock Ledger Entry.valuation_rate` are potential form/API exposures; `Gross Profit` returns buying amounts and margins. All these inspected fields are native permission level 0. Inventory's proposed GRN create/edit therefore cannot be granted as raw native Purchase Receipt rights until a cost-safe receiving workflow passes tests; the approved Cost variant may use the native cost fields. Sales' Customer create/edit likewise needs a guarded field allowlist because the native Customer document includes `credit_limits`; native Item Price read can expose buying lists. Native DocPerm read/print/export and hidden navigation do not reliably mask these fields. Raising sensitive fields to level 1 through provider-owned Property Setters, then granting level-1 read/write only to cost-approved profiles, is the candidate native path; every direct API, list/filter, print format and export must be tested. A report's `ref_doctype` permission and company filter are distinct checks; several pinned reports use raw SQL or internal `get_all`, so query conditions alone do not protect row or cost data. Default profiles get no cost-bearing standard report, prepared report or background export until a safe server allowlist exists.

## Required dependency reads

Grant the minimum native `R` needed for links and validation; do not infer write rights from a form link. Verify each on actual forms, submit paths and reports with non-Administrator synthetic users.

| Workflow | Candidate read dependencies |
| --- | --- |
| Selling | Company, Customer, Customer Group, Territory, Address, Contact, Item, Item Group, UOM, Batch, Warehouse, Currency, Price List, selling Item Price, sales tax template; Sales Invoice also Account and Cost Center links. |
| Buying and GRN | Company, Supplier, Supplier Group, Address, Contact, Item, UOM, Batch, Warehouse, Currency, buying Price List/Item Price, Purchase Order, purchase tax template, Account and Cost Center links. |
| Stock | Company, Item, Item Group, UOM, Manufacturer, Batch, Warehouse, Material Request, Purchase Order/Receipt references, Stock Entry Type, Cost Center and required stock accounts. |
| Accounts | Company, Currency, Customer, Supplier, Account, Cost Center, Fiscal Year, Mode of Payment, Bank Account, Sales/Purchase Invoice, Payment Terms Template and relevant tax templates; report reference DocTypes such as GL Entry or Stock Ledger Entry only where a reviewed report requires them. |

`Company` is a cross-cutting link, but its read must resolve to this site company. Any dependency that exposes costs or another feature must use field-level restrictions or a narrow server response; a broad read grant is not an acceptable shortcut.

## Implementation and release gates

1. Provider defines immutable site entitlement plus four functional Role Profiles and explicit Sales Cost and Inventory Cost variants. A Cost variant is a separate approved profile/role with the same functional grants plus reviewed level-1 cost-field access; no arbitrary additive role array is accepted. Build custom native Roles and explicit `Custom DocPerm` rows with **every unapproved right set to zero**; Frappe's `Custom DocPerm.export` defaults to 1 when omitted. Preserve pre-existing native permission rows and reject conflicting profile/role names. No broad `System Manager`, `Accounts Manager`, `Stock Manager` or other built-in manager role substitutes.
2. Extend guarded member endpoints to assign only a profile included in that site's provider policy, never a raw role array. Revalidate actor and target effective roles, profile composition, shares, user permissions and current site policy at each request. Company Admin cannot grant its own profile or a purchased feature the provider has not enabled. Profile changes must use native User validation/audit and clear role cache/sessions after commit.
3. Before enabling a role, prove each allowed action and denied action through native list, direct document, create/edit/submit/cancel, print/export, report, private File and HTTP APIs. Include extra native role grants, DocShares, stale cache, prepared/background reports, and two synthetic sites with different entitlements. Verify real sales/stock/ledger effects and reversals, not only route visibility.
4. Enable client accounts only after the provider approves the matrix and native acceptance passes. Keep the current Customer/Item fixture isolated until this replacement is ready. Provider console and cross-site summaries remain separate Phase 2 work.

Source anchors: [`navigation.py`](../../apps/distribution_suite/distribution_suite/navigation.py), [`access/matrix.py`](../../apps/distribution_suite/distribution_suite/access/matrix.py), [`report_scope.py`](../../apps/distribution_suite/distribution_suite/report_scope.py), pinned Frappe `permissions.py`/`core/doctype/user/user.py`/`core/doctype/custom_docperm/custom_docperm.json`, and pinned ERPNext transaction DocTypes under `.vendor/erpnext`. The existing Graphify app graph identifies navigation, fixture and report scope relationships; its extracted/inferred edges are design aids, not permission runtime proof.
