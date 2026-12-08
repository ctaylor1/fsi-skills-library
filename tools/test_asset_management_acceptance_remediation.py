"""Independent missing-value and pricing-kind regressions from acceptance findings."""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAV = "fund-nav-control-reviewer"
VALUATION = "fund-valuation-oversight-reviewer"


def invoke(name, script, value, *args):
    path = ROOT / "skills/asset-management" / name / "scripts" / script
    return subprocess.run(
        [sys.executable, "-B", str(path), *args], input=json.dumps(value), text=True, capture_output=True, check=False
    )


def calculate(name, value):
    result = invoke(name, "calculate_or_transform.py", value)
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


def fixture(name, file):
    return json.loads((ROOT / "skills/asset-management" / name / "evals/files" / file).read_text())


def cash_pair():
    def line(source, value):
        return {
            "line_id": source,
            "component": "cash",
            "key": "CASH",
            "source": source,
            "value": value,
            "currency": "USD",
            "unit": "currency_units",
            "as_of": "2026-06-30",
            "source_ref": source + "-record",
        }

    return {
        "fund": "F",
        "as_of": "2026-06-30",
        "base_currency": "USD",
        "config_version": "test-1",
        "expected_components": ["cash"],
        "lines": [line("book", "17"), line("custodian", "17")],
    }


