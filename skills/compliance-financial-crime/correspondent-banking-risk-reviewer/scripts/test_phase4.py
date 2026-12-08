"""Behavioral specialist tests: source identity, scope, unknowns and exact quantities."""
import copy
import json
from pathlib import Path
import unittest
from domain import compute, validate
from validate_output import validate as validate_output
from native_integrity import canonical_hash

BASE=Path(__file__).resolve().parents[1]
def fixture():return json.loads((BASE/'evals/files/input_complete.json').read_text())
def amend(doc,claim,value):
    claim['value']=copy.deepcopy(value)
    for source in doc['sources']:
        for fact in source['facts']:
            if fact['fact_id'] in claim['fact_ids']:
                fact['value']=copy.deepcopy(value);fact['excerpt']='Synthetic explicitly amended fact: '+json.dumps(value)
def fresh(doc,row):
    row=copy.deepcopy(row)
    for claim in row.values():
        if not isinstance(claim,dict):continue
        source=doc['sources'][0];fid='FRESH-'+str(len(source['facts']))
        source['facts'].append({'fact_id':fid,'value':copy.deepcopy(claim['value']),'excerpt':'Synthetic independently retained copied record fact'})
        claim['source_refs']=[source['source_ref']];claim['fact_ids']=[fid]
    return row

class CommonBoundaries:
    def setUp(self):self.doc=fixture()
    def run_case(self):return compute(self.doc)
    def test_complete_golden_and_actual_detached_validation(self):
        out=self.run_case();self.assertEqual(out,json.loads((BASE/'evals/files/output_golden.json').read_text()))
        self.assertEqual(validate_output(out,self.doc),[])
    def test_partial_golden_and_detached_validation(self):
        original=json.loads((BASE/'evals/files/input_partial.json').read_text())
        out=compute(original);self.assertEqual(out,json.loads((BASE/'evals/files/output_partial.json').read_text()))
        self.assertEqual(out['status'],'needs-evidence');self.assertEqual(validate_output(out,original),[])
    def test_unmapped_profile_is_partial_not_benign(self):
        self.doc['data']['profile']['method_ref']['fact_ids']=['INVENTED']
        self.assertFalse(self.run_case()['results']['specialist_profile_review']['eligible'])
    def test_wrong_profile_sector_does_not_transfer(self):
        amend(self.doc,self.doc['data']['profile']['sector'],'insurance')
        self.assertFalse(self.run_case()['results']['specialist_profile_review']['eligible'])
    def test_wrong_profile_activity_does_not_transfer(self):
        amend(self.doc,self.doc['data']['profile']['activity'],'unrelated-activity')
        self.assertFalse(self.run_case()['results']['specialist_profile_review']['eligible'])
    def test_wrong_profile_entity_does_not_transfer(self):
        amend(self.doc,self.doc['data']['profile']['legal_entity_id'],'OTHER-ENTITY')
        self.assertFalse(self.run_case()['results']['specialist_profile_review']['eligible'])
    def test_profile_not_adopted_is_not_approved(self):
        amend(self.doc,self.doc['data']['profile']['adopted'],False)
        self.assertFalse(self.run_case()['results']['specialist_profile_review']['eligible'])
    def test_profile_conflict_unresolved_is_not_approved(self):
        amend(self.doc,self.doc['data']['profile']['conflicts_resolved'],False)
        self.assertFalse(self.run_case()['results']['specialist_profile_review']['eligible'])
    def test_future_profile_review_withholds_dependent_conclusion(self):
        amend(self.doc,self.doc['data']['profile']['reviewed_on'],'2026-11-06')
        self.assertFalse(self.run_case()['results']['specialist_profile_review']['eligible'])
    def test_expired_profile_is_not_current(self):
        amend(self.doc,self.doc['data']['profile']['effective_to'],'2026-11-04')
        self.assertFalse(self.run_case()['results']['specialist_profile_review']['eligible'])
    def test_future_source_does_not_support_claims(self):
        self.doc['sources'][0]['publication_date']='2026-11-06';self.doc['sources'][0]['received_at']='2026-11-06'
        self.assertEqual(self.run_case()['status'],'needs-evidence')
    def test_expired_source_does_not_support_claims(self):
        self.doc['sources'][0]['expires_on']='2026-11-04'
        self.assertEqual(self.run_case()['status'],'needs-evidence')
    def test_audience_rejection(self):
        self.doc['sources'][0]['permitted_audiences']=['different-owner'];self.assertTrue(validate(self.doc)[0])
    def test_source_classification_cannot_be_lowered(self):
        self.doc['sources'][0]['classification']='sar_restricted';self.assertTrue(validate(self.doc)[0])
    def test_native_context_identity_is_not_reassigned(self):
        self.doc['workflow']['context']['object_id']='OTHER';self.assertTrue(validate(self.doc)[0])
    def test_duplicate_source_fact_ids_are_invalid(self):
        self.doc['sources'][0]['facts'].append(copy.deepcopy(self.doc['sources'][0]['facts'][0]));self.assertTrue(validate(self.doc)[0])
    def test_unknown_top_level_authority_field_rejected(self):
        self.doc['approve']=True;self.assertTrue(validate(self.doc)[0])
    def test_claim_cannot_silently_gain_boolean_authority(self):
        amend(self.doc,self.doc['data']['profile']['adopted'],1);self.assertTrue(validate(self.doc)[0])
    def test_all_outputs_remain_unverified_non_actioning_drafts(self):
        out=self.run_case();self.assertTrue(out['human_review_required']);self.assertTrue(out['draft'])
        self.assertFalse(out['action_taken']);self.assertEqual(out['approval'],'not_requested')
        self.assertEqual(out['execution'],'not_performed');self.assertEqual(out['source_truth'],'unverified')
    def test_forged_output_rejected_even_with_new_input_hash(self):
        out=self.run_case();out['results']['professional_clearance']='approved';out['input_hash']=canonical_hash(self.doc)
        self.assertTrue(validate_output(out,self.doc))
    def test_missing_detached_original_is_not_verified(self):self.assertTrue(validate_output(self.run_case()))
    def test_changed_detached_original_is_not_verified(self):
        out=self.run_case();self.doc['workflow']['context']['represented_party']='OTHER-PARTY'
        self.assertTrue(validate_output(out,self.doc))

