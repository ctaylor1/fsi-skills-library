"""Adversarial verification-chain and completion-report integration checks."""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from acceptance_core import file_hash, load_json
from cfc_verification_chain import LEDGER, SCHEMA, current_verification
from report_compliance_completion import report, required_verification_paths


BASELINE = "docs/compliance-financial-crime/phase4-validation/final/result.json"
ACCEPTANCE = "docs/compliance-financial-crime/acceptance/"
SOURCE = "shared/compliance-financial-crime/source-catalog.json"
NATIVE = "skills/compliance-financial-crime/example/scripts/domain.py"
DAY = "2026-11-06"


class VerificationFixture:
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="cfc-chain-test-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name) / "checkout"
        self.root.mkdir()
        self.write(SOURCE, '{"version":1}\n')
        self.write(NATIVE, "VALUE = 1\n")
        self.baseline = {
            "schema_version": "compliance-phase4-verification/1.0",
            "as_of": "2026-11-05",
            "passed": True,
            "scope": "Fixture bounded software evidence only.",
            "checks": {"fixture_tests": 1, "fixture_errors": 0},
            "source_files": {name: file_hash(self.root / name) for name in (SOURCE, NATIVE)},
            "authority_granted": False,
            "professional_acceptance": "not-established",
            "source_authentication": "not-established",
            "release_performed": False,
        }
        self.save(BASELINE, self.baseline)

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def save(self, relative, value):
        return self.write(relative, json.dumps(value, sort_keys=True, indent=2) + "\n")

    def assess(self, baseline=BASELINE, as_of=DAY):
        return current_verification(self.root, baseline, as_of)

    def assert_invalid(self, fragment=None, **kwargs):
        result = self.assess(**kwargs)
        self.assertTrue(result["issues"], result)
        if fragment:
            self.assertIn(fragment, "\n".join(result["issues"]))
        self.assertIs(False, result["authority_granted"])
        self.assertIs(False, result["acceptance_established"])
        return result

    def addendum(self, *, parent=BASELINE, name="a1-governance.json", modified=None):
        previous = load_json(self.root / parent)
        previous_sources = previous["source_files"]
        relative = ACCEPTANCE + name
        ledger_path = self.root / LEDGER
        addenda = load_json(ledger_path)["addenda"] if ledger_path.exists() else []
        self.save(LEDGER, {
            "schema_version": "compliance-verification-ledger/1.0",
            "baseline": BASELINE,
            "addenda": addenda + [relative],
        })
        log_path = ACCEPTANCE + name.removesuffix(".json") + ".log"
        self.write(log_path, "Fixture verification completed successfully.\n")
        updated = dict(previous_sources)
        modified = modified or {}
        for path, value in modified.items():
            self.write(path, value)
        for path in [LEDGER, log_path, *modified]:
            updated[path] = file_hash(self.root / path)
        record = {
            "schema_version": SCHEMA,
            "as_of": DAY,
            "parent_sha256": file_hash(self.root / parent),
            "passed": True,
            "scope": "Fixture source/governance update only.",
            "reason": "Retain historical runtime verification and reconcile exact changed governance sources.",
            "changes": [
                {"path": path, "before_sha256": previous_sources.get(path), "after_sha256": digest}
                for path, digest in updated.items() if previous_sources.get(path) != digest
            ],
            "source_files": updated,
            "checks": [{
                "name": "fixture-governance-check",
                "command": ["python3", "tools/check_fixture_governance.py"],
                "expected_exit": 0,
                "actual_exit": 0,
                "log_path": log_path,
                "log_sha256": file_hash(self.root / log_path),
                "passed": True,
            }],
            "acceptance_established": False,
            "authority_granted": False,
        }
        self.save(relative, record)
        return relative, record