class AcceptanceRemediationTests(unittest.TestCase):
    def assert_unknown_pair(self, doc, missing):
        result = calculate(NAV, doc)
        control = result["tie_out"]["control_totals"][0]
        self.assertIsNone(control[missing + "_total"])
        for field in ("difference", "breaks_impact_sum", "within_tolerance_difference", "residual"):
            self.assertIsNone(control[field])
        self.assertFalse(control["ties_out"])
        self.assertFalse(result["tie_out"]["ties_out"])
        self.assertFalse(result["tie_out"]["all_control_totals_tie"])
        self.assertEqual(result["tie_out"]["status"], "needs_data")
        self.assertIsNone(result["tie_out"]["residual"])
        self.assertEqual(result["tie_out"]["out_of_tolerance_count"], 0)
        self.assertEqual(result["tie_out"]["captured_break_count"], 1)
        self.assertEqual(result["tie_out"]["components_reconciled"], [])
        self.assertIsNone(result["breaks"][0]["impact"])
        self.assertIsNone(result["breaks"][0]["material"])
        return result

    def test_missing_verifier_is_not_zero_or_a_tie(self):
        doc = cash_pair()
        doc["lines"] = doc["lines"][:1]
        result = self.assert_unknown_pair(doc, "verifier")
        self.assertEqual(result["tie_out"]["control_totals"][0]["book_total"], "17")

    def test_missing_book_is_not_zero_or_a_tie(self):
        doc = cash_pair()
        doc["lines"] = doc["lines"][1:]
        result = self.assert_unknown_pair(doc, "book")
        self.assertEqual(result["tie_out"]["control_totals"][0]["verifier_total"], "17")

    def test_real_zero_remains_known_and_compared(self):
        doc = cash_pair()
        doc["lines"][1]["value"] = "0"
        result = calculate(NAV, doc)
        control = result["tie_out"]["control_totals"][0]
        self.assertEqual(control["verifier_total"], "0")
        self.assertEqual(control["difference"], "17")
        self.assertEqual(result["tie_out"]["out_of_tolerance_count"], 1)
        self.assertTrue(control["ties_out"])

    def test_stale_counterpart_does_not_supply_zero(self):
        doc = cash_pair()
        doc["lines"][1]["as_of"] = "2026-06-29"
        result = self.assert_unknown_pair(doc, "verifier")
        self.assertEqual(len(result["not_evaluable"]), 2)

    def test_missing_price_retains_valuation_route_without_amount(self):
        doc = cash_pair()
        doc["expected_components"] = ["price"]
        doc["lines"] = doc["lines"][:1]
        doc["lines"][0].update(component="price", unit="USD_per_share")
        result = self.assert_unknown_pair(doc, "verifier")
        self.assertEqual(result["breaks"][0]["proposed_resolution"]["route_to"], VALUATION)

    def test_retained_golden_has_seven_numeric_and_two_unknown_breaks(self):
        result = calculate(NAV, fixture(NAV, "tie_out_example.json"))
        self.assertEqual(result["tie_out"]["out_of_tolerance_count"], 7)
        self.assertEqual(result["tie_out"]["captured_break_count"], 9)
        self.assertEqual(sum(b["impact"] is None for b in result["breaks"]), 2)
        self.assertEqual(sum(b["material"] is None for b in result["breaks"]), 2)
        for control in result["tie_out"]["control_totals"]:
            if control["key"] in {"CASH-GBP", "CASH-JPY"}:
                self.assertIsNone(control["verifier_total"])
                self.assertFalse(control["ties_out"])

    def test_estimates_are_not_labeled_observed_prices(self):
        result = calculate(VALUATION, fixture(VALUATION, "prices_example.json"))
        row = next(r for r in result["exceptions"] if r["instrument_id"] == "BOND-DISPUTED")
        self.assertEqual(row["evidence_bundle"]["amounts"]["observed_prices"], [])
        self.assertEqual(row["evidence_bundle"]["amounts"]["estimated_prices"], [98.5, 95.0])
        self.assertTrue(all(p["price_type"] == "estimate" for p in row["candidate_prices"]))

    def test_mixed_evidence_preserves_kind_and_independent_dispersion(self):
        doc = fixture(VALUATION, "prices_example.json")
        row = copy.deepcopy(next(r for r in doc["instruments"] if r["instrument_id"] == "BOND-DISPUTED"))
        row["open_challenge"] = True
        for price, kind, value in zip(row["candidate_prices"], ["observation", "estimate"], [100, 105], strict=True):
            price.update(evidence_kind=kind, price=value, method="supplied-model", method_approved=True)
        doc["instruments"] = [row]
        output = calculate(VALUATION, doc)["exceptions"][0]
        self.assertEqual(output["metrics"]["max_source_dispersion_pct"], 5.0)
        self.assertEqual(output["evidence_bundle"]["amounts"]["observed_prices"], [100])
        self.assertEqual(output["evidence_bundle"]["amounts"]["estimated_prices"], [105])

    def test_reconstruction_rejects_reintroduced_zero_and_mislabel(self):
        nav = cash_pair()
        nav["lines"] = nav["lines"][:1]
        for name, source in [(NAV, nav), (VALUATION, fixture(VALUATION, "prices_example.json"))]:
            output = calculate(name, source)
            if name == NAV:
                output["tie_out"]["control_totals"][0]["verifier_total"] = "0"
            else:
                row = next(r for r in output["exceptions"] if r["instrument_id"] == "BOND-DISPUTED")
                row["evidence_bundle"]["amounts"]["observed_prices"] = [98.5, 95.0]
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "original.json"
                path.write_text(json.dumps(source))
                self.assertNotEqual(invoke(name, "validate_output.py", output, "--input", str(path)).returncode, 0)