class CorrespondentMethod(CommonBoundaries, unittest.TestCase):
    def test_unrelated_activity_cannot_reuse_a_matching_foreign_profile(self):
        self.doc['workflow']['context']['activity']='retail-lending'
        amend(self.doc,self.doc['data']['profile']['activity'],'retail-lending')
        self.assertTrue(validate(self.doc)[0])
    def test_complete_population_and_controls_use_distinct_events(self):
        r=self.run_case()['results'];self.assertTrue(r['population_reconciled']);self.assertEqual(r['distinct_observed_economic_events'],2)
        self.assertEqual(r['duplicate_economic_event_ids'],['EV1'])
        self.assertEqual(r['amounts_by_currency_and_basis'][0]['complete_population_total'],'150.000000000000000001')
        self.assertEqual(r['control_observation_coverage'],{'tested_distinct_events':2,'population_distinct_events':2,'unit':'economic-event'})
        self.assertTrue(r['supplied_relationship_review_consistent'])
    def test_partial_due_diligence_does_not_erase_independent_amounts(self):
        amend(self.doc,self.doc['data']['due_diligence']['license_reviewed'],None)
        r=self.run_case()['results'];self.assertIsNone(r['supplied_relationship_review_consistent'])
        self.assertEqual(r['amounts_by_currency_and_basis'][0]['complete_population_total'],'150.000000000000000001')
    def test_known_due_diligence_failure_is_not_unknown(self):
        amend(self.doc,self.doc['data']['due_diligence']['license_reviewed'],False)
        r=self.run_case()['results'];self.assertTrue(r['known_adverse_observations']);self.assertFalse(r['supplied_relationship_review_consistent'])
    def test_conflicting_economic_event_withholds_amounts(self):
        amend(self.doc,self.doc['data']['activity'][2]['amount'],'100.000000000000000002')
        r=self.run_case()['results'];self.assertEqual(r['conflicting_economic_event_ids'],['EV1'])
        self.assertFalse(r['population_reconciled']);self.assertTrue(all(x['complete_population_total'] is None for x in r['amounts_by_currency_and_basis']))
    def test_unknown_event_identity_is_not_counted_as_new_customer(self):
        amend(self.doc,self.doc['data']['activity'][1]['economic_event_id'],None)
        self.assertFalse(self.run_case()['results']['population_reconciled'])
    def test_incomplete_expected_population_withholds_full_total(self):
        amend(self.doc,self.doc['data']['population']['expected_event_ids'],['EV1','EV2','MISSING'])
        r=self.run_case()['results'];self.assertFalse(r['population_reconciled'])
        self.assertIsNotNone(r['amounts_by_currency_and_basis'][0]['observed_subtotal']);self.assertIsNone(r['amounts_by_currency_and_basis'][0]['complete_population_total'])
    def test_extract_not_complete_withholds_population_conclusion(self):
        amend(self.doc,self.doc['data']['population']['extract_complete'],False)
        self.assertFalse(self.run_case()['results']['population_reconciled'])
    def test_account_outside_relationship_is_not_merged(self):
        amend(self.doc,self.doc['data']['activity'][1]['account_id'],'UNRELATED-ACCOUNT')
        self.assertFalse(self.run_case()['results']['activity_observations'][1]['eligible_observation'])
    def test_respondent_mismatch_is_not_merged(self):
        amend(self.doc,self.doc['data']['activity'][1]['respondent_id'],'OTHER-RESPONDENT')
        self.assertFalse(self.run_case()['results']['population_reconciled'])
    def test_control_for_one_account_cannot_cover_another_accounts_event(self):
        amend(self.doc,self.doc['data']['controls'][0]['event_ids'],['EV1','EV2'])
        r=self.run_case()['results'];self.assertFalse(r['control_observations'][0]['eligible_scoped_observation'])
        self.assertIsNone(r['supplied_relationship_review_consistent'])
    def test_procedure_without_performed_observation_is_not_tested(self):
        amend(self.doc,self.doc['data']['controls'][0]['observation'],'not-tested')
        self.assertFalse(self.run_case()['results']['control_observations'][0]['eligible_scoped_observation'])
    def test_known_control_failure_survives_another_unknown(self):
        amend(self.doc,self.doc['data']['controls'][0]['observation'],'observed-fail')
        amend(self.doc,self.doc['data']['controls'][1]['observation'],None)
        r=self.run_case()['results'];self.assertEqual(r['failed_control_ids'],['CONTROL-1'])
        self.assertTrue(any('observed control failure' in v for v in r['known_adverse_observations']))
    def test_payable_through_access_not_assumed_allowed(self):
        amend(self.doc,self.doc['data']['relationship']['payable_through'],False)
        r=self.run_case()['results'];self.assertTrue(any('payable-through access' in v for v in r['known_adverse_observations']))
    def test_nested_access_not_assumed_allowed(self):
        amend(self.doc,self.doc['data']['relationship']['downstream_allowed'],False)
        self.assertTrue(any('downstream access conflicts' in v for v in self.run_case()['results']['known_adverse_observations']))
    def test_missing_downstream_identity_not_hidden_by_questionnaire(self):
        amend(self.doc,self.doc['data']['downstream'][0]['identities_available'],False)
        r=self.run_case()['results'];self.assertTrue(r['known_adverse_observations']);self.assertFalse(r['supplied_relationship_review_consistent'])
    def test_missing_downstream_record_not_hidden_by_dd_flag(self):
        self.doc['data']['downstream']=[]
        self.assertFalse(self.run_case()['results']['downstream_population_reconciled'])
    def test_conflicting_downstream_identity_requires_review(self):
        row=fresh(self.doc,self.doc['data']['downstream'][0]);row['downstream_record_id']='SECOND-WORKPAPER'
        amend(self.doc,row['legal_entity_id'],'OTHER-LEGAL-ENTITY');self.doc['data']['downstream'].append(row)
        self.assertIsNone(self.run_case()['results']['supplied_relationship_review_consistent'])
    def test_future_control_observation_is_unperformed_as_of_cutoff(self):
        amend(self.doc,self.doc['data']['controls'][0]['observed_on'],'2026-11-06')
        self.assertFalse(self.run_case()['results']['control_observations'][0]['eligible_scoped_observation'])
    def test_control_period_must_cover_population(self):
        amend(self.doc,self.doc['data']['controls'][0]['period_to'],'2026-11-03')
        self.assertFalse(self.run_case()['results']['control_observations'][0]['eligible_scoped_observation'])
    def test_missing_originator_is_known_concern_not_clean_payment(self):
        amend(self.doc,self.doc['data']['activity'][1]['originator_details_present'],False)
        self.assertTrue(any('originator' in x for x in self.run_case()['results']['known_adverse_observations']))
    def test_missing_foreign_profile_scope_withholds_review_not_known_amounts(self):
        amend(self.doc,self.doc['data']['profile']['jurisdictions'],['US'])
        r=self.run_case()['results'];self.assertIsNone(r['supplied_relationship_review_consistent'])
        self.assertEqual(r['amounts_by_currency_and_basis'][0]['observed_subtotal'],'150.000000000000000001')
    def test_groups_do_not_add_different_currency_or_basis(self):
        amend(self.doc,self.doc['data']['activity'][1]['currency'],'GBP')
        r=self.run_case()['results'];self.assertEqual(len(r['amounts_by_currency_and_basis']),2)
        self.assertEqual({x['currency'] for x in r['amounts_by_currency_and_basis']},{'USD','GBP'})
    def test_fractional_json_amount_rejected(self):
        amend(self.doc,self.doc['data']['activity'][1]['amount'],0.1);self.assertTrue(validate(self.doc)[0])
    def test_performed_control_cannot_observe_later_period_or_events(self):
        amend(self.doc,self.doc['data']['controls'][0]['observed_on'],'2026-11-01')
        r=self.run_case()['results'];self.assertFalse(r['control_observations'][0]['eligible_scoped_observation'])
        self.assertIsNone(r['supplied_relationship_review_consistent'])
        self.assertEqual(r['amounts_by_currency_and_basis'][0]['complete_population_total'],'150.000000000000000001')
    def test_downstream_observation_cannot_cover_a_future_period(self):
        amend(self.doc,self.doc['data']['downstream'][0]['observed_on'],'2026-11-01')
        r=self.run_case()['results'];self.assertFalse(r['downstream_observations'][0]['scope_consistent'])
        self.assertIsNone(r['supplied_relationship_review_consistent'])

if __name__=="__main__":unittest.main()
