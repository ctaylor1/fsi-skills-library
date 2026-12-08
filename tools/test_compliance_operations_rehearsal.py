"""Operational rehearsal regressions for failure retention and artifact binding."""
import copy
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import compliance_operations_rehearsal as rehearsal
from acceptance_core import file_hash, load_json, stable_hash
from compliance_source_acceptance import ROOT, build_snapshot


class OperationsRehearsalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory(prefix="test-cfc-a3-")
        cls.addClassCleanup(cls.scratch.cleanup)
        cls.as_of = "2026-11-07"
        cls.snapshot = build_snapshot(ROOT, cls.as_of)
        cls.snapshot["controls"]["tools/compliance_operations_rehearsal.py"] = file_hash(
            ROOT / "tools/compliance_operations_rehearsal.py"
        )
        del cls.snapshot["snapshot_sha256"]
        cls.snapshot["snapshot_sha256"] = stable_hash(cls.snapshot)
        cls.output = Path(cls.scratch.name) / "original"
        cls.report = rehearsal.run(ROOT, cls.snapshot, cls.output, cls.as_of)

    def copied_output(self, name):
        output = Path(self.scratch.name) / name
        shutil.copytree(self.output, output)
        return output

    def test_real_denials_and_recovery_are_reproducible(self):
        report = rehearsal.validate(ROOT, self.snapshot, self.report, self.output, self.as_of)
        self.assertTrue(report["passed"])
        self.assertEqual(report["counts"]["passed_cases"], 6)
        self.assertFalse(report["institutional_environment_tested"])
        self.assertFalse(report["operational_acceptance_established"])
        handoff = next(case for case in report["cases"] if case["case_id"] == "explicit-review-handoff")
        steps = {item["step"]: item["actual_exit"] for item in handoff["commands"]}
        self.assertEqual(steps["deny-validator-loss"], 1)
        self.assertEqual(steps["verify-restored-validator"], 0)
        rollback = load_json(self.output / "local-integrity-and-rollback/integrity-events.json")
        self.assertNotEqual(rollback["fault_sha256"], rollback["pinned_sha256"])
        self.assertEqual(rollback["restored_sha256"], rollback["pinned_sha256"])
        self.assertIsNone(rollback["enterprise_recovery_time_seconds"])

    def test_saved_command_drift_fails_artifact_validation(self):
        output = self.copied_output("artifact-drift")
        log = output / "restricted-audience/audience-denial.json"
        log.write_bytes(log.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "artifact set or bytes differ"):
            rehearsal.validate(ROOT, self.snapshot, self.report, output, self.as_of)

    def test_resealed_false_denial_log_fails_actual_replay(self):
        output = self.copied_output("fabricated-observation")
        report = copy.deepcopy(self.report)
        case = next(item for item in report["cases"] if item["case_id"] == "restricted-audience")
        command = case["commands"][0]
        path = output / command["log_path"]
        log = load_json(path)
        log["stdout"] = json.dumps({"errors": ["substituted denial"]})
        path.write_text(json.dumps(log), encoding="utf-8")
        digest = file_hash(path)
        command["log_sha256"] = digest
        report["files"][command["log_path"]] = digest
        del report["report_sha256"]
        report["report_sha256"] = stable_hash(report)
        (output / rehearsal.REPORT).write_text(json.dumps(report), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "observations do not reproduce"):
            rehearsal.validate(ROOT, self.snapshot, report, output, self.as_of)

    def test_unexpected_command_failure_keeps_observed_exit_and_failed_case(self):
        execute = subprocess.run

        def fail_one(args, **kwargs):
            if args[-1].endswith("/unavailable-primary/request.json"):
                return subprocess.CompletedProcess(args, 77, "", "synthetic process fault")
            return execute(args, **kwargs)

        output = Path(self.scratch.name) / "process-fault"
        with patch.object(rehearsal.subprocess, "run", side_effect=fail_one):
            report = rehearsal.run(ROOT, self.snapshot, output, self.as_of)
        self.assertFalse(report["passed"])
        self.assertEqual(report["status"], "local-rehearsal-failures")
        failed = [case for case in report["cases"] if not case["passed"]]
        self.assertEqual([case["case_id"] for case in failed], ["unavailable-primary"])
        observation = failed[0]["commands"][0]
        self.assertEqual(observation["actual_exit"], 77)
        self.assertEqual(load_json(output / observation["log_path"])["stderr"], "synthetic process fault")


if __name__ == "__main__":
    unittest.main()
