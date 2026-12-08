"""Domain-neutral evidence schemas and preserved acceptance boundaries."""
from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

import acceptance_core as core


class ConfigurableReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="acceptance-core-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "evidence.txt").write_text("Synthetic observation; no real approval.\n")
        self.scope_fields = ("institution", "environment", "mandate", "method")
        self.scope = dict(zip(self.scope_fields, ("Test Firm", "offline", "M-1", "bounded-v1")))
        self.snapshot = {
            "snapshot_sha256": "a" * 64,
            "packages": [{"name": "example-reviewer", "content_sha256": "b" * 64}],
        }
        self.record = {
            "record_id": "R-1", "package": "example-reviewer", "gate": "quality",
            "content_sha256": "b" * 64, "scope": copy.deepcopy(self.scope),
            "reviewer": {"name": "Test Reviewer", "role": "test method owner", "authority_basis": "Unverified test assertion"},
            "reviewed_on": "2026-11-01", "effective_from": "2026-11-01", "expires_on": "2026-11-30",
            "decision": "accepted", "rationale": "Synthetic exact-scope example",
            "evidence_kind": "institutional",
            "evidence": [{"path": "evidence.txt", "sha256": core.file_hash(self.root / "evidence.txt"), "locator": "Entire synthetic record"}],
            "unresolved_issues": [],
        }
        self.packet = {"schema_version": "example-review-records/1.0", "records": [self.record]}

    def assess(self, **changes):
        args = {"scope_fields": self.scope_fields, "record_schema": "example-review-records/1.0"}
        args.update(changes)
        return core.assess_records(self.snapshot, self.packet, self.root, self.scope, "2026-11-05", **args)

    def test_custom_schema_and_scope_are_used_without_granting_authority(self):
        result = self.assess()
        quality = next(row for row in result["gates"] if row["gate"] == "quality")
        self.assertEqual("supplied-unverified", quality["status"])
        self.assertEqual(self.scope, result["scope"])
        self.assertEqual("not-established", result["acceptance"])
        self.assertIs(False, result["deployment_authorized"])
        self.assertIs(False, result["records"][0]["reviewer_identity_authenticated"])
        self.assertIs(False, result["records"][0]["professional_acceptance_established"])

    def test_other_domain_record_schema_is_rejected(self):
        for schema in ("insurance-review-records/1.0", "example-review-records/2.0"):
            self.packet["schema_version"] = schema
            with self.subTest(schema=schema), self.assertRaisesRegex(ValueError, "example-review-records/1.0"):
                self.assess()

    def test_scope_field_contract_is_not_an_insurance_default(self):
        self.assertEqual(9, len(self.assess()["gates"]))
        self.scope["jurisdiction"] = "US"
        with self.assertRaisesRegex(ValueError, "exactly institution, environment, mandate, method"):
            self.assess()

    def test_unknown_scope_cannot_turn_current_receipt_into_acceptance(self):
        self.scope["mandate"] = None
        self.record["scope"]["mandate"] = None
        result = self.assess()
        self.assertIn("assessment-scope-unknown", result["records"][0]["issues"])
        self.assertEqual("invalid-or-unresolved", result["records"][0]["status"])

    def test_all_nine_supplied_records_still_do_not_grant_acceptance(self):
        self.packet["records"] = [dict(copy.deepcopy(self.record), record_id="R-" + gate, gate=gate) for gate in core.GATES]
        result = self.assess()
        self.assertEqual({"supplied-unverified"}, {row["status"] for row in result["gates"]})
        self.assertEqual("not-established", result["acceptance"])
        self.assertIs(False, result["deployment_authorized"])

    def test_synthetic_evidence_cannot_satisfy_an_institutional_gate(self):
        self.record["evidence_kind"] = "synthetic"
        self.assertIn("non-institutional-evidence", self.assess()["records"][0]["issues"])

    def test_new_positive_cannot_replace_negative_record_implicitly(self):
        negative = dict(copy.deepcopy(self.record), record_id="R-negative", decision="rejected")
        self.packet["records"].insert(0, negative)
        result = self.assess()
        self.assertEqual({"invalid-or-unresolved"}, {row["status"] for row in result["records"]})
        self.assertTrue(all("multiple-records-require-reconciliation" in row["issues"] for row in result["records"]))

    def test_evidence_mutation_and_traversal_are_not_resolved_by_rehashing_receipt(self):
        (self.root / "evidence.txt").write_text("Changed observed body\n")
        self.assertIn("evidence-changed", self.assess()["records"][0]["issues"])
        self.record["evidence"][0]["path"] = "../evidence.txt"
        self.assertIn("evidence-unavailable", self.assess()["records"][0]["issues"])

    def test_adapter_configuration_must_be_explicit_nonempty_and_unique(self):
        for fields in ((), [], "institution", ("institution", "institution"), ("institution", None), (["nested"],)):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.assess(scope_fields=fields)
        for schema in (None, "", "unknown"):
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                self.assess(record_schema=schema)


