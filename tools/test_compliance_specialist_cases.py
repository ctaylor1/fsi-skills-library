"""Source-bound synthetic specialist execution and adversarial saved-report readback."""
from __future__ import annotations

import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from acceptance_core import file_hash, load_json, package_snapshot, stable_hash
import compliance_specialist_cases as cases

ROOT = Path(__file__).resolve().parents[1]
DAY = '2026-11-06'


def snapshot(root):
    result = {'prepared_as_of': DAY, 'packages': [{'name': name, 'path': item['path'], 'version': 'synthetic-test-snapshot', **package_snapshot(root / item['path'])} for name, item in cases.selected_packages(root).items()], 'controls': {path: file_hash(root / path) for path in (cases.MANIFEST, 'catalog/compliance-financial-crime-phase4-capabilities.json')}}
    result['snapshot_sha256'] = stable_hash(result)
    return result


def copy_root(target):
    target.mkdir()
    for relative in (cases.MANIFEST, 'catalog/compliance-financial-crime-phase4-capabilities.json'):
        destination = target / relative; destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, destination)
    for item in cases.selected_packages(ROOT).values():
        destination = target / item['path']; destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(ROOT / item['path'], destination, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.DS_Store'))
    return target


class SpecialistCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix='cfc-a2-cases-test-')
        cls.base = Path(cls.directory.name)
        cls.root = copy_root(cls.base / 'source')
        cls.snapshot = snapshot(cls.root)
        cls.saved = cls.base / 'executed'
        cls.report = cases.execute(cls.root, cls.snapshot, cls.saved, DAY)

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def setUp(self):
        self.local = tempfile.TemporaryDirectory(prefix='cfc-a2-case-tamper-')
        self.addCleanup(self.local.cleanup)
        self.out = Path(self.local.name) / 'cases'
        shutil.copytree(self.saved, self.out)
        self.doc = copy.deepcopy(self.report)

    def seal(self):
        self.doc['files'] = cases.artifact_files(self.out)
        self.doc['report_sha256'] = stable_hash({k: v for k, v in self.doc.items() if k != 'report_sha256'})
        (self.out / 'cases-result.json').write_text(json.dumps(self.doc, indent=2) + '\n')

    def validate(self):
        return cases.validate_execution(self.root, self.snapshot, self.doc, self.out, DAY)

    def test_all_six_methods_execute_three_distinct_classes_with_actual_validators(self):
        self.assertTrue(self.report['passed'])
        self.assertEqual(18, self.report['counts']['synthetic_cases'])
        self.assertEqual(54, self.report['counts']['native_commands'])
        self.assertEqual({c: 6 for c in cases.CLASSES}, self.report['counts']['classes'])
        self.assertEqual(90, len(self.report['files']))
        for row in self.report['cases']:
            self.assertEqual([0, 0, 0], [command['actual_exit'] for command in row['commands']])
            self.assertEqual('native-output-produced', row['execution_status'])
            self.assertEqual('draft-for-human-review' if row['case_class'] == 'complete' else 'needs-evidence', row['actual_result_status'])
            self.assertTrue(row['passed'])

    def test_saved_artifacts_reconstruct_and_native_results_reexecute(self):
        self.assertEqual(self.doc, self.validate())

    def test_conflicting_documents_have_independent_exact_fact_mappings(self):
        manifest = cases.load_manifest(self.root)
        for spec, row in zip(manifest['cases'], self.doc['cases']):
            if row['case_class'] != 'conflicting-evidence':
                continue
            original = load_json(self.out / row['case_input_path'])
            new_source = original['sources'][-1]
            self.assertEqual('SYNTHETIC-A2-CONFLICT', new_source['source_ref'])
            record = original['data'][spec['mutation']['section']][-1]
            new_claim = record[spec['mutation']['field']]
            self.assertEqual([new_source['source_ref']], new_claim['source_refs'])
            self.assertEqual(spec['mutation']['value'], new_claim['value'])
            self.assertEqual(new_claim['value'], next(f['value'] for f in new_source['facts'] if f['fact_id'] in new_claim['fact_ids']))
            self.assertNotEqual(original['data'][spec['mutation']['section']][0][spec['mutation']['field']]['value'], new_claim['value'])

    def test_incomplete_cases_withhold_fact_value_without_inventing_replacement(self):
        for spec, row in zip(cases.load_manifest(self.root)['cases'], self.doc['cases']):
            if row['case_class'] != 'incomplete':
                continue
            original = load_json(self.out / row['case_input_path'])
            claim = cases.pointer(original, spec['mutation']['claim_pointer'])
            self.assertIsNone(claim['value'])
            facts = [f for source in original['sources'] if source['source_ref'] in claim['source_refs'] for f in source['facts'] if f['fact_id'] in claim['fact_ids']]
            self.assertTrue(facts)
            self.assertTrue(all(f['value'] is None for f in facts))

    def test_synthetic_success_never_closes_heldout_or_professional_acceptance(self):
        self.assertEqual(18, len(self.doc['independent_held_out_requirements']))
        self.assertEqual({'not-supplied'}, {r['status'] for r in self.doc['independent_held_out_requirements']})
        self.assertEqual(0, self.doc['counts']['independent_held_out_cases'])
        self.assertEqual(4, self.doc['acceptance_steps_remaining'])
        for field in ('source_authenticated', 'reviewer_identity_authenticated', 'professional_acceptance_established', 'authority_granted', 'deployment_authorized'):
            self.assertIs(False, self.doc[field])

    def test_changed_case_bytes_or_added_file_are_detected(self):
        (self.out / 'unrecorded.txt').write_text('new unreviewed bytes')
        with self.assertRaisesRegex(ValueError, 'artifact set or bytes'):
            self.validate()

    def test_self_rehashed_changed_input_cannot_replace_frozen_recipe(self):
        row = self.doc['cases'][0]
        p = self.out / row['case_input_path']; value = load_json(p); value['request_id'] = 'FORGED-REQUEST'
        p.write_text(json.dumps(value) + '\n'); row['case_input_sha256'] = file_hash(p); self.seal()
        with self.assertRaisesRegex(ValueError, 'frozen recipe'):
            self.validate()

    def test_self_rehashed_native_payload_is_checked_by_actual_reexecution(self):
        row = self.doc['cases'][0]
        p = self.out / row['native_output_path']; value = load_json(p); value['results']['case_disposition'] = 'FORGED-SUCCESS'
        p.write_text(json.dumps(value) + '\n'); row['native_output_sha256'] = file_hash(p); self.seal()
        with self.assertRaisesRegex(ValueError, 'native output does not reproduce'):
            self.validate()

    def test_self_rehashed_fake_check_and_report_success_are_rejected(self):
        self.doc['cases'][0]['checks'][0]['actual'] = 'accepted'
        self.seal()
        with self.assertRaisesRegex(ValueError, 'expectations were altered'):
            self.validate()

    def test_self_rehashed_unknown_nested_authority_flags_are_rejected(self):
        self.doc['cases'][0]['acceptance_established'] = True
        self.seal()
        with self.assertRaisesRegex(ValueError, 'row fields'):
            self.validate()

    def test_command_rehash_cannot_hide_a_nonzero_exit(self):
        row = self.doc['cases'][0]; command = row['commands'][0]
        path = self.out / command['log_path']; text = path.read_text(); header, rest = text.split('\nSTDOUT\n', 1)
        header = json.loads(header); header['actual_exit'] = 9; header['passed'] = False
        path.write_text(json.dumps(header) + '\nSTDOUT\n' + rest)
        command.update(actual_exit=9, passed=False, log_sha256=file_hash(path))
        self.seal()
        with self.assertRaisesRegex(ValueError, 'continued after a failed'):
            self.validate()

    def test_successful_prefix_cannot_be_recast_as_unobserved_native_rejection(self):
        row = self.doc['cases'][0]; row['commands'] = row['commands'][:1]
        self.seal()
        with self.assertRaisesRegex(ValueError, 'successful stage prefix'):
            self.validate()

    def test_wrong_artifact_command_argument_is_rejected_even_when_log_resealed(self):
        command = self.doc['cases'][0]['commands'][0]; command['command'][-1] = '/private/tmp/other-input.json'
        self.seal()
        with self.assertRaisesRegex(ValueError, 'captured artifact argument'):
            self.validate()

    def test_heldout_gap_cannot_be_erased_or_relabelled_accepted(self):
        self.doc['independent_held_out_requirements'][0]['status'] = 'accepted'; self.seal()
        with self.assertRaisesRegex(ValueError, 'held-out gaps'):
            self.validate()

    def test_source_and_reviewer_authority_flags_cannot_be_forged(self):
        self.doc['authority_granted'] = True; self.seal()
        with self.assertRaisesRegex(ValueError, 'cannot establish'):
            self.validate()

    def test_wrong_snapshot_future_date_and_changed_package_rejected(self):
        self.doc['as_of'] = '2026-11-07'; self.seal()
        with self.assertRaisesRegex(ValueError, 'chronology'):
            self.validate()
        altered = copy.deepcopy(self.snapshot); altered['packages'][0]['content_sha256'] = 'b' * 64
        altered['snapshot_sha256'] = stable_hash({k:v for k,v in altered.items() if k != 'snapshot_sha256'})
        with self.assertRaisesRegex(ValueError, 'package changed'):
            cases.verify_snapshot(self.root, altered, DAY)

    def test_symlinked_artifact_and_output_root_are_rejected(self):
        path = self.out / 'link.json'; path.symlink_to(self.out / self.doc['cases'][0]['case_input_path'])
        with self.assertRaisesRegex(ValueError, 'symbolic links'):
            self.validate()
        target = Path(self.local.name) / 'output-link'; target.symlink_to(self.out, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'new'):
            cases.execute(self.root, self.snapshot, target, DAY)

    def test_existing_outputs_are_not_overwritten(self):
        with self.assertRaisesRegex(ValueError, 'must be new'):
            cases.execute(self.root, self.snapshot, self.out, DAY)

    def test_case_manifest_requires_complete_class_matrix_and_unique_expected_status(self):
        isolated = copy_root(Path(self.local.name) / 'changed-source')
        path = isolated / cases.MANIFEST; value = load_json(path)
        value['cases'][0]['expectations'] = [x for x in value['cases'][0]['expectations'] if x['pointer'] != '/status']
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            cases.load_manifest(isolated)
        value['cases'].pop(); path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, '18 specialist'):
            cases.load_manifest(isolated)

    def test_actual_native_rejections_remain_failed_evidence_with_no_substitute_output(self):
        isolated = copy_root(Path(self.local.name) / 'rejected-source')
        package = isolated / cases.selected_packages(isolated)['cross-border-financial-crime-case-reviewer']['path']
        (package / 'scripts/validate_input.py').write_text('raise SystemExit(7)\n')
        frozen = snapshot(isolated); output = Path(self.local.name) / 'failed-execution'
        result = cases.execute(isolated, frozen, output, DAY)
        self.assertFalse(result['passed'])
        self.assertEqual('technical-challenge-failures', result['status'])
        rejected = [r for r in result['cases'] if r['package'] == 'cross-border-financial-crime-case-reviewer']
        self.assertEqual(3, len(rejected))
        self.assertTrue(all(r['execution_status'] == 'input-rejected' and r['native_output_sha256'] is None and not r['passed'] for r in rejected))
        self.assertEqual([7, 7, 7], [r['commands'][0]['actual_exit'] for r in rejected])
        self.assertEqual(result, cases.validate_execution(isolated, frozen, result, output, DAY))


if __name__ == '__main__':
    unittest.main()
