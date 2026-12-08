"""Source-bound cross-border case assembly and request prerequisites (MIT)."""
from decimal import Decimal
from fractions import Fraction
from foundation_contract import (validate_common, require_valid, result, text, day,
                                 canonical_hash)
from specialist_contract import validate_profile, review_profile, jurisdiction_issues
from phase4_evidence import shape, resolve, stamp, time_issues, exact_sum

SKILL='cross-border-financial-crime-case-reviewer'
OBJECT='cross_border_financial_crime_case_review'
SCOPE={'case_id':'text','period_from':'date','period_to':'date','jurisdictions':'list',
       'participating_entities':'list','expected_event_keys':'list','extract_complete':'bool',
       'population_unit':'text','aggregation_basis':'text','additivity_reviewed':'bool'}
ENTITY={'entity_id':'text','jurisdiction':'text','role':'text','identity_confirmed':'bool',
        'mandate_scope':'text','lawful_access':'bool','local_restriction':'bool',
        'conflict_reviewed':'bool','request_owner':'text'}
EVENT={'event_namespace':'text','economic_event_id':'text','from_entity':'text','to_entity':'text',
       'occurred_at':'stamp','amount':'decimal','currency':'text','accounting_basis':'text',
       'event_type':'text','jurisdictions':'list'}
HYPOTHESIS={'hypothesis_id':'text','case_id':'text','proposition':'text','support_event_keys':'list',
            'counter_event_keys':'list','alternative_explanation':'text','reviewer_judgment':'text'}
REQUEST={'request_id':'text','from_entity':'text','to_entity':'text','purpose':'text',
         'requested_fields':'list','minimum_necessary_fields':'list','recipient_role':'text',
         'permission_reviewed':'bool','conflicts_resolved':'bool','contains_sar_or_existence':'bool',
         'local_restriction':'bool','retention_owner':'text'}
SCHEMAS={'entities':ENTITY,'events':EVENT,'hypotheses':HYPOTHESIS,'requests':REQUEST}
REQUEST_FIELDS={'economic_event_id','event_namespace','from_entity','to_entity','occurred_at','amount',
                'currency','accounting_basis','event_type','counterparty_role','commercial_purpose','transaction_reference'}
SAR_FIELDS={'sar','sar_existence','sar_exists','sar_status','sar_reference','sar_report','suspicious_activity_report','str','str_existence','stor','stor_existence'}


def validate(doc):
    errors=validate_common(doc,{OBJECT})
    if errors:return errors
    if set(doc)!={'request_id','object_id','object_type','as_of','knowledge_cutoff','workflow','data','sources'}:
        errors.append('exact documented top-level fields required')
    errors+=validate_profile(doc)
    if doc['workflow']['context'].get('activity')!='cross-border-financial-crime-investigation':
        errors.append('unsupported native activity; cross-border-financial-crime-investigation required')
    data=doc['data']
    if set(data)!={'profile','scope','entities','events','hypotheses','requests'}:
        return errors+['exact documented data sections required']
    errors+=shape(data['scope'],SCOPE,'scope')
    for section,schema in SCHEMAS.items():
        rows=data[section]
        if not isinstance(rows,list):errors.append(section+' must be a list');continue
        ids=[]
        for i,row in enumerate(rows):
            errors+=shape(row,schema,section+'['+str(i)+']','record_id')
            if isinstance(row,dict):ids.append(row.get('record_id'))
        if len(set(str(x) for x in ids))!=len(ids):errors.append(section+': duplicate native record_id')
    if errors:return errors
    if data['scope']['case_id']['value']!=doc['object_id']:
        errors.append('scope.case_id must equal actual native object_id')
    supplied_ids=[r['entity_id']['value'] for r in data['entities'] if r['entity_id']['value'] is not None]
    if len(set(supplied_ids))!=len(supplied_ids):
        errors.append('distinct entity_id required; conflicting identity records need a separate review')
    return errors


