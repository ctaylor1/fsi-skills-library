#!/usr/bin/env python3
"""P9 rounded arithmetic and detached-review regressions; all sources are synthetic."""
import copy
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP, localcontext
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("wealth_p9_evidence_gate", ROOT / "shared/wealth-quality/evidence_gate.py")
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


def fixture(values, expected, operation="rounded-ratio", places=2, rounding="ROUND_HALF_UP"):
    """Build an explicitly synthetic supplied-value packet and independent review."""
    candidate = {"observations": values, "result": expected}
    packet = {"schema_version": gate.PACKET, "packet_id": "synthetic-rounded-9", "sources": [
        {"source_id": f"S{i}", "reference": f"Synthetic observation {i}",
         "content": f"Supplied observation value: {value}.", "data": {"value": value}}
        for i, value in enumerate(values)
    ]}
    inventory = gate.make_inventory(candidate, packet, "synthetic-producer-9")
    common = {"verdict": "supported", "subject_check": "matched", "field_check": "matched",
              "evidence": [], "rationale": "Synthetic exact value and calculation review; no professional approval."}
    review = {"schema_version": gate.REVIEW,
              **{k: inventory[k] for k in ("candidate_sha256", "source_packet_sha256", "inventory_sha256")},
              "reviewer": {"reviewer_id": "synthetic-peer-9", "kind": "model", "independent_from_producer": True},
              "reviewed_at": "2026-11-07T12:00:00Z", "review_reference": "synthetic-p9-arithmetic-regression",
              "decisions": [dict(common, claim_id=f"/observations/{i}", classification="supported",
                                  value_binding={"source_id": f"S{i}", "pointer": "/data/value"})
                            for i in range(len(values))]}
    spec = {"operation": operation, "operands": [f"/observations/{i}" for i in range(len(values))],
            "unit": "USD", "places": places, "rounding": rounding}
    review["decisions"].append(dict(common, claim_id="/result", classification="derived", derivation=spec))
    return candidate, packet, inventory, review


def derived(review):
    return next(row for row in review["decisions"] if row["claim_id"] == "/result")


def rebind(candidate, packet, inventory, review):
    inventory.clear()
    inventory.update(gate.make_inventory(candidate, packet, "synthetic-producer-9"))
    review.update({k: inventory[k] for k in ("candidate_sha256", "source_packet_sha256", "inventory_sha256")})


