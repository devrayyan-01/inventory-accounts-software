"""Create one allowlisted local ERPNext site; credentials stay in ignored .local files.

Usage: py -3 scripts/create_site.py dev company-a.localhost
       py -3 scripts/create_site.py dev company-b.localhost
       py -3 scripts/create_site.py test restore.localhost
       py -3 scripts/create_site.py dev acceptance.localhost
       py -3 scripts/create_site.py dev demo.localhost

An existing admin-password file always refuses a retry. After a failed attempt,
inspect the partial site/database before manually moving that file aside; this
command never forces replacement of an existing site or database.
"""

import argparse
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys


ALLOWED_SITES = {
    "dev": ("company-a.localhost", "company-b.localhost", "acceptance.localhost", "demo.localhost"),
    "test": ("restore.localhost",),
}

CONTAINER_CODE = """import json
import os
import sys

payload = json.load(sys.stdin)
os.chdir('/home/frappe/frappe-bench/sites')
from frappe.commands.site import new_site

apps = ['--install-app', 'erpnext']
if payload.get('distribution_suite'):
    apps += ['--install-app', 'distribution_suite']

new_site.main(
    args=[payload['site'], '--db-host', 'db', '--db-port', '3306',
          '--mariadb-user-host-login-scope', '%', *apps],
    default_map={'db_root_password': payload['db_root_password'],
                 'admin_password': payload['admin_password']},
    standalone_mode=False,
)
"""


def create_site(root: Path, environment: str, site: str) -> int:
    if site not in ALLOWED_SITES.get(environment, ()):
        raise ValueError("Site is not allowlisted for this local environment")
    return _create_site(root, environment, site, secrets.token_hex(32))


def create_company_site(root: Path, site: str, admin_password: str) -> int:
    if not re.fullmatch(r"company-[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?\.localhost", site):
        raise ValueError("Invalid local company address")
    if site in ALLOWED_SITES["dev"]:
        raise ValueError("This address is already reserved")
    return _create_site(root, "dev", site, admin_password, distribution_suite=True)


def _create_site(
    root: Path, environment: str, site: str, admin_password: str, *, distribution_suite: bool = False,
) -> int:
    root = root.resolve()
    local = root / ".local" / environment
    root_password = (local / "db_root_password").read_text(encoding="utf-8").rstrip("\r\n")
    if not root_password:
        raise ValueError("Database root password file is empty")
    configuration = local / "compose.env"
    if not configuration.is_file():
        raise FileNotFoundError("Missing local compose.env; initialize the environment first")

    admin_file = local / f"{site}.admin_password"
    with os.fdopen(os.open(admin_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as stream:
        stream.write(admin_password)

    overlay = "local" if environment == "dev" else "test"
    command = [
        "docker", "compose", "--env-file", str(configuration),
        "-f", str(root / "deploy" / "compose.yaml"),
        "-f", str(root / "deploy" / f"compose.{overlay}.yaml"),
        "exec", "-T",
        "backend", "env/bin/python", "-c", CONTAINER_CODE,
    ]
    payload = {"site": site, "db_root_password": root_password, "admin_password": admin_password}
    if distribution_suite:
        payload["distribution_suite"] = True
    result = subprocess.run(
        command,
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=False,
        timeout=600,
        cwd=root,
    )
    for output, stream in ((result.stdout, sys.stdout), (result.stderr, sys.stderr)):
        safe_output = output or ""
        for password in sorted((root_password, admin_password), key=len, reverse=True):
            safe_output = safe_output.replace(password, "[REDACTED]")
        print(safe_output, end="", file=stream)
    return result.returncode


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("environment", choices=("dev", "test"))
    parser.add_argument("site")
    args = parser.parse_args(argv)
    try:
        result = create_site(Path(__file__).resolve().parents[1], args.environment, args.site)
    except FileExistsError:
        print("Admin password file already exists; creation refused. Inspect the existing site before any manual retry.", file=sys.stderr)
        return 1
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 1
    except OSError:
        print("Cannot read local configuration, save the exclusive admin password, or run Docker; inspect .local and Docker availability.", file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired:
        print("Site setup timed out. Inspect the site before retrying.", file=sys.stderr)
        return 1
    if result:
        print("Site creation failed; the admin password file was retained. Inspect the partial site before any manual retry.", file=sys.stderr)
    else:
        print(f"Created {args.site}; administrator password is in .local/{args.environment}/{args.site}.admin_password")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
