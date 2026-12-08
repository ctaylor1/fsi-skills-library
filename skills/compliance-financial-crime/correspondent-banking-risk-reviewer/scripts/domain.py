"""Scoped respondent/activity/control review; no relationship decision (MIT)."""
from __future__ import annotations
from foundation_contract import require_valid, result, day
from specialist_contract import review_profile, jurisdiction_issues
from method_support import T,B,I,D,L,N,C,E,validate_schema,resolve,date_issues,exact_sum,deduplicate_events

SKILL='correspondent-banking-risk-reviewer'
OBJECT_TYPE='correspondent_banking_review'
METHOD='source-bound-correspondent-activity-control-review/1.0'
OBJECTS={
 'relationship':{'relationship_id':T,'respondent_id':T,'respondent_legal_entity_id':T,
    'respondent_jurisdiction':T,'purpose':T,'products':L,'account_ids':L,'jurisdictions':L,
    'downstream_ids':L,'downstream_allowed':B,'payable_through':B,'scope_reviewed':B},
 'population':{'population_id':T,'period_from':D,'period_to':D,'expected_event_ids':L,
    'extract_complete':B,'expected_count':I,'received_count':I,'reconciliation_ref':T},
 'due_diligence':{'license_reviewed':B,'ownership_reviewed':B,'supervision_reviewed':B,
    'respondent_controls_reviewed':B,'nested_assessment_complete':B,
    'payable_through_due_diligence_complete':B,'edd_applicability_reviewed':B,
    'edd_required':B,'edd_completed':B,'control_responsibility_ref':T,'reviewed_on':D}
}
COLLECTIONS={
 'activity':('activity_record_id',{'economic_event_id':T,'respondent_id':T,'account_id':T,
    'event_on':D,'origin_jurisdiction':T,'destination_jurisdiction':T,'product':T,
    'amount':N,'currency':C,'accounting_basis':E('gross','net'),'downstream_id':T,
    'end_customer_id':T,'originator_details_present':B,'beneficiary_details_present':B,'payable_through':B}),
 'downstream':('downstream_record_id',{'downstream_id':T,'respondent_id':T,'legal_entity_id':T,
    'jurisdiction':T,'nested':B,'identities_available':B,'dd_controls_observed':B,
    'payment_control_owner':T,'information_access_available':B,'observed_on':D,
    'evidence_ref':T,'period_from':D,'period_to':D}),
 'controls':('control_id',{'respondent_id':T,'account_id':T,'period_from':D,'period_to':D,
    'owner':T,'procedure':T,'observation_ref':T,'observation':E('observed-pass','observed-fail','not-tested'),
    'observed_on':D,'event_ids':L})
}


def validate(doc):
    errors,_=validate_schema(doc,OBJECT_TYPE,OBJECTS,COLLECTIONS)
    if errors:return errors,[]
    d=doc['data'];r=d['relationship'];p=d['population']
    if doc['workflow']['context']['activity']!='correspondent-banking':errors.append('native activity must be correspondent-banking')
    if r['relationship_id']['value']!=doc['object_id']:errors.append('relationship_id must match native object_id')
    start,end=(day(p[k]['value']) for k in ('period_from','period_to'))
    if start and end and start>end:errors.append('population period ends before start')
    if end and end>day(doc['knowledge_cutoff']):errors.append('population period exceeds knowledge cutoff')
    return errors,[]


