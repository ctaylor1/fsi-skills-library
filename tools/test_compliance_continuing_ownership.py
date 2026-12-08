"""Exercise A4 ownership scope, evidence, and recertification boundaries."""
from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from acceptance_core import file_hash, stable_hash
from compliance_continuing_ownership import RESPONSIBILITIES, assess_ownership
from compliance_deployment_acceptance import SCOPE_FIELDS


class ContinuingOwnershipTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='cfc-a4-ownership-test-')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.evidence = self.root / 'ownership.txt'
        self.evidence.write_text('Synthetic fixture for procedure and owner evidence.\n')
        self.snapshot = {
            'snapshot_sha256': 'a' * 64,
            'packages': [
                {'name': 'package-one', 'content_sha256': 'b' * 64},
                {'name': 'package-two', 'content_sha256': 'c' * 64},
            ],
        }
        self.scope = dict.fromkeys(SCOPE_FIELDS, 'Fixture value')
        self.scope['configuration_sha256'] = 'd' * 64
        self.record = {
            'record_id': 'ownership-one', 'package': 'package-one', 'gate': 'operations',
            'content_sha256': 'b' * 64, 'scope': copy.deepcopy(self.scope),
            'reviewer': {'name': 'Fixture owner', 'role': 'Package control owner', 'authority_basis': 'Test assertion'},
            'reviewed_on': '2026-11-01', 'effective_from': '2026-11-01', 'expires_on': '2027-01-31',
            'decision': 'accepted', 'rationale': 'Test assertion', 'evidence_kind': 'institutional',
            'evidence': [{'path': self.evidence.name, 'sha256': file_hash(self.evidence), 'locator': 'Ownership register'}],
            'unresolved_issues': [],
            'next_recertification_on': '2027-01-01',
            'responsibilities': {key: 'Fixture ' + key for key in RESPONSIBILITIES},
        }

    def assess(self, *records):
        return assess_ownership(self.snapshot, self.scope, list(records), self.root, '2026-11-08')

    def test_each_package_stays_visible_and_current_claim_is_only_unverified(self):
        result = self.assess(self.record)
        self.assertEqual({'supplied-unverified': 1, 'not-supplied': 1}, result['counts']['package_statuses'])
        self.assertEqual(stable_hash(self.record), result['records'][0]['record_sha256'])
        self.assertEqual(stable_hash(self.scope), result['scope_sha256'])
        self.assertFalse(result['ownership_acceptance_established'])
        self.assertFalse(result['authority_granted'])

    def test_overdue_review_is_visible_and_due_today_is_current(self):
        self.record['next_recertification_on'] = '2026-11-07'
        result = self.assess(self.record)
        self.assertEqual('overdue', result['packages'][0]['status'])
        self.assertIn('recertification-overdue', result['records'][0]['issues'])
        self.record['next_recertification_on'] = '2026-11-08'
        self.assertEqual('supplied-unverified', self.assess(self.record)['packages'][0]['status'])

    def test_schedule_outside_ownership_window_and_expired_review_are_unresolved(self):
        self.record['expires_on'] = '2026-11-07'
        result = self.assess(self.record)
        self.assertEqual('invalid-or-unresolved', result['packages'][0]['status'])
        self.assertIn('review-not-current', result['records'][0]['issues'])
        self.assertIn('recertification-window-invalid', result['records'][0]['issues'])

    def test_scope_and_package_mismatch_and_changed_evidence_are_retained(self):
        self.record['scope']['release_id'] = 'Different release'
        self.record['content_sha256'] = 'e' * 64
        self.evidence.write_text('Changed bytes.\n')
        result = self.assess(self.record)
        self.assertEqual('invalid-or-unresolved', result['packages'][0]['status'])
        self.assertTrue({'scope-mismatch', 'package-changed', 'evidence-changed'} <= set(result['records'][0]['issues']))

    def test_missing_owner_and_duties_are_unresolved(self):
        self.record['reviewer']['name'] = None
        del self.record['responsibilities']['incident_response']
        result = self.assess(self.record)
        self.assertTrue({'reviewer-unresolved', 'ownership-responsibilities-incomplete'} <= set(result['records'][0]['issues']))

    def test_negative_and_competing_records_are_preserved(self):
        negative = dict(self.record, record_id='ownership-rejected', decision='rejected')
        self.assertEqual('recorded-negative', self.assess(negative)['packages'][0]['status'])
        result = self.assess(self.record, negative)
        self.assertEqual('invalid-or-unresolved', result['packages'][0]['status'])
        self.assertEqual([self.record, negative], result['supplied_records'])
        self.assertEqual(['ownership-one', 'ownership-rejected'], result['packages'][0]['record_ids'])
        self.assertEqual(['accepted', 'rejected'], [row['decision'] for row in result['records']])

    def test_not_applicable_does_not_satisfy_ownership_for_a_rostered_package(self):
        self.record['decision'] = 'not-applicable'
        result = self.assess(self.record)
        self.assertEqual('invalid-or-unresolved', result['packages'][0]['status'])
        self.assertIn('ownership-applicability-unresolved', result['records'][0]['issues'])


if __name__ == '__main__':
    unittest.main()
