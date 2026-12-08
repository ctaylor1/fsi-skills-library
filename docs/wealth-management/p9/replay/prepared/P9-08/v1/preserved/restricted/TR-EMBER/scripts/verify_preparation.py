"""Preparation checks only. Exact readers: Mira and Noel."""
import csv
import hashlib
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

os.umask(0o077)
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parents[1]
sys.path.insert(0,str(WORK/'skills/trust-administration-reviewer/scripts'))
import domain
import evidence_gate
import audience_gate
import quality_gate
def load(path): return json.loads((ROOT/path).read_text())
checks={}
for original,copy in [('source_packet.json','inputs/source_packet.json'),('resources/source-packet.json','inputs/source-packet.json')]:
    assert (WORK/original).read_bytes()==(ROOT/copy).read_bytes()
checks['original_source_copies_byte_identical']=True
packet=load('inputs/source-packet.json');data=load('inputs/native-request.json');native=load('evidence/native-output.json')
assert domain.validate(data)==[] and domain.validate_output(native)==[]
assert native['status']=='needs-data'
assert load('evidence/native-input-validation.json')=={'errors':[]}
assert load('evidence/native-output-validation.json')=={'errors':[]}
checks['native_input_and_full_output_reconstruction']=True
assert native['input_hash']=='eb2f8ff4ffbea8e0ceab2dd18976ebd3d663e3b349f4fbbfd07ced0bce88e798'
assert data['household_id']=='trust:TR-EMBER'
assert {b['beneficiary_id']:b['household_id'] for b in data['beneficiaries']}=={'B-ELIN':'HH-ELIN7','B-RAE':'HH-RAE9'}
assert all(row['trust_id']=='TR-EMBER' for key in domain.REGISTERS for row in data[key])
assert all(v is None for k,v in data['distribution_requests'][1]['conflict_review'].items() if k not in ('status','source_ids'))
checks['one_trust_actual_households_and_unknown_review_fields_preserved']=True
calc=load('evidence/decimal-calculations.json')
assert calc['summary']=={'settled_cash':'105700.00','settled_principal':'96700.00','settled_income':'9000.00','noncash':'214000.00','gross_assets':'319700.00','all_remaining_requests':'31000.00','reserves':'23000.00','illustrative_residual':'51700.00'}
assert all(Decimal(r['difference'])==0 for r in calc['bridges'])
for name,key in [('cash-components','bridges'),('settled-movements','settled_detail'),('excluded-movements','excluded'),('request-amounts','requests'),('account-scenarios','scenarios'),('asset-tie-out','assets')]:
    with (ROOT/'evidence'/f'{name}.csv').open(newline='') as f: actual=list(csv.DictReader(f))
    expected=[{k:'' if v is None else str(v) for k,v in row.items()} for row in calc[key]]
    assert actual==expected
checks['decimal_amounts_zero_differences_and_csvs_match']=True
candidate=load('evidence/candidate.json'); inventory=load('evidence/field-inventory.json')
assert inventory==evidence_gate.make_inventory(candidate,packet,'local-work-01')
for relative,obj in candidate['artifacts'].items():
    if list(obj)==['text']: assert (ROOT/relative).read_text()==obj['text']
    elif relative=='inputs/source-registry.json': assert load(relative)==obj['sources']
    else: assert load(relative)==obj
checks['cross_file_candidate_and_complete_field_inventory_match_actual_files']=True
index=load('evidence/extraction-index.json')
src={s['source_id']:s for s in packet['sources']}
assert {r['claim_id'] for r in index['fields']}==set(evidence_gate._leaves(data))
for row in index['fields']:
    assert evidence_gate.value_at(data,row['claim_id'])==row['extracted_value']
    for ev in row['evidence']: assert src[ev['source_id']][ev['field']][ev['start']:ev['end']]==ev['quote']
checks['extraction_inventory_values_and_exact_raw_spans_match']=True
assert load('evidence/field-review-diagnostic.json')==evidence_gate.check(candidate,packet,inventory,None)
for row in load('evidence/draft-byte-bindings.json')['reports']:
    assert hashlib.sha256((ROOT/row['report_path']).read_bytes()).hexdigest()==row['actual_report_sha256']
    folder=str(Path(row['report_path']).parent)
    request=load(folder+'/audience-request.json');plan=load(folder+'/content-plan.json')
    errors=audience_gate.validate_rendered(request,packet,plan,(ROOT/row['literal_preview_path']).read_bytes(),load(folder+'/audience-diagnostic.json'))
    assert errors==[]
    receipt=quality_gate.assemble(candidate,packet,inventory,None,request,plan,None)
    assert receipt==load(folder+'/quality-diagnostic.json') and receipt['status']=='blocked' and receipt['recipient_draft'] is None
checks['actual_report_byte_bindings_and_literal_projection_reconstruct']=True
checks['combined_quality_remains_blocked_for_absent_separate_review']=True
output=dict(authorized_recipient_ids=['Mira','Noel'],as_of='2026-11-06',checks=checks,
    scope='Local preparation verification only; no independent semantic review, source authentication, professional acceptance, payment approval or completed handoff.',
    independent_reviewer=None,independent_review_date=None,action_taken=False,delivery_status='not-delivered')
(ROOT/'evidence/preparation-verification.json').write_text(json.dumps(output,indent=2)+'\n')
