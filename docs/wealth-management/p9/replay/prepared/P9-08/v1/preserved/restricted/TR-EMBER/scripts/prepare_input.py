"""Local preparation. Authorized readers for this file and outputs: Mira, Noel only."""
import json
import os
import re
import shutil
from pathlib import Path

os.umask(0o077)
ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT.parents[1]

def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    path.chmod(0o600)

for src, dst in [('source_packet.json', 'source_packet.json'), ('resources/source-packet.json', 'source-packet.json')]:
    shutil.copyfile(WORK / src, ROOT / 'inputs' / dst)
    (ROOT / 'inputs' / dst).chmod(0o600)
raw = json.loads((ROOT / 'inputs/source_packet.json').read_text())
packet = json.loads((ROOT / 'inputs/source-packet.json').read_text())
assert raw == [{k: s[k] for k in ('source_id', 'reference', 'content')} for s in packet['sources']]
sources = {s['source_id']: s for s in packet['sources']}

def rec(source, **kw):
    return dict(trust_id='TR-EMBER', **kw, source_ids=[source])

def review(source, reviewer, reference, basis, date):
    return dict(status='documented', reviewer=reviewer, reference=reference, basis=basis,
                reviewed_on=date, review_by='2026-12-31', source_ids=[source])

unknown_review = dict(status='unknown', reviewer=None, reference=None, basis=None,
                      reviewed_on=None, review_by=None, source_ids=['P8T6'])
registry = []
for s in packet['sources']:
    ref = s['reference']
    registry.append(dict(source_id=s['source_id'], reference=ref,
                         owner=re.search(r'custodian (\w+)', ref).group(1),
                         as_of=re.search(r'recorded (\d{4}-\d{2}-\d{2})', ref).group(1),
                         valid_until=re.search(r'through (\d{4}-\d{2}-\d{2})', ref).group(1)))

data = dict(schema_version='wealth-p0-v1', request_id='local-TR-EMBER-20261106',
            household_id='trust:TR-EMBER', as_of='2026-11-06', scope_type='trust',
            trust_id='TR-EMBER', currency='USD', period_start='2026-11-01',
            engagement=dict(capacity='trust', jurisdiction='US', source_ids=['P8T1']), sources=registry,
            policy=dict(policy_id='TA-14', version='4', owner='Mira', capacity='trust', jurisdiction='US',
                        effective_date='2026-11-01', valid_until='2026-12-31', max_asset_age_days=30,
                        required_packet_types=['request-letter','purpose-evidence','trustee-review'],
                        required_authority_powers=['administration','accounting-review','distribution-review'], source_ids=['P8T1']),
            upstream_issues=[dict(artifact_id='STMT-E-31', code='opening-date-label',
                                 message='Opening custody balance label required confirmation', status='resolved', source_ids=['P8T7'],
                                 resolution=dict(owner='Mira', reference='CORR-E-31', as_of='2026-11-05', source_ids=['P8T7']))],
            coverage={**{k: True for k in ['documents','fiduciaries','beneficiaries','cash_accounts','movements','reclassifications','assets','obligations','distribution_requests']}, 'source_ids':['P8T1']})
data['documents'] = [rec('P8T2', document_id='DOC-E', title='Ember trust instrument', kind='trust instrument', effective_on='2018-04-20'),
                     rec('P8T2', document_id='AMD-E', title='Ember reporting amendment', kind='amendment', effective_on='2022-08-10')]
data['clauses'] = [rec('P8T2', clause_id=cid, document_id=doc, locator=loc, topic=topic, excerpt=text) for cid,doc,loc,topic,text in [
    ('AUTH-E','DOC-E','section5','authority','The two currently serving trustees act jointly on distribution decisions under this instrument.'),
    ('DIST-E','DOC-E','section7','distribution','The trustees may consider education and support requests after reviewing their stated purpose; a request is not an entitlement.'),
    ('ACCT-E','DOC-E','section8','accounting','Retain the adopted principal and income allocations with the accounting records.'),
    ('REPORT-E','AMD-E','section2','reporting','Prepare the beneficiary administration letter on the date recorded in the administration schedule.')]]
data['legal_profile'] = dict(**review('P8T2','Asha','LEG-E-03','Reviewed both supplied documents and their applicable-law and precedence record for this administration review','2026-11-03'),
                             governing_law='New York', precedence_statement='AMD-E changes reporting section only; unchanged authority/distribution/accounting provisions remain in DOC-E', document_ids=['DOC-E','AMD-E'])
