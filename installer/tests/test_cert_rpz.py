import grp
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[2] / "scripts/update-cert-rpz"
loader = importlib.machinery.SourceFileLoader("update_cert_rpz", str(SCRIPT))
spec = importlib.util.spec_from_loader(loader.name, loader)
cert = importlib.util.module_from_spec(spec)
loader.exec_module(cert)


class CertUpdateTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name) / "cert.rpz"
        self.group = grp.getgrgid(os.getgid()).gr_name
        self.feed = b"one.example\ntwo.example"
        self.download = patch.object(cert, "download", side_effect=lambda: self.feed).start()
        self.runtime_serial = 0
        self.run = patch.object(cert.subprocess, "run", side_effect=self.simulate_bind).start()
        self.addCleanup(patch.stopall)

    def simulate_bind(self, command, **kwargs):
        if command[:2] == ["rndc", "reload"]:
            self.runtime_serial = cert.read_metadata(self.output)[2]
        if command[:2] == ["rndc", "zonestatus"]:
            return subprocess.CompletedProcess(command, 0, stdout=f"serial: {self.runtime_serial}\n")
        return subprocess.CompletedProcess(command, 0)

    def update(self):
        cert.update(self.output, self.group, reload=True)

    def test_identical_and_reordered_feed_do_not_write_or_reload(self):
        self.update()
        original = self.output.stat()
        self.run.reset_mock()
        with patch.object(cert, "active_domains", wraps=cert.active_domains) as parse:
            self.update()
            parse.assert_not_called()
            self.feed = b"two.example\none.example\n"
            self.update()
            parse.assert_called_once()
        self.run.assert_not_called()
        self.assertEqual(self.output.stat().st_ino, original.st_ino)
        self.assertEqual(self.output.stat().st_mtime_ns, original.st_mtime_ns)

    def test_changed_feed_replaces_only_after_validation(self):
        self.update()
        _, _, serial = cert.read_metadata(self.output)
        self.run.reset_mock()
        self.feed = b"two.example\nthree.example"
        self.update()
        _, _, new_serial = cert.read_metadata(self.output)
        self.assertGreater(new_serial, serial)
        content = self.output.read_text()
        self.assertNotIn("one.example", content)
        self.assertIn("three.example IN CNAME hole-sinkhole.cert.pl.", content)
        self.assertIn("*.three.example IN CNAME hole-sinkhole.cert.pl.", content)
        self.assertIn("test-rpz.hole.cert.pl IN CNAME", content)
        self.assertEqual([call.args[0][0] for call in self.run.call_args_list],
                         ["named-checkzone", "rndc", "rndc", "rndc"])

    def test_invalid_or_failed_validation_preserves_existing_zone(self):
        self.update()
        original = self.output.read_bytes()
        self.run.reset_mock()
        for feed in (b"", b"<html>bad response</html>", b"$INCLUDE /etc/passwd"):
            self.feed = feed
            with self.assertRaises(ValueError):
                self.update()
        self.run.assert_not_called()
        self.feed = b"new.example"
        self.run.side_effect = subprocess.CalledProcessError(1, "named-checkzone")
        with self.assertRaises(subprocess.CalledProcessError):
            self.update()
        self.assertEqual(self.output.read_bytes(), original)

    def test_failed_reload_is_retried_even_if_feed_is_identical(self):
        def fail_reload(command, **kwargs):
            if command[:2] == ["rndc", "reload"]:
                raise subprocess.CalledProcessError(1, "rndc")
            return self.simulate_bind(command, **kwargs)

        self.run.side_effect = fail_reload
        with self.assertRaises(subprocess.CalledProcessError):
            self.update()
        pending = self.output.with_name(self.output.name + ".reload-pending")
        self.assertTrue(pending.exists())
        original = self.output.stat()
        self.run.reset_mock()
        self.run.side_effect = self.simulate_bind
        self.update()
        self.assertEqual([call.args[0][:2] for call in self.run.call_args_list],
                         [["rndc", "zonestatus"], ["rndc", "reload"], ["rndc", "zonestatus"]])
        self.assertFalse(pending.exists())
        self.assertEqual(self.output.stat().st_mtime_ns, original.st_mtime_ns)

    def test_queued_reload_without_loaded_serial_keeps_pending_marker(self):
        def queue_without_loading(command, **kwargs):
            if command[:2] == ["rndc", "reload"]:
                return subprocess.CompletedProcess(command, 0)
            return self.simulate_bind(command, **kwargs)

        self.run.side_effect = queue_without_loading
        with patch.object(cert.time, "sleep"), self.assertRaises(RuntimeError):
            self.update()
        pending = self.output.with_name(self.output.name + ".reload-pending")
        self.assertTrue(pending.exists())
        self.runtime_serial = cert.read_metadata(self.output)[2]
        self.run.reset_mock()
        self.update()
        self.assertEqual([call.args[0][:2] for call in self.run.call_args_list],
                         [["rndc", "zonestatus"]])
        self.assertFalse(pending.exists())

    def test_download_error_preserves_existing_zone(self):
        self.update()
        original = self.output.read_bytes()
        self.run.reset_mock()
        self.download.side_effect = subprocess.CalledProcessError(22, "curl")
        with self.assertRaises(subprocess.CalledProcessError):
            self.update()
        self.run.assert_not_called()
        self.assertEqual(self.output.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
