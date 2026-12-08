"""Meaningful source, scope, arithmetic and detached reconstruction regressions."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
MARKET=False
if MARKET:
    from phase4_market import compute,validate
else:
    from domain import compute,validate
from foundation_contract import validate_result
P=Path(__file__).resolve().parents[1]
PRE='phase4_' if MARKET else ''

def fixture(name='input_complete.json'):
    return json.loads((P/'evals/files'/(PRE+name)).read_text())

def amend(doc,claim,value):
    claim['value']=value
    for source in doc['sources']:
        for fact in source['facts']:
            if fact['fact_id'] in claim['fact_ids']:
                fact['value']=copy.deepcopy(value);fact['excerpt']='Synthetic separately amended test fact: '+json.dumps(value)

def documentary_duplicate(doc,row,id):
    dup=copy.deepcopy(row);dup['record_id']=id;source=doc['sources'][0]
    for key,claim in dup.items():
        if key=='record_id':continue
        fid=id+'-'+key;source['facts'].append({'fact_id':fid,'value':copy.deepcopy(claim['value']),'excerpt':'Synthetic separately documented equivalent economic fact'})
        claim['source_refs']=[source['source_ref']];claim['fact_ids']=[fid]
    return dup

class SourceAndScope(unittest.TestCase):
    def setUp(self):self.doc=fixture()
    def out(self):return compute(self.doc)
    def results(self):return self.out()['results']
    def dependent(self):
        r=self.results();return r['cancel_criterion_met'] if MARKET else r['totals_by_currency_and_basis']
    def test_complete_and_partial_inputs_are_distinct(self):
        self.assertEqual(validate(self.doc),[]);self.assertEqual(validate(fixture('input_partial.json')),[])
        self.assertEqual(self.out()['status'],'draft-for-human-review');self.assertEqual(compute(fixture('input_partial.json'))['status'],'needs-evidence')
    def test_known_review_flags_false_cannot_be_consistent_profile(self):
        for key in ['adopted','applicability_reviewed','conflicts_resolved']:
            self.doc=fixture();amend(self.doc,self.doc['data']['profile'][key],False)
            self.assertFalse(self.results()['profile_review']['eligible']);self.assertIsNone(self.dependent())
    def test_null_review_flag_remains_unknown(self):
        amend(self.doc,self.doc['data']['profile']['adopted'],None)
        self.assertIsNone(self.dependent());self.assertTrue(self.out()['human_review_required'])
    def test_future_profile_review_withholds_comparison(self):
        amend(self.doc,self.doc['data']['profile']['reviewed_on'],'2026-11-05');self.assertIsNone(self.dependent())
    def test_expired_profile_withholds_comparison(self):
        amend(self.doc,self.doc['data']['profile']['effective_to'],'2026-11-04');self.assertIsNone(self.dependent())
    def test_sector_activity_entity_mismatch_never_inherits_default(self):
        for key in ['sector','activity','legal_entity_id']:
            self.doc=fixture();amend(self.doc,self.doc['data']['profile'][key],'OTHER')
            self.assertIsNone(self.dependent())
    def test_foreign_jurisdiction_scope_missing_withholds(self):
        amend(self.doc,self.doc['data']['profile']['jurisdictions'],['US']);self.assertIsNone(self.dependent())
    def test_joint_context_profile_activity_relabel_cannot_select_another_job(self):
        self.doc['workflow']['context']['activity']='loan-servicing'
        amend(self.doc,self.doc['data']['profile']['activity'],'loan-servicing')
        self.assertTrue(validate(self.doc))
    def test_unknown_context_scope_is_not_a_legal_default(self):
        for key in ['sector','activity']:
            self.doc=fixture();self.doc['workflow']['context'][key]='unknown';self.assertTrue(validate(self.doc))
    def test_source_receipt_after_cutoff_is_not_known(self):
        for source in self.doc['sources']:
            if source['source_ref']=='S-PROFILE':source['received_at']='2026-11-05'
        self.assertIsNone(self.dependent())
    def test_unmapped_fact_cannot_support_profile(self):
        self.doc['data']['profile']['adopted']['fact_ids']=['INVENTED'];self.assertIsNone(self.dependent())
    def test_source_value_contradiction_is_not_claim_truth(self):
        self.doc['data']['profile']['adopted']['value']=False
        self.assertIsNone(self.results()['profile_review']['values']['adopted'])
    def test_source_access_mismatch_rejects(self):
        self.doc['sources'][0]['permitted_audiences']=['OTHER'];self.assertTrue(validate(self.doc))
    def test_source_classification_cannot_silently_downgrade(self):
        self.doc['sources'][0]['classification']='sar_restricted';self.assertTrue(validate(self.doc))
    def test_sar_results_require_authorized_fiu_audience(self):
        self.doc['workflow']['classification']='sar_restricted';self.assertTrue(validate(self.doc))
    def test_foreign_native_object_cannot_be_relabelled(self):
        self.doc['workflow']['context']['object_id']='OTHER';self.assertTrue(validate(self.doc))
    def test_wrong_object_type_rejects(self):
        self.doc['object_type']='customer';self.doc['workflow']['context']['object_type']='customer';self.assertTrue(validate(self.doc))
    def test_inherited_open_issue_survives(self):
        self.doc['workflow']['unresolved_issues']=['independent source confirmation pending'];self.assertIn('independent source confirmation pending',self.out()['unresolved_issues'])
    def test_exact_complete_and_partial_golden_replay(self):
        self.assertEqual(self.out(),fixture('output_golden.json'));self.assertEqual(compute(fixture('input_partial.json')),fixture('output_partial.json'))
    def test_detached_original_required(self):
        self.assertTrue(validate_result(self.out(),None,compute))
    def test_wrong_original_and_forged_output_are_not_reconstruction(self):
        out=self.out();original=copy.deepcopy(self.doc);original['request_id']='OTHER';self.assertTrue(validate_result(out,original,compute))
        for key,value in [('action_taken',True),('approval','approved'),('extra','invented')]:
            forged=copy.deepcopy(out);forged[key]=value;self.assertTrue(validate_result(forged,self.doc,compute))
    def test_no_authority_flags(self):
        out=self.out();self.assertFalse(out['action_taken']);self.assertEqual(out['approval'],'not_requested');self.assertEqual(out['execution'],'not_performed');self.assertEqual(out['source_truth'],'unverified')
    def test_native_duplicate_record_ids_reject(self):
        section='orders' if MARKET else 'events';self.doc['data'][section].append(copy.deepcopy(self.doc['data'][section][0]));self.assertTrue(validate(self.doc))
    def test_cli_complete_output_partial_bad_and_tamper(self):
        checks=[('validate_input.py',PRE+'input_complete.json',0),('validate_input.py',PRE+'input_partial.json',0),('validate_input.py',PRE+'input_bad.json',1),('validate_output.py',PRE+'output_golden.json',0),('validate_output.py',PRE+'output_partial.json',0),('validate_output.py',PRE+'output_tamper.json',1)]
        for script,name,expected in checks:
            cmd=[sys.executable,'-B',str(P/'scripts'/script),str(P/'evals/files'/name)]
            if script=='validate_output.py':cmd+=['--input',str(P/'evals/files'/(PRE+('input_partial.json' if 'partial' in name else 'input_complete.json')))]
            run=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(run.returncode,expected,run.stdout+run.stderr)
    def test_cli_rejects_duplicate_keys_and_nonfinite_values(self):
        for raw in ['{"mode":"source_bound","mode":"source_bound"}','{"amount":NaN}']:
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'input.json';path.write_text(raw)
                for script in ['validate_input.py','calculate_or_transform.py']:
                    run=subprocess.run([sys.executable,'-B',str(P/'scripts'/script),str(path)],capture_output=True,text=True);self.assertNotEqual(run.returncode,0)


    def test_exact_currency_total_and_raw_event_identity(self):
        r=self.results();self.assertEqual(r['totals_by_currency_and_basis'][0]['gross_transfer_amount'],'12.01');self.assertEqual(r['totals_by_currency_and_basis'][0]['economic_event_count'],2)
    def test_decimal_amount_spellings_do_not_create_conflict(self):
        dup=documentary_duplicate(self.doc,self.doc['data']['events'][0],'EQUIVALENT-AMOUNT-DOCUMENT')
        amend(self.doc,dup['amount'],'10.010');self.doc['data']['events'].append(dup)
        self.assertEqual(self.dependent()[0]['gross_transfer_amount'],'12.01');self.assertEqual(dup['amount']['value'],'10.010')
    def test_document_duplicates_count_once(self):
        dup=copy.deepcopy(self.doc['data']['events'][0]);dup['record_id']='OTHER-DOCUMENT';self.doc['data']['events'].append(dup)
        r=self.results();self.assertEqual(r['totals_by_currency_and_basis'][0]['gross_transfer_amount'],'12.01');self.assertEqual(r['event_reconciliation'][0]['duplicate_documents'],1)
    def test_equivalent_timezone_document_is_one_economic_event(self):
        dup=copy.deepcopy(self.doc['data']['events'][0]);dup['record_id']='OFFSET-WITNESS'
        # Give the duplicate its own exact sourced timestamp without changing the original fact.
        claim=dup['occurred_at'];claim['fact_ids']=['OFFSET-INSTANT'];claim['value']='2026-11-02T05:00:00-05:00'
        self.doc['sources'][0]['facts'].append({'fact_id':'OFFSET-INSTANT','value':claim['value'],'excerpt':'Synthetic equivalent instant witness'})
        claim['source_refs']=[self.doc['sources'][0]['source_ref']];self.doc['data']['events'].append(dup)
        self.assertEqual(self.dependent()[0]['gross_transfer_amount'],'12.01');self.assertEqual(dup['occurred_at']['value'],'2026-11-02T05:00:00-05:00')
    def test_explicit_sar_field_contradicts_false_payload_label(self):
        row=self.doc['data']['requests'][0]
        amend(self.doc,row['requested_fields'],['sar_existence']);amend(self.doc,row['minimum_necessary_fields'],['sar_existence'])
        self.assertFalse(row['contains_sar_or_existence']['value']);self.assertFalse(self.results()['requests'][0]['prerequisites_consistent'])
    def test_conflicting_one_event_identity_withholds_total(self):
        dup=copy.deepcopy(self.doc['data']['events'][0]);dup['record_id']='CONFLICT-DOC';self.doc['data']['events'].append(dup);amend(self.doc,dup['amount'],'999')
        self.assertIsNone(self.dependent());self.assertTrue(self.results()['event_reconciliation'][0]['conflict'])
    def test_amount_float_and_exponent_are_not_exact_money(self):
        for value in [0.1,'1e3',True,'-1']:
            self.doc=fixture();amend(self.doc,self.doc['data']['events'][0]['amount'],value);self.assertTrue(validate(self.doc))
    def test_beyond_float_precision_is_exact(self):
        amend(self.doc,self.doc['data']['events'][0]['amount'],'9007199254740993.000000000000000001')
        self.assertEqual(self.results()['totals_by_currency_and_basis'][0]['gross_transfer_amount'],'9007199254740995.000000000000000001')
    def test_net_or_unknown_basis_cannot_be_labelled_gross(self):
        for basis in ['net','principal',None]:
            self.doc=fixture();amend(self.doc,self.doc['data']['events'][0]['accounting_basis'],basis)
            self.assertIsNone(self.dependent());self.assertEqual(self.results()['event_observations'][0]['observed']['accounting_basis'],basis)
    def test_currencies_do_not_net(self):
        amend(self.doc,self.doc['data']['events'][1]['currency'],'GBP');totals=self.dependent();self.assertEqual({t['currency']:t['gross_transfer_amount'] for t in totals},{'USD':'10.01','GBP':'2'})
    def test_missing_economic_event_id_withholds(self):
        amend(self.doc,self.doc['data']['events'][0]['economic_event_id'],None);self.assertIsNone(self.dependent())
    def test_naive_event_time_rejects(self):
        amend(self.doc,self.doc['data']['events'][0]['occurred_at'],'2026-11-02T10:00:00');self.assertTrue(validate(self.doc))
    def test_event_after_cutoff_retains_observation_but_withholds(self):
        amend(self.doc,self.doc['data']['events'][0]['occurred_at'],'2026-11-05T00:00:00Z');self.assertIsNone(self.dependent());self.assertEqual(len(self.results()['event_observations']),2)
    def test_scope_population_is_not_inferred_from_records(self):
        amend(self.doc,self.doc['data']['scope']['expected_event_keys'],['synthetic-global::E1']);self.assertIsNone(self.dependent())
    def test_unknown_access_and_known_local_restrictions_not_benign(self):
        for flag,value in [('lawful_access',None),('local_restriction',True),('identity_confirmed',False)]:
            self.doc=fixture();amend(self.doc,self.doc['data']['entities'][0][flag],value);self.assertIsNone(self.dependent());self.assertFalse(self.results()['requests'][0]['prerequisites_consistent'])
    def test_sar_existence_request_is_withheld_and_never_authorized(self):
        amend(self.doc,self.doc['data']['requests'][0]['contains_sar_or_existence'],True);r=self.results()['requests'][0];self.assertFalse(r['prerequisites_consistent']);self.assertFalse(r['disclosure_authorized'])
    def test_known_request_conflict_survives_unrelated_unknown(self):
        amend(self.doc,self.doc['data']['requests'][0]['local_restriction'],True);amend(self.doc,self.doc['data']['profile']['adopted'],None);r=self.results()['requests'][0];self.assertFalse(r['prerequisites_consistent']);self.assertTrue(any('local' in x for x in r['gaps']))
    def test_minimization_and_permission_required(self):
        for key,value in [('minimum_necessary_fields',['economic_event_id']),('permission_reviewed',False),('conflicts_resolved',None)]:
            self.doc=fixture();amend(self.doc,self.doc['data']['requests'][0][key],value);self.assertFalse(self.results()['requests'][0]['prerequisites_consistent'])
    def test_counterevidence_must_resolve_to_case_event(self):
        amend(self.doc,self.doc['data']['hypotheses'][0]['counter_event_keys'],['OTHER']);self.assertFalse(self.results()['hypotheses'][0]['linkage_consistent'])

if __name__=="__main__": unittest.main()
