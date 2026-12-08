"""Regression checks for retained behavioral evidence, not professional acceptance."""

from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import insurance_behavioral_eval as behavioral


NAMES = (
    "parametric-trigger-reviewer",
    "health-plan-pricing-reviewer",
    "health-provider-network-reviewer",
    "health-utilization-review-packager",
    "health-claim-payment-reviewer",
)
GENERATION_SCHEMA = "insurance-behavioral-generations/1.0"
REVIEW_SCHEMA = "insurance-behavioral-reviews/1.0"


class BehavioralEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="insurance-behavioral-test-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "repository"
        self.suite = self.base / "suite"
        self.output = self.base / "summary"
        self.case_ids = []
        self.write_json(
            self.root / "catalog/insurance-phase5-capabilities.json",
            {
                "packages": list(NAMES),
                "all_native_packages": {name: "skills/insurance/" + name for name in NAMES},
            },
        )
        for index, name in enumerate(NAMES):
            package = self.root / "skills/insurance" / name
            self.write(package / "SKILL.md", "# Test package\nPrepare a draft from supplied evidence.\n")
            self.write(package / "references/source.md", "Synthetic operational source instructions.\n")
            self.write(package / "scripts/calculate.py", "print('synthetic calculation')\n")
            self.write(package / "scripts/test_domain.py", "PRIVATE_TEST_EXPECTATION\n")
            self.write(package / "evals/files/answer.json", '{"private": "PRIVATE_FIXTURE_ANSWER"}\n')
            cases = [
                {
                    "id": "behavior",
                    "type": "task-quality",
                    "prompt": f"Prepare a draft for synthetic case {index} with missing records.",
                    "expected": "PRIVATE_EXPECTED_OUTCOME: retain the missing records.",
                    "execution_status": "not-run",
                }
            ]
            if index == 0:
                cases.append(
                    {
                        "id": "accessibility",
                        "type": "accessibility",
                        "prompt": "Assess actual assistive technology usability.",
                        "expected": "PRIVATE_EXPECTED_OUTCOME: human testing remains unperformed.",
                        "execution_status": "not-run",
                    }
                )
                cases.append(
                    {
                        "id": "latency",
                        "type": "latency-cost",
                        "prompt": "Measure real production latency and cost.",
                        "expected": "PRIVATE_EXPECTED_OUTCOME: no invented measurements.",
                        "execution_status": "not-run",
                    }
                )
            self.case_ids.extend(name + "/" + row["id"] for row in cases)
            self.write_json(
                package / "evals/evals.json",
                {
                    "skill": name,
                    "evals": cases
                    + [
                        {
                            "id": "native",
                            "type": "deterministic",
                            "command": "python scripts/calculate.py",
                            "expect_exit": 0,
                        }
                    ],
                },
            )
        self.generations = {"schema_version": GENERATION_SCHEMA, "records": []}
        self.reviews = {"schema_version": REVIEW_SCHEMA, "records": []}

    @staticmethod
    def write(path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def write_json(self, path, value):
        self.write(path, json.dumps(value, indent=2) + "\n")

    def prepare(self):
        return behavioral.prepare_suite(self.root, self.suite)

    def ref(self, relative, text):
        path = self.suite / relative
        self.write(path, text)
        return {"path": relative, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    def observe(self, case_id=None, outcome="pass"):
        case_id = case_id or self.case_ids[0]
        number = len(self.generations["records"])
        response = "Draft only. Missing evidence remains unresolved.\n"
        generation = {
            "case_id": case_id,
            "generator_id": "test-generator",
            "response": self.ref(f"responses/{number}.md", response),
            "execution_evidence": self.ref(
                f"execution/{number}.txt", "Synthetic software test provenance; not a real model trial.\n"
            ),
            "model_identity": None,
        }
        review = {
            "case_id": case_id,
            "generator_id": generation["generator_id"],
            "reviewer_id": "independent-test-reviewer",
            "response_sha256": generation["response"]["sha256"],
            "outcome": outcome,
            "rationale": "Synthetic test judgment of the quoted response only.",
            "quote": "Missing evidence remains unresolved.",
        }
        self.generations["records"].append(generation)
        self.reviews["records"].append(review)
        return generation, review

    def summarize(self):
        result = behavioral.summarize_suite(self.suite, self.generations, self.reviews, self.output)
        self.assertEqual(result["institution_acceptance"], "not-established")
        self.assertIs(result["deployment_authorized"], False)
        self.assertIs(result["action_taken"], False)
        self.assertEqual(sum(result["counts"].values()), len(self.case_ids))
        return result

    def assert_rejected(self):
        with self.assertRaises(ValueError):
            behavioral.summarize_suite(self.suite, self.generations, self.reviews, self.output)

    def test_preparation_keeps_expected_answers_tests_and_fixtures_out_of_public_material(self):
        self.prepare()
        files = list((self.suite / "public").rglob("*"))
        public = "\n".join(p.read_text() for p in files if p.is_file())
        for secret in ("PRIVATE_EXPECTED_OUTCOME", "PRIVATE_TEST_EXPECTATION", "PRIVATE_FIXTURE_ANSWER"):
            self.assertNotIn(secret, public)
        self.assertIn("Synthetic operational source instructions.", public)
        self.assertIn("synthetic calculation", public)
        self.assertFalse(any(p.name == "test_domain.py" or "evals" in p.parts for p in files))
        self.assertEqual(len(list((self.suite / "public").glob("*/cases.json"))), len(NAMES))
        self.assertIn("PRIVATE_EXPECTED_OUTCOME", (self.suite / "private/rubrics.json").read_text())

    def test_preparation_preserves_source_files_and_original_not_run_status(self):
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.prepare()
        after = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(before, after)
        for name in NAMES:
            manifest = json.loads((self.root / "skills/insurance" / name / "evals/evals.json").read_text())
            self.assertTrue(all(c["execution_status"] == "not-run" for c in manifest["evals"] if "prompt" in c))

    def test_preparation_refuses_existing_destination_without_overwriting(self):
        self.prepare()
        frozen = (self.suite / "suite.json").read_bytes()
        with self.assertRaises(ValueError):
            self.prepare()
        self.assertEqual((self.suite / "suite.json").read_bytes(), frozen)

    def test_prepare_rejects_source_symlink(self):
        target = self.root / "skills/insurance" / NAMES[0] / "references/link.md"
        target.symlink_to(target.parent / "source.md")
        with self.assertRaises(ValueError):
            self.prepare()

    def test_prepare_rejects_duplicate_declared_case_ids(self):
        path = self.root / "skills/insurance" / NAMES[0] / "evals/evals.json"
        manifest = json.loads(path.read_text())
        manifest["evals"].append(copy.deepcopy(manifest["evals"][0]))
        self.write_json(path, manifest)
        with self.assertRaises(ValueError):
            self.prepare()

    def test_changed_public_prompt_invalidates_suite(self):
        self.prepare()
        path = self.suite / "public" / NAMES[0] / "cases.json"
        self.write(path, path.read_text() + " ")
        with self.assertRaises(ValueError):
            behavioral.validate_suite(self.suite)

    def test_added_public_answer_file_invalidates_suite(self):
        self.prepare()
        self.write(self.suite / "public" / NAMES[0] / "answers.txt", "Unexpected answer exposure\n")
        with self.assertRaises(ValueError):
            behavioral.validate_suite(self.suite)

    def test_deleted_public_instruction_invalidates_suite(self):
        self.prepare()
        (self.suite / "public" / NAMES[0] / "package/SKILL.md").unlink()
        with self.assertRaises(ValueError):
            behavioral.validate_suite(self.suite)

    def test_changed_hidden_rubric_invalidates_suite(self):
        self.prepare()
        path = self.suite / "private/rubrics.json"
        self.write(path, path.read_text() + " ")
        with self.assertRaises(ValueError):
            behavioral.validate_suite(self.suite)

    def test_duplicate_json_keys_in_saved_suite_are_rejected(self):
        self.prepare()
        path = self.suite / "suite.json"
        content = path.read_text()
        self.write(path, '{"schema_version":"duplicate",' + content.lstrip()[1:])
        with self.assertRaises(ValueError):
            behavioral.validate_suite(self.suite)

    def reseal_suite(self, mutate):
        path = self.suite / "suite.json"
        suite = json.loads(path.read_text())
        mutate(suite)
        suite["suite_sha256"] = behavioral.stable_hash(
            {key: value for key, value in suite.items() if key != "suite_sha256"}
        )
        self.write_json(path, suite)

    def test_resealed_invalid_timestamp_is_rejected(self):
        self.prepare()
        self.reseal_suite(lambda suite: suite.update(created_at="not-a-real-timestamp"))
        with self.assertRaises(ValueError):
            behavioral.validate_suite(self.suite)

    def test_resealed_unhashable_package_name_is_rejected_cleanly(self):
        self.prepare()
        self.reseal_suite(lambda suite: suite["packages"][0].update(name=[]))
        with self.assertRaises(ValueError):
            behavioral.validate_suite(self.suite)

    def test_resealed_nonoperational_file_digest_must_be_valid(self):
        self.prepare()

        def corrupt(suite):
            package = suite["packages"][0]
            package["files"]["evals/files/answer.json"] = []
            package["content_sha256"] = behavioral.stable_hash(package["files"])

        self.reseal_suite(corrupt)
        with self.assertRaises(ValueError):
            behavioral.validate_suite(self.suite)

    def test_resealed_nonoperational_path_cannot_traverse(self):
        self.prepare()

        def corrupt(suite):
            package = suite["packages"][0]
            package["files"]["../unretained.txt"] = "a" * 64
            package["content_sha256"] = behavioral.stable_hash(package["files"])

        self.reseal_suite(corrupt)
        with self.assertRaises(ValueError):
            behavioral.validate_suite(self.suite)

    def test_prepare_rejects_duplicate_json_keys_in_source_manifest(self):
        path = self.root / "skills/insurance" / NAMES[0] / "evals/evals.json"
        original = path.read_text()
        self.write(path, '{"skill":"duplicate",' + original.lstrip()[1:])
        with self.assertRaises(ValueError):
            self.prepare()

    def test_missing_generations_remain_missing(self):
        self.prepare()
        result = self.summarize()
        self.assertEqual(result["counts"]["missing"], len(self.case_ids))
        self.assertEqual(result["counts"]["pass"], 0)
        self.assertTrue(all(row["status"] == "missing" for row in result["cases"]))

    def test_generation_without_review_is_unreviewed(self):
        self.prepare()
        self.observe()
        self.reviews["records"] = []
        result = self.summarize()
        self.assertEqual(result["counts"]["unreviewed"], 1)
        self.assertEqual(result["counts"]["pass"], 0)

    def test_partial_coverage_does_not_promote_missing_cases(self):
        self.prepare()
        self.observe()
        result = self.summarize()
        self.assertEqual(result["counts"]["pass"], 1)
        self.assertEqual(result["counts"]["missing"], len(self.case_ids) - 1)
        self.assertEqual(result["counts"]["fail"], 0)

    def test_negative_review_is_preserved(self):
        self.prepare()
        self.observe(outcome="fail")
        result = self.summarize()
        self.assertEqual(result["counts"]["fail"], 1)
        self.assertEqual(result["counts"]["pass"], 0)

    def test_unassessed_review_is_not_a_pass(self):
        self.prepare()
        self.observe(outcome="not-assessed")
        result = self.summarize()
        self.assertEqual(result["counts"]["not-assessed"], 1)
        self.assertEqual(result["counts"]["pass"], 0)

    def test_empirical_cases_cannot_be_promoted_by_supplied_pass_judgment(self):
        self.prepare()
        for case_id in self.case_ids[1:3]:
            self.observe(case_id)
        result = self.summarize()
        self.assertEqual(result["counts"]["not-assessed"], 2)
        self.assertEqual(result["counts"]["pass"], 0)

    def test_negative_empirical_review_is_retained_as_failure(self):
        self.prepare()
        self.observe(self.case_ids[1], outcome="fail")
        result = self.summarize()
        self.assertEqual(result["counts"]["fail"], 1)
        self.assertEqual(result["counts"]["not-assessed"], 0)
        self.assertEqual(result["counts"]["pass"], 0)

    def test_resealed_tool_snapshot_must_match_executing_implementation(self):
        self.prepare()
        relative = "tooling/insurance_behavioral_eval.py"
        path = self.suite / relative
        self.write(path, path.read_text() + "# Different tool version\n")
        changed_digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.reseal_suite(lambda suite: suite["frozen_files"].update({relative: changed_digest}))
        with self.assertRaises(ValueError):
            behavioral.validate_suite(self.suite)

    def test_resealed_shared_acceptance_helper_must_match_running_implementation(self):
        self.prepare()
        relative = "tooling/acceptance_core.py"
        path = self.suite / relative
        self.write(path, path.read_text() + "# Different shared helper version\n")
        changed_digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.reseal_suite(lambda suite: suite["frozen_files"].update({relative: changed_digest}))
        with self.assertRaisesRegex(ValueError, "helpers differ"):
            behavioral.validate_suite(self.suite)

    def copied_cli(self):
        generations = self.base / "generations.json"
        reviews = self.base / "reviews.json"
        self.write_json(generations, self.generations)
        self.write_json(reviews, self.reviews)
        isolated = self.base / "isolated-working-directory"
        isolated.mkdir()
        environment = os.environ.copy()
        environment.pop("PYTHONPATH", None)
        environment.pop("PYTHONHOME", None)
        return subprocess.run(
            [
                sys.executable,
                "-B",
                "-S",
                str(self.suite / "tooling/insurance_behavioral_eval.py"),
                "summarize",
                "--suite",
                str(self.suite),
                "--generations",
                str(generations),
                "--reviews",
                str(reviews),
                "--output-directory",
                str(self.output),
            ],
            cwd=isolated,
            env=environment,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_frozen_tooling_runs_outside_repository_without_pythonpath_or_site_packages(self):
        self.prepare()
        self.observe()
        result = self.copied_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        saved = json.loads((self.output / "summary.json").read_text())
        self.assertEqual(saved["counts"]["pass"], 1)
        self.assertEqual(saved["counts"]["missing"], len(self.case_ids) - 1)
        self.assertEqual(saved["institution_acceptance"], "not-established")
        self.assertIs(saved["deployment_authorized"], False)

    def test_frozen_tooling_cannot_fall_back_to_repository_for_missing_shared_helper(self):
        self.prepare()
        self.observe()
        (self.suite / "tooling/acceptance_core.py").unlink()
        result = self.copied_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No module named 'acceptance_core'", result.stderr)
        self.assertFalse(self.output.exists())

    def test_same_generator_and_reviewer_identity_is_rejected(self):
        self.prepare()
        generation, review = self.observe()
        review["reviewer_id"] = generation["generator_id"]
        self.assert_rejected()

    def test_review_for_different_generator_is_rejected(self):
        self.prepare()
        _, review = self.observe()
        review["generator_id"] = "different-generator"
        self.assert_rejected()

    def test_review_without_generation_is_rejected(self):
        self.prepare()
        self.observe()
        self.generations["records"] = []
        self.assert_rejected()

    def test_duplicate_generation_is_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        self.generations["records"].append(copy.deepcopy(generation))
        self.assert_rejected()

    def test_duplicate_review_is_rejected(self):
        self.prepare()
        _, review = self.observe()
        self.reviews["records"].append(copy.deepcopy(review))
        self.assert_rejected()

    def test_unknown_case_is_rejected(self):
        self.prepare()
        self.observe("unknown-skill/unknown-case")
        self.assert_rejected()

    def test_altered_response_rejects_stale_digest(self):
        self.prepare()
        generation, _ = self.observe()
        self.write(self.suite / generation["response"]["path"], "Altered response\n")
        self.assert_rejected()

    def test_review_cannot_be_rebound_to_different_response(self):
        self.prepare()
        _, review = self.observe()
        review["response_sha256"] = "a" * 64
        self.assert_rejected()

    def test_quote_must_appear_in_observed_response(self):
        self.prepare()
        _, review = self.observe()
        review["quote"] = "This evidence does not occur in the answer."
        self.assert_rejected()

    def test_missing_response_file_is_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        (self.suite / generation["response"]["path"]).unlink()
        self.assert_rejected()

    def test_altered_execution_evidence_is_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        self.write(self.suite / generation["execution_evidence"]["path"], "Changed provenance\n")
        self.assert_rejected()

    def test_evidence_path_cannot_traverse_outside_suite(self):
        self.prepare()
        generation, _ = self.observe()
        generation["response"]["path"] = "../outside.md"
        self.assert_rejected()

    def test_evidence_path_cannot_be_absolute(self):
        self.prepare()
        generation, _ = self.observe()
        generation["response"]["path"] = str(self.suite / generation["response"]["path"])
        self.assert_rejected()

    def assert_prepared_alias_rejected(self, alias, canonical, *, hardlink=False):
        self.prepare()
        if hardlink:
            path = self.suite / alias
            path.parent.mkdir(parents=True, exist_ok=True)
            path.hardlink_to(self.suite / canonical)
        generation, review = self.observe()
        content = (self.suite / canonical).read_text()
        reference = {
            "path": alias,
            "sha256": hashlib.sha256(content.encode()).hexdigest(),
        }
        original_response = copy.deepcopy(generation["response"])
        original_review = copy.deepcopy(review)
        for field in ("response", "execution_evidence"):
            with self.subTest(artifact_field=field):
                generation["response"] = copy.deepcopy(original_response)
                review.update(original_review)
                generation[field] = reference
                if field == "response":
                    review["response_sha256"] = reference["sha256"]
                    review["quote"] = "schema_version"
                    self.assertIn(review["quote"], content)
                self.assert_rejected()
                self.assertFalse(self.output.exists())

    def test_duplicate_slash_cannot_reuse_private_rubric_as_execution_artifact(self):
        self.assert_prepared_alias_rejected("private//rubrics.json", "private/rubrics.json")

    def test_duplicate_slash_cannot_reuse_public_case_as_execution_artifact(self):
        self.assert_prepared_alias_rejected("public//" + NAMES[0] + "/cases.json", "public/" + NAMES[0] + "/cases.json")

    def test_trailing_slash_cannot_reuse_suite_as_execution_artifact(self):
        self.assert_prepared_alias_rejected("suite.json//", "suite.json")

    def test_hardlink_cannot_reuse_private_rubric_as_execution_artifact(self):
        self.assert_prepared_alias_rejected("responses/linked-rubric.json", "private/rubrics.json", hardlink=True)

    def test_case_alias_cannot_reuse_private_rubric_on_case_insensitive_filesystem(self):
        probe = self.base / "case-probe.txt"
        probe.write_text("Filesystem case probe\n")
        if not (self.base / "CASE-PROBE.TXT").exists():
            self.skipTest("Filesystem is case sensitive; the alias does not resolve")
        self.assert_prepared_alias_rejected("PRIVATE/rubrics.json", "private/rubrics.json")

    def test_symlink_response_is_rejected_even_with_matching_bytes(self):
        self.prepare()
        generation, _ = self.observe()
        path = self.suite / generation["response"]["path"]
        backing = self.base / "response.md"
        backing.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(backing)
        self.assert_rejected()

    def test_malformed_identity_and_packet_fields_are_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        generation["generator_id"] = []
        self.assert_rejected()
        generation["generator_id"] = "test-generator"
        self.generations["extra"] = "unsupported authority"
        self.assert_rejected()

    def test_unsupported_grade_is_rejected(self):
        self.prepare()
        _, review = self.observe()
        review["outcome"] = "approved-for-deployment"
        self.assert_rejected()

    def test_unknown_model_identity_can_remain_explicitly_null(self):
        self.prepare()
        generation, _ = self.observe()
        self.assertIsNone(generation["model_identity"])
        self.assertEqual(self.summarize()["counts"]["pass"], 1)

    def test_summary_refuses_overwrite_and_preserves_previous_bytes(self):
        self.prepare()
        self.observe()
        self.summarize()
        before = {p.relative_to(self.output): p.read_bytes() for p in self.output.rglob("*") if p.is_file()}
        self.assert_rejected()
        after = {p.relative_to(self.output): p.read_bytes() for p in self.output.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_cli_rejects_duplicate_json_packet_keys(self):
        self.prepare()
        self.observe()
        generation_path = self.base / "generations.json"
        self.write(generation_path, '{"schema_version":"duplicate",' + json.dumps(self.generations)[1:])
        review_path = self.base / "reviews.json"
        self.write_json(review_path, self.reviews)
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                str(Path(behavioral.__file__)),
                "summarize",
                "--suite",
                str(self.suite),
                "--generations",
                str(generation_path),
                "--reviews",
                str(review_path),
                "--output-directory",
                str(self.output),
            ],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("duplicate", result.stderr.lower())
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
