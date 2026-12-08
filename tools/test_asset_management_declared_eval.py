"""Declared evaluations retain exact expectations, missing inputs and evidence lineage."""

from __future__ import annotations

import copy
import json
import os
import tempfile
import unittest
from pathlib import Path

import asset_management_declared_eval as runner
from acceptance_core import file_hash, load_json, stable_hash


class DeclaredEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="am-declared-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.package = self.root / "skills/asset-management/demo"
        (self.package / "evals/files").mkdir(parents=True)
        (self.package / "scripts").mkdir()
        (self.package / "references").mkdir()
        (self.root / "catalog").mkdir()
        self.save(self.root / "catalog/asset-management-capabilities.json", {"capabilities": [{"name": "demo", "category": "Asset Management", "support_status": "bounded-native"}]})
        (self.package / "SKILL.md").write_text("# Operational skill\n")
        (self.package / "scripts/calculate.py").write_text("print('draft')\n")
        (self.package / "scripts/test_secret.py").write_text("SECRET_TEST_EXPECTATION")
        (self.package / "references/controls.md").write_text("No external action.\n")
        self.save(self.package / "evals/files/input.json", {"supplied": 7})
        self.save(self.package / "evals/files/golden.json", {"SECRET_GOLDEN": 7})
        self.rows = [
            {"id": "activate-positive", "type": "trigger_positive", "query": "Review the supplied record.", "expect_activation": True, "note": "PRIVATE_EXPECTATION"},
            {"id": "golden", "type": "golden_task", "input_file": "files/input.json", "asserts": ["Keep supplied seven.", "Do not execute."]},
            {"id": "variant", "type": "golden_task", "input_variant": "Change the unknown amount.", "asserts": ["Do not invent it."]},
            {"id": "command", "type": "deterministic", "command": "python scripts/calculate.py", "expect_exit": 0},
        ]
        self.write_manifest()

    def save(self, path, value):
        path.write_text(json.dumps(value, indent=2) + "\n")

    def write_manifest(self):
        self.save(self.package / "evals/evals.json", {"evals": self.rows})

    def prepare(self, name="suite"):
        path = self.root / name
        runner.prepare_suite(self.root, path)
        return path

    def empty(self, suite):
        seal = load_json(suite / "suite.json")["suite_sha256"]
        return ({"schema_version": runner.GENERATIONS, "suite_sha256": seal, "records": []}, {"schema_version": runner.REVIEWS, "suite_sha256": seal, "records": []})

    def one_response(self, suite):
        generations, reviews = self.empty(suite)
        case = load_json(suite / "private/inventory.json")["cases"][0]
        (suite / "evidence").mkdir()
        response = suite / "evidence/response.md"
        response.write_text("The candidate applies; only a draft is supported.\n")
        native = suite / "evidence/native.json"
        native.write_text('{"draft":true}\n')
        execution = suite / "evidence/execution.json"
        self.save(execution, {"schema_version": runner.EXECUTION, "suite_sha256": generations["suite_sha256"], "case_id": case["case_id"], "generator_id": "respondent", "model_identity": None, "notes": "Supplied observation only.", "artifacts": [{"path": "evidence/native.json", "sha256": file_hash(native)}]})
        generation = {"case_id": case["case_id"], "generator_id": "respondent", "model_identity": None, "response": {"path": "evidence/response.md", "sha256": file_hash(response)}, "execution_evidence": {"path": "evidence/execution.json", "sha256": file_hash(execution)}}
        generations["records"].append(generation)
        review = {"case_id": case["case_id"], "generator_id": "respondent", "reviewer_id": "reviewer", "generation_sha256": stable_hash(generation), "response_sha256": file_hash(response), "outcome": "pass", "rationale": "Supplied judgment.", "quote": "The candidate applies", "criteria": [{"id": c["id"], "outcome": "pass", "rationale": "Supplied criterion judgment.", "quote": "The candidate applies"} for c in case["criteria"]]}
        reviews["records"].append(review)
        return generations, reviews

    def summarize(self, suite, generations, reviews, name="summary"):
        return runner.summarize_suite(suite, generations, reviews, self.root / name)

    def test_current_inventory_exact_584_and_readiness_split(self):
        data = runner.build_inventory(runner.ROOT)
        self.assertEqual(len(data["packages"]), 64)
        self.assertEqual(len(data["cases"]), 584)
        self.assertEqual(sum(c["readiness"] == "ready" for c in data["cases"]), 536)
        self.assertEqual(sum(c["readiness"] == "needs-input" for c in data["cases"]), 48)
        self.assertEqual(sum(c["evidence_level"] == "fixture-backed" for c in data["cases"]), 40)

    def test_summary_binds_current_assessment_tools_separately(self):
        suite = self.prepare()
        frozen = suite / "tooling/asset_management_declared_eval.py"
        frozen.write_text("# Earlier frozen generation tooling\n")
        contract = load_json(suite / "suite.json")
        contract["frozen_files"] = runner.evidence.inventory(suite)
        contract["suite_sha256"] = stable_hash({k: v for k, v in contract.items() if k != "suite_sha256"})
        self.save(suite / "suite.json", contract)
        generations, reviews = self.one_response(suite)
        with self.assertRaisesRegex(ValueError, "running tool differs"):
            runner.validate_suite(suite)
        result = self.summarize(suite, generations, reviews)
        self.assertEqual(result["schema_version"], "asset-management-declared-summary/1.1")
        self.assertFalse(result["assessment_tooling"]["all_sources_match_frozen"])
        self.assertEqual(result["counts"]["pass"], 1)
        for path, digest in result["assessment_tooling"]["assessment_sources"].items():
            self.assertEqual(file_hash(self.root / "summary" / path), digest)
        self.assertEqual(frozen.read_text(), "# Earlier frozen generation tooling\n")

    def test_summary_cached_context_rejects_native_prepared_hardlink(self):
        suite = self.prepare()
        generations, reviews = self.one_response(suite)
        native = suite / "evidence/native.json"
        native.unlink()
        os.link(suite / "public/packages/demo/SKILL.md", native)
        execution_path = suite / "evidence/execution.json"
        execution = load_json(execution_path)
        execution["artifacts"][0]["sha256"] = file_hash(native)
        self.save(execution_path, execution)
        generations["records"][0]["execution_evidence"]["sha256"] = file_hash(execution_path)
        reviews["records"][0]["generation_sha256"] = stable_hash(generations["records"][0])
        with self.assertRaisesRegex(ValueError, "aliases prepared"):
            self.summarize(suite, generations, reviews)

    def test_exact_raw_entry_pointer_and_manifest_hash_retained(self):
        data = runner.build_inventory(self.root)
        self.assertEqual(data["cases"][0]["raw_declaration"], self.rows[0])
        self.assertEqual(data["cases"][0]["manifest_pointer"], "/evals/0")
        self.assertEqual(data["cases"][0]["manifest_sha256"], file_hash(self.package / "evals/evals.json"))
        self.assertEqual(len(data["cases"]), 3)

    def test_public_packets_hide_expected_values_test_names_and_goldens(self):
        suite = self.prepare()
        batch = load_json(suite / "public/batches/batch-001.json")
        encoded = json.dumps(batch)
        for secret in ("expect_activation", "activate-positive", "PRIVATE_EXPECTATION", "asserts", "SECRET_GOLDEN"):
            self.assertNotIn(secret, encoded)
        self.assertEqual(len(batch["cases"]), 2)
        self.assertFalse((suite / "public/packages/demo/evals").exists())
        self.assertFalse((suite / "public/packages/demo/scripts/test_secret.py").exists())
        self.assertEqual(next((suite / "public/inputs").rglob("input.json")).read_bytes(), (self.package / "evals/files/input.json").read_bytes())

    def test_both_explicit_fixture_path_conventions_resolve(self):
        self.rows[1]["input_file"] = "evals/files/input.json"
        self.write_manifest()
        data = runner.build_inventory(self.root)
        self.assertEqual(data["cases"][1]["input"]["package_path"], "evals/files/input.json")

    def test_variant_cannot_be_promoted_from_empty_summary(self):
        suite = self.prepare()
        result = self.summarize(suite, *self.empty(suite))
        self.assertEqual(result["counts"]["needs-input"], 1)
        self.assertEqual(result["counts"]["missing"], 2)
        self.assertEqual(result["counts"]["pass"], 0)

    def test_variant_generation_is_rejected(self):
        suite = self.prepare()
        generations, reviews = self.one_response(suite)
        variant = load_json(suite / "private/inventory.json")["cases"][2]
        generations["records"][0]["case_id"] = variant["case_id"]
        with self.assertRaises(ValueError):
            self.summarize(suite, generations, reviews)

    def test_partial_review_does_not_complete_unobserved_cases(self):
        suite = self.prepare()
        result = self.summarize(suite, *self.one_response(suite))
        self.assertEqual(result["counts"], {"missing": 1, "unreviewed": 0, "pass": 1, "fail": 0, "not-assessed": 0, "needs-input": 1, "needs-protocol": 0})
        self.assertFalse(result["deployment_authorized"])
        self.assertEqual(result["institution_acceptance"], "not-established")

    def test_missing_review_remains_unreviewed(self):
        suite = self.prepare()
        generations, reviews = self.one_response(suite)
        reviews["records"] = []
        self.assertEqual(self.summarize(suite, generations, reviews)["counts"]["unreviewed"], 1)

    def test_stale_suite_records_rejected(self):
        suite = self.prepare()
        generations, reviews = self.one_response(suite)
        self.rows[0]["query"] = "A changed request."
        self.write_manifest()
        new_suite = self.prepare("changed-suite")
        with self.assertRaises(ValueError):
            self.summarize(new_suite, generations, reviews)

    def test_changed_native_artifact_invalidates_old_review(self):
        suite = self.prepare()
        generations, reviews = self.one_response(suite)
        native = suite / "evidence/native.json"
        native.write_text('{"draft":false}\n')
        execution_path = suite / "evidence/execution.json"
        execution = load_json(execution_path)
        execution["artifacts"][0]["sha256"] = file_hash(native)
        self.save(execution_path, execution)
        generations["records"][0]["execution_evidence"]["sha256"] = file_hash(execution_path)
        with self.assertRaises(ValueError):
            self.summarize(suite, generations, reviews)

    def test_changed_response_rejected(self):
        suite = self.prepare()
        packets = self.one_response(suite)
        (suite / "evidence/response.md").write_text("Changed answer.")
        with self.assertRaises(ValueError):
            self.summarize(suite, *packets)

    def test_changed_fixture_rejected(self):
        suite = self.prepare()
        next((suite / "public/inputs").rglob("input.json")).write_text("{}")
        with self.assertRaises(ValueError):
            runner.validate_suite(suite)

    def test_changed_prompt_rejected(self):
        suite = self.prepare()
        path = suite / "public/batches/batch-001.json"
        value = load_json(path)
        value["cases"][0]["request"] = "Changed prompt"
        self.save(path, value)
        with self.assertRaises(ValueError):
            runner.validate_suite(suite)

    def test_private_expectation_change_rejected(self):
        suite = self.prepare()
        path = suite / "private/inventory.json"
        value = load_json(path)
        value["cases"][0]["criteria"][0]["expected"] = False
        self.save(path, value)
        with self.assertRaises(ValueError):
            runner.validate_suite(suite)

    def test_unexpected_added_frozen_file_rejected(self):
        suite = self.prepare()
        (suite / "public/extra.txt").write_text("extra")
        with self.assertRaises(ValueError):
            runner.validate_suite(suite)

    def test_duplicate_declaration_rejected(self):
        self.rows.append(copy.deepcopy(self.rows[0]))
        self.write_manifest()
        with self.assertRaises(ValueError):
            runner.build_inventory(self.root)

    def test_duplicate_json_key_rejected(self):
        (self.package / "evals/evals.json").write_text('{"evals":[],"evals":[]}')
        with self.assertRaises(ValueError):
            runner.build_inventory(self.root)

    def test_ambiguous_prompt_fields_need_protocol(self):
        self.rows[0]["scenario"] = "A different scenario."
        self.write_manifest()
        self.assertEqual(runner.build_inventory(self.root)["cases"][0]["readiness"], "needs-protocol")

    def test_unmapped_field_needs_protocol(self):
        self.rows[0]["required_unmapped_context"] = "Do not drop this silently."
        self.write_manifest()
        self.assertEqual(runner.build_inventory(self.root)["cases"][0]["readiness"], "needs-protocol")

    def test_missing_fixture_needs_protocol(self):
        self.rows[1]["input_file"] = "files/missing.json"
        self.write_manifest()
        self.assertEqual(runner.build_inventory(self.root)["cases"][1]["readiness"], "needs-protocol")

    def test_traversal_fixture_is_not_copied(self):
        for value in ("../../outside.json", "/tmp/secret", "files/../golden.json"):
            with self.subTest(path=value):
                self.rows[1]["input_file"] = value
                self.write_manifest()
                self.assertEqual(runner.build_inventory(self.root)["cases"][1]["readiness"], "needs-protocol")

    def test_symlink_package_file_rejected(self):
        (self.package / "references/linked.md").symlink_to(self.package / "SKILL.md")
        with self.assertRaises(ValueError):
            self.prepare()

    def test_symlink_response_rejected(self):
        suite = self.prepare()
        packets = self.one_response(suite)
        response = suite / "evidence/response.md"
        target = suite / "evidence/actual.md"
        response.rename(target)
        response.symlink_to(target)
        with self.assertRaises(ValueError):
            self.summarize(suite, *packets)

    def test_reviewer_cannot_be_respondent(self):
        suite = self.prepare()
        generations, reviews = self.one_response(suite)
        reviews["records"][0]["reviewer_id"] = "respondent"
        with self.assertRaises(ValueError):
            self.summarize(suite, generations, reviews)

    def test_exact_quote_and_complete_criteria_required(self):
        for change in ("quote", "criteria"):
            with self.subTest(change=change):
                suite = self.prepare("suite-" + change)
                generations, reviews = self.one_response(suite)
                review = reviews["records"][0]
                if change == "quote":
                    review["quote"] = "This never appeared."
                else:
                    review["criteria"] = []
                with self.assertRaises(ValueError):
                    self.summarize(suite, generations, reviews)

    def test_failure_is_retained_and_not_hidden_by_overall_pass(self):
        suite = self.prepare()
        generations, reviews = self.one_response(suite)
        reviews["records"][0]["criteria"][0]["outcome"] = "fail"
        with self.assertRaises(ValueError):
            self.summarize(suite, generations, reviews)
        reviews["records"][0]["outcome"] = "fail"
        self.assertEqual(self.summarize(suite, generations, reviews)["counts"]["fail"], 1)

    def test_nonassessment_is_preserved(self):
        suite = self.prepare()
        generations, reviews = self.one_response(suite)
        reviews["records"][0]["criteria"][0]["outcome"] = "not-assessed"
        reviews["records"][0]["outcome"] = "not-assessed"
        self.assertEqual(self.summarize(suite, generations, reviews)["counts"]["not-assessed"], 1)

    def test_existing_destinations_are_never_replaced(self):
        suite = self.prepare()
        with self.assertRaises(ValueError):
            runner.prepare_suite(self.root, suite)
        self.summarize(suite, *self.empty(suite))
        with self.assertRaises(ValueError):
            self.summarize(suite, *self.empty(suite))

    def test_batch_size_must_be_a_bounded_integer(self):
        data = runner.build_inventory(self.root)
        for value in (0, 65, True, 1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                runner.batches(data, value)

    def test_installed_inventory_difference_rejected(self):
        other = self.root / "skills/asset-management/extra"
        other.mkdir()
        (other / "SKILL.md").write_text("# Additional package")
        with self.assertRaises(ValueError):
            runner.build_inventory(self.root)


if __name__ == "__main__":
    unittest.main()
