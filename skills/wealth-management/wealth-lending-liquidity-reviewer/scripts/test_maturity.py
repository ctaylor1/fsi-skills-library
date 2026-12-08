"""Independent numerical and adverse assertions for dated principal repayment resources."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from domain import build, validate, validate_output


class MaturityTests(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((Path(__file__).resolve().parents[1] / 'evals/files/maturity.json').read_text())
        self.loan = self.doc['loan_options'][0]
        self.review = self.loan['maturity_review']

    def output(self):
        return build(self.doc)

    def assessment(self):
        return self.output()['result']['loan_alternatives'][0]['maturity_assessment']

    def test_separate_maturity_with_reserved_late_and_conditional_resources(self):
        a = self.assessment()
        self.assertEqual(a['due_date'], '2028-11-16')
        self.assertTrue(a['term_beyond_projection'])
        self.assertEqual(a['principal_due'], '40000.00')
        self.assertEqual(a['identified_eligible_resources'], '23000.00')  # 18000-3000 +9000-1000
        self.assertEqual(a['principal_resource_gap'], '17000.00')
        self.assertEqual(a['total_amount_due'], '40210.00')
        self.assertEqual(a['total_payment_gap'], '17210.00')
        self.assertEqual([r['qualification'] for r in a['resources']], ['eligible', 'eligible', 'excluded', 'excluded'])
        out = self.output()
        self.assertEqual(validate_output(out), [])
        p = out['result']['loan_alternatives'][0]['scenarios'][0]['loan_projection']
        self.assertEqual(len(p['months']), 12)
        self.assertEqual(p['ending_principal'], '40000.00')
        self.assertEqual(p['horizon_financing_cost'], '2340.00')
        self.assertEqual(p['maturity_funding_gap'], '0.00')

    def test_unknown_rate_does_not_erase_known_principal(self):
        self.loan['annual_rate_pct'] = None
        out = self.output()
        self.assertIsNone(out['result']['loan_alternatives'][0]['scenarios'][0]['loan_projection'])
        self.assertEqual(self.assessment()['principal_resource_gap'], '17000.00')

    def test_legacy_gap_outside_horizon_without_inventing_calendar_date(self):
        del self.loan['maturity_review']
        self.loan.update(maturity_funding='0.00', annual_rate_pct=None)
        a = self.assessment()
        self.assertEqual(a['legacy_principal_gap'], '40000.00')
        self.assertEqual(a['contractual_interest_only_principal'], '40000.00')
        self.assertIsNone(a['due_date'])
        self.assertIsNone(a['principal_resource_gap'])
        self.assertIsNone(a['total_payment_gap'])
        self.assertEqual(a['resource_coverage'], 'unknown')
        self.assertIn('maturity-funding-gap', {f['code'] for f in self.output()['findings']})

    def test_unknown_legacy_amount_is_not_zero_and_uncited_scalar_not_qualified(self):
        del self.loan['maturity_review']
        self.loan['maturity_funding'] = None
        self.assertIsNone(self.assessment()['legacy_principal_gap'])
        self.loan.update(maturity_funding='0', source_ids=[])
        self.assertIsNone(self.assessment()['legacy_principal_gap'])

    def test_other_amount_unknown_preserves_principal_gap(self):
        self.review['other_amount_due'] = None
        a = self.assessment()
        self.assertEqual(a['principal_resource_gap'], '17000.00')
        self.assertIsNone(a['total_amount_due'])
        self.assertIsNone(a['total_payment_gap'])

    def test_partial_inventory_retains_only_identified_gap(self):
        self.review['resource_coverage'] = 'partial'
        a = self.assessment()
        self.assertEqual(a['identified_eligible_resources'], '23000.00')
        self.assertEqual(a['gap_to_identified_resources'], '17000.00')
        self.assertIsNone(a['principal_resource_gap'])

    def test_unknown_amount_date_unit_or_encumbrance_prevents_complete_gap(self):
        for field in ('amount', 'reserved_elsewhere', 'available_date', 'available_through', 'currency', 'unencumbered', 'overlap_links'):
            with self.subTest(field=field):
                doc = deepcopy(self.doc)
                doc['loan_options'][0]['maturity_review']['resources'][0][field] = None
                a = build(doc)['result']['loan_alternatives'][0]['maturity_assessment']
                self.assertEqual(a['identified_eligible_resources'], '8000.00')
                self.assertIsNone(a['principal_resource_gap'])
                self.assertEqual(a['resources'][0]['qualification'], 'unknown')

    def test_exact_date_boundary_and_expired_resource(self):
        self.review['resources'] = [self.review['resources'][0]]
        r = self.review['resources'][0]
        r.update(available_date='2028-11-16', available_through='2028-11-16')
        self.assertEqual(self.assessment()['identified_eligible_resources'], '15000.00')
        r.update(available_date='2028-11-15', available_through='2028-11-15')
        self.assertEqual(self.assessment()['principal_resource_gap'], '40000.00')

    def test_missing_due_date_never_derived_from_periods(self):
        self.review['due_date'] = None
        a = self.assessment()
        self.assertIsNone(a['due_date'])
        self.assertIsNone(a['identified_eligible_resources'])
        self.assertIsNone(a['principal_resource_gap'])

    def test_no_current_cash_collateral_sale_proceeds_or_refinancing_reuse(self):
        for update in [{'economic_resource_id': 'household-current-cash'}, {'economic_resource_id': 'COLLATERAL-A'},
                       {'economic_resource_id': 'SALE-A'}, {'overlap_links': ['cash:already-allocated']},
                       {'kind': 'refinancing'}, {'kind': 'projected-surplus'}, {'unencumbered': False}]:
            with self.subTest(update=update):
                doc = deepcopy(self.doc)
                review = doc['loan_options'][0]['maturity_review']
                review['resources'] = [review['resources'][0]]
                review['resources'][0].update(update)
                a = build(doc)['result']['loan_alternatives'][0]['maturity_assessment']
                self.assertEqual(a['identified_eligible_resources'], '0.00')
                self.assertEqual(a['principal_resource_gap'], '40000.00')

    def test_date_scoped_inventory_replaces_legacy_scalar(self):
        self.loan['maturity_funding'] = '999999.00'
        a = self.assessment()
        self.assertEqual(a['legacy_principal_gap'], '0.00')
        self.assertEqual(a['principal_resource_gap'], '17000.00')

    def test_overlap_decision_preserves_independent_cash_sale_and_collateral_sources(self):
        targets = [('household-current-cash', self.doc['liquid_resources']),
                   ('SALE-A', self.doc['liquidation_options'][0]),
                   ('COLLATERAL-A', self.loan['collateral'][0])]
        self.review['resources'] = [self.review['resources'][0]]
        for index, (identity, row) in enumerate(targets):
            sid = 'overlap-source-' + str(index)
            self.doc['sources'].append(dict(source_id=sid, reference='synthetic:distinct-overlap-record',
                                            owner='Synthetic source steward', as_of='2026-11-08', valid_until='2026-12-01'))
            row['source_ids'] = [sid]
            self.review['resources'][0]['economic_resource_id'] = identity
            a = self.assessment()
            self.assertIn(sid, a['source_ids'])
            self.assertEqual(a['resources'][0]['overlap_source_ids'], [sid])
            self.assertEqual(a['principal_resource_gap'], '40000.00')
            row['source_ids'] = []
            self.assertIsNone(self.assessment()['principal_resource_gap'])

    def test_missing_resource_and_coverage_citations_do_not_qualify(self):
        self.review['resources'][0]['source_ids'] = ['nonexistent']
        a = self.assessment()
        self.assertEqual(a['identified_eligible_resources'], '8000.00')
        self.assertIsNone(a['principal_resource_gap'])
        self.review['source_ids'] = []
        a = self.assessment()
        self.assertIsNone(a['identified_eligible_resources'])
        self.assertIsNone(a['principal_resource_gap'])

    def test_principal_conflict_and_amortizing_unknown_not_inferred_zero(self):
        self.review['principal_due'] = '41000'
        self.assertIsNone(self.assessment()['principal_resource_gap'])
        self.loan['repayment'] = 'amortizing'
        self.review['principal_due'] = None
        self.assertIsNone(self.assessment()['principal_due'])
        self.review['principal_due'] = '1720.00'
        self.assertEqual(self.assessment()['principal_resource_gap'], '0.00')

    def test_empty_complete_vs_unknown_inventory(self):
        self.review['resources'] = []
        self.assertEqual(self.assessment()['principal_resource_gap'], '40000.00')
        self.review['resource_coverage'] = 'unknown'
        self.assertIsNone(self.assessment()['principal_resource_gap'])

    def test_upstream_original_origin_assignee_and_status_preserved(self):
        issue = dict(artifact_id='PRIOR-CASH-38', code='ownership-unresolved', message='Receipt owner not confirmed',
                     assignee='Elena', due_date='2026-11-12', status='unresolved', source_ids=['resources'])
        self.doc['upstream_issues'] = [issue]
        out = self.output()
        self.assertEqual(out['result']['handoff_context']['upstream_issues'], [issue])
        self.assertEqual(out['status'], 'needs-data')
        self.assertIsNone(out['result']['selected_option'])
        self.assertFalse(out['action_taken'])
        self.assertEqual(out['delivery_status'], 'not-delivered')

    def test_invalid_structures_units_duplicates_and_dates_reject(self):
        for mutate in [lambda r: r.update(currency='EUR'), lambda r: r.update(due_date='2026-11-01'),
                       lambda r: r['resources'][0].update(amount=True), lambda r: r['resources'][0].update(amount='1.001'),
                       lambda r: r['resources'][0].update(available_through='2028-01-01'),
                       lambda r: r['resources'][1].update(economic_resource_id=r['resources'][0]['economic_resource_id']),
                       lambda r: r['resources'][0].update(household_id='another-household')]:
            doc = deepcopy(self.doc); mutate(doc['loan_options'][0]['maturity_review'])
            self.assertTrue(validate(doc))

    def test_tampered_gap_sources_status_and_identity_reject(self):
        original = self.output()
        for change in [lambda o: o['result']['loan_alternatives'][0]['maturity_assessment'].update(principal_resource_gap='0.00'),
                       lambda o: o['result']['loan_alternatives'][0]['maturity_assessment'].update(source_ids=[]),
                       lambda o: o.update(household_id='WRONG'), lambda o: o.update(action_taken=True),
                       lambda o: o['result']['handoff_context'].update(upstream_issues=[{'status': 'resolved'}])]:
            out = deepcopy(original); change(out)
            self.assertTrue(validate_output(out))


if __name__ == '__main__':
    unittest.main()