def compute(doc):
    require_valid(doc,validate)
    data=doc['data'];profile=review_profile(doc);issues=list(profile['gaps'])
    scope,gaps=resolve(doc,data['scope'],SCOPE,'scope');issues+=gaps
    issues+=jurisdiction_issues(profile,scope['jurisdictions'])
    population_issues=[]
    start,end=day(scope['period_from']),day(scope['period_to'])
    if not start or not end or not start<=end<=day(doc['knowledge_cutoff']):
        population_issues.append('case period is unknown, reversed or beyond cutoff')
    if scope['extract_complete'] is not True:population_issues.append('event extract completeness is not established')
    if scope['population_unit']!='economic-event':population_issues.append('case population must use distinct economic-event units')
    if scope['aggregation_basis']!='gross-transfer-event' or scope['additivity_reviewed'] is not True:
        population_issues.append('gross transfer-event additivity is not established; no net wealth or funds inference')
    entities={};entity_findings=[]
    for row in data['entities']:
        v,gaps=resolve(doc,row,ENTITY,'entity.'+row['record_id']);issues+=gaps
        entities[v['entity_id']]=v
        reasons=list(gaps)+jurisdiction_issues(profile,[v['jurisdiction']] if v['jurisdiction'] else None)
        if v['entity_id'] not in (scope['participating_entities'] or []):reasons.append('entity outside declared participating population')
        if v['jurisdiction'] not in (scope['jurisdictions'] or []):reasons.append('entity jurisdiction outside case scope')
        for key in ('identity_confirmed','lawful_access','conflict_reviewed'):
            if v[key] is not True:reasons.append(key+' not established')
        if v['local_restriction'] is not False:reasons.append('local restriction is present or unresolved')
        entity_findings.append({'entity_id':v['entity_id'],'jurisdiction':v['jurisdiction'],
            'prerequisites_consistent':not reasons,'known_local_restriction':v['local_restriction'],
            'gaps':list(dict.fromkeys(reasons))})
        issues+=reasons
    actual_entities={k for k in entities if k is not None}
    if not scope['participating_entities'] or set(scope['participating_entities'])!=actual_entities:
        population_issues.append('participating-entity population is incomplete or inconsistent')
    if doc['workflow']['context']['legal_entity_id'] not in actual_entities:
        population_issues.append('institution legal entity missing from participating entities')
    eligible_entities={r['entity_id'] for r in entity_findings if r['prerequisites_consistent']}
    groups={};event_observations=[];chronology=[]
    for row in data['events']:
        v,gaps=resolve(doc,row,EVENT,'event.'+row['record_id']);reasons=list(gaps)
        key=None
        if v['event_namespace'] and v['economic_event_id']:
            if '::' in v['event_namespace'] or '::' in v['economic_event_id']:
                reasons.append('event identity contains ambiguous reserved separator')
            else:key=v['event_namespace']+'::'+v['economic_event_id']
        else:reasons.append('economic event identity is unknown')
        moment=stamp(v['occurred_at']);reasons+=time_issues(doc,row['occurred_at'],v['occurred_at'],'event time')
        if not start or not end or not moment or not start<=moment.date()<=end:
            reasons.append('event outside established case period')
        for party in ('from_entity','to_entity'):
            if v[party] not in eligible_entities:reasons.append(party+' identity/access/mandate scope is unresolved')
        if v['event_type']!='transfer':reasons.append('only supported gross transfer economic events may be totaled')
        if v['accounting_basis']!='gross_flow':reasons.append('only explicit gross_flow accounting basis supports the gross-transfer-event total; raw net/other bases are retained without conversion')
        if not v['jurisdictions'] or not set(v['jurisdictions']).issubset(scope['jurisdictions'] or []):
            reasons.append('event affected jurisdictions not within case scope')
        reasons+=jurisdiction_issues(profile,v['jurisdictions'])
        if key is not None:groups.setdefault(key,[]).append((v,reasons,row['record_id']))
        else:population_issues.append('one or more event identities are missing')
        event_observations.append({'record_id':row['record_id'],'event_key':key,'observed':v,
                                   'gaps':list(dict.fromkeys(reasons))})
        if moment:chronology.append({'record_id':row['record_id'],'event_key':key,'occurred_at_utc':moment.isoformat()})
        issues+=reasons
    reconciliation=[];eligible={}
    for key,rows in sorted(groups.items()):
        identities=set()
        for v,_,_ in rows:
            normalized=dict(v)
            if stamp(v['occurred_at']):normalized['occurred_at']=stamp(v['occurred_at']).isoformat()
            if v['amount'] is not None:
                exact=Fraction(Decimal(v['amount']));normalized['amount']=[str(exact.numerator),str(exact.denominator)]
            identities.add(canonical_hash(normalized))
        conflicts=len(identities)!=1
        reasons=[reason for _,gaps,_ in rows for reason in gaps]
        if conflicts:reasons.append('conflicting source documents for one economic event; no source chosen silently')
        if not reasons:eligible[key]=rows[0][0]
        reconciliation.append({'event_key':key,'document_count':len(rows),'economic_event_count':1,
            'duplicate_documents':len(rows)-1,'conflict':conflicts,'eligible_for_scoped_total':not reasons,
            'gaps':list(dict.fromkeys(reasons))})
        issues+=reasons
    if not scope['expected_event_keys'] or set(scope['expected_event_keys'])!=set(groups):
        population_issues.append('expected economic-event population differs from observed identities')
    totals=None
    if profile['eligible'] and not population_issues and len(eligible)==len(groups) and groups:
        amounts={}
        for v in eligible.values():amounts.setdefault((v['currency'],v['accounting_basis']),[]).append(v['amount'])
        totals=[{'currency':c,'accounting_basis':b,'gross_transfer_amount':exact_sum(a),
                 'economic_event_count':len(a),'scope':'supplied gross economic events only; not net funds/wealth'}
                for (c,b),a in sorted(amounts.items())]
    else:population_issues.append('scoped event total withheld for unresolved evidence/profile/population')
    hypotheses=[]
    if not data['hypotheses']:issues.append('no sourced investigative hypothesis/counterevidence review supplied')
    for row in data['hypotheses']:
        v,gaps=resolve(doc,row,HYPOTHESIS,'hypothesis.'+row['record_id']);reasons=list(gaps)
        if v['case_id']!=doc['object_id']:reasons.append('hypothesis concerns a different case')
        for field in ('support_event_keys','counter_event_keys'):
            if v[field] is None or any(key not in eligible for key in v[field] or []):reasons.append(field+' references unresolved/out-of-case evidence')
        hypotheses.append({'hypothesis_id':v['hypothesis_id'],'proposition':v['proposition'],
             'support_event_keys':v['support_event_keys'],'counter_event_keys':v['counter_event_keys'],
             'alternative_explanation':v['alternative_explanation'],'supplied_reviewer_judgment':v['reviewer_judgment'],
             'linkage_consistent':not reasons,'gaps':list(dict.fromkeys(reasons)),
             'truth_or_guilt_determined':False});issues+=reasons
    requests=[]
    for row in data['requests']:
        v,gaps=resolve(doc,row,REQUEST,'request.'+row['record_id']);reasons=list(gaps)
        if not profile['eligible']:reasons.append('specialist profile prerequisites unresolved')
        for field in ('from_entity','to_entity'):
            if v[field] not in eligible_entities:reasons.append(field+' mandate/access/entity scope unresolved')
        if v['from_entity']==v['to_entity']:reasons.append('cross-border request needs distinct participating entities')
        elif v['from_entity'] in entities and v['to_entity'] in entities and entities[v['from_entity']]['jurisdiction']==entities[v['to_entity']]['jurisdiction']:
            reasons.append('request is not established as cross-border')
        if not v['requested_fields'] or v['minimum_necessary_fields'] is None or not set(v['requested_fields']).issubset(v['minimum_necessary_fields']):
            reasons.append('requested field minimization is not established')
        for flag in ('permission_reviewed','conflicts_resolved'):
            if v[flag] is not True:reasons.append(flag+' is not established')
        if v['contains_sar_or_existence'] is not False:reasons.append('SAR/existence confidentiality unresolved or prohibited in this sharing method')
        requested=v['requested_fields'] or []
        if any(field.casefold() in SAR_FIELDS for field in requested):
            reasons.append('explicit SAR/existence requested field contradicts the unsupported payload classification')
        if any(field not in REQUEST_FIELDS for field in requested):
            reasons.append('requested field outside the supported structured-field vocabulary; human sensitivity review required')
        if v['local_restriction'] is not False:reasons.append('local disclosure restriction is present or unresolved')
        requests.append({'request_id':v['request_id'],'from_entity':v['from_entity'],'to_entity':v['to_entity'],
             'requested_fields':v['requested_fields'],'prerequisites_consistent':not reasons,
             'disclosure_authorized':False,'status':'draft-request-for-human-review' if not reasons else 'request-withheld',
             'gaps':list(dict.fromkeys(reasons))});issues+=reasons
    issues+=population_issues
    return result(doc,SKILL,'cross-border-source-bound/1.0',{
        'profile_review':profile,'scope':scope,'entity_review':entity_findings,
        'event_observations':event_observations,'event_reconciliation':reconciliation,
        'chronology':sorted(chronology,key=lambda r:(r['occurred_at_utc'],r['record_id'])),
        'totals_by_currency_and_basis':totals,'population_gaps':population_issues,
        'hypotheses':hypotheses,'requests':requests,'disclosure_authorized':False,
        'case_disposition':'not-determined'},issues,
        ['No cross-border disclosure, SAR/existence sharing, filing, source authentication or legal opinion is performed.',
         'Gross event totals preserve currency and accounting basis; they do not establish proceeds, funds availability or wrongdoing.'],
        ['financial-crime-case-investigator','financial-crime-information-sharing-reviewer','financial-crime-case-quality-reviewer'])
