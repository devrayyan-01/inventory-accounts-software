"""Curated native Desk presentation. Native server permissions remain authoritative."""

from copy import deepcopy
from urllib.parse import quote


def links(*rows):
    return [("DocType", name, label) for name, label in rows]


SECTIONS = [
    ("Distribution Dashboard", "Dashboard", "Accounts", "chart-column", [("Dashboard", "Accounts", "Overview")]),
    ("Selling", "Sales", "Selling", "storefront-soft", links(
        ("Sales Invoice", "Sales invoices & returns"), ("Sales Order", "Sales orders"),
        ("Delivery Note", "Delivery challans"), ("Quotation", "Quotations"),
        ("Customer", "Customers & credit limits"), ("Item Price", "Prices"), ("Pricing Rule", "Discount rules"))),
    ("Buying", "Purchases", "Buying", "shopping-cart-soft", links(
        ("Purchase Order", "Purchase orders"), ("Purchase Receipt", "Receive inventory / GRN"),
        ("Purchase Invoice", "Supplier invoices & returns"), ("Supplier", "Suppliers"),
        ("Material Request", "Reorder requests"))),
    ("Stock", "Inventory", "Stock", "boxes", links(
        ("Item", "Products"), ("Batch", "Batches & expiry"), ("Stock Entry", "Transfers & adjustments"),
        ("Stock Reconciliation", "Opening inventory & counts"), ("Warehouse", "Warehouses"),
        ("Item Group", "Product categories"), ("UOM", "Pack sizes & units"), ("Manufacturer", "Manufacturers"))),
    ("Accounts", "Accounts", "Accounts", "calculator-soft", links(
        ("Payment Entry", "Receipts & payments"), ("Journal Entry", "Journals, expenses & opening balances"),
        ("Account", "Chart of accounts & capital"), ("Bank Account", "Bank accounts"),
        ("Bank Reconciliation Tool", "Bank reconciliation")) + links(
        ("Payment Reconciliation", "Allocate payments"), ("Period Closing Voucher", "Close accounting period"))),
    ("Distribution Reports", "Reports", "Accounts", "chart-column", [
        ("Report", name, label) for name, label in [
            ("Trial Balance", "Trial balance"), ("Balance Sheet", "Balance sheet"),
            ("Profit and Loss Statement", "Profit and loss"), ("Cash Flow", "Cash flow"),
            ("General Ledger", "General / customer / supplier ledger"),
            ("Accounts Receivable", "Receivables & ageing"), ("Accounts Payable", "Payables & ageing"),
            ("Sales Register", "Sales report"), ("Purchase Register", "Purchase report"),
            ("Gross Profit", "Margins"), ("Stock Balance", "Inventory quantity & value"),
            ("Stock Ledger", "Inventory movements"), ("Stock Ageing", "Inventory ageing"),
            ("Batch-Wise Balance History", "Batch inventory"), ("Batch Item Expiry Status", "Batch expiry"),
        ]]),
    ("System Administration", "System Administration", "Setup", "settings", links(
        ("Company", "Company settings"), ("User", "Users"), ("User Permission", "User permissions"),
        ("Workflow", "Approval rules"),
        ("Sales Taxes and Charges Template", "Sales taxes"), ("Purchase Taxes and Charges Template", "Purchase taxes"),
        ("Mode of Payment", "Payment methods & bank instruments"), ("Price List", "Price lists"),
        ("Print Format", "Invoice & challan templates"), ("Letter Head", "Letterheads"),
        ("Address", "Addresses"), ("Contact", "Contacts"),
        ("Accounts Settings", "Accounting settings"), ("Stock Settings", "Inventory settings"),
        ("Fiscal Year", "Financial years")) + [
        ("Page", "permission-manager", "Role permissions")]),
]

