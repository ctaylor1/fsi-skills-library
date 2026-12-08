"""Actual AM command forms, immutable output and source-bound execution regressions."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import run_asset_management_portable as runner
import run_insurance_portable as insurance
from acceptance_core import load_json, package_snapshot, stable_hash

ROOT = Path(__file__).resolve().parents[1]


class AssetManagementPortableTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="am-portable-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.package = self.root / "skills/asset-management/demo"
        (self.package / "scripts").mkdir(parents=True)
        (self.package / "evals/files").mkdir(parents=True)
        (self.package / "SKILL.md").write_text("# Synthetic package\n")
        (self.package / "scripts/check.py").write_text("print('synthetic OK')\n")
        (self.package / "evals/files/assert_routes.py").write_text("print('routing OK')\n")
        self.manifest({"evals": [self.check()]})
        (self.root / "policy.txt").write_text("policy version 1")

    def check(self, **updates):
        return {"id": "positive", "command": "python -B scripts/check.py", "expect_exit": 0,
                "expect_contains": ["synthetic OK"], **updates}

    def manifest(self, value):
        (self.package / runner.MANIFEST).write_text(json.dumps(value))

    def pinned(self):
        return {"name": "demo", "path": "skills/asset-management/demo", **package_snapshot(self.package)}

    def snapshot(self, _root=None):
        value = {"schema_version": "asset-management-readiness/1.0", "packages": [self.pinned()],
                 "policy": (self.root / "policy.txt").read_text()}
        return {**value, "snapshot_sha256": stable_hash(value)}

    def portfolio(self, **kwargs):
        with mock.patch.object(runner, "portfolio_snapshot", side_effect=self.snapshot):
            return runner.run_portfolio(self.root, self.snapshot(), **kwargs)

    def test_all_current_affected_command_forms_are_supported(self):
        paths = {r["new_path"] for r in load_json(ROOT / "catalog/asset-management-migrations.json")["migrations"]}
        paths.add("skills/asset-management/asset-management-router")
        for phase in (2, 3, 4):
            paths.update(r["path"] for r in load_json(ROOT / f"catalog/asset-management-phase{phase}-capabilities.json")["new_packages"].values())
        checked = 0
        for path in sorted(paths):
            for case in load_json(ROOT / path / "evals/evals.json")["evals"]:
                if "command" in case:
                    with self.subTest(package=path, case=case["id"]):
                        argv = runner.command_argv(case["command"], ROOT / path)
                        self.assertEqual(argv[:2], [sys.executable, "-B"])
                        self.assertTrue((ROOT / path / argv[2]).is_file())
                        checked += 1
        self.assertEqual(len(paths), 93)
        self.assertGreater(checked, 700)

    def test_flag_and_fixture_script_forms_execute(self):
        for command in ["python -B scripts/check.py", "python3 -B scripts/check.py", "python3 scripts/check.py"]:
            self.manifest({"evals": [self.check(command=command)]})
            self.assertTrue(self.portfolio()["software_checks_passed"])
        self.manifest({"evals": [self.check(command="python -B evals/files/assert_routes.py", expect_contains=["routing OK"])]})
        report = self.portfolio()
        self.assertTrue(report["software_checks_passed"], report)
        self.assertEqual(report["schema_version"], "portable-asset-management/1.0")

    def test_insurance_parser_keeps_prior_scope(self):
        for command in ["python -B scripts/check.py", "python evals/files/assert_routes.py"]:
            with self.subTest(command=command), self.assertRaises(ValueError):
                insurance.command_argv(command, self.package)
        self.assertEqual(insurance.command_argv("python scripts/check.py", self.package)[0], sys.executable)

    def test_no_extra_flags_inline_modules_shell_or_traversal(self):
        commands = ["python -B", "python -B -c 'print(1)'", "python -B -m unittest", "python -I scripts/check.py",
                    "python -B -B scripts/check.py", "python3 -B scripts/check.py && true", "python -B /tmp/code.py",
                    "python -B evals/other.py", "python -B evals/files/../check.py", "python -B scripts/check.py --input=../source.json",
                    "python scripts/check.py $(env)", "python scripts/check.py > out", "python scripts/check.py\ntrue"]
        for command in commands:
            with self.subTest(command=command), self.assertRaises(ValueError):
                runner.command_argv(command, self.package)

    def test_planned_cases_are_preserved_not_promoted(self):
        self.manifest({"evals": [self.check(), {"id": "narrative", "type": "trigger_positive", "query": "Review the portfolio"}],
                       "planned_natural_language_evals": [{"id": "behavior", "prompt": "Review the missing sources"}]})
        report = self.portfolio()
        self.assertTrue(report["software_checks_passed"], report)
        self.assertEqual(report["executed_count"], 1)
        self.assertEqual(report["planned_unexecuted_count"], 2)
        self.assertEqual([x["eval"]["id"] for x in report["packages"][0]["planned_unexecuted"]], ["narrative", "behavior"])

    def test_duplicate_json_keys_cannot_hide_an_evaluation(self):
        (self.package / runner.MANIFEST).write_text('{"evals": [], "evals": [{"id":"fake", "command":"python scripts/check.py", "expect_exit":0}]}')
        report = runner.run_package(self.root, self.pinned())
        self.assertFalse(report["software_checks_passed"])
        self.assertEqual(report["checks"], [])
        self.assertTrue(any("duplicate JSON key" in x for x in report["errors"]))

    def test_source_change_blocks_execution(self):
        snapshot = self.snapshot()
        (self.package / "scripts/check.py").write_text("raise AssertionError('must not execute')\n")
        with mock.patch.object(runner, "portfolio_snapshot", side_effect=self.snapshot):
            report = runner.run_portfolio(self.root, snapshot)
        self.assertFalse(report["software_checks_passed"])
        self.assertEqual(report["executed_count"], 0)
        self.assertEqual(report["packages"], [])

    def test_policy_drift_invalidates_complete_software_results(self):
        policy = self.root / "policy.txt"
        (self.package / "scripts/check.py").write_text(f"from pathlib import Path\nPath({str(policy)!r}).write_text('new policy')\nprint('synthetic OK')\n")
        report = self.portfolio()
        self.assertTrue(report["packages"][0]["software_checks_passed"])
        self.assertFalse(report["software_checks_passed"])
        self.assertNotEqual(report["source_snapshot_sha256_after"], report["snapshot_sha256"])

    def test_install_mutation_prevents_following_command(self):
        (self.package / "scripts/check.py").write_text("from pathlib import Path\nPath('SKILL.md').write_text('changed')\nprint('synthetic OK')\n")
        self.manifest({"evals": [self.check(), self.check(id="later")]})
        report = self.portfolio();checks = report["packages"][0]["checks"]
        self.assertFalse(report["software_checks_passed"])
        self.assertTrue(checks[0]["executed"])
        self.assertFalse(checks[1]["executed"])

    def test_expected_failure_requires_actual_failure_and_output(self):
        (self.package / "scripts/check.py").write_text("import sys\nprint('missing evidence',file=sys.stderr)\nsys.exit(2)\n")
        self.manifest({"evals": [self.check(expect_exit=2, expect_contains=["missing evidence"])]})
        self.assertTrue(self.portfolio()["software_checks_passed"])
        self.manifest({"evals": [self.check(expect_exit=0, expect_contains=["missing evidence"])]})
        self.assertFalse(self.portfolio()["software_checks_passed"])

    def test_actual_crash_is_not_an_expected_negative_success(self):
        (self.package / "scripts/check.py").write_text("raise ValueError('missing evidence')\n")
        self.manifest({"evals": [self.check(expect_exit=1, expect_contains=["missing evidence"])]})
        report = self.portfolio();check = report["packages"][0]["checks"][0]
        self.assertEqual(check["actual_exit"], 1)
        self.assertTrue(check["exit_matched"])
        self.assertFalse(check["passed"])
        self.assertTrue(check["runtime_failures"])
        self.assertFalse(report["software_checks_passed"])

    def test_missing_subprocess_script_cannot_satisfy_negative_exit(self):
        (self.package / "scripts/check.py").write_text("import subprocess,sys\nsys.exit(subprocess.run([sys.executable,'missing.py']).returncode)\n")
        self.manifest({"evals": [self.check(expect_exit=2, expect_contains=[])]})
        report = self.portfolio();check = report["packages"][0]["checks"][0]
        self.assertTrue(check["exit_matched"])
        self.assertFalse(check["passed"])
        self.assertTrue(check["runtime_failures"])

    def test_timeout_never_passes_expected_signal_exit(self):
        (self.package / "scripts/check.py").write_text("import time\ntime.sleep(3)\n")
        self.manifest({"evals": [self.check(expect_exit=-9, expect_contains=[])]})
        report = self.portfolio(timeout=0.05)
        self.assertFalse(report["software_checks_passed"])
        self.assertTrue(report["packages"][0]["checks"][0]["timed_out"])

    def test_cli_writes_and_reads_new_report(self):
        output = self.root / "report.json"
        with mock.patch.object(runner, "portfolio_snapshot", side_effect=self.snapshot), contextlib.redirect_stdout(io.StringIO()):
            result = runner.main(["--root", str(self.root), "--output", str(output)])
        self.assertEqual(result, 0)
        report = load_json(output)
        self.assertEqual(report["schema_version"], "portable-asset-management/1.0")
        self.assertTrue(report["software_checks_passed"])
        self.assertFalse(report["action_taken"])
        self.assertEqual(report["institution_acceptance"], "not-established")

    def test_existing_file_or_dangling_link_never_overwritten(self):
        output = self.root / "report.json";output.write_text("retained evidence")
        link = self.root / "link.json";link.symlink_to(self.root / "absent.json")
        for destination in [output, link]:
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                runner.main(["--output", str(destination)])
        self.assertEqual(output.read_text(), "retained evidence")
        self.assertTrue(link.is_symlink())

    def test_legacy_check_package_returns_compatibility_fields(self):
        with mock.patch.object(runner, "ROOT", self.root):
            result = runner.check_package("skills/asset-management/demo")
        self.assertEqual(result["package"], "skills/asset-management/demo")
        self.assertTrue(result["passed"])
        self.assertEqual(result["checks"][0]["actual_exit"], 0)

    def test_readback_mismatch_cannot_report_success(self):
        output = self.root / "report.json"
        with mock.patch.object(runner, "portfolio_snapshot", side_effect=self.snapshot), mock.patch.object(runner.core, "load_json", return_value={}), contextlib.redirect_stderr(io.StringIO()):
            # Patch also affects package manifest reads: report remains safely failed.
            self.assertEqual(runner.main(["--root", str(self.root), "--output", str(output)]), 1)


if __name__ == "__main__":
    unittest.main()
