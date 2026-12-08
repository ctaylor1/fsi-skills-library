"""Behavioral source, date, identity and domain invariants on synthetic evidence."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from domain import compute, validate
from validate_output import validate as validate_output

PACKAGE = Path(__file__).resolve().parents[1]
BASE = json.loads((PACKAGE / 'evals/files/input_complete.json').read_text())

def amend(doc, claim, value):
    claim['value'] = copy.deepcopy(value)
    for source in doc['sources']:
        for fact in source['facts']:
            if fact['fact_id'] in claim['fact_ids']:
                fact['value'] = copy.deepcopy(value)
                fact['excerpt'] = 'Synthetic independently amended test evidence: ' + json.dumps(value)

def add_record(doc, section, identity, changes, original=0):
    row = copy.deepcopy(doc['data'][section][original])
    id_key = next(k for k in row if not isinstance(row[k], dict))
    row[id_key] = identity
    source = doc['sources'][0]
    for key, claim in row.items():
        if key == id_key: continue
        fid = identity + '-' + key
        value = changes.get(key, claim['value'])
        claim.update(value=copy.deepcopy(value), source_refs=[source['source_ref']], fact_ids=[fid])
        source['facts'].append({'fact_id': fid, 'value': copy.deepcopy(value), 'excerpt': 'Synthetic separate record evidence: ' + json.dumps(value)})
    doc['data'][section].append(row)
    return row

class CommonTests:
    def setUp(self): self.doc = copy.deepcopy(BASE)
    def output(self): return compute(self.doc)
    def test_complete_native_and_detached_reconstruction(self):
        self.assertEqual(validate(self.doc)[0], [])
        out = self.output(); self.assertEqual(out['status'], 'draft-for-human-review')
        self.assertEqual(validate_output(out, self.doc), [])
        self.assertFalse(out['action_taken']); self.assertTrue(out['human_review_required'])
        self.assertEqual(out['source_assurance'], 'supplied-unverified')
    def test_inherited_open_issue_survives(self):
        self.doc['workflow']['unresolved_issues'] = ['REVIEW-REQUIRED']
        self.assertIn('REVIEW-REQUIRED', self.output()['unresolved_issues'])
    def test_rehashed_native_extra_and_action_tamper_rejected(self):
        for key,value in [('action_taken', True), ('extra', 'invented'), ('approval','approved')]:
            out = self.output(); out[key] = value
            self.assertTrue(validate_output(out,self.doc))
    def test_missing_original_rejected(self): self.assertTrue(validate_output(self.output()))
    def test_other_subject_original_rejected(self):
        out = self.output(); self.doc['request_id']='OTHER'
        self.assertTrue(validate_output(out,self.doc))
    def test_future_source_remains_partial(self):
        self.doc['sources'][0]['received_at']='2026-11-06'
        self.assertEqual(validate(self.doc)[0],[])
        self.assertEqual(self.output()['status'],'needs-evidence')
    def test_other_audience_rejected(self):
        self.doc['sources'][0]['permitted_audiences']=['unrelated']
        self.assertTrue(validate(self.doc)[0])
    def test_unknown_jurisdiction_profile_not_inferred(self):
        amend(self.doc,self.doc['data']['profile']['jurisdictions'],None)
        self.assertFalse(self.output()['results']['profile_review']['eligible'])
    def test_profile_other_sector_not_current_scope(self):
        amend(self.doc,self.doc['data']['profile']['sector'],'another-sector')
        self.assertFalse(self.output()['results']['profile_review']['eligible'])
    def test_profile_other_activity_not_current_scope(self):
        amend(self.doc,self.doc['data']['profile']['activity'],'another-activity')
        self.assertFalse(self.output()['results']['profile_review']['eligible'])
    def test_profile_other_legal_entity_not_current_scope(self):
        amend(self.doc,self.doc['data']['profile']['legal_entity_id'],'another-entity')
        self.assertFalse(self.output()['results']['profile_review']['eligible'])
    def test_unadopted_profile_not_accepted(self):
        amend(self.doc,self.doc['data']['profile']['adopted'],False)
        self.assertFalse(self.output()['results']['profile_review']['eligible'])
    def test_future_profile_review_withheld(self):
        amend(self.doc,self.doc['data']['profile']['reviewed_on'],'2026-11-06')
        self.assertFalse(self.output()['results']['profile_review']['eligible'])
    def test_expired_profile_withheld(self):
        amend(self.doc,self.doc['data']['profile']['effective_to'],'2026-11-04')
        self.assertFalse(self.output()['results']['profile_review']['eligible'])
    def test_unmapped_profile_claim_is_not_evidence(self):
        self.doc['data']['profile']['adopted']['fact_ids']=['INVENTED']
        self.assertFalse(self.output()['results']['profile_review']['eligible'])
    def test_jointly_relabelled_unrelated_activity_rejected(self):
        self.doc['workflow']['context']['activity']='loan-servicing'
        amend(self.doc,self.doc['data']['profile']['activity'],'loan-servicing')
        self.assertTrue(validate(self.doc)[0])
    def test_unknown_context_activity_rejected(self):
        self.doc['workflow']['context']['activity']='unknown'
        self.assertTrue(validate(self.doc)[0])

class DigitalTests(CommonTests, unittest.TestCase):
    def totals(self): return self.output()['results']['observed_asset_totals']
    def test_big_integer_exact_volume_and_two_same_transaction_logs(self):
        total=self.totals()[0]
        self.assertEqual(total['atomic_units'],'9007199254741000')
        self.assertEqual(total['token_units'],'9007199254.741000')
        self.assertEqual(total['counted_native_events'],2)
    def test_duplicate_document_for_one_event_counts_once(self):
        add_record(self.doc,'transfers','REC-DUP',{})
        self.assertEqual(self.totals()[0]['atomic_units'],'9007199254741000')
    def test_conflicting_event_documents_withhold_sum(self):
        add_record(self.doc,'transfers','REC-CONFLICT',{'atomic_units':'1'})
        self.assertIsNone(self.totals()[0]['atomic_units'])
        self.assertTrue(self.output()['results']['event_conflicts'])
    def test_conflicting_economic_identity_same_native_event_withheld(self):
        add_record(self.doc,'transfers','REC-CONFLICT',{'economic_event_id':'UNRELATED'})
        self.assertIsNone(self.totals()[0]['atomic_units'])
    def test_same_event_id_different_log_key_withheld(self):
        amend(self.doc,self.doc['data']['transfers'][1]['event_id'],'EV-1')
        amend(self.doc,self.doc['data']['scope']['expected_event_ids'],['EV-1'])
        self.assertIsNone(self.totals()[0]['atomic_units'])
    def test_same_economic_id_multiple_nonbridge_events_withheld(self):
        amend(self.doc,self.doc['data']['transfers'][1]['economic_event_id'],'ECON-1')
        self.assertIsNone(self.totals()[0]['atomic_units'])
    def test_same_token_name_other_chain_stays_separate(self):
        amend(self.doc,self.doc['data']['transfers'][1]['chain_id'],'CHAIN-2')
        totals=self.totals();self.assertEqual(len(totals),2)
        self.assertEqual({v['atomic_units'] for v in totals},{'9007199254740993','7'})
        self.assertIsNone(self.output()['results']['fiat_or_cross_asset_total'])
    def test_decimal_metadata_conflict_withholds_every_representation(self):
        amend(self.doc,self.doc['data']['transfers'][1]['token_decimals'],18)
        self.assertTrue(all(r['atomic_units'] is None for r in self.totals()))
    def test_fractional_atomic_units_rejected(self):
        amend(self.doc,self.doc['data']['transfers'][0]['atomic_units'],'1.5')
        self.assertTrue(validate(self.doc)[0])
    def test_float_atomic_units_rejected(self):
        amend(self.doc,self.doc['data']['transfers'][0]['atomic_units'],9007199254740993.0)
        self.assertTrue(validate(self.doc)[0])
    def test_boolean_decimals_rejected(self):
        amend(self.doc,self.doc['data']['transfers'][0]['token_decimals'],True)
        self.assertTrue(validate(self.doc)[0])
    def test_unknown_atomic_evidence_withholds_dependent_total(self):
        amend(self.doc,self.doc['data']['transfers'][0]['atomic_units'],None)
        self.assertIsNone(self.totals()[0]['atomic_units'])
    def test_unknown_event_key_withholds_dependent_total(self):
        amend(self.doc,self.doc['data']['transfers'][0]['event_index'],None)
        self.assertTrue(all(x['atomic_units'] is None for x in self.totals()))
    def test_pending_finality_withholds_total(self):
        amend(self.doc,self.doc['data']['transfers'][0]['finality_status'],'pending')
        self.assertIsNone(self.totals()[0]['atomic_units'])
    def test_known_reorg_retained_and_sum_withheld(self):
        amend(self.doc,self.doc['data']['transfers'][0]['finality_status'],'reorged')
        out=self.output()['results'];self.assertEqual(out['event_reviews'][0]['finality_status'],'reorged')
        self.assertIsNone(out['observed_asset_totals'][0]['atomic_units'])
    def test_future_event_withheld(self):
        amend(self.doc,self.doc['data']['transfers'][0]['observed_on'],'2026-11-06')
        self.assertIsNone(self.totals()[0]['atomic_units'])
    def test_post_receipt_observation_withheld(self):
        amend(self.doc,self.doc['data']['transfers'][0]['observed_on'],'2026-11-05')
        self.assertIsNone(self.totals()[0]['atomic_units'])
    def test_other_dataset_withheld(self):
        amend(self.doc,self.doc['data']['transfers'][0]['source_dataset_id'],'OTHER')
        self.assertIsNone(self.totals()[0]['atomic_units'])
    def test_unknown_snapshot_date_withheld(self):
        amend(self.doc,self.doc['data']['scope']['snapshot_on'],None)
        self.assertIsNone(self.totals()[0]['atomic_units'])
    def test_unreconciled_population_withheld(self):
        amend(self.doc,self.doc['data']['scope']['expected_event_ids'],['EV-1','EV-2','MISSING'])
        self.assertFalse(self.output()['results']['population_reconciled'])
        self.assertIsNone(self.totals()[0]['atomic_units'])
    def test_unknown_attribution_does_not_suppress_native_observations(self):
        amend(self.doc,self.doc['data']['attributions'][0]['actor_id'],None)
        out=self.output()['results'];self.assertEqual(out['observed_asset_totals'][0]['atomic_units'],'9007199254741000')
        self.assertFalse(out['actor_flow_trace_performed']);self.assertFalse(out['attribution_reviews'][0]['ownership_verified'])
    def test_tentative_attribution_is_not_corroboration(self):
        amend(self.doc,self.doc['data']['attributions'][0]['confidence'],'tentative')
        self.assertFalse(self.output()['results']['attribution_reviews'][0]['supported_supplied_attribution'])
    def test_conflicting_actor_attributions_both_withheld(self):
        add_record(self.doc,'attributions','ATTR-CONFLICT',{'actor_id':'UNRELATED-ACTOR'})
        rows=self.output()['results']['attribution_reviews']
        self.assertFalse(rows[0]['supported_supplied_attribution']);self.assertFalse(rows[-1]['supported_supplied_attribution'])
    def test_other_token_obligation_not_accepted(self):
        amend(self.doc,self.doc['data']['stablecoin_obligations'][0]['token_contract'],'OTHER-CONTRACT')
        self.assertEqual(self.output()['results']['stablecoin_obligation_reviews'][0]['evaluation'],'not-evaluable')
    def test_other_actor_obligation_not_accepted(self):
        amend(self.doc,self.doc['data']['stablecoin_obligations'][0]['actor_id'],'UNRELATED')
        self.assertEqual(self.output()['results']['stablecoin_obligation_reviews'][0]['evaluation'],'not-evaluable')
    def test_other_method_version_obligation_not_accepted(self):
        amend(self.doc,self.doc['data']['stablecoin_obligations'][0]['method_version'],'v2')
        self.assertEqual(self.output()['results']['stablecoin_obligation_reviews'][0]['evaluation'],'not-evaluable')
    def test_known_failed_control_remains_known_failed(self):
        amend(self.doc,self.doc['data']['stablecoin_obligations'][0]['observed_control'],'failed')
        self.assertEqual(self.output()['results']['stablecoin_obligation_reviews'][0]['evaluation'],'observed-failure')
    def test_other_affected_jurisdiction_remains_gap(self):
        amend(self.doc,self.doc['data']['scope']['affected_jurisdictions'],['GB','UNREVIEWED'])
        self.assertEqual(self.output()['status'],'needs-evidence')

if __name__ == "__main__": unittest.main()
