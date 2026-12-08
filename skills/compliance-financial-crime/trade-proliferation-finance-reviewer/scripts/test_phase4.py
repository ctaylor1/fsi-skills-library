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

class TradeMethod(CommonBoundaries, unittest.TestCase):
    def test_unrelated_activity_cannot_reuse_a_matching_foreign_profile(self):
        self.doc['workflow']['context']['activity']='capital-markets'
        amend(self.doc,self.doc['data']['profile']['activity'],'capital-markets')
        self.assertTrue(validate(self.doc)[0])
    def test_duplicate_payment_documents_count_one_economic_event(self):
        r=self.run_case()['results'];self.assertEqual(r['distinct_payment_event_count'],1)
        self.assertEqual(r['reconciled_gross_payment_total'],'125.000000000000000001')
        self.assertEqual(r['duplicate_payment_event_ids'],['PAY-EVENT-1']);self.assertTrue(r['gross_payment_matches_invoice'])
    def test_quantity_and_currency_units_are_explicit(self):
        r=self.run_case()['results'];self.assertTrue(all(x['quantities_match'] for x in r['quantity_comparisons']))
        self.assertEqual(r['currency'],'USD');self.assertTrue(r['supplied_profile_review_consistent'])
    def test_conflicting_same_payment_identity_withholds_total(self):
        amend(self.doc,self.doc['data']['payments'][1]['amount'],'125.000000000000000002')
        r=self.run_case()['results'];self.assertEqual(r['conflicting_payment_event_ids'],['PAY-EVENT-1'])
        self.assertIsNone(r['reconciled_gross_payment_total'])
    def test_fractional_json_number_is_rejected_for_amount(self):
        amend(self.doc,self.doc['data']['payments'][0]['amount'],0.1);self.assertTrue(validate(self.doc)[0])
    def test_nonfinite_or_exponential_decimal_is_rejected(self):
        for value in ['NaN','Infinity','1e3','-2']:
            with self.subTest(value=value):
                self.setUp();amend(self.doc,self.doc['data']['documents'][0]['quantity'],value);self.assertTrue(validate(self.doc)[0])
    def test_missing_transport_quantity_preserves_independent_payment_total(self):
        amend(self.doc,self.doc['data']['documents'][1]['quantity'],None)
        r=self.run_case()['results'];self.assertEqual(r['reconciled_gross_payment_total'],'125.000000000000000001')
        self.assertIsNone(r['supplied_profile_review_consistent'])
    def test_known_quantity_difference_survives_unrelated_unknown(self):
        amend(self.doc,self.doc['data']['documents'][1]['quantity'],'2.500000000000000001')
        amend(self.doc,self.doc['data']['review']['ownership_reviewed'],None)
        r=self.run_case()['results'];self.assertTrue(r['known_document_conflicts']);self.assertFalse(r['supplied_profile_review_consistent'])
    def test_wrong_quantity_unit_is_never_converted_implicitly(self):
        amend(self.doc,self.doc['data']['documents'][1]['quantity_unit'],'lb')
        r=self.run_case()['results'];self.assertTrue(r['known_document_conflicts']);self.assertFalse(r['documents'][1]['eligible_for_comparison'])
    def test_missing_expected_payment_event_withholds_total(self):
        amend(self.doc,self.doc['data']['review']['expected_payment_event_ids'],['PAY-EVENT-1','MISSING'])
        self.assertIsNone(self.run_case()['results']['reconciled_gross_payment_total'])
    def test_unknown_payment_identity_withholds_total(self):
        amend(self.doc,self.doc['data']['payments'][1]['economic_event_id'],None)
        self.assertIsNone(self.run_case()['results']['reconciled_gross_payment_total'])
    def test_net_payments_cannot_be_compared_to_gross_invoice(self):
        amend(self.doc,self.doc['data']['payments'][1]['accounting_basis'],'net')
        self.assertIsNone(self.run_case()['results']['reconciled_gross_payment_total'])
    def test_mixed_currency_is_not_summed(self):
        amend(self.doc,self.doc['data']['payments'][1]['currency'],'GBP')
        self.assertIsNone(self.run_case()['results']['reconciled_gross_payment_total'])
    def test_third_party_payment_needs_separate_rationale_review(self):
        amend(self.doc,self.doc['data']['payments'][1]['payer_id'],'UNRELATED-PAYER')
        r=self.run_case()['results'];self.assertIsNone(r['reconciled_gross_payment_total']);self.assertTrue(r['payments'][1]['known_concerns'])
    def test_unsupported_shipment_not_joined_by_invoice_only(self):
        amend(self.doc,self.doc['data']['documents'][1]['shipment_id'],'OTHER-SHIPMENT')
        self.assertFalse(self.run_case()['results']['documents'][1]['eligible_for_comparison'])
    def test_end_user_and_intended_use_need_documentary_congruence(self):
        amend(self.doc,self.doc['data']['documents'][3]['intended_use'],'Different end use')
        self.assertTrue(self.run_case()['results']['known_document_conflicts'])
    def test_omitted_end_use_cannot_be_hidden_by_review_flag(self):
        self.doc['data']['documents']=self.doc['data']['documents'][:3]
        amend(self.doc,self.doc['data']['review']['expected_document_ids'],['DOC-INVOICE','DOC-TRANSPORT','DOC-PACKING'])
        amend(self.doc,self.doc['data']['review']['required_document_kinds'],['invoice','transport'])
        self.assertIsNone(self.run_case()['results']['supplied_profile_review_consistent'])
    def test_actual_party_restriction_population_cannot_be_omitted(self):
        self.doc['data']['restrictions']=self.doc['data']['restrictions'][:1]
        self.assertIsNone(self.run_case()['results']['supplied_profile_review_consistent'])
    def test_positive_restriction_is_not_erased_by_unknown_ownership(self):
        amend(self.doc,self.doc['data']['restrictions'][2]['listed_or_controlled'],True)
        amend(self.doc,self.doc['data']['review']['ownership_reviewed'],None)
        r=self.run_case()['results'];self.assertIn('RESTRICTION-END-USER-1',r['scoped_adverse_restriction_ids'])
        self.assertEqual(r['restriction_decision'],'not-issued')
    def test_future_document_cannot_supply_observed_coverage(self):
        amend(self.doc,self.doc['data']['documents'][1]['issued_on'],'2026-11-06')
        self.assertFalse(self.run_case()['results']['documents'][1]['eligible_for_comparison'])
    def test_future_payment_cannot_supply_total(self):
        amend(self.doc,self.doc['data']['payments'][1]['paid_on'],'2026-11-06')
        self.assertIsNone(self.run_case()['results']['reconciled_gross_payment_total'])
    def test_profile_unknown_does_not_erase_supported_document_arithmetic(self):
        amend(self.doc,self.doc['data']['profile']['adopted'],None)
        r=self.run_case()['results'];self.assertEqual(r['reconciled_gross_payment_total'],'125.000000000000000001')
        self.assertIsNone(r['supplied_profile_review_consistent'])
    def test_completed_review_cannot_cover_later_payment_events(self):
        amend(self.doc,self.doc['data']['review']['reviewed_on'],'2026-11-01')
        r=self.run_case()['results'];self.assertIsNone(r['supplied_profile_review_consistent'])
        self.assertEqual(r['reconciled_gross_payment_total'],'125.000000000000000001')
        self.assertTrue(any('completed review predates' in x for x in r['material_blockers']))
    def test_completed_review_cannot_cover_later_received_workpapers(self):
        self.doc['sources'][0]['received_at']='2026-11-05'
        r=self.run_case()['results'];self.assertIsNone(r['supplied_profile_review_consistent'])
        self.assertEqual(r['reconciled_gross_payment_total'],'125.000000000000000001')

if __name__=="__main__":unittest.main()
