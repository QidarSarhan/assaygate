import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_input import app, fixture, modified, source


class SecurityTests(unittest.TestCase):
    def test_selected_local_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "fixture.json").write_bytes(b"{}")
            self.assertEqual(app.bounded_read(root, "fixture.json"), b"{}")

    def test_link_outside(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "input"
            root.mkdir()
            sibling = root.with_name("input-elsewhere")
            sibling.mkdir()
            (sibling / "fixture.json").write_bytes(b"{}")
            if os.name == "nt":
                env = dict(os.environ, ASSAYGATE_TEST_JUNCTION=str(root / "jump"),
                           ASSAYGATE_TEST_TARGET=str(sibling))
                result = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                     "New-Item -ErrorAction Stop -ItemType Junction "
                     "-Path $env:ASSAYGATE_TEST_JUNCTION -Target $env:ASSAYGATE_TEST_TARGET | Out-Null"],
                    env=env, capture_output=True, timeout=30)
                if result.returncode:
                    self.skipTest("junction creation unavailable")
            else:
                (root / "jump").symlink_to(sibling, target_is_directory=True)
            with self.assertRaises((app.InputError, OSError)):
                app.bounded_read(root, "jump/fixture.json")

    def test_link_inside(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "target.json").write_bytes(b"{}")
            try:
                (root / "link.json").symlink_to(root / "target.json")
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            with self.assertRaises((app.InputError, OSError)):
                app.bounded_read(root, "link.json")

    def test_special_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "folder").mkdir()
            candidate = "folder"
            if hasattr(os, "mkfifo"):
                candidate = "pipe"
                os.mkfifo(root / candidate)
            with self.assertRaises((app.InputError, OSError)):
                app.bounded_read(root, candidate)

    @unittest.skipUnless(os.name == "posix", "POSIX descriptor race")
    def test_path_swap_at_open(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "fixture.json").write_bytes(b"{}")
            (root / "target.json").write_bytes(b"{}")
            real_open = os.open

            def swap(path, flags, **kwargs):
                if path == "fixture.json":
                    (root / path).unlink()
                    (root / path).symlink_to(root / "target.json")
                return real_open(path, flags, **kwargs)

            with patch.object(app.os, "open", side_effect=swap) as mocked:
                with patch.object(app.os, "supports_dir_fd", {mocked}):
                    with self.assertRaises(OSError):
                        app.bounded_read(root, "fixture.json")

    def test_identifier_injection(self):
        blob = modified(lambda d: d["asset"].update(identifier="SYNTHETIC-<script>"))
        with self.assertRaisesRegex(app.InputError, "INVALID_IDENTIFIER"):
            app.decode(blob)

    def test_terminal_control_rejected(self):
        with self.assertRaisesRegex(app.InputError, "INVALID_TEXT"):
            app.decode(modified(lambda d: source(d)["lines"].append("\x1b[1m")))

    def test_excerpt_markup_not_emitted(self):
        source_data = modified(lambda d: source(d).update(citation="https://example.invalid/<script>"))
        report = app.ledger(app.decode(source_data))
        self.assertNotIn("example.invalid", app.markdown(report))
        self.assertNotIn("example.invalid", repr(report))

    def test_secret_key_redacted(self):
        secret = "0x" + "a5" * 32
        with self.assertRaisesRegex(app.InputError, "^SECRET_INPUT$"):
            app.decode(modified(lambda d: source(d)["lines"].append(secret)))

    def test_seed_like_word_run(self):
        marker = "fable fable fable fable fable fable fable fable fable fable fable fable"
        with self.assertRaisesRegex(app.InputError, "^SECRET_INPUT$"):
            app.decode(modified(lambda d: source(d)["lines"].extend([marker[:35], marker[36:]])))

    def test_secret_field(self):
        with self.assertRaisesRegex(app.InputError, "^SECRET_INPUT$"):
            app.decode(modified(lambda d: d.update(private_key="fictional-placeholder")))

    def test_network_denied(self):
        with patch.object(socket, "socket", side_effect=AssertionError("network")), \
                patch.object(socket, "getaddrinfo", side_effect=AssertionError("DNS")):
            data = modified(lambda d: source(d).update(citation="https://example.invalid"))
            self.assertEqual(app.ledger(app.decode(data))["honesty_ledger"]["sourced"], 6)


def unsafe_path(path):
    def test(self):
        with self.assertRaisesRegex(app.InputError, "^UNSAFE_PATH$"):
            app.path_parts(path)
    return test


for name, path in {
    "absolute": "/fixture.json",
    "parent": "../input-other/fixture.json",
    "drive": "C:fixture.json",
    "unc": r"\\fixture\share\evidence.json",
    "device": "NUL.json",
    "stream": "fixture.json:stream",
}.items():
    setattr(SecurityTests, "test_" + name, unsafe_path(path))