class VerificationChainTests(VerificationFixture, unittest.TestCase):
    def test_valid_baseline_has_no_authority(self):
        result = self.assess()
        self.assertEqual([], result["issues"])
        self.assertEqual([BASELINE], result["chain"])
        self.assertEqual(BASELINE, result["record_path"])
        self.assertIs(False, result["authority_granted"])
        self.assertIs(False, result["acceptance_established"])

    def test_valid_governance_transition_retains_baseline_bytes_and_bindings(self):
        digest = file_hash(self.root / BASELINE)
        path, record = self.addendum(modified={SOURCE: '{"version":2}\n'})
        result = self.assess()
        self.assertEqual([], result["issues"])
        self.assertEqual([BASELINE, path], result["chain"])
        self.assertEqual(path, result["record_path"])
        self.assertEqual(digest, file_hash(self.root / BASELINE))
        self.assertEqual(record["source_files"], result["source_files"])
        self.assertIs(False, result["authority_granted"])
        self.assertIs(False, result["acceptance_established"])

    def test_two_addenda_reconcile_changed_ledger_and_parent(self):
        first, _ = self.addendum(modified={SOURCE: '{"version":2}\n'})
        second, _ = self.addendum(parent=first, name="a1-followup.json", modified={SOURCE: '{"version":3}\n'})
        result = self.assess()
        self.assertEqual([], result["issues"])
        self.assertEqual([BASELINE, first, second], result["chain"])

    def test_unrecorded_source_change_or_missing_file_stays_unresolved(self):
        self.write(SOURCE, '{"version":2}\n')
        self.assert_invalid("source changed")
        (self.root / SOURCE).unlink()
        self.assert_invalid("source unavailable")

    def test_changed_final_source_or_log_stays_unresolved(self):
        _, record = self.addendum(modified={SOURCE: '{"version":2}\n'})
        self.write(SOURCE, '{"version":3}\n')
        self.assert_invalid("source changed")
        self.write(SOURCE, '{"version":2}\n')
        self.write(record["checks"][0]["log_path"], "Changed log.\n")
        self.assert_invalid()

    def test_dropped_unchanged_binding_is_rejected(self):
        path, record = self.addendum()
        del record["source_files"][NATIVE]
        self.save(path, record)
        self.assert_invalid("dropped")

    def test_transition_must_include_every_changed_and_added_binding(self):
        path, record = self.addendum(modified={SOURCE: '{"version":2}\n'})
        original = copy.deepcopy(record)
        mutations = [
            lambda r: r["changes"].pop(),
            lambda r: r["changes"].append({"path": "tools/undeclared.py", "before_sha256": None, "after_sha256": "a" * 64}),
            lambda r: r["changes"][0].update(before_sha256="a" * 64),
            lambda r: r["changes"][0].update(after_sha256="b" * 64),
        ]
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                record = copy.deepcopy(original)
                mutate(record)
                self.save(path, record)
                self.assert_invalid("exactly reconcile")

    def test_duplicate_or_malformed_transition_rejected(self):
        path, record = self.addendum()
        original = copy.deepcopy(record)
        for changes in ([record["changes"][0]] * 2, [{"path": SOURCE}], "not-a-list"):
            with self.subTest(changes=changes):
                record = copy.deepcopy(original)
                record["changes"] = changes
                self.save(path, record)
                self.assert_invalid()

    def test_parent_hash_mismatch_and_retained_record_mutation_rejected(self):
        path, record = self.addendum()
        record["parent_sha256"] = "0" * 64
        self.save(path, record)
        self.assert_invalid("parent")
        record["parent_sha256"] = file_hash(self.root / BASELINE)
        self.save(path, record)
        self.baseline["scope"] = "Changed historical record."
        self.save(BASELINE, self.baseline)
        self.assert_invalid("parent")

    def test_middle_record_tamper_cannot_be_hidden_by_later_positive(self):
        first, record = self.addendum()
        self.addendum(parent=first, name="followup.json")
        record["reason"] = "Altered historical addendum."
        self.save(first, record)
        self.assert_invalid("parent")

    def test_future_and_backdated_addenda_rejected(self):
        path, record = self.addendum()
        for day in ("2026-11-04", "2026-11-07", "2026-02-30", None):
            with self.subTest(day=day):
                record["as_of"] = day
                self.save(path, record)
                self.assert_invalid()

    def test_future_baseline_remains_unresolved(self):
        self.baseline["as_of"] = "2026-11-07"
        self.save(BASELINE, self.baseline)
        self.assert_invalid("future")

    def test_negative_baseline_and_addendum_cannot_become_complete(self):
        self.baseline["passed"] = False
        self.save(BASELINE, self.baseline)
        self.assert_invalid()
        self.baseline["passed"] = True
        self.save(BASELINE, self.baseline)
        path, record = self.addendum()
        record["passed"] = False
        self.save(path, record)
        self.assert_invalid()

    def test_baseline_schema_and_authority_claims_are_checked(self):
        changes = {
            "schema_version": "forged-verification/99",
            "authority_granted": True,
            "professional_acceptance": "established",
            "source_authentication": "authenticated",
            "release_performed": True,
        }
        for key, value in changes.items():
            with self.subTest(field=key):
                baseline = dict(self.baseline, **{key: value})
                self.save(BASELINE, baseline)
                self.assert_invalid()

    def test_baseline_negative_or_malformed_check_counts_are_rejected(self):
        for checks in ({}, {"count": -1}, {"count": True}, {"count": "1"}, []):
            with self.subTest(checks=checks):
                self.save(BASELINE, dict(self.baseline, checks=checks))
                self.assert_invalid()

    def test_forged_addendum_acceptance_or_authority_rejected(self):
        path, record = self.addendum()
        original = copy.deepcopy(record)
        for key in ("acceptance_established", "authority_granted"):
            for value in (True, 0, None, "false"):
                with self.subTest(key=key, value=value):
                    record = copy.deepcopy(original)
                    record[key] = value
                    self.save(path, record)
                    self.assert_invalid()

    def test_negative_missing_and_unresolved_checks_rejected(self):
        path, record = self.addendum()
        original = copy.deepcopy(record)
        for checks in ([], None, [{"passed": True}], [dict(record["checks"][0], passed=False)]):
            with self.subTest(checks=checks):
                record = copy.deepcopy(original)
                record["checks"] = checks
                self.save(path, record)
                self.assert_invalid()

    def test_exact_check_observations_and_log_binding_required(self):
        path, record = self.addendum()
        original = copy.deepcopy(record)
        fields = {
            "name": " ", "command": [], "expected_exit": 1, "actual_exit": 1,
            "log_sha256": "0" * 64, "log_path": "tools/outside-acceptance.log",
            "passed": 1,
        }
        self.write("tools/outside-acceptance.log", "Fixture verification completed successfully.\n")
        for key, value in fields.items():
            with self.subTest(field=key):
                record = copy.deepcopy(original)
                record["checks"][0][key] = value
                self.save(path, record)
                self.assert_invalid()
        record = copy.deepcopy(original)
        record["checks"][0]["unexpected"] = True
        self.save(path, record)
        self.assert_invalid()

    def test_check_names_commands_and_exit_types_cannot_hide_invalid_observations(self):
        path, record = self.addendum()
        original = copy.deepcopy(record)
        bad = (
            ("command", ["python3", None]), ("command", "python3"),
            ("expected_exit", False), ("actual_exit", False),
            ("log_path", ACCEPTANCE + "../outside.log"),
        )
        for field, value in bad:
            with self.subTest(field=field, value=value):
                record = copy.deepcopy(original)
                record["checks"][0][field] = value
                self.save(path, record)
                self.assert_invalid()
        record = copy.deepcopy(original)
        record["checks"] *= 2
        self.save(path, record)
        self.assert_invalid()

    def test_failed_earlier_check_not_silently_discarded(self):
        first, record = self.addendum()
        record["checks"][0]["actual_exit"] = 1
        self.save(first, record)
        self.addendum(parent=first, name="later-positive.json")
        self.assert_invalid()

    def test_blank_scope_reason_unknown_schema_and_extra_record_fields_rejected(self):
        path, record = self.addendum()
        original = copy.deepcopy(record)
        for key, value in (("scope", " "), ("reason", ""), ("schema_version", "unknown/1"), ("approved", True)):
            with self.subTest(field=key):
                record = copy.deepcopy(original)
                record[key] = value
                self.save(path, record)
                self.assert_invalid()

    def test_ledger_selection_tamper_rejected(self):
        self.addendum()
        ledger = load_json(self.root / LEDGER)
        for value in (dict(ledger, baseline="other.json"), dict(ledger, schema_version="unknown/1"), dict(ledger, approval=True), dict(ledger, addenda=ledger["addenda"] * 2)):
            with self.subTest(ledger=value):
                self.save(LEDGER, value)
                self.assert_invalid()

    def test_ledger_bytes_bound_even_when_selected_addenda_unchanged(self):
        self.addendum()
        with (self.root / LEDGER).open("a") as target:
            target.write(" \n")
        self.assert_invalid("source changed")

    def test_ledger_binding_cannot_be_omitted(self):
        path, record = self.addendum()
        del record["source_files"][LEDGER]
        record["changes"] = [r for r in record["changes"] if r["path"] != LEDGER]
        self.save(path, record)
        self.assert_invalid("ledger")

    def test_paths_cannot_escape_or_select_ledger_as_addendum(self):
        self.addendum()
        ledger = load_json(self.root / LEDGER)
        for path in ("/tmp/outside.json", "../outside.json", ACCEPTANCE + "../outside.json", ACCEPTANCE + "bad\\name.json", LEDGER):
            with self.subTest(path=path):
                self.save(LEDGER, dict(ledger, addenda=[path]))
                self.assert_invalid()

    def test_invalid_baseline_source_paths_and_digest_rejected(self):
        for path, digest in (("../outside", "a" * 64), ("/tmp/outside", "a" * 64), ("bad\\path", "a" * 64), (SOURCE, "not-a-digest")):
            with self.subTest(path=path):
                self.save(BASELINE, dict(self.baseline, source_files={path: digest}))
                self.assert_invalid()

    def test_self_and_prior_record_source_bindings_rejected(self):
        path, record = self.addendum()
        original = copy.deepcopy(record)
        for relative in (path, BASELINE):
            with self.subTest(relative=relative):
                record = copy.deepcopy(original)
                record["source_files"][relative] = "a" * 64
                record["changes"].append({"path": relative, "before_sha256": None, "after_sha256": "a" * 64})
                self.save(path, record)
                self.assert_invalid("own source")

    def test_live_and_dangling_ledger_symlinks_rejected(self):
        ledger = self.root / LEDGER
        ledger.parent.mkdir(parents=True, exist_ok=True)
        outside = Path(self.directory.name) / "outside-ledger.json"
        outside.write_text('{"schema_version":"fixture"}\n')
        for target in (outside, Path(self.directory.name) / "missing-ledger.json"):
            with self.subTest(target=target):
                if ledger.is_symlink():
                    ledger.unlink()
                ledger.symlink_to(target)
                self.assert_invalid("symbolic")

    def test_symlinked_addendum_source_and_log_rejected(self):
        path, record = self.addendum()
        outside = Path(self.directory.name) / "copied-record.json"
        outside.write_bytes((self.root / path).read_bytes())
        (self.root / path).unlink()
        (self.root / path).symlink_to(outside)
        self.assert_invalid("symbolic")
        (self.root / path).unlink()
        self.save(path, record)
        source = self.root / SOURCE
        contents = source.read_text()
        source.unlink()
        source.symlink_to(outside)
        self.assert_invalid("source unavailable")
        source.unlink()
        source.write_text(contents)
        log = self.root / record["checks"][0]["log_path"]
        outside.write_bytes(log.read_bytes())
        log.unlink()
        log.symlink_to(outside)
        self.assert_invalid()

    def test_symlinked_parent_directory_rejected(self):
        source = self.root / SOURCE
        directory = source.parent
        outside = Path(self.directory.name) / "outside-controls"
        directory.rename(outside)
        directory.symlink_to(outside, target_is_directory=True)
        self.assert_invalid("source unavailable")

    def test_modified_and_new_native_python_cannot_be_governance_changes(self):
        for path in (NATIVE, "skills/compliance-financial-crime/example/scripts/new_native.py", "shared/compliance-financial-crime/new_native.py"):
            with self.subTest(path=path):
                relative, _ = self.addendum(name="native-" + str(len(list(self.root.rglob("*.log")))) + ".json", modified={path: "VALUE = 2\n"})
                self.assert_invalid("governance addendum")
                # Restore the fresh baseline before each independent adverse transition.
                (self.root / LEDGER).unlink()
                self.write(NATIVE, "VALUE = 1\n")

    def test_method_configs_fixtures_and_roadmap_cannot_hide_in_governance(self):
        denied = (
            "skills/compliance-financial-crime/example/references/domain-rules.md",
            "skills/compliance-financial-crime/example/evals/files/expected.json",
            "skills/compliance-financial-crime/example/references/schema.md",
            "shared/compliance-financial-crime/method-config.json",
            "catalog/compliance-financial-crime-capabilities.json",
            "docs/compliance-financial-crime/IMPLEMENTATION-PLAN.md",
        )
        for i, path in enumerate(denied):
            with self.subTest(path=path):
                self.addendum(name=f"denied-{i}.json", modified={path: "Changed unverified method or roadmap.\n"})
                self.assert_invalid("governance addendum")
                (self.root / LEDGER).unlink()


