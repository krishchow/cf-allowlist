import runpy
import unittest
from unittest.mock import patch

app = runpy.run_path("update")
sync = app["sync"]
desired = {"1.1.1.1", "2606:4700:4700::/64"}


class Tests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(ip=ip, comment="debian-home") for ip in desired]
        self.writes = []

        def request(token, body=None):
            if body is not None:
                self.writes.append(body)
                self.rows = body
            return self.rows

        self.api = request

    def test_unchanged(self):
        self.assertEqual(sync(self.api, "test", desired), "unchanged")
        self.assertFalse(self.writes)

    @patch("time.sleep")
    def test_replace(self, sleep):
        self.rows[0]["ip"] = "8.8.8.8"
        self.assertEqual(sync(self.api, "test", desired), "updated")
        self.assertEqual(len(self.writes), 1)
        self.assertEqual({row["ip"] for row in self.rows}, desired)

    @patch("time.sleep")
    def test_remove_stale_address_even_when_current_addresses_present(self, sleep):
        self.rows.append(dict(ip="8.8.8.8", comment="debian-home"))
        self.assertEqual(sync(self.api, "test", desired), "updated")
        self.assertEqual({row["ip"] for row in self.rows}, desired)
        self.assertEqual(sync(self.api, "test", desired), "unchanged")
        self.assertEqual(len(self.writes), 1)

    def test_manual(self):
        self.rows.append(dict(ip="8.8.8.8"))
        with self.assertRaises(RuntimeError):
            sync(self.api, "test", desired)
        self.assertFalse(self.writes)

    @patch("subprocess.check_output", return_value="ip=2606:4700:4700::1111\n")
    def test_prefix(self, curl):
        self.assertEqual(app["public"](6), "2606:4700:4700::/64")

    @patch("subprocess.check_output", return_value="ip=192.168.0.1\n")
    def test_private(self, curl):
        with self.assertRaises(ValueError):
            app["public"](4)


class Integration(unittest.TestCase):
    def test_resolution(self):
        import os, tempfile, pathlib
        from unittest.mock import Mock

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / ".env").write_text(
                "CF_ACCOUNT_ID="
                + "0" * 32
                + "\nCF_LIST_ID="
                + "1" * 32
                + "\nCF_API_TOKEN=systemd://cloudflare"
            )
            api = Mock(
                return_value=[dict(ip=ip, comment="debian-home") for ip in desired]
            )
            with (
                patch.dict(
                    app["main"].__globals__,
                    root=root,
                    public=Mock(side_effect=sorted(desired) * 2),
                    request=api,
                ),
                patch.dict(os.environ, CREDENTIALS_DIRECTORY=tmp),
                patch("sys.argv", ["update"]),
            ):
                with self.assertRaisesRegex(SystemExit, "SecretNotFound"):
                    app["main"]()
                api.assert_not_called()
                (root / "cloudflare").write_text("fake")
                app["main"]()
                api.assert_called_once()
                self.assertEqual(api.call_args.args[1], "fake")
