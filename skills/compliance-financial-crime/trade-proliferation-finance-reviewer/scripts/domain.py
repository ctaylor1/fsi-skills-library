"""One trade's documentary reconciliation and scoped PF review; no disposition (MIT)."""
from __future__ import annotations
from fractions import Fraction
from foundation_contract import require_valid, result, day
from specialist_contract import review_profile, jurisdiction_issues
from method_support import T,B,D,L,N,C,E,validate_schema,resolve,date_issues,exact_sum,deduplicate_events

SKILL='trade-proliferation-finance-reviewer'
OBJECT_TYPE='trade_proliferation_finance_review'
METHOD='source-bound-trade-document-and-pf-review/1.0'
OBJECTS={
 'trade':{'trade_id':T,'shipment_id':T,'invoice_id':T,'economic_event_id':T,'goods_code':T,
          'quantity_unit':T,'currency':C,'buyer_id':T,'seller_id':T,'end_user_id':T,
          'jurisdictions':L,'route':L,'intended_use':T,'period_from':D,'period_to':D},
 'review':{'documents_complete':B,'payments_complete':B,'expected_payment_event_ids':L,
           'expected_document_ids':L,'required_document_kinds':L,'restriction_review_complete':B,
           'legal_interpretation_ref':T,'end_use_reviewed':B,'ownership_reviewed':B,'reviewed_on':D}
}
COLLECTIONS={
 'documents':('document_id',{'kind':E('invoice','transport','packing','customs','end-use'),
   'trade_id':T,'shipment_id':T,'invoice_id':T,'economic_event_id':T,'record_version':T,
   'goods_code':T,'quantity':N,'quantity_unit':T,'amount':N,'currency':C,
   'buyer_id':T,'seller_id':T,'end_user_id':T,'intended_use':T,'issued_on':D,'authoritative':B}),
 'payments':('payment_record_id',{'economic_event_id':T,'trade_id':T,'shipment_id':T,'invoice_id':T,
   'amount':N,'currency':C,'payer_id':T,'payee_id':T,'paid_on':D,'accounting_basis':E('gross','net')}),
 'restrictions':('restriction_id',{'subject_id':T,'goods_code':T,'jurisdiction':T,'regime_ref':T,
   'regime_version':T,'effective_from':D,'effective_to':D,'listed_or_controlled':B,
   'authorization_ref':T,'authorization_accepted':B,'assessed_on':D,'reviewer_id':T})
}


def validate(doc):
    errors,_=validate_schema(doc,OBJECT_TYPE,OBJECTS,COLLECTIONS)
    if errors:return errors,[]
    d=doc['data'];t=d['trade']
    if doc['workflow']['context']['activity']!='trade-finance':errors.append('native activity must be trade-finance')
    if t['trade_id']['value'] != doc['object_id']:errors.append('trade_id must match native object_id')
    for key in ('period_from','period_to'):
        if t[key]['value'] is not None and day(t[key]['value'])>day(doc['knowledge_cutoff']):
            errors.append('reviewed trade period exceeds knowledge cutoff')
    start,end=(day(t[k]['value']) for k in ('period_from','period_to'))
    if start and end and start>end:errors.append('trade period ends before start')
    allowed={'invoice','transport','packing','customs','end-use'}
    required=d['review']['required_document_kinds']['value']
    if required is not None and (not required or not set(required).issubset(allowed)):
        errors.append('required_document_kinds must specify supported documentary types')
    return errors,[]


