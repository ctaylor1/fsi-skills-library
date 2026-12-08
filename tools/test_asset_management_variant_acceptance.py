"""Native synthetic variants bind exact declarations, mutations and retained executions."""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

import asset_management_declared_eval as declared
import asset_management_variant_acceptance as variants
from acceptance_core import load_json


class MutationTests(unittest.TestCase):
    def test_difference_preserves_boolean_numeric_distinction(self):
        self.assertEqual(variants.difference({"x": 1}, {"x": True}), [{"op": "replace", "path": "/x", "before": 1, "after": True}])

    def test_pointer_mutation_and_removed_fact_are_explicit(self):
        before = {"rows": [{"value": "7", "other": "kept"}]}
        after = copy.deepcopy(before)
        variants.change(after, "/rows/0/value", remove=True)
        self.assertEqual(variants.difference(before, after), [{"op": "remove", "path": "/rows/0/value", "before": "7"}])
        self.assertEqual(variants.pointer(after, "/rows/0/other"), "kept")

    def test_json_pointer_escapes_retained_in_diff(self):
        self.assertEqual(variants.difference({"a/b~c": 1}, {"a/b~c": 2})[0]["path"], "/a~1b~0c")
        self.assertEqual(variants.pointer({"a/b~c": 2}, "/a~1b~0c"), 2)


class NativeVariantStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="am-variant-tests-")
        cls.root = Path(cls.temporary.name)
        cls.suite = cls.root / "suite"
        cls.output = cls.root / "study"
        declared.prepare_suite(declared.ROOT, cls.suite)
        cls.result = variants.run_study(declared.ROOT, cls.suite, cls.output)
        cls.inventory = load_json(cls.output / "declared-inventory.json")
        cls.selected = [c for c in cls.inventory["cases"] if c["readiness"] == "needs-input"]
        cls.by_id = {c["declaration_id"]: c for c in cls.result["cases"]}

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def case(self, identity):
        row = self.by_id[identity]
        return row, self.output / "cases" / row["case_id"]

    def test_all_48_actual_cases_and_127_exact_criteria_observed(self):
        self.assertEqual(self.result["case_count"], 48)
        self.assertEqual(sum(self.result["criteria_counts"].values()), 127)
        self.assertEqual(self.result["counts"], {"pass": 48})
        self.assertEqual(self.result["criteria_counts"], {"pass": 127})
        self.assertTrue(all(c["runs"] for c in self.result["cases"]))
        self.assertTrue(all(c["original_readiness"] == "needs-input" for c in self.result["cases"]))

    def test_exact_declaration_change_requires_probe_review(self):
        changed = copy.deepcopy(self.selected)
        changed[0]["raw_declaration"]["asserts"][0] = "A materially different requirement"
        with self.assertRaisesRegex(ValueError, "contract changed"):
            variants.validate_contracts(changed)

    def test_no_missing_or_duplicate_declarations(self):
        with self.assertRaises(ValueError):
            variants.validate_contracts(self.selected[:-1])
        changed = self.selected[:-1] + [self.selected[0]]
        with self.assertRaises(ValueError):
            variants.validate_contracts(changed)

    def test_actual_raw_source_and_new_mutations_preserved(self):
        for entry in self.selected:
            folder = self.output / "cases" / entry["case_id"]
            self.assertEqual(load_json(folder / "base-original.json"), load_json(folder / "base.json"))
            self.assertEqual(load_json(folder / "declaration.json"), entry)
            binding = load_json(folder / "source-binding.json")
            self.assertEqual(binding["manifest_sha256"], entry["manifest_sha256"])
            self.assertEqual(binding["package_sha256"], entry["package_sha256"])
            self.assertTrue(any(load_json(p) for p in folder.rglob("mutation.json")))

    def test_unsupported_numeric_forms_use_actual_native_rejections(self):
        row, folder = self.case("etf-operations-reviewer/decimal-domain")
        self.assertEqual(len(row["criteria"][0]["runs"]), 6)
        for label in row["criteria"][0]["runs"]:
            result = load_json(folder / label / "calculation/execution.json")
            self.assertNotEqual(result["exit_code"], 0)
            self.assertEqual((folder / label / "calculation/stdout.txt").read_text(), "")

    def test_missing_optional_numeric_fact_is_null_never_zero(self):
        _, folder = self.case("etf-operations-reviewer/stale-or-unavailable")
        request = load_json(folder / "missing-numeric/input.json")
        output = load_json(folder / "missing-numeric/calculation/stdout.txt")
        self.assertNotIn("price", request["components"][0])
        self.assertIsNone(output["results"]["basket_securities_per_creation_unit"])

    def test_risk_reconciliation_tests_false_claim_not_honest_failure(self):
        row, folder = self.case("portfolio-risk-contribution-analyzer/edge-reconciliation-break")
        exact = "validate_output does not accept a claimed tie that fails"
        self.assertEqual(row["criteria"][1]["expected"], exact)
        honest = load_json(folder / "variant/calculation/stdout.txt")
        claimed = load_json(folder / "falsely-claimed-tie.json")
        self.assertFalse(honest["reconciliation"]["reconciled"])
        self.assertTrue(claimed["reconciliation"]["reconciled"])
        self.assertEqual(variants.difference(honest, claimed), [{"op": "replace", "path": "/reconciliation/reconciled", "before": False, "after": True}])
        self.assertNotEqual(load_json(folder / "falsely-claimed-tie-validation/execution.json")["exit_code"], 0)

    def test_source_binding_validator_actually_rejects_absent_original(self):
        _, folder = self.case("portfolio-exposure-analyzer/phase1-original-source-binding")
        result = load_json(folder / "missing-original-validation/execution.json")
        self.assertIsNone(result["original_input"])
        self.assertNotEqual(result["exit_code"], 0)

    def test_zero_variance_is_real_quadratic_form_and_rejected_packet(self):
        _, folder = self.case("portfolio-risk-contribution-analyzer/edge-variance-guard")
        source = load_json(folder / "variant/input.json")
        weights = [r["weight"]["value"] for r in source["positions"]]
        covariance = source["covariance"]["matrix"]
        variance = sum(weights[i] * covariance[i][j] * weights[j] for i in range(2) for j in range(2))
        self.assertEqual(variance, 0)
        output = load_json(folder / "variant/calculation/stdout.txt")
        self.assertFalse(output["var_guard_ok"])
        self.assertNotEqual(load_json(folder / "variant/output-validation/execution.json")["exit_code"], 0)

    def test_full_archive_readback(self):
        self.assertEqual(variants.verify_study(self.output), self.result)

    def test_changed_observation_rejected(self):
        path = self.output / "summary.json"
        original = path.read_bytes()
        try:
            changed = copy.deepcopy(self.result)
            changed["counts"] = {"pass": 999}
            path.write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError, "archive file coverage or bytes"):
                variants.verify_study(self.output)
        finally:
            path.write_bytes(original)

    def test_uninventoried_file_rejected_even_named_archive(self):
        path = self.output / "tooling/archive.json"
        try:
            path.write_text("{}")
            with self.assertRaises(ValueError):
                variants.verify_study(self.output)
        finally:
            path.unlink()

    def test_symlink_evidence_rejected(self):
        path = self.output / "shortcut"
        try:
            path.symlink_to(self.output / "summary.json")
            with self.assertRaises(ValueError):
                variants.verify_study(self.output)
        finally:
            path.unlink()

    def test_existing_evidence_destination_refused(self):
        with self.assertRaises(ValueError):
            variants.run_study(declared.ROOT, self.suite, self.output)


if __name__ == "__main__":
    unittest.main()
