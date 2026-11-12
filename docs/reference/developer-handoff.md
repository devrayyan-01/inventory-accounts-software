# Pharmaceutical and Surgical Distribution ERP

## Developer handoff: requirements, workflows, architecture, and repository evaluation

| Document field | Value |
| --- | --- |
| Prepared | 12 November 2026 |
| Target market | Pakistan |
| Business type | Pharmaceutical and surgical distributor |
| Delivery target | Browser-based inventory, distribution, and accounting system |
| Recommended foundation | ERPNext with a separate custom Frappe application |
| Main alternative | Odoo, after an edition and add-on fit assessment |
| Status | Developer briefing and proposed design; implementation has not started |
| Research status | Official documentation and repository pages reviewed; repositories have not been installed, audited, or runtime-tested |

## 1. Purpose and interpretation

Build an integrated system in which purchases, stock movements, deliveries, invoices, payments, and adjustments produce consistent inventory and accounting records. Each company must operate independently. A platform super admin must be able to monitor all companies through a central dashboard.

This document is intended to support developer estimates, repository selection, detailed design, implementation, and acceptance testing. It describes the intended product rather than claiming every listed feature already exists in ERPNext or another repository.

Terminology:

- **Company:** A separate business/legal entity with its own books, users, settings, and operational records. This is the working assumption and must be confirmed before provisioning is implemented.
- **Branch:** An operating location within a company. A branch does not automatically require separate books or a separate database.
- **Principal:** A manufacturer, importer, or brand owner whose products the distributor handles. Principals are separate from tenant companies.
- **Tenant/site:** The technical boundary used to isolate one company in the recommended architecture.
- **Member:** A company user with explicitly assigned permissions; the term does not imply access to every module.
- **Delivery challan:** The dispatch/delivery document linked to stock movements and, where appropriate, sales invoices.
- **Payment order:** An internal instruction or approval to pay.
- **Bank pay order:** A bank-issued payment instrument. Recording one in the ERP does not issue the instrument through the bank.
- **Profit and loss statement / income statement:** Names for the same financial statement.
- **Opening balances:** The starting account and stock positions when adopting the system.

## 2. Confirmed requirements and proposed decisions

### 2.1 Confirmed by the owner

1. Pharmaceutical and surgical distribution in Pakistan.
2. Inventory management with batch numbers and expiry dates.
3. Sales, purchases, delivery challans, and pay-order workflows.
4. Accounting including ledgers, opening balances, trial balance, receivables, payables, capital, balance sheet, and profit and loss reporting.
5. Automatic stock/accounting updates and reporting from business transactions.
6. Stock reporting by quantity and value, including batch and expiry.
7. Multiple companies with separate data, controls, and permissions.
8. Super admin, admin, and member hierarchy.
9. A separate dashboard for the super admin to monitor all companies.
10. Evaluation of existing repositories that can be extended, with stacks, advantages, and disadvantages.

### 2.2 Recommended design decisions, subject to final technical validation

| Decision | Recommendation | Reason |
| --- | --- | --- |
| Foundation | Extend ERPNext | Inventory and accounting already share an operational foundation |
| Company isolation | One Frappe site/database per independent company | Clearer separation of books, users, settings, and backup/restore boundaries |
| Customisation | Separate version-controlled Frappe application | Reduce direct modifications to upstream ERPNext |
| Operational UI | Configure ERPNext Desk first | Reuse existing transaction screens and validation |
| Special interfaces | Vue/Frappe UI for the central dashboard and selected distribution screens | Stay close to the recommended platform |
| Physical stock picking | First expiry, first out among eligible batches | Reduce expiry exposure while respecting customer shelf-life requirements |
| Accounting valuation | Select and validate FIFO or moving average before go-live | Picking order and financial valuation are different rules |
| Inventory accounting | Perpetual inventory | Keep inventory movements connected to the general ledger |
| Base currency | PKR per Pakistan company, with foreign-currency support if required | Support local books and possible imports |
| Financial automation | Generate postings from approved business documents | Keep an audit trail and avoid repeated manual entry |

No precise hosting size, tax rate, release version, delivery date, or transaction capacity is approved by this document. These must follow the discovery and evaluation work below.

## 3. Scope and delivery boundaries

### 3.1 Required product scope

| Area | Included capabilities |
| --- | --- |
| Platform | Company provisioning, company switching, central monitoring, company status, platform audit |
| Access | Three hierarchy levels, granular permissions, approval limits, warehouse/branch restrictions |
| Master data | Products, principals, suppliers, customers, units, batches, serials, warehouses, banks, accounts, taxes |
| Purchasing | Requests, quotations, orders, receiving, supplier invoice matching, bonus stock, landed costs, returns |
| Selling | Quotations, orders, credit checks, reservations, picking, challans, invoicing, returns, collections |
| Inventory | Batch/expiry tracking, serial tracking where relevant, transfers, counts, adjustments, quarantine, recall, write-off |
| Finance | Double-entry accounting, AR/AP, payments, bank instruments, reconciliation, capital, assets, period closing |
| Reports | Financial statements, ledgers, stock/value/expiry reports, operational reports, control reconciliations |
| Pakistan | Configurable tax treatment, business identifiers, document formats, applicable digital invoicing |
| Operations | Imports, backups, restoration, monitoring, application updates, audit logs |

### 3.2 Extensions requiring explicit discovery

The phrase "all features in accounting software" must be converted into an agreed feature matrix. The developer must explicitly identify whether the following are needed rather than assume they are included or silently omit them:

- Payroll and employee statutory calculations.
- Manufacturing, repacking, kits, or assembly.
- Retail pharmacy POS and offline billing.
- Mobile applications and offline field-sales synchronisation.
- Hospital tenders, bid securities, performance guarantees, and retention deductions.
- Consignment stock, principal-owned stock, and customer-site stock.
- Commission calculation, sales territories, route planning, and salesman settlements.
- Detailed import/letter-of-credit workflows.
- Automatic bank payment execution and bank-statement feeds.
- Hardware temperature sensors and cold-chain device integrations.
- Group statutory consolidation and intercompany eliminations.
- Customer/supplier self-service portals and e-commerce integrations.

These are scope decisions, not statements that the underlying platforms cannot support them.

## 4. Repository shortlist: stacks, pros, cons, and suitability

The ranking below is an assessment against this project's requirements. Documented features do not establish installation quality, local compliance, or production readiness for this particular business.

### 4.1 ERPNext — first choice

- Repository: <https://github.com/frappe/erpnext>
- Framework: <https://github.com/frappe/frappe>
- Stack: Python, Frappe Framework, MariaDB, JavaScript; Vue/Frappe UI for suitable custom applications.
- License: GPL-3.0 for ERPNext; Frappe Framework is MIT-licensed.

**Advantages**

- Integrated accounting, sales, purchasing, inventory, and asset-management foundations.
- Documented batch numbers, expiry handling, and batch selection based on expiry.
- Role, document, user, and field-permission mechanisms in the framework.
- Separate sites have their own databases.
- Existing APIs, workflows, reports, and operational documents can be extended.
- Official container deployment tooling exists.