def compute(doc):
    require_valid(doc,validate)
    issues=[];unknown=[];adverse=[];d=doc['data'];profile=review_profile(doc)
    r=resolve(doc,d['relationship'],OBJECTS['relationship'],'relationship',issues)
    p=resolve(doc,d['population'],OBJECTS['population'],'population',issues)
    dd=resolve(doc,d['due_diligence'],OBJECTS['due_diligence'],'due_diligence',issues)
    unknown+=profile['gaps']+jurisdiction_issues(profile,r['jurisdictions'])
    if any(v is None for v in r.values()):unknown.append('respondent, product, account, downstream or purpose scope unresolved')
    if r['respondent_jurisdiction'] is None or r['respondent_jurisdiction'] not in (r['jurisdictions'] or []):
        unknown.append('respondent jurisdiction is not within affected relationship scope')
    if r['scope_reviewed'] is False:adverse.append('relationship scope review is explicitly adverse')
    elif r['scope_reviewed'] is not True:unknown.append('relationship scope review unestablished')
    for key in ('license_reviewed','ownership_reviewed','supervision_reviewed','respondent_controls_reviewed',
                'nested_assessment_complete','edd_applicability_reviewed'):
        if dd[key] is False:adverse.append('due_diligence.'+key+' is explicitly incomplete/adverse')
        elif dd[key] is not True:unknown.append('due_diligence.'+key+' unestablished')
    if r['payable_through'] is True:
        if dd['payable_through_due_diligence_complete'] is False:adverse.append('payable-through due diligence explicitly incomplete')
        elif dd['payable_through_due_diligence_complete'] is not True:unknown.append('payable-through due diligence unestablished')
    if dd['edd_required'] is None:unknown.append('EDD applicability conclusion is unknown')
    elif dd['edd_required'] is True:
        if dd['edd_completed'] is False:adverse.append('required EDD explicitly incomplete')
        elif dd['edd_completed'] is not True:unknown.append('required EDD completion unestablished')
    if dd['control_responsibility_ref'] is None:unknown.append('control responsibility allocation is unknown')
    unknown+=date_issues(doc,d['due_diligence']['reviewed_on'],dd['reviewed_on'],'due_diligence.reviewed_on')
    activity=[];eligible=[];activity_unknown=[];encountered_downstream=set();all_event_ids=set()
    for raw in d['activity']:
        v=resolve(doc,raw,COLLECTIONS['activity'][1],raw['activity_record_id'],issues)
        gaps=[];concerns=[]
        for key in ('economic_event_id','respondent_id','account_id','event_on','origin_jurisdiction',
                    'destination_jurisdiction','product','amount','currency','accounting_basis','downstream_id',
                    'end_customer_id','originator_details_present','beneficiary_details_present','payable_through'):
            if v[key] is None:gaps.append(key+' unsupported/unknown')
        if v['economic_event_id'] is not None:all_event_ids.add(v['economic_event_id'])
        if v['respondent_id'] is not None and v['respondent_id']!=r['respondent_id']:gaps.append('activity respondent differs from relationship')
        if v['account_id'] is not None and v['account_id'] not in (r['account_ids'] or []):gaps.append('account outside declared relationship')
        if v['product'] is not None and v['product'] not in (r['products'] or []):gaps.append('product outside declared relationship')
        for key in ('origin_jurisdiction','destination_jurisdiction'):
            if v[key] is not None:
                unknown.extend(raw['activity_record_id']+': '+x for x in jurisdiction_issues(profile,[v[key]]))
                if v[key] not in (r['jurisdictions'] or []):gaps.append('activity corridor outside declared affected scope')
        gaps+=date_issues(doc,raw['event_on'],v['event_on'],raw['activity_record_id']+'.event_on')
        if day(v['event_on']) and day(p['period_from']) and day(p['period_to']) and not day(p['period_from'])<=day(v['event_on'])<=day(p['period_to']):
            gaps.append('activity outside reconciled population period')
        if v['downstream_id'] is not None and v['downstream_id']!='DIRECT':
            encountered_downstream.add(v['downstream_id'])
            if v['downstream_id'] not in (r['downstream_ids'] or []):gaps.append('observed downstream party outside declared population')
            if r['downstream_allowed'] is False:concerns.append('observed downstream access conflicts with supplied relationship permission')
        if v['payable_through'] is True and r['payable_through'] is False:
            concerns.append('observed payable-through access differs from supplied account purpose')
        for key in ('originator_details_present','beneficiary_details_present'):
            if v[key] is False:concerns.append('observed missing '+key)
        if gaps:activity_unknown.append(raw['activity_record_id'])
        else:eligible.append(v)
        adverse.extend(raw['activity_record_id']+': '+x for x in concerns)
        activity.append({'activity_record_id':raw['activity_record_id'],'supplied_evidence':v,
                         'eligible_observation':not gaps,'known_concerns':concerns,'unknowns':gaps})
        issues.extend(raw['activity_record_id']+': '+x for x in gaps+concerns)
    economic_fields=list(COLLECTIONS['activity'][1]);economic_fields.remove('economic_event_id')
    unique,duplicates,conflicts=deduplicate_events(eligible,economic_fields)
    if conflicts:unknown.append('conflicting economic event identity withholds dependent totals')
    expected=p['expected_event_ids'];event_ids={v['economic_event_id'] for v in unique}
    pop_ok=expected is not None and bool(expected) and set(expected)==event_ids and p['expected_count']==len(expected) and p['received_count']==len(event_ids) and p['extract_complete'] is True and p['reconciliation_ref'] is not None and not activity_unknown and not conflicts
    if not pop_ok:unknown.append('complete expected/received economic-event population does not reconcile')
    groups={}
    for row in unique:
        key=(row['currency'],row['accounting_basis'])
        groups.setdefault(key,[]).append(row['amount'])
    amounts=[{'currency':currency,'accounting_basis':basis,'distinct_event_count':len(values),
              'observed_subtotal':exact_sum(values) if not conflicts else None,
              'complete_population_total':exact_sum(values) if pop_ok else None}
             for (currency,basis),values in sorted(groups.items())]
    downstream=[];observed_downstream=set();downstream_identity={}
    for raw in d['downstream']:
        v=resolve(doc,raw,COLLECTIONS['downstream'][1],raw['downstream_record_id'],issues)
        gaps=[];concerns=[]
        for key in COLLECTIONS['downstream'][1]:
            if v[key] is None:gaps.append(key+' unsupported/unknown')
        if v['downstream_id'] is not None:observed_downstream.add(v['downstream_id'])
        identity=(v['respondent_id'],v['legal_entity_id'],v['jurisdiction'])
        if v['downstream_id'] in downstream_identity and downstream_identity[v['downstream_id']] != identity:
            gaps.append('downstream identity conflicts across supplied workpapers')
        elif v['downstream_id'] is not None:downstream_identity[v['downstream_id']]=identity
        if v['respondent_id']!=r['respondent_id']:gaps.append('downstream record belongs to another respondent')
        if v['downstream_id'] not in (r['downstream_ids'] or []):gaps.append('downstream record outside declared relationship')
        if v['jurisdiction'] is not None:
            gaps+=jurisdiction_issues(profile,[v['jurisdiction']])
            if v['jurisdiction'] not in (r['jurisdictions'] or []):gaps.append('downstream jurisdiction outside declared relationship')
        if not day(v['period_from']) or not day(v['period_to']) or not day(p['period_from']) or not day(p['period_to']) or not day(v['period_from'])<=day(p['period_from'])<=day(p['period_to'])<=day(v['period_to']):
            gaps.append('downstream observations do not cover reviewed population period')
        gaps+=date_issues(doc,raw['observed_on'],v['observed_on'],raw['downstream_record_id']+'.observed_on')
        if day(v['observed_on']) and day(v['period_to']) and day(v['observed_on'])<day(v['period_to']):
            gaps.append('downstream performed-observation date predates its claimed period end')
        for key in ('identities_available','dd_controls_observed','information_access_available'):
            if v[key] is False:concerns.append('observed downstream '+key+' is false')
        if v['nested'] is not True:gaps.append('nested-relationship characterization unknown or inconsistent')
        if gaps:unknown.extend(raw['downstream_record_id']+': '+x for x in gaps)
        adverse.extend(raw['downstream_record_id']+': '+x for x in concerns)
        downstream.append({'downstream_record_id':raw['downstream_record_id'],'supplied_evidence':v,
                           'scope_consistent':not gaps,'known_concerns':concerns,'unknowns':gaps})
    expected_downstream=r['downstream_ids']
    downstream_ok=expected_downstream is not None and set(expected_downstream)==observed_downstream and encountered_downstream.issubset(observed_downstream)
    if not downstream_ok:unknown.append('expected, observed and actually used downstream populations do not reconcile')
    controls=[];tested_events=set();passed_events=set();failed=[]
    for raw in d['controls']:
        v=resolve(doc,raw,COLLECTIONS['controls'][1],raw['control_id'],issues)
        gaps=[]
        if any(v[k] is None for k in COLLECTIONS['controls'][1]):gaps.append('control ownership, procedure, observation or coverage unknown')
        if v['respondent_id']!=r['respondent_id'] or v['account_id'] not in (r['account_ids'] or []):gaps.append('control belongs to another respondent/account')
        if not day(v['period_from']) or not day(v['period_to']) or not day(p['period_from']) or not day(p['period_to']) or not day(v['period_from'])<=day(p['period_from'])<=day(p['period_to'])<=day(v['period_to']):
            gaps.append('control observations do not cover reviewed period')
        if v['event_ids'] is not None and not set(v['event_ids']).issubset(event_ids):gaps.append('control coverage references economic events outside reconciled activity')
        # A test of account A cannot cover an event that only belongs to account B.
        accounted={a['economic_event_id'] for a in unique if a['account_id']==v['account_id']}
        if v['event_ids'] is not None and not set(v['event_ids']).issubset(accounted):gaps.append('control event IDs differ from its account scope')
        gaps+=date_issues(doc,raw['observed_on'],v['observed_on'],raw['control_id']+'.observed_on')
        observed_on=day(v['observed_on'])
        if observed_on and day(v['period_to']) and observed_on<day(v['period_to']):
            gaps.append('performed control observation predates the end of its claimed observation period')
        if observed_on and v['event_ids'] is not None:
            covered=[day(a['event_on']) for a in unique if a['economic_event_id'] in v['event_ids']]
            if any(event is not None and event>observed_on for event in covered):
                gaps.append('performed control observation predates a covered economic event')
        observed=not gaps and v['observation'] in {'observed-pass','observed-fail'}
        if observed:
            tested_events.update(v['event_ids'])
            if v['observation']=='observed-pass':passed_events.update(v['event_ids'])
            else:failed.append(raw['control_id']);adverse.append(raw['control_id']+': observed control failure')
        elif v['observation']=='not-tested':gaps.append('control is explicitly not tested')
        if gaps:unknown.extend(raw['control_id']+': '+x for x in gaps)
        controls.append({'control_id':raw['control_id'],'supplied_evidence':v,'eligible_scoped_observation':observed,'unknowns':gaps})
    coverage=None if not pop_ok else {'tested_distinct_events':len(tested_events),'population_distinct_events':len(expected),'unit':'economic-event'}
    if not controls or not pop_ok or tested_events!=event_ids:unknown.append('actual control-observation event coverage is incomplete/unreconciled')
    unknown=list(dict.fromkeys(unknown));adverse=list(dict.fromkeys(adverse));issues.extend(unknown+adverse)
    consistent=None if not profile['eligible'] or unknown else not bool(adverse)
    return result(doc,SKILL,METHOD,{'specialist_profile_review':profile,'relationship_scope':r,
        'population_evidence':p,'due_diligence_evidence':dd,'activity_observations':activity,
        'population_reconciled':pop_ok,'distinct_observed_economic_events':len(unique),
        'duplicate_economic_event_ids':duplicates,'conflicting_economic_event_ids':conflicts,
        'amounts_by_currency_and_basis':amounts,'downstream_observations':downstream,
        'downstream_population_reconciled':downstream_ok,'control_observations':controls,
        'control_observation_coverage':coverage,'failed_control_ids':failed,
        'known_adverse_observations':adverse,'unknown_evidence':unknown,
        'supplied_relationship_review_consistent':consistent,
        'relationship_acceptance':'not-issued','risk_rating':'not-issued','account_action':'not-performed',
        'blanket_derisking':'not-performed','reportability':'human-owned'},issues,
        ['Respondent, nested and payable-through risks are evaluated against the supplied scoped facts, not nationality-based defaults.',
         'Questionnaire assertions and observed control workpapers are separate evidence; claimed procedures do not count as performed tests.',
         'Currency/basis groups remain separate. Missing/conflicting identity or population scope withholds dependent full-population totals.',
         'A sourced reviewer/profile assertion is not authenticated appointment, current legal applicability, relationship approval or independent assurance.'],
        ['customer-due-diligence-reviewer','enhanced-due-diligence-assessor','sanctions-exposure-reviewer','transaction-monitoring-effectiveness-reviewer'])
