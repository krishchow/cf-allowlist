"""Install a per-user Debian cron job from this checkout."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
JOB = f"*/5 * * * * {ROOT}/run"


def crontab():
    result = subprocess.run(
        ["crontab", "-l"],
        capture_output=True,
        text=True,
        env=dict(os.environ, LC_ALL="C"),
    )
    if result.returncode == 0:
        return result.stdout
    if result.returncode == 1 and result.stderr.startswith("no crontab for "):
        return ""
    sys.exit(result.stderr or "Cannot read crontab")


def schedule(enable):
    old = crontab()
    lines = [line for line in old.splitlines(keepends=True) if line.strip() != JOB]
    new = "".join(lines)
    if enable:
        if new and not new.endswith("\n"):
            new += "\n"
        new += JOB + "\n"
    if old != new:
        subprocess.run(["crontab", "-"], input=new, text=True, check=True)
    print(
        "Scheduled " + JOB
        if enable
        else "Schedule removed. Local files and Cloudflare list retained."
    )


def install():
    if not re.fullmatch(r"[/A-Za-z0-9_.-]+", str(ROOT)):
        sys.exit("Use a checkout path with letters, digits, /, _, - and . only.")
    for tool in ("curl", "flock", "timeout", "logger", "crontab", "systemd-creds"):
        if not shutil.which(tool):
            sys.exit(f"Missing {tool}. See README for Debian packages.")
    crontab()
    if not sys.stdin.isatty():
        sys.exit("Run make install in an interactive terminal.")
    ROOT.chmod(0o700)
    config = Path("config.json")
    if not config.exists():
        values = {}
        for key in ("account_id", "list_id"):
            value = input(f"Cloudflare {key}: ").strip().lower()
            if not re.fullmatch("[0-9a-f]{32}", value):
                sys.exit("Expected a 32-character hex ID.")
            values[key] = value
        with config.open("x") as f:
            json.dump(values, f, indent=2)
    else:
        print("Using existing config.json")
    command = ["./update"] if Path("token.cred").exists() else ["./update", "setup"]
    subprocess.run(["flock", "-n", "run.lock", *command], check=True)
    schedule(True)


if __name__ == "__main__":
    os.chdir(ROOT)
    os.umask(0o077)
    action = sys.argv[1]
    if action == "install":
        install()
    elif action == "uninstall":
        schedule(False)
    elif action == "status":
        print(JOB if JOB in crontab().splitlines() else "Not scheduled")
        log = Path("last.log")
        print(log.read_text() if log.exists() else "No cron run logged yet.")
