"""Synthetic checks of evidence binding and empirical arithmetic, not real sessions."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from acceptance_core import file_hash, package_snapshot
from insurance_empirical_lib import assess_record
from insurance_empirical_metrics import evaluate_performance


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("health-utilization-review-packager", "health-claim-payment-reviewer")
TASKS = ("headings", "tables", "evidence-navigation", "conclusions-gaps")
SCOPE = ("institution", "environment", "market", "program", "product", "jurisdiction", "method")
EVALUATIONS = [f"{skill}/{kind}" for skill in SKILLS for kind in ("planned-accessibility", "planned-latency-cost")]
PROOFS = (
    "protocol",
    "input",
    "criteria",
    "manifest",
    "authority",
    "timing",
    "output",
    "coverage",
    "cost",
    "usage",
    "rate",
    "review",
    "session",
)


def synthetic_record(root: Path, evidence: Path) -> dict:
    """Build a fully declared fictional example; its sources assert no real testing."""
    packages = []
    for index, skill in enumerate(SKILLS):
        directory = root / "skills/insurance" / skill
        directory.mkdir(parents=True)
        (directory / "SKILL.md").write_text(f"# Synthetic package {index}\nNot professional acceptance.\n")
        packages.append(
            {
                "snapshot_id": f"snapshot-{index}",
                "skill": skill,
                "content_sha256": package_snapshot(directory)["content_sha256"],
            }
        )
    evidence.mkdir(parents=True)
    bindings = []
    for label in PROOFS:
        path = evidence / f"{label}.txt"
        path.write_text(
            f"SYNTHETIC TEST ONLY\nFictional {label} evidence for arithmetic and binding tests. No actual tester session or institutional review occurred.\n"
        )
        bindings.append(
            {
                "evidence_id": label,
                "path": path.name,
                "sha256": file_hash(path),
                "locator": "Synthetic test declaration, lines 1-2",
            }
        )
    record = {
        "schema_version": "insurance-empirical-observations/1.0",
        "run_id": "synthetic-run",
        "evidence_kind": "synthetic",
        "scope": {field: "Synthetic " + field for field in SCOPE},
        "protocol_evidence_id": "protocol",
        "declared_evaluations": EVALUATIONS,
        "packages": packages,
        "reviewers": [
            {
                "reviewer_id": "reviewer",
                "name": "Synthetic reviewer",
                "role": "Fictional test role",
                "authority_evidence_id": "authority",
            }
        ],
        "evidence": bindings,
        "performance_plans": [],
        "performance_runs": [],
        "accessibility_plans": [],
        "accessibility_observations": [],
    }
    for index, skill in enumerate(SKILLS):
        plan_id = f"performance-{index}"
        record["performance_plans"].append(
            {
                "plan_id": plan_id,
                "evaluation_id": f"{skill}/planned-latency-cost",
                "snapshot_id": f"snapshot-{index}",
                "pairing_key": "same-short-case-id",
                "comparison_stage": "initial",
                "review_stage": "first-draft",
                "baseline_method": "Fictional logged manual baseline",
                "input_evidence_ids": ["input"],
                "criteria_evidence_id": "criteria",
                "manifest_evidence_id": "manifest",
                "eligible_items": [{"item_id": f"item-{n}", "evidence_id": "criteria"} for n in range(3)],
                "currency": "USD",
                "cost_basis": "billed",
            }
        )
        for condition in ("baseline", "assisted"):
            rid = f"run-{index}-{condition}"
            attempt_id = rid + "-attempt"
            costs = ["1.50"] if condition == "baseline" else ["0.10", "0.20"]
            record["performance_runs"].append(
                {
                    "case_run_id": rid,
                    "plan_id": plan_id,
                    "condition": condition,
                    "status": "completed",
                    "input_evidence_ids": ["input"],
                    "criteria_evidence_id": "criteria",
                    "output_evidence_id": "output",
                    "timing_evidence_id": "timing",
                    "started_at": "2026-11-05T10:00:00.000001Z",
                    "first_draft_saved_at": "2026-11-05T05:00:01.000003-05:00",
                    "review_completed_at": "2026-11-05T10:00:02.000004+00:00",
                    "stopped_at": "2026-11-05T10:00:02.000004Z",
                    "attempts": [
                        {
                            "attempt_id": attempt_id,
                            "request_id": rid + "-request",
                            "status": "completed",
                            "evidence_id": "timing",
                        }
                    ],
                    "cost_coverage": {"complete": True, "evidence_id": "coverage"},
                    "costs": [
                        {
                            "cost_id": rid + f"-cost-{n}",
                            "charge_id": rid + f"-charge-{n}",
                            "attempt_ids": [attempt_id],
                            "category": "provider",
                            "basis": "billed",
                            "amount": amount,
                            "currency": "USD",
                            "evidence_id": "cost",
                            "usage_evidence_id": None,
                            "rate_evidence_id": None,
                        }
                        for n, amount in enumerate(costs)
                    ],
                    "review": {
                        "assessment_id": rid + "-review",
                        "review_stage": "first-draft",
                        "reviewer_id": "reviewer",
                        "output_evidence_id": "output",
                        "items": [
                            {
                                "item_id": f"item-{n}",
                                "reviewed": True,
                                "requires_correction": n < (2 if condition == "baseline" else 1),
                                "evidence_id": "review",
                            }
                            for n in range(3)
                        ],
                    },
                }
            )
        access_id = f"accessibility-{index}"
        environment = {
            key: "Synthetic " + key
            for key in (
                "os",
                "os_version",
                "viewer",
                "viewer_version",
                "assistive_technology",
                "assistive_technology_version",
                "configuration",
            )
        }
        environment["environment_id"] = f"environment-{index}"
        record["accessibility_plans"].append(
            {
                "plan_id": access_id,
                "evaluation_id": f"{skill}/planned-accessibility",
                "snapshot_id": f"snapshot-{index}",
                "case_id": "same-short-case-id",
                "stage": "initial",
                "artifact_evidence_id": "output",
                "manifest_evidence_id": "manifest",
                "environment": environment,
                "required_task_ids": list(TASKS),
            }
        )
        for task in TASKS:
            record["accessibility_observations"].append(
                {
                    "observation_id": f"observation-{index}-{task}",
                    "plan_id": access_id,
                    "task_id": task,
                    "environment_id": environment["environment_id"],
                    "artifact_evidence_id": "output",
                    "reviewer_id": "reviewer",
                    "observed_at": "2026-11-05T10:05:00Z",
                    "expected_behavior": "Fictional task behavior",
                    "observed_behavior": "Synthetic passing assertion, not an actual session",
                    "outcome": "pass",
                    "session_evidence_id": "session",
                }
            )
    return record


class EmpiricalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="insurance-empirical-test-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / "repository"
        self.evidence = self.base / "sources"
        self.record = synthetic_record(self.repo, self.evidence)

    def assess(self):
        return assess_record(self.record, self.evidence, self.repo)

    def metrics(self, missing=(), context=()):
        return evaluate_performance(
            self.record, set(PROOFS) - set(missing), {"snapshot-0", "snapshot-1"}, {"reviewer"}, list(context)
        )

    def assignment(self, result=None, index=0, condition="assisted"):
        result = result if result is not None else self.metrics()
        return next(a for a in result["plans"][index]["assignments"] if a["condition"] == condition)

    def observation(self, condition="assisted", index=0):
        return next(
            r
            for r in self.record["performance_runs"]
            if r["plan_id"] == f"performance-{index}" and r["condition"] == condition
        )

    def access(self, result, index=0, task="headings"):
        return next(t for t in result["accessibility"]["plans"][index]["tasks"] if t["task_id"] == task)

    def test_complete_synthetic_record_never_grants_acceptance(self):
        result = self.assess()
        self.assertEqual(result["institution_acceptance"], "not-established")
        self.assertEqual(result["empirical_acceptance"], "not-established")
        self.assertFalse(result["reviewer_identity_authenticated"])
        self.assertFalse(result["deployment_authorized"])
        self.assertFalse(result["action_taken"])
        self.assertEqual(result["source_record"], self.record)
        self.assertEqual(len(result["evaluations"]), 4)
        self.assertEqual({r["status"] for r in result["evaluations"]}, {"synthetic-only"})

    def test_complete_institutional_assertions_still_unverified(self):
        self.record["evidence_kind"] = "institutional"
        result = self.assess()
        self.assertEqual({r["status"] for r in result["evaluations"]}, {"supplied-observations-unverified"})
        self.assertEqual(result["source_authentication"], "not-performed")
        self.assertEqual(result["institution_acceptance"], "not-established")
        self.assertEqual(result["empirical_acceptance"], "not-established")
        self.assertFalse(result["reviewer_identity_authenticated"])
        self.assertFalse(result["deployment_authorized"])
        self.assertFalse(result["action_taken"])

    def test_empty_record_reports_missing_not_zero_metrics(self):
        for key, value in list(self.record.items()):
            if isinstance(value, list) and key != "declared_evaluations":
                self.record[key] = []
        self.record.update(
            run_id=None, protocol_evidence_id=None, evidence_kind="unknown", scope={k: None for k in SCOPE}
        )
        result = self.assess()
        self.assertEqual({r["status"] for r in result["evaluations"]}, {"not-supplied"})
        self.assertEqual(result["performance"]["plans"], [])
        self.assertIsNone(result["performance"]["assigned_count"])
        self.assertIsNone(result["performance"]["observed_count"])

    def test_offsets_and_microseconds_are_exact(self):
        row = self.assignment()
        self.assertEqual(row["first_draft_seconds"], "1.000002")
        self.assertEqual(row["reviewed_packet_seconds"], "2.000003")

    def test_decimal_sum_and_correction_fraction_are_exact(self):
        row = self.assignment()
        self.assertEqual(row["cost_total"], "0.3")
        self.assertEqual(row["correction_rate"], {"numerator": 1, "denominator": 3})
        comparison = self.metrics()["plans"][0]["comparison"]
        self.assertEqual(comparison["cost_difference"], "-1.2")
        self.assertEqual(comparison["correction_rate_difference"], {"numerator": -1, "denominator": 3})

    def test_large_decimal_and_credit_do_not_round(self):
        costs = self.observation()["costs"]
        costs[0]["amount"] = "9999999999999999999999999999999999999999.123456789123456789"
        costs[1]["amount"] = "-9999999999999999999999999999999999999999.123456789123456788"
        self.assertEqual(self.assignment()["cost_total"], "0.000000000000000001")

    def test_exponents_and_excess_decimal_precision_do_not_round_into_costs(self):
        for amount in ("1e2", "0.0000000000000000001", "9" * 81):
            with self.subTest(amount=amount):
                self.observation()["costs"][0]["amount"] = amount
                self.assertIsNone(self.assignment()["cost_total"])

    def test_absent_or_incomplete_cost_coverage_withholds_total(self):
        for value in (None, False):
            with self.subTest(value=value):
                self.observation()["cost_coverage"]["complete"] = value
                self.assertIsNone(self.assignment()["cost_total"])
                self.assertEqual(self.assignment()["first_draft_seconds"], "1.000002")

    def test_empty_cost_list_needs_explicit_supported_coverage(self):
        self.observation()["costs"] = []
        self.assertEqual(self.assignment()["cost_total"], "0")
        self.observation()["cost_coverage"]["evidence_id"] = None
        self.assertIsNone(self.assignment()["cost_total"])

    def test_unknown_amount_is_not_zero(self):
        self.observation()["costs"][0]["amount"] = None
        self.assertIsNone(self.assignment()["cost_total"])

    def test_mixed_currency_or_basis_withholds_total(self):
        for field, value in (("currency", "EUR"), ("basis", "estimated")):
            with self.subTest(field=field):
                original = self.observation()["costs"][0][field]
                self.observation()["costs"][0][field] = value
                self.assertIsNone(self.assignment()["cost_total"])
                self.observation()["costs"][0][field] = original

    def test_estimated_cost_requires_usage_and_rate_evidence(self):
        self.record["performance_plans"][0]["cost_basis"] = "estimated"
        for run in self.record["performance_runs"][:2]:
            for cost in run["costs"]:
                cost.update(basis="estimated", usage_evidence_id="usage", rate_evidence_id="rate")
        self.assertEqual(self.assignment()["cost_total"], "0.3")
        self.assertIsNone(self.assignment(self.metrics(missing={"rate"}))["cost_total"])

    def test_duplicate_charge_identity_withholds_both_runs(self):
        self.observation()["costs"][0]["charge_id"] = self.observation("baseline")["costs"][0]["charge_id"]
        result = self.metrics()
        self.assertIsNone(self.assignment(result)["cost_total"])
        self.assertIsNone(self.assignment(result, condition="baseline")["cost_total"])

    def test_duplicate_request_identity_is_not_a_new_attempt(self):
        self.observation()["attempts"][0]["request_id"] = self.observation("baseline")["attempts"][0]["request_id"]
        result = self.metrics()
        self.assertIsNone(self.assignment(result)["cost_total"])
        self.assertFalse(result["plans"][0]["matched_pair"])

    def test_duplicate_plan_pair_identity_cannot_create_replication(self):
        duplicate = copy.deepcopy(self.record["performance_plans"][0])
        duplicate["plan_id"] = "duplicate-plan"
        self.record["performance_plans"].append(duplicate)
        result = self.metrics()
        self.assertFalse(result["plans"][0]["matched_pair"])
        self.assertTrue(result["plans"][0]["issues"])

    def test_cost_attempt_cannot_belong_to_other_run(self):
        self.observation()["costs"][0]["attempt_ids"] = [self.observation("baseline")["attempts"][0]["attempt_id"]]
        self.assertIsNone(self.assignment()["cost_total"])

    def test_missing_assignment_remains_in_denominator(self):
        self.record["performance_runs"].remove(self.observation())
        result = self.metrics()
        self.assertEqual(result["assigned_count"], 4)
        self.assertEqual(result["observed_count"], 3)
        self.assertEqual(self.assignment(result)["status"], "missing")
        self.assertFalse(result["plans"][0]["matched_pair"])

    def test_failed_run_retains_cost_but_not_completed_duration(self):
        self.observation().update(
            status="failed", first_draft_saved_at=None, review_completed_at=None, output_evidence_id=None, review=None
        )
        self.observation()["attempts"][0]["status"] = "failed"
        row = self.assignment()
        self.assertEqual(row["status"], "failed")
        self.assertEqual(row["cost_total"], "0.3")
        self.assertIsNone(row["reviewed_packet_seconds"])
        self.assertIsNone(row["first_draft_seconds"])
        self.assertEqual(row["observed_elapsed_seconds"], "2.000003")

    def test_unfinished_censored_time_is_not_completed_time(self):
        self.observation().update(
            status="unfinished",
            first_draft_saved_at=None,
            review_completed_at=None,
            output_evidence_id=None,
            review=None,
            stopped_at="2026-11-05T10:00:05.000001Z",
        )
        row = self.assignment()
        self.assertEqual(row["observed_elapsed_seconds"], "5")
        self.assertIsNone(row["reviewed_packet_seconds"])
        self.assertFalse(self.metrics()["plans"][0]["matched_pair"])

    def test_invalid_chronology_withholds_durations(self):
        self.observation()["first_draft_saved_at"] = "2026-11-05T09:59:59Z"
        row = self.assignment()
        self.assertIsNone(row["first_draft_seconds"])
        self.assertIsNone(row["reviewed_packet_seconds"])

    def test_naive_timestamp_is_not_assumed_utc(self):
        self.observation()["started_at"] = "2026-11-05T10:00:00"
        self.assertIsNone(self.assignment()["first_draft_seconds"])

    def test_submicrosecond_timestamp_is_not_silently_truncated(self):
        self.observation()["first_draft_saved_at"] = "2026-11-05T10:00:01.0000001Z"
        self.assertIsNone(self.assignment()["first_draft_seconds"])

    def test_completed_run_without_supported_attempt_is_unresolved(self):
        self.observation()["attempts"] = []
        result = self.metrics()
        self.assertFalse(result["plans"][0]["matched_pair"])
        self.assertIsNone(self.assignment(result)["first_draft_seconds"])

    def test_completed_run_with_only_failed_attempts_is_unresolved(self):
        self.observation()["attempts"][0]["status"] = "failed"
        result = self.metrics()
        row = self.assignment(result)
        self.assertFalse(result["plans"][0]["matched_pair"])
        self.assertIsNone(row["first_draft_seconds"])
        self.assertIsNone(row["reviewed_packet_seconds"])
        self.assertIsNone(row["correction_rate"])

    def test_completed_run_with_unfinished_retry_is_unresolved(self):
        retry = copy.deepcopy(self.observation()["attempts"][0])
        retry.update(attempt_id="unfinished-attempt", request_id="unfinished-request", status="unfinished")
        self.observation()["attempts"].append(retry)
        result = self.metrics()
        self.assertFalse(result["plans"][0]["matched_pair"])
        self.assertIsNone(self.assignment(result)["first_draft_seconds"])
        self.assertIsNone(self.assignment(result)["reviewed_packet_seconds"])

    def test_failed_attempt_then_completed_retry_preserves_case_and_costs(self):
        run = self.observation()
        retry = copy.deepcopy(run["attempts"][0])
        retry.update(attempt_id="successful-retry", request_id="retry-request")
        run["attempts"][0]["status"] = "failed"
        run["attempts"].append(retry)
        run["costs"][1]["attempt_ids"] = [retry["attempt_id"]]
        result = self.metrics()
        row = self.assignment(result)
        self.assertTrue(result["plans"][0]["matched_pair"])
        self.assertEqual(result["assigned_count"], 4)
        self.assertEqual(result["observed_count"], 4)
        self.assertEqual(len(result["plans"][0]["assignments"]), 2)
        self.assertEqual(row["source_run_ids"], [run["case_run_id"]])
        self.assertEqual(row["cost_total"], "0.3")
        self.assertEqual(row["first_draft_seconds"], "1.000002")

    def test_unsupported_timing_source_withholds_clock_measure(self):
        self.assertIsNone(self.assignment(self.metrics(missing={"timing"}))["first_draft_seconds"])

    def test_unsupported_context_withholds_all_measures(self):
        row = self.assignment(self.metrics(context=["missing-scope"]))
        self.assertIsNone(row["first_draft_seconds"])
        self.assertIsNone(row["cost_total"])
        self.assertIsNone(row["correction_rate"])

    def test_observed_input_or_criteria_mismatch_prevents_pair(self):
        for field, value in (("input_evidence_ids", ["rate"]), ("criteria_evidence_id", "rate")):
            with self.subTest(field=field):
                original = self.observation()[field]
                self.observation()[field] = value
                result = self.metrics()
                self.assertFalse(result["plans"][0]["matched_pair"])
                self.assertIsNone(self.assignment(result)["first_draft_seconds"])
                self.observation()[field] = original

    def test_incomplete_correction_review_keeps_required_omission(self):
        self.observation()["review"]["items"].pop()
        row = self.assignment()
        self.assertEqual(row["eligible_item_count"], 3)
        self.assertEqual(row["reviewed_item_count"], 2)
        self.assertIsNone(row["correction_rate"])

    def test_unreviewed_item_is_not_zero_corrections(self):
        self.observation()["review"]["items"][0].update(reviewed=False, requires_correction=None)
        self.assertIsNone(self.assignment()["correction_rate"])

    def test_reviewed_item_with_unknown_correction_need_withholds_rate(self):
        self.observation()["review"]["items"][0]["requires_correction"] = None
        self.assertIsNone(self.assignment()["correction_rate"])

    def test_duplicate_or_out_of_plan_item_cannot_inflate_denominator(self):
        for item in (
            copy.deepcopy(self.observation()["review"]["items"][0]),
            {"item_id": "not-eligible", "reviewed": True, "requires_correction": False, "evidence_id": "review"},
        ):
            with self.subTest(item_id=item["item_id"]):
                self.observation()["review"]["items"].append(item)
                self.assertIsNone(self.assignment()["correction_rate"])
                self.observation()["review"]["items"].pop()

    def test_empty_eligible_set_does_not_produce_zero_rate(self):
        self.record["performance_plans"][0]["eligible_items"] = []
        for run in self.record["performance_runs"][:2]:
            run["review"]["items"] = []
        self.assertIsNone(self.assignment()["correction_rate"])

    def test_review_stage_or_output_mismatch_withholds_rate(self):
        for field, value in (("review_stage", "revised"), ("output_evidence_id", "rate")):
            with self.subTest(field=field):
                original = self.observation()["review"][field]
                self.observation()["review"][field] = value
                self.assertIsNone(self.assignment()["correction_rate"])
                self.observation()["review"][field] = original

    def test_missing_reviewer_authority_withholds_correction_rate(self):
        result = evaluate_performance(self.record, set(PROOFS), {"snapshot-0", "snapshot-1"}, set(), [])
        self.assertIsNone(self.assignment(result)["correction_rate"])

    def test_changed_package_withholds_its_dependent_measures(self):
        path = self.repo / "skills/insurance" / SKILLS[0] / "SKILL.md"
        path.write_text(path.read_text() + "Changed implementation\n")
        result = self.assess()
        self.assertIsNone(self.assignment(result["performance"])["cost_total"])
        self.assertIsNone(self.assignment(result["performance"])["first_draft_seconds"])

    def test_changed_source_file_is_not_a_valid_binding(self):
        (self.evidence / "protocol.txt").write_text("Changed synthetic evidence\n")
        self.assertIsNone(self.assignment(self.assess()["performance"])["cost_total"])

    def test_missing_source_file_stays_unresolved(self):
        (self.evidence / "timing.txt").unlink()
        self.assertIsNone(self.assignment(self.assess()["performance"])["first_draft_seconds"])

    def test_unsafe_path_syntax_rejected_and_symlink_unresolved(self):
        original = self.record["evidence"][0]["path"]
        (self.base / "outside.txt").write_bytes((self.evidence / original).read_bytes())
        (self.evidence / "linked.txt").symlink_to(self.base / "outside.txt")
        for path in ("../outside.txt", str(self.base / "outside.txt")):
            with self.subTest(path=path):
                self.record["evidence"][0]["path"] = path
                with self.assertRaises(ValueError):
                    self.assess()
        self.record["evidence"][0]["path"] = "linked.txt"
        self.assertIsNone(self.assignment(self.assess()["performance"])["first_draft_seconds"])

    def test_accessibility_missing_task_is_not_complete(self):
        self.record["accessibility_observations"].pop(0)
        row = self.access(self.assess())
        self.assertEqual(row["status"], "missing")

    def test_accessibility_failure_not_erased_by_later_pass(self):
        failure = copy.deepcopy(self.record["accessibility_observations"][0])
        failure.update(
            observation_id="earlier-failure", outcome="fail", observed_behavior="Synthetic navigation failure"
        )
        self.record["accessibility_observations"].insert(0, failure)
        row = self.access(self.assess())
        self.assertEqual(row["status"], "recorded-failure")
        self.assertEqual(len(row["observations"]), 2)
        self.assertTrue(row["issues"])

    def test_accessibility_not_applicable_does_not_waive_task(self):
        self.record["accessibility_observations"][0]["outcome"] = "not-applicable"
        self.assertEqual(self.access(self.assess())["status"], "incomplete-or-unresolved")

    def test_accessibility_wrong_environment_or_artifact_is_unresolved(self):
        for field, value in (("environment_id", "wrong-environment"), ("artifact_evidence_id", "rate")):
            with self.subTest(field=field):
                original = self.record["accessibility_observations"][0][field]
                self.record["accessibility_observations"][0][field] = value
                self.assertEqual(self.access(self.assess())["status"], "incomplete-or-unresolved")
                self.record["accessibility_observations"][0][field] = original

    def test_accessibility_retest_keeps_initial_failure(self):
        self.record["accessibility_observations"][0]["outcome"] = "fail"
        new_plan = copy.deepcopy(self.record["accessibility_plans"][0])
        new_plan.update(plan_id="accessibility-retest", stage="retest-1")
        self.record["accessibility_plans"].append(new_plan)
        for row in copy.deepcopy(self.record["accessibility_observations"][:4]):
            row.update(plan_id=new_plan["plan_id"], observation_id="retest-" + row["task_id"], outcome="pass")
            self.record["accessibility_observations"].append(row)
        result = self.assess()
        self.assertEqual(self.access(result)["status"], "recorded-failure")
        self.assertEqual(len(result["accessibility"]["plans"]), 3)

    def test_reused_environment_id_cannot_hide_configuration_change(self):
        new_plan = copy.deepcopy(self.record["accessibility_plans"][0])
        new_plan.update(plan_id="accessibility-retest", stage="retest-1")
        new_plan["environment"]["viewer_version"] = "Synthetic changed viewer version"
        self.record["accessibility_plans"].append(new_plan)
        for row in copy.deepcopy(self.record["accessibility_observations"][:4]):
            row.update(plan_id=new_plan["plan_id"], observation_id="retest-" + row["task_id"])
            self.record["accessibility_observations"].append(row)
        result = self.assess()
        for index in (0, 2):
            self.assertEqual(result["accessibility"]["plans"][index]["status"], "incomplete-or-unresolved")
            self.assertTrue(result["accessibility"]["plans"][index]["issues"])

    def test_required_accessibility_task_cannot_be_removed(self):
        self.record["accessibility_plans"][0]["required_task_ids"].remove("tables")
        with self.assertRaises(ValueError):
            self.assess()

    def test_unknown_schema_authority_field_and_float_rejected(self):
        mutations = [
            lambda r: r.update(schema_version="insurance-empirical-run/1.0"),
            lambda r: r.update(deployment_authorized=True),
            lambda r: r["performance_runs"][0]["costs"][0].update(amount=0.1),
        ]
        original = copy.deepcopy(self.record)
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                self.record = copy.deepcopy(original)
                mutate(self.record)
                with self.assertRaises(ValueError):
                    self.assess()

    def test_empty_unknown_duplicate_identifiers_rejected(self):
        original = copy.deepcopy(self.record)
        for mutate in (
            lambda r: r["packages"][0].update(snapshot_id=""),
            lambda r: r["reviewers"].append(copy.deepcopy(r["reviewers"][0])),
            lambda r: r["evidence"].append(copy.deepcopy(r["evidence"][0])),
        ):
            self.record = copy.deepcopy(original)
            mutate(self.record)
            with self.assertRaises(ValueError):
                self.assess()

    def test_removed_declared_evaluation_cannot_hide_missing_coverage(self):
        self.record["declared_evaluations"] = self.record["declared_evaluations"][:-1]
        with self.assertRaises(ValueError):
            self.assess()

    def test_package_cannot_borrow_other_skill_evaluation(self):
        self.record["performance_plans"][0]["evaluation_id"] = SKILLS[1] + "/planned-latency-cost"
        result = self.assess()
        self.assertFalse(result["performance"]["plans"][0]["matched_pair"])
        self.assertIsNone(self.assignment(result["performance"])["first_draft_seconds"])

    def cli(self, tool=None, output=None, record_path=None):
        source = record_path or self.evidence / "record.json"
        if record_path is None:
            source.write_text(json.dumps(self.record))
        destination = output or self.base / "report"
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env.pop("PYTHONHOME", None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        command = [
            sys.executable,
            "-B",
            "-S",
            str(tool or ROOT / "tools/check_insurance_empirical.py"),
            "--root",
            str(self.repo),
            "--record",
            str(source),
            "--output-directory",
            str(destination),
        ]
        return subprocess.run(command, cwd=self.base, env=env, text=True, capture_output=True, timeout=20), destination

    def test_cli_saves_readable_evidence_and_refuses_overwrite(self):
        result, output = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("assessment.json", "snapshot.json", "report.md", "completion.json"):
            self.assertTrue((output / name).is_file())
        report = json.loads((output / "assessment.json").read_text())
        self.assertEqual(report["source_record"], self.record)
        before = {p.name: p.read_bytes() for p in output.iterdir() if p.is_file()}
        repeat, _ = self.cli(output=output)
        self.assertNotEqual(repeat.returncode, 0)
        self.assertEqual(before, {p.name: p.read_bytes() for p in output.iterdir() if p.is_file()})

    def test_cli_duplicate_json_keys_are_rejected(self):
        path = self.evidence / "duplicate.json"
        text = json.dumps(self.record)
        path.write_text(text[:-1] + ', "run_id": "duplicate"}')
        result, output = self.cli(record_path=path)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(output.exists())

    def test_cli_report_keeps_orphan_failure_identifiers_and_statuses(self):
        orphan_run = copy.deepcopy(self.observation())
        orphan_run.update(case_run_id="orphan-failed-case", plan_id="absent-performance-plan", status="failed")
        orphan_run["attempts"] = []
        orphan_run["costs"] = []
        self.record["performance_runs"].append(orphan_run)
        orphan_access = copy.deepcopy(self.record["accessibility_observations"][0])
        orphan_access.update(
            observation_id="orphan-accessibility-failure", plan_id="absent-access-plan", outcome="fail"
        )
        self.record["accessibility_observations"].append(orphan_access)
        result, output = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        saved = json.loads((output / "assessment.json").read_text())
        self.assertIn(orphan_run, saved["source_record"]["performance_runs"])
        self.assertIn(orphan_access, saved["source_record"]["accessibility_observations"])
        report = (output / "report.md").read_text()
        for identifier, status in (("orphan-failed-case", "failed"), ("orphan-accessibility-failure", "fail")):
            lines = [line for line in report.splitlines() if identifier in line]
            self.assertTrue(lines, identifier)
            self.assertTrue(any(status in line for line in lines), identifier)

    def test_copied_tool_runs_without_repository_imports(self):
        tools = self.base / "isolated-tools"
        tools.mkdir()
        for name in (
            "check_insurance_empirical.py",
            "insurance_empirical_lib.py",
            "insurance_empirical_metrics.py",
            "acceptance_core.py",
        ):
            shutil.copy2(ROOT / "tools" / name, tools / name)
        result, output = self.cli(tool=tools / "check_insurance_empirical.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(json.loads((output / "assessment.json").read_text())["deployment_authorized"])


if __name__ == "__main__":
    unittest.main()