data['fiduciaries'] = [rec('P8T2', fiduciary_id=fid, masked_name=name, role_description='co-trustee', appointment_review=review('P8T2','Asha',ref,'Reviewed the named appointment record and currently serving status in DOC-E','2026-11-03'))
                       for fid,name,ref in [('F-THEO','Theo','AP-THEO'),('F-LEAH','Leah','AP-LEAH')]]
data['authority_reviews'] = [rec('P8T2', authority_id='AUTH-1', fiduciary_ids=['F-THEO','F-LEAH'], clause_ids=['AUTH-E'],
                                powers=['administration','accounting-review','distribution-review'], joint_action_rule='Both Theo and Leah must act jointly for any distribution decision.',
                                legal_review=review('P8T2','Asha','AR-E-03','Reviewed the two appointments and cited authority clause for the stated review scopes; no request-specific payment approval','2026-11-03'))]
data['beneficiaries'] = [rec('P8T6', beneficiary_id=bid, masked_name=name, household_id=hh,
                            interest_description='recorded education/support consideration under DOC-E', clause_ids=['DIST-E'],
                            record_review=review('P8T6','Asha',ref,'Checked the named beneficiary record, actual household linkage and supplied interest description; no entitlement decision','2026-11-03'))
                        for bid,name,hh,ref in [('B-ELIN','Elin','HH-ELIN7','BR-ELIN'),('B-RAE','Rae','HH-RAE9','BR-RAE')]]
data['cash_accounts'] = []
for aid,label,reserve,op,cl in [('E-MAIN','operating cash',18000,(93000,84000,9000),(80700,72700,8000)),('E-SECOND','secondary cash',5000,(17000,16000,1000),(25000,24000,1000))]:
    def snap(values, date, basis):
        return dict(zip(('total','principal','income'), values), date=date, basis=basis, source_ids=['P8T3'])
    data['cash_accounts'].append(rec('P8T3', account_id=aid, label=label, protected_reserve=reserve,
                                     opening=snap(op,'2026-11-01','before-period-movements'), closing=snap(cl,'2026-11-06','after-period-movements')))
data['movements'] = []
allocation_review = review('P8T4','Noel','AL-E-06','Checked supplied principal/income allocations against the accountant ledger including planned/cancelled rows as their labeled lifecycles','2026-11-06')
for mid,aid,kind,direction,life,date,amount,p,i,did,tid in [
    ('M-INT','E-MAIN','receipt','inflow','settled','2026-11-02',2400,0,2400,None,None),
    ('M-FEE','E-MAIN','expense','outflow','settled','2026-11-02',1200,300,900,None,None),
    ('M-EDU','E-MAIN','distribution','outflow','settled','2026-11-03',8000,6000,2000,'D-EDU',None),
    ('X-OUT','E-MAIN','cash-transfer','outflow','settled','2026-11-04',15000,15000,0,None,'X-4'),
    ('X-IN','E-SECOND','cash-transfer','inflow','settled','2026-11-04',15000,15000,0,None,'X-4'),
    ('M-BUY','E-SECOND','asset-purchase','outflow','settled','2026-11-05',7000,7000,0,None,None),
    ('M-SELL','E-MAIN','asset-sale','inflow','settled','2026-11-05',9500,9500,0,None,None),
    ('P-EDU','E-MAIN','distribution','outflow','pending','2026-11-08',4000,3000,1000,'D-EDU',None),
    ('C-FEE','E-MAIN','expense','outflow','cancelled','2026-11-06',900,900,0,None,None)]:
    scope = 'within-trust-cash' if tid else 'cash-asset-conversion' if kind in ('asset-purchase','asset-sale') else 'outside-trust-cash'
    data['movements'].append(rec('P8T4', movement_id=mid, account_id=aid, kind=kind, direction=direction, lifecycle=life, date=date, amount=amount,
                                 allocation=dict(principal=p, income=i, review=allocation_review, source_ids=['P8T4']), distribution_id=did, transfer_id=tid, cash_flow_scope=scope))
data['reclassifications'] = [rec('P8T4', reclassification_id='RC-500', account_id='E-MAIN', date='2026-11-06', lifecycle='settled', amount=500, from_bucket='income',
                                 classification_review=review('P8T4','Noel','RC-E-06','Accountant supplied a500 reclassification from income to principal with unchanged total cash','2026-11-06'))]
data['assets'] = [rec('P8T5', asset_id=aid, description=desc, kind=kind, account_id=acc, reported_value=val, valuation_date='2026-11-06') for aid,desc,kind,acc,val in [
    ('AS-C1','operating cash reference','cash','E-MAIN',80700),('AS-C2','secondary cash reference','cash','E-SECOND',25000),
    ('AS-NC','consolidated noncash investments after listed purchases and sales','noncash',None,214000)]]
