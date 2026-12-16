import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_input import ROOT, load_module

builder = load_module("assaygate_builder", ROOT / "tools/build.py")


class BuildTests(unittest.TestCase):
    def test_generated_drift(self):
        for path, expected in builder.generated().items():
            with self.subTest(path=path):
                self.assertEqual((ROOT / path).read_bytes(), expected)

    def test_single_canonical_skill(self):
        self.assertEqual(list((ROOT / "skills").rglob("SKILL.md")), [ROOT / "skills/assaygate/SKILL.md"])

    def test_frontmatter(self):
        text = (ROOT / "skills/assaygate/SKILL.md").read_text(encoding="utf-8")
        for field in ("name", "description", "license", "compatibility", "metadata"):
            self.assertIn("\n" + field + ":", text.split("---", 2)[1])

    def test_version_parity(self):
        for file in ("product.json", "plugin.json", "gemini-extension.json"):
            self.assertEqual(json.loads((ROOT / file).read_bytes())["version"], "0.1.0")

    def test_manifest_shapes(self):
        root = json.loads((ROOT / "plugin.json").read_bytes())
        extension = json.loads((ROOT / "gemini-extension.json").read_bytes())
        self.assertTrue(root["$schema"].endswith("/plugin.schema.json"))
        self.assertEqual(extension["contextFileName"], "GEMINI.md")
        self.assertNotIn("mcpServers", root)

    def test_explicit_invocation(self):
        agent = (ROOT / "skills/assaygate/agents/openai.yaml").read_text(encoding="utf-8")
        self.assertIn("allow_implicit_invocation: false", agent)
        self.assertIn("$assaygate", agent)

    def test_vendor_targets(self):
        self.assertEqual(set(builder.VENDORS), {"chatgpt", "antigravity", "gemini-cli", "codex", "opencode",
                                                "github-copilot", "gemini", "skills-cli"})

    def test_portable_skill_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            builder.build_dist(out)
            with zipfile.ZipFile(out / "assaygate-skill.zip") as bundle:
                self.assertEqual(len(bundle.namelist()), 6)
                bundle.extractall(out)
            script = out / "assaygate/scripts/assaygate.py"
            result = subprocess.run([sys.executable, "-I", str(script), "demo", "--format", "json"],
                                    cwd=str(out), capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["honesty_ledger"]["unproven"], 1)

    def test_extension_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            builder.build_dist(out)
            with zipfile.ZipFile(out / "assaygate-gemini-extension.zip") as bundle:
                names = bundle.namelist()
                self.assertIn("assaygate/gemini-extension.json", names)
                self.assertIn("assaygate/skills/assaygate/scripts/assaygate.py", names)
                self.assertFalse(any("BUILD_LOG" in name or "\\" in name or "__pycache__" in name
                                     or name.startswith("/") or ".." in name.split("/") for name in names))

    def test_reproducibility(self):
        with tempfile.TemporaryDirectory() as left, tempfile.TemporaryDirectory() as right:
            builder.build_dist(Path(left))
            builder.build_dist(Path(right))
            for item in Path(left).iterdir():
                self.assertEqual(item.read_bytes(), (Path(right) / item.name).read_bytes())

    def test_checksums(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            builder.build_dist(out)
            lines = (out / "SHA256SUMS").read_text(encoding="ascii").splitlines()
            self.assertEqual(len(lines), 4)
            for line in lines:
                digest, name = line.split("  ")
                self.assertEqual(hashlib.sha256((out / name).read_bytes()).hexdigest(), digest)

    def test_atomic_write_replaces_existing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "existing"
            output.write_bytes(b"old")
            builder.atomic_write(output, b"new")
            self.assertEqual(output.read_bytes(), b"new")
            self.assertEqual(list(output.parent.iterdir()), [output])
