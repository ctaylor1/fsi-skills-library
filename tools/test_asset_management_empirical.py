"""Synthetic regression checks; these are not an empirical institution study."""

from __future__ import annotations

import copy
import json
import os
import tempfile
import unittest
from pathlib import Path

import asset_management_empirical as am


class EmpiricalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.evidence = self.root / "evidence"
        self.evidence.mkdir()
        for name in ("fixture-one", "fixture-two"):
            package = self.root / "skills/asset-management" / name
            package.mkdir(parents=True)
            (package / "SKILL.md").write_text("Synthetic unit fixture: " + name)
        self.record = am.empty_record(self.root)
        self.record.update(study_id="synthetic-test", as_of="2026-01-01T13:00:00Z", source_kind="synthetic")
        self.record["scope"] = {key: "fixture-" + key for key in am.SCOPE_FIELDS}
        for name in (
            "protocol",
            "mapping",
            "criteria",
            "manifest",
            "inputs",
            "authority",
            "runtime",
            "session",
            "output-access",
        ):
            self.source(name, {"synthetic_fixture": name})
        self.record["protocol_evidence_id"] = "protocol"
        self.record["reviewers"] = [
            {
                "reviewer_id": "fixture-reviewer",
                "name": "Synthetic reviewer",
                "role": "Test-only role",
                "authority_evidence_id": "authority",
            }
        ]
        self.record["runtimes"] = [
            {
                "runtime_id": condition,
                "kind": "model" if condition == "assisted" else "manual",
                "name": "Synthetic runtime",
                "version": "fixture-v1",
                "model_identity": "synthetic-model" if condition == "assisted" else None,
                "model_version": "fixture-v1" if condition == "assisted" else None,
                "evidence_id": "runtime",
            }
            for condition in am.CONDITIONS
        ]
        self.plan = {
            **self.common_plan("performance"),
            "baseline_method": "Synthetic manual fixture",
            "runtime_ids": {condition: condition for condition in am.CONDITIONS},
            "eligible_items": ["item-a", "item-b", "item-c"],
            "review_stage": "first-draft",
            "currency": "USD",
            "cost_basis": "billed",
        }
        self.seal(self.plan)
        self.record["performance_plans"] = [self.plan]
        self.record["performance_runs"] = [self.make_run(condition) for condition in am.CONDITIONS]
        self.access = {
            **self.common_plan("access"),
            "output_evidence_id": "output-access",
            "environment": {key: "fixture-" + key for key in am.ENVIRONMENT["properties"]},
            "tasks": [
                {
                    "task_id": "table-navigation",
                    "expected_behavior": "Read each synthetic data header and its associated value.",
                },
                {
                    "task_id": "keyboard-review",
                    "expected_behavior": "Reach every synthetic review control without a pointer.",
                },
            ],
        }
        self.seal(self.access)
        self.record["accessibility_plans"] = [self.access]
        self.record["accessibility_observations"] = [self.observation(task["task_id"]) for task in self.access["tasks"]]
        self.source(
            "session",
            {
                "schema_version": "asset-management-accessibility-session/1.0",
                "observations": [
                    {key: value for key, value in row.items() if key != "session_evidence_id"}
                    for row in self.record["accessibility_observations"]
                ],
            },
        )
        for run in self.record["performance_runs"]:
            self.timing_source(run)

    def source(self, name, value):
        path = self.evidence / (name + ".json")
        path.write_text(json.dumps(value))
        existing = next((row for row in self.record["evidence"] if row["evidence_id"] == name), None)
        row = {
            "evidence_id": name,
            "path": path.name,
            "sha256": am.file_hash(path),
            "locator": "Entire synthetic fixture",
        }
        if existing is None:
            self.record["evidence"].append(row)
        else:
            existing.update(row)
        return name

    def common_plan(self, name):
        return {
            "plan_id": name,
            "plan_sha256": "0" * 64,
            "case_id": name + "-case",
            "stage": "fixture-stage",
            "frozen_at": "2026-01-01T12:00:00Z",
            "packages": copy.deepcopy(self.record["packages"]),
            "mapping_evidence_id": "mapping",
            "input_evidence_ids": ["inputs"],
            "criteria_evidence_id": "criteria",
            "manifest_evidence_id": "manifest",
        }

    @staticmethod
    def seal(plan):
        plan["plan_sha256"] = am.plan_hash(plan)

    def reseal(self):
        self.seal(self.plan)
        for run in self.record["performance_runs"]:
            run["plan_sha256"] = self.plan["plan_sha256"]

    def timing_source(self, run):
        self.source(
            run["timing_evidence_id"],
            {
                "schema_version": "asset-management-timing-source/1.0",
                **{
                    key: run[key]
                    for key in (
                        "run_id",
                        "plan_id",
                        "plan_sha256",
                        "status",
                        "started_at",
                        "first_draft_at",
                        "review_finished_at",
                        "stopped_at",
                    )
                },
            },
        )

    def make_run(self, condition):
        run_id = condition + "-run"
        attempt = condition + "-attempt"
        for name in ("output-", "timing-", "attempt-", "review-"):
            self.source(name + condition, {"synthetic_fixture": name + condition})
        amounts = ["0.10", "0.20", "-0.01"] if condition == "baseline" else ["0.11"]
        charges = [
            {
                "charge_id": condition + "-charge-" + str(i),
                "attempt_ids": [attempt],
                "category": "provider",
                "currency": "USD",
                "basis": "billed",
                "amount": amount,
                "evidence_id": "charges-" + condition,
                "usage_evidence_id": None,
                "rate_evidence_id": None,
            }
            for i, amount in enumerate(amounts)
        ]
        self.source(
            "charges-" + condition,
            {
                "schema_version": "asset-management-cost-source/1.0",
                "charges": [
                    {key: value for key, value in row.items() if not key.endswith("evidence_id")} for row in charges
                ],
            },
        )
        self.source(
            "coverage-" + condition,
            {
                "schema_version": "asset-management-cost-coverage/1.0",
                "run_id": run_id,
                "complete": True,
                "attempt_ids": [attempt],
            },
        )
        return {
            "run_id": run_id,
            "plan_id": self.plan["plan_id"],
            "plan_sha256": self.plan["plan_sha256"],
            "condition": condition,
            "runtime_id": condition,
            "status": "completed",
            "input_evidence_ids": ["inputs"],
            "criteria_evidence_id": "criteria",
            "output_evidence_id": "output-" + condition,
            "timing_evidence_id": "timing-" + condition,
            "started_at": "2026-01-01T12:01:00Z",
            "first_draft_at": "2026-01-01T12:01:02.000002Z"
            if condition == "baseline"
            else "2026-01-01T07:01:01.000001-05:00",
            "review_finished_at": "2026-01-01T12:01:04.000004Z"
            if condition == "baseline"
            else "2026-01-01T12:01:03.000003Z",
            "stopped_at": "2026-01-01T12:01:05Z",
            "attempts": [
                {
                    "attempt_id": attempt,
                    "request_id": condition + "-request",
                    "status": "completed",
                    "evidence_id": "attempt-" + condition,
                }
            ],
            "tokens": {"input": None, "output": None, "evidence_id": None},
            "cost_coverage": {"complete": True, "evidence_id": "coverage-" + condition},
            "costs": charges,
            "review": {
                "assessment_id": condition + "-assessment",
                "reviewer_id": "fixture-reviewer",
                "output_evidence_id": "output-" + condition,
                "review_stage": "first-draft",
                "items": [
                    {
                        "item_id": item,
                        "reviewed": True,
                        "requires_correction": i < (2 if condition == "baseline" else 1),
                        "evidence_id": "review-" + condition,
                    }
                    for i, item in enumerate(self.plan["eligible_items"])
                ],
            },
        }

    def observation(self, task_id):
        return {
            "observation_id": task_id + "-observation",
            "plan_id": self.access["plan_id"],
            "plan_sha256": self.access["plan_sha256"],
            "task_id": task_id,
            "reviewer_id": "fixture-reviewer",
            "session_evidence_id": "session",
            "output_evidence_id": "output-access",
            "observed_at": "2026-01-01T12:30:00Z",
            "environment": copy.deepcopy(self.access["environment"]),
            "outcome": "passed",
            "observed_behavior": "Synthetic fixture only; no actual viewer or user was observed.",
        }

    def assess(self, record=None):
        return am.assess_record(self.root, self.evidence, self.record if record is None else record)

    def assigned(self, condition=0):
        return self.assess()["performance"][0]["assignments"][condition]

    def test_exact_pair_uses_all_cost_lines_and_fraction_denominator(self):
        report = self.assess()
        pair = report["performance"][0]
        self.assertTrue(pair["matched_pair"], pair)
        self.assertEqual(
            pair["assisted_minus_baseline"],
            {
                "first_draft_seconds": "-1.000001",
                "reviewed_packet_seconds": "-1.000001",
                "cost": "-0.18",
                "correction_rate_difference": {"numerator": -1, "denominator": 3},
            },
        )
        self.assertEqual(pair["assignments"][0]["cost"], "0.29")
        self.assertEqual(report["empirical_evidence"], "synthetic-only")
        self.assertEqual(report["institution_acceptance"], "not-established")
        self.assertFalse(report["deployment_authorized"])

    def test_empty_is_unknown_not_zero_measurements(self):
        result = self.assess(am.empty_record(self.root))
        self.assertEqual(result["empirical_evidence"], "not-observed")
        self.assertEqual(result["performance"], [])
        self.assertEqual(result["accessibility"], [])
        self.assertEqual(len(result["potential_plan_slots"]), 4)
        self.assertIn("neither mandatory evaluations", result["slot_interpretation"])

    def test_selected_inventory_and_multi_package_plan(self):
        selected = am.empty_record(self.root, ["fixture-two"])
        self.assertEqual([row["skill"] for row in selected["packages"]], ["fixture-two"])
        self.assertEqual(len(self.assess()["potential_plan_slots"]), 4)
        self.assertTrue(all(slot["mapped_plan_ids"] for slot in self.assess()["potential_plan_slots"]))
        for names in ([], ["fixture-one", "fixture-one"], ["missing"]):
            with self.assertRaises(ValueError):
                am.empty_record(self.root, names)

    def test_missing_expected_condition_is_retained(self):
        self.record["performance_runs"].pop()
        result = self.assess()["performance"][0]
        self.assertFalse(result["matched_pair"])
        self.assertEqual(result["assignments"][1]["status"], "missing")

    def test_conflicting_condition_is_not_best_run_selected(self):
        duplicate = copy.deepcopy(self.record["performance_runs"][1])
        duplicate["run_id"] = "retry-run"
        self.record["performance_runs"].append(duplicate)
        result = self.assess()["performance"][0]
        self.assertFalse(result["matched_pair"])
        self.assertEqual(result["assignments"][1]["status"], "conflicting")
        self.assertEqual(len(result["assignments"][1]["observations"]), 2)

    def test_all_noncompletion_states_are_censored_not_completed(self):
        original = copy.deepcopy(self.record)
        for status in ("failed", "cancelled", "timed-out", "unfinished"):
            with self.subTest(status=status):
                record = copy.deepcopy(original)
                record["performance_runs"][0].update(
                    status=status, first_draft_at=None, review_finished_at=None, review=None
                )
                self.timing_source(record["performance_runs"][0])
                record["evidence"] = copy.deepcopy(self.record["evidence"])
                row = self.assess(record)["performance"][0]["assignments"][0]
                self.assertEqual(row["elapsed_seconds"], "5")
                self.assertEqual(row["elapsed_kind"], "censored")
                self.assertIsNone(row["first_draft_seconds"])
                self.assertIsNone(row["reviewed_packet_seconds"])

    def test_invalid_or_future_timing_is_not_measured(self):
        for field, value in (
            ("started_at", "2026-01-01T11:59:59Z"),
            ("first_draft_at", "2026-01-01T12:01:06Z"),
            ("stopped_at", "2026-01-01T14:00:00Z"),
            ("review_finished_at", None),
            ("timing_evidence_id", "missing"),
            ("started_at", "2026-02-30T12:00:00Z"),
        ):
            with self.subTest(field=field, value=value):
                record = copy.deepcopy(self.record)
                record["performance_runs"][0][field] = value
                row = self.assess(record)["performance"][0]["assignments"][0]
                self.assertIsNone(row["first_draft_seconds"])
                self.assertIn("timing-or-chronology-unresolved", row["issues"])

    def test_plan_changed_after_assignment_cannot_match(self):
        self.plan["stage"] = "changed"
        self.assertIn("plan-hash-mismatch", self.assigned()["issues"])
        self.seal(self.plan)
        self.assertIn("run-plan-binding-mismatch", self.assigned()["issues"])

    def test_timing_source_must_match_supplied_timestamp(self):
        self.record["performance_runs"][0]["first_draft_at"] = "2026-01-01T12:01:01Z"
        self.assertIsNone(self.assigned()["first_draft_seconds"])
        self.assertIn("timing-or-chronology-unresolved", self.assigned()["issues"])

    def test_accessibility_source_must_match_supplied_behavior(self):
        self.record["accessibility_observations"][0]["observed_behavior"] = "Altered assertion"
        task = self.assess()["accessibility"][0]["tasks"][0]
        self.assertEqual(task["status"], "incomplete-or-unresolved")
        self.assertIn("session-source-mismatch", task["issues"])

    def test_case_stage_cannot_be_counted_twice(self):
        duplicate = copy.deepcopy(self.plan)
        duplicate["plan_id"] = "duplicate-case"
        self.seal(duplicate)
        self.record["performance_plans"].append(duplicate)
        self.assertIn("duplicate-case-stage-inventory", self.assigned()["issues"])

    def test_stale_package_tool_or_input_blocks_comparison(self):
        record = copy.deepcopy(self.record)
        record["tool_snapshot_sha256"] = "0" * 64
        self.assertFalse(self.assess(record)["performance"][0]["matched_pair"])
        (self.root / "skills/asset-management/fixture-one/SKILL.md").write_text("Changed package")
        self.assertIn("plan-package-binding-unresolved", self.assigned()["issues"])

    def test_input_and_criteria_must_match_exact_inventory(self):
        for field, value in (
            ("input_evidence_ids", ["criteria"]),
            ("input_evidence_ids", ["inputs", "inputs"]),
            ("criteria_evidence_id", "mapping"),
        ):
            record = copy.deepcopy(self.record)
            record["performance_runs"][0][field] = value
            self.assertIn(
                "run-input-or-criteria-mismatch", self.assess(record)["performance"][0]["assignments"][0]["issues"]
            )

    def test_missing_scope_or_unknown_runtime_is_not_invented(self):
        self.record["scope"]["institution"] = None
        self.assertIn("scope-unknown:institution", self.assigned()["issues"])
        self.record["scope"]["institution"] = "fixture-institution"
        self.record["runtimes"][1]["model_identity"] = None
        self.assertIn("runtime-binding-unresolved", self.assigned(1)["issues"])
        self.assertIsNone(self.assigned(1)["first_draft_seconds"])

    def test_partial_review_keeps_denominator_but_no_rate(self):
        self.record["performance_runs"][0]["review"]["items"].pop()
        row = self.assigned()
        self.assertEqual(
            row["corrections"], {"eligible_count": 3, "reviewed_count": 2, "correction_count": 2, "rate": None}
        )
        self.assertIsNone(row["reviewed_packet_seconds"])
        self.assertEqual(row["first_draft_seconds"], "2.000002")

    def test_false_unknown_and_duplicate_review_items_do_not_become_zero(self):
        for mutate in (
            lambda r: r["items"][0].update(reviewed=False),
            lambda r: r["items"][0].update(requires_correction=None),
            lambda r: r["items"].append(copy.deepcopy(r["items"][0])),
            lambda r: r.update(output_evidence_id="output-assisted"),
            lambda r: r.update(review_stage="revised"),
        ):
            record = copy.deepcopy(self.record)
            mutate(record["performance_runs"][0]["review"])
            self.assertIsNone(self.assess(record)["performance"][0]["assignments"][0]["corrections"]["rate"])

    def test_duplicate_global_attempt_request_charge_and_assessment_are_rejected(self):
        for kind in ("attempt", "request", "charge", "assessment"):
            with self.subTest(kind=kind):
                record = copy.deepcopy(self.record)
                baseline, assisted = record["performance_runs"]
                if kind in {"attempt", "request"}:
                    assisted["attempts"][0][kind + "_id"] = baseline["attempts"][0][kind + "_id"]
                elif kind == "charge":
                    assisted["costs"][0]["charge_id"] = baseline["costs"][0]["charge_id"]
                else:
                    assisted["review"]["assessment_id"] = baseline["review"]["assessment_id"]
                self.assertFalse(self.assess(record)["performance"][0]["matched_pair"])

    def test_unknown_cost_and_incomplete_coverage_are_not_zero(self):
        for field, value in (("amount", None), ("currency", "EUR"), ("evidence_id", "missing"), ("amount", "0.99")):
            record = copy.deepcopy(self.record)
            record["performance_runs"][0]["costs"][0][field] = value
            self.assertIsNone(self.assess(record)["performance"][0]["assignments"][0]["cost"])
        self.record["performance_runs"][0]["cost_coverage"]["complete"] = False
        self.assertIsNone(self.assigned()["cost"])

    def test_hash_bound_unrelated_cost_file_is_insufficient(self):
        self.record["performance_runs"][0]["costs"][0]["evidence_id"] = "criteria"
        self.assertIn("cost-source-mismatch", self.assigned()["issues"])

    def test_failed_attempt_cost_must_be_included(self):
        self.record["performance_runs"][0]["attempts"].append(
            {
                "attempt_id": "failed-retry",
                "request_id": "failed-request",
                "status": "failed",
                "evidence_id": "attempt-baseline",
            }
        )
        row = self.assigned()
        self.assertIn("attempt-cost-coverage-incomplete", row["issues"])
        self.assertIsNone(row["cost"])
        self.assertEqual(row["first_draft_seconds"], "2.000002")

    def test_completed_assignment_requires_consistent_attempts(self):
        self.record["performance_runs"][0]["attempts"][0]["status"] = "unfinished"
        self.assertIn("attempt-inventory-inconsistent", self.assigned()["issues"])

    def estimated(self):
        self.plan["cost_basis"] = "estimated"
        self.reseal()
        run = self.record["performance_runs"][1]
        charge = run["costs"][0]
        charge.update(basis="estimated", usage_evidence_id="usage", rate_evidence_id="rate")
        self.source(
            "charges-assisted",
            {
                "schema_version": "asset-management-cost-source/1.0",
                "charges": [{key: value for key, value in charge.items() if not key.endswith("evidence_id")}],
            },
        )
        self.source(
            "usage",
            {
                "schema_version": "asset-management-cost-usage/1.0",
                "charge_id": charge["charge_id"],
                "quantity": "11",
                "unit": "fixture-unit",
            },
        )
        self.source(
            "rate",
            {
                "schema_version": "asset-management-cost-rate/1.0",
                "charge_id": charge["charge_id"],
                "amount_per_unit": "0.01",
                "unit": "fixture-unit",
                "currency": "USD",
            },
        )

    def test_estimated_cost_requires_exact_usage_rate_arithmetic(self):
        self.estimated()
        self.assertEqual(self.assigned(1)["cost"], "0.11")
        self.source(
            "rate",
            {
                "schema_version": "asset-management-cost-rate/1.0",
                "charge_id": "assisted-charge-0",
                "amount_per_unit": "0.02",
                "unit": "fixture-unit",
                "currency": "USD",
            },
        )
        self.assertIsNone(self.assigned(1)["cost"])

    def test_estimated_cost_requires_rate_and_usage_sources(self):
        self.estimated()
        self.record["performance_runs"][1]["costs"][0]["rate_evidence_id"] = None
        self.assertIsNone(self.assigned(1)["cost"])

    def test_unknown_tokens_stay_null_and_known_tokens_require_source_equality(self):
        self.assertEqual(self.assigned()["tokens"], {"input": None, "output": None})
        self.record["performance_runs"][0]["tokens"] = {"input": 11, "output": 7, "evidence_id": "token-source"}
        self.source(
            "token-source",
            {"schema_version": "asset-management-token-source/1.0", "run_id": "baseline-run", "input": 11, "output": 7},
        )
        self.assertEqual(self.assigned()["tokens"], {"input": 11, "output": 7})
        self.record["performance_runs"][0]["tokens"]["input"] = 12
        self.assertIn("token-evidence-unresolved", self.assigned()["issues"])
        self.assertIsNone(self.assigned()["tokens"]["input"])

    def test_accessibility_pass_is_only_supplied_unverified_observation(self):
        tasks = self.assess()["accessibility"][0]["tasks"]
        self.assertTrue(all(task["status"] == "supplied-pass-unverified" for task in tasks))
        self.assertFalse(self.assess()["action_taken"])

    def test_missing_accessibility_task_and_viewer_not_text_pass(self):
        self.record["accessibility_observations"].pop()
        self.access["environment"]["viewer_version"] = None
        self.seal(self.access)
        tasks = self.assess()["accessibility"][0]["tasks"]
        self.assertTrue(all(task["status"] == "incomplete-or-unresolved" for task in tasks))
        self.assertIn("task-observation-coverage-unresolved", tasks[1]["issues"])

    def test_accessibility_environment_session_and_clock_are_bound(self):
        for field, value in (
            ("session_evidence_id", "missing"),
            ("output_evidence_id", "inputs"),
            ("plan_sha256", "0" * 64),
            ("observed_at", "2026-01-01T11:00:00Z"),
        ):
            record = copy.deepcopy(self.record)
            record["accessibility_observations"][0][field] = value
            self.assertEqual(self.assess(record)["accessibility"][0]["tasks"][0]["status"], "incomplete-or-unresolved")
        self.record["accessibility_observations"][0]["environment"]["viewer"] = "Different fixture viewer"
        self.assertEqual(self.assess()["accessibility"][0]["tasks"][0]["status"], "incomplete-or-unresolved")

    def test_accessibility_failure_cannot_be_erased_by_later_pass(self):
        failed = copy.deepcopy(self.record["accessibility_observations"][0])
        failed.update(observation_id="earlier-failure", outcome="failed")
        self.record["accessibility_observations"].append(failed)
        task = self.assess()["accessibility"][0]["tasks"][0]
        self.assertEqual(task["status"], "recorded-failure")
        self.assertEqual(len(task["observations"]), 2)
        self.assertIn("task-observation-coverage-unresolved", task["issues"])

    def test_orphan_and_out_of_inventory_observations_are_preserved(self):
        self.record["performance_runs"][0]["plan_id"] = "orphan-plan"
        self.record["accessibility_observations"][0]["task_id"] = "unexpected-task"
        self.record["accessibility_observations"][1]["plan_id"] = "orphan-plan"
        result = self.assess()
        self.assertEqual(len(result["orphan_performance_runs"]), 1)
        self.assertEqual(len(result["orphan_accessibility_observations"]), 1)
        self.assertIn("observation-outside-task-inventory", result["accessibility"][0]["issues"])

    def test_unverified_institutional_assertions_never_authorize(self):
        self.record["source_kind"] = "institutional"
        result = self.assess()
        self.assertEqual(result["empirical_evidence"], "supplied-observations-unverified")
        self.assertEqual(result["institution_acceptance"], "not-established")
        self.assertFalse(result["deployment_authorized"])

    def test_unknown_source_kind_cannot_support_matched_pair(self):
        self.record["source_kind"] = "unknown"
        result = self.assess()
        self.assertEqual(result["empirical_evidence"], "source-kind-unknown")
        self.assertFalse(result["performance"][0]["matched_pair"])

    def test_changed_evidence_and_path_escape_fail_closed(self):
        (self.evidence / "inputs.json").write_text("Changed")
        self.assertIn("planned-input-evidence-unresolved", self.assigned()["issues"])
        self.record["evidence"][0]["path"] = "../outside.json"
        self.assertIn("protocol-evidence-unresolved", self.assess()["context_issues"])

    def test_symlink_and_hardlink_aliases_are_not_independent_evidence(self):
        original = self.evidence / "protocol.json"
        alias = self.evidence / "alias.json"
        os.link(original, alias)
        self.record["evidence"].append({**self.record["evidence"][0], "evidence_id": "alias", "path": alias.name})
        self.assertEqual(self.assess()["evidence"][0]["status"], "evidence-file-alias")
        alias.unlink()
        alias.symlink_to(original)
        self.assertEqual(self.assess()["evidence"][-1]["status"], "file-binding-unresolved")

    def test_duplicate_top_level_identity_fails(self):
        for collection in (
            "packages",
            "evidence",
            "reviewers",
            "runtimes",
            "performance_runs",
            "performance_plans",
            "accessibility_observations",
        ):
            record = copy.deepcopy(self.record)
            record[collection].append(copy.deepcopy(record[collection][0]))
            with self.subTest(collection=collection), self.assertRaises(ValueError):
                self.assess(record)

    def test_schema_rejects_float_boolean_count_and_extra_fields(self):
        for value in (1.0, True):
            record = copy.deepcopy(self.record)
            record["performance_runs"][0]["tokens"]["input"] = value
            with self.assertRaises(ValueError):
                self.assess(record)
        self.record["unplanned_field"] = "value"
        with self.assertRaises(ValueError):
            self.assess()

    def test_parser_rejects_duplicate_keys_and_nonfinite_values(self):
        path = self.evidence / "invalid.json"
        for body in ('{"one": 1, "one": 2}', '{"one": NaN}', '{"one": Infinity}'):
            path.write_text(body)
            with self.assertRaises(ValueError):
                am.load_json(path)

    def test_save_readback_preserves_original_and_prevents_overwrite(self):
        record_path = self.evidence / "record.json"
        am.write_json(record_path, self.record)
        output = self.root / "assessment"
        result = am.save_assessment(self.root, record_path, output)
        self.assertEqual(am.load_json(output / "record.json"), self.record)
        self.assertEqual(am.load_json(output / "assessment.json"), result)
        self.assertEqual((output / "report.md").read_text(), am.render_report(result))
        with self.assertRaises(ValueError):
            am.save_assessment(self.root, record_path, output)
        with self.assertRaises(FileExistsError):
            am.write_json(record_path, self.record)


if __name__ == "__main__":
    unittest.main()
