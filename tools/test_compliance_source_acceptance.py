"""A1 records remain unverified under adverse scope, evidence and content changes."""
from __future__ import annotations

import contextlib
import copy
import io
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import compliance_source_acceptance as a1
from acceptance_core import file_hash, load_json, stable_hash


class SourceMethodAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="cfc-a1-test-")
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.root = self.directory / "checkout"
        self.root.mkdir()
        # Minimal packages exercise selection/integrity independently of domain runtime.
        for rel in a1.CONTROLS:
            source = a1.ROOT / rel
            target = self.root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        controls = self.root / "shared/compliance-financial-crime"
        controls.mkdir(parents=True)
        (controls / "source-catalog.json").write_text('{"known_zero": 0}\n')
        caps = load_json(self.root / "catalog/compliance-financial-crime-capabilities.json")["capabilities"]
        selected = [(c["name"], c["path"]) for c in caps]
        selected.append(("communications-compliance-reviewer", "skills/capital-markets/communications-compliance-reviewer"))
        for name, rel in selected:
            package = self.root / rel
            package.mkdir(parents=True)
            (package / "SKILL.md").write_text(f'---\nname: {name}\nmetadata:\n  aws-fsi-version: "0.1.0"\n---\nFixture only.\n')
            (package / "facts.json").write_text('{"known_zero":0,"unknown":null}\n')
        self.evidence = self.directory / "evidence"
        self.evidence.mkdir()
        (self.evidence / "review.json").write_text('{"known_zero":0,"unknown":null,"approval":"unverified fixture assertion"}\n')
        self.scope = {key: "Fixture " + key for key in a1.SCOPE_FIELDS}
        self.snapshot = a1.build_snapshot(self.root, "2026-11-06")
        self.name = self.snapshot["packages"][0]["name"]
        self.record = {
            "record_id": "fixture-source-review", "package": self.name, "gate": "sources",
            "content_sha256": self.snapshot["packages"][0]["content_sha256"], "scope": copy.deepcopy(self.scope),
            "reviewer": {"name": "Fixture reviewer", "role": "Fixture owner", "authority_basis": "Unverified fixture mandate"},
            "reviewed_on": "2026-11-05", "effective_from": "2026-11-05", "expires_on": "2026-11-30",
            "decision": "accepted", "rationale": "Fixture assertion only; no actual institutional acceptance.",
            "evidence_kind": "institutional",
            "evidence": [{"path": "review.json", "sha256": file_hash(self.evidence / "review.json"), "locator": "Fixture entire record including known_zero=0"}],
            "unresolved_issues": [],
        }
        self.packet = {"schema_version": a1.RECORDS, "records": [self.record]}

    def assess(self, **overrides):
        args = {"root": self.root, "snapshot": self.snapshot, "scope": self.scope, "packet": self.packet, "evidence_root": self.evidence, "as_of": "2026-11-06"}
        args.update(overrides)
        return a1.assess(**args)

    def test_exact_46_packages_versions_and_current_controls_are_bound(self):
        self.assertEqual(46, len(self.snapshot["packages"]))
        names = {p["name"] for p in self.snapshot["packages"]}
        self.assertTrue({"privacy-impact-assessment-assistant", "market-surveillance-alert-investigator", "communications-compliance-reviewer"} <= names)
        self.assertEqual({"0.1.0"}, {p["version"] for p in self.snapshot["packages"]})
        self.assertIn("shared/compliance-financial-crime/source-catalog.json", self.snapshot["controls"])
        result = self.assess()
        self.assertEqual(92, result["counts"]["required_gate_cells"])
        self.assertEqual(set(a1.GATES), {r["gate"] for r in result["gates"]})

    def test_prepare_writes_null_real_scope_empty_packet_and_verified_readback(self):
        output = self.directory / "prepared"
        result = a1.prepare(self.root, output, "2026-11-06")
        self.assertEqual({key: None for key in a1.SCOPE_FIELDS}, load_json(output / "scope-template.json"))
        self.assertEqual({"schema_version": a1.RECORDS, "records": []}, load_json(output / "records-template.json"))
        self.assertEqual(result, load_json(output / "assessment.json"))
        self.assertEqual(92, result["counts"]["gate_statuses"]["not-supplied"])
        self.assertFalse(result["scope_complete"])
        self.assertEqual(4, result["acceptance_steps_remaining"])
        self.assertIn("Status: PARTIAL", (output / "assessment.md").read_text())
        with self.assertRaisesRegex(ValueError, "already exists"):
            a1.prepare(self.root, output, "2026-11-06")

    def test_all_92_plausible_accepted_assertions_never_confer_acceptance(self):
        self.packet["records"] = [dict(copy.deepcopy(self.record), record_id=p["name"] + gate, package=p["name"], content_sha256=p["content_sha256"], gate=gate) for p in self.snapshot["packages"] for gate in a1.GATES]
        result = self.assess()
        self.assertEqual({"supplied-unverified"}, {r["status"] for r in result["gates"]})
        self.assertEqual("PARTIAL", result["status"])
        self.assertEqual("not-established", result["acceptance"])
        self.assertEqual("pending-institutional-acceptance", result["institutional_status"])
        self.assertEqual("not-performed", result["source_authentication"])
        for key in ("reviewer_identity_authenticated", "source_authenticated", "license_authenticated", "label_provenance_authenticated", "legal_method_adoption_established", "professional_acceptance_established", "deployment_authorized", "action_taken"):
            self.assertIs(False, result[key], key)
        self.assertEqual(4, result["acceptance_steps_remaining"])

    def test_fake_approval_extra_fields_are_retained_as_invalid(self):
        self.record.update({"approved": True, "reviewer_authenticated": True})
        result = self.assess()
        self.assertIn("record-fields", result["records"][0]["issues"])
        self.assertIs(True, result["supplied_review_packet"]["records"][0]["approved"])
        self.assertIs(False, result["professional_acceptance_established"])

    def test_synthetic_and_technical_evidence_cannot_satisfy_institutional_gate(self):
        for kind in ("synthetic", "technical", "replay"):
            with self.subTest(kind=kind):
                self.record["evidence_kind"] = kind
                self.assertIn("non-institutional-evidence", self.assess()["records"][0]["issues"])

    def test_negative_and_competing_reviews_are_preserved_without_latest_winner(self):
        self.record["decision"] = "rejected"
        result = self.assess()
        cell = next(g for g in result["gates"] if g["package"] == self.name and g["gate"] == "sources")
        self.assertEqual("recorded-negative", cell["status"])
        newer = dict(copy.deepcopy(self.record), record_id="positive-later", decision="accepted", reviewed_on="2026-11-06")
        self.packet["records"].append(newer)
        result = self.assess()
        self.assertEqual(["rejected", "accepted"], [r["decision"] for r in result["records"]])
        self.assertTrue(all("multiple-records-require-reconciliation" in r["issues"] for r in result["records"]))
        self.assertEqual(self.packet, result["supplied_review_packet"])

    def test_wrong_and_missing_scope_do_not_become_complete(self):
        self.record["scope"]["jurisdiction"] = "Different jurisdiction"
        self.assertIn("scope-mismatch", self.assess()["records"][0]["issues"])
        self.record["scope"] = copy.deepcopy(self.scope)
        self.scope["mandate_id"] = None
        self.record["scope"]["mandate_id"] = None
        result = self.assess()
        self.assertIn("assessment-scope-unknown", result["records"][0]["issues"])
        self.assertEqual(["mandate_id"], result["missing_scope_fields"])
        self.scope["extra"] = "Unrecognized"
        with self.assertRaisesRegex(ValueError, "exactly"):
            self.assess()

    def test_future_expired_and_invalid_dates_remain_unresolved(self):
        for field, value in (("reviewed_on", "2026-11-07"), ("effective_from", "2026-11-07"), ("expires_on", "2026-11-04"), ("reviewed_on", "2026-02-30")):
            record = copy.deepcopy(self.record)
            record[field] = value
            with self.subTest(field=field, value=value):
                result = self.assess(packet={"schema_version": a1.RECORDS, "records": [record]})
                self.assertTrue(set(result["records"][0]["issues"]) & {"review-not-current", "review-date-invalid"})

    def test_evidence_mutation_and_wrong_package_hash_remain_unresolved(self):
        (self.evidence / "review.json").write_text('{"known_zero":1}\n')
        self.assertIn("evidence-changed", self.assess()["records"][0]["issues"])
        self.record["content_sha256"] = "f" * 64
        self.assertIn("package-changed", self.assess()["records"][0]["issues"])

    def test_changed_package_or_control_requires_new_snapshot(self):
        for rel in (self.snapshot["packages"][0]["path"] + "/facts.json", "shared/compliance-financial-crime/source-catalog.json"):
            target = self.root / rel
            before = target.read_bytes()
            target.write_bytes(before + b" ")
            with self.subTest(rel=rel), self.assertRaisesRegex(ValueError, "differ from snapshot"):
                self.assess()
            target.write_bytes(before)

    def test_self_rehashed_snapshot_tampering_cannot_match_current_content(self):
        tampered = copy.deepcopy(self.snapshot)
        tampered["packages"][0]["version"] = "999"
        tampered["snapshot_sha256"] = stable_hash({k: v for k, v in tampered.items() if k != "snapshot_sha256"})
        with self.assertRaisesRegex(ValueError, "differ from snapshot"):
            self.assess(snapshot=tampered)
        tampered = copy.deepcopy(self.snapshot)
        tampered["snapshot_sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "digest differs"):
            self.assess(snapshot=tampered)

    def test_missing_manifest_coverage_and_future_snapshot_are_rejected(self):
        path = self.root / "catalog/compliance-financial-crime-capabilities.json"
        caps = load_json(path)
        caps["capabilities"].pop()
        path.write_text(json.dumps(caps))
        with self.assertRaisesRegex(ValueError, "45 unique"):
            a1.build_snapshot(self.root, "2026-11-06")
        with self.assertRaisesRegex(ValueError, "dated after"):
            self.assess(as_of="2026-11-05")

    def test_traversal_evidence_symlink_and_symlink_root_are_rejected(self):
        self.record["evidence"][0]["path"] = "../outside.txt"
        self.assertIn("evidence-unavailable", self.assess()["records"][0]["issues"])
        (self.evidence / "link.json").symlink_to(self.evidence / "review.json")
        self.record["evidence"][0]["path"] = "link.json"
        self.assertIn("evidence-unavailable", self.assess()["records"][0]["issues"])
        link = self.directory / "linked-evidence"
        link.symlink_to(self.evidence, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "real directory"):
            self.assess(evidence_root=link)

    def test_symlink_package_and_shared_control_are_rejected(self):
        package = self.root / self.snapshot["packages"][0]["path"]
        (package / "link.json").symlink_to(self.evidence / "review.json")
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            a1.build_snapshot(self.root, "2026-11-06")
        (package / "link.json").unlink()
        (self.root / "shared/compliance-financial-crime/link.json").symlink_to(self.evidence / "review.json")
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            a1.build_snapshot(self.root, "2026-11-06")

    def test_other_release_gates_and_other_record_schema_are_rejected(self):
        self.record["gate"] = "operations"
        with self.assertRaisesRegex(ValueError, "only sources"):
            self.assess()
        self.record["gate"] = "sources"
        self.packet["schema_version"] = "insurance-review-records/1.0"
        with self.assertRaisesRegex(ValueError, a1.RECORDS):
            self.assess()

    def test_known_zero_evidence_and_empty_issue_lists_are_preserved(self):
        before = (self.evidence / "review.json").read_bytes()
        result = self.assess()
        self.assertEqual(before, (self.evidence / "review.json").read_bytes())
        self.assertEqual(0, load_json(self.evidence / "review.json")["known_zero"])
        self.assertEqual([], result["supplied_review_packet"]["records"][0]["unresolved_issues"])
        self.assertEqual(self.packet, result["supplied_review_packet"])
        self.assertEqual(stable_hash(self.scope), result["scope_sha256"])

    def test_scope_display_cannot_inject_acceptance_headings_tables_or_html(self):
        malicious = 'Firm | ACCEPTED\n\n# ACCEPTED\r\n<h1>ACCEPTED</h1>\u2028[Approved](https://example.test) ![Badge](fake.png) `accepted` \\| <script>accepted()</script>'
        self.scope["institution"] = malicious
        self.record["scope"]["institution"] = malicious
        result = self.assess()
        output = self.directory / "malicious-scope-assessment"
        output.mkdir()
        a1.save_assessment(output, result)
        text = (output / "assessment.md").read_text()
        self.assertEqual(malicious, load_json(output / "assessment.json")["scope"]["institution"])
        self.assertEqual("PARTIAL", result["status"])
        self.assertEqual(["# A1 source and legal-method evidence"], [line for line in text.splitlines() if line.startswith("#")])
        cell = next(line for line in text.splitlines() if line.startswith("| institution |"))
        self.assertEqual(3, len(re.findall(r"(?<!\\)\|", cell)))
        self.assertNotIn("<h1>", text)
        self.assertNotIn("<script>", text)
        self.assertIn("&lt;h1&gt;ACCEPTED&lt;/h1&gt;", cell)
        self.assertIn(r"\# ACCEPTED", cell)
        self.assertIn(r"\[Approved\]\(https://example\.test\)", cell)
        self.assertIn(r"\`accepted\`", cell)
        self.assertEqual("0", a1.display_cell(0))

    def test_duplicate_keys_nonfinite_values_and_duplicate_records_are_rejected(self):
        for text in ('{"records":[],"records":[]}', '{"value":NaN}'):
            path = self.directory / "bad.json"
            path.write_text(text)
            with self.subTest(text=text), self.assertRaises(ValueError):
                load_json(path)
        self.packet["records"].append(copy.deepcopy(self.record))
        with self.assertRaisesRegex(ValueError, "unique known text"):
            self.assess()

    def test_cli_writes_readable_outputs_without_advancing_acceptance(self):
        prepared = self.directory / "cli-preparation"
        with contextlib.redirect_stdout(io.StringIO()):
            code = a1.main(["prepare", "--root", str(self.root), "--as-of", "2026-11-06", "--output", str(prepared)])
        self.assertEqual(0, code)
        output = self.directory / "cli-assessment"
        with contextlib.redirect_stdout(io.StringIO()):
            code = a1.main(["assess", "--root", str(self.root), "--as-of", "2026-11-06", "--snapshot", str(prepared / "snapshot.json"), "--scope", str(prepared / "scope-template.json"), "--records", str(prepared / "records-template.json"), "--evidence-root", str(self.evidence), "--output", str(output)])
        self.assertEqual(0, code)
        result = load_json(output / "assessment.json")
        self.assertEqual("PARTIAL", result["status"])
        self.assertEqual(4, result["acceptance_steps_remaining"])
        with self.assertRaisesRegex(ValueError, "control directories"):
            a1.new_output(self.root, self.root / "shared/new-output")


if __name__ == "__main__":
    unittest.main()
