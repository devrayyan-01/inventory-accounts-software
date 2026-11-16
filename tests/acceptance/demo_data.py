"""Create or verify a small, isolated ERPNext Desk demonstration on demo.localhost."""

import io
import json
import os

import frappe
from PIL import Image, ImageDraw
from frappe.desk.page.setup_wizard.setup_wizard import disable_future_access, enable_setup_wizard_complete
from frappe.utils import add_days, add_years, flt, getdate, nowdate
from frappe.utils.file_manager import save_file
from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
from erpnext.setup.setup_wizard.setup_wizard import setup_complete
from erpnext.stock.doctype.batch.batch import get_batch_qty
from erpnext.stock.doctype.delivery_note.delivery_note import make_sales_invoice
from erpnext.stock.doctype.purchase_receipt.purchase_receipt import make_purchase_invoice


SITE = "demo.localhost"
COMPANY = "Demo Distribution"
ABBR = "DMD"
SUPPLIER = "Crescent Demo Supplies"
CUSTOMER = "Harbor Demo Clinic"
MARKER = "DMD-DEMO-2026"
PRODUCTS = (
    # code, display name, purchase quantity, cost, sale quantity, price, accent colour
    ("DMD-GAUZE", "Sterile Gauze Pads", 120, 95, 20, 145, "#51a8bb"),
    ("DMD-GLOVES", "Nitrile Examination Gloves", 80, 180, 12, 270, "#9277b9"),
    ("DMD-MASK", "Surgical Face Masks", 60, 55, 15, 90, "#73a982"),
    ("DMD-THERM", "Digital Thermometer", 50, 120, 0, 0, "#d89668"),
    ("DMD-TABLETS", "Paracetamol Tablets (Pack)", 40, 260, 0, 0, "#698db7"),
)
TYPES = ("Journal Entry", "Purchase Receipt", "Purchase Invoice", "Delivery Note", "Sales Invoice", "Payment Entry")


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def account(name):
    result = frappe.db.get_value("Account", {"company": COMPANY, "account_name": name, "is_group": 0}, "name")
    require(result, f"Missing standard account: {name}")
    return result


def documents():
    return {
        kind: frappe.get_all(kind, filters={"company": COMPANY, "user_remark" if kind == "Journal Entry" else "instructions" if kind == "Delivery Note" else "remarks": ["like", f"%{MARKER}%"]}, pluck="name")
        for kind in TYPES
    }


