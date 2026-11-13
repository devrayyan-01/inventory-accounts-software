"""Restore an evaluation backup into the empty TEST site restore.localhost.

Usage: py -3 scripts/restore_evaluation.py
       py -3 scripts/restore_evaluation.py .local/backups/acceptance

Requires an existing empty restore.localhost in the TEST Compose project, its
ignored root/admin password files, and one unencrypted native full database
backup, public/private tar or tgz archives, and site_config_backup.json. The
optional directory must remain beneath this project's .local/backups. Native
archive layouts ./site/{public,private}/files or sites/site/... are supported;
links and paths outside those trees are refused. No source backup is changed.

The fixed test database is recreated only after checking business masters,
transactions, nonfolder attachments, added users and API keys are absent.
Only the source encryption_key is copied; target DB credentials are retained.
Failures may leave a partial target: inspect it before attempting another run.
"""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile


CONTAINER_CODE = """import json
import os
from pathlib import Path
import sys

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

payload = json.load(sys.stdin)
site = payload['site']
require(site == 'restore.localhost', 'Only the fixed restore evaluation site is allowed')
os.chdir('/home/frappe/frappe-bench/sites')
config_path = Path(site) / 'site_config.json'
require(config_path.is_file(), 'Create the empty restore evaluation site first')
original_config = json.loads(config_path.read_text(encoding='utf-8'))
database_config = {key: value for key, value in original_config.items() if key.startswith('db_')}
require(database_config.get('db_name') and database_config.get('db_password'), 'Target database configuration is incomplete')
for key in ('database', 'public', 'private'):
    name = payload[key]
    require(isinstance(name, str) and Path(name).name == name and '/' not in name and '\\\\' not in name,
            'Backup paths must be plain filenames')

import frappe
from frappe.commands.site import _restore, set_user_password
from frappe.installer import update_site_config
from frappe.utils.synchronization import filelock

frappe.init(site)
try:
    # Native _new_site clears site locks; keep this operator lock at bench scope.
    with filelock('evaluation_restore', timeout=1, is_global=True):
        frappe.connect()
        apps = set(frappe.get_installed_apps())
        require({'frappe', 'erpnext'} <= apps <= {'frappe', 'erpnext', 'distribution_suite'},
                'Unexpected target installed apps')
        for doctype in (
            'Company', 'Item', 'Customer', 'Supplier', 'Batch', 'Serial No',
            'Contact', 'Address', 'Bank Account',
            'Quotation', 'Supplier Quotation', 'Request for Quotation', 'Sales Order', 'Purchase Order',
            'Material Request', 'Purchase Receipt', 'Purchase Invoice', 'Delivery Note', 'Sales Invoice',
            'Payment Entry', 'Journal Entry', 'Stock Entry', 'Stock Reconciliation',
            'Payment Request', 'Payment Order', 'Bank Transaction',
            'GL Entry', 'Stock Ledger Entry', 'Payment Ledger Entry',
            'Serial and Batch Bundle', 'Stock Reservation Entry',
        ):
            require(frappe.db.count(doctype) == 0, 'Target evaluation site is not empty')
        # Native installation creates Home/Attachments folders and these two users.
        require(frappe.db.count('File', {'is_folder': 0}) == 0,
                'Target evaluation site has attachments')
        require(frappe.db.count('User', {'name': ['not in', ['Administrator', 'Guest']]}) == 0,
                'Target evaluation site has additional users')
        require(frappe.db.count('User', {'api_key': ['is', 'set']}) == 0,
                'Target evaluation site has API credentials')
        update_site_config('encryption_key', payload['encryption_key'])
        frappe.destroy()
        frappe.init(site)
        _restore(
            site=site,
            sql_file_path='/opt/evaluation-backup/' + payload['database'],
            db_root_username='root',
            db_root_password=payload['db_root_password'],
            admin_password=payload['admin_password'],
            encryption_key=None,
            force=False,
            verbose=False,
            with_public_files='/opt/evaluation-backup/' + payload['public'],
            with_private_files='/opt/evaluation-backup/' + payload['private'],
        )
        restored_config = json.loads(config_path.read_text(encoding='utf-8'))
        require({key: value for key, value in restored_config.items() if key.startswith('db_')} == database_config,
                'Target database configuration changed unexpectedly')
        set_user_password(site, 'Administrator', payload['admin_password'], logout_all_sessions=True)
finally:
    frappe.destroy()
print(json.dumps({'restored': True, 'site': site, 'target_database_config_preserved': True}))
"""


class RestoreInputError(ValueError):
    pass