def compute(doc):
    require_valid(doc,validate)
    issues=[];blockers=[];d=doc['data'];profile=review_profile(doc)
    trade=resolve(doc,d['trade'],OBJECTS['trade'],'trade',issues)
    review=resolve(doc,d['review'],OBJECTS['review'],'review',issues)
    blockers+=profile['gaps']
    jurisdictions=trade['jurisdictions']
    blockers+=jurisdiction_issues(profile,jurisdictions)
    if not trade['route'] or not jurisdictions or not set(trade['route']).issubset(jurisdictions):
        blockers.append('trade route is unknown or outside declared affected jurisdictions')
    if any(v is None for v in trade.values()):blockers.append('trade identity, parties, goods, purpose or period unresolved')
    timing=date_issues(doc,d['review']['reviewed_on'],review['reviewed_on'],'review.reviewed_on')
    blockers+=timing
    for key in ('documents_complete','payments_complete','restriction_review_complete','end_use_reviewed','ownership_reviewed'):
        if review[key] is not True:blockers.append('review.'+key+' is adverse or unknown')
    if review['legal_interpretation_ref'] is None:blockers.append('reviewed legal interpretation reference is unknown')
    documents=[];eligible=[];known_conflicts=[];document_gaps=[]
    for row in d['documents']:
        v=resolve(doc,row,COLLECTIONS['documents'][1],row['document_id'],issues)
        gaps=[];differences=[]
        for key in ('trade_id','shipment_id','economic_event_id','goods_code','quantity_unit','buyer_id','seller_id'):
            if v[key] is None or trade[key] is None:gaps.append(key+' unsupported/unknown')
            elif v[key] != trade[key]:differences.append(key+' differs from reviewed trade scope')
        if v['kind'] == 'invoice':
            if v['invoice_id'] is None or trade['invoice_id'] is None:gaps.append('invoice identity unsupported/unknown')
            elif v['invoice_id'] != trade['invoice_id']:differences.append('invoice_id differs from reviewed invoice')
        if v['kind'] == 'end-use':
            if v['end_user_id'] is None or trade['end_user_id'] is None:gaps.append('end-user identity unsupported/unknown')
            elif v['end_user_id'] != trade['end_user_id']:differences.append('end_user_id differs from reviewed end user')
            if v['intended_use'] is None or trade['intended_use'] is None:gaps.append('end-use purpose unsupported/unknown')
            elif v['intended_use'] != trade['intended_use']:differences.append('documented intended use differs from reviewed purpose')
        gaps+=date_issues(doc,row['issued_on'],v['issued_on'],row['document_id']+'.issued_on')
        if v['record_version'] is None or v['kind'] is None or v['authoritative'] is not True:
            gaps.append('document kind/version or supplied authoritative-record selection unresolved')
        if v['quantity'] is None:gaps.append('quantity unsupported/unknown')
        if v['kind']=='invoice' and (v['amount'] is None or v['currency'] is None):gaps.append('invoice amount/currency unsupported/unknown')
        if v['currency'] is not None and trade['currency'] is not None and v['currency'] != trade['currency']:
            differences.append('document currency differs from reviewed currency')
        if gaps:document_gaps.append(row['document_id'])
        if differences:known_conflicts.append({'document_id':row['document_id'],'differences':differences})
        usable=not gaps and not differences
        if usable:eligible.append((row['document_id'],v))
        documents.append({'document_id':row['document_id'],'supplied_evidence':v,'eligible_for_comparison':usable,
                          'known_conflicts':differences,'unknowns':gaps})
        issues.extend(row['document_id']+': '+x for x in gaps+differences)
    expected=review['expected_document_ids'];actual=[r['document_id'] for r in d['documents']]
    required=review['required_document_kinds']
    missing_kinds=None if required is None else sorted(set(required)-{v['kind'] for _,v in eligible})
    doc_population_ok=expected is not None and set(expected)==set(actual) and review['documents_complete'] is True
    if not doc_population_ok:blockers.append('document inventory does not reconcile to the explicitly complete expected set')
    if missing_kinds is None or missing_kinds:blockers.append('required documentary coverage is unknown/incomplete')
    if not any(v['kind']=='end-use' for _,v in eligible):blockers.append('scoped end-user/purpose documentary evidence is absent')
    invoices=[(rid,v) for rid,v in eligible if v['kind']=='invoice']
    invoice_amount=None;invoice_qty=None
    if invoices:
        amount_set={Fraction(v['amount']) for _,v in invoices}
        quantity_set={Fraction(v['quantity']) for _,v in invoices}
        if len(amount_set)==1:invoice_amount=exact_sum([invoices[0][1]['amount']])
        else:known_conflicts.append({'document_id':'invoice-records','differences':['authoritative invoice amounts conflict']})
        if len(quantity_set)==1:invoice_qty=exact_sum([invoices[0][1]['quantity']])
        else:known_conflicts.append({'document_id':'invoice-records','differences':['authoritative invoice quantities conflict']})
    quantity_comparisons=[]
    for rid,v in eligible:
        if v['kind'] in {'transport','packing','customs'}:
            match=None if invoice_qty is None else Fraction(v['quantity'])==Fraction(invoice_qty)
            if match is False:known_conflicts.append({'document_id':rid,'differences':['quantity differs from authoritative invoice']})
            quantity_comparisons.append({'document_id':rid,'invoice_quantity':invoice_qty,'document_quantity':v['quantity'],
                'unit':v['quantity_unit'],'quantities_match':match})
    if not quantity_comparisons:document_gaps.append('no comparable transport/packing/customs record')
    payments=[];payment_rows=[];payment_gaps=[]
    for row in d['payments']:
        v=resolve(doc,row,COLLECTIONS['payments'][1],row['payment_record_id'],issues)
        gaps=[];differences=[]
        for key in ('trade_id','shipment_id','invoice_id','currency'):
            if v[key] is None or trade[key] is None:gaps.append(key+' unsupported/unknown')
            elif v[key] != trade[key]:differences.append(key+' differs from reviewed trade')
        for key,party in [('payer_id','buyer_id'),('payee_id','seller_id')]:
            if v[key] is None or trade[party] is None:gaps.append(key+' unsupported/unknown')
            elif v[key] != trade[party]:differences.append('third-party '+key+' requires separate economic rationale review')
        gaps+=date_issues(doc,row['paid_on'],v['paid_on'],row['payment_record_id']+'.paid_on')
        if day(v['paid_on']) and day(trade['period_from']) and day(trade['period_to']) and not day(trade['period_from'])<=day(v['paid_on'])<=day(trade['period_to']):
            gaps.append('payment date outside reviewed trade period')
        if any(v[k] is None for k in ('economic_event_id','amount','accounting_basis')):gaps.append('payment identity/amount/basis unresolved')
        if v['accounting_basis'] is not None and v['accounting_basis']!='gross':gaps.append('invoice gross comparison cannot use net payments')
        if gaps or differences:payment_gaps.append(row['payment_record_id'])
        else:payment_rows.append(v)
        payments.append({'payment_record_id':row['payment_record_id'],'supplied_evidence':v,
                         'known_concerns':differences,'unknowns':gaps,'eligible_for_invoice_comparison':not gaps and not differences})
        issues.extend(row['payment_record_id']+': '+x for x in gaps+differences)
    unique,duplicates,identity_conflicts=deduplicate_events(payment_rows,
        ['trade_id','shipment_id','invoice_id','amount','currency','payer_id','payee_id','paid_on','accounting_basis'])
    event_ids={r['economic_event_id'] for r in unique}
    wanted=review['expected_payment_event_ids']
    payment_population_ok=wanted is not None and set(wanted)==event_ids and review['payments_complete'] is True and not payment_gaps and not identity_conflicts
    paid_total=exact_sum([r['amount'] for r in unique]) if payment_population_ok else None
    paid_matches=None if paid_total is None or invoice_amount is None else Fraction(paid_total)==Fraction(invoice_amount)
    if paid_matches is False:issues.append('reconciled gross payment total differs from authoritative invoice amount')
    if not payment_population_ok:blockers.append('payment population, precision, identity or amount basis does not reconcile')
    restrictions=[];restriction_gaps=[];known_adverse=[];reviewed_parties=set()
    parties={trade[k] for k in ('buyer_id','seller_id','end_user_id') if trade[k] is not None}
    for row in d['restrictions']:
        v=resolve(doc,row,COLLECTIONS['restrictions'][1],row['restriction_id'],issues)
        gaps=[]
        if any(v[k] is None for k in ('subject_id','goods_code','jurisdiction','regime_ref','regime_version','effective_from','effective_to','listed_or_controlled','assessed_on','reviewer_id')):
            gaps.append('restriction scope, regime, effective period or observed assessment unresolved')
        if v['subject_id'] not in parties or v['goods_code']!=trade['goods_code']:
            gaps.append('restriction observation does not establish the reviewed party/goods scope')
        if v['jurisdiction'] is not None:gaps+=jurisdiction_issues(profile,[v['jurisdiction']])
        if v['jurisdiction'] not in (jurisdictions or []):gaps.append('restriction jurisdiction outside reviewed affected scope')
        if not day(v['effective_from']) or not day(v['effective_to']) or not day(v['effective_from'])<=day(doc['as_of'])<=day(v['effective_to']):
            gaps.append('restriction effective period does not cover assessment')
        gaps+=date_issues(doc,row['assessed_on'],v['assessed_on'],row['restriction_id']+'.assessed_on')
        scoped=not gaps
        if scoped:reviewed_parties.add(v['subject_id'])
        if scoped and v['listed_or_controlled'] is True:known_adverse.append(row['restriction_id'])
        # A positive scoped observation survives another unknown control/profile criterion.
        authorized=(v['authorization_accepted'] if v['authorization_ref'] is not None else None)
        if v['listed_or_controlled'] is True and authorized is not True:
            gaps.append('scoped authorization evidence unresolved or adverse; human legal review required')
        if gaps:restriction_gaps.append(row['restriction_id'])
        restrictions.append({'restriction_id':row['restriction_id'],'supplied_evidence':v,
            'scoped_observation':scoped,'observed_listed_or_controlled':v['listed_or_controlled'],
            'authorization_evidence_consistent':authorized,'legal_disposition':'not-issued','issues':gaps})
        issues.extend(row['restriction_id']+': '+x for x in gaps)
    if not restrictions or restriction_gaps:blockers.append('restriction/authorization evidence is absent or incomplete')
    if not parties or not parties.issubset(reviewed_parties):blockers.append('reviewed buyer/seller/end-user restriction population is incomplete')
    completed=day(review['reviewed_on'])
    if completed:
        for group,date_key in [('documents','issued_on'),('payments','paid_on'),('restrictions','assessed_on')]:
            for raw in d[group]:
                event=resolve(doc,raw,{date_key:COLLECTIONS[group][1][date_key]},'review chronology',[])[date_key]
                # Completed review is not evidence of later events or workpapers.
                if day(event) and day(event)>completed:
                    blockers.append('completed review predates relied-on '+group+' evidence')
                refs={ref for claim in raw.values() if isinstance(claim,dict) for ref in claim['source_refs']}
                if any(day(s['received_at'])>completed for s in doc['sources'] if s['source_ref'] in refs):
                    blockers.append('completed review predates receipt of relied-on '+group+' workpapers')
    if known_conflicts:blockers.append('known trade documentary conflicts require review')
    if document_gaps:blockers.append('material documentary comparisons remain unobserved')
    if paid_matches is None:blockers.append('gross invoice/payment comparison unobserved')
    elif paid_matches is False:blockers.append('known invoice/payment difference requires review')
    blockers=list(dict.fromkeys(blockers));issues.extend(blockers)
    known_failure=bool(known_conflicts or known_adverse or paid_matches is False)
    comparison=None if not profile['eligible'] else (False if known_failure else None if blockers else True)
    return result(doc,SKILL,METHOD,{'specialist_profile_review':profile,'trade_scope':trade,'review_evidence':review,
        'documents':documents,'document_population_reconciled':doc_population_ok,'missing_required_document_kinds':missing_kinds,
        'known_document_conflicts':known_conflicts,'quantity_comparisons':quantity_comparisons,
        'authoritative_invoice_amount':invoice_amount,'authoritative_invoice_quantity':invoice_qty,
        'payments':payments,'duplicate_payment_event_ids':duplicates,'conflicting_payment_event_ids':identity_conflicts,
        'distinct_payment_event_count':len(unique),'payment_population_reconciled':payment_population_ok,
        'reconciled_gross_payment_total':paid_total,'currency':trade['currency'],'gross_payment_matches_invoice':paid_matches,
        'restriction_observations':restrictions,'scoped_adverse_restriction_ids':known_adverse,
        'supplied_profile_review_consistent':comparison,'material_blockers':blockers,
        'trade_execution':'not-performed','restriction_decision':'not-issued','crime_determination':'not-issued'},issues,
        ['Documentary equality is an exact scoped consistency check, not proof of fair market pricing, real goods or lawful trade.',
         'Repeated source records for one economic event count once. Conflicting identity, mixed units/currency or net/gross basis withholds totals.',
         'Goods classification, dual-use applicability, authorizations and current sanctions need designated legal/export-control review.'],
        ['sanctions-exposure-reviewer','financial-crime-case-investigator','beneficial-ownership-analyzer'])
