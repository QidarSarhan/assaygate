import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_input import FIXTURE, ROOT, SCRIPT, encode, fixture, source


def cli(*args, cwd=ROOT):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], cwd=str(cwd),
                          capture_output=True, timeout=30)


SAMPLE = "examples/sample-token.json"


class CliTests(unittest.TestCase):
    def test_demo_default(self):
        result = cli("demo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith(b"# Assay Report"))

    def test_render_explicit_markdown(self):
        self.assertEqual(cli("render", SAMPLE, "--format", "markdown").stdout, cli("demo").stdout)

    def test_demo_json(self):
        result = cli("demo", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["data_label"], "SYNTHETIC")

    def test_render_json(self):
        result = cli("render", SAMPLE, "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(json.loads(result.stdout)["rubric"]), 7)

    def test_validate_default(self):
        result = cli("validate", SAMPLE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["schema_version"], 1)
        self.assertEqual(result.stderr, b"")

    def test_validate_gate_with_gaps(self):
        result = cli("validate", SAMPLE, "--fail-on-unproven")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "UNPROVEN")

    def test_gate_with_flags_only(self):
        data = fixture()
        source(data)["lines"].append("SYNTHETIC-CHAIN SYNTHETIC-TOKEN reported_flows=-4")
        data["observations"].append(dict(data["observations"][0], check_id="reported_flows",
                                         value=-4, start_line=7, end_line=7))
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "fixture.json").write_bytes(encode(data))
            result = cli("validate", "fixture.json", "--fail-on-unproven", cwd=temp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreater(json.loads(result.stdout)["honesty_ledger"]["reported_risk_signals"], 0)

    def test_missing_input(self):
        result = cli("render")
        self.assertEqual((result.returncode, result.stdout), (2, b""))

    def test_unknown_command_no_echo(self):
        result = cli("SYNTHETIC-BAD-ARG")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn(b"SYNTHETIC-BAD-ARG", result.stderr)

    def test_missing_file(self):
        result = cli("render", "SYNTHETIC-missing.json")
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertNotIn(b"SYNTHETIC-missing.json", result.stderr)

    def test_no_partial_output_on_invalid_input(self):
        secret = b"0x" + b"a5" * 32
        data = fixture()
        source(data)["lines"].append(secret.decode("ascii"))
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "secret.json").write_bytes(encode(data))
            result = cli("render", "secret.json", cwd=temp)
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertIsNone(re.search(re.escape(secret), result.stderr))
        self.assertIn(b"SECRET_INPUT", result.stderr)
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "fixture.json").write_bytes(b'{"SYNTHETIC-RAW": false}')
            result = cli("render", "fixture.json", cwd=temp)
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertNotIn(b"SYNTHETIC-RAW", result.stderr)

    def test_demo_independent_of_cwd(self):
        with tempfile.TemporaryDirectory() as temp:
            result = cli("demo", cwd=temp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (FIXTURE.parent / "assaygate.md").read_bytes())
