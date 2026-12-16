import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from test_build import builder
from test_cli import cli
from test_input import app, FIXTURE


class BoundaryTests(unittest.TestCase):
    def test_exact_limit_and_overflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "selected.json"
            path.write_bytes(FIXTURE.read_bytes().ljust(app.MAX_BYTES, b" "))
            result = cli("validate", path.name, cwd=tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            with path.open("ab") as stream:
                stream.write(b" ")
            for command in ("validate", "render"):
                result = cli(command, path.name, cwd=tmp)
                self.assertEqual((result.returncode, result.stdout), (2, b""))
                self.assertIn(b"INPUT_SIZE", result.stderr)
                self.assertIn(str(app.MAX_BYTES).encode(), result.stderr)
                self.assertNotIn(path.name.encode(), result.stderr)

    def test_reader_stops_after_sentinel(self):
        stream = io.BytesIO(b"x" * (app.MAX_BYTES * 2))
        with self.assertRaisesRegex(app.InputError, "^INPUT_SIZE$"):
            app.read_evidence(stream)
        self.assertEqual(stream.tell(), app.MAX_BYTES + 1)

    def check_external_link(self, create):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "input"
            root.mkdir()
            target = root.parent / "external.json"
            target.write_bytes(FIXTURE.read_bytes())
            link = root / "selected.json"
            try:
                create(target, link)
            except (OSError, NotImplementedError):
                self.skipTest("link creation unavailable")
            result = cli("render", link.name, cwd=root)
            self.assertEqual((result.returncode, result.stdout), (2, b""))
            self.assertNotIn(target.name.encode(), result.stderr)
            with patch.object(builder, "ROOT", root):
                with self.assertRaises(ValueError):
                    builder.read_file(link.name)

    def test_external_symlink(self):
        self.check_external_link(os.symlink)

    def test_external_hardlink(self):
        self.check_external_link(os.link)

    def test_build_input_limit(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(builder, "ROOT", Path(tmp)):
            (Path(tmp) / "product.json").write_bytes(b" " * (builder.MAX_BUILD_BYTES + 1))
            with self.assertRaisesRegex(ValueError, "exceeds 1 MiB"):
                builder.generated()

    def test_failed_replace_preserves_output_and_removes_temp(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report"
            path.write_bytes(b"previous")
            with patch.object(builder.os, "replace", side_effect=OSError("interrupted")) as replace:
                with self.assertRaises(OSError):
                    builder.atomic_write(path, b"replacement")
            self.assertEqual(Path(replace.call_args[0][0]).parent, path.parent)
            self.assertEqual(path.read_bytes(), b"previous")
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_release_tag_and_generated_assets(self):
        self.assertEqual(builder.main(["--check", "--expect-tag", "v0.1.0"]), 0)
        with patch("sys.stderr", new_callable=io.StringIO):
            self.assertNotEqual(builder.main(["--check", "--expect-tag", "v0.1.1"]), 0)
        outputs = builder.generated()
        for rel, data in outputs.items():
            if rel.endswith(".svg"):
                ElementTree.fromstring(data)
            if rel.endswith((".md", ".yml")):
                self.assertNotIn(b"@@", data, rel)
        for lang in ("README.md", "README.ar.md"):
            self.assertIn(b"3.14", outputs[lang])
            self.assertIn(b"UNPROVEN", outputs[lang])
        for key in builder.VENDORS:
            if key == "skills-cli":
                continue
            prefix = "vendors/%s/" % key
            if key == "gemini-cli":
                prefix += "extension/skills/"
            for rel in builder.SOURCES + ("agents/openai.yaml", builder.DEMO):
                self.assertEqual(outputs[prefix + "assaygate/" + rel],
                                 builder.read_file(builder.SKILL + rel))