class CompletionReporterChainTests(VerificationFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.phase4 = {
            "new_packages": {}, "expanded_packages": {},
            "verification_record": BASELINE,
            "implementation_status": "implemented-bounded-verification-complete",
        }
        self.save("catalog/compliance-financial-crime-phase4-capabilities.json", self.phase4)
        self.save("catalog/compliance-financial-crime-capabilities.json", {"fixture": True})
        self.save("catalog/compliance-resource-lock.json", {"fixture": True})
        self.write("tools/report_compliance_completion.py", "# Fixture bound reporter.\n")
        for phase in (1, 2, 3):
            self.write(f"docs/compliance-financial-crime/phase{phase}-validation/README.md", "Fixture historical phase record.\n")
        self.tracker = {
            "schema_version": "compliance-closeout/1.0", "as_of": DAY, "authority_granted": False,
            "steps": [{"id": f"A{i}", "title": f"Fixture acceptance {i}", "status": "evidence-prepared-pending-institutional-acceptance" if i == 1 else "pending-external-evidence"} for i in range(1, 5)],
        }
        self.save(ACCEPTANCE + "closeout.json", self.tracker)
        # Materialize all required files without copying actual domain runtime or relying
        # on an implementation-specific fixture count in the reporting function.
        required = required_verification_paths(self.root, self.phase4)
        for path in required:
            if not (self.root / path).exists():
                self.write(path, "Fixture bound source.\n")
        self.baseline["source_files"].update({path: file_hash(self.root / path) for path in required_verification_paths(self.root, self.phase4)})
        self.save(BASELINE, self.baseline)

    def test_report_keeps_all_acceptance_steps_after_valid_implementation_addendum(self):
        self.addendum(modified={SOURCE: '{"version":2}\n'})
        result = report(self.root)
        self.assertEqual([], result["implementation_gaps"])
        self.assertEqual(0, result["implementation_phases_remaining"])
        self.assertEqual(4, result["acceptance_steps_remaining"])
        self.assertEqual(["A1"], result["acceptance_steps_implemented_not_accepted"])
        self.assertEqual("not-established", result["professional_acceptance"])
        self.assertIs(False, result["authority_granted"])

    def test_report_reopens_implementation_when_source_changes_after_addendum(self):
        self.addendum(modified={SOURCE: '{"version":2}\n'})
        self.write(SOURCE, '{"version":3}\n')
        result = report(self.root)
        self.assertEqual(1, result["implementation_phases_remaining"])
        self.assertTrue(result["implementation_gaps"])
        self.assertEqual(4, result["acceptance_steps_remaining"])

    def test_report_does_not_select_positive_after_negative_chain_record(self):
        path, record = self.addendum()
        record["passed"] = False
        self.save(path, record)
        self.addendum(parent=path, name="later-success.json")
        result = report(self.root)
        self.assertEqual(1, result["implementation_phases_remaining"])
        self.assertTrue(result["implementation_gaps"])

    def test_report_detects_new_unbound_native_file(self):
        self.addendum()
        for native in (
            "skills/compliance-financial-crime/compliance-financial-crime-router/scripts/unverified_native.py",
            "shared/compliance-financial-crime/extensions/unverified_native.py",
        ):
            with self.subTest(native=native):
                self.write(native, "VALUE = 1\n")
                result = report(self.root)
                self.assertEqual(1, result["implementation_phases_remaining"])
                self.assertTrue(any(native in gap for gap in result["implementation_gaps"]))
                (self.root / native).unlink()

    def test_report_cannot_close_acceptance_or_grant_authority_from_tracker(self):
        for value in ("accepted", "complete", "passed"):
            with self.subTest(status=value):
                tracker = copy.deepcopy(self.tracker)
                tracker["steps"][0]["status"] = value
                self.save(ACCEPTANCE + "closeout.json", tracker)
                with self.assertRaisesRegex(ValueError, "acceptance"):
                    report(self.root)
        self.save(ACCEPTANCE + "closeout.json", dict(self.tracker, authority_granted=True))
        with self.assertRaisesRegex(ValueError, "review-only"):
            report(self.root)


if __name__ == "__main__":
    unittest.main()
