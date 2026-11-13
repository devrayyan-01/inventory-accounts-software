"""Create ignored local Docker configuration without replacing existing credentials."""

import argparse
import os
from pathlib import Path
import secrets


def initialize(root: Path, environment: str) -> Path:
    if environment not in ("dev", "test"):
        raise ValueError("Environment must be dev or test")
    destination = root.resolve() / ".local" / environment
    destination.parent.mkdir(exist_ok=True)
    destination.mkdir(mode=0o700)
    secret = destination / "db_root_password"
    with os.fdopen(os.open(secret, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
        stream.write(secrets.token_hex(32))
    port = 8090 if environment == "dev" else 8091
    # No credential values belong in Compose interpolation or process arguments.
    config = (
        "APP_IMAGE=inventory-accounts:phase01\n"
        f"HTTP_PORT={port}\n"
        f"DB_ROOT_PASSWORD_FILE='{secret.as_posix()}'\n"
    )
    with (destination / "compose.env").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(config)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("environment", choices=("dev", "test"))
    args = parser.parse_args()
    path = initialize(Path(__file__).resolve().parents[1], args.environment)
    print(f"Created local {args.environment} configuration at {path}; credentials were not printed.")
