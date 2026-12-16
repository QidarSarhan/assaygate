import json
import unittest

from test_input import app, fixture, source


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.data = fixture()
        self.report = app.ledger(self.data)
        self.text = app.markdown(self.report)

    def test_order_independent(self):
        self.data["observations"].reverse()
        self.data["asset"] = dict(reversed(list(self.data["asset"].items())))
        self.assertEqual(json.dumps(app.ledger(self.data)), json.dumps(self.report))

    def test_repeatable_markdown(self):
        self.assertEqual(app.markdown(app.ledger(fixture())).encode("ascii"), self.text.encode("ascii"))

    def test_json_round_trip(self):
        self.assertEqual(json.loads(json.dumps(self.report)), self.report)

    def test_headers(self):
        for header in ("Rubric", "Red-Flag Ledger", "Honesty Ledger"):
            self.assertIn("## " + header, self.text)

    def test_source_span(self):
        self.assertIn("SYNTHETIC-SOURCE lines 1-1", self.text)

    def test_source_time(self):
        self.assertIn(source(self.data)["observed_at"], self.text)

    def test_markdown_synthetic_label(self):
        self.assertIn("**SYNTHETIC**", self.text)

    def test_json_synthetic_label(self):
        self.assertEqual(self.report["data_label"], "SYNTHETIC")
        self.assertIs(self.report["synthetic"], True)

    def test_user_supplied_label(self):
        self.data["synthetic"] = False
        self.assertEqual(app.ledger(self.data)["data_label"], "USER-SUPPLIED")

    def test_missing_reason(self):
        self.assertIn("UNPROVEN [MISSING_OBSERVATION]", self.text)

    def test_inert_excerpt(self):
        source(self.data)["lines"].append("<script>synthetic()</script>")
        self.data["asset"]["identifier"] = "SYNTHETIC_TOKEN_X"
        text = app.markdown(app.ledger(self.data))
        self.assertNotIn("<script>", text)
        self.assertIn(r"SYNTHETIC\_TOKEN\_X", text)

    def test_limits_in_both_formats(self):
        self.assertIn("not investment advice", self.report["limits"])
        self.assertIn(self.report["limits"], self.text)

    def test_no_asset_verdict(self):
        for prohibited in ("verdict", "buy", "sell", "safe", "scam", "guaranteed", "will go up"):
            self.assertNotIn(prohibited, self.text.lower())
        self.assertNotIn("score", self.report)

    def test_no_runtime_timestamp(self):
        self.assertEqual(self.report["as_of"], self.data["as_of"])
        self.assertNotIn("generated_at", self.report)
