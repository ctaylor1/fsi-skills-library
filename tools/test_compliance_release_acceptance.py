"""Exercise A4 release prerequisites and evidence coverage at the assessment boundary."""
from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from acceptance_core import file_hash, load_json
import compliance_release_acceptance as a4


class ReleaseAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = a4.build_snapshot(a4.ROOT, '2026-11-08')

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='cfc-a4-review-test-')
        self.addCleanup(temporary.cleanup)
        self.evidence = Path(temporary.name)
        self.configuration = self.evidence / 'configuration.json'
        self.configuration.write_text('{"synthetic":true,"writes":false}\n')
        self.ref = {'path': self.configuration.name, 'sha256': file_hash(self.configuration),
                    'locator': 'Whole synthetic test record'}
        self.scope = {key: 'Fixture ' + key for key in a4.SCOPE_FIELDS}
        self.scope['configuration_sha256'] = self.ref['sha256']
        self.packet = {'schema_version': a4.RECORDS, 'snapshot_sha256': self.snapshot['snapshot_sha256'],
                       'configuration': self.ref, 'dispositions': [], 'ownership': []}

    def assess(self):
        return a4.assess(a4.ROOT, self.snapshot, self.scope, self.packet, self.evidence, '2026-11-08')

    def disposition(self, step):
        return {'record_id': 'fixture-' + step, 'step': step, 'snapshot_sha256': self.snapshot['snapshot_sha256'],
                'scope': copy.deepcopy(self.scope),
                'reviewer': {'name': 'Fixture reviewer', 'role': 'Fixture role', 'authority_basis': 'Test assertion'},
                'reviewed_on': '2026-11-08', 'effective_from': '2026-11-08', 'expires_on': '2026-12-31',
                'decision': 'accepted', 'rationale': 'Synthetic test assertion for exact scope',
                'evidence_kind': 'institutional', 'evidence': [copy.deepcopy(self.ref)], 'unresolved_issues': []}

    def populate(self):
        self.packet['dispositions'] = [self.disposition(step) for step in a4.STEP_GATES]
        for package in self.snapshot['packages']:
            owner = self.disposition(package['name'])
            del owner['step'], owner['snapshot_sha256']
            owner.update({'package': package['name'], 'content_sha256': package['content_sha256'],
                          'gate': 'operations', 'next_recertification_on': '2026-12-01',
                          'responsibilities': {key: 'Fixture procedure' for key in
                                               ('source_updates', 'change_control', 'incident_response', 'recertification')}})
            self.packet['ownership'].append(owner)

    def test_preparation_preserves_missing_institutional_inputs(self):
        output = self.evidence / 'prepared'
        assessment = a4.prepare(a4.ROOT, output, '2026-11-08')
        self.assertEqual({'not-supplied': 4}, assessment['counts']['disposition_statuses'])
        self.assertEqual({'not-supplied': 46}, assessment['counts']['ownership_statuses'])
        self.assertEqual(12, len(assessment['evidence_due']['scope_fields']))
        self.assertEqual(4, assessment['acceptance_steps_remaining'])
        inventory = load_json(output / 'candidate-inventory.json')
        self.assertEqual(46, len(inventory['packages']))
        self.assertEqual(list(a4.HISTORY), [row['step'] for row in inventory['historical_evidence']])

    def test_release_requires_prior_dispositions_and_current_ownership(self):
        self.packet['dispositions'] = [self.disposition('A4')]
        result = self.assess()
        self.assertEqual('invalid-or-unresolved', result['dispositions'][-1]['status'])
        self.assertEqual(['continuing-ownership-incomplete', 'prerequisite-dispositions-incomplete'],
                         result['disposition_records'][0]['issues'])
        self.assertEqual('accepted', result['disposition_records'][0]['decision'])

    def test_all_favorable_submissions_confer_no_release_authority(self):
        self.populate()
        result = self.assess()
        self.assertEqual({'supplied-unverified': 4}, result['counts']['disposition_statuses'])
        self.assertEqual({'supplied-unverified': 46}, result['counts']['ownership_statuses'])
        self.assertTrue(result['evidence_due']['institutional_authentication_and_decision'])
        self.assertEqual(4, result['acceptance_steps_remaining'])
        for key in ('institutional_approval_authenticated', 'reviewer_identity_authenticated',
                    'deployment_authorized', 'release_performed', 'authority_granted'):
            self.assertIs(False, result[key])

    def test_configuration_change_invalidates_favorable_dispositions(self):
        self.populate()
        self.configuration.write_text('changed')
        result = self.assess()
        self.assertTrue(result['evidence_due']['configuration'])
        self.assertEqual({'invalid-or-unresolved': 4}, result['counts']['disposition_statuses'])
        self.assertIn('configuration-changed', result['disposition_records'][-1]['issues'])

    def test_competing_prerequisite_keeps_original_adverse_decision(self):
        self.populate()
        adverse = dict(self.disposition('A2'), record_id='competing-A2', decision='rejected')
        self.packet['dispositions'].append(adverse)
        result = self.assess()
        self.assertEqual('invalid-or-unresolved', result['dispositions'][1]['status'])
        self.assertEqual('rejected', result['disposition_records'][-1]['decision'])
        self.assertIn('prerequisite-dispositions-incomplete', result['disposition_records'][-2]['issues'])
        self.assertEqual(self.packet, result['supplied_review_packet'])

    def test_release_cannot_predate_supporting_review_or_effectivity(self):
        self.populate()
        self.packet['dispositions'][-1]['effective_from'] = '2026-11-07'
        result = self.assess()
        self.assertEqual(['release-decision-predates-supporting-review'], result['disposition_records'][-1]['issues'])

    def test_foreign_snapshot_cannot_be_rebound_through_the_packet(self):
        self.packet['dispositions'] = [dict(self.disposition('A1'), snapshot_sha256='1' * 64)]
        self.assertIn('disposition-snapshot-mismatch', self.assess()['disposition_records'][0]['issues'])
        self.packet['snapshot_sha256'] = '1' * 64
        with self.assertRaisesRegex(ValueError, 'bind the current snapshot'):
            self.assess()


if __name__ == '__main__':
    unittest.main()
