"""Create local company sites from the operator form on 127.0.0.1:8092."""

import base64
from html import escape
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
from subprocess import TimeoutExpired
import tempfile
from threading import Lock
from urllib.parse import parse_qs

from scripts.create_site import create_company_site

ROOT = Path(__file__).resolve().parents[1]
ADDRESS = "127.0.0.1"
PORT = 8092
HOST = f"{ADDRESS}:{PORT}"
ORIGIN = f"http://{HOST}"
LAUNCHER = "http://localhost:8090/"
PASSWORD_FILE = ROOT / ".local/launcher-admin/operator_password"
CREATE_LOCK = Lock()


class ProvisioningError(RuntimeError):
    pass


def check_login(host):
    connection = HTTPConnection(ADDRESS, 8090, timeout=15)
    try:
        connection.request("GET", "/login", headers={"Host": host})
        if connection.getresponse().status != 200:
            raise ProvisioningError("The new site did not return a login page.")
    finally:
        connection.close()


def create_company(root, name, slug, password):
    name = name.strip()
    if not 1 <= len(name) <= 120 or not name.isprintable():
        raise ValueError("Enter a company name of up to 120 characters.")
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?", slug):
        raise ValueError("Use up to 40 lowercase letters, numbers or internal hyphens for the address.")
    if not 12 <= len(password) <= 128 or not password.isprintable() or not password.strip():
        raise ValueError("Use 12 to 128 printable characters for the company Administrator password.")

    host = f"company-{slug}.localhost"
    registry = root / ".local/launcher/companies.json"
    source = registry if registry.exists() else root / "deploy/launcher/companies.json"
    companies = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(companies, list) or any(
        not isinstance(company, dict) or not isinstance(company.get("host"), str)
        or not isinstance(company.get("name"), str) for company in companies
    ):
        raise ProvisioningError("The company directory could not be read.")
    if any(company["host"] == host for company in companies):
        raise ValueError("That company address is already in use.")

    company = {"name": name, "host": host}
    receipts = root / ".local/launcher-admin/provisioned"
    receipt = receipts / host
    if receipt.is_file():
        saved_password = (root / ".local/dev" / f"{host}.admin_password").read_text(encoding="utf-8")
        if receipt.read_text(encoding="utf-8") != name or not secrets.compare_digest(
            saved_password.encode("utf-8"), password.encode("utf-8"),
        ):
            raise ValueError("Use the original company name and password to finish publishing this site.")
    else:
        receipts.mkdir(parents=True, exist_ok=True)
    registry.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=registry.parent, delete=False,
    ) as staged:
        path = Path(staged.name)
        try:
            json.dump([*companies, company], staged, indent=2, ensure_ascii=False)
            staged.write("\n")
        except Exception:
            staged.close()
            path.unlink(missing_ok=True)
            raise
    try:
        if not receipt.is_file():
            if create_company_site(root, host, password):
                raise ProvisioningError("Site setup failed. Check the local setup log before retrying.")
            receipt.write_text(name, encoding="utf-8")
        check_login(host)
        os.replace(path, registry)
    finally:
        path.unlink(missing_ok=True)
    return company


