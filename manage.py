"""User-side installer. Finds the IDs and any cron job from an older version."""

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


def main(action):
    if os.geteuid() == 0:
        sys.exit("Run make as your normal user. It invokes sudo internally.")
    os.chdir(ROOT)
    if action == "install" and shutil.which("curl"):
        subprocess.run([sys.executable, "update", "check"], check=True)
    subprocess.run(["sudo", "-v"], check=True)
    source = next((d for d in (ROOT, LEGACY) if (d / "config.json").exists()), ROOT)
    args = [
        "sudo",
        "-n",
        "/usr/bin/python3",
        "-I",
        str(ROOT / "install_system.py"),
        action,
    ]
    if action == "install":
        args.append(str(source))
        configured = ["sudo", "-n", "test", "-s", "/etc/cf-allowlist.env"]
        if subprocess.run(configured).returncode:
            args.extend(ids(source))
    subprocess.run(args, check=True)


if __name__ == "__main__":
    main(sys.argv[1])
