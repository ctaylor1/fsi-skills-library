"""Exercise A3 release binding and review evidence at the assessment entry point."""
from __future__ import annotations

import copy
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from acceptance_core import file_hash
import compliance_deployment_acceptance as a3


class DeploymentAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = a3.build_snapshot(a3.ROOT, '2026-11-07')

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='cfc-a3-review-test-')
        self.addCleanup(temporary.cleanup)
        self.evidence = Path(temporary.name)
        self.configuration = self.evidence / 'config.json'
        self.configuration.write_text('{"environment":"synthetic-test","writes":false}\n')
        self.ref = {'path': self.configuration.name, 'sha256': file_hash(self.configuration), 'locator': 'Whole fixture'}
        self.scope = {key: 'Fixture ' + key for key in a3.SCOPE_FIELDS}
        self.scope['configuration_sha256'] = self.ref['sha256']
        self.packet = {'schema_version': a3.RECORDS, 'snapshot_sha256': self.snapshot['snapshot_sha256'],
                       'configuration': self.ref, 'records': []}
        self.rehearsal = {'report_sha256': 'f' * 64, 'status': 'local-rehearsal-complete', 'passed': True,
                          'counts': {'cases': 1, 'passed_cases': 1}}
        self.validate = Mock()
        patcher = patch.dict(sys.modules, {'compliance_operations_rehearsal': types.SimpleNamespace(validate=self.validate)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def assess(self, **overrides):
        params = dict(root=a3.ROOT, snapshot=self.snapshot, scope=self.scope, packet=self.packet,
                      evidence_root=self.evidence, rehearsal=self.rehearsal, rehearsal_root=self.evidence,
                      as_of='2026-11-07')
        params.update(overrides)
        return a3.assess(**params)

    def record(self, gate='operations'):
        package = self.snapshot['packages'][0]
        return {
            'record_id': 'fixture-' + gate, 'package': package['name'], 'gate': gate,
            'content_sha256': package['content_sha256'], 'scope': copy.deepcopy(self.scope),
            'reviewer': {'name': 'Fixture reviewer', 'role': 'Fixture role', 'authority_basis': 'Supplied test assertion'},
            'reviewed_on': '2026-11-07', 'effective_from': '2026-11-07', 'expires_on': '2026-11-30',
            'decision': 'accepted', 'rationale': 'Synthetic test assertion for the package and target',
            'evidence_kind': 'institutional', 'evidence': [copy.deepcopy(self.ref)], 'unresolved_issues': [],
        }

    def test_empty_preparation_scope_keeps_all_138_reviews_open(self):
        self.packet['configuration'] = None
        result = self.assess(scope=dict.fromkeys(a3.SCOPE_FIELDS))
        self.assertEqual(46, result['counts']['packages'])
        self.assertEqual({'not-supplied': 138}, result['counts']['gate_statuses'])
        self.assertEqual(12, len(result['missing_scope_fields']))
        self.assertEqual(4, result['acceptance_steps_remaining'])
        self.assertEqual('not-supplied', result['configuration']['status'])

    def test_matching_configuration_only_supports_unverified_assertions(self):
        self.packet['records'] = [self.record(gate) for gate in a3.GATES]
        result = self.assess()
        self.assertEqual({'not-supplied': 135, 'supplied-unverified': 3}, result['counts']['gate_statuses'])
        self.assertEqual('supplied-unverified', result['configuration']['status'])
        self.assertEqual('PARTIAL', result['status'])
        for key in ('enterprise_access_authenticated', 'institutional_environment_tested',
                    'operational_acceptance_established', 'authority_granted', 'deployment_authorized', 'action_taken'):
            self.assertIs(False, result[key])

    def test_wrong_release_or_snapshot_cannot_carry_reviews_forward(self):
        self.packet['records'] = [self.record()]
        scope = dict(self.scope, release_id='Changed release')
        self.assertIn('scope-mismatch', self.assess(scope=scope)['records'][0]['issues'])
        self.packet['snapshot_sha256'] = 'e' * 64
        with self.assertRaisesRegex(ValueError, 'bind the current snapshot'):
            self.assess()

    def test_configuration_bytes_and_negative_reviews_are_preserved(self):
        negative = self.record()
        negative['decision'] = 'rejected'
        positive = self.record()
        positive['record_id'] = 'another-review'
        self.packet['records'] = [negative, positive]
        self.configuration.write_text('{"changed":true}\n')
        result = self.assess()
        self.assertEqual(['rejected', 'accepted'], [record['decision'] for record in result['records']])
        self.assertEqual(self.packet, result['supplied_review_packet'])
        self.assertTrue(all('configuration-changed' in record['issues'] for record in result['records']))
        self.assertEqual(1, result['counts']['gate_statuses']['invalid-or-unresolved'])

    def test_configuration_symlink_and_wildcard_scope_fail_closed(self):
        self.packet['records'] = [self.record()]
        alias = self.evidence / 'alias'
        alias.symlink_to(self.configuration)
        self.ref['path'] = alias.name
        self.assertIn('configuration-unavailable', self.assess()['records'][0]['issues'])
        with self.assertRaisesRegex(ValueError, 'pinned target'):
            self.assess(scope=dict(self.scope, environment_id='*'))

    def test_configuration_drift_during_rehearsal_blocks_saved_assessment(self):
        self.packet['records'] = [self.record()]
        self.validate.side_effect = lambda *args: self.configuration.write_text('changed')
        with self.assertRaisesRegex(ValueError, 'changed during assessment'):
            self.assess()


if __name__ == '__main__':
    unittest.main()