GROUPS = {
    "System Administration": [
        (None, ["Company"]),
        ("People & approvals", ["User", "User Permission", "permission-manager", "Workflow"]),
        ("Taxes & pricing", ["Sales Taxes and Charges Template", "Purchase Taxes and Charges Template", "Price List"]),
        ("Documents & contacts", ["Print Format", "Letter Head", "Address", "Contact"]),
        ("Accounting & inventory settings", ["Mode of Payment", "Accounts Settings", "Stock Settings", "Fiscal Year"]),
    ],
    "Distribution Reports": [
        (None, ["Trial Balance", "Balance Sheet", "Profit and Loss Statement", "Cash Flow"]),
        ("Ledgers & balances", ["General Ledger", "Accounts Receivable", "Accounts Payable"]),
        ("Sales & purchases", ["Sales Register", "Purchase Register", "Gross Profit"]),
        ("Inventory reports", ["Stock Balance", "Stock Ledger", "Stock Ageing", "Batch-Wise Balance History", "Batch Item Expiry Status"]),
    ],
}


def group_items(shell, items):
    if shell not in GROUPS:
        return items
    grouped = []
    for label, names in GROUPS[shell]:
        children = [item for name in names for item in items if item["link_to"] == name]
        if not children:
            continue
        if label:
            grouped.append(dict(type="Section Break", label=label, link_to="", link_type="", child=0,
                                collapsible=1, keep_closed=1, show_arrow=0, indent=1, icon="folder"))
            for child in children:
                child["child"] = 1
        grouped.extend(children)
    return grouped


def configure_navigation(boot):
    """Intersect our menu with native capabilities; never grant or remove permissions."""
    if not boot.get("setup_complete", boot.get("sysdefaults", {}).get("setup_complete")):
        return
    readable = set(boot.get("user", {}).get("can_read", []))
    source = {(i.get("link_type"), i.get("link_to")): i
              for s in boot.get("module_sidebars", {}).values() for i in s.get("items", [])}
    reports = boot.get("allowed_reports", {})
    dashboards = {d["name"] for d in boot.get("dashboards", [])}
    pages = boot.get("page_info", {})
    sidebars, dock, entities, canonical = {}, [], {}, {}
    catalogue = {"doctypes": [], "reports": [], "pages": [], "dashboards": []}
    kinds = {"DocType": "doctypes", "Report": "reports", "Page": "pages", "Dashboard": "dashboards"}
    for shell, label, module, icon, entries in SECTIONS:
        items = []
        for kind, name, title in entries:
            if kind == "DocType" and name == "Company" and "distribution_current_company" in boot:
                if not boot["distribution_current_company"]:
                    continue
            allowed = ((kind == "DocType" and name in readable) or (kind == "Report" and name in reports)
                       or (kind == "Dashboard" and name in dashboards) or (kind == "Page" and name in pages))
            if not allowed:
                continue
            item = deepcopy(source.get((kind, name), {}))
            item.update(type="Link", link_type=kind, link_to=name, label=title, child=0,
                        hidden=0, icon=item.get("icon") or "file-text", indent=0)
            if kind == "DocType" and name == "Company" and boot.get("distribution_current_company"):
                item.update(link_type="URL", url="/desk/company/" + quote(boot["distribution_current_company"], safe=""))
            item.pop("nested_items", None)
            if kind == "Report":
                item["report"] = deepcopy(reports[name])
            items.append(item)
            catalogue[kinds[kind]].append(name)
            entities[name] = shell
            canonical.setdefault(kind, {})[name] = shell
        if not items:
            continue
        sidebars[shell] = dict(name=shell, label=label, module=module, app="erpnext", items=group_items(shell, items),
                               workspaces=[], header_icon=icon)
        dock.append(dict(link_type="Sidebar", link_to=shell, title=label, icon=icon, hidden=0))
    if not sidebars:
        return
    boot["module_sidebars"] = sidebars
    boot["entity_module"] = entities
    # Keep routing information for dependent records, but put them inside our native shell.
    home = next(iter(sidebars))
    old_canonical = boot.get("canonical_shell", {})
    for kind, values in old_canonical.items():
        for name, shell in values.items():
            canonical.setdefault(kind, {}).setdefault(name, shell if shell in sidebars else home)
    boot["canonical_shell"] = canonical
    boot["home_shell"] = home
    boot["dock"] = {"erpnext": dock, "frappe": []}
    for app in boot.get("app_data", []):
        app["dock"] = deepcopy(dock) if app["app_name"] == "erpnext" else []
        if app["app_name"] == "frappe":
            app["on_apps_screen"] = False
    boot["distribution_navigation"] = catalogue
