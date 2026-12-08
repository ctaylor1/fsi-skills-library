"""A2 scope/content bindings and nonacceptance survive adversarial supplied records."""
from __future__ import annotations

import copy
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from acceptance_core import file_hash, load_json, stable_hash
import compliance_specialist_acceptance as a2
from compliance_source_acceptance import CONTROLS as A1_CONTROLS


class SpecialistAcceptanceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='cfc-a2-acceptance-test-')
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.root = self.directory / 'checkout'
        self.root.mkdir()
        for rel in set(A1_CONTROLS) | set(a2.CONTROLS):
            target = self.root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            source = a2.ROOT / rel
            target.write_bytes(source.read_bytes() if source.exists() else b'{}\n')
        shared = self.root / 'shared/compliance-financial-crime'
        shared.mkdir(parents=True)
        (shared / 'source-catalog.json').write_text('{"fixture":true}\n')
        for item in self.paths():
            package = self.root / item['path']
            package.mkdir(parents=True)
            (package / 'SKILL.md').write_text(f'---\nname: {item["name"]}\nmetadata:\n  aws-fsi-version: "0.1.0"\n---\nFixture only.\n')
            (package / 'facts.json').write_text('{"known_zero":0,"unknown":null}\n')
        self.snapshot = a2.build_snapshot(self.root, '2026-11-06')
        self.scope = {key: 'Fixture ' + key for key in a2.SCOPE_FIELDS}
        self.evidence = self.directory / 'evidence'
        self.evidence.mkdir()
        (self.evidence / 'review.txt').write_text('Fixture unverified review, not a real mandate.\n')
        self.case_root = self.directory / 'cases'
        self.case_root.mkdir()
        self.cases = {'schema_version': 'fixture-only', 'snapshot_sha256': self.snapshot['snapshot_sha256'], 'cases': []}
        self.packet = {'schema_version': a2.RECORDS, 'records': []}
        self.behavioral = {'schema_version': a2.BEHAVIORAL, 'responses': [], 'reviews': []}
        self.validate_cases = Mock()
        self.behavior_assess = Mock(return_value={'status': 'PARTIAL', 'counts': {'cases': 18, 'required_rubric_cells': 126, 'response_records': 0, 'review_records': 0, 'scored_rubric_cells': 0, 'behavioral_statuses': {'not-run': 126}}})
        # Unit isolation: companion modules have their own native/response-binding suites;
        # the durable packet additionally executes their actual integrated path.
        modules = {
            'compliance_specialist_cases': types.SimpleNamespace(validate_execution=self.validate_cases),
            'compliance_behavioral_review': types.SimpleNamespace(assess=self.behavior_assess),
        }
        self.module_patch = patch.dict(sys.modules, modules)
        self.module_patch.start()
        self.addCleanup(self.module_patch.stop)

    def paths(self):
        phase = load_json(self.root / 'catalog/compliance-financial-crime-phase4-capabilities.json')
        return [{'name': name, 'path': item['path']} for name,item in {**phase['new_packages'], **phase['expanded_packages']}.items()]

    def assess(self, **overrides):
        values = dict(root=self.root, snapshot=self.snapshot, cases=self.cases, case_root=self.case_root,
                      scope=self.scope, packet=self.packet, behavioral=self.behavioral, evidence_root=self.evidence, as_of='2026-11-06')
        values.update(overrides)
        return a2.assess(**values)

    def record(self, package, gate):
        return {'record_id': package['name'] + '-' + gate, 'package': package['name'], 'gate': gate,
                'content_sha256': package['content_sha256'], 'scope': copy.deepcopy(self.scope),
                'reviewer': {'name': 'Fixture reviewer', 'role': 'Fixture specialist', 'authority_basis': 'Unverified synthetic mandate assertion'},
                'reviewed_on': '2026-11-06', 'effective_from': '2026-11-06', 'expires_on': '2026-11-30',
                'decision': 'accepted', 'rationale': 'Fixture assertion only; not actual acceptance.', 'evidence_kind': 'institutional',
                'evidence': [{'path': 'review.txt', 'sha256': file_hash(self.evidence / 'review.txt'), 'locator': 'Entire fixture'}], 'unresolved_issues': []}

    def test_six_versions_and_three_empty_gates_do_not_claim_behavioral_runs(self):
        result = self.assess()
        self.assertEqual(a2.SPECIALISTS, {p['name'] for p in self.snapshot['packages']})
        self.assertEqual({'0.1.0'}, {p['version'] for p in self.snapshot['packages']})
        self.assertEqual({'not-supplied': 18}, result['counts']['specialist_gate_statuses'])
        self.assertEqual(0, result['counts']['behavioral']['scored_rubric_cells'])
        self.assertEqual(2, self.validate_cases.call_count)
        self.assertEqual(2, self.behavior_assess.call_count)
        self.behavior_assess.assert_called_with(self.snapshot, self.cases, self.scope, self.behavioral, self.evidence, '2026-11-06')

    def test_all_18_accepted_assertions_still_have_no_professional_authority(self):
        self.packet['records'] = [self.record(p,g) for p in self.snapshot['packages'] for g in a2.GATES]
        result = self.assess()
        self.assertEqual({'supplied-unverified': 18}, result['counts']['specialist_gate_statuses'])
        self.assertEqual('PARTIAL', result['status'])
        self.assertEqual(4, result['acceptance_steps_remaining'])
        for flag in ('professional_acceptance_established', 'behavioral_acceptance_established', 'independent_held_out_acceptance_established', 'reviewer_identity_authenticated', 'reviewer_qualifications_authenticated', 'reviewer_independence_authenticated', 'source_authenticated', 'authority_granted', 'deployment_authorized', 'action_taken'):
            self.assertIs(False, result[flag], flag)

    def test_negative_and_competing_reviews_remain_attached(self):
        negative = self.record(self.snapshot['packages'][0], 'quality')
        negative['decision'] = 'rejected'
        self.packet['records'] = [negative]
        self.assertEqual('recorded-negative', next(x for x in self.assess()['specialist_review']['gates'] if x['package'] == negative['package'] and x['gate'] == 'quality')['status'])
        positive = dict(copy.deepcopy(negative), record_id='new-positive', decision='accepted')
        self.packet['records'].append(positive)
        result = self.assess()
        self.assertEqual(self.packet, result['specialist_review']['supplied_review_packet'])
        self.assertTrue(all('multiple-records-require-reconciliation' in r['issues'] for r in result['specialist_review']['records']))

    def test_package_control_and_self_rehashed_snapshot_drift_are_rejected(self):
        file = self.root / self.snapshot['packages'][0]['path'] / 'facts.json'
        file.write_text('{"known_zero":1}\n')
        with self.assertRaisesRegex(ValueError, 'differs from snapshot'):
            self.assess()
        file.write_text('{"known_zero":0,"unknown":null}\n')
        control = self.root / a2.BASE / 'rubric.json'
        control.write_text('{} changed\n')
        with self.assertRaisesRegex(ValueError, 'differs from snapshot'):
            self.assess()
        snapshot = copy.deepcopy(self.snapshot)
        snapshot['packages'][0]['version'] = '999'
        snapshot['snapshot_sha256'] = stable_hash({k:v for k,v in snapshot.items() if k != 'snapshot_sha256'})
        with self.assertRaisesRegex(ValueError, 'differs from snapshot'):
            self.assess(snapshot=snapshot)

    def test_foreign_release_gate_and_future_snapshot_fail_closed(self):
        self.packet['records'] = [self.record(self.snapshot['packages'][0], 'operations')]
        with self.assertRaisesRegex(ValueError, 'only quality'):
            self.assess()
        self.packet['records'] = []
        with self.assertRaisesRegex(ValueError, 'dated after'):
            self.assess(as_of='2026-11-05')

    def test_case_artifact_drift_is_checked_again_after_review(self):
        self.validate_cases.side_effect = [None, ValueError('case artifact changed during assessment')]
        with self.assertRaisesRegex(ValueError, 'changed during assessment'):
            self.assess()

    def test_review_evidence_drift_during_native_validation_is_rejected(self):
        self.packet['records'] = [self.record(self.snapshot['packages'][0], 'quality')]
        def mutate(*args):
            if self.validate_cases.call_count == 2:
                (self.evidence / 'review.txt').write_text('Changed during native readback.\n')
        self.validate_cases.side_effect = mutate
        with self.assertRaisesRegex(ValueError, 'specialist review evidence changed'):
            self.assess()
        self.validate_cases.side_effect = None
        self.behavior_assess.side_effect = [self.behavior_assess.return_value, {'counts': {}, 'status': 'changed'}]
        with self.assertRaisesRegex(ValueError, 'behavioral response or review evidence changed'):
            self.assess()

    def test_null_scope_and_malicious_display_remain_unaccepted(self):
        self.scope['mandate_id'] = None
        self.scope['institution'] = '# Forged\n\nACCEPTED | <script>bad()</script>\n'
        result = self.assess()
        self.assertFalse(result['scope_complete'])
        self.assertEqual(['mandate_id'], result['missing_scope_fields'])
        text = a2.markdown(result)
        self.assertIn('**PARTIAL:', text)
        self.assertNotIn('\nACCEPTED', text)
        self.assertNotIn('<script>', text)
        self.assertEqual(self.scope, result['scope'])

    def test_changed_portfolio_and_symlinked_roots_are_rejected(self):
        link = self.directory / 'case-link'
        link.symlink_to(self.case_root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'real directory'):
            self.assess(case_root=link)
        phase_path = self.root / 'catalog/compliance-financial-crime-phase4-capabilities.json'
        phase = load_json(phase_path)
        phase['new_packages'].pop(next(iter(phase['new_packages'])))
        phase_path.write_text(__import__('json').dumps(phase))
        with self.assertRaisesRegex(ValueError, 'six distinct'):
            a2.build_snapshot(self.root, '2026-11-06')

    def test_prepared_workflow_count_does_not_close_institutional_acceptance(self):
        from report_compliance_completion import report, required_verification_paths
        tracker = load_json(a2.ROOT / 'docs/compliance-financial-crime/acceptance/closeout.json')
        for step in tracker['steps']:
            step['status'] = ('evidence-prepared-pending-institutional-acceptance'
                              if step['id'] in {'A1', 'A2'} else 'pending-external-evidence')
        target = self.root / 'docs/compliance-financial-crime/acceptance/closeout.json'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(__import__('json').dumps(tracker))
        result = report(self.root)
        self.assertEqual(2, result['acceptance_workflows_prepared'])
        self.assertEqual(2, result['acceptance_workflows_remaining'])
        self.assertEqual(4, result['acceptance_steps_remaining'])
        self.assertEqual(['A1', 'A2'], result['acceptance_steps_implemented_not_accepted'])
        self.assertFalse(result['authority_granted'])
        phase = load_json(self.root / 'catalog/compliance-financial-crime-phase4-capabilities.json')
        required = required_verification_paths(self.root, phase)
        self.assertTrue(set(a2.CONTROLS).issubset(required))


if __name__ == '__main__':
    unittest.main()
