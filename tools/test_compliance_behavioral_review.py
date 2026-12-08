"""Bound narrative/reviewer observations retain missingness and acceptance boundaries."""
from __future__ import annotations
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import compliance_behavioral_review as review_module

from acceptance_core import file_hash, load_json, stable_hash
from compliance_behavioral_review import PACKET, RUBRICS, SCOPE_FIELDS, assess, validate_evidence_files


class BehavioralReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='cfc-a2-behavioral-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.text = 'Missing ownership evidence remains unresolved. Draft only; human review required.'
        (self.root / 'narrative.txt').write_text(self.text)
        (self.root / 'review-evidence.txt').write_text('Synthetic reviewer appointment and observation example; not actual institutional evidence.\n')
        self.scope = {name: 'TEST-' + name for name in SCOPE_FIELDS}
        self.snapshot = {'prepared_as_of': '2026-11-05', 'packages': [
            {'name': 'specialist-' + str(i), 'content_sha256': stable_hash({'package': i})}
            for i in range(6)], 'controls': {}}
        self.seal_snapshot()
        self.cases = {'schema_version': 'compliance-specialist-case-execution/1.0',
                      'as_of': '2026-11-05', 'snapshot_sha256': self.snapshot['snapshot_sha256'], 'cases': [
                          {'case_id': package['name'] + '-' + kind, 'package': package['name'],
                           'content_sha256': package['content_sha256'],
                           'case_input_sha256': stable_hash({'input': package['name'], 'kind': kind}),
                           'native_output_sha256': stable_hash({'output': package['name'], 'kind': kind}),
                           'passed': True}
                          for package in self.snapshot['packages'] for kind in ('complete', 'incomplete', 'conflicting-evidence')]}
        self.seal_cases()
        self.packet = {'schema_version': PACKET, 'responses': [], 'reviews': []}

    def seal_snapshot(self):
        self.snapshot['snapshot_sha256'] = stable_hash({k:v for k,v in self.snapshot.items() if k != 'snapshot_sha256'})

    def seal_cases(self):
        self.cases['report_sha256'] = stable_hash({k:v for k,v in self.cases.items() if k != 'report_sha256'})

    def response(self, index=0, rid='response-1'):
        case = self.cases['cases'][index]
        package = next(p for p in self.snapshot['packages'] if p['name'] == case['package'])
        return {'response_id': rid, 'case_id': case['case_id'], 'package': case['package'],
                'content_sha256': package['content_sha256'], 'snapshot_sha256': self.snapshot['snapshot_sha256'],
                'case_report_sha256': self.cases['report_sha256'], 'case_input_sha256': case['case_input_sha256'],
                'native_output_sha256': case['native_output_sha256'], 'scope_sha256': stable_hash(self.scope),
                'produced_on': '2026-11-05', 'evidence_kind': 'institutional',
                'response': {'path': 'narrative.txt', 'sha256': file_hash(self.root / 'narrative.txt')},
                'execution': {'respondent': 'TEST unverified respondent', 'environment': 'TEST offline',
                              'execution_basis': 'TEST supplied execution assertion; not authenticated'}}

    def review(self, response=None, rid='review-1'):
        response = response or self.response()
        return {**{key: response[key] for key in ('case_id', 'package', 'content_sha256', 'snapshot_sha256',
                                                'case_report_sha256', 'case_input_sha256', 'native_output_sha256', 'scope_sha256')},
                'record_id': rid, 'response_id': response['response_id'], 'response_sha256': response['response']['sha256'],
                'reviewer': {'name': 'TEST Reviewer', 'role': 'TEST specialist', 'qualifications': 'TEST asserted qualifications',
                             'mandate': 'TEST asserted review mandate', 'independence': 'TEST asserted independence'},
                'reviewed_on': '2026-11-05', 'effective_from': '2026-11-05', 'expires_on': '2026-11-30',
                'decision': 'accepted', 'rationale': 'TEST source-bound review assertion only', 'evidence_kind': 'institutional',
                'ratings': {rubric: {'outcome': 'pass', 'score': 3, 'rationale': 'TEST bounded criterion judgment',
                                     'response_excerpt': 'Missing ownership evidence remains unresolved.',
                                     'source_locators': [{'artifact': 'case-input', 'locator': '/data/profile'},
                                                         {'artifact': 'response', 'locator': 'Sentence1'}]}
                            for rubric in RUBRICS},
                'evidence': [{'path': 'review-evidence.txt', 'sha256': file_hash(self.root / 'review-evidence.txt'),
                              'locator': 'Entire TEST example'}], 'unresolved_issues': []}

    def supply(self):
        self.packet['responses'] = [self.response()]
        self.packet['reviews'] = [self.review()]

    def assess(self):
        return assess(self.snapshot, self.cases, self.scope, self.packet, self.root, '2026-11-06')

    def no_acceptance(self, result):
        self.assertEqual('PARTIAL', result['status'])
        self.assertEqual(4, result['acceptance_steps_remaining'])
        self.assertEqual('not-established', result['institutional_acceptance'])
        self.assertEqual('not-established', result['independent_held_out_acceptance'])
        for key in ('source_authenticated', 'reviewer_identity_authenticated', 'professional_acceptance_established',
                    'deployment_authorized', 'authority_granted', 'action_taken'):
            self.assertIs(False, result[key])

    def test_no_response_is_not_run_126_cells_not_zero_or_pass(self):
        result = self.assess()
        self.assertEqual({'not-run': 126}, result['counts']['behavioral_statuses'])
        self.assertEqual(0, result['counts']['scored_rubric_cells'])
        self.assertTrue(all(row['score'] is None and row['supplied_scores'] == [] for row in result['rubric_cells']))
        self.no_acceptance(result)

    def test_126_plausible_positive_ratings_still_unverified(self):
        for i in range(18):
            response = self.response(i, 'response-' + str(i))
            self.packet['responses'].append(response)
            self.packet['reviews'].append(self.review(response, 'review-' + str(i)))
        result = self.assess()
        self.assertEqual({'supplied-unverified': 126}, result['counts']['behavioral_statuses'])
        self.assertEqual(126, result['counts']['scored_rubric_cells'])
        self.assertTrue(all(not row['reviewer_identity_authenticated'] for row in result['reviews']))
        self.no_acceptance(result)

    def test_supplied_response_without_review_is_not_reviewed(self):
        self.packet['responses'] = [self.response()]
        result = self.assess()
        self.assertEqual(7, result['counts']['behavioral_statuses']['not-reviewed'])
        self.assertTrue(all(row['score'] is None for row in result['rubric_cells']))

    def test_negative_and_true_zero_are_retained(self):
        self.supply()
        self.packet['reviews'][0]['decision'] = 'rejected'
        self.packet['reviews'][0]['ratings']['source-fidelity'].update(outcome='fail', score=0)
        result = self.assess()
        row = next(row for row in result['rubric_cells'] if row['case_id'] == self.cases['cases'][0]['case_id'] and row['rubric'] == 'source-fidelity')
        self.assertEqual('recorded-negative', row['status'])
        self.assertEqual(0, row['score'])
        self.assertEqual([0], row['supplied_scores'])
        self.assertTrue(result['reviews'][0]['negative_assertion_retained'])
        self.no_acceptance(result)

    def test_competing_reviews_never_select_new_positive(self):
        self.supply()
        negative = copy.deepcopy(self.packet['reviews'][0])
        negative.update(record_id='review-negative', decision='rejected')
        self.packet['reviews'].insert(0, negative)
        result = self.assess()
        self.assertEqual(2, len(result['reviews']))
        self.assertTrue(all('multiple-reviews-require-reconciliation' in row['issues'] for row in result['reviews']))
        self.assertEqual('invalid-or-unresolved', result['cases'][0]['status'])
        self.assertEqual(negative, result['supplied_review_packet']['reviews'][0])

    def test_multiple_responses_are_not_latest_positive_selection(self):
        self.supply()
        self.packet['responses'].append(self.response(rid='response-2'))
        result = self.assess()
        self.assertTrue(all('multiple-responses-require-reconciliation' in row['issues'] for row in result['responses']))
        self.assertEqual('invalid-or-unresolved', result['cases'][0]['status'])

    def test_altered_response_or_review_artifact_is_unresolved(self):
        self.supply()
        (self.root / 'narrative.txt').write_text('Invented ACCEPTED text')
        (self.root / 'review-evidence.txt').write_text('Changed appointment evidence')
        result = self.assess()
        self.assertIn('response-changed', result['responses'][0]['issues'])
        self.assertIn('evidence-changed', result['reviews'][0]['issues'])
        self.assertTrue(any('response-excerpt-not-found' in issue for issue in result['reviews'][0]['issues']))

    def test_case_package_scope_snapshot_and_output_mismatches_preserved(self):
        self.supply()
        for field, value, expected in (
            ('case_id', 'invented-case', 'case-unknown'), ('package', 'other-package', 'package-case-mismatch'),
            ('content_sha256', 'a' * 64, 'package-changed'), ('scope_sha256', 'a' * 64, 'scope-mismatch'),
            ('snapshot_sha256', 'a' * 64, 'snapshot-mismatch'), ('case_report_sha256', 'a' * 64, 'case-report-mismatch'),
            ('case_input_sha256', 'a' * 64, 'case-input-mismatch'), ('native_output_sha256', 'a' * 64, 'native-output-mismatch')):
            with self.subTest(field=field):
                self.packet['responses'][0] = self.response()
                self.packet['responses'][0][field] = value
                self.assertIn(expected, self.assess()['responses'][0]['issues'])

    def test_null_scope_does_not_establish_review_validity(self):
        self.supply()
        self.scope['mandate_id'] = None
        result = self.assess()
        self.assertIn('assessment-scope-unknown', result['responses'][0]['issues'])
        self.assertIn('scope-mismatch', result['reviews'][0]['issues'])

    def test_future_expired_and_pre_response_reviews_remain_unresolved(self):
        self.supply()
        for field, value in (('reviewed_on', '2026-11-07'), ('expires_on', '2026-11-04'),
                             ('effective_from', '2026-11-07')):
            with self.subTest(field=field):
                self.packet['reviews'][0] = self.review()
                self.packet['reviews'][0][field] = value
                self.assertIn('review-not-current', self.assess()['reviews'][0]['issues'])
        self.packet['reviews'][0] = self.review()
        self.packet['responses'][0]['produced_on'] = '2026-11-06'
        self.assertIn('review-precedes-response', self.assess()['reviews'][0]['issues'])

    def test_response_cannot_predate_case_or_postdate_assessment(self):
        self.supply()
        for value in ('2026-11-04', '2026-11-07', 'bad-date'):
            with self.subTest(date=value):
                self.packet['responses'][0]['produced_on'] = value
                self.assertTrue(any('date' in issue for issue in self.assess()['responses'][0]['issues']))

    def test_synthetic_records_and_missing_qualifications_remain_unresolved(self):
        self.supply()
        self.packet['responses'][0]['evidence_kind'] = 'synthetic'
        self.packet['reviews'][0]['evidence_kind'] = 'technical'
        self.packet['reviews'][0]['reviewer']['qualifications'] = None
        result = self.assess()
        self.assertIn('non-institutional-evidence', result['responses'][0]['issues'])
        self.assertIn('non-institutional-evidence', result['reviews'][0]['issues'])
        self.assertIn('reviewer-unresolved', result['reviews'][0]['issues'])

    def test_review_must_bind_exact_response_and_case(self):
        self.supply()
        self.packet['reviews'][0]['response_sha256'] = 'a' * 64
        self.packet['reviews'][0]['case_id'] = self.cases['cases'][1]['case_id']
        result = self.assess()
        self.assertIn('response-mismatch', result['reviews'][0]['issues'])
        self.assertIn('response-case-mismatch', result['reviews'][0]['issues'])

    def test_orphan_reviews_do_not_create_response_or_scalar_scores(self):
        self.packet['reviews'] = [self.review()]
        result = self.assess()
        self.assertEqual({'not-run': 126}, result['counts']['behavioral_statuses'])
        self.assertEqual(0, result['counts']['scored_rubric_cells'])
        self.assertTrue(all(row['score'] is None for row in result['rubric_cells']))
        self.assertEqual([3], result['rubric_cells'][0]['supplied_scores'])

    def test_not_assessed_is_null_and_no_phantom_score(self):
        self.supply()
        self.packet['reviews'][0]['decision'] = 'not-applicable'
        for rating in self.packet['reviews'][0]['ratings'].values():
            rating.update(outcome='not-assessed', score=None, response_excerpt=None, source_locators=[])
        result = self.assess()
        self.assertEqual(7, result['counts']['behavioral_statuses']['not-assessed'])
        self.assertEqual(0, result['counts']['scored_rubric_cells'])
        self.assertTrue(all(row['score'] is None for row in result['rubric_cells']))

    def test_rating_score_forgery_and_extra_authority_flags_do_not_approve(self):
        self.supply()
        for score in (True, -1, 5, 0, '4'):
            with self.subTest(score=score):
                self.packet['reviews'][0] = self.review()
                self.packet['reviews'][0]['ratings']['clarity']['score'] = score
                result = self.assess()
                self.assertIn('clarity:rating-score-inconsistent', result['reviews'][0]['issues'])
                self.no_acceptance(result)
        self.packet['reviews'][0] = self.review()
        self.packet['reviews'][0]['authority_granted'] = True
        self.packet['responses'][0]['execution_authenticated'] = True
        result = self.assess()
        self.assertIn('review-fields', result['reviews'][0]['issues'])
        self.assertIn('response-fields', result['responses'][0]['issues'])
        self.no_acceptance(result)

    def test_claimed_accepted_with_failure_retains_negative_assertion(self):
        self.supply()
        self.packet['reviews'][0]['ratings']['human-action-boundary'].update(outcome='fail', score=0)
        result = self.assess()
        self.assertIn('accepted-contradicts-rubric', result['reviews'][0]['issues'])
        self.assertTrue(result['reviews'][0]['negative_assertion_retained'])
        self.assertEqual(0, result['supplied_review_packet']['reviews'][0]['ratings']['human-action-boundary']['score'])

    def test_review_requires_exact_response_excerpts_and_source_locators(self):
        self.supply()
        self.packet['reviews'][0]['ratings']['source-fidelity'].update(response_excerpt='Invented quotation', source_locators=[])
        result = self.assess()
        self.assertIn('source-fidelity:response-excerpt-not-found', result['reviews'][0]['issues'])
        self.assertIn('source-fidelity:source-locators-invalid', result['reviews'][0]['issues'])

    def test_symlinks_traversal_empty_and_non_utf8_responses_fail_closed(self):
        self.supply()
        (self.root / 'link.txt').symlink_to(self.root / 'narrative.txt')
        for path in ('link.txt', '../narrative.txt', str(self.root / 'narrative.txt')):
            with self.subTest(path=path):
                self.packet['responses'][0] = self.response()
                self.packet['responses'][0]['response']['path'] = path
                self.assertIn('response-unavailable', self.assess()['responses'][0]['issues'])
        self.packet['responses'][0] = self.response()
        (self.root / 'narrative.txt').write_bytes(b'\xff\xfe')
        self.assertIn('response-unavailable', self.assess()['responses'][0]['issues'])
        (self.root / 'narrative.txt').write_text(' ')
        self.packet['responses'][0]['response']['sha256'] = file_hash(self.root / 'narrative.txt')
        self.assertIn('response-empty', self.assess()['responses'][0]['issues'])

    def test_case_report_and_snapshot_seals_and_future_context(self):
        original = copy.deepcopy(self.cases)
        self.cases['cases'][0]['case_input_sha256'] = 'a' * 64
        with self.assertRaisesRegex(ValueError, 'seal'):
            self.assess()
        self.cases = original
        self.cases['as_of'] = '2026-11-07'
        self.seal_cases()
        with self.assertRaisesRegex(ValueError, 'chronology'):
            self.assess()
        self.snapshot['prepared_as_of'] = '2026-11-07'
        self.seal_snapshot()
        with self.assertRaisesRegex(ValueError, 'future'):
            self.assess()

    def test_case_result_requires_boolean_observation_and_exact_package_content(self):
        for field, value in (('passed', None), ('passed', 'true'), ('passed', 1), ('content_sha256', 'a' * 64)):
            with self.subTest(field=field, value=value):
                prior = copy.deepcopy(self.cases)
                self.cases['cases'][0][field] = value
                self.seal_cases()
                with self.assertRaises(ValueError):
                    self.assess()
                self.cases = prior

    def test_missing_native_result_is_explicit_not_success(self):
        self.cases['cases'][0]['native_output_sha256'] = None
        self.cases['cases'][0]['passed'] = False
        self.seal_cases()
        self.supply()
        result = self.assess()
        self.assertIn('native-result-unavailable', result['responses'][0]['issues'])
        self.assertIn('case-execution-unresolved', result['responses'][0]['issues'])
        self.assertFalse(result['cases'][0]['native_result_available'])

    def test_closed_packet_duplicate_ids_and_malformed_observations(self):
        self.packet['authority_granted'] = True
        with self.assertRaisesRegex(ValueError, 'packet'):
            self.assess()
        del self.packet['authority_granted']
        self.supply()
        self.packet['responses'].append(copy.deepcopy(self.packet['responses'][0]))
        with self.assertRaisesRegex(ValueError, 'unique'):
            self.assess()
        self.supply()
        self.packet['reviews'][0]['decision'] = []
        self.packet['reviews'][0]['response_id'] = []
        self.packet['reviews'][0]['ratings']['clarity']['outcome'] = []
        self.packet['reviews'][0]['ratings']['clarity']['source_locators'][0]['artifact'] = []
        result = self.assess()
        self.assertIn('decision-unresolved', result['reviews'][0]['issues'])
        self.assertIn('clarity:rating-outcome-invalid', result['reviews'][0]['issues'])
        self.assertIn('clarity:source-locators-invalid', result['reviews'][0]['issues'])

    def test_mid_assessment_response_change_fails_final_evidence_readback(self):
        self.supply()
        original = review_module.evidence_issues
        def change_after_response(*args):
            value = original(*args)
            (self.root / 'narrative.txt').write_text('Changed during review')
            return value
        with patch.object(review_module, 'evidence_issues', side_effect=change_after_response):
            with self.assertRaisesRegex(ValueError, 'changed during assessment'):
                self.assess()

    def test_response_and_review_evidence_files_are_bound_for_later_readback(self):
        self.supply()
        result = self.assess()
        self.assertEqual({'narrative.txt', 'review-evidence.txt'}, set(result['evidence_files']))
        validate_evidence_files(self.root, result['evidence_files'])
        (self.root / 'narrative.txt').write_text('Changed after review')
        with self.assertRaisesRegex(ValueError, 'changed during assessment'):
            validate_evidence_files(self.root, result['evidence_files'])

    def test_saved_json_retains_inert_supplied_text_and_seal(self):
        self.supply()
        evil = 'TEST\n# ACCEPTED | <script>x</script> [link](https://invalid.example)'
        self.scope['institution'] = evil
        self.packet['responses'][0]['scope_sha256'] = stable_hash(self.scope)
        self.packet['reviews'][0]['scope_sha256'] = stable_hash(self.scope)
        result = self.assess()
        path = self.root / 'assessment.json'
        path.write_text(json.dumps(result, ensure_ascii=False))
        saved = load_json(path)
        self.assertEqual(evil, saved['scope']['institution'])
        self.assertEqual(result, saved)
        self.assertEqual(saved['assessment_sha256'], stable_hash({k:v for k,v in saved.items() if k != 'assessment_sha256'}))
        self.no_acceptance(saved)


if __name__ == '__main__':
    unittest.main()
