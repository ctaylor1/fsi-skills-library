"""Hedge CLI failures retain no result; supported calculations remain unchanged."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "skills/asset-management/portfolio-hedge-reviewer"
SCRIPT = PACKAGE / "scripts/calculate_or_transform.py"
FIXTURES = PACKAGE / "evals/files"


class HedgeCalculatorCliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hedge-cli-")
        self.addCleanup(self.temporary.cleanup)
        self.work = Path(self.temporary.name)

    def run_script(self, script, arguments=(), input_text=None):
        environment = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
        return subprocess.run(
            [sys.executable, "-B", str(PACKAGE / "scripts" / script), *map(str, arguments)],
            cwd=PACKAGE,
            env=environment,
            input=input_text,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )

    def calculate(self, arguments=(), input_text=None):
        return self.run_script("calculate_or_transform.py", arguments, input_text)

    def assert_controlled_failure(self, result):
        self.assertEqual(result.returncode, 1, result)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("ERROR: "), result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertLess(len(result.stderr), 160)

    def write_request(self, value):
        path = self.work / "input.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def check_result(self, source, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        output = self.work / "output.json"
        output.write_text(result.stdout, encoding="utf-8")
        validation = self.run_script("validate_output.py", [output, "--input", source])
        self.assertEqual(validation.returncode, 0, validation.stdout + validation.stderr)
        return json.loads(result.stdout)

    def module(self):
        spec = importlib.util.spec_from_file_location("hedge_cli_under_test", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_incomplete_engine_request_is_controlled(self):
        result = self.calculate([FIXTURES / "phase7-incomplete-engine.json"])
        self.assert_controlled_failure(result)
        self.assertIn("run validate_input.py", result.stderr)

    def test_unavailable_file_is_controlled_without_path_echo(self):
        path = self.work / "CONFIDENTIAL-ACCOUNT.json"
        result = self.calculate([path])
        self.assert_controlled_failure(result)
        self.assertNotIn(path.name, result.stderr)

    def test_directory_instead_of_file_is_controlled(self):
        self.assert_controlled_failure(self.calculate([self.work]))

    def test_invalid_utf8_file_is_controlled(self):
        path = self.work / "input.json"
        path.write_bytes(b"\xff\xfe")
        self.assert_controlled_failure(self.calculate([path]))

    def test_malformed_json_file_is_controlled(self):
        path = self.work / "input.json"
        path.write_text('{"CONFIDENTIAL-ACCOUNT": ', encoding="utf-8")
        result = self.calculate([path])
        self.assert_controlled_failure(result)
        self.assertNotIn("CONFIDENTIAL-ACCOUNT", result.stderr)

    def test_malformed_json_stdin_is_controlled(self):
        self.assert_controlled_failure(self.calculate(input_text='{"open":'))

    def test_empty_stdin_is_controlled(self):
        self.assert_controlled_failure(self.calculate(input_text=""))

    def test_invalid_root_values_are_controlled(self):
        for source in ["null", "[]", '"not an object"', "NaN"]:
            with self.subTest(source=source):
                self.assert_controlled_failure(self.calculate(input_text=source))

    def test_invalid_legacy_input_is_controlled(self):
        self.assert_controlled_failure(self.calculate([FIXTURES / "hedge_input_noncompliant.json"]))

    def test_validation_error_does_not_echo_sensitive_fields(self):
        source = json.loads((FIXTURES / "hedge_input_example.json").read_text())
        source["as_of"] = "CONFIDENTIAL-CLIENT-DATE"
        result = self.calculate([self.write_request(source)])
        self.assert_controlled_failure(result)
        self.assertNotIn("CONFIDENTIAL-CLIENT-DATE", result.stderr)

    def test_unknown_extension_does_not_fall_back_to_linear(self):
        source = json.loads((FIXTURES / "advanced_derivatives.json").read_text())
        source["extension"] = "unapproved-extension"
        self.assert_controlled_failure(self.calculate([self.write_request(source)]))

    def test_legacy_golden_output_unchanged_and_validated(self):
        source = FIXTURES / "hedge_input_example.json"
        actual = self.check_result(source, self.calculate([source]))
        self.assertEqual(actual, json.loads((FIXTURES / "hedge_packet_example.json").read_text()))

    def test_advanced_golden_output_unchanged_and_validated(self):
        source = FIXTURES / "advanced_derivatives.json"
        actual = self.check_result(source, self.calculate([source]))
        self.assertEqual(actual, json.loads((FIXTURES / "advanced_derivatives_output.json").read_text()))

    def test_successful_stdin_matches_file_result(self):
        source = FIXTURES / "hedge_input_example.json"
        actual = self.check_result(source, self.calculate(input_text=source.read_text()))
        self.assertEqual(actual, json.loads((FIXTURES / "hedge_packet_example.json").read_text()))

    def test_complete_request_with_unavailable_results_is_not_cli_failure(self):
        source = json.loads((FIXTURES / "advanced_derivatives.json").read_text())
        source["engine_result"] = None
        source["independent_benchmark"] = None
        path = self.write_request(source)
        actual = self.check_result(path, self.calculate([path]))
        review = actual["results"]["engine_review"]
        self.assertEqual(review["status"], "unavailable")
        self.assertIsNone(review["values"])
        self.assertFalse(review["engine_invoked"])
        self.assertEqual(actual["results"]["comparison"], [])
        self.assertFalse(actual["results"]["trade_authorized"])

    def test_selftest_is_unchanged(self):
        result = self.calculate(["--selftest"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertIn("calculate selftest: 0 error(s)", result.stdout)

    def test_compute_exception_api_still_raises(self):
        with self.assertRaisesRegex(ValueError, "missing top-level field"):
            self.module().compute({})

    def test_cli_does_not_hide_programming_or_dependency_errors(self):
        for error in [RuntimeError("programming failure"), TypeError("programming failure"), OSError("dependency failure")]:
            with self.subTest(error=type(error).__name__):
                module = self.module()
                with (
                    mock.patch.object(module, "compute", side_effect=error),
                    mock.patch.object(sys, "stdin", io.StringIO("{}")),
                    self.assertRaises(type(error)),
                    contextlib.redirect_stdout(io.StringIO()),
                ):
                    module.main([])


if __name__ == "__main__":
    unittest.main()
