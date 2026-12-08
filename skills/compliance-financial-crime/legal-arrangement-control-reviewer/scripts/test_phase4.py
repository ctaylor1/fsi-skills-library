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

class ArrangementTests(CommonTests, unittest.TestCase):
    def review(self): return self.output()['results']
    def test_class_retained_without_invented_people_or_percentages(self):
        out=self.review();role=next(r for r in out['unique_supported_roles'] if r['holder_kind']=='beneficiary-class')
        self.assertEqual(role['supplied_member_person_ids'],[]);self.assertIsNone(role['ownership_percentage'])
        self.assertEqual(out['ultimate_beneficial_owner_determination'],'not-performed')
        self.assertTrue(out['documented_role_map_complete'])
    def test_source_bound_powers_are_candidates_not_ubo(self):
        out=self.review();self.assertEqual(out['control_candidate_record_ids'],['POWER-REC-1','POWER-REC-2'])
        self.assertEqual(out['ownership_percentage_calculation'],'not-performed')
    def test_duplicate_role_evidence_does_not_create_new_person(self):
        add_record(self.doc,'roles','ROLE-DUP',{})
        self.assertEqual(len(self.review()['unique_supported_roles']),4)
    def test_conflicting_role_holders_withheld(self):
        add_record(self.doc,'roles','ROLE-CONFLICT',{'holder_id':'OTHER'})
        out=self.review();self.assertFalse(out['documented_role_map_complete'])
        self.assertFalse(out['role_reviews'][0]['supported_role_evidence'])
    def test_conflicting_power_documents_withheld(self):
        add_record(self.doc,'powers','POWER-CONFLICT',{'exercisable':False})
        out=self.review();self.assertIsNone(out['power_reviews'][0]['control_candidate_under_supplied_method'])
    def test_missing_required_protector_withholds_role_completeness(self):
        self.doc['data']['roles'].pop(2)
        self.assertFalse(self.review()['documented_role_map_complete'])
        self.assertIn('protector',self.review()['missing_required_role_types'])
    def test_unknown_holder_is_not_cleared(self):
        amend(self.doc,self.doc['data']['roles'][2]['holder_id'],None)
        out=self.review();self.assertFalse(out['documented_role_map_complete'])
        self.assertIsNone(out['power_reviews'][0]['control_candidate_under_supplied_method'])
    def test_unknown_identity_review_withholds_role(self):
        amend(self.doc,self.doc['data']['roles'][2]['identity_reviewed'],None)
        self.assertFalse(self.review()['role_reviews'][2]['supported_role_evidence'])
    def test_other_arrangement_evidence_not_accepted(self):
        amend(self.doc,self.doc['data']['roles'][2]['arrangement_id'],'OTHER')
        self.assertFalse(self.review()['role_reviews'][2]['supported_role_evidence'])
    def test_expired_role_withheld(self):
        amend(self.doc,self.doc['data']['roles'][2]['valid_to'],'2026-11-04')
        self.assertFalse(self.review()['role_reviews'][2]['supported_role_evidence'])
    def test_future_role_withheld(self):
        amend(self.doc,self.doc['data']['roles'][2]['valid_from'],'2026-11-06')
        self.assertFalse(self.review()['role_reviews'][2]['supported_role_evidence'])
    def test_missing_document_does_not_support_power(self):
        self.doc['data']['instruments']=[]
        self.assertFalse(self.review()['documented_role_map_complete'])
        self.assertIsNone(self.review()['power_reviews'][0]['control_candidate_under_supplied_method'])
    def test_other_document_version_withheld(self):
        amend(self.doc,self.doc['data']['powers'][0]['document_version'],'UNRELATED')
        self.assertIsNone(self.review()['power_reviews'][0]['control_candidate_under_supplied_method'])
    def test_conflicting_instrument_same_version_withheld(self):
        add_record(self.doc,'instruments','INSTRUMENT-CONFLICT',{'execution_reviewed':False})
        self.assertFalse(self.review()['documented_role_map_complete'])
    def test_two_current_versions_need_precedence_resolution(self):
        add_record(self.doc,'instruments','INSTRUMENT-OTHER',{'version':'v4'})
        self.assertFalse(self.review()['documented_role_map_complete'])
    def test_explicit_revocation_prevents_old_document_support(self):
        amend(self.doc,self.doc['data']['instruments'][0]['revokes_document_refs'],['DEED-1'])
        self.assertFalse(self.review()['documented_role_map_complete'])
        self.assertIsNone(self.review()['power_reviews'][0]['control_candidate_under_supplied_method'])
    def test_unknown_document_precedence_not_ready(self):
        amend(self.doc,self.doc['data']['scope']['document_precedence_reviewed'],None)
        self.assertFalse(self.review()['documented_role_map_complete'])
    def test_unreviewed_foreign_scope_withheld(self):
        amend(self.doc,self.doc['data']['scope']['administered_jurisdictions'],['UNREVIEWED'])
        self.assertFalse(self.review()['documented_role_map_complete'])
    def test_class_cannot_silently_become_person(self):
        amend(self.doc,self.doc['data']['roles'][3]['holder_kind'],'person')
        self.assertFalse(self.review()['role_reviews'][3]['supported_role_evidence'])
    def test_person_does_not_inherit_class_members(self):
        amend(self.doc,self.doc['data']['roles'][0]['member_person_ids'],['INVENTED-MEMBER'])
        self.assertFalse(self.review()['role_reviews'][0]['supported_role_evidence'])
    def test_unknown_power_assessment_preserves_role_observation(self):
        amend(self.doc,self.doc['data']['powers'][0]['human_control_assessment'],None)
        out=self.review();self.assertIsNone(out['power_reviews'][0]['control_candidate_under_supplied_method'])
        self.assertTrue(out['documented_role_map_complete'])
    def test_known_nonexercisable_power_not_candidate(self):
        amend(self.doc,self.doc['data']['powers'][0]['exercisable'],False)
        self.assertFalse(self.review()['power_reviews'][0]['control_candidate_under_supplied_method'])
    def test_power_to_missing_role_withheld(self):
        amend(self.doc,self.doc['data']['powers'][0]['subject_role_ids'],['MISSING'])
        self.assertIsNone(self.review()['power_reviews'][0]['control_candidate_under_supplied_method'])
    def test_direct_power_with_indirect_path_is_conflict(self):
        amend(self.doc,self.doc['data']['powers'][0]['through_role_ids'],['TRUSTEE'])
        self.assertIsNone(self.review()['power_reviews'][0]['control_candidate_under_supplied_method'])
    def test_indirect_power_without_path_withheld(self):
        amend(self.doc,self.doc['data']['powers'][0]['direct'],False)
        self.assertIsNone(self.review()['power_reviews'][0]['control_candidate_under_supplied_method'])
    def test_cyclic_indirect_path_not_control_proof(self):
        for i,through in [(0,'TRUSTEE'),(1,'PROTECTOR')]:
            amend(self.doc,self.doc['data']['powers'][i]['direct'],False)
            amend(self.doc,self.doc['data']['powers'][i]['through_role_ids'],[through])
        out=self.review();self.assertEqual(out['cyclic_role_ids'],['PROTECTOR','TRUSTEE'])
        self.assertTrue(all(r['control_candidate_under_supplied_method'] is None for r in out['power_reviews']))
    def test_unknown_power_population_withholds_candidates_only(self):
        amend(self.doc,self.doc['data']['scope']['powers_population_complete'],None)
        out=self.review();self.assertTrue(out['documented_role_map_complete'])
        self.assertTrue(all(r['control_candidate_under_supplied_method'] is None for r in out['power_reviews']))
    def test_unestablished_legal_characterization_withheld(self):
        amend(self.doc,self.doc['data']['scope']['legal_characterization'],'not-established')
        self.assertFalse(self.review()['documented_role_map_complete'])
        self.assertIsNone(self.review()['power_reviews'][0]['control_candidate_under_supplied_method'])
    def test_foundation_label_does_not_supply_legal_characterization(self):
        amend(self.doc,self.doc['data']['scope']['arrangement_type'],'foundation')
        amend(self.doc,self.doc['data']['scope']['legal_characterization'],None)
        self.assertFalse(self.review()['documented_role_map_complete'])
    def test_legal_person_characterization_retained_without_r25_inference(self):
        amend(self.doc,self.doc['data']['scope']['arrangement_type'],'foundation')
        amend(self.doc,self.doc['data']['scope']['legal_characterization'],'legal-person-under-supplied-method')
        self.assertEqual(self.review()['legal_characterization_supplied'],'legal-person-under-supplied-method')
        self.assertEqual(self.review()['ultimate_beneficial_owner_determination'],'not-performed')
    def test_other_characterization_method_withheld(self):
        amend(self.doc,self.doc['data']['scope']['characterization_method_version'],'OTHER')
        self.assertFalse(self.review()['documented_role_map_complete'])
    def test_ownership_percentage_injection_rejected(self):
        self.doc['data']['roles'][0]['ownership_percentage']={'value':'25','source_refs':[],'fact_ids':[]}
        self.assertTrue(validate(self.doc)[0])

if __name__ == "__main__": unittest.main()