class P9RoundedEvidenceTests(unittest.TestCase):
    def assert_reviewed(self, case):
        out = gate.check(*case)
        self.assertEqual("reviewed-for-draft", out["status"], out["claim_reviews"])
        self.assertEqual([], gate.validate_receipt(out, *case))
        self.assertFalse(out["professional_approval"])
        self.assertFalse(out["identity_authenticated"])
        return out

    def assert_blocked(self, case):
        out = gate.check(*case)
        self.assertEqual("blocked", out["status"])
        self.assertIn("/result", out["withheld_claim_ids"])
        self.assertIsNone(out["projected_input"])
        return out

    def test_funding_ratio_explicit_ceiling(self):
        # 58459.53125 / 48 = 1217.90690104166...; cents rounded upward.
        self.assert_reviewed(fixture(["58459.53125", 48], "1217.91", rounding="ROUND_CEILING"))

    def test_nonterminating_ratio_rounds_once(self):
        self.assert_reviewed(fixture([1, 3], "0.33333333", places=8))
        self.assert_reviewed(fixture([1, 3], "0.33333334", places=8, rounding="ROUND_CEILING"))

    def test_ratio_half_up_ties_away_from_zero(self):
        for values, expected in [([5, 2], 3), ([-5, 2], -3), ([5, -2], -3), ([-5, -2], 3)]:
            with self.subTest(values=values):
                self.assert_reviewed(fixture(values, expected, places=0))

    def test_negative_ratio_ceiling_is_toward_positive_infinity(self):
        for values, expected, places in [([-5, 2], -2, 0), ([5, -2], -2, 0), ([-1, 3], "-0.33", 2), ([-4, 2], -2, 2)]:
            with self.subTest(values=values):
                self.assert_reviewed(fixture(values, expected, places=places, rounding="ROUND_CEILING"))

    def test_ratio_ceil_and_half_up_are_not_interchangeable(self):
        self.assert_reviewed(fixture(["1.231", 1], "1.23"))
        self.assert_reviewed(fixture(["1.231", 1], "1.24", rounding="ROUND_CEILING"))
        self.assert_blocked(fixture(["1.231", 1], "1.23", rounding="ROUND_CEILING"))

    def test_population_senior_known_value(self):
        self.assert_reviewed(fixture([800, 1000, 1200], "163.29931619",
                                    operation="rounded-population-standard-deviation", places=8))

    def test_population_nonterminating_variance_is_not_intermediately_rounded(self):
        self.assert_reviewed(fixture([0, 1, 2], "0.81649658", operation="rounded-population-standard-deviation", places=8))
        self.assert_reviewed(fixture([0, 1, 2], "0.81649659", operation="rounded-population-standard-deviation",
                                    places=8, rounding="ROUND_CEILING"))

    def test_population_exact_root_and_exact_halfway_tie(self):
        for values, expected, places in [([0, 4], 2, 0), ([0, 5], 3, 0), (["0", "2.49"], "1.25", 2)]:
            with self.subTest(values=values):
                self.assert_reviewed(fixture(values, expected, operation="rounded-population-standard-deviation", places=places))

    def test_population_ceiling_does_not_increment_exact_root(self):
        self.assert_reviewed(fixture([0, 4], 2, operation="rounded-population-standard-deviation", places=0,
                                    rounding="ROUND_CEILING"))

    def test_population_one_observation_and_all_equal(self):
        for values in ([7], [7, 7, 7], ["1e30"] * 3):
            with self.subTest(values=values):
                self.assert_reviewed(fixture(values, "0.00", operation="rounded-population-standard-deviation"))

    def test_population_is_not_sample_standard_deviation(self):
        self.assert_blocked(fixture([800, 1000, 1200], 200, operation="rounded-population-standard-deviation"))

    def test_population_against_high_precision_decimal_reference(self):
        # Independent decimal square root at ample precision, with a varied grid.
        for values in (["-9.5", "2.1", "3.7", "25"], ["0.00001", "0.00007"],
                       ["1500000000.01", "1500000000.02", "1500000000.04"],
                       [str(i * i - 17) for i in range(1, 20)]):
            for mode in ("ROUND_HALF_UP", "ROUND_CEILING"):
                with self.subTest(values=values, mode=mode), localcontext() as ctx:
                    ctx.prec = 150
                    nums = list(map(Decimal, values)); mean = sum(nums) / len(nums)
                    sd = (sum((n - mean) ** 2 for n in nums) / len(nums)).sqrt()
                    expected = format(sd.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP if mode == "ROUND_HALF_UP" else ROUND_CEILING), "f")
                    self.assert_reviewed(fixture(values, expected, operation="rounded-population-standard-deviation", places=8, rounding=mode))

    def test_population_maximum_magnitude_and_tiny_values(self):
        self.assert_reviewed(fixture(["-1e30", "1e30"], "1e30", operation="rounded-population-standard-deviation"))
        self.assert_reviewed(fixture(["-1e-30", "1e-30"], "0.00000000", operation="rounded-population-standard-deviation", places=8))
        self.assert_reviewed(fixture(["-1e-30", "1e-30"], "0.00000001", operation="rounded-population-standard-deviation", places=8, rounding="ROUND_CEILING"))

    def test_population_hundred_observation_cap(self):
        self.assert_reviewed(fixture([1] * 100, 0, operation="rounded-population-standard-deviation"))
        self.assert_blocked(fixture([1] * 101, 0, operation="rounded-population-standard-deviation"))

    def test_population_repeated_value_allowed_repeated_pointer_rejected(self):
        case = fixture([4, 4], 0, operation="rounded-population-standard-deviation")
        self.assert_reviewed(case)
        derived(case[3])["derivation"]["operands"] = ["/observations/0", "/observations/0"]
        self.assert_blocked(case)

    def test_exact_ratio_still_rejects_nonterminating_and_accepts_finite(self):
        for values, expected, supported in [([1, 3], "0.33333333", False), ([1, 8], "0.125", True)]:
            case = fixture(values, expected)
            derived(case[3])["derivation"] = {"operation": "ratio", "operands": ["/observations/0", "/observations/1"], "unit": "USD"}
            (self.assert_reviewed if supported else self.assert_blocked)(case)

    def test_no_implicit_rounding_or_tolerance(self):
        self.assert_blocked(fixture([1, 3], "0.3333333301", places=8))
        self.assert_blocked(fixture([800, 1000, 1200], "163.29931618554522", operation="rounded-population-standard-deviation", places=8))
        case = fixture([1, 3], "0.33"); derived(case[3])["derivation"]["tolerance"] = "0.01"
        self.assert_blocked(case)

    def test_rounding_options_must_be_explicit_and_typed(self):
        for key, value in [("places", None), ("places", False), ("places", "2"), ("places", -1), ("places", 9),
                           ("rounding", None), ("rounding", True), ("rounding", []), ("rounding", "ROUND_FLOOR")]:
            with self.subTest(key=key, value=value):
                case = fixture([1, 3], "0.33"); derived(case[3])["derivation"][key] = value
                self.assert_blocked(case)
        for key in ("places", "rounding"):
            case = fixture([1, 3], "0.33"); derived(case[3])["derivation"].pop(key)
            self.assert_blocked(case)

    def test_missing_units_block_and_units_are_not_inferred(self):
        for unit in (None, False, "", [], 2):
            case = fixture([1, 3], "0.33"); derived(case[3])["derivation"]["unit"] = unit
            self.assert_blocked(case)

    def test_zero_denominator_wrong_arity_and_expression_rejected(self):
        for values in ([1, 0], [1], [1, 2, 3]):
            self.assert_blocked(fixture(values, 0))
        case = fixture([1, 3], "0.33"); derived(case[3])["derivation"]["expression"] = "x / y"
        self.assert_blocked(case)

    def test_empty_population_is_rejected(self):
        case = fixture([1], 0, operation="rounded-population-standard-deviation")
        derived(case[3])["derivation"]["operands"] = []
        self.assert_blocked(case)

    def test_boolean_operands_and_result_do_not_become_integers(self):
        self.assert_blocked(fixture([False, 3], 0))
        self.assert_blocked(fixture([0, 3], False))
        self.assert_blocked(fixture([True, 3], 1, operation="rounded-population-standard-deviation"))

    def test_nonfinite_extreme_coefficient_and_exponent_bounds(self):
        for value in ("NaN", "Infinity", "-Infinity", "1e31", "1e-31", "0." + "1" * 61):
            with self.subTest(value=value):
                self.assert_blocked(fixture([value, 3], 0))
        self.assert_blocked(fixture(["1e30", "0.1"], "1e30"))

    def test_unknown_unsupported_missing_and_cyclic_operands_propagate(self):
        case = fixture([None, 3], 0); case[3]["decisions"][0].update(classification="unknown");case[3]["decisions"][0].pop("value_binding")
        self.assert_blocked(case)
        case = fixture([1, 3], "0.33");case[3]["decisions"][0]["verdict"] = "unsupported"
        self.assert_blocked(case)
        for pointer in ("/missing", "/result"):
            case = fixture([1, 3], "0.33");derived(case[3])["derivation"]["operands"][0] = pointer
            self.assert_blocked(case)

    def test_formula_discloses_both_rounding_parameters(self):
        case = fixture([1, 3], "0.34", rounding="ROUND_CEILING")
        self.assertEqual("rounded-ratio(1, 3, places=2, rounding=ROUND_CEILING) = 0.34 USD",
                         gate.render_formula(case[0], derived(case[3])["derivation"], "0.34"))

    def test_transitive_sources_and_rounded_threshold_are_explicit(self):
        c, p, i, r = fixture([800, 1000, 1200], "163.29931619", operation="rounded-population-standard-deviation", places=8)
        c.update(multiplier=3, baseline_mean=1000, scaled_deviation="489.89794857", threshold="1489.89794857")
        p["sources"].append({"source_id": "POLICY", "reference": "Synthetic threshold convention", "content": "Use multiplier 3 and supplied mean 1000 for this synthetic composite.", "data": {"multiplier": 3, "mean": 1000}})
        common = {"verdict": "supported", "subject_check": "matched", "field_check": "matched", "evidence": [],
                  "rationale": "Synthetic threshold explicitly uses the rounded population deviation, not its unrounded value."}
        r["decisions"].extend([
            dict(common, claim_id="/multiplier", classification="supported", value_binding={"source_id": "POLICY", "pointer": "/data/multiplier"}),
            dict(common, claim_id="/baseline_mean", classification="supported", value_binding={"source_id": "POLICY", "pointer": "/data/mean"}),
            dict(common, claim_id="/scaled_deviation", classification="derived", derivation={"operation": "product", "operands": ["/result", "/multiplier"], "unit": "USD"}),
            dict(common, claim_id="/threshold", classification="derived", derivation={"operation": "sum", "operands": ["/baseline_mean", "/scaled_deviation"], "unit": "USD"}),
        ])
        rebind(c, p, i, r); out = self.assert_reviewed((c, p, i, r))
        self.assertEqual(["POLICY", "S0", "S1", "S2"], next(x for x in out["claim_reviews"] if x["claim_id"] == "/threshold")["source_ids"])
        c["threshold"] = "1489.8979485566356";rebind(c, p, i, r)
        self.assertEqual("blocked", gate.check(c, p, i, r)["status"])

    def test_receipt_mode_substitution_and_candidate_tampering_rejected(self):
        case = fixture([4, 2], 2);out = self.assert_reviewed(case)
        changed = copy.deepcopy(out)
        next(x for x in changed["claim_reviews"] if x["claim_id"] == "/result")["derivation"]["rounding"] = "ROUND_CEILING"
        self.assertTrue(gate.validate_receipt(changed, *case))
        case[0]["result"] = "2.01";self.assert_blocked(case)

    def test_new_rounding_mode_cannot_change_legacy_operations(self):
        for operation in ("sum", "ratio", "round", "basis-points-amount"):
            case = fixture([1, 3], 0);derived(case[3])["derivation"]["operation"] = operation
            self.assert_blocked(case)

    def exact_case(self, values, result, operation):
        case = fixture(values, result)
        spec = derived(case[3])["derivation"]
        spec.update(operation=operation);spec.pop("places");spec.pop("rounding")
        if operation == "whole-months-between":
            spec["unit"] = "months"
        return case

    def test_percentage_amount_distinct_from_basis_points(self):
        self.assert_reviewed(self.exact_case([975, 18], "175.50", "percentage-amount"))
        self.assert_reviewed(self.exact_case([975, 18], "1.755", "basis-points-amount"))
        self.assert_blocked(self.exact_case([975, 18], "1.755", "percentage-amount"))

    def test_percentage_amount_negative_zero_and_fractional_rates(self):
        for values, result in [([-1250, "31"], "-387.5"), ([0, 18], 0), ([100, "2.125"], "2.125")]:
            self.assert_reviewed(self.exact_case(values, result, "percentage-amount"))

    def test_percentage_requires_two_reviewed_operands(self):
        for values in ([100], [100, 18, 100], [100, None], [100, False]):
            self.assert_blocked(self.exact_case(values, 0, "percentage-amount"))
        case = self.exact_case([100, 18], 18, "percentage-amount")
        derived(case[3])["derivation"]["operands"][1] = "/not-supplied"
        self.assert_blocked(case)

    def test_percentage_keeps_precision_guards_and_no_implicit_rounding(self):
        self.assert_blocked(self.exact_case(["1e30", "1e30"], "1e30", "percentage-amount"))
        self.assert_blocked(self.exact_case(["1.123456789012345678901234567890", "1.123456789012345678901234567890"], 0, "percentage-amount"))
        self.assert_blocked(self.exact_case(["99.99", "18.125"], "18.12", "percentage-amount"))
        self.assert_reviewed(self.exact_case(["99.99", "18.125"], "18.1231875", "percentage-amount"))

    def test_percentage_source_closure_and_fixed_divisor(self):
        case = self.exact_case([975, 18], "175.50", "percentage-amount")
        out = self.assert_reviewed(case)
        self.assertEqual(["S0", "S1"], next(x for x in out["claim_reviews"] if x["claim_id"] == "/result")["source_ids"])
        derived(case[3])["derivation"]["divisor"] = 10000
        self.assert_blocked(case)

    def test_mean_uses_actual_observation_count(self):
        self.assert_reviewed(self.exact_case([800, 1000, 1200], 1000, "mean"))
        self.assert_reviewed(self.exact_case([800, 1000, 1200, 1600], 1150, "mean"))
        self.assert_blocked(self.exact_case([800, 1000, 1200, 1600], "1533.33", "mean"))

    def test_mean_is_exact_and_does_not_implicitly_round(self):
        self.assert_reviewed(self.exact_case(["0.01", "0.02"], "0.015", "mean"))
        self.assert_blocked(self.exact_case([1, 2, 2], "1.66666667", "mean"))

    def test_exact_minimum_maximum_protection_caps(self):
        for values, result, operation in [([4000, 3000], 3000, "minimum"), ([28, 24], 24, "minimum"),
                                          ([11500, 7500], 7500, "minimum"), ([180000, 165000], 165000, "minimum"),
                                          ([-800, 0], 0, "maximum"), ([-8, -2], -2, "maximum")]:
            with self.subTest(values=values):
                self.assert_reviewed(self.exact_case(values, result, operation))

    def test_minimum_maximum_inherit_unselected_sources(self):
        for operation, result in [("minimum", 3), ("maximum", 9)]:
            case = self.exact_case([3, 9, 6], result, operation);out = self.assert_reviewed(case)
            row = next(x for x in out["claim_reviews"] if x["claim_id"] == "/result")
            self.assertEqual(["S0", "S1", "S2"], row["source_ids"])
            case[3]["decisions"][2]["verdict"] = "unsupported"
            self.assert_blocked(case)

    def test_aggregates_require_distinct_pointers_but_allow_equal_values(self):
        for operation in ("mean", "minimum", "maximum"):
            case = self.exact_case([4, 4], 4, operation);self.assert_reviewed(case)
            derived(case[3])["derivation"]["operands"] = ["/observations/0", "/observations/0"]
            self.assert_blocked(case)

    def test_aggregates_hundred_operand_cap_and_empty_rejection(self):
        for operation in ("mean", "minimum", "maximum"):
            self.assert_reviewed(self.exact_case([4] * 100, 4, operation))
            self.assert_blocked(self.exact_case([4] * 101, 4, operation))
            case = self.exact_case([4], 4, operation);derived(case[3])["derivation"]["operands"] = []
            self.assert_blocked(case)

    def test_aggregates_reject_boolean_nonfinite_and_unknown(self):
        for operation in ("mean", "minimum", "maximum"):
            for value in (False, "NaN", None):
                self.assert_blocked(self.exact_case([value, 4], 0, operation))

    def test_aggregate_has_no_implicit_zero_floor_or_external_constant(self):
        self.assert_reviewed(self.exact_case([-5, -2], -2, "maximum"))
        self.assert_blocked(self.exact_case([-5, -2], 0, "maximum"))
        case = self.exact_case([28, 24], 24, "minimum");derived(case[3])["derivation"]["constant"] = 0
        self.assert_blocked(case)

    def test_whole_months_source_dates_for_two_and_three_year_goals(self):
        for end, months in [("2028-11-05", 24), ("2029-11-05", 36)]:
            self.assert_reviewed(self.exact_case(["2026-11-05", end], months, "whole-months-between"))

    def test_whole_months_zero_cross_year_and_century_bound(self):
        for values, expected in [(["2026-11-05", "2026-11-05"], 0), (["2026-12-31", "2027-01-31"], 1),
                                  (["0001-01-01", "0101-01-01"], 1200), (["2024-02-29", "2028-02-29"], 48)]:
            self.assert_reviewed(self.exact_case(values, expected, "whole-months-between"))

    def test_whole_months_rejects_invalid_dates_types_and_timezone(self):
        for value in (None, False, 20261105, "20261105", "2026-1-05", "2026-11-05T00:00:00Z",
                      "2026-02-29", "0000-01-01", "10000-01-01", "2026-13-05", "2026-11-31"):
            self.assert_blocked(self.exact_case([value, "2027-11-05"], 12, "whole-months-between"))

    def test_whole_months_rejects_stub_backward_and_over_limit(self):
        for values in (["2026-11-05", "2027-11-04"], ["2026-01-31", "2026-02-28"],
                       ["2027-11-05", "2026-11-05"], ["0001-01-01", "0101-02-01"]):
            self.assert_blocked(self.exact_case(values, 0, "whole-months-between"))

    def test_whole_months_result_is_json_integer(self):
        for result in ("12", 12.0, True):
            self.assert_blocked(self.exact_case(["2026-11-05", "2027-11-05"], result, "whole-months-between"))

    def test_whole_months_requires_unit_and_no_rounding(self):
        for unit in ("USD", "month", None):
            case = self.exact_case(["2026-11-05", "2027-11-05"], 12, "whole-months-between")
            derived(case[3])["derivation"]["unit"] = unit;self.assert_blocked(case)
        case = self.exact_case(["2026-11-05", "2027-11-05"], 12, "whole-months-between")
        derived(case[3])["derivation"]["places"] = 0;self.assert_blocked(case)

    def test_whole_months_exact_sources_unknown_and_cycle_propagation(self):
        case = self.exact_case(["2026-11-05", "2027-11-05"], 12, "whole-months-between")
        out = self.assert_reviewed(case)
        self.assertEqual(["S0", "S1"], next(x for x in out["claim_reviews"] if x["claim_id"] == "/result")["source_ids"])
        case[3]["decisions"][0]["verdict"] = "unreviewed";self.assert_blocked(case)
        case = self.exact_case(["2026-11-05", "2027-11-05"], 12, "whole-months-between")
        derived(case[3])["derivation"]["operands"][1] = "/result";self.assert_blocked(case)

    def test_whole_months_formula_discloses_exact_dates(self):
        case = self.exact_case(["2026-11-05", "2028-11-05"], 24, "whole-months-between")
        self.assertEqual("whole-months-between(2026-11-05, 2028-11-05) = 24 months",
                         gate.render_formula(case[0], derived(case[3])["derivation"], 24))


if __name__ == "__main__":
    unittest.main()
