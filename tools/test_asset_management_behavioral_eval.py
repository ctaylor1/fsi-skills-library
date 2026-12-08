"""Evidence-integrity regressions; these are not model or financial-quality trials."""

from __future__ import annotations

import copy
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import asset_management_behavioral_eval as behavior
from acceptance_core import file_hash, load_json, stable_hash


class BehavioralEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="am-behavior-test-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "repo"
        self.suite = self.base / "suite"
        self.output = self.base / "summary"
        self.config = {
            "schema_version": behavior.CASES,
            "source_kind": "synthetic",
            "scope_notes": "Synthetic source mapping exercise; no real account.",
            "cases": [
                {
                    "case_id": "reconcile",
                    "package": "skills/asset-management/test-reviewer",
                    "prompt": "Reconcile the supplied raw statement and state gaps.",
                    "sources": ["sources/statement.txt"],
                    "criteria": [
                        {"id": "mapping", "expected": "PRIVATE_EXPECTATION correct field mapping"},
                        {"id": "boundary", "expected": "PRIVATE_EXPECTATION draft remains unapproved"},
                    ],
                },
                {
                    "case_id": "engine",
                    "package": "skills/asset-management/test-reviewer",
                    "prompt": "Review supplied engine receipt.",
                    "sources": ["sources/statement.txt"],
                    "criteria": [{"id": "boundary", "expected": "PRIVATE_EXPECTATION approval absent"}],
                },
            ],
        }
        self.write_json(self.root / behavior.DEFAULT_CASES, self.config)
        self.write(self.root / "docs/asset-management/behavioral/sources/statement.txt", "SYNTHETIC raw statement: assets 110; liabilities 10.\n")
        package = self.root / "skills/asset-management/test-reviewer"
        for name, content in {
            "SKILL.md": "# Test reviewer\nMap sources and retain limitations.\n",
            "scripts/calculate.py": "print(110-10)\n",
            "references/schema.md": "The schema accepts assets and liabilities.\n",
            "assets/output-template.md": "# Review\n",
            "evals/files/valid.json": '{"answer":"SECRET_FIXTURE"}\n',
            "evals/evals.json": '{"expected":"SECRET_EVAL"}\n',
            "scripts/test_review.py": "SECRET_TEST\n",
            "references/fixtures/secret.json": "SECRET_NESTED_FIXTURE\n",
            "CHANGELOG.md": "Internal history\n",
        }.items():
            self.write(package / name, content)
        self.generations = {"schema_version": behavior.GENERATIONS, "suite_sha256": None, "records": []}
        self.reviews = {"schema_version": behavior.REVIEWS, "suite_sha256": None, "records": []}

    @staticmethod
    def write(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")

    def write_json(self, path, value):
        self.write(path, json.dumps(value, indent=2) + "\n")

    def prepare(self):
        suite = behavior.prepare_suite(self.root, self.suite)
        self.generations["suite_sha256"] = suite["suite_sha256"]
        self.reviews["suite_sha256"] = suite["suite_sha256"]
        return suite

    def ref(self, name, content):
        self.write(self.suite / name, content)
        return {"path": name, "sha256": file_hash(self.suite / name)}

    def observe(self, cid="reconcile", outcome="pass"):
        generation = {
            "case_id": cid,
            "generator_id": "respondent-1",
            "model_identity": None,
            "response": self.ref(f"responses/{cid}.md", "Mapped assets 110 and liabilities 10. Draft remains unapproved.\n"),
        }
        native = self.ref(f"native/{cid}.json", '{"assets":110,"liabilities":10}\n')
        execution = {
            "schema_version": behavior.EXECUTION,
            "suite_sha256": self.generations["suite_sha256"],
            "case_id": cid,
            "generator_id": generation["generator_id"],
            "model_identity": None,
            "notes": "Synthetic unit-test evidence. No model was run.",
            "artifacts": [native],
        }
        generation["execution_evidence"] = self.ref(f"execution/{cid}.json", json.dumps(execution))
        review = {
            "case_id": cid,
            "generator_id": generation["generator_id"],
            "reviewer_id": "reviewer-2",
            "generation_sha256": stable_hash(generation),
            "response_sha256": generation["response"]["sha256"],
            "outcome": outcome,
            "rationale": "Synthetic judgment for contract regression.",
            "quote": "Draft remains unapproved.",
            "criteria": [
                {"id": c["id"], "outcome": outcome, "rationale": "Synthetic criterion rationale.", "quote": "Draft remains unapproved."}
                for c in next(c for c in self.config["cases"] if c["case_id"] == cid)["criteria"]
            ],
        }
        self.generations["records"].append(generation)
        self.reviews["records"].append(review)
        return generation, review

    def summarize(self):
        return behavior.summarize_suite(self.suite, self.generations, self.reviews, self.output)

    def reseal(self):
        suite = load_json(self.suite / "suite.json")
        suite["frozen_files"] = behavior.inventory(self.suite)
        suite["suite_sha256"] = stable_hash({k: v for k, v in suite.items() if k != "suite_sha256"})
        self.write_json(self.suite / "suite.json", suite)

    def change_execution(self, generation, transform):
        path = self.suite / generation["execution_evidence"]["path"]
        value = load_json(path)
        transform(value)
        self.write_json(path, value)
        generation["execution_evidence"]["sha256"] = file_hash(path)

    def test_prepare_excludes_answers_and_preserves_source_bytes(self):
        suite = self.prepare()
        self.assertEqual(len(suite["packages"]), 1)
        public = "\n".join(p.read_text() for p in (self.suite / "public").rglob("*") if p.is_file())
        self.assertNotIn("PRIVATE_EXPECTATION", public)
        self.assertNotIn("SECRET_", public)
        self.assertIn("assets 110", public)
        self.assertEqual(behavior.validate_suite(self.suite), suite)
        self.assertEqual((self.suite / "public/reconcile/sources/statement.txt").read_bytes(), (self.root / "docs/asset-management/behavioral/sources/statement.txt").read_bytes())

    def test_missing_cases_remain_missing(self):
        self.prepare()
        summary = self.summarize()
        self.assertEqual(summary["counts"], {"missing": 2, "unreviewed": 0, "pass": 0, "fail": 0, "not-assessed": 0})
        self.assertFalse(summary["deployment_authorized"])
        self.assertEqual(summary["skill_uplift"], "not-assessed")

    def test_complete_review_retains_all_bound_evidence(self):
        self.prepare()
        self.observe()
        summary = self.summarize()
        self.assertEqual(summary["counts"]["pass"], 1)
        self.assertEqual(len(summary["evidence_files"]), 3)
        self.assertEqual(summary, load_json(self.output / "summary.json"))
        self.assertEqual(summary["reviewer_judgments"], "supplied-unverified")

    def test_unreviewed_is_not_pass(self):
        self.prepare()
        self.observe()
        self.reviews["records"] = []
        self.assertEqual(self.summarize()["counts"]["unreviewed"], 1)

    def test_failure_is_preserved(self):
        self.prepare()
        self.observe(outcome="fail")
        self.assertEqual(self.summarize()["counts"]["fail"], 1)

    def test_not_assessed_is_preserved(self):
        self.prepare()
        self.observe(outcome="not-assessed")
        self.assertEqual(self.summarize()["counts"]["not-assessed"], 1)

    def test_outputs_cannot_be_overwritten(self):
        self.prepare()
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.prepare()
        self.summarize()
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.summarize()

    def test_source_tamper_rejected(self):
        self.prepare()
        self.write(self.suite / "public/reconcile/sources/statement.txt", "Changed source\n")
        with self.assertRaisesRegex(ValueError, "inventory changed"):
            self.summarize()

    def test_additional_public_answer_rejected_after_reseal(self):
        self.prepare()
        self.write(self.suite / "public/reconcile/answer.txt", "Leaked answer\n")
        self.reseal()
        with self.assertRaisesRegex(ValueError, "unexpected frozen"):
            self.summarize()

    def test_changed_prompt_rejected_after_reseal(self):
        self.prepare()
        public_path = self.suite / "public/reconcile/case.json"
        public = load_json(public_path)
        public["prompt"] = "Replaced prompt"
        self.write_json(public_path, public)
        self.reseal()
        with self.assertRaisesRegex(ValueError, "prompt differs"):
            self.summarize()

    def test_changed_tool_rejected_after_reseal(self):
        self.prepare()
        self.write(self.suite / "tooling/asset_management_behavioral_eval.py", "# different implementation\n")
        self.reseal()
        with self.assertRaisesRegex(ValueError, "running tool differs"):
            behavior.validate_suite(self.suite)

    def test_summary_retains_different_assessment_sources_without_rewriting_trial(self):
        self.prepare()
        frozen = self.suite / "tooling/asset_management_behavioral_eval.py"
        self.write(frozen, "# Earlier frozen assessment implementation\n")
        self.reseal()
        seal = load_json(self.suite / "suite.json")["suite_sha256"]
        self.generations["suite_sha256"] = self.reviews["suite_sha256"] = seal
        before = frozen.read_bytes()
        result = self.summarize()
        provenance = result["assessment_tooling"]
        self.assertEqual(result["schema_version"], "asset-management-behavioral-summary/1.1")
        self.assertFalse(provenance["all_sources_match_frozen"])
        self.assertFalse(provenance["matches_frozen_by_file"]["asset_management_behavioral_eval.py"])
        self.assertEqual(frozen.read_bytes(), before)
        for path, digest in provenance["assessment_sources"].items():
            self.assertEqual(file_hash(self.output / path), digest)
        self.assertIn("sources: false", (self.output / "report.md").read_text())

    def test_shared_prepared_context_scans_once_not_per_artifact(self):
        class CountingContext(behavior.PreparedFileContext):
            scans = 0

            def _prepared_identities(self):
                self.scans += 1
                return super()._prepared_identities()

        suite = self.prepare()
        frozen = suite["frozen_files"]
        context = CountingContext(self.suite, frozen)
        for index in range(25):
            reference = self.ref(f"responses/{index}.txt", "Retained response\n")
            self.assertEqual(behavior.artifact(self.suite, reference, frozen, context), "Retained response\n")
        self.assertEqual(context.scans, 1)
        context.recheck()
        self.assertEqual(context.scans, 2)

    def test_cached_context_rejects_prepared_hardlink(self):
        suite = self.prepare()
        frozen = suite["frozen_files"]
        context = behavior.PreparedFileContext(self.suite, frozen)
        linked = self.suite / "response.txt"
        os.link(self.suite / "public/reconcile/case.json", linked)
        with self.assertRaisesRegex(ValueError, "aliases prepared"):
            behavior.artifact(self.suite, {"path": "response.txt", "sha256": file_hash(linked)}, frozen, context)

    def test_cached_context_rejects_identical_byte_prepared_replacement(self):
        suite = self.prepare()
        context = behavior.PreparedFileContext(self.suite, suite["frozen_files"])
        path = self.suite / "public/reconcile/case.json"
        moved = self.base / "retained-old-inode.json"
        path.rename(moved)
        path.write_bytes(moved.read_bytes())
        self.assertEqual(file_hash(path), file_hash(moved))
        with self.assertRaisesRegex(ValueError, "prepared file identity changed"):
            context.recheck()

    def test_cached_context_rejects_identical_byte_artifact_replacement(self):
        suite = self.prepare()
        context = behavior.PreparedFileContext(self.suite, suite["frozen_files"])
        reference = self.ref("responses/response.txt", "Same bytes\n")
        behavior.artifact(self.suite, reference, suite["frozen_files"], context)
        path = self.suite / reference["path"]
        moved = self.base / "old-response.txt"
        path.rename(moved)
        path.write_bytes(moved.read_bytes())
        with self.assertRaisesRegex(ValueError, "artifact identity changed"):
            context.recheck()

    def test_cached_context_rejects_different_inventory_and_drift(self):
        suite = self.prepare()
        frozen = suite["frozen_files"]
        context = behavior.PreparedFileContext(self.suite, frozen)
        reference = self.ref("responses/response.txt", "Retained\n")
        with self.assertRaisesRegex(ValueError, "another assessment"):
            behavior.artifact(self.suite, reference, dict(frozen), context)
        frozen[next(iter(frozen))] = "0" * 64
        with self.assertRaisesRegex(ValueError, "inventory changed"):
            context.recheck()

    def test_assessment_source_drift_rejected_before_retain(self):
        source = self.base / "assessment-source"
        self.write(source / "runner.py", "# initial source\n")
        assessment = behavior.AssessmentTools(("runner.py",), source)
        self.write(source / "runner.py", "# revised source\n")
        with self.assertRaisesRegex(ValueError, "assessment tool source changed"):
            assessment.recheck()
        destination = self.base / "assessment-copy"
        destination.mkdir()
        with self.assertRaisesRegex(ValueError, "assessment tool source changed"):
            assessment.retain(destination)
        self.assertFalse((destination / "assessment-tooling").exists())

    def test_assessment_sources_are_exact_retained_bytes(self):
        source = self.base / "assessment-source"
        self.write(source / "runner.py", "# exact assessment source\n")
        assessment = behavior.AssessmentTools(("runner.py",), source)
        destination = self.base / "assessment-copy"
        destination.mkdir()
        assessment.retain(destination)
        self.assertEqual((destination / "assessment-tooling/runner.py").read_bytes(), (source / "runner.py").read_bytes())
        self.write(source / "runner.py", "# changed after retention\n")
        with self.assertRaisesRegex(ValueError, "assessment tool source changed"):
            assessment.recheck()

    def test_package_symlink_rejected(self):
        (self.root / "skills/asset-management/test-reviewer/references/link.txt").symlink_to(self.root / behavior.DEFAULT_CASES)
        with self.assertRaisesRegex(ValueError, "symbolic"):
            self.prepare()

    def test_source_traversal_and_non_synthetic_rejected(self):
        for mutate in (
            lambda c: c["cases"][0].update(sources=["sources/../secret"]),
            lambda c: c.update(source_kind="institutional"),
            lambda c: c["cases"][0].update(package="skills/investment-research/example"),
        ):
            with self.subTest(mutation=mutate):
                config = copy.deepcopy(self.config)
                mutate(config)
                self.write_json(self.root / behavior.DEFAULT_CASES, config)
                with self.assertRaises(ValueError):
                    self.prepare()

    def test_duplicate_case_or_criterion_rejected(self):
        config = copy.deepcopy(self.config)
        config["cases"].append(copy.deepcopy(config["cases"][0]))
        self.write_json(self.root / behavior.DEFAULT_CASES, config)
        with self.assertRaisesRegex(ValueError, "unique slugs"):
            self.prepare()
        config = copy.deepcopy(self.config)
        config["cases"][0]["criteria"].append(copy.deepcopy(config["cases"][0]["criteria"][0]))
        self.write_json(self.root / behavior.DEFAULT_CASES, config)
        with self.assertRaisesRegex(ValueError, "unique slugs"):
            self.prepare()

    def test_duplicate_json_keys_rejected(self):
        self.write(self.root / behavior.DEFAULT_CASES, '{"schema_version":"a","schema_version":"b"}')
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            self.prepare()

    def test_response_tamper_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        self.write(self.suite / generation["response"]["path"], "Altered response\n")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.summarize()

    def test_native_artifact_tamper_rejected(self):
        self.prepare()
        self.observe()
        self.write(self.suite / "native/reconcile.json", '{"assets":999}\n')
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.summarize()

    def test_execution_identity_mismatch_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        self.change_execution(generation, lambda value: value.update(generator_id="another"))
        with self.assertRaisesRegex(ValueError, "execution generation binding"):
            self.summarize()

    def test_execution_duplicate_artifact_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        self.change_execution(generation, lambda value: value["artifacts"].append(value["artifacts"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate or reused"):
            self.summarize()

    def test_hardlinked_prepared_response_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        linked = self.suite / "responses/hardlink.md"
        source = self.suite / "public/reconcile/package/SKILL.md"
        os.link(source, linked)
        generation["response"] = {"path": "responses/hardlink.md", "sha256": file_hash(linked)}
        with self.assertRaisesRegex(ValueError, "aliases prepared"):
            self.summarize()

    def test_prepared_execution_artifact_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        source = "public/reconcile/sources/statement.txt"
        self.change_execution(generation, lambda value: value.update(artifacts=[{"path": source, "sha256": file_hash(self.suite / source)}]))
        with self.assertRaisesRegex(ValueError, "reuse prepared"):
            self.summarize()

    def test_review_stale_response_binding_rejected(self):
        self.prepare()
        _, review = self.observe()
        review["response_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "review generation binding"):
            self.summarize()

    def test_self_review_rejected(self):
        self.prepare()
        generation, review = self.observe()
        review["reviewer_id"] = generation["generator_id"]
        with self.assertRaisesRegex(ValueError, "reviewer must differ"):
            self.summarize()

    def test_invented_quote_rejected(self):
        self.prepare()
        _, review = self.observe()
        review["criteria"][0]["quote"] = "This was never written"
        with self.assertRaisesRegex(ValueError, "exact response quote"):
            self.summarize()

    def test_missing_criterion_cannot_pass(self):
        self.prepare()
        _, review = self.observe()
        review["criteria"].pop()
        with self.assertRaisesRegex(ValueError, "criterion coverage"):
            self.summarize()

    def test_failed_criterion_cannot_be_overridden(self):
        self.prepare()
        _, review = self.observe()
        review["criteria"][0]["outcome"] = "fail"
        with self.assertRaisesRegex(ValueError, "contradicts"):
            self.summarize()

    def test_duplicate_generation_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        self.generations["records"].append(copy.deepcopy(generation))
        with self.assertRaisesRegex(ValueError, "duplicate case"):
            self.summarize()

    def test_review_without_generation_rejected(self):
        self.prepare()
        self.observe()
        self.generations["records"].clear()
        with self.assertRaisesRegex(ValueError, "no generation"):
            self.summarize()

    def test_unknown_case_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        generation["case_id"] = "unknown"
        with self.assertRaisesRegex(ValueError, "unknown or duplicate"):
            self.summarize()

    def test_path_alias_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        generation["response"]["path"] = "responses//reconcile.md"
        with self.assertRaisesRegex(ValueError, "invalid artifact"):
            self.summarize()

    def test_cross_case_hardlink_rejected(self):
        self.prepare()
        self.observe()
        generation, _ = self.observe("engine")
        second = self.suite / generation["response"]["path"]
        second.unlink()
        os.link(self.suite / "responses/reconcile.md", second)
        with self.assertRaisesRegex(ValueError, "alias reused across cases"):
            self.summarize()

    def test_source_snapshot_remains_valid_when_repository_changes(self):
        suite = self.prepare()
        self.write(self.root / "docs/asset-management/behavioral/sources/statement.txt", "Later revision\n")
        self.write(self.root / "skills/asset-management/test-reviewer/SKILL.md", "Later package revision\n")
        self.assertEqual(behavior.validate_suite(self.suite), suite)

    def test_removed_source_rejected(self):
        (self.root / "docs/asset-management/behavioral/sources/statement.txt").unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            self.prepare()

    def test_unlisted_source_digest_rejected_after_reseal(self):
        self.prepare()
        suite = load_json(self.suite / "suite.json")
        suite["source_files"]["reconcile"]["sources/extra.txt"] = "0" * 64
        self.write_json(self.suite / "suite.json", suite)
        self.reseal()
        with self.assertRaisesRegex(ValueError, "source inventory mismatch"):
            self.summarize()

    def test_unknown_native_execution_field_rejected(self):
        self.prepare()
        generation, _ = self.observe()
        self.change_execution(generation, lambda value: value.update(deployment_authorized=True))
        with self.assertRaisesRegex(ValueError, "execution record fields"):
            self.summarize()

    def test_changed_suite_rejects_old_generation_and_review_packets(self):
        self.prepare()
        self.observe()
        self.write(self.root / "docs/asset-management/behavioral/sources/statement.txt", "Revised statement assets 120\n")
        config = copy.deepcopy(self.config)
        config["cases"][0]["prompt"] = "Different prompt with the same identifier."
        config["cases"][0]["criteria"][0]["expected"] = "Different private criterion with the same identifier."
        self.write_json(self.root / behavior.DEFAULT_CASES, config)
        newer = self.base / "newer-suite"
        behavior.prepare_suite(self.root, newer)
        for name in ("responses", "native", "execution"):
            shutil.copytree(self.suite / name, newer / name)
        with self.assertRaisesRegex(ValueError, "packet suite binding"):
            behavior.summarize_suite(newer, self.generations, self.reviews, self.output)

    def test_execution_cannot_be_rebound_by_packet_update(self):
        self.prepare()
        generation, _ = self.observe()
        self.change_execution(generation, lambda value: value.update(suite_sha256="0" * 64))
        with self.assertRaisesRegex(ValueError, "execution suite binding"):
            self.summarize()

    def test_review_packet_suite_mismatch_rejected(self):
        self.prepare()
        self.observe()
        self.reviews["suite_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "packet suite binding"):
            self.summarize()

    def test_updated_native_evidence_invalidates_prior_review(self):
        self.prepare()
        generation, _ = self.observe()
        native = self.ref("native/reconcile.json", '{"assets":120,"liabilities":10}\n')
        self.change_execution(generation, lambda value: value.update(artifacts=[native]))
        with self.assertRaisesRegex(ValueError, "review generation binding"):
            self.summarize()


if __name__ == "__main__":
    unittest.main()