def illustration(name, accent):
    """Original, clearly illustrative pack art; never a clinical product photograph."""
    image = Image.new("RGB", (560, 420), "#e9eef1")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((95, 36, 465, 384), radius=25, fill="#ffffff", outline="#c6d2d9", width=3)
    draw.rounded_rectangle((96, 37, 464, 126), radius=24, fill=accent)
    draw.rectangle((96, 102, 464, 127), fill=accent)
    draw.text((125, 73), "DEMO  /  SAMPLE", fill="white")
    draw.rounded_rectangle((150, 160, 410, 280), radius=18, fill="#f3f7f8", outline=accent, width=4)
    draw.line((240, 220, 320, 220), fill=accent, width=15)
    draw.line((280, 180, 280, 260), fill=accent, width=15)
    draw.text((125, 315), name, fill="#243a48")
    draw.text((125, 343), "Illustrative inventory image", fill="#60717b")
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def verify():
    require(frappe.local.site == SITE, "Demo verification is restricted to demo.localhost")
    require(frappe.get_all("Company", pluck="name") == [COMPANY], "Demo site company differs")
    docs = documents()
    require([len(docs[kind]) for kind in TYPES] == [1, 1, 1, 1, 1, 2], f"Missing or duplicate demo documents: {docs}")
    for kind, names in docs.items():
        require(frappe.db.count(kind, {"company": COMPANY}) == len(names), f"Unexpected {kind} on demo site")
        require(all(frappe.db.get_value(kind, name, "docstatus") == 1 for name in names), f"Unsubmitted {kind}")
    require(frappe.db.exists("Supplier", SUPPLIER) and frappe.db.exists("Customer", CUSTOMER), "Demo parties missing")
    warehouse = frappe.db.get_value("Company", COMPANY, "default_warehouse")
    require(warehouse and frappe.db.get_value("Warehouse", warehouse, "company") == COMPANY, "Demo warehouse missing")
    for code, name, bought, cost, sold, price, _ in PRODUCTS:
        item = frappe.db.get_value("Item", code, ["item_name", "image"], as_dict=True)
        require(item and item.item_name == name and item.image, f"Demo item or image missing: {code}")
        require(frappe.db.exists("File", {"file_url": item.image, "attached_to_doctype": "Item", "attached_to_name": code}), f"Demo attachment missing: {code}")
        batch = f"{code}-B01"
        require(frappe.db.get_value("Batch", batch, "item") == code and getdate(frappe.db.get_value("Batch", batch, "expiry_date")) > getdate(), f"Demo batch invalid: {code}")
        require(flt(get_batch_qty(batch, warehouse), 2) == bought - sold, f"Demo batch quantity differs: {code}")
        bin_row = frappe.db.get_value("Bin", {"item_code": code, "warehouse": warehouse}, ["actual_qty", "stock_value"], as_dict=True)
        require(bin_row and flt(bin_row.actual_qty, 2) == bought - sold and flt(bin_row.stock_value, 2) == (bought - sold) * cost, f"Demo stock value differs: {code}")
    purchase = frappe.get_doc("Purchase Invoice", docs["Purchase Invoice"][0])
    sale = frappe.get_doc("Sales Invoice", docs["Sales Invoice"][0])
    require(flt(purchase.grand_total, 2) == 45500 and flt(purchase.outstanding_amount, 2) == 33500, "Demo purchase balance differs")
    require(flt(sale.grand_total, 2) == 7490 and flt(sale.outstanding_amount, 2) == 3990, "Demo sale balance differs")
    require(all(row.purchase_receipt == docs["Purchase Receipt"][0] for row in purchase.items), "Purchase receipt link missing")
    require(all(row.delivery_note == docs["Delivery Note"][0] for row in sale.items), "Delivery note link missing")
    require({frappe.db.get_value("Payment Entry", name, "payment_type") for name in docs["Payment Entry"]} == {"Pay", "Receive"}, "Demo payments missing")
    roots = {row.name: row.root_type for row in frappe.get_all("Account", filters={"company": COMPANY}, fields=["name", "root_type"])}
    ledger = frappe.get_all("GL Entry", filters={"company": COMPANY, "is_cancelled": 0}, fields=["account", "debit", "credit"])
    require(flt(sum(row.debit - row.credit for row in ledger), 2) == 0, "Demo general ledger does not balance")
    totals = {root: 0 for root in ("Asset", "Liability", "Equity", "Income", "Expense")}
    for row in ledger:
        root = roots.get(row.account)
        require(root in totals, f"Invalid demo ledger account: {row.account}")
        totals[root] += row.debit - row.credit if root in ("Asset", "Expense") else row.credit - row.debit
    totals = {key.lower(): flt(value, 2) for key, value in totals.items()}
    require(totals == {"asset": 86105, "liability": 33500, "equity": 50000, "income": 7490, "expense": 4885}, f"Demo statement totals differ: {totals}")
    profit = totals["income"] - totals["expense"]
    require(profit == 2605 and totals["asset"] == totals["liability"] + totals["equity"] + profit, "Demo balance sheet does not reconcile")
    return {"site": SITE, "company": COMPANY, "products": len(PRODUCTS), "illustrated_products": len(PRODUCTS), "purchase_pkr": 45500, "sales_pkr": 7490, "purchase_outstanding_pkr": 33500, "sales_outstanding_pkr": 3990, "stock_value_pkr": 40615, "profit_pkr": profit, "statement_roots_pkr": totals, "documents": {kind: len(names) for kind, names in docs.items()}}


