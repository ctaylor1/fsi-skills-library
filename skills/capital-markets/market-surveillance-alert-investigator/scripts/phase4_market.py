"""Scoped order/trade/message evidence review without abuse adjudication (MIT)."""
from decimal import Decimal
from fractions import Fraction
from foundation_contract import validate_common,require_valid,result,canonical_hash,day
from specialist_contract import validate_profile,review_profile,jurisdiction_issues
from phase4_evidence import shape,resolve,stamp,time_issues,exact_sum,ratio
SKILL='market-surveillance-alert-investigator'
OBJECT='market_surveillance_case_review'
SCOPE={'episode_id':'text','alert_id':'text','triage_case_id':'text','escalated_by':'text',
 'escalation_received_on':'date','jurisdictions':'list','account_id':'text','instrument_id':'text',
 'venue_id':'text','session_id':'text','session_open':'stamp','session_close':'stamp',
 'period_from':'stamp','period_to':'stamp','quantity_unit':'text','expected_event_ids':'list',
 'extract_complete':'bool','order_stream_complete':'bool','trade_stream_complete':'bool',
 'message_stream_complete':'bool','hypotheses_reviewed':'bool'}
CONTEXT={'account_id':'text','instrument_id':'text','venue_id':'text','session_id':'text'}
ORDER={'event_id':'text','order_id':'text','occurred_at':'stamp','sequence':'int',**CONTEXT,
 'action':'text','side':'text','quantity':'decimal','quantity_unit':'text'}
TRADE={'event_id':'text','trade_id':'text','order_id':'text','occurred_at':'stamp',**CONTEXT,
 'side':'text','quantity':'decimal','quantity_unit':'text','price':'decimal','currency':'text'}
MESSAGE={'event_id':'text','message_id':'text','occurred_at':'stamp',**CONTEXT,
 'linked_order_ids':'list','proposition':'text','supplied_interpretation':'text'}
HYPOTHESIS={'hypothesis_id':'text','episode_id':'text','proposition':'text','support_event_ids':'list',
 'counter_event_ids':'list','alternative_explanation':'text','reviewer_judgment':'text'}
MARKET={'instrument_id':'text','venue_id':'text','session_id':'text','period_from':'stamp','period_to':'stamp',
 'quantity_unit':'text','total_market_volume':'decimal','coverage_complete':'bool'}
CRITERIA={'cancel_proportion_threshold':'decimal','direction':'text','criterion_owner':'text',
 'method_ref':'text','method_version':'text'}
SCHEMAS={'orders':ORDER,'trades':TRADE,'messages':MESSAGE,'hypotheses':HYPOTHESIS}


def validate(doc):
    errors=validate_common(doc,{OBJECT})
    if errors:return errors
    if doc.get('mode')!='source_bound':errors.append('explicit mode=source_bound required')
    if set(doc)!={'mode','request_id','object_id','object_type','as_of','knowledge_cutoff','workflow','data','sources'}:
        errors.append('exact documented source_bound top-level fields required')
    errors+=validate_profile(doc)
    if doc['workflow']['context'].get('activity')!='escalated-market-surveillance':
        errors.append('unsupported native activity; escalated-market-surveillance required')
    data=doc['data']
    if set(data)!={'profile','scope','orders','trades','messages','hypotheses','market_context','criteria'}:
        return errors+['exact documented source_bound data sections required']
    errors+=shape(data['scope'],SCOPE,'scope')
    errors+=shape(data['market_context'],MARKET,'market_context')
    errors+=shape(data['criteria'],CRITERIA,'criteria')
    for section,schema in SCHEMAS.items():
        rows=data[section]
        if not isinstance(rows,list):errors.append(section+' must be a list');continue
        ids=[]
        for i,row in enumerate(rows):
            errors+=shape(row,schema,section+'['+str(i)+']','record_id')
            if isinstance(row,dict):ids.append(row.get('record_id'))
        if len(set(str(x) for x in ids))!=len(ids):errors.append(section+': duplicate record_id')
    if errors:return errors
    if data['scope']['episode_id']['value']!=doc['object_id']:errors.append('episode_id must retain actual native object_id')
    return errors


