import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import install_system as s
import manage


class InstallerTests(unittest.TestCase):
    def test_remove_only_legacy(self):
        other = "# keep\n0 0 * * * true\n"
        source = Path("/home/user/app")
        old = other + f"*/5 * * * * {source}/run\n"
        self.assertEqual(s.without_job(old, source), other)
        self.assertEqual(s.without_job(other, source), other)

    def test_ids_come_from_the_old_config(self):
        with tempfile.TemporaryDirectory() as folder:
            old = dict(account_id="a" * 32, list_id="b" * 32)
            (Path(folder) / "config.json").write_text(json.dumps(old))
            self.assertEqual(manage.ids(Path(folder)), ["a" * 32, "b" * 32])


class RollbackTests(unittest.TestCase):
    def test_activation_failure_restores_files_and_cron(self):
        import os
        from unittest.mock import Mock

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = root / "config"
            config.write_text("existing")
            vault = root / "vault.env"
            vault.touch()

            def ctl(*args):
                if args[0] == "enable":
                    raise RuntimeError("activation failed")

            with (
                patch.dict(
                    s.main.__globals__,
                    APP=root,
                    CONFIG=config,
                    VAULT=vault,
                    UNITS=root,
                    ctl=ctl,
                    quiet=Mock(return_value=False),
                    provision=Mock(),
                    cron=Mock(return_value=("job", "")),
                    run=Mock(),
                ),
                patch.dict(os.environ, SUDO_USER="test"),
                patch.object(s.os, "geteuid", return_value=0),
                patch.object(s.os, "chown"),
                patch.object(s.os, "umask"),
                patch.object(s.pwd, "getpwnam"),
                patch.object(s.sys, "argv", ["test", "install", "/legacy"]),
            ):
                with self.assertRaisesRegex(RuntimeError, "activation failed"):
                    s.main("install")
                s.run.assert_called_with("crontab", "-u", "test", "-", input=b"job")
                self.assertEqual(config.read_text(), "existing")
