# Decisions

Updated: 16 November 2026.

- D01 confirmed: ERPNext is the selected foundation (owner instruction).
- D02 confirmed: Docker is required (owner instruction).
- D03 confirmed: one direct-child folder named Inventory Accounts Software (owner response).
- D04 confirmed: two initial independent businesses with separate data/books (owner responses).
- D05 confirmed: country and province/state selectors; both office and internet access options (owner clarification).
- D06 confirmed: private GitHub destination devrayyan-01/inventory-accounts-software; repository created and visibility verified.

Technical recommendations and unresolved choices are maintained in docs/decisions/decision-register.md. Recommendations are not recorded as owner approvals. The original handoff's comparison of ERPNext and Odoo is superseded by D01; its requirements remain the reference.

- D07 superseded proposal: separate Vue frontend and six replacement tabs. Replaced by D08 at the owner's request; standalone preview removed.
- D08 superseded in menu scope by D17 (native-components decision retained): customise the existing ERPNext Desk via the custom app, retain native components and all permission-allowed module/submenu capabilities. Apply the same design to both company sites.
- D09 confirmed: approved Trivio palette, rounded surfaces, slim collapsible sidebar and floating top theme/search controls; supersedes the initial blue/dark-sidebar visual choice.
- D10 confirmed: Company Settings belongs inside System Administration; each company has its own name/logo using native Company attachment controls.
- D11 confirmed: only the owner/provider and authorised provider staff hold platform Super Admin accounts. Clients receive Company Admin/member access. Implementation/enforcement belongs to Phase 2, not appearance alone.
- D12 confirmed: provider-controlled company feature profiles expose purchased/requested capabilities; client admins cannot enable additional features. Enforce on server APIs/actions as well as navigation, retaining dependencies and future upgrade capability.
- D13 confirmed: payroll/HR remain deferred; existing inventory/distribution/accounting scope remains unchanged by the UI redesign.

- D14 confirmed: the interface must be professional, elegant and easy to navigate, using Trivio typography/spacing and Sav Live as an additional reference. Refine navigation and labels as well as colour; retain native components.
- D15 confirmed: display ERPNext/earlier ERP as ERP System, Framework as System Administration, and inventory-related Stock as Inventory throughout the visible interface. Native identifiers, executable examples, domains and financial share-capital terminology stay intact. Sales/Purchases are the simplified native module labels.
- D16 implemented: the owner requested demonstration records and inventory images. They are isolated on demo.localhost, with illustrative product images and real submitted native transactions; company A/B and acceptance fixtures are preserved. Demo dock preferences are presentation only, not client feature controls.

- D17 confirmed: six business sections plus permitted System Administration; remove unrelated module/workspace links, search suggestions, actions, tutorials and promotions. Use native components and retain backend dependencies/data. This replaces D08's keep-all-submenus instruction; client entitlement enforcement is still D12/Phase 2.
- D18 confirmed, scrollbar visibility superseded by D20: tall slimmer floating collapsible sidebar, click-only secondary menus, rounded styling throughout including account trees/options, and theme-coloured scroll handles. Floating toolbar provides accent colours alongside native light/dark/automatic mode. Continue the approved Trivio/Sav Live direction.
- D19 confirmed: everyday screens and login display ERP System without upstream promotional branding. Keep source licences, technical identifiers and required backend dependencies intact.

- D20 confirmed (16 November): scroll handles are hidden at rest and visible on hover, using the active theme accent; scrolling itself remains available. This supersedes D18's always-visible handles and the interim hide-all request.
- D21 confirmed (16 November): the two businesses operate at different physical locations and use separate company sign-ins initially. They are independent tenants, not branches; each retains separate books, records and permissions.
- D22 confirmed (16 November): explain which installed skill is being used and its purpose whenever introducing its use during work.

- D23 confirmed (16 November): the latest owner instruction names Company A Savtech and selects the savtechdigital.com navy/violet/magenta/cyan identity for its default theme. This supersedes the interim company-name/keep-name choices. Generic Orange remains available without personal company branding. Company B and synthetic demo identities stay independent. Preserve linked records, native identifiers, audit history and backups during branding changes.
- D24 confirmed scope (16 November): relevant committed business changes should refresh native read views while preserving unsaved forms and filters. Implemented commit-only permission-scoped hints and catch-up on focus/reconnect; prepared snapshots and custom-method widgets retain native/manual behavior. This does not replace Phase 2 access controls.