def compute(doc):
    require_valid(doc,validate);data=doc['data'];profile=review_profile(doc);issues=list(profile['gaps'])
    scope,gaps=resolve(doc,data['scope'],SCOPE,'scope');issues+=gaps;scope_gaps=list(gaps)
    scope_gaps+=jurisdiction_issues(profile,scope['jurisdictions'])
    for flag in ('extract_complete','order_stream_complete','trade_stream_complete','message_stream_complete','hypotheses_reviewed'):
        if scope[flag] is not True:scope_gaps.append(flag+' is not established')
    if not scope['triage_case_id'] or not scope['escalated_by']:scope_gaps.append('source-bound triage escalation is not established')
    if not day(scope['escalation_received_on']) or day(scope['escalation_received_on'])>day(doc['knowledge_cutoff']):scope_gaps.append('escalation is unknown or beyond cutoff')
    opening,closing,start,end=[stamp(scope[k]) for k in ('session_open','session_close','period_from','period_to')]
    if not all([opening,closing,start,end]) or not opening<=start<=end<=closing:
        scope_gaps.append('episode must lie within the declared timezone-aware venue session')
    if end and end.date()>day(doc['knowledge_cutoff']):scope_gaps.append('episode ends beyond knowledge cutoff')
    records={};observations=[];chronology=[]
    for section,schema in SCHEMAS.items():
        if section=='hypotheses':continue
        for row in data[section]:
            v,gaps=resolve(doc,row,schema,section+'.'+row['record_id']);reasons=list(gaps)
            for key in CONTEXT:
                if v[key]!=scope[key]:reasons.append(key+' differs from the actual episode scope')
            moment=stamp(v['occurred_at']);reasons+=time_issues(doc,row['occurred_at'],v['occurred_at'],section+' observed time')
            if not moment or not start or not end or not start<=moment<=end:reasons.append('event outside established episode period')
            if section in {'orders','trades'}:
                if v['quantity_unit']!=scope['quantity_unit']:reasons.append('quantity units differ from episode')
                if v['side'] not in {'buy','sell'}:reasons.append('supported order/trade side unknown')
            if section=='orders' and v['action'] not in {'new','amend','cancel'}:reasons.append('unsupported or unknown order lifecycle action')
            if v['event_id']:records.setdefault(v['event_id'],[]).append((section,v,reasons,row['record_id']))
            else:scope_gaps.append('one or more economic event IDs are unknown')
            observations.append({'record_id':row['record_id'],'stream':section,'observed':v,'gaps':list(dict.fromkeys(reasons))})
            if moment:chronology.append({'event_id':v['event_id'],'stream':section,'occurred_at_utc':moment.isoformat(),'record_id':row['record_id']})
            issues+=reasons
    eligible={};reconciliation=[]
    for eid,rows in sorted(records.items()):
        signatures=set()
        for stream,v,_,_ in rows:
            normalized=dict(v)
            if stamp(v['occurred_at']):normalized['occurred_at']=stamp(v['occurred_at']).isoformat()
            for field in ('quantity','price'):
                if v.get(field) is not None:
                    exact=Fraction(Decimal(v[field]));normalized[field]=[str(exact.numerator),str(exact.denominator)]
            signatures.add(canonical_hash({'stream':stream,'observed':normalized}))
        conflicts=len(signatures)!=1;reasons=[g for _,_,gs,_ in rows for g in gs]
        if conflicts:reasons.append('one event identity has conflicting source records; no source silently chosen')
        if not reasons:eligible[eid]=(rows[0][0],rows[0][1])
        reconciliation.append({'event_id':eid,'document_count':len(rows),'duplicate_documents':len(rows)-1,
            'conflict':conflicts,'eligible':not reasons,'gaps':list(dict.fromkeys(reasons))});issues+=reasons
    if scope['expected_event_ids'] is None or not scope['expected_event_ids'] or set(scope['expected_event_ids'])!=set(records):scope_gaps.append('expected source event population does not reconcile')
    if len(eligible)!=len(records):scope_gaps.append('one or more events have unresolved source/scope/identity evidence')
    orders={};trades=[];messages=[];lifecycle_issues=[]
    for stream,v in eligible.values():
        if stream=='orders':orders.setdefault(v['order_id'],[]).append(v)
        elif stream=='trades':trades.append(v)
        else:messages.append(v)
    valid_orders=set();cancelled=set()
    for oid,events in orders.items():
        ordered=sorted(events,key=lambda r:(stamp(r['occurred_at']),r['sequence']))
        seqs=[v['sequence'] for v in ordered];actions=[v['action'] for v in ordered];reasons=[]
        if len(set(seqs))!=len(seqs) or seqs!=sorted(seqs):reasons.append('order sequence/time precedence is inconsistent')
        if actions.count('new')!=1 or actions[0]!='new':reasons.append('order opening/new event is absent or inconsistent')
        if 'cancel' in actions and (actions.count('cancel')!=1 or actions[-1]!='cancel'):reasons.append('order events after cancellation or repeated cancellation')
        if len({v['side'] for v in ordered})!=1:reasons.append('order side changes require separate reviewed lifecycle method')
        if reasons:lifecycle_issues += [str(oid)+': '+g for g in reasons]
        else:
            valid_orders.add(oid)
            if actions[-1]=='cancel':cancelled.add(oid)
    trade_keys={};observed_trade_ids=set()
    for v in trades:
        if v['order_id'] not in valid_orders:lifecycle_issues.append('trade '+str(v['trade_id'])+' has no resolved in-period order lifecycle')
        elif stamp(v['occurred_at'])<min(stamp(x['occurred_at']) for x in orders[v['order_id']]):lifecycle_issues.append('trade precedes source order')
        if v['trade_id'] in trade_keys and canonical_hash(v)!=canonical_hash(trade_keys[v['trade_id']]):lifecycle_issues.append('one trade identity has multiple event representations; economic identity review required')
        trade_keys[v['trade_id']]=v;observed_trade_ids.add(v['trade_id'])
    # Joined quantities use source new/amend total-order quantities and unique fills.
    # Cancel quantities are retained observations, never additional submitted volume.
    for oid in valid_orders:
        timeline=[(stamp(v['occurred_at']),0,v['sequence'],v) for v in orders[oid]]
        timeline += [(stamp(v['occurred_at']),1,str(v['trade_id']),v) for v in trade_keys.values() if v['order_id']==oid]
        filled=Fraction();active=None;cancelled_at=None;side=None
        for moment,kind,_,v in sorted(timeline,key=lambda row:(row[0],row[1],row[2])):
            if kind==0:
                if v['action'] in {'new','amend'}:
                    active=Fraction(Decimal(v['quantity']));side=v['side']
                    if active<=0:lifecycle_issues.append(str(oid)+': nonpositive total order quantity is unsupported')
                    if filled>active:lifecycle_issues.append(str(oid)+': amended total quantity is below prior cumulative fills')
                else:cancelled_at=moment
            else:
                qty=Fraction(Decimal(v['quantity']))
                if side is None or v['side']!=side:lifecycle_issues.append(str(oid)+': execution side differs from source order side')
                if cancelled_at is not None and moment>=cancelled_at:lifecycle_issues.append(str(oid)+': execution is at or after cancellation; precedence unresolved')
                if qty<=0:lifecycle_issues.append(str(oid)+': nonpositive fill quantity is unsupported')
                filled+=qty
                if active is None or filled>active:lifecycle_issues.append(str(oid)+': cumulative executed quantity exceeds source total order quantity')
    for v in messages:
        if v['linked_order_ids'] is None or any(x not in valid_orders for x in v['linked_order_ids'] or []):lifecycle_issues.append('message links unresolved/out-of-episode order')
    scope_gaps+=lifecycle_issues
    observations_complete=not scope_gaps
    counts={'submitted_order_count':len(valid_orders),'cancelled_order_count':len(cancelled),
            'observed_trade_count':len(observed_trade_ids),'observed_message_count':len(messages),
            'scope':'eligible supplied records; incomplete source populations do not establish whole-case rates'}
    cancel_ratio=ratio(len(cancelled),len(valid_orders)) if observations_complete else None
    market,mgaps=resolve(doc,data['market_context'],MARKET,'market_context')
    for key in ('instrument_id','venue_id','session_id','quantity_unit'):
        if market[key]!=scope[key]:mgaps.append('market denominator '+key+' differs from actual episode')
    for key in ('period_from','period_to'):
        if not stamp(market[key]) or stamp(market[key])!=stamp(scope[key]):mgaps.append('market denominator period differs from actual episode')
    if market['coverage_complete'] is not True:mgaps.append('market denominator coverage incomplete')
    if market['total_market_volume'] is None or Decimal(market['total_market_volume'])<=0:mgaps.append('positive market-volume denominator not established')
    executed=exact_sum([v['quantity'] for v in trade_keys.values()]) if observations_complete else None
    participation=None
    if executed is not None and not mgaps:
        num,den=Fraction(Decimal(executed)),Fraction(Decimal(market['total_market_volume']))
        if num>den:mgaps.append('episode executed volume exceeds scoped market denominator')
        else:
            q=num/den;participation={'numerator':q.numerator,'denominator':q.denominator,'unit':'quantity participation proportion'}
    criteria,cgaps=resolve(doc,data['criteria'],CRITERIA,'criteria')
    if criteria['direction']!='>=':cgaps.append('only explicit greater-or-equal cancel-proportion comparison is supported')
    if criteria['cancel_proportion_threshold'] is None or not 0<=Decimal(criteria['cancel_proportion_threshold'])<=1:cgaps.append('criterion must be an exact proportion in [0,1]')
    if criteria['method_ref']!=profile['values']['method_ref'] or criteria['method_version']!=profile['values']['method_version']:cgaps.append('criterion is not bound to the supplied specialist profile method/version')
    comparison=None
    if cancel_ratio is not None and profile['eligible'] and not cgaps:
        comparison=Fraction(cancel_ratio['numerator'],cancel_ratio['denominator'])>=Fraction(Decimal(criteria['cancel_proportion_threshold']))
    else:cgaps.append('cancellation comparison withheld for incomplete population/profile/criterion')
    hypotheses=[]
    if not data['hypotheses']:scope_gaps.append('no sourced hypothesis and counterevidence review supplied')
    for row in data['hypotheses']:
        v,gaps=resolve(doc,row,HYPOTHESIS,'hypothesis.'+row['record_id']);reasons=list(gaps)
        if v['episode_id']!=doc['object_id']:reasons.append('hypothesis concerns another episode')
        for key in ('support_event_ids','counter_event_ids'):
            if v[key] is None or any(e not in eligible for e in v[key] or []):reasons.append(key+' includes unresolved/out-of-episode evidence')
        hypotheses.append({**v,'evidence_links_consistent':not reasons,'gaps':list(dict.fromkeys(reasons)),
                            'intent_or_market_abuse_determined':False});issues+=reasons
    issues+=scope_gaps+mgaps+cgaps
    return result(doc,SKILL,'market-source-bound/1.0',{
        'profile_review':profile,'episode_scope':scope,'observations':observations,
        'event_reconciliation':reconciliation,'chronology':sorted(chronology,key=lambda r:(r['occurred_at_utc'],r['record_id'])),
        'observed_counts':counts,'cancel_proportion':cancel_ratio,'executed_quantity':executed,
        'quantity_unit':scope['quantity_unit'],'market_volume_participation':participation,
        'cancel_criterion_met':comparison,'hypotheses':hypotheses,'population_gaps':list(dict.fromkeys(scope_gaps)),
        'market_denominator_gaps':list(dict.fromkeys(mgaps)),'criterion_gaps':list(dict.fromkeys(cgaps)),
        'market_abuse_determined':False,'case_closed':False,'regulatory_report_filed':False},issues,
        ['Observed cancellations, ratios, messages and threshold comparisons do not determine intent, market abuse or an exonerating disposition.',
         'Legacy default scoring is a separate preserved mode; no default scoring or jurisdiction is inherited here.',
         'No OMS/EMS, market-data, communications or live case-management integration is bundled.'],
        ['surveillance-alert-triager','communications-compliance-reviewer','financial-crime-case-quality-reviewer'])
