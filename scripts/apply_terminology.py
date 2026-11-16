"""Apply product branding and disable tutorials/promotions on explicitly named local sites."""

import argparse
import subprocess


CONTAINERS = {
    "inventory-accounts-dev-backend-1": {"company-a.localhost", "company-b.localhost", "acceptance.localhost", "demo.localhost"},
    "inventory-accounts-test-backend-1": {"restore.localhost"},
}
SITES = set().union(*CONTAINERS.values())
CODE = (
    "import sys, frappe; "
    "frappe.init(site=sys.argv[1]); frappe.connect(); "
    "from distribution_suite.branding import apply_terminology_metadata; "
    "apply_terminology_metadata(); frappe.db.commit(); frappe.destroy()"
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", action="append", required=True, choices=sorted(SITES))
    parser.add_argument("--container", default="inventory-accounts-dev-backend-1", choices=sorted(CONTAINERS))
    args = parser.parse_args()
    if any(site not in CONTAINERS[args.container] for site in args.site):
        parser.error('The selected sites do not belong to that local container')
    for site in args.site:
        subprocess.run(
            ["docker", "exec", "-w", "/home/frappe/frappe-bench/sites", args.container,
             "/home/frappe/frappe-bench/env/bin/python", "-c", CODE, site],
            check=True,
        )
        print(f"Applied terminology metadata to {site}")


if __name__ == "__main__":
    main()
