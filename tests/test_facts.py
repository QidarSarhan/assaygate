import json
import re
import subprocess
import sys
import unittest

from test_input import FIXTURE, ROOT, SCRIPT, app, fixture


class FactTests(unittest.TestCase):
    def test_actual_markdown_matches_snapshot(self):
        result = subprocess.run([sys.executable, "-I", str(SCRIPT), "demo"], cwd=str(ROOT),
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((FIXTURE.parent / "assaygate.md").read_bytes(), result.stdout)

    def test_examples_match(self):
        self.assertEqual((ROOT / "examples/sample-token.json").read_bytes(), FIXTURE.read_bytes())

    def test_demo_asset_identity(self):
        self.assertEqual(fixture()["asset"], {"chain": "SYNTHETIC-CHAIN", "identifier": "SYNTHETIC-TOKEN"})
        self.assertIs(fixture()["synthetic"], True)

    def test_source_references(self):
        for source in fixture()["sources"]:
            self.assertTrue(source["id"].startswith("SYNTHETIC-"))
            self.assertTrue(all(line.startswith("SYNTHETIC-CHAIN SYNTHETIC-TOKEN ") for line in source["lines"]))

    def test_metadata_evidence_paths_exist(self):
        meta = json.loads((ROOT / "product.json").read_bytes())
        for entry in meta["evidence"]:
            self.assertTrue(entry["refs"])
            for ref in entry["refs"]:
                self.assertTrue((ROOT / ref).is_file(), ref)

    def test_runtime_claims_grounded(self):
        meta = json.loads((ROOT / "product.json").read_bytes())
        self.assertNotIn("status", meta)
        self.assertEqual(meta["slug"], "assaygate")
        self.assertEqual(meta["repo"], "QidarSarhan/assaygate")
        self.assertEqual(meta["facts"]["checks"]["value"], len(app.CHECKS))
        self.assertEqual(meta["facts"]["size"]["value"] * 1024, app.MAX_BYTES)
        self.assertFalse(meta["allow_implicit_invocation"])
        self.assertEqual(len(app.CHECKS), 7)

    def test_public_materials_avoid_prohibited_claims(self):
        paths = [ROOT / filename for filename in (
            "README.md", "README.ar.md", "GEMINI.md", "product.json", "plugin.json", "skills/assaygate/SKILL.md", "docs/demo/assaygate.md")]
        paths.extend((ROOT / "vendors").rglob("*.md"))
        prohibited = re.compile(r"\b(first|only|best|certified|compliant|guaranteed|scam|buy|sell|safe)\b|will go up", re.I)
        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(prohibited.search(text), path)

    def test_handoff_is_scoped(self):
        text = (ROOT / "skills/assaygate/references/limits.md").read_text(encoding="utf-8")
        self.assertIn("Native AssayGate ledger signing and verification are unsupported", text)
        self.assertIn("artifact digest", text)
