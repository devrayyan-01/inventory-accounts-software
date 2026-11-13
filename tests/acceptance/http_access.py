"""Check local site login, Desk access and session isolation using only stdlib.

Run from the host after both development sites are ready:
    py -3 tests/acceptance/http_access.py

Passwords are read from ignored .local/dev files. All requests connect directly
to 127.0.0.1:8090 with explicit site Host headers, without DNS or proxy settings.
Only compact JSON status summaries are printed; response bodies and cookies stay
in memory. This creates administrator sessions on the two evaluation sites.
"""

import http.client
from http.cookies import CookieError, SimpleCookie
import json
from pathlib import Path
import re
from urllib.parse import urlencode


SITES = ("company-a.localhost", "company-b.localhost")
LOGGED_USER = "/api/method/frappe.auth.get_logged_user"


class CheckFailed(Exception):
    pass


def require(condition):
    if not condition:
        raise CheckFailed()


def request(site, path, *, form=None, sid=None, port=8090):
    headers = {"Host": site, "Accept": "application/json" if path.startswith("/api/") else "text/html"}
    body = None
    if form is not None:
        body = urlencode(form).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if sid is not None:
        cookie = SimpleCookie()
        cookie["sid"] = sid
        headers["Cookie"] = "sid=" + cookie["sid"].coded_value
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    try:
        connection.request("POST" if form is not None else "GET", path, body=body, headers=headers)
        response = connection.getresponse()
        status = response.status
        response_headers = response.getheaders()
        content = response.read(16 * 1024 * 1024 + 1)
        require(len(content) <= 16 * 1024 * 1024)
        return status, response_headers, content
    finally:
        connection.close()


def json_object(content):
    payload = json.loads(content)
    require(isinstance(payload, dict))
    return payload


def is_html(headers):
    return any(key.lower() == "content-type" and value.lower().startswith("text/html") for key, value in headers)


def run_checks(root, report):
    passwords = {}
    sessions = {}
    for site in SITES:
        report["check"] = f"{site}:credentials"
        passwords[site] = (root / ".local" / "dev" / f"{site}.admin_password").read_text(encoding="utf-8").rstrip("\r\n")
        require(bool(passwords[site]))

    for site in SITES:
        statuses = report["sites"][site] = {}
        report["check"] = f"{site}:login_page"
        status, headers, _ = request(site, "/login")
        statuses["login_page"] = status
        require(status == 200 and is_html(headers))

        report["check"] = f"{site}:login"
        status, headers, content = request(site, "/api/method/login", form={"usr": "Administrator", "pwd": passwords[site]})
        statuses["login"] = status
        require(status == 200 and json_object(content).get("message") == "Logged In")
        cookie = SimpleCookie()
        for key, value in headers:
            if key.lower() == "set-cookie":
                cookie.load(value)
        require("sid" in cookie and cookie["sid"].value not in ("", "Guest"))
        sessions[site] = cookie["sid"].value
        statuses["sid_received"] = True

        report["check"] = f"{site}:authenticated_user"
        status, _, content = request(site, LOGGED_USER, sid=sessions[site])
        statuses["logged_user"] = status
        require(status == 200 and json_object(content).get("message") == "Administrator")
        statuses["administrator"] = True

        report["check"] = f"{site}:desk"
        status, headers, content = request(site, "/desk", sid=sessions[site])
        statuses["desk"] = status
        require(status == 200 and is_html(headers))
        # Pinned desk.html embeds JSON directly; boot.py sets sitename from local.site.
        html = content.decode("utf-8")
        match = re.search(r"\bfrappe\.boot\s*=\s*", html)
        require(match is not None)
        boot, _ = json.JSONDecoder().raw_decode(html[match.end():])
        require(isinstance(boot, dict) and boot.get("sitename") == site)
        statuses["desk_site_matches_host"] = True

    for source, target in ((SITES[0], SITES[1]), (SITES[1], SITES[0])):
        direction = f"{source}->{target}"
        report["check"] = f"{direction}:session_replay"
        status, _, _ = request(target, LOGGED_USER, sid=sessions[source])
        report["session_replay"][direction] = status
        require(status in (401, 403))


def main():
    report = {"ok": False, "sites": {}, "session_replay": {}}
    try:
        run_checks(Path(__file__).resolve().parents[2], report)
    except CheckFailed:
        report["failed_check"] = report.pop("check", "acceptance")
    except (OSError, http.client.HTTPException, ValueError, CookieError) as error:
        report["failed_check"] = report.pop("check", "acceptance")
        report["error_type"] = type(error).__name__
    except Exception:
        # Never expose exception text: network and parsing errors can contain secrets.
        report["failed_check"] = report.pop("check", "acceptance")
        report["error_type"] = "UnexpectedError"
    else:
        report.pop("check", None)
        report["ok"] = True
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
