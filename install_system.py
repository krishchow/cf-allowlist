"""Privileged installation only. The updater always runs as its own user."""

import os, pwd, re, shutil, subprocess, sys, tempfile
from pathlib import Path

SRC = Path(__file__).resolve().parent
APP = Path("/opt/cf-allowlist")
CONFIG = Path("/etc/cf-allowlist.env")
CRED = Path("/etc/credstore.encrypted/cf-allowlist")
UNITS = Path("/etc/systemd/system")
NAME = "cf-allowlist"
SERVICE = NAME + ".service"
TIMER = NAME + ".timer"


def run(*args, **kw):
    return subprocess.run(args, check=True, **kw)


def ctl(*args):
    run("systemctl", *args)


def quiet(*args):
    return subprocess.run(["systemctl", *args], capture_output=True).returncode == 0


def atomic(path, content, mode=0o600):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(content)
        os.fchmod(out.fileno(), mode)
    Path(out.name).replace(path)


def without_job(old, source):
    job = f"*/5 * * * * {source}/run"
    return "".join(
        line for line in old.splitlines(keepends=True) if line.strip() != job
    )


def cron(user, source):
    if not shutil.which("crontab"):
        return "", ""
    proc = subprocess.run(
        ["crontab", "-u", user, "-l"],
        capture_output=True,
        text=True,
        env=dict(os.environ, LC_ALL="C"),
    )
    if proc.returncode and not proc.stderr.startswith("no crontab for "):
        sys.exit("Cannot inspect the previous schedule")
    return proc.stdout, without_job(proc.stdout, source)


def uninstall():
    if (UNITS / TIMER).exists():
        ctl("disable", "--now", TIMER)
    if (UNITS / SERVICE).exists():
        ctl("stop", SERVICE)
    for unit in (SERVICE, TIMER):
        (UNITS / unit).unlink(missing_ok=True)
    ctl("daemon-reload")
    if APP.exists():
        shutil.rmtree(APP)
    print("Removed service. Configuration and encrypted credential retained.")


def provision():
    if (
        not Path("/usr/bin/curl").exists()
        or subprocess.run(
            ["/usr/bin/python3", "-I", "-c", "import ensurepip"], capture_output=True
        ).returncode
    ):
        run("apt-get", "update", stdin=subprocess.DEVNULL)
        run(
            "apt-get",
            "install",
            "-y",
            "python3-venv",
            "curl",
            "ca-certificates",
            stdin=subprocess.DEVNULL,
        )
    try:
        pwd.getpwnam(NAME)
    except KeyError:
        run(
            "useradd",
            "--system",
            "--user-group",
            "--no-create-home",
            "--shell",
            "/usr/sbin/nologin",
            NAME,
        )
    APP.mkdir(parents=True, exist_ok=True, mode=0o755)
    run("/usr/bin/python3", "-I", "-m", "venv", str(APP / "venv"))
    cmd = [
        str(APP / "venv/bin/python"),
        "-I",
        "-m",
        "pip",
        "--isolated",
        "install",
        "--no-deps",
        "--require-hashes",
        "-r",
        str(SRC / "requirements.txt"),
    ]
    if list(SRC.glob("demurely-*.whl")):
        cmd.extend(["--no-index", "--find-links", str(SRC)])
    run(*cmd, stdin=subprocess.DEVNULL)
    atomic(APP / "update", (SRC / "update").read_bytes(), 0o644)
    for unit in (SERVICE, TIMER):
        atomic(UNITS / unit, (SRC / unit).read_bytes(), 0o644)


def main(action):
    if os.geteuid() != 0:
        sys.exit("Use make install")
    os.umask(0o022)
    if action == "uninstall":
        return uninstall()
    token = sys.stdin.buffer.read().strip()
    user = os.environ["SUDO_USER"]
    source = Path(sys.argv[2]) if action == "install" else SRC
    old, new = cron(user, source) if action == "install" else ("", "")
    enabled = quiet("is-enabled", TIMER)
    paths = [CRED, CONFIG, APP / "update", APP / ".env", UNITS / SERVICE, UNITS / TIMER]
    backup = {p: (p.read_bytes(), p.stat()) if p.exists() else None for p in paths}
    changed = False
    if enabled:
        ctl("stop", TIMER)
    try:
        if action == "install":
            provision()
        if not CONFIG.exists():
            account, target = sys.argv[3:5]
            if not all(re.fullmatch("[a-f0-9]{32}", v) for v in (account, target)):
                raise ValueError("Invalid IDs")
            atomic(
                CONFIG,
                f"CF_ACCOUNT_ID={account}\nCF_LIST_ID={target}\nCF_API_TOKEN=systemd://cloudflare\n".encode(),
            )
        if token:
            CRED.parent.mkdir(exist_ok=True, mode=0o700)
            encrypted = run(
                "systemd-creds",
                "encrypt",
                "--name=cloudflare",
                "--with-key=host",
                "-",
                "-",
                input=token,
                stdout=subprocess.PIPE,
            )
            atomic(CRED, encrypted.stdout)
        atomic(APP / ".env", CONFIG.read_bytes(), 0o640)
        os.chown(APP / ".env", 0, pwd.getpwnam(NAME).pw_gid)
        ctl("daemon-reload")
        ctl("start", SERVICE)
        if old != new:
            if cron(user, source)[0] != old:
                raise RuntimeError("Schedule changed during installation")
            run("crontab", "-u", user, "-", input=new.encode())
            changed = True
        ctl("enable", "--now", TIMER)
        ctl("is-active", TIMER)
        ctl("list-timers", TIMER, "--no-pager")
    except BaseException:
        quiet("disable", "--now", TIMER)
        if changed:
            run("crontab", "-u", user, "-", input=old.encode())
        for path, item in backup.items():
            if item:
                data, st = item
                atomic(path, data, st.st_mode & 0o777)
                os.chown(path, st.st_uid, st.st_gid)
            else:
                path.unlink(missing_ok=True)
        ctl("daemon-reload")
        if enabled:
            ctl("enable", "--now", TIMER)
        raise
    print("Live sync succeeded. Use make status and make logs.")


if __name__ == "__main__":
    main(sys.argv[1])
