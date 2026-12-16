import unittest

from test_input import app, encode, fixture, modified, observation, source


def row(report, check="mint_authority"):
    return next(item for item in report["rubric"] if item["check_id"] == check)


class LedgerTests(unittest.TestCase):
    def test_all_checks_in_order(self):
        self.assertEqual([item["check_id"] for item in app.ledger(fixture())["rubric"]], list(app.CHECKS))

    def test_counts_match_fixture(self):
        self.assertEqual(app.ledger(fixture())["honesty_ledger"],
                         {"sourced": 6, "unproven": 1, "reported_risk_signals": 5})

    def test_reference_contains_date_and_span(self):
        ref = row(app.ledger(fixture()))["references"][0]
        self.assertEqual((ref["source_id"], ref["start_line"], ref["end_line"], ref["observed_at"]),
                         ("SYNTHETIC-SOURCE", 1, 1, "2026-12-12T10:00:00Z"))

    def test_conflict_retains_both_pointers(self):
        data = fixture()
        source(data)["lines"].append("SYNTHETIC-CHAIN SYNTHETIC-TOKEN mint_authority=false")
        data["observations"].append(dict(observation(data), value=False, start_line=7, end_line=7))
        result = row(app.ledger(data))
        self.assertEqual(result["reason_codes"], ["CONFLICTING_OBSERVATIONS"])
        self.assertEqual([(ref["start_line"], ref["submitted_value"]) for ref in result["references"]],
                         [(1, True), (7, False)])
        self.assertIsNone(result["value"])

    def test_ambiguity_in_range(self):
        data = fixture()
        source(data)["lines"][1] = "SYNTHETIC-CHAIN SYNTHETIC-TOKEN mint_authority=false"
        observation(data)["end_line"] = 2
        self.assertEqual(row(app.ledger(data))["reason_codes"], ["AMBIGUOUS_EXCERPT"])

    def test_inclusive_range(self):
        data = fixture()
        observation(data)["end_line"] = 2
        self.assertEqual(row(app.ledger(data))["status"], "SOURCED")

    def test_exact_freshness_boundary(self):
        data = fixture()
        source(data)["observed_at"] = "2026-11-12T12:00:00Z"
        self.assertEqual(row(app.ledger(data))["status"], "SOURCED")

    def test_reversed_range_rejected(self):
        with self.assertRaisesRegex(app.InputError, "INVALID_RANGE"):
            app.decode(modified(lambda d: observation(d).update(start_line=3, end_line=2)))


GAPS = {
    "missing": (lambda d: d["observations"].pop(0), "MISSING_OBSERVATION"),
    "unknown_source": (lambda d: observation(d).update(source_id="SYNTHETIC-UNKNOWN"), "UNKNOWN_SOURCE"),
    "outside": (lambda d: observation(d).update(end_line=7), "RANGE_OUTSIDE_EXCERPT"),
    "citation_alone": (lambda d: source(d).update(lines=[], citation="https://example.invalid"), "RANGE_OUTSIDE_EXCERPT"),
    "wrong_value": (lambda d: observation(d).update(value=False), "VALUE_MISMATCH"),
    "wrong_asset": (lambda d: d["asset"].update(identifier="SYNTHETIC-SECOND"), "UNSUPPORTED_EXCERPT"),
    "stale": (lambda d: source(d).update(observed_at="2026-11-12T11:59:59Z"), "STALE_SOURCE"),
    "future": (lambda d: source(d).update(observed_at="2026-12-12T12:00:01Z"), "FUTURE_SOURCE"),
}


def gap_case(action, reason):
    def test(self):
        report = app.ledger(app.decode(modified(action)))
        self.assertEqual(row(report)["reason_codes"], [reason])
        self.assertEqual(row(report)["status"], "UNPROVEN")
        self.assertNotIn("mint_authority", [item["check_id"] for item in report["red_flag_ledger"]])
    return test


def risk_case(check, positive, negative):
    def test(self):
        for value, expected in ((positive, True), (negative, False)):
            with self.subTest(value=value):
                data = fixture()
                source(data)["lines"] = ["SYNTHETIC-CHAIN SYNTHETIC-TOKEN %s=%s" % (check, app.value_text(value))]
                data["observations"] = [dict(observation(data), check_id=check, value=value)]
                report = app.ledger(app.decode(encode(data)))
                self.assertEqual(row(report, check)["status"], "SOURCED")
                self.assertEqual(bool(report["red_flag_ledger"]), expected)
    return test


for name, (change, reason) in GAPS.items():
    setattr(LedgerTests, "test_gap_" + name, gap_case(change, reason))

for check, positive, negative in (
    ("paid_visibility", True, False),
    ("freeze_authority", True, False),
    ("holder_concentration", 4000, 3999),
    ("liquidity_restrictions", "restricted", "none_reported"),
    ("deployer_history", 1, 0),
    ("reported_flows", -1, 0),
):
    setattr(LedgerTests, "test_signal_" + check, risk_case(check, positive, negative))
