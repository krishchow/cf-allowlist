"""User-side installer. Keep the existing user's decryption context."""

import getpass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import shutil

ROOT = Path(__file__).resolve().parent
LEGACY = Path.home() / "debian-home"


def ids(directory):
    path = directory / "config.json"
    config = json.loads(path.read_text()) if path.exists() else {}
    result = []
    for key in ("account_id", "list_id"):
        value = config.get(key) or input("Cloudflare " + key + ": ").strip().lower()
        if not re.fullmatch("[a-f0-9]{32}", value):
            sys.exit("Expected a 32-character hexadecimal ID")
        result.append(value)
    return result


def legacy_token(directory):
    return subprocess.check_output(
        [
            "systemd-creds",
            "decrypt",
            "--user",
            "--name=cf-allowlist",
            str(directory / "token.cred"),
            "-",
        ]
    )


def main(action):
    if os.geteuid() == 0:
        sys.exit("Run make as your normal user. It invokes sudo internally.")
    os.chdir(ROOT)
    if action == "install" and shutil.which("curl"):
        subprocess.run([sys.executable, "update", "check"], check=True)
    subprocess.run(["sudo", "-v"], check=True)
    existing = (
        subprocess.run(
            ["sudo", "-n", "test", "-s", "/etc/credstore.encrypted/cf-allowlist"]
        ).returncode
        == 0
    )
    source = next((d for d in (ROOT, LEGACY) if (d / "token.cred").exists()), ROOT)
    args = [
        "sudo",
        "-n",
        "/usr/bin/python3",
        "-I",
        str(ROOT / "install_system.py"),
        action,
    ]
    secret = b""
    if action == "install":
        args.append(str(source))
        if not existing:
            args.extend(ids(source))
    if action == "rotate" or (action == "install" and not existing):
        if action == "install" and (source / "token.cred").exists():
            print("Migrating existing user credential")
            secret = legacy_token(source)
        else:
            if not sys.stdin.isatty():
                sys.exit("Interactive terminal required")
            secret = (
                getpass.getpass("Cloudflare Account Filter Lists Edit token: ")
                .strip()
                .encode()
            )
        if not secret.strip():
            sys.exit("Empty token")
    subprocess.run(args, input=secret, check=True)


if __name__ == "__main__":
    main(sys.argv[1])