def load_operator_password():
    PASSWORD_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(PASSWORD_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        password = PASSWORD_FILE.read_text(encoding="utf-8").strip()
        if len(password) < 32 or not password.isascii():
            raise ValueError("The local operator password file is invalid.")
        return password
    password = secrets.token_urlsafe(32)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        stream.write(password)
    return password


def page(message="", company=None):
    if company:
        body = (
            f"<p><strong>{escape(company['name'])}</strong> is now in the company launcher.</p>"
            f'<a class="button" href="http://{escape(company["host"])}:8090/login">Open company login</a>'
            "<p>Use Administrator and the password you set. Complete company setup after signing in.</p>"
        )
    else:
        feedback = f'<p role="alert">{escape(message)}</p>' if message else ""
        body = fr"""<p>Create a company with its own sign-in, database and files.</p>
{feedback}
<form method="post" action="/create">
  <label>Company name <input name="name" required maxlength="120" autocomplete="organization"></label>
  <label>Company address
    <span class="address">company-<input name="slug" required maxlength="40"
      pattern="[a-z0-9]([a-z0-9\-]{{0,38}}[a-z0-9])?" aria-describedby="address-help">.localhost</span>
  </label>
  <small id="address-help">Use lowercase letters, numbers and hyphens.</small>
  <label>Administrator password
    <input name="password" required type="password" minlength="12" maxlength="128"
      autocomplete="new-password">
  </label>
  <small>Setup takes a few minutes. Keep this page open.</small>
  <button class="button" type="submit">Create company</button>
</form>"""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>New company · ERP System</title>
<style>
* {{box-sizing:border-box}}
body {{margin:0;background:#f5f3f7;color:#262231;font:16px/1.5 system-ui,sans-serif;padding:24px}}
main {{max-width:500px;margin:clamp(12px,9vh,80px) auto;padding:clamp(20px,5vw,36px);
background:white;border:1px solid #e1dae8;border-radius:24px}}
h1 {{font-size:1.75rem;margin:0}}
p {{margin:10px 0 20px}}
a {{color:#682754}}
form,label {{display:grid;gap:6px}}
form {{gap:12px;margin:18px 0}}
input {{width:100%;min-width:0;padding:10px 12px;border:1px solid #d8d0df;border-radius:10px;font:inherit}}
.address {{display:flex;align-items:center;gap:4px;font-size:.875rem}}
.button {{display:inline-block;justify-self:start;background:#682754;color:white;border:0;border-radius:10px;
padding:10px 16px;text-decoration:none;font:inherit;font-weight:600;cursor:pointer}}
small {{color:#544b60}}
[role=alert] {{padding:12px;background:#fcebea;color:#84251e;border-radius:10px}}
</style></head><body><main>
<h1>{"Company created" if company else "New company"}</h1>
{body}
<a href="{LAUNCHER}">Back to companies</a>
</main></body></html>""".encode("utf-8")


class OperatorHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def respond(self, status, *, message="", company=None, challenge=False):
        body = page(message, company)
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; "
                         "base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        if challenge:
            self.send_header("WWW-Authenticate", 'Basic realm="Company setup"')
        self.end_headers()
        self.wfile.write(body)

    def authorize(self):
        if self.headers.get("Host") != HOST:
            self.respond(400, message="Open the operator form at its local address.")
            return False
        supplied = self.headers.get("Authorization", "").encode("utf-8")
        if not secrets.compare_digest(supplied, self.server.operator_auth):
            self.respond(401, challenge=True, message="Sign in as the workstation operator.")
            return False
        return True

    def do_GET(self):
        if self.authorize():
            self.respond(200 if self.path == "/" else 404)

    def do_POST(self):
        if not self.authorize():
            return
        if self.path != "/create":
            self.respond(404)
            return
        if self.headers.get("Origin") != ORIGIN:
            self.respond(403, message="Submit the form from the company setup page.")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 8192 or self.headers.get_content_type() != "application/x-www-form-urlencoded":
                raise ValueError
            fields = parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True,
                              strict_parsing=True, errors="strict", max_num_fields=3)
            if fields.keys() != {"name", "slug", "password"} or any(len(values) != 1 for values in fields.values()):
                raise ValueError
        except (ValueError, TimeoutError):
            self.respond(400, message="Fill in the three company setup fields.")
            return

        if not CREATE_LOCK.acquire(blocking=False):
            self.respond(409, message="A company is already being set up. Try again after it finishes.")
            return
        try:
            company = create_company(ROOT, fields["name"][0], fields["slug"][0], fields["password"][0])
        except (FileExistsError, json.JSONDecodeError):
            self.respond(409, message="Check the saved directory and site before retrying this address.")
        except ValueError as error:
            self.respond(400, message=str(error))
        except (OSError, ProvisioningError, TimeoutExpired) as error:
            print(f"Company provisioning failed ({type(error).__name__})", flush=True)
            self.respond(503, message="Company setup did not finish. Check the local setup log before retrying.")
        else:
            self.respond(201, company=company)
        finally:
            CREATE_LOCK.release()

    def log_request(self, code="-", size="-"):
        self.log_message("%s %s", self.command, code)


def main():
    with ThreadingHTTPServer((ADDRESS, PORT), OperatorHandler) as server:
        password = load_operator_password()
        server.operator_auth = b"Basic " + base64.b64encode(f"operator:{password}".encode("ascii"))
        print(f"Company setup form at {ORIGIN}/", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