class ConfigurablePortableTests(unittest.TestCase):
    def setUp(self):
        expected = {"id": "denied-case", "command": "python scripts/check.py invalid.json", "expect_exit": 1, "expect_contains": ["rejected"]}
        package = {"name": "example-reviewer", "content_sha256": "b" * 64, "files": {"SKILL.md": "c" * 64}, "checks_manifest_sha256": "d" * 64, "expected_checks": [expected]}
        self.snapshot = {"snapshot_sha256": "a" * 64, "packages": [package]}
        check = {
            "id": expected["id"], "command": expected["command"], "expected_exit": 1,
            "expect_contains": ["rejected"], "passed": True, "executed": True,
            "timed_out": False, "actual_exit": 1, "error": None,
            "contains_checks": [{"value": "rejected", "matched": True}],
        }
        for location in ("source", "copy"):
            for when in ("before", "after"):
                check[f"{location}_content_sha256_{when}"] = package["content_sha256"]
        row = dict(package, software_checks_passed=True, errors=[], checks=[check])
        for field in ("source_before", "source_after", "copy_before", "copy_after"):
            row[field] = {"content_sha256": package["content_sha256"], "files": dict(package["files"])}
        self.report = {
            "schema_version": "portable-example/1.0", "snapshot_sha256": "a" * 64,
            "source_snapshot_sha256_before": "a" * 64, "source_snapshot_sha256_after": "a" * 64,
            "software_checks_passed": True, "institution_acceptance": "not-established", "action_taken": False,
            "packages": [row], "errors": [],
        }

    def assess(self):
        return core.assess_portable(self.snapshot, self.report, report_schema="portable-example/1.0")

    def test_custom_report_schema_and_expected_negative_exit_match(self):
        result = self.assess()
        self.assertEqual("matching-supplied-software-report", result["status"])
        self.assertEqual([], result["issues"])
        self.assertIs(False, result["professional_acceptance_established"])
        self.assertEqual("not-performed", result["source_authentication"])

    def test_other_report_schema_cannot_match_even_with_same_digest(self):
        self.report["schema_version"] = "portable-insurance/1.0"
        self.assertIn("snapshot-or-schema-mismatch", self.assess()["issues"])

    def test_missing_report_is_explicitly_not_supplied(self):
        self.assertEqual({"status": "not-supplied", "issues": []}, core.assess_portable(self.snapshot, None, report_schema="portable-example/1.0"))

    def test_true_flag_does_not_hide_wrong_exit_or_output(self):
        self.report["packages"][0]["checks"][0]["actual_exit"] = 0
        self.assertIn("command-observation-mismatch", self.assess()["issues"])
        self.report["packages"][0]["checks"][0]["actual_exit"] = 1
        self.report["packages"][0]["checks"][0]["contains_checks"][0]["matched"] = False
        self.assertIn("command-observation-mismatch", self.assess()["issues"])

    def test_omitted_check_and_changed_copy_cannot_claim_complete_coverage(self):
        self.report["packages"][0]["checks"] = []
        self.report["packages"][0]["copy_after"]["files"]["SKILL.md"] = "f" * 64
        result = self.assess()
        self.assertIn("command-coverage-mismatch", result["issues"])
        self.assertIn("package-integrity-mismatch", result["issues"])

    def test_portable_report_schema_must_be_explicit(self):
        with self.assertRaises(ValueError):
            core.assess_portable(self.snapshot, None, report_schema=None)


if __name__ == "__main__":
    unittest.main()