class FactSheetEvidenceTests(unittest.TestCase):
    name = "fund-fact-sheet-builder"

    def source(self):
        return fixture(self.name, "factsheet_intake_example.json")

    def test_stale_fact_keeps_citation_but_not_asserted_value(self):
        source = self.source()
        fact = next(f for f in source["facts"] if f["fact_id"] == "RK-2")
        output = calculate(self.name, source)
        gap = next(g for g in output["open_items"] if g.get("fact_id") == "RK-2")
        self.assertEqual(gap["type"], "stale-data")
        self.assertEqual(gap["citation"], fact["source_ref"])
        self.assertNotIn("value", gap)
        self.assertNotIn("value_numeric", gap)
        self.assertIn(fact["source_ref"], output["sections"]["sources"])
        self.assertNotIn("RK-2", [x["fact_id"] for x in output["sections"]["risk"]])

    def test_unresolved_identity_keeps_source_and_counts_actual_gaps(self):
        source = self.source()
        fact = next(f for f in source["facts"] if f["fact_id"] == "FE-2")
        output = calculate(self.name, source)
        gap = next(g for g in output["open_items"] if g.get("fact_id") == "FE-2")
        self.assertEqual(gap["citation"], fact["source_ref"])
        self.assertEqual(gap["type"], "identity-unresolved")
        self.assertIn(fact["source_ref"], output["sections"]["sources"])
        counts = output["sections"]["fund_summary"]["counts"]
        self.assertEqual(counts["stale"], 1)
        self.assertEqual(counts["unresolved"], 1)
        self.assertNotIn("FE-2", [x["fact_id"] for x in output["sections"]["fees"]])

    def test_restricted_stale_fact_does_not_leak_new_citation_or_identifier(self):
        source = self.source()
        fact = next(f for f in source["facts"] if f["fact_id"] == "RK-2")
        fact.update(mnpi=True, fact_id="PRIVATE-ID-991", label="PRIVATE-LABEL-992", source_ref="PRIVATE-SOURCE-993")
        output = calculate(self.name, source)
        rendered = json.dumps(output)
        for value in ("PRIVATE-ID-991", "PRIVATE-LABEL-992", "PRIVATE-SOURCE-993"):
            self.assertNotIn(value, rendered)
        self.assertEqual(output["sections"]["fund_summary"]["counts"]["stale"], 0)

    def test_deleted_gap_citation_is_rejected_by_detached_reconstruction(self):
        source = self.source()
        output = calculate(self.name, source)
        next(g for g in output["open_items"] if g.get("fact_id") == "RK-2").pop("citation")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "original.json"
            path.write_text(json.dumps(source))
            self.assertNotEqual(invoke(self.name, "validate_output.py", output, "--input", str(path)).returncode, 0)


class CompositePeriodEvidenceTests(unittest.TestCase):
    name = "performance-composite-reviewer"

    def source(self):
        source = fixture(self.name, "membership_input.json")
        source["portfolios"] = [next(p for p in source["portfolios"] if p["portfolio_id"] == "P-1003")]
        return source

    def test_midmonth_explanation_uses_previous_complete_month(self):
        output = calculate(self.name, self.source())
        reason = next(e["reason"] for e in output["exceptions"] if e["exception_type"] == "stale_inclusion")
        self.assertIn("last possible complete month (2026-02)", reason)

    def test_calendar_boundaries_and_leap_years_are_explicit(self):
        cases = [
            ("2026-01-01", "2025-12"),
            ("2026-03-31", "2026-03"),
            ("2024-02-29", "2024-02"),
            ("2024-02-28", "2024-01"),
            ("2025-02-28", "2025-02"),
        ]
        for termination, expected in cases:
            with self.subTest(termination=termination):
                source = self.source()
                source["portfolios"][0].update(under_mgmt_date="2020-01-01", termination_date=termination)
                output = calculate(self.name, source)
                reason = next(e["reason"] for e in output["exceptions"] if e["exception_type"] == "stale_inclusion")
                self.assertIn("last possible complete month (" + expected + ")", reason)

    def test_current_month_end_is_included_but_midmonth_is_excluded(self):
        source = self.source()
        source["portfolios"][0]["termination_date"] = "2026-06-30"
        included = calculate(self.name, source)
        self.assertEqual(included["exceptions"], [])
        self.assertEqual(included["informational"][0]["state"], "membership_matches_supplied_policy")
        source["portfolios"][0]["termination_date"] = "2026-06-15"
        excluded = calculate(self.name, source)
        finding = next(e for e in excluded["exceptions"] if e["exception_type"] == "stale_inclusion")
        self.assertEqual(finding["expected_membership"], "excluded")
        self.assertIn("last possible complete month (2026-05)", finding["reason"])


if __name__ == "__main__":
    unittest.main()
