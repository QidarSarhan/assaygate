import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/assaygate/scripts/assaygate.py"
FIXTURE = ROOT / "docs/demo/evidence.json"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


app = load_module("assaygate_runtime", SCRIPT)


def fixture():
    return json.loads(FIXTURE.read_bytes())


def encode(data):
    return json.dumps(data).encode("ascii")


def modified(action):
    data = fixture()
    action(data)
    return encode(data)


def source(data):
    return data["sources"][0]


def observation(data):
    return data["observations"][0]


class InputTests(unittest.TestCase):
    def test_fixture(self):
        self.assertEqual(app.decode(FIXTURE.read_bytes()), fixture())

    def test_passive_https(self):
        data = modified(lambda d: source(d).update(citation="https://example.invalid/example"))
        self.assertTrue(app.decode(data)["synthetic"])


CASES = {
    "empty": (b"", "INPUT_SIZE"),
    "oversized": (b" " * (app.MAX_BYTES + 1), "INPUT_SIZE"),
    "utf8": (b"\xff", "INVALID_JSON"),
    "malformed": (b"{", "INVALID_JSON"),
    "duplicate_key": (b'{"a": {"x": 1, "x": 2}}', "DUPLICATE_KEY"),
    "duplicate_id": (modified(lambda d: d["sources"].append(copy.deepcopy(source(d)))), "DUPLICATE_SOURCE"),
    "version": (modified(lambda d: d.update(schema_version=2)), "SCHEMA_VERSION"),
    "boolean_version": (modified(lambda d: d.update(schema_version=True)), "SCHEMA_VERSION"),
    "extra_field": (modified(lambda d: observation(d).update(extra=1)), "INVALID_FIELDS"),
    "missing_field": (modified(lambda d: d.pop("asset")), "INVALID_FIELDS"),
    "bad_calendar": (modified(lambda d: d.update(as_of="2026-02-30T12:00:00Z")), "INVALID_TIMESTAMP"),
    "bad_zone": (modified(lambda d: source(d).update(observed_at="2026-12-12T12:00:00+00:00")), "INVALID_TIMESTAMP"),
    "bad_synthetic": (modified(lambda d: d.update(synthetic=1)), "INVALID_SYNTHETIC"),
    "bad_boolean": (modified(lambda d: observation(d).update(value=1)), "INVALID_VALUE"),
    "numeric_bounds": (modified(lambda d: d["observations"][2].update(value=10001)), "INVALID_VALUE"),
    "nonfinite": (b'{"a": NaN}', "INVALID_NUMBER"),
    "depth": (b"[" * 12 + b"0" + b"]" * 12, "NESTING_LIMIT"),
    "duplicate_observation": (modified(lambda d: d["observations"].append(observation(d))), "DUPLICATE_OBSERVATION"),
}


def reject(raw, code):
    def test(self):
        with self.assertRaisesRegex(app.InputError, "^" + code + "$"):
            app.decode(raw)
    return test


for name, (raw, reason) in CASES.items():
    setattr(InputTests, "test_" + name, reject(raw, reason))