def validate_archive(path: Path, scope: str) -> None:
    with tarfile.open(path, "r:*") as archive:
        for member in archive:
            parts = member.name.rstrip("/").split("/")
            if (
                member.name.startswith("/") or "\\" in member.name or ":" in member.name
                or ".." in parts or parts[2:4] != [scope, "files"]
                or not (member.isfile() or member.isdir())
            ):
                raise RestoreInputError("Backup archive contains an unsupported path or link")


def restore_evaluation(root: Path, backup_directory=None) -> int:
    root = root.resolve()
    backup_base = (root / ".local" / "backups").resolve()
    candidate = Path(backup_directory) if backup_directory is not None else Path(".local/backups/acceptance")
    backup = (candidate if candidate.is_absolute() else root / candidate).resolve()
    if not backup_base.is_relative_to(root) or not backup.is_relative_to(backup_base):
        raise RestoreInputError("Backup directory must remain beneath this project's .local/backups")
    if not backup.is_dir():
        raise RestoreInputError("Backup directory does not exist")

    entries = list(backup.iterdir())
    database = [path for path in entries if path.name.endswith("database.sql.gz")]
    private = [path for path in entries if path.name.endswith(("private-files.tar", "private-files.tgz"))]
    public = [path for path in entries if path.name.endswith(("files.tar", "files.tgz")) and path not in private]
    config = [path for path in entries if path.name.endswith("site_config_backup.json")]
    if any(len(group) != 1 for group in (database, public, private, config)):
        raise RestoreInputError("Require exactly one native database, public-files, private-files and site-config backup")
    for path in (database[0], public[0], private[0], config[0]):
        if (
            not path.is_file() or path.is_symlink() or path.resolve().parent != backup
            or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", path.name) is None
        ):
            raise RestoreInputError("Backup artifacts must be regular files with safe native filenames")
    with database[0].open("rb") as stream:
        if stream.read(2) != b"\x1f\x8b":
            raise RestoreInputError("Only unencrypted native gzip database backups are supported")
    validate_archive(public[0], "public")
    validate_archive(private[0], "private")
    source_config = json.loads(config[0].read_text(encoding="utf-8"))
    if not isinstance(source_config, dict) or not isinstance(source_config.get("encryption_key"), str) or not source_config["encryption_key"]:
        raise RestoreInputError("Source site-config backup must contain an encryption_key")

    local = root / ".local" / "test"
    if not (local / "compose.env").is_file():
        raise RestoreInputError("Initialize the TEST Compose environment first")
    root_password = (local / "db_root_password").read_text(encoding="utf-8").rstrip("\r\n")
    admin_password = (local / "restore.localhost.admin_password").read_text(encoding="utf-8").rstrip("\r\n")
    if not root_password or not admin_password:
        raise RestoreInputError("TEST root/admin password files must not be empty")
    payload = {
        "site": "restore.localhost", "db_root_password": root_password,
        "admin_password": admin_password, "encryption_key": source_config["encryption_key"],
        "database": database[0].name, "public": public[0].name, "private": private[0].name,
    }
    command = [
        "docker", "compose", "--env-file", str(local / "compose.env"),
        "-f", str(root / "deploy" / "compose.yaml"),
        "-f", str(root / "deploy" / "compose.test.yaml"),
        "run", "--rm", "--no-deps", "-T", "--entrypoint", "env",
        "--volume", backup.as_posix() + ":/opt/evaluation-backup:ro",
        "backend", "env/bin/python", "-c", CONTAINER_CODE,
    ]
    result = subprocess.run(command, input=json.dumps(payload), text=True, encoding="utf-8", errors="replace", capture_output=True, check=False, cwd=root)
    known_secrets = {root_password, admin_password, source_config["encryption_key"]}
    known_secrets.update(value for key, value in source_config.items() if isinstance(value, str) and value and any(marker in key.lower() for marker in ("password", "key", "token", "secret")))
    for output, stream in ((result.stdout, sys.stdout), (result.stderr, sys.stderr)):
        safe_output = output or ""
        for secret in sorted(known_secrets, key=len, reverse=True):
            safe_output = safe_output.replace(secret, "[REDACTED]")
        print(safe_output, end="", file=stream)
    return result.returncode


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("backup_directory", nargs="?")
    args = parser.parse_args(argv)
    try:
        result = restore_evaluation(Path(__file__).resolve().parents[1], args.backup_directory)
    except RestoreInputError as error:
        print(str(error), file=sys.stderr)
        return 1
    except (OSError, ValueError, tarfile.TarError):
        print("Restore refused: check backup files, TEST credentials and Docker availability; exception details suppressed.", file=sys.stderr)
        return 1
    if result:
        print("Restore failed; source backups were retained. Inspect the partial TEST target before retrying.", file=sys.stderr)
    return result


if __name__ == "__main__":
    raise SystemExit(main())
