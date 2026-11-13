"""Verify restored login and private-file access without printing credentials."""

from http.cookies import SimpleCookie
import json
from pathlib import Path
from urllib.parse import urlencode

from http_access import request, require, json_object


def main():
    root = Path(__file__).resolve().parents[2]
    site = "restore.localhost"
    password = (root / ".local/test/restore.localhost.admin_password").read_text().strip()
    status, headers, content = request(site, "/api/method/login", port=8091,
        form={"usr": "Administrator", "pwd": password})
    require(status == 200 and json_object(content).get("message") == "Logged In")
    cookie = SimpleCookie()
    for key, value in headers:
        if key.lower() == "set-cookie":
            cookie.load(value)
    sid = cookie["sid"].value
    status, _, content = request(site, "/api/method/frappe.auth.get_logged_user", sid=sid, port=8091)
    require(status == 200 and json_object(content).get("message") == "Administrator")
    query = urlencode({"fields": json.dumps(["file_url", "is_private"]), "filters": json.dumps({
        "attached_to_doctype": "Company", "attached_to_name": "Phase 1 Evaluation A", "is_private": 1})})
    status, _, content = request(site, "/api/resource/File?" + query, sid=sid, port=8091)
    files = json_object(content).get("data", [])
    require(status == 200 and len(files) == 1)
    url = files[0]["file_url"]
    require(url.startswith("/private/files/phase-01-restore-probe"))
    status, _, content = request(site, url, sid=sid, port=8091)
    require(status == 200 and isinstance(json_object(content), dict))
    denied, _, _ = request(site, url, port=8091)
    require(denied in (401, 403))
    print(json.dumps({"restored_login": True, "private_file_authenticated": status, "private_file_anonymous": denied}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"restored_login": False, "error_type": type(error).__name__}))
        raise SystemExit(1) from None