**Disadvantages / gaps for this project**

- The exact super-admin/admin/member experience requires deliberate role mapping and custom work.
- A central business dashboard across separately isolated sites is additional functionality.
- Pharmaceutical shelf-life rules, recalls, principal claims, and bank instrument tracking require a fit assessment and likely extensions.
- Pakistan localisation and digital invoicing must be validated separately.
- Changes to valuation and historical transactions require careful testing and upgrade management.
- Extensive core modifications would make upgrades harder; use supported extension mechanisms wherever possible.

**Assessment:** Best overall starting point for a system combining stock control and financial accounting. Validate the complete distribution scenario before final selection.

Sources: [ERPNext overview](https://github.com/frappe/erpnext), [Frappe framework](https://github.com/frappe/frappe), [batch tracking](https://docs.frappe.io/erpnext/batch), [batch selection](https://docs.frappe.io/erpnext/serial-and-batch-bundle), [site databases](https://docs.frappe.io/framework/user/en/basics/sites).

### 4.2 Odoo — main alternative

- Repository: <https://github.com/odoo/odoo>
- Stack: Python, PostgreSQL, JavaScript/Owl, XML/QWeb templates.
- License: Community Edition uses LGPLv3; Enterprise Edition has separate subscription/license terms.

**Advantages**

- Broad suite of connected business applications.
- Documented inventory lot and expiry workflows.
- Documented multi-company operation and extensible application modules.
- Community reporting extensions are available through OCA.

**Disadvantages / gaps for this project**

- The public repository is not equivalent to the complete Enterprise offering.
- Exact accounting, reporting, localisation, and integration coverage depends on edition and selected add-ons.
- Some multi-company records may be shared by design; this must be configured and tested against the requirement for separation.
- Third-party modules introduce compatibility and maintenance dependencies.
- Strict separate-database operation and a central business dashboard still need architectural work.

**Assessment:** Strong second choice, especially if the selected edition and add-ons demonstrate a better fit during evaluation. Obtain a precise feature/license matrix before estimating.

Sources: [repository](https://github.com/odoo/odoo), [source installation requirements](https://www.odoo.com/documentation/19.0/administration/on_premise/source.html?msockid=2e065413a0c56d96109042c8a14c6cc5), [Owl components](https://www.odoo.com/documentation/19.0/developer/reference/frontend/owl_components.html), [expiry documentation](https://www.odoo.com/documentation/18.0/applications/inventory_and_mrp/inventory/product_management/product_tracking/expiration_dates.html), [multi-company documentation](https://www.odoo.com/documentation/17.0/applications/general/companies/multi_company.html), [license terms](https://www.odoo.com/documentation/19.0/th/legal/licenses.html).

### 4.3 Tryton — modular alternative

- GitHub mirror: <https://github.com/tryton/tryton>
- Upstream: <https://code.tryton.org/tryton>
- Stack: Python application server, PostgreSQL, JavaScript web client; optional desktop client.
- License: Tryton server uses GPLv3-or-later; verify licenses of selected components and extensions.

**Advantages**

- Modular business rules and accounting foundation.
- Documented double-entry accounting, general ledger, balance sheet, income statement, and account reconciliation.
- Stock lot and shelf-life modules are documented.
- Suitable for a team comfortable assembling and extending a modular ERP.

**Disadvantages / gaps for this project**

- More discovery and integration effort to assemble the intended product experience.
- Custom distribution screens, Pakistan localisation, and the central dashboard require evaluation and development.
- The GitHub repository is a mirror; development and release practices must follow upstream guidance.

**Assessment:** Credible option when modularity and backend customisation are prioritised and the team has Tryton experience.

Sources: [repository](https://github.com/tryton/tryton), [architecture](https://www.tryton.org/download), [accounting](https://docs.tryton.org/latest/modules-account/index.html), [stock modules](https://docs.tryton.org/latest/stock.html), [server copyright](https://raw.githubusercontent.com/tryton/tryton/main/trytond/COPYRIGHT).

### 4.4 Dolibarr — alternative for a simpler operating model

- Repository: <https://github.com/Dolibarr/dolibarr>
- Stack: PHP, JavaScript, MariaDB/MySQL or PostgreSQL, Apache/Nginx.
- License: GPLv3-or-later.

**Advantages**

- Sales, purchasing, warehouse, lot/serial, and accounting modules.
- Documented lot-specific expiry fields.
- Straightforward PHP hosting model and an extension mechanism.
- Worth evaluating if operational simplicity is more important than extensive custom distribution controls.

**Disadvantages / gaps for this project**

- Documented MultiCompany capability uses an external module.
- Strict isolation, advanced pharmaceutical controls, and the platform dashboard require additional work.
- The complete automated stock-to-ledger and financial reporting scenario must be demonstrated rather than inferred from the module list.

**Assessment:** Lower priority for the full requested scope, but a legitimate candidate if a simpler workflow is acceptable.

Sources: [repository and stack](https://github.com/Dolibarr/dolibarr), [lot/serial module](https://wiki.dolibarr.org/index.php?mobileaction=toggle_view_mobile&title=Module_Lot_%2F_Serial), [MultiCompany extension](https://wiki.dolibarr.org/index.php/Module_MultiCompany).

### 4.5 Supporting repositories and integration candidates

| Repository | Stack / purpose | Value | Limitations |
| --- | --- | --- | --- |
| [frappe/frappe_docker](https://github.com/frappe/frappe_docker) | Docker and Compose for Frappe services | Official starting point for deployment and custom application images | The disposable `pwd.yml` demo is not the custom production setup |
| [kodlyft/di](https://github.com/kodlyft/di) | Python/Frappe; Pakistan FBR digital invoicing and POS integration | README describes submission, validation, QR generation, reference data, and sandbox scenarios | README targets Frappe/ERPNext 16+; compatibility, security, corrections, and uncertain timeout behaviour remain untested |
| [UniVenture-Solutions/fbr_digital_invoicing](https://github.com/UniVenture-Solutions/fbr_digital_invoicing) | Python/Frappe; Pakistan FBR invoice integration | Alternative candidate with documented invoice/tax scenario handling | Version support and production behaviour must be verified rather than accepted from README claims |
| [OCA/account-financial-reporting](https://github.com/OCA/account-financial-reporting) | Python/Odoo reporting extensions | Relevant if choosing Odoo Community | Match add-ons and licenses to the chosen Odoo release |
| [frappe/press](https://github.com/frappe/press) | Python/Frappe and Vue-based hosting management platform | Optional reference for managing many Frappe sites | Hosting management does not provide the requested cross-company business dashboard; adoption adds operational scope and separate AGPL license considerations |

Do not install overlapping FBR applications together without analysing their hooks and document changes. Evaluate alternatives in isolated environments. Public repository availability does not establish official FBR approval or a completed licensed-integrator arrangement.

## 5. Recommended stack and deployment shape

| Layer | Recommendation |
| --- | --- |
| ERP engine | Supported, pinned ERPNext release with a compatible Frappe release |
| Custom business logic | Separate Python/Frappe application |
| Company databases | MariaDB; one database/site per independent company |
| Operational interface | Configured ERPNext Desk |
| Special interfaces | Vue/Frappe UI where needed |
| Central administration | Separate control application/site and authenticated tenant APIs |
| Queues and scheduling | Frappe workers/scheduler and Redis |
| HTTP/API | Frappe APIs plus permission-checked business endpoints |
| Hosting | Linux with official Frappe Docker custom images and Compose |
| Web gateway | Nginx/TLS with validated site routing |
| Files and documents | Company-scoped private files; versioned print formats |
| Backups | Encrypted database and file backups with restoration drills |
| Development | Git, automated checks, isolated development/test/staging environments |
| UI testing | Browser automation for critical operational and permission flows |

Use release-compatible dependencies and image tags; do not deploy unpinned development branches. Establish compatibility of the ERP, custom application, and FBR adapter before selecting exact versions.

This recommendation follows Frappe's documented Python/MariaDB foundation and the official container services. Sources: [Frappe](https://github.com/frappe/frappe), [Docker repository](https://github.com/frappe/frappe_docker), [service configuration](https://github.com/frappe/frappe_docker/blob/main/compose.yaml).

## 6. Multi-company architecture

```mermaid
flowchart TD
    U[User login] --> C[Authorised company selection]
    S[Platform super admin] --> P[Central administration and monitoring]
    P --> A[Company A site and database]
    P --> B[Company B site and database]
    C --> A
    C --> B
    A --> AM[Company A operations and accounting]
    B --> BM[Company B operations and accounting]
    A --> R[Company-scoped summary APIs]
    B --> R
    R --> D[Central dashboard with refresh timestamps]
    D --> P
```

### 6.1 Isolation rules

1. Company records must not become visible through another company's lists, search, reports, attachments, exports, notifications, APIs, or background jobs.
2. Use distinct database credentials and private file boundaries for each site.
3. The central dashboard must access tenant data through narrowly authorised interfaces.
4. Tenant routing must use a validated mapping. A client-supplied company ID or site header is not sufficient authorisation.
5. A user may belong to multiple companies, but permissions must be evaluated independently for each company.
6. Changing company must clear company-dependent form state, cached results, and selections.
7. Shared templates may be copied into a company; operational master data must not be silently shared.
8. Cross-company reporting must be restricted to platform users or explicitly authorised group users.
9. Separate databases are not a complete security boundary when application processes or infrastructure are shared. Deployment hardening remains necessary.

### 6.2 Company lifecycle

Use states such as provisioning, setup, active, restricted, archived, and provisioning failed. Restrictions must have documented effects on login, posting, exports, and outstanding work. Do not remove access to business records without an agreed archival/access policy.

Provisioning should be retryable and record progress: create site, install applications, apply configuration, create admin, verify access, configure backups, and activate. A partial failure must be recoverable without creating duplicate companies or leaving untracked resources.

### 6.3 Intercompany operations

- A transfer within one company is a warehouse movement.
- A sale between different companies requires separate seller and buyer documents and books.
- Separate-site intercompany workflows need linked references and reconciliation of partial failures; do not assume a single database transaction spans sites.
- Cross-company comparison is different from statutory consolidation.

## 7. Hierarchy and permission model

| Permission area | Super admin | Company admin | Member |
| --- | --- | --- | --- |
| Create/manage companies | Platform-wide | No | No |
| Monitor company performance | All companies | Assigned company | Permitted reports |
| Manage company users | All companies through controlled access | Own company | No |
| Configure member permissions | Platform policies | Within delegated limits | No |
| Create operational documents | When authorised in company context | According to permission set | According to permission set |
| Approve/post transactions | Explicit permission and approval rules | Explicit permission and approval rules | Only if granted |
| View costs and margins | Yes | Normally yes | Separate permission |
| Export financial data | Controlled | Controlled | Separate permission |
| Reverse posted transactions | Controlled and audited | Controlled and audited | Normally restricted |
| Grant super-admin access | Restricted platform procedure | No | No |

Member permission profiles may include sales, purchasing, warehouse, accounts, cashier/collections, and read-only auditor. These are job profiles beneath the requested hierarchy rather than additional owner-facing hierarchy levels.

Permissions must distinguish read, create, edit draft, submit/post, approve, cancel/reverse, amend, import, export, print, and view cost/profit. Apply warehouse, branch, document ownership, and monetary restrictions where required.

Do not equate the product's company admin role with unrestricted framework/system-administrator privileges. Access to code execution, permission-bypassing APIs, integrations, and infrastructure must remain controlled.

Sensitive workflows should support separation of preparation and approval: supplier bank changes, payments, credit overrides, large discounts, stock adjustments, write-offs, and period reopening. Thresholds are configurable; the business must approve them.

All enforcement must run on the server, including reports, custom queries, imports, background tasks, and direct API calls. UI visibility alone is insufficient.

Source for framework mechanisms: [Frappe users and permissions](https://docs.frappe.io/framework/user/en/basics/users-and-permissions).

## 8. Company onboarding and opening balances

1. Create company and responsible admin.
2. Configure legal/trading details, addresses, NTN/STRN as applicable, fiscal year, base currency, and document sequences.
3. Configure branches, warehouses, storage locations, accounts, banks, tax classifications, and approval rules.
4. Import principals, products, units, customers, and suppliers.
5. Load opening inventory by product, warehouse, batch/serial, expiry, quantity, and verified value.
6. Load customer and supplier outstanding documents with original references, dates, due dates, currency, and remaining amounts.
7. Load advances/unallocated payments separately.
8. Load cash, bank, assets, loans, capital, retained earnings, and other approved ledger balances.
9. Reconcile stock valuation with inventory accounts and party subledgers with AR/AP control accounts.
10. Confirm balanced opening trial balance and resolve temporary opening-account differences.
11. Approve the cutover and prevent duplicate migration imports.

Do not post AR/AP control-account or inventory balances again if the opening documents already generated them. Maintain an import mapping and error/reconciliation report. Midyear migration must explicitly decide whether to bring year-to-date activity or only opening positions with an agreed reporting boundary.

Source: [ERPNext opening balance methods](https://docs.frappe.io/erpnext/opening-balance).

## 9. Master data and product model

| Entity | Required information |
| --- | --- |
| Company | Identity, business identifiers, currency, fiscal settings, numbering, defaults |
| Branch/warehouse/bin | Company, location, storage type, access restrictions, active status |
| Principal/manufacturer | Identity, brands, supplier relationships, commercial terms, return terms |
| Supplier | Identity, contacts, addresses, payment terms, bank details, tax classification |
| Customer | Identity, contacts, addresses, credit terms/limit, territory if used, tax classification, licence references where applicable |
| Product | SKU, description, brand, principal, category, barcode/GTIN where available, active status |
| Pharmaceutical product | Generic name, strength, dosage form, pack size, relevant registration reference |
| Surgical product | Model/size, sterile status, reusable/disposable classification, warranty/serial needs |
| Unit conversion | Base stock unit, purchase/sale units, explicit conversion factors and valid precision |
| Batch | Product, manufacturer batch reference, manufacture/expiry dates, status, related receipts |
| Serial | Product, unique serial reference, linked batch where applicable, receipt/movement history |
| Price/discount rule | Customer/principal/product scope, unit, validity dates, permitted discounts, bonus conditions |
| Storage rule | Temperature requirements, shelf-life restrictions, permitted warehouse types |
| Tax classification | HS code, applicable treatment, references, effective dates |
| Accounting setup | Accounts, party control accounts, warehouse inventory accounts, cost centres, tax accounts |

Batch identity must survive repeat receipts of the same manufacturer's batch. Preserve separate receipt/cost history. Internal IDs should not depend on the batch reference being globally unique across products or manufacturers.

Changes to unit conversions, expiry dates, and tracking settings after transactions exist must follow controlled correction rules. Prevent a conversion change from rewriting the meaning of historical quantities.

## 10. Inventory rules and valuation

### 10.1 Quantity and eligibility

- Track physical quantity by company, warehouse/location, product, and batch/serial where relevant.
- Distinguish on-hand, reserved, available, in-transit, quarantine, recalled, damaged, and expired quantities without counting the same stock twice.
- Available-to-promise must exclude non-saleable and already-reserved stock according to the chosen model.
- Block negative stock for batch/serial-controlled products.
- Reserve and allocate stock with concurrency protection so simultaneous orders cannot consume the same units.
- Specify stock and money precision, unit conversion rounding, and permitted fractional quantities.
- Use Asia/Karachi for business date interpretation, while recording unambiguous event timestamps.

### 10.2 Expiry and shelf life

- Require batch and expiry on products configured for expiry tracking.
- Define whether the recorded expiry date is the final saleable day and implement that consistently.
- Expiry eligibility must consider the actual intended dispatch date; backdated posting must not allow physically expired stock to ship now.
- Block recalled, expired, or quarantined batches from normal sale.
- Customer/principal rules may require a minimum remaining shelf life, measured using a clearly defined date basis.
- Define policy for labels showing only month/year; preserve original label data and do not silently guess an arbitrary day.
- Alert thresholds, including examples such as 30/60/90/180 days, must be configurable.
- Detecting expiry should create an exception/action; it should not automatically destroy stock or post an unapproved loss.

### 10.3 Physical selection versus financial cost

Use earliest eligible expiry for physical picking. Select the accounting valuation method separately and verify its actual behaviour in the chosen release.

Batch-wise inventory value must reconcile to the stock ledger and general ledger under the agreed costing policy. Do not calculate financial stock value by multiplying quantity by the latest purchase price, MRP, or selling price. Where the engine's valuation is not batch-specific, explicitly define whether a batch report shows allocated book cost or actual batch acquisition cost, and label it correctly.

Bonus quantities, non-recoverable taxes, freight, and landed costs need an agreed costing policy. Preserve the purchased/bonus distinction without overstating or understating stock value.

Source for ERPNext selection/valuation foundations: [serial and batch bundle](https://docs.frappe.io/erpnext/serial-and-batch-bundle), [FIFO and moving-average calculation](https://docs.frappe.io/erpnext/calculation-of-valuation-rate-in-fifo-and-moving-average).

## 11. Purchasing workflow

```text
Reorder alert or purchase request
  -> supplier quotation / comparison
  -> purchase order
  -> approval
  -> goods receipt against supplier challan
  -> quantity, batch, expiry, packaging and condition checks
  -> accept / quarantine / reject
  -> supplier invoice matching
  -> payable
  -> payment approval
  -> payment recording
  -> bank reconciliation
```

Required handling:

- Partial receipts and multiple batches on one order line.
- Multiple receipts against one order and appropriate invoice matching.
- Paid and bonus quantities, unit conversions, discounts, taxes, freight, and landed costs.
- Short/excess supply tolerances with approval rather than silent changes.
- Duplicate supplier invoice detection using a company/supplier/reference policy.
- Receipt of damaged, suspect, or short-expiry goods into quarantine/rejection flows.
- Supplier advances and their later allocation.
- Purchase returns, supplier claims, credit adjustments, and outstanding claim tracking.
- Matching ordered, received, and invoiced quantities/rates, with approved exceptions.

A direct purchase flow may combine receipt and invoice where appropriate, but must never duplicate stock already received through a separate receipt.

## 12. Sales, delivery challans, and collection workflow

```text
Quotation / customer order
  -> price, discount, credit-limit and overdue checks
  -> approval where required
  -> reserve stock
  -> allocate eligible batches by expiry
  -> pick and independently check where configured
  -> delivery challan
  -> dispatch and delivery status / proof of delivery
  -> linked invoice and applicable digital invoicing
  -> receivable
  -> customer collection and allocation
  -> bank reconciliation
```

The invoice/dispatch sequence must support the approved business and tax process; this diagram is not a claim that invoices must always follow physical delivery. Define posting dates and recognition rules for separate delivery and billing, combined cash sales, and deliveries not yet invoiced at period end.

Required handling:

- Partial dispatches, backorders, reservations, and reservation release on cancellation.
- Multiple batches per product and multiple challans against an order.
- Appropriate consolidation of challans into invoices without duplicate billing.
- Customer credit limits, overdue blocks, and separately authorised overrides.
- Customer-specific pricing and minimum shelf-life rules.
- Samples/bonus goods with explicit stock, cost, and tax treatment.
- Collections against one or more invoices of the same customer, partial allocation, and advances/unallocated receipts.
- Delivery failure, shortages, rejected delivery, and proof-of-delivery attachments.

Challan fields must include company and delivery addresses, document number/date, customer, linked order, product, batch/serial, expiry, quantity/unit, dispatch details, and acknowledgement fields. Price visibility must be configurable. Decide whether transporter, vehicle, salesperson, and temperature evidence are required.

## 13. Returns, claims, and credit adjustments

### 13.1 Customer returns

```text
Return request -> identify source invoice/challan and batch
  -> receive into quarantine
  -> inspect identity, condition, remaining shelf life and storage evidence
  -> approve financial adjustment or reject claim
  -> authorised disposition: release / supplier return / write-off / destruction
```

Do not automatically return goods to saleable stock because a credit note exists. Quality release and financial credit are separate decisions. Preserve original sale, actual returned batch/serial, quantities, and reason. Do not allow cumulative returns exceeding eligible supplied quantities without an explicitly authorised exception process.

### 13.2 Supplier returns and principal claims

```text
Identify returnable stock -> claim/approval -> return challan
  -> dispatch -> supplier credit adjustment -> reconcile claim and payable
```

Track expiry-return eligibility, claim submission deadlines, acknowledgement, accepted/rejected value, replacement goods, and unsettled differences. Actual settlement must be distinguished from an expected supplier claim.

Physical stock reversals and financial credit/debit adjustments must each occur once. If stock is already reversed by a return receipt/delivery document, a later accounting adjustment must not reverse it again. Map debit/credit-note terminology to the selected ERP and applicable Pakistan process.

## 14. Transfers, counts, adjustments, and disposal

- Warehouse transfers should distinguish dispatch, in-transit stock, and confirmed receipt when locations require it.
- Transfers preserve batch/serial identity and company ownership.
- Physical counts record counted quantity, system quantity at an agreed point, variance, reason, and approval.
- Define how transactions during counting are frozen or reconciled.
- Adjustments require authorisation, source evidence, and valuation effects.
- Damaged, expired, recalled, or otherwise unusable stock follows approved write-off/disposal processes.
- Record disposal authorisation, method, date, quantities, responsible persons, and supporting documents as required.
- Temperature excursions place affected stock on hold pending authorised disposition.

## 15. Recall and pharmaceutical quality controls

```text
Record recall notice and affected product/batch
  -> block allocation and dispatch
  -> locate warehouse, transit and reserved stock
  -> identify recipients and quantities supplied
  -> record notifications and acknowledgements
  -> recover and quarantine returned goods
  -> reconcile supplied, recovered and outstanding quantities
  -> record final disposition and close with approval
```

Maintain recall reference, origin, classification where applicable, dates, responsible person, linked communications, affected batch references, and quantity reconciliation. Support a mock recall to test traceability before go-live.

DRAP's published distribution guidance addresses traceability, identifying product recipients, recall procedures, and segregation of recalled products. The software must support the agreed procedure; software alone does not establish regulatory compliance.

Sources: [DRAP distribution guidance](https://www.dra.gov.pk/wp-content/uploads/2023/03/Guidelines-on-Good-Distribution-Practices-for-Pharamceutical-Products.pdf), [recalls and rapid alerts](https://www.dra.gov.pk/safety-information/product-recalls/rapid-alert-system/), [quality and cold-chain guidance directory](https://www.dra.gov.pk/publications/guidelines/qa-lt/).

## 16. Accounting foundation and posting rules

### 16.1 Accounting scope

- Chart of accounts and account classifications.
- General ledger and customer/supplier subledgers.
- Sales, purchase, cash, bank, and journal records.
- Receivables/payables, ageing, advances, allocations, and adjustments.
- Capital, drawings, retained earnings, loans, and financing charges.
- Operating expenses, accruals, prepayments, recurring entries, and approved journals.
- Fixed assets, opening assets, depreciation, disposal, and related gains/losses where used.
- Tax/withholding control accounts and reconciliation.
- Cost centres, branch/principal analysis where supported by reliable dimensions.
- Foreign currencies, exchange-rate capture, and gains/losses if required.
- Budgets and variance reporting where agreed.
- Period locks, year-end close, and controlled reopening.

### 16.2 Suggested chart-of-accounts groups

| Group | Examples |
| --- | --- |
| Current assets | Cash, banks, customer receivables, inventory, supplier advances, recoverable taxes |
| Non-current assets | Equipment, vehicles, accumulated depreciation |
| Current liabilities | Supplier payables, received-not-billed clearing, customer advances, tax/withholding payable, accruals |
| Long-term liabilities | Loans and financing obligations |
| Equity | Capital, drawings/distributions, retained earnings, current-year result |
| Revenue | Product sales and approved other operating income |
| Contra revenue | Sales returns and discounts according to accounting policy |
| Direct costs | Cost of goods sold and approved related costs |
| Operating expenses | Rent, salaries where recorded, utilities, transport, bank charges, stock losses, depreciation |

Account setup must be reviewed by the business's accountant. Do not hard-code a universal chart or treat every stock purchase as an immediate expense under perpetual inventory.

### 16.3 Illustrative posting matrix

These entries exclude tax and special adjustments. Final entries depend on configured accounts, document types, and accounting policy.

| Event | Debit | Credit |
| --- | --- | --- |
| Receive owned stock | Inventory | Stock received but not billed |
| Supplier invoice matched to receipt | Stock received but not billed | Supplier payable |
| Pay supplier | Supplier payable | Bank/cash |
| Ship sold stock under the selected perpetual inventory flow | Cost of goods sold | Inventory |
| Invoice customer | Customer receivable | Sales and applicable output tax accounts |
| Receive customer payment | Bank/cash | Customer receivable |
| Owner contributes cash | Bank/cash | Capital |
| Owner withdraws cash | Drawings/distribution account | Bank/cash |
| Record operating expense | Expense and applicable recoverable tax | Bank/cash or payable |
| Approved inventory loss | Inventory loss expense | Inventory |
| Depreciation | Depreciation expense | Accumulated depreciation |

Purchase orders and sales orders generally represent commitments, not stock or general-ledger postings. Receipt, delivery, invoice, and payment events must each have explicit effects. A combined invoice/stock flow must not repeat a separate receipt or delivery posting.

The selected ERP must handle goods-received-not-billed and delivered-not-billed timing, relevant adjustments, and period-end reconciliation under the approved policy. Do not present a dashboard profit calculation as a substitute for the ledger-based financial statements.

Sources: [purchase cycle ledger impact](https://docs.frappe.io/erpnext/purchase-cycle-ledger-impact), [accounting entries](https://docs.frappe.io/erpnext/accounting-entries), [perpetual inventory](https://docs.frappe.io/erpnext/perpetual-inventory).

### 16.4 Posting integrity

- Posted journals must balance using the approved currency/rounding rules.
- Business posting must use the ERP's supported transactional logic rather than direct table writes.
- Stock and related accounting effects must succeed together or leave a clearly controlled failed/pending state with recovery; no silent partial posting.
- Preserve source document, user, approval, posting date, creation time, and reversal links.
- Financial history must not be silently edited or deleted.
- Corrections use supported reversal/amendment/adjustment flows with audit history.
- Lock closed periods. Backdated changes require controlled handling and any necessary valuation recalculation/reconciliation.
- Prevent duplicate posting when users retry, double-click, or integrations repeat requests.
- Restrict manual journals to stock and party control accounts so operational subledgers remain reconcilable.

## 17. Receivables, payables, payments, and bank instruments

### 17.1 Receivables and collections

Track original invoice amount, adjustments, allocated payments, outstanding amount, due date, ageing, and disputed status. Customer statements must show opening, debits, credits, and closing balance. Allocate receipts explicitly; do not assume all incoming money is revenue.

### 17.2 Payables and supplier settlement

Track outstanding bills, due dates, advances, credit adjustments, disputes, holds, and payment plans. Supplier payment preparation must consider approved amounts and beneficiary details.

### 17.3 Internal payment order

```text
Select eligible supplier obligations
  -> prepare payment instruction
  -> review beneficiary, references, and total
  -> approve
  -> execute through approved bank/manual process
  -> record payment/instrument status
  -> reconcile against bank evidence
```

ERPNext has a supplier Payment Order workflow, but submission does not itself transfer funds. Validate exact document behaviour in the selected release and avoid creating a second payment when the source already has one. Source: [Payment Order](https://docs.frappe.io/erpnext/payment-order).

### 17.4 Bank-issued pay order and cheque register

Record company, paying bank/account, beneficiary, instrument type, reference/number, date, amount/currency, purpose, linked obligations, charges, attachments, and status.

Support appropriate lifecycle states such as requested, approved, issued, delivered, settled/cleared, cancelled, and refunded. States differ by instrument and bank; they must reflect real events. Accounting recognition must follow actual funding/settlement and the accountant-approved policy. Do not debit bank twice when an instrument was already funded on issue.

Track received and issued cheques separately, including post-dated cheques, deposits, clearance, dishonour, and reversal where required. These do not become settled merely because a future date is entered.

### 17.5 Bank reconciliation

Support statement import, suggested/manual matching, partial/combined matches where supported, bank charges, unmatched entries, and reviewed reconciliation. Preserve original statement references and prevent duplicate imports. Automatic payment execution requires a separate bank-specific integration and authorisation scope.

## 18. Reports and reconciliation

| Category | Reports / outcomes |
| --- | --- |
| Inventory | Quantity/value by item, warehouse, batch, expiry, principal; stock ledger; movement history |
| Availability | On-hand, reserved, available, blocked and in-transit stock |
| Expiry | Near-expiry, expired, value at risk, supplier return deadlines |
| Purchasing | Purchase register, pending orders, received-not-billed, price comparisons, returns/claims |
| Sales | Sales register, order fulfilment, challans awaiting billing, returns, customer/product/principal analysis |
| Margin | Gross margin by invoice/item/customer/principal, with documented cost basis |
| Receivables | Outstanding invoices, ageing, customer statements, collections, advances |
| Payables | Outstanding bills, ageing, supplier statements, due payments, advances |
| Cash/bank | Cash book, bank book, instrument register, reconciliation exceptions |
| Accounting | General ledger, trial balance, journal register, account movement |
| Financial statements | Profit and loss/income statement, balance sheet, cash flow, equity/capital movements |
| Assets | Asset register, depreciation, disposals where used |
| Tax/integrations | Tax summaries, withholding schedules where applicable, digital invoice submission/status reconciliation |
| Quality | Recall traceability, quarantine stock, returned goods, temperature exceptions where used |
| Controls | Stock-to-GL, AR/AP-to-GL, opening balance, unbilled movement and failed-posting reconciliation |
| Audit | Approvals, overrides, permission changes, reversals, sensitive exports |

Report requirements:

- As-of date and date-range behaviour must be explicit.
- Filters include company and relevant warehouse, branch, principal, item, customer/supplier, batch, status, and cost centre.
- Historical stock and outstanding positions must be reconstructed correctly rather than using today's state with a past date label.
- Drill down to source documents, stock movements, and journal entries.
- PDF/print and spreadsheet export subject to permission.
- Draft and cancelled documents must be treated consistently and clearly.
- Distinguish book value, acquisition cost, selling value, and MRP value.
- Aggregations must use compatible currencies and period definitions; disclose conversion basis where needed.
- AR/AP ageing uses an agreed date basis, normally invoice due date, and accounts for allocations as of the selected date.
- Do not assume a branch-filtered balance sheet will balance unless accounting dimensions support that result.

## 19. Dashboards

### 19.1 Company admin dashboard

Company sales/purchases, collections/payments, stock value, expiry risk, overdue receivables/payables, pending orders, unbilled movements, approvals, returns/claims, and integration exceptions. Members see only permitted operational widgets and values.

### 19.2 Super-admin dashboard

- Company list, lifecycle status, responsible admin, and last successful synchronisation.
- Company-wise sales, purchases, stock value, expiry exposure, gross margin, AR/AP, and cash/bank position.
- Pending approvals, failed jobs/integrations, reconciliation exceptions, and significant overrides.
- Backup recency, restore-test status, application version, and update status.
- Authorised drill-down into a company with clearly displayed company context and audited access.

Use defined summary APIs and display freshness timestamps. Prevent one unavailable company from making the entire dashboard fail. Cross-company totals must identify missing/stale companies.

Do not describe simple summed balances as consolidated financial statements. Consolidation requires a separately approved scope for account mapping, reporting currency, fiscal periods, ownership treatment, and intercompany eliminations.

## 20. Pakistan localisation and regulatory support

### 20.1 Required configuration

- Company/customer/supplier identifiers and registration status as applicable.
- Province, address, HS codes, product tax classification, and supporting references.
- Effective-dated tax/withholding rules and invoice rounding.
- Appropriate invoice, challan, voucher, and instrument formats.
- Principal/product/customer licence or registration references where applicable.
- Audit evidence and retention rules agreed for the relevant business and province.

Do not hard-code a single pharmaceutical/surgical tax treatment or infer applicability from product name alone. Obtain current classification and treatment from the business's tax/accounting adviser before production configuration. Provincial distribution/licensing requirements remain a discovery item.

### 20.2 Digital invoicing

```text
Prepare invoice and applicable tax scenario
  -> validate mandatory fields and reference data
  -> follow approved issue/submission sequence
  -> submit through configured integration
  -> accepted / rejected / uncertain result
  -> store acknowledgement and returned identifiers
  -> reconcile uncertain status before retry
  -> process approved corrections and adjustments
```

Requirements:

1. Separate sandbox/production configuration and credentials per company.
2. Validate required reference data and supported transaction scenarios.
3. Record submission attempts, results, external references, and safe error details.
4. Mask credentials and sensitive fields in logs and exports.
5. Do not assume the external API supports idempotency keys. Validate its duplicate/status mechanisms and design safe retries accordingly.
6. An uncertain timeout must not be treated as a definite rejection or trigger an uncontrolled duplicate submission.
7. Distinguish draft, internally posted, submitted, accepted, rejected, and reconciliation-needed states as required by the approved integration.
8. Define the relationship between tax submission and stock/accounting posting; failure recovery must not create duplicate financial entries.
9. Support the applicable correction, credit/debit adjustment, and cancellation process.
10. Confirm the licensed-integrator/onboarding arrangement and production approval applicable to each business.

The FBR integration candidates in section 4 have not been validated against these requirements. FBR publishes official integration specifications, user guidance, and licensed-integrator information. Applicability, current API revisions, and onboarding requirements must be rechecked at implementation time.

Sources: [FBR technical specification](https://download1.fbr.gov.pk/Docs/20256596455967TechnicalDocumentationforDIAPI.pdf), [digital invoicing user manual](https://download1.fbr.gov.pk/Docs/20254171643756444DI-User-Manual.pdf), [licensed integrators](https://www.fbr.gov.pk/list-of-license-interprator/173967/173971).

## 21. Document lifecycle and automation rules

The developer must map these business states onto native ERP document status, workflow status, fulfilment status, payment status, and integration status. Do not collapse all of them into one field.

| Concern | Example states |
| --- | --- |
| Authoring/approval | Draft, pending approval, approved, rejected |
| Posting | Unposted, posted, reversed/cancelled, amended |
| Fulfilment | Open, partly received/delivered, completed, closed |
| Payment | Unpaid, partly paid, paid, disputed, overdue |
| Integration | Not required, queued, submitting, accepted, rejected, reconciliation needed |
| Quality | Quarantine, released, recalled, rejected, expired, disposed |

Automation should generate postings, calculate balances, select eligible batches, update fulfilment percentages, produce reports, raise reminders, and identify exceptions after the configured checks.

Sensitive decisions remain controlled: payment release, beneficiary changes, credit overrides, exceptional discounts, release from quarantine, stock write-off, period reopening, and reversal. Automatic scheduled entries require explicit templates, permissions, and an audit trail.

Scheduled jobs must be retryable and company-scoped. Emails/messages may be sent only to configured, authorised recipients. Failed notifications must not repeat financial posting.

## 22. Logical data model and integration boundaries

Use native ERP entities whenever they represent the required business event correctly. The following is a logical model, not an instruction to recreate existing ERP tables.

| Domain | Main entities |
| --- | --- |
| Platform | Company registry, site mapping, membership, provisioning job, platform audit, summary snapshot |
| Access | User, role/profile, permission policy, approval rule, delegated scope |
| Masters | Company, branch, warehouse, principal, product, unit, customer, supplier, tax rule |
| Inventory | Batch, serial, stock movement, reservation, count, quality hold, transfer |
| Purchasing | Request, quotation, order, receipt, purchase invoice, supplier return, claim |
| Selling | Quotation, order, pick list, challan/delivery, sales invoice, customer return |
| Accounting | Account, journal/lines, fiscal period, payment, allocation, bank transaction, reconciliation, asset |
| Instruments | Payment instruction, pay order/cheque record, instrument event |
| Quality | Recall, recipient trace, recovery, disposition, temperature exception |
| Integrations | Company integration settings, submission attempt, external acknowledgement, retry/reconciliation record |

Invariants:

- Every operational record belongs to the correct tenant/company.
- References between company-owned records must be checked on the server.
- Quantities in transaction units reconcile to base stock units.
- Movement, invoice, payment, and adjustment references preserve the audit chain.
- Posted journal amounts balance.
- Customer/supplier allocations cannot exceed eligible amounts without a defined advance/overpayment treatment.
- External integrations do not write raw stock or journal tables.
- Serial numbers cannot be sold or moved twice from the same stock position.

Custom APIs should perform business actions, not bypass validation with generic database writes. Enforce authorisation, document version/concurrency checks where needed, duplicate-request protection, validation, and useful error responses. External calls should use durable job/attempt tracking and reconciliation rather than holding a database transaction open indefinitely.

## 23. Security, audit, backup, and operational requirements

- Require strong authentication; enable MFA for privileged accounts and assess its use for all users.
- Decide whether central identity/SSO is required. If used, tenant membership remains a separate authorisation check.
- Revoke sessions/access when membership or employment ends.
- Keep credentials, tokens, encryption keys, and production data out of source control and test fixtures.
- Protect private attachments, exports, backups, and temporary generated files.
- Audit permission changes, approvals, reversals, sensitive overrides, beneficiary changes, exports, and platform company access.
- Preserve before/after values where appropriate, actor, company, timestamp, reason, and source reference.
- Set retention and deletion/archive policies with the business; do not assume unlimited logs or allow deletion of regulated/accounting records without policy.
- Monitor failures in queues, scheduled jobs, reconciliation, integrations, and backups.
- Back up database, private files, custom configuration, and necessary encrypted application settings/key material through secure procedures.
- Keep an off-server backup copy and verify restoration of each company's records and files.
- Define recovery point and recovery time targets after assessing acceptable data loss and downtime.
- Test updates and data migrations in staging with a documented restore/recovery path.
- Size infrastructure using representative company, product, transaction, and report volumes.

Avoid unapproved numeric performance/SLA promises. The developer should propose measurable targets for posting latency, searches, reports, concurrency, restore time, and maximum import sizes, then validate them with the agreed workload.

## 24. User interface and printable documents

Design for fast keyboard/barcode operation, visible company context, clear batch/expiry selection, understandable errors, and prevention of duplicate submissions. Provide useful empty/loading/error states and accessible labels and navigation.

The owner requires visual style options before a new visual direction is applied. Present concise previews with pros/cons and obtain a choice. Functional requirements and repository selection do not constitute approval of a particular visual style.

Required document templates include purchase order, goods receipt, sales quotation/order where used, delivery challan, invoice, return challan, credit/debit adjustment, receipt/payment voucher, payment instruction, bank instrument record, customer/supplier statement, and stock/financial reports.

Templates must use the correct company branding/details, date/numbering, addresses, units, batch/expiry information, applicable tax fields, approval/signature areas, and verification details where required. Reprinting must not create a new transaction. Support cancelled/revised document identification and agreed handling of duplicate copies.

## 25. Migration and rollout

1. Agree cutover date and freeze/reconciliation procedure.
2. Clean and map master data, identifiers, units, batches, and tax classifications.
3. Perform a trial import in staging and produce row-level error reports.
4. Reconcile inventory quantities/values and outstanding invoices to signed source schedules.
5. Confirm opening trial balance and all temporary clearing balances.
6. Train users by role, including exceptions, returns, corrections, recalls, and failed integrations.
7. Run owner/accountant acceptance scenarios and a mock recall.
8. Run a backup restoration drill.
9. Complete production integration/onboarding requirements.
10. Obtain company go-live sign-off and monitor reconciliation during the initial operating period.

A rejected import row must not silently disappear. Re-running a corrected import must not duplicate successful rows. Retain source-to-target mappings and an approved migration record.

## 26. Acceptance tests and evidence

These are required test scenarios for the developer. They have not been executed as part of preparing this document.

| ID | Scenario | Required outcome |
| --- | --- | --- |
| AT-01 | A company-A member requests company-B documents, attachments, reports, exports, and API records | Access denied; no data leakage |
| AT-02 | A user belongs to two companies with different profiles | Permissions are independent and company switching clears prior company state |
| AT-03 | Company admin attempts to grant platform privileges or bypass financial approval | Operation denied and audited |
| AT-04 | Receive one product in two batches with different expiry dates | Correct per-batch quantity and expiry history |
| AT-05 | Dispatch with earliest-expiry selection and a customer shelf-life minimum | Only eligible batches selected |
| AT-06 | Attempt sale of expired, recalled, quarantined, or insufficient stock | Dispatch blocked consistently through UI and API |
| AT-07 | Two users allocate the final available units simultaneously | No overselling or duplicate serial allocation |
| AT-08 | Partial receipt, invoice, dispatch, and collection | Correct remaining quantities/amounts; no duplicated stock or GL effects |
| AT-09 | Receive supplier bonus goods and later allocate landed cost | Quantities and valuation follow approved policy; stock and GL reconcile |
| AT-10 | Return goods physically and then issue a financial adjustment | One stock reversal and one correct financial adjustment |
| AT-11 | Return a product with uncertain storage history | Remains quarantined until authorised disposition |
| AT-12 | Recall a batch sold to several customers | Complete recipient list and quantity recovery reconciliation |
| AT-13 | Re-submit the same posting request or retry after network loss | Exactly one business posting, with recoverable status |
| AT-14 | External invoice submission times out after possible acceptance | Reconciliation path; no uncontrolled duplicate invoice submission |
| AT-15 | Closed-period/backdated correction attempt | Rejected or handled through authorised correction/recalculation procedure |
| AT-16 | Opening balances imported twice or control balance duplicated | Duplicate prevented/detected; reconciliation identifies the issue |
| AT-17 | Pay order recorded, cancelled, refunded, or settled | Instrument and ledger reflect actual events without double payment |
| AT-18 | Historical inventory and AR/AP reports after later payments/movements | Correct as-of position |
| AT-19 | One tenant is unavailable during central reporting | Other summaries load; missing/stale tenant clearly shown |
| AT-20 | Restore a backup to an isolated environment | Company documents, balances, files, and required configuration recover correctly |
| AT-21 | Import invalid units, mixed-company references, duplicate invoices, or malformed quantities | Clear rejection without partial/untracked posting |
| AT-22 | Upgrade the chosen ERP plus custom app in staging | Critical workflows and reconciliations remain correct |

### 26.1 Reproducible accounting demonstration

Use one company, one product, no tax, no discount, no freight, and no other transactions. All quantities use one base unit. Start with PKR 20,000 bank funded by owner capital.

1. Receive 100 units at PKR 100: inventory becomes PKR 10,000; receipt clearing liability becomes PKR 10,000.
2. Record the matched supplier invoice: clearing returns to zero; payable becomes PKR 10,000.
3. Deliver and invoice 30 units at PKR 150: sales PKR 4,500, COGS PKR 3,000, receivable PKR 4,500, remaining stock 70 units worth PKR 7,000.
4. Receive PKR 2,000 from the customer: receivable becomes PKR 2,500.
5. Pay PKR 4,000 to the supplier: payable becomes PKR 6,000.

Expected final position:

| Measure | Expected |
| --- | --- |
| Bank | PKR 18,000 |
| Inventory | 70 units / PKR 7,000 |
| Customer receivable | PKR 2,500 |
| Supplier payable | PKR 6,000 |
| Receipt clearing | PKR 0 |
| Revenue | PKR 4,500 |
| COGS | PKR 3,000 |
| Profit, with no other expenses | PKR 1,500 |
| Assets | PKR 27,500 |
| Liabilities plus equity/current profit | PKR 6,000 + PKR 20,000 + PKR 1,500 = PKR 27,500 |

Show agreement between source documents, stock ledger, inventory GL, party balances, trial balance, profit and loss, and balance sheet. Then repeat additional tests with taxes, bonus units, returns, and backdated corrections using accountant-approved expected results.

## 27. Delivery phases and developer deliverables

| Phase | Work | Exit evidence |
| --- | --- | --- |
| 1. Fit assessment | Demonstrate identical business scenarios in ERPNext and Odoo; assess edition/modules, versions, licensing, and local integrations | Gap matrix, recommendation, runnable demonstration, estimate |
| 2. Company/access foundation | Tenant provisioning, hierarchy, permission profiles, master setup, opening import | Cross-company and role tests; opening reconciliation |
| 3. Distribution | Purchases, receiving, batches/expiry, selling, challans, returns, transfers, quality/recall | Operational tests and stock/GL reconciliation |
| 4. Finance | AR/AP, payments, instrument register, banks, assets/capital, statements, period close | Accountant-reviewed reports and accounting tests |
| 5. Pakistan integration | Tax mapping, documents, digital invoicing, error recovery | Applicable sandbox evidence and production onboarding checklist |
| 6. Central dashboard | Business summaries, permissions, freshness, platform monitoring | Cross-company dashboard tests and failure behaviour |
| 7. Migration/go-live | Trial migration, training, restore, acceptance, rollout | Signed reconciliations, acceptance results, recovery evidence |

Accounting integration begins with distribution; phase 4 expands financial breadth rather than postponing ledger correctness until later.

Required developer handoff artifacts:

- Selected repository/version/add-on and license inventory.
- Native/configuration/custom/integration gap matrix for this document.
- Architecture, company isolation, permission, and posting design.
- Source repositories and reproducible development/deployment instructions.
- Version-controlled custom application, configuration, migrations, and print formats.
- Automated checks and acceptance evidence, including numerical reconciliations.
- Migration templates, mapping, validation, and rollback/recovery procedures.
- Admin/user instructions, operational runbooks, backup/restore procedure, and known limitations.
- Ownership/support arrangement for upgrades and Pakistan integrations.

For implementation in the owner's Main Projects workspace, use a dedicated project directory/repository, follow applicable AGENTS.md instructions, initialise the standard Obsidian Memory structure, keep project Graphify outputs scoped to source, and commit/push verified milestones to the agreed remote. This briefing does not create a software project, select a remote, or authorise a production deployment.

## 28. Decisions to resolve before implementation or the affected phase

| Decision | Why it matters |
| --- | --- |
| Project/product name and repository destination | Establish project ownership and delivery location |
| Whether each company is a legal entity, business unit, or customer tenant | Determines isolation, identity, and books |
| Provinces and licensing/registration context | Determines applicable distribution controls and document fields |
| Number of companies, branches, warehouses, users, SKUs, batches, and daily transactions | Sizes architecture, hosting, and performance tests |
| Independent company credentials versus central login/SSO | Determines identity and switching implementation |
| Scope of super-admin financial access and allowed central data storage | Defines central privileges and reporting design |
| FIFO/moving average and exact meaning of batch-wise value | Determines costing and reconciliations |
| Unit/pack conversions, loose-unit sales, and bonus schemes | Determines quantity and cost rules |
| Customer minimum shelf life and supplier expiry-return terms | Determines dispatch eligibility and claims |
| Cold-chain, serial, consignment, and equipment/warranty needs | Determines additional tracking workflows |
| Tax registrations, classifications, withholding, and digital invoicing applicability | Determines accounting and external integration |
| Bank pay orders, cheques, payment files, and direct bank execution scope | Determines instrument and banking work |
| Tender/commission/field-sales/POS/payroll/import requirements | Converts broad accounting/distribution scope into an estimable contract |
| Historical migration depth and cutover date | Determines opening data and prior-period reports |
| Approved UI style and print formats | Determines interface/document work |
| Hosting responsibility, retention, availability, and recovery targets | Determines operational costs and safeguards |
| Commercial distribution/hosting model | Determines license review and ownership arrangement |

The developer should identify which decisions block the first milestone and which can be resolved during later phases. Do not replace unresolved business rules with undocumented assumptions.

## 29. Final recommendation and evidence limits

Start with an ERPNext fit demonstration and compare Odoo against the same acceptance scenarios. Select ERPNext if the demonstrated gaps and maintenance cost remain favourable. Keep the operational/accounting engine intact and add the required distribution and platform capabilities through a separate application.

Repository and documentation research supports this shortlist. It does not prove exact release compatibility, production integration correctness, security, performance, or legal compliance. Some cited documentation is version-specific; recheck it against the selected release. No application code, repository installation, runtime test, or production integration was performed in preparing this briefing.
