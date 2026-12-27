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

        mock = patch.dict(sync.__globals__, api=request)
        mock.start()
        self.addCleanup(mock.stop)

    def test_unchanged(self):
        self.assertEqual(sync("test", desired), "unchanged")
        self.assertFalse(self.writes)

    @patch("time.sleep")
    def test_replace(self, sleep):
        self.rows[0]["ip"] = "8.8.8.8"
        self.assertEqual(sync("test", desired), "updated")
        self.assertEqual(len(self.writes), 1)
        self.assertEqual({row["ip"] for row in self.rows}, desired)

    @patch("time.sleep")
    def test_remove_stale_address_even_when_current_addresses_present(self, sleep):
        self.rows.append(dict(ip="8.8.8.8", comment="debian-home"))
        self.assertEqual(sync("test", desired), "updated")
        self.assertEqual({row["ip"] for row in self.rows}, desired)
        self.assertEqual(sync("test", desired), "unchanged")
        self.assertEqual(len(self.writes), 1)

    def test_manual(self):
        self.rows.append(dict(ip="8.8.8.8"))
        with self.assertRaises(RuntimeError):
            sync("test", desired)
        self.assertFalse(self.writes)

    @patch("subprocess.check_output", return_value="ip=2606:4700:4700::1111\n")
    def test_prefix(self, curl):
        self.assertEqual(app["public"](6), "2606:4700:4700::/64")

    @patch("subprocess.check_output", return_value="ip=192.168.0.1\n")
    def test_private(self, curl):
        with self.assertRaises(ValueError):
            app["public"](4)


class CredentialTests(unittest.TestCase):
    def test_round_trip_before_replacing(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "token.cred"
            path.write_bytes(b"previous")
            with patch.dict(app["store_token"].__globals__, root=root, token_file=path):
                with patch("subprocess.run") as run:
                    run.return_value.stdout = b"invalid"
                    with self.assertRaises(SystemExit):
                        app["store_token"]("example")
                    self.assertEqual(path.read_bytes(), b"previous")
                    run.reset_mock()
                    from subprocess import CompletedProcess

                    run.side_effect = [
                        CompletedProcess([], 0, b"ciphertext"),
                        CompletedProcess([], 0, b"example"),
                    ]
                    app["store_token"]("example")
                    self.assertEqual(path.read_bytes(), b"ciphertext")
                    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                    args = run.call_args_list[0].args[0]
                    self.assertIn("--user", args)
                    self.assertIn("--with-key=host", args)
                    self.assertNotIn("example", args)
