# Decisions and questions

Updated: 12 November 2026. Owner instructions outrank recommendations in the documents.

| ID | Decision | State | Evidence / consequence |
| --- | --- | --- | --- |
| D01 | ERPNext is the business foundation | Confirmed | Owner selected ERPNext; no further Odoo comparison required |
| D02 | Use Docker | Confirmed | Owner explicitly requested Docker |
| D03 | Project folder is `Inventory Accounts Software` directly under Main Projects | Confirmed | Owner selected the single-folder option |
| D04 | Companies are independent businesses with separate data and books | Confirmed | Owner answered the company-structure question |
| D05 | Modular monolith for company operations | Recommended | Keeps stock and accounting in the same transactional application while separating code by responsibility |
| D06 | One company per Frappe site/database | Recommended | Implements D04; validated against native site behaviour during Phase 1/2 |
| D07 | Separate administration app/site | Recommended | Keeps provisioning and cross-company privileges outside ordinary company roles |
| D08 | Supported ERPNext/Frappe v16 release family as first evaluation candidate | Candidate | Exact compatible versions and image digests must be proved and locked in Phase 1 |
| D09 | Configure native screens before adding custom workflow screens | Recommended | Reuse validation and keep maintenance manageable; new visual direction needs owner choice |
| D10 | Task-by-task execution with independent review | Recommended | Sequential changes to shared accounting/security code; bounded parallel work only when independent |
| D11 | Initially two companies | Confirmed | Owner supplied initial company count |
| D12 | Country and province/state selectable per company | Confirmed | Owner requested location options; Pakistan remains initial verified localisation target |
| D13 | Support office-network and internet access, including both together | Confirmed | Owner requested both options; use one authoritative database per company |
| D14 | Create private `devrayyan-01/inventory-accounts-software` | Confirmed and created | Owner approved destination; GitHub API verified owner/name and private visibility on 12 November 2026 |

## Questions and when answers are needed

| Question | Needed by | Safe work meanwhile |
| --- | --- | --- |
| User/warehouse counts and expected daily transactions | Before sizing and exposure design in Phase 1/2 | Two companies confirmed; local Docker evaluation |
| Actual company location details | Before company go-live tax/licensing setup | Build selectable country/province configuration |
| Central login/SSO versus separate company accounts | Phase 2 identity implementation | Site separation and permission test design |
| FIFO/moving average, pack conversions, bonus schemes, opening data | Phase 3 configuration | Native flow demonstrations with synthetic data |
| Short-expiry policies, returns to principals, cold chain, serials | Phase 4/5 | Core purchase/sale workflow |
| Tax registrations/scenarios and integrator arrangement | Phase 7 | Adapter contract and sandbox test design without credentials |
| Pay orders/cheques, tenders, commissions, imports, consignment, payroll/POS | Before the affected financial/distribution phase | Core scope in the handoff |
| UI style and sample print documents | Before visual customisation and final document layouts | Backend and native UI validation |
| Production hosting, recovery targets, migration date, financial approver | Phase 9/10 | Local/staging build and rehearsal plans |

Unanswered questions are not approvals. Routine reversible technical choices may proceed with a documented rationale. Do not infer tax rules, production exposure, or payment execution authorisation.
