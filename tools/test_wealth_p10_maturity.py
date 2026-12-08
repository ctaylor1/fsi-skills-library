"""P10 actual-CLI maturity checks; no imports from package-local module caches."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/wealth-management/wealth-lending-liquidity-reviewer/scripts'


def request():
    """Fresh synthetic records, independent of package golden-output expectations."""
    source = ['terms']
    loan = dict(loan_id='FACILITY-70', lender_reference='synthetic:facility-70', description='Interest-only bridge illustration',
                type='unsecured', rate_type='fixed', repayment='interest-only', collateral_test='none',
                use_review='recorded-permitted', on_demand=False, term_months=30, draw_amount='45000.00',
                existing_balance='15000.00', credit_limit='70000.00', upfront_fee='100.00', monthly_fee='20.00',
                annual_rate_pct='4', rate_floor_pct=None, rate_cap_pct=None, maturity_funding=None,
                quote_date='2026-11-08', quote_valid_until='2026-12-01', funding_date='2026-11-20',
                source_ids=source, collateral=[])
    def resource(rid, amount, reserved, available):
        return dict(resource_id=rid, economic_resource_id=rid+'-asset', description='Separate contractual receipt '+rid,
                    currency='USD', amount=amount, reserved_elsewhere=reserved, available_date=available,
                    available_through='2029-06-01', kind='contractual-receipt', availability='documented',
                    unencumbered=True, overlap_links=[], source_ids=['repayment'])
    loan['maturity_review'] = dict(due_date='2029-05-20', currency='USD', principal_due=None, other_amount_due='220.00',
                                   resource_coverage='complete', source_ids=['repayment'],
                                   resources=[resource('R-A','35000.00','5000.00','2029-05-19'),
                                              resource('R-B','18000.00','3000.00','2029-05-20'),
                                              resource('R-LATE','30000.00','0.00','2029-05-21')])
    return dict(schema_version='wealth-p0-v1', request_id='P10-MATURITY-70', household_id='HH-70', as_of='2026-11-08',
                engagement=dict(capacity='advisory', jurisdiction='US', source_ids=source),
                sources=[dict(source_id=s, reference='synthetic:'+s, owner='Synthetic source steward',
                              as_of='2026-11-08', valid_until='2026-12-31') for s in ['terms','repayment','policy']],
                policy=dict(version='M-1', owner='Synthetic policy owner', capacity='advisory', jurisdiction='US',
                            effective_date='2026-11-01', valid_until='2027-01-01', max_quote_age_days=5,
                            max_valuation_age_days=5, source_ids=['policy']),
                upstream_issues=[dict(artifact_id='ORIGIN-70', code='receipt-ownership', message='Owner confirmation remains pending',
                                     assignee='Nadia', status='unresolved', source_ids=['repayment'])],
                currency='USD', horizon_months=6,
                funding_need=dict(amount='45000.00', needed_by='2026-11-20', purpose='Household renovation', purpose_category='other', source_ids=source),
                liquid_resources=dict(available_cash='100000.00', protected_reserve='10000.00', source_ids=source),
                debt_budget=dict(monthly_available='8000.00', basis='before-modeled-facility-service', source_ids=source),
                liquidation_options=[], loan_options=[loan], scenarios=[])


class MaturityCliTests(unittest.TestCase):
    def run_cli(self, script, document, expected=0):
        with tempfile.TemporaryDirectory(prefix='wealth-p10-maturity-') as directory:
            path = Path(directory) / 'input.json'
            path.write_text(json.dumps(document))
            result = subprocess.run([sys.executable, '-B', str(SCRIPTS/script), str(path)], capture_output=True, text=True,
                                    env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
            return json.loads(result.stdout)

    def calculate(self, doc):
        out = self.run_cli('calculate_or_transform.py', doc)
        self.assertEqual(self.run_cli('validate_output.py', out), {'errors': []})
        return out

    def test_fresh_dated_liability_gap_and_short_projection_reconcile(self):
        out = self.calculate(request())
        loan = out['result']['loan_alternatives'][0]
        a = loan['maturity_assessment']
        self.assertEqual(a['principal_due'], '60000.00')
        self.assertEqual(a['identified_eligible_resources'], '45000.00')
        self.assertEqual(a['principal_resource_gap'], '15000.00')
        self.assertEqual(a['total_payment_gap'], '15220.00')
        self.assertEqual(a['due_date'], '2029-05-20')
        p = loan['scenarios'][0]['loan_projection']
        self.assertEqual(len(p['months']), 6)
        self.assertEqual(p['ending_principal'], '60000.00')
        self.assertEqual(p['horizon_financing_cost'], '1420.00')  # 6*(200+20)+100
        self.assertEqual(out['result']['handoff_context']['upstream_issues'], request()['upstream_issues'])
        self.assertEqual(out['status'], 'needs-data')
        self.assertFalse(out['action_taken'])

    def test_actual_p4_input_bytes_replayed_without_rewriting_history(self):
        archive = ROOT/'docs/wealth-management/p4/results/wealth-p4-20260917.zip'
        with ZipFile(archive) as z:
            doc = json.loads(z.read('artifacts/P4-11--with-skill/generated/liquidity_review_input.json'))
        out = self.calculate(doc)
        loan = next(r for r in out['result']['loan_alternatives'] if r['loan_id'] == 'S-J')
        self.assertEqual(loan['scenarios'][0]['loan_projection']['maturity_funding_gap'], '0.00')
        self.assertEqual(loan['maturity_assessment']['legacy_principal_gap'], '40000.00')
        self.assertTrue(loan['maturity_assessment']['term_beyond_projection'])
        self.assertIsNone(loan['maturity_assessment']['due_date'])
        self.assertIsNone(loan['maturity_assessment']['total_payment_gap'])

    def test_uncited_inventory_never_becomes_full_funding(self):
        doc = request(); review = doc['loan_options'][0]['maturity_review']
        review['resources'][0].update(amount='600000.00', source_ids=[])
        a = self.calculate(doc)['result']['loan_alternatives'][0]['maturity_assessment']
        self.assertEqual(a['identified_eligible_resources'], '15000.00')
        self.assertIsNone(a['principal_resource_gap'])

    def test_no_extrapolation_when_rate_budget_and_date_are_unknown(self):
        doc = request(); doc['loan_options'][0]['annual_rate_pct'] = None
        doc['debt_budget']['monthly_available'] = None
        doc['loan_options'][0]['maturity_review']['due_date'] = None
        a = self.calculate(doc)['result']['loan_alternatives'][0]['maturity_assessment']
        self.assertEqual(a['principal_due'], '60000.00')
        self.assertIsNone(a['due_date'])
        self.assertIsNone(a['identified_eligible_resources'])
        self.assertIsNone(a['principal_resource_gap'])

    def test_partial_inventory_does_not_claim_closed_gap(self):
        doc=request(); review=doc['loan_options'][0]['maturity_review']
        review['resource_coverage']='partial'; review['resources'][0]['amount']='600000.00'
        a=self.calculate(doc)['result']['loan_alternatives'][0]['maturity_assessment']
        self.assertEqual(a['gap_to_identified_resources'], '0.00')
        self.assertIsNone(a['principal_resource_gap'])
        self.assertIsNone(a['total_payment_gap'])

    def test_invalid_units_and_duplicate_economic_assets_reject(self):
        doc=request(); doc['loan_options'][0]['maturity_review']['resources'][0]['currency']='CAD'
        self.run_cli('validate_input.py',doc,1)
        doc=request(); resources=doc['loan_options'][0]['maturity_review']['resources']
        resources[1]['economic_resource_id']=resources[0]['economic_resource_id']
        self.run_cli('validate_input.py',doc,1)

    def test_no_automatic_current_cash_or_refinancing(self):
        doc=request(); review=doc['loan_options'][0]['maturity_review']; review['resources']=review['resources'][:2]
        review['resources'][0]['economic_resource_id']='household-current-cash'
        review['resources'][1]['kind']='refinancing'
        a=self.calculate(doc)['result']['loan_alternatives'][0]['maturity_assessment']
        self.assertEqual(a['identified_eligible_resources'],'0.00')
        self.assertEqual(a['principal_resource_gap'],'60000.00')

    def test_actual_output_validator_rejects_gap_lineage_and_action_tampering(self):
        original=self.calculate(request())
        for mutate in [lambda o:o['result']['loan_alternatives'][0]['maturity_assessment'].update(principal_resource_gap='0.00'),
                       lambda o:o['result']['handoff_context']['upstream_issues'][0].update(artifact_id='REPLACED'),
                       lambda o:o['result']['loan_alternatives'][0]['maturity_assessment'].update(source_ids=[]),
                       lambda o:o.update(action_taken=True)]:
            out=copy.deepcopy(original);mutate(out)
            self.run_cli('validate_output.py',out,1)


if __name__ == '__main__':
    unittest.main()
