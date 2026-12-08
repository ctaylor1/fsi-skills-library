"""Meaningful source, scope, arithmetic and detached reconstruction regressions."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
MARKET=True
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


    def test_exact_order_denominator_and_participation(self):
        r=self.results();self.assertEqual((r['cancel_proportion']['numerator'],r['cancel_proportion']['denominator']),(1,2));self.assertEqual(r['executed_quantity'],'25');self.assertEqual(r['market_volume_participation']['denominator'],40);self.assertTrue(r['cancel_criterion_met'])
    def test_exact_threshold_above_half_does_not_round_to_pass(self):
        amend(self.doc,self.doc['data']['criteria']['cancel_proportion_threshold'],'0.50000000000000000000000000000000000001');self.assertFalse(self.results()['cancel_criterion_met'])
    def test_decimal_quantity_and_price_spellings_do_not_create_conflict(self):
        for key,value in [('quantity','25.0'),('price','10.100')]:
            self.doc=fixture();dup=documentary_duplicate(self.doc,self.doc['data']['trades'][0],'EQUIVALENT-TRADE-DOCUMENT')
            amend(self.doc,dup[key],value);self.doc['data']['trades'].append(dup)
            self.assertEqual(self.results()['executed_quantity'],'25');self.assertEqual(dup[key]['value'],value)
    def test_document_duplicates_are_not_orders(self):
        dup=copy.deepcopy(self.doc['data']['orders'][0]);dup['record_id']='DUP-DOC';self.doc['data']['orders'].append(dup);r=self.results();self.assertEqual(r['observed_counts']['submitted_order_count'],2);self.assertEqual(r['cancel_proportion']['denominator'],2)
    def test_equivalent_timestamp_document_is_one_market_event(self):
        dup=copy.deepcopy(self.doc['data']['orders'][0]);dup['record_id']='OFFSET-WITNESS';claim=dup['occurred_at']
        claim['fact_ids']=['OFFSET-INSTANT'];claim['value']='2026-11-03T05:00:00-05:00'
        self.doc['sources'][0]['facts'].append({'fact_id':'OFFSET-INSTANT','value':claim['value'],'excerpt':'Synthetic equivalent instant witness'})
        claim['source_refs']=[self.doc['sources'][0]['source_ref']];self.doc['data']['orders'].append(dup)
        self.assertEqual(self.results()['cancel_proportion']['denominator'],2);self.assertEqual(dup['occurred_at']['value'],'2026-11-03T05:00:00-05:00')
    def test_execution_side_must_match_order(self):
        amend(self.doc,self.doc['data']['trades'][0]['side'],'sell');self.assertIsNone(self.results()['executed_quantity']);self.assertTrue(self.results()['observations'])
    def test_cumulative_fills_cannot_exceed_order_quantity(self):
        amend(self.doc,self.doc['data']['trades'][0]['quantity'],'60')
        dup=copy.deepcopy(self.doc['data']['trades'][0]);dup['record_id']='SECOND-FILL';source=self.doc['sources'][0]
        for key,claim in dup.items():
            if key=='record_id':continue
            fid='SECOND-FILL-'+key;source['facts'].append({'fact_id':fid,'value':copy.deepcopy(claim['value']),'excerpt':'Synthetic second independent fill witness'})
            claim['source_refs']=[source['source_ref']];claim['fact_ids']=[fid]
        amend(self.doc,dup['event_id'],'T2');amend(self.doc,dup['trade_id'],'TRADE-2');amend(self.doc,dup['quantity'],'50')
        self.doc['data']['trades'].append(dup);amend(self.doc,self.doc['data']['scope']['expected_event_ids'],['O1-NEW','O2-NEW','O2-CANCEL','T1','T2','M1'])
        self.assertIsNone(self.results()['executed_quantity']);self.assertIsNone(self.results()['cancel_criterion_met'])
    def test_execution_after_cancellation_is_not_consistent_lifecycle(self):
        row=self.doc['data']['trades'][0];amend(self.doc,row['order_id'],'O2');amend(self.doc,row['side'],'sell');amend(self.doc,row['occurred_at'],'2026-11-03T10:04:00Z')
        self.assertIsNone(self.results()['executed_quantity']);self.assertTrue(any('cancellation' in g for g in self.results()['population_gaps']))
    def test_conflicting_event_identity_does_not_choose_source(self):
        dup=copy.deepcopy(self.doc['data']['orders'][0]);dup['record_id']='CONFLICT-DOC';self.doc['data']['orders'].append(dup);amend(self.doc,dup['quantity'],'99');self.assertIsNone(self.results()['cancel_proportion']);self.assertTrue(next(r for r in self.results()['event_reconciliation'] if r['event_id']=='O1-NEW')['conflict'])
    def test_no_legacy_defaults_in_source_bound(self):
        amend(self.doc,self.doc['data']['criteria']['cancel_proportion_threshold'],None);self.assertIsNone(self.dependent());self.assertEqual(self.results()['cancel_proportion']['denominator'],2)
    def test_venue_account_instrument_session_and_unit_scope_must_match(self):
        for key in ['venue_id','account_id','instrument_id','session_id','quantity_unit']:
            self.doc=fixture();amend(self.doc,self.doc['data']['orders'][0][key],'OTHER');self.assertIsNone(self.dependent())
    def test_unknown_escalation_never_becomes_scoring_completion(self):
        amend(self.doc,self.doc['data']['scope']['triage_case_id'],None);self.assertIsNone(self.dependent());self.assertEqual(self.out()['status'],'needs-evidence')
    def test_unknown_explicit_mode_rejects(self):
        from calculate_or_transform import investigate
        from validate_input import validate as entry
        legacy=json.loads((P/'evals/files/case_example.json').read_text());legacy['mode']='unsupported'
        self.assertTrue(entry(legacy)[0]);self.assertRaises(ValueError,investigate,legacy)
    def test_legacy_output_cannot_bypass_source_bound_detached_validation(self):
        from validate_output import validate as output_validate
        legacy=json.loads((P/'evals/files/evidence_example.json').read_text())
        self.assertTrue(output_validate(legacy,original_input=self.doc))
        self.assertTrue(output_validate(legacy,self.doc))
    def test_source_bound_object_requires_explicit_mode(self):
        from calculate_or_transform import investigate
        del self.doc['mode'];self.assertTrue(validate(self.doc));self.assertRaises(ValueError,investigate,self.doc)
    def test_legacy_calculation_and_fixtures_preserved(self):
        from calculate_or_transform import investigate
        legacy=json.loads((P/'evals/files/case_example.json').read_text());before=json.loads((P/'evals/files/phase4_legacy_computed_before.json').read_text());self.assertEqual(investigate(legacy),before)
    def test_naive_event_time_and_float_quantities_reject(self):
        for key,value in [('occurred_at','2026-11-03T10:00:00'),('quantity',0.1),('quantity','1e3')]:
            self.doc=fixture();amend(self.doc,self.doc['data']['orders'][0][key],value);self.assertTrue(validate(self.doc))
    def test_offset_times_compare_as_instants(self):
        amend(self.doc,self.doc['data']['orders'][0]['occurred_at'],'2026-11-03T05:00:00-05:00');self.assertTrue(self.dependent());self.assertEqual(self.results()['chronology'][0]['occurred_at_utc'],'2026-11-03T10:00:00+00:00')
    def test_trade_cannot_precede_order(self):
        amend(self.doc,self.doc['data']['trades'][0]['occurred_at'],'2026-11-03T09:59:00Z');self.assertIsNone(self.dependent())
    def test_sequence_time_inversion_and_post_cancel_events_withhold(self):
        amend(self.doc,self.doc['data']['orders'][2]['sequence'],0);self.assertIsNone(self.dependent())
    def test_market_denominator_has_exact_period_and_unit(self):
        for key,value in [('quantity_unit','contracts'),('period_to','2026-11-03T10:04:00Z'),('total_market_volume','0')]:
            self.doc=fixture();amend(self.doc,self.doc['data']['market_context'][key],value);self.assertIsNone(self.results()['market_volume_participation']);self.assertEqual(self.results()['executed_quantity'],'25')
    def test_criterion_method_version_must_bind_profile(self):
        amend(self.doc,self.doc['data']['criteria']['method_version'],'OTHER');self.assertIsNone(self.dependent());self.assertEqual(self.results()['cancel_proportion']['denominator'],2)
    def test_counterevidence_and_alternative_explanation_not_abuse(self):
        r=self.results();self.assertTrue(r['hypotheses'][0]['evidence_links_consistent']);self.assertFalse(r['market_abuse_determined']);self.assertFalse(r['case_closed']);self.assertFalse(r['regulatory_report_filed'])
    def test_hypothesis_counterevidence_must_be_episode_local(self):
        amend(self.doc,self.doc['data']['hypotheses'][0]['counter_event_ids'],['OTHER']);self.assertFalse(self.results()['hypotheses'][0]['evidence_links_consistent'])

if __name__=="__main__": unittest.main()
