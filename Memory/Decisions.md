# Decisions

Updated: 13 November 2026.

- D01 confirmed: ERPNext is the selected foundation (owner instruction).
- D02 confirmed: Docker is required (owner instruction).
- D03 confirmed: one direct-child folder named Inventory Accounts Software (owner response).
- D04 confirmed: two initial independent businesses with separate data/books (owner responses).
- D05 confirmed: country and province/state selectors; both office and internet access options (owner clarification).
- D06 confirmed: private GitHub destination devrayyan-01/inventory-accounts-software; repository created and visibility verified.

Technical recommendations and unresolved choices are maintained in docs/decisions/decision-register.md. Recommendations are not recorded as owner approvals. The original handoff's comparison of ERPNext and Odoo is superseded by D01; its requirements remain the reference.

- D07 superseded proposal: separate Vue frontend and six replacement tabs. Replaced by D08 at the owner's request; standalone preview removed.
- D08 confirmed: customise the existing ERPNext Desk via the custom app, retain native components and all permission-allowed module/submenu capabilities. Apply the same design to both company sites.
- D09 confirmed: approved Trivio palette, rounded surfaces, slim collapsible sidebar and floating top theme/search controls; supersedes the initial blue/dark-sidebar visual choice.
- D10 confirmed: Company Settings belongs inside System Administration; each company has its own name/logo using native Company attachment controls.
- D11 confirmed: only the owner/provider and authorised provider staff hold platform Super Admin accounts. Clients receive Company Admin/member access. Implementation/enforcement belongs to Phase 2, not appearance alone.
- D12 confirmed: provider-controlled company feature profiles expose purchased/requested capabilities; client admins cannot enable additional features. Enforce on server APIs/actions as well as navigation, retaining dependencies and future upgrade capability.
- D13 confirmed: payroll/HR remain deferred; existing inventory/distribution/accounting scope remains unchanged by the UI redesign.