def seed():
    require(not frappe.get_all("Company", pluck="name"), "Demo site already has a different or incomplete company")
    require(all(not frappe.db.count(kind) for kind in TYPES), "Demo site already has transaction documents")
    require(all(not frappe.db.exists("Item", row[0]) and not frappe.db.exists("Batch", f"{row[0]}-B01") for row in PRODUCTS), "Demo master data already exists")
    frappe.set_user("Administrator")
    year = getdate().year
    setup_complete(frappe._dict({"company_name": COMPANY, "company_abbr": ABBR, "country": "Pakistan", "currency": "PKR", "chart_of_accounts": "Standard", "fy_start_date": f"{year}-01-01", "fy_end_date": f"{year}-12-31", "domain": "Distribution", "bank_account": "Demo Bank"}))
    bank = account("Demo Bank")
    warehouse = frappe.db.get_value("Company", COMPANY, "default_warehouse")
    require(warehouse, "Demo warehouse was not created")
    settings = frappe.get_doc("Stock Settings")
    settings.enable_serial_and_batch_no_for_item = 1
    settings.save()
    frappe.get_doc({"doctype": "Supplier", "supplier_name": SUPPLIER, "supplier_group": "Pharmaceutical", "supplier_type": "Company"}).insert()
    frappe.get_doc({"doctype": "Customer", "customer_name": CUSTOMER, "customer_group": "Commercial", "territory": "Pakistan", "customer_type": "Company"}).insert()
    for code, name, _, _, _, _, accent in PRODUCTS:
        item = frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": name, "item_group": "Products", "stock_uom": "Nos", "is_stock_item": 1, "has_batch_no": 1, "create_new_batch": 0, "is_purchase_item": 1, "is_sales_item": 1}).insert()
        file = save_file(f"{code.lower()}.png", illustration(name, accent), "Item", code, is_private=0)
        item.image = file.file_url
        item.save()
        expiry = add_days(nowdate(), 45) if code == "DMD-GAUZE" else add_years(nowdate(), 1)
        frappe.get_doc({"doctype": "Batch", "batch_id": f"{code}-B01", "item": code, "expiry_date": expiry}).insert()

    journal = frappe.get_doc({"doctype": "Journal Entry", "voucher_type": "Journal Entry", "company": COMPANY, "posting_date": nowdate(), "user_remark": MARKER, "accounts": [{"account": bank, "debit_in_account_currency": 50000}, {"account": account("Capital Stock"), "credit_in_account_currency": 50000}]}).insert()
    journal.submit()
    receipt = frappe.get_doc({"doctype": "Purchase Receipt", "company": COMPANY, "supplier": SUPPLIER, "posting_date": nowdate(), "remarks": MARKER, "items": [{"item_code": code, "qty": bought, "rate": cost, "warehouse": warehouse, "batch_no": f"{code}-B01", "use_serial_batch_fields": 1} for code, _, bought, cost, _, _, _ in PRODUCTS]}).insert()
    receipt.submit()
    purchase = make_purchase_invoice(receipt.name)
    purchase.remarks = MARKER
    purchase.insert()
    purchase.submit()
    delivery = frappe.get_doc({"doctype": "Delivery Note", "company": COMPANY, "customer": CUSTOMER, "posting_date": nowdate(), "instructions": MARKER, "items": [{"item_code": code, "qty": sold, "rate": price, "warehouse": warehouse, "batch_no": f"{code}-B01", "use_serial_batch_fields": 1} for code, _, _, _, sold, price, _ in PRODUCTS if sold]}).insert()
    delivery.submit()
    sale = make_sales_invoice(delivery.name)
    sale.remarks = MARKER
    sale.insert()
    sale.submit()
    for invoice, amount in ((sale, 3500), (purchase, 12000)):
        payment = get_payment_entry(invoice.doctype, invoice.name, bank_account=bank)
        payment.reference_no = f"{MARKER}-{payment.payment_type.upper()}"
        payment.reference_date = nowdate()
        payment.custom_remarks = 1
        payment.remarks = MARKER
        payment.paid_amount = amount
        payment.received_amount = amount
        for row in payment.references:
            row.allocated_amount = amount
        payment.insert()
        payment.submit()
    for app in ("frappe", "erpnext"):
        enable_setup_wizard_complete(app)
    disable_future_access()
    result = verify()
    frappe.db.commit()
    frappe.clear_cache()
    return result


def main():
    require(frappe.local.site == SITE, "Demo seed is restricted to demo.localhost")
    mode = os.environ.get("DEMO_MODE", "run")
    require(mode in ("run", "verify"), "DEMO_MODE must be run or verify")
    if mode == "verify" or frappe.db.exists("Company", COMPANY):
        result = verify()
    else:
        result = seed()
    print(json.dumps(result, sort_keys=True))


if __name__ == "<run_path>":
    main()
    globals().clear()
