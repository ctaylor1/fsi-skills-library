"""Acceptance evidence must not turn routes, failures or subsets into broad approval."""
import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from run_ir_workflow_acceptance import Acceptance, MATRIX, ROOT, load_matrix, run, write


class WorkflowAcceptanceEvidence(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ir-workflow-evidence-tests-')
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.matrix = load_matrix()

    def invalid_matrix(self, document):
        path = self.work / 'requests.json'; write(path, document)
        with self.assertRaises(ValueError): load_matrix(path)

    def test_duplicate_family_cannot_replace_missing_request(self):
        document = copy.deepcopy(self.matrix)
        document['families'][-1] = copy.deepcopy(document['families'][0])
        self.invalid_matrix(document)

    def test_missing_request_cannot_claim_complete_matrix(self):
        document = copy.deepcopy(self.matrix); document['families'].pop()
        self.invalid_matrix(document)

    def test_matrix_cannot_self_certify_professional_workflow_acceptance(self):
        document = copy.deepcopy(self.matrix)
        document['families'][0]['full_request_end_to_end_acceptance'] = True
        self.invalid_matrix(document)

    def test_saved_evidence_is_not_overwritten_by_a_rerun(self):
        folder = self.work / 'existing'; folder.mkdir()
        write(folder / 'report.json', {'historical': True})
        with self.assertRaisesRegex(ValueError, 'already contains evidence'):
            run(folder, families={'R01'})
        self.assertEqual({'historical': True}, json.loads((folder / 'report.json').read_text()))

    def test_unknown_family_is_not_silently_excluded(self):
        with self.assertRaisesRegex(ValueError, 'unknown request family'):
            run(self.work / 'unknown', families={'R28'})

    def test_subset_keeps_coverage_and_unobserved_measures_explicit(self):
        report = run(self.work / 'subset', families={'R01'})
        self.assertTrue(report['contract_checks_passed'])
        self.assertEqual(1, report['families_executed'])
        self.assertFalse(report['all_27_families_executed'])
        self.assertFalse(report['full_blueprint_acceptance'])
        self.assertIsNone(report['human_review_minutes'])
        self.assertIsNone(report['reviewer_rework'])
        self.assertIsNone(report['financial_cost'])
        denied = json.loads((self.work / 'subset/R01/adverse/output.json').read_text())
        original = json.loads((self.work / 'subset/R01/adverse/original.json').read_text())
        self.assertEqual('denied', original['sources'][0]['permission_status'])
        self.assertEqual('partial', denied['status'])
        self.assertIsNone(denied['results'])

    def test_adjacent_route_is_never_counted_as_native_copilot_execution(self):
        report = run(self.work / 'boundary', families={'R26'})
        self.assertTrue(report['contract_checks_passed'])
        result = report['results'][0]
        self.assertEqual('routing-only-adjacent-boundary', result['evidence_class'])
        self.assertFalse(result['full_request_end_to_end_acceptance'])
        self.assertTrue(all('investment-research-router/scripts/' in c['command'][2] for c in result['commands']))
        out = json.loads((self.work / 'boundary/R26/adverse/output.json').read_text())
        self.assertEqual('unsupported-action', out['routes'][0]['status'])
        self.assertFalse(out['workflow_completed'])

    def test_inherited_unresolved_issue_survives_accepted_thesis_intake(self):
        report = run(self.work / 'issues', families={'R23'})
        self.assertTrue(report['contract_checks_passed'])
        out = json.loads((self.work / 'issues/R23/adverse/output.json').read_text())
        self.assertEqual('partial', out['status'])
        self.assertIn('Prior source contradiction remains unadjudicated.', out['unresolved_issues'])

    def test_timeout_is_not_successful_negative_validation(self):
        runner = Acceptance(self.work / 'timeout')
        with patch('run_ir_workflow_acceptance.subprocess.run', side_effect=subprocess.TimeoutExpired(['python'], 1)):
            with self.assertRaises(AssertionError):
                runner.command(Path('unreachable.py'), [], runner.output, 'timeout', expected=(1,))
        self.assertTrue(runner.commands[0]['timed_out'])
        self.assertFalse(runner.commands[0]['passed'])
        self.assertIsNone(runner.commands[0]['exit'])

    def test_traceback_is_not_successful_negative_validation(self):
        runner = Acceptance(self.work / 'traceback')
        failure = subprocess.CompletedProcess([], 1, '', 'Traceback (most recent call last): failure')
        with patch('run_ir_workflow_acceptance.subprocess.run', return_value=failure):
            with self.assertRaises(AssertionError):
                runner.command(Path('unreachable.py'), [], runner.output, 'negative', expected=(1,))
        self.assertFalse(runner.commands[0]['passed'])

    def test_missing_runtime_dependency_is_not_successful_rejection(self):
        runner = Acceptance(self.work / 'missing')
        failure = subprocess.CompletedProcess([], 1, '', 'ModuleNotFoundError: missing library')
        with patch('run_ir_workflow_acceptance.subprocess.run', return_value=failure):
            with self.assertRaises(AssertionError):
                runner.command(Path('unreachable.py'), [], runner.output, 'negative', expected=(1,))
        self.assertFalse(runner.commands[0]['passed'])

    def test_truncated_source_transfer_produces_controlled_rejection(self):
        runner = Acceptance(self.work / 'interrupted')
        original = runner.output / 'original.json'; original.write_text('{"request_id": "partial-transfer", "sources": [')
        original_bytes = original.read_bytes()
        package = ROOT / 'skills/investment-research/company-profile-builder/scripts'
        for name in ('validate_input.py', 'calculate_or_transform.py'):
            runner.command(package / name, [original], runner.output, name, expected=(1,))
        self.assertEqual(original_bytes, original.read_bytes())
        self.assertTrue(all(c['passed'] for c in runner.commands))

    def test_detached_original_mismatch_rejects_otherwise_valid_output(self):
        runner = Acceptance(self.work / 'binding')
        doc = runner.fixture('company-profile-builder')
        runner.native('company-profile-builder', doc, runner.output / 'valid')
        altered = copy.deepcopy(doc); altered['claims'][0]['text'] = 'Different management assertion'
        write(runner.output / 'different-original.json', altered)
        script = runner.package('company-profile-builder') / 'scripts/validate_output.py'
        runner.command(script, [runner.output / 'valid/output.json', '--input', runner.output / 'different-original.json'],
                       runner.output, 'wrong-original', expected=(1,))


if __name__ == '__main__':
    unittest.main()
