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

    @patch("manage.subprocess.check_output", return_value=b"fixture")
    def test_user_scope(self, run):
        self.assertEqual(manage.legacy_token(Path("/test")), b"fixture")
        self.assertIn("--user", run.call_args.args[0])
        self.assertNotIn("fixture", str(run.call_args))


class RollbackTests(unittest.TestCase):
    def test_activation_failure_restores_files_and_cron(self):
        import tempfile
        import os
        import io
        from unittest.mock import Mock

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = root / "config"
            config.write_text("existing")
            credential = root / "credential"
            credential.write_bytes(b"previous")

            def ctl(*args):
                if args[0] == "enable":
                    raise RuntimeError("activation failed")

            proc = Mock(stdout=b"new encrypted data")
            with (
                patch.dict(
                    s.main.__globals__,
                    APP=root,
                    CONFIG=config,
                    CRED=credential,
                    UNITS=root,
                    ctl=ctl,
                    quiet=Mock(return_value=False),
                    provision=Mock(),
                    cron=Mock(return_value=("job", "")),
                    run=Mock(return_value=proc),
                ),
                patch.dict(os.environ, SUDO_USER="test"),
                patch.object(s.os, "geteuid", return_value=0),
                patch.object(s.os, "chown"),
                patch.object(s.os, "umask"),
                patch.object(s.pwd, "getpwnam"),
                patch.object(s.sys, "argv", ["test", "install", "/legacy"]),
                patch.object(s.sys, "stdin", Mock(buffer=io.BytesIO(b"fixture"))),
            ):
                with self.assertRaisesRegex(RuntimeError, "activation failed"):
                    s.main("install")
                s.run.assert_called_with("crontab", "-u", "test", "-", input=b"job")
                self.assertEqual(credential.read_bytes(), b"previous")
                self.assertEqual(config.read_text(), "existing")
