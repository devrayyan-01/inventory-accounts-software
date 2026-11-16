# Simplified application navigation

Owner direction, updated 14 November 2026: customise the existing Desk directly. Six business sections plus permitted System Administration expose the agreed distribution scope; unrelated native modules, workspace link grids and tutorials are omitted. This supersedes the 13 November keep-all-submenus direction. The separate frontend remains removed. Native components, backend dependencies and business data are retained. The feature groups below describe scope, including later business-phase extensions.

Display names remain **ERP System** and **System Administration**. The initial blue/dark-sidebar style is superseded by the approved Trivio reference: rounded professional surfaces, light/dark themes, a floating top appearance/search bar and a slim collapsible native sidebar.

Implement through distribution_suite JavaScript/CSS/Python hooks. Reuse native AwesomeBar suggestions, ThemeSwitcher, forms, tables, dialogs and attachment controls. Keep core files, routes, application identifiers and attribution intact. The following scope includes native functionality, configuration and future custom work; listing a feature does not claim implementation or acceptance.

| Business area | Required features |
| --- | --- |
| Dashboard | Sales/purchases, bank/cash, stock value, receivables/payables, low-stock/expiry alerts, pending deliveries/approvals, quick operational actions |
| Selling | Customers, quotations, orders, invoices, delivery challans, delivery status/proof, returns/credit notes, pricing/discounts, credit limits, customer statements |
| Buying | Suppliers, purchase orders, receiving/GRN, batch/expiry/cost entry, invoices, returns/debit notes, supplier claims |
| Stock | Products, categories, manufacturers/principals, packs/units, warehouses, batches/expiry, transfers, counts/adjustments, opening stock, reorder levels, quarantine, damage/expiry, recalls |
| Accounts | Chart of accounts, opening balances, capital/owner accounts, journals, general ledger, cash/banks, receipts/payments, expenses, receivables/payables, reconciliation, cheques/pay orders, closing |
| Reports | Trial balance, balance sheet, profit and loss, cash flow, ledgers/statements, ageing, sales/purchases, stock quantities/value/batches/expiry/movements, margins; permission-controlled filters/print/export |

Profit and loss report/statement is one report. Opening stock belongs in Stock; opening account balances belong in Accounts. Receiving purchased stock starts in Purchases and updates Stock. Delivery challans start in Sales. Cross-links open the same underlying records rather than maintaining duplicates.

Company Settings belongs inside **System Administration**, available to authorised company administrators: company/country/province profile, logo, warehouses, members/permissions, approvals, taxes, pricing policies, numbering, templates and integrations. Each company has its own logo beside its name. Use native `Company.company_logo` (`AttachImage`) for upload/change/remove in the live implementation, with site-specific file access and server-enforced company permissions.

System Administration presents company settings to company admins and the authorised cross-company experience to super admins: summaries, company registry/lifecycle, administrator assignments, platform permissions, audit, backup status and service health. It must not expose framework internals to members. Each company retains separate books, users, records, files and configuration. Summary failures/staleness must be visible and must not mix currencies or duplicate ledgers.

Its six sections are **Overview**, **Companies**, **Users & Access**, **Activity**, **Backups & Health**, and **Settings**. Use guided forms and plain-language statuses. Database tools, framework configuration internals and Docker details belong in restricted operator tooling, not the everyday super-admin experience. The company-specific admin area and platform super-admin area have separate server-enforced permissions.

Only the provider/owner and authorised provider staff hold platform super-admin accounts. Clients receive company-admin accounts for their assigned companies; members see only permitted tasks. The local Administrator account is for development/operator use and must not be issued as a client login. Permissions distinguish view/create/edit/submit/approve/cancel/export and cost visibility. Hiding navigation is not security: enforce all permissions server-side as well.

Keep the sidebar slim and collapsible, with accessible labels when collapsed. Put the theme selector in the floating top bar, alongside native search access. Preserve the approved Trivio palette and rounded surfaces with restrained spacing suitable for business tables.

Approved transactions automate connected stock/accounting/outstanding balances/report updates. Validation and approval remain explicit. Pay-order preparation/tracking does not execute a bank transfer without an implemented bank integration. Payroll/HR remains deferred.

## Client feature profiles (Phase 2)

Each company receives a provider-controlled feature profile containing the capabilities purchased or explicitly requested. A company admin can grant staff access only within that profile and cannot enable additional modules, grant platform access, or access another company's data. Hiding a workspace alone is insufficient: enforce the feature boundary on document actions, reports, search, exports, APIs and background operations. Retain underlying ERPNext dependencies needed by enabled workflows. Future upgrades enable additional capabilities through authorised provider changes; do not delete core modules or client data to reduce menus. Audit profile changes and test direct-link/API denials as well as visible navigation.

Delivery adjustment: apply native Desk appearance early alongside Phase 2 access controls; add distribution extensions with their business phases. Phase 8 remains final dashboard/report/print refinement. Central cross-company monitoring and feature-profile enforcement are planned, not established by styling.
