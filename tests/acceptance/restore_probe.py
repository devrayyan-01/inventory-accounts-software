"""Private attachment and encrypted-setting probe for the synthetic restore."""

import hashlib
import hmac
import json
import os
import secrets

import frappe
from frappe.query_builder import Table
from frappe.utils.file_manager import save_file
from frappe.utils.password import get_decrypted_password, set_encrypted_password


COMPANY = "Phase 1 Evaluation A"
MARKER = "P1A-RESTORE-PROBE-2026"
FILE_NAME = "phase-01-restore-probe.json"
ADMIN = "Administrator"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def probe_files():
    return frappe.get_all(
        "File",
        filters={
            "attached_to_doctype": "Company",
            "attached_to_name": COMPANY,
            "file_name": ["like", "phase-01-restore-probe%"],
        },
        pluck="name",
    )


def encrypted_secret_row_exists():
    auth = Table("__Auth")
    return bool(
        frappe.qb.from_(auth)
        .select(auth.fieldname)
        .where((auth.doctype == "User") & (auth.name == ADMIN) & (auth.fieldname == "api_secret"))
        .limit(1)
        .run()
    )


def verify():
    company = frappe.db.get_value("Company", COMPANY, ["abbr", "country", "default_currency"], as_dict=True)
    require(company and (company.abbr, company.country, company.default_currency) == ("P1A", "Pakistan", "PKR"), "Expected synthetic company is absent or differs")
    require(not frappe.db.get_value("User", ADMIN, "api_key"), "Administrator API key is set")
    files = probe_files()
    require(len(files) == 1, f"Expected one synthetic restore attachment; found {len(files)}")
    attached = frappe.get_doc("File", files[0])
    require(
        attached.is_private == 1
        and attached.attached_to_doctype == "Company"
        and attached.attached_to_name == COMPANY
        and (attached.file_url or "").startswith("/private/files/"),
        "Restore attachment is not private or is attached to the wrong record",
    )
    content = attached.get_content()
    payload = json.loads(content.decode("utf-8") if isinstance(content, bytes) else content)
    require(set(payload) == {"marker", "sha256"} and payload["marker"] == MARKER, "Restore attachment content differs")
    expected_hash = payload["sha256"]
    require(isinstance(expected_hash, str) and len(expected_hash) == 64 and all(c in "0123456789abcdef" for c in expected_hash), "Restore digest is invalid")
    secret = get_decrypted_password("User", ADMIN, fieldname="api_secret")
    require(hmac.compare_digest(hashlib.sha256(secret.encode("utf-8")).hexdigest(), expected_hash), "Encrypted setting differs from private attachment")
    return {"private_attachment": True, "encrypted_setting": True, "file_url": attached.file_url}


def seed():
    require(frappe.local.site == "acceptance.localhost", "Seed is restricted to the acceptance site")
    company = frappe.db.get_value("Company", COMPANY, ["abbr", "country", "default_currency"], as_dict=True)
    require(company and (company.abbr, company.country, company.default_currency) == ("P1A", "Pakistan", "PKR"), "Expected synthetic company is absent or differs")
    if probe_files():
        return verify()
    require(not frappe.db.get_value("User", ADMIN, "api_key"), "Administrator API key exists; refusing to change credentials")
    require(not encrypted_secret_row_exists(), "Administrator API secret exists; refusing to overwrite it")
    secret = secrets.token_urlsafe(32)
    payload = {"marker": MARKER, "sha256": hashlib.sha256(secret.encode("utf-8")).hexdigest()}
    set_encrypted_password("User", ADMIN, secret, fieldname="api_secret")
    save_file(FILE_NAME, json.dumps(payload, sort_keys=True).encode("utf-8"), "Company", COMPANY, is_private=1)
    result = verify()
    frappe.db.commit()
    return result


def main():
    mode = os.environ.get("RESTORE_PROBE_MODE", "verify")
    require(mode in ("seed", "verify"), "RESTORE_PROBE_MODE must be seed or verify")
    require(frappe.local.site in (("acceptance.localhost",) if mode == "seed" else ("acceptance.localhost", "restore.localhost")), "Wrong site for restore probe")
    result = seed() if mode == "seed" else verify()
    print(json.dumps(result, sort_keys=True))


main()
globals().clear()