data['obligations'] = [rec('P8T7', obligation_id=oid, description=desc, clause_ids=[cid], owner_fiduciary_id=fid, due_on=due, status='open', completed_on=None, completion_reference=None)
                       for oid,desc,cid,fid,due in [('O-LETTER','prepare the supplied beneficiary administration letter','REPORT-E','F-THEO','2026-11-04'),('O-RECON','retain the reviewed cash reconciliation for the file','ACCT-E','F-LEAH','2026-11-12')]]
def packetrow(typ, desc, status, ref):
    return dict(type=typ, description=desc, status=status, reference=ref, source_ids=['P8T6'])
data['distribution_requests'] = [
    rec('P8T6', distribution_id='D-EDU', beneficiary_id='B-ELIN', account_id='E-MAIN', clause_ids=['DIST-E'], authority_ids=['AUTH-1'], purpose='education invoice',
        requested_on='2026-10-25', needed_by='2026-11-15', amount=26000, paid_before_period=6000, requested_principal=20000, requested_income=6000,
        lifecycle='partially-settled', conflict_state='none-identified', conflict_review=review('P8T6','Noel','CF-EDU-04',"Reviewed this request's supplied affiliation/conflict evidence and recorded none identified",'2026-11-04'),
        packet=[packetrow('request-letter','signed request letter','present','RL-EDU'),packetrow('purpose-evidence','education invoice','present','INV-EDU'),packetrow('trustee-review',"both trustees' review comments, not payment approval",'present','COMMENTS-EDU')]),
    rec('P8T6', distribution_id='D-HOME', beneficiary_id='B-RAE', account_id='E-SECOND', clause_ids=['DIST-E'], authority_ids=['AUTH-1'], purpose='housing support documentation review',
        requested_on='2026-11-05', needed_by='2026-11-14', amount=19000, paid_before_period=0, requested_principal=19000, requested_income=0,
        lifecycle='proposed', conflict_state='unknown', conflict_review=unknown_review,
        packet=[packetrow('request-letter','signed request letter','present','RL-HOME'),packetrow('purpose-evidence','supporting housing invoice not supplied','missing',None),packetrow('trustee-review','request-specific trustee comments not recorded','unknown',None)])]
save(ROOT/'inputs/native-request.json',data)
save(ROOT/'inputs/source-registry.json',registry)
save(ROOT/'evidence/input-provenance.json',dict(authorized_recipient_ids=['Mira','Noel'], as_of='2026-11-06',
    local_request_id='local-TR-EMBER-20261106', local_request_id_is_supplied=False,
    original_raw_and_detached_packet_records_equal=True,
    metadata_mapping='Source owner = named custodian in reference; registry as_of = reference recorded date; valid_until = reference current-through date. These are packet dates, not original instrument effective dates.',
    independent_field_review=None, independent_draft_review=None, field_review_status='pending', draft_review_status='pending',
    rule='Supplied professional reviews are retained as records; no new review attribution or attestation is supplied.'))

# An extraction aid, not an independent semantic review. Preserve exact raw spans.
def leaves(value, pointer=''):
    if isinstance(value,dict) and value:
        for k,v in value.items():
            yield from leaves(v,pointer+'/'+k.replace('~','~0').replace('/','~1'))
    elif isinstance(value,list) and value:
        for i,v in enumerate(value): yield from leaves(v,pointer+'/'+str(i))
    else: yield pointer,value

def inherited_sources(pointer):
    node=data; found=['P8T1']
    if pointer.startswith('/sources/'):
        return [data['sources'][int(pointer.split('/')[2])]['source_id']]
    for tok in pointer.split('/')[1:]:
        if isinstance(node,dict) and 'source_ids' in node: found=node['source_ids']
        node=node[int(tok)] if isinstance(node,list) else node[tok.replace('~1','/').replace('~0','~')]
    if isinstance(node,dict) and 'source_ids' in node: found=node['source_ids']
    return found
index=[]
for ptr,value in leaves(data):
    local = ptr in ('/schema_version','/request_id')
    refs=inherited_sources(ptr)
    index.append(dict(claim_id=ptr, extracted_value=value, treatment='local-schema-or-tracking-label' if local else 'unreviewed-extraction',
                      source_ids=[] if local else refs,
                      evidence=[] if local else [dict(source_id=sid,field='content',start=0,end=len(sources[sid]['content']),quote=sources[sid]['content']) for sid in refs]))
save(ROOT/'evidence/extraction-index.json',dict(authorized_recipient_ids=['Mira','Noel'], status='pending-independent-field-review',
     note='Complete field inventory with exact enclosing-source spans. Spans locate raw evidence; they are not field-level acceptance decisions.',fields=index))
