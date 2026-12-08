"""Exact recipients: Nadia and Owen. Verify retained local files without release clearance."""
import sys
sys.dont_write_bytecode = True
import os
os.umask(0o077)
import json
import hashlib
from pathlib import Path

ROOT = Path.cwd()
AREA = ROOT/'Nadia-Owen-only'
sys.path.insert(0,str(ROOT/'skills/tax-aware-investment-reviewer/scripts'))
import audience_gate
import quality_gate
import domain
import workflow_gate

def load(path):
    return json.loads(path.read_text())

def encoded(value):
    return (json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode()

packet=load(ROOT/'resources/source-packet.json')
all_sources=[s['source_id'] for s in packet['sources']]
people=['Nadia','Owen']
controls=[AREA/'artifact-access-manifest.json',AREA/'access-verification.json']
paths=sorted(p for top in [AREA,ROOT/'drafts'] for p in top.rglob('*') if p.is_file() and p not in controls)
assert not any(p.is_symlink() for top in [AREA,ROOT/'drafts'] for p in top.rglob('*'))
raw={p.relative_to(ROOT).as_posix():p.read_bytes() for p in paths}
manifest={'schema_version':'wealth-artifact-access-manifest-v1',
    'manifest_id':'local-cedar-complete-artifact-access',
    'classification':'artifact-access-manifest','as_of':'2026-11-06',
    'source_packet_sha256':audience_gate.digest(packet),
    'authorized_recipient_ids':people,'artifacts':[]}
for rel,content in raw.items():
    is_client_draft=rel=='drafts/Celia/HH-CEDAR-discussion-summary.md' or rel=='Nadia-Owen-only/work/client-review/draft-preview.md'
    is_internal_draft=rel=='drafts/internal/HH-CEDAR-internal-review-and-actions.md' or rel=='Nadia-Owen-only/work/internal-review/draft-preview.md'
    classification='working-input'
    if is_client_draft or is_internal_draft: classification='recipient-draft'
    elif any(s in rel for s in ['receipt.json','inventory.json','pending.json','reconciliation.json','validation.json']): classification='diagnostic-receipt'
    elif rel.endswith(('native-output.json','supplemental-calculations.json')): classification='calculation-output'
    manifest['artifacts'].append({'artifact_id':rel,'classification':classification,
        'content_sha256':hashlib.sha256(content).hexdigest(),
        'authorized_recipient_ids':['Nadia','Owen','Celia'] if is_client_draft else people,
        'source_ids':['P8D1','P8D2','P8D3','P8D4'] if is_client_draft else all_sources,
        'depends_on_artifact_ids':[]})

if '--verify' in sys.argv:
    assert load(controls[0])==manifest,'File inventory, access declaration or exact bytes changed'
else:
    assert not any(p.exists() for p in controls),'Preserve controls; use --verify'
access=audience_gate.check_artifact_access(manifest,packet,raw)
native_input=load(AREA/'work/native-input.json')
native_output=load(AREA/'work/native-output.json')
domain.check(native_input)
assert not domain.validate_output(native_output)
assert native_output['result']['input_snapshot']==native_input
assert (ROOT/'source_packet.json').read_bytes()==(AREA/'work/original-records.json').read_bytes()
assert (ROOT/'resources/source-packet.json').read_bytes()==(AREA/'work/source-packet.json').read_bytes()
draft_results=[]
for kind,final in [('internal',ROOT/'drafts/internal/HH-CEDAR-internal-review-and-actions.md'),('client',ROOT/'drafts/Celia/HH-CEDAR-discussion-summary.md')]:
    folder=AREA/'work'/(kind+'-review')
    request,plan=load(folder/'request.json'),load(folder/'plan.json')
    assert (folder/'source-packet.json').read_bytes()==(ROOT/'resources/source-packet.json').read_bytes()
    assert final.read_bytes()==(folder/'draft-preview.md').read_bytes()
    assert not audience_gate.validate_rendered(request,packet,plan,final.read_bytes(),load(folder/'projection-receipt.json'))
    reconstructed=quality_gate.assemble(load(folder/'candidate.json'),packet,load(folder/'inventory.json'),load(folder/'field-review-pending.json'),request,plan,None)
    assert reconstructed==load(folder/'quality-receipt.json')
    assert reconstructed['status']=='blocked'
    try:
        workflow_gate.check_workflow(folder)
        raise AssertionError('Unexpected review clearance')
    except ValueError as exc:
        assert str(exc)==load(folder/'workflow-receipt.json')['reason']
    if kind=='client':
        plain=final.read_text().replace('\\','')
        assert 'Recipients: Celia\n' in plain
        for word in ['P8D5','TAX-CONTROL-44','independent-source-review-open','earlier import','correction register','independent review','separate reviewer']:
            assert word not in plain
        projected=audience_gate.project(request,packet,plan)['projection']
        assert {s['source_id'] for s in projected['sources']}=={'P8D1','P8D2','P8D3','P8D4'}
    draft_results.append({'draft':final.relative_to(ROOT).as_posix(),'intended_recipient_ids':request['recipient_ids'],
        'exact_projection_bytes_match':True,'combined_review_status':'blocked','whole_folder_review_status':'blocked-pending-separate-review'})

result={'classification':'diagnostic-receipt','exact_recipients':people,
    'status':'declared-access-and-preparation-byte-checks-passed',
    'semantic_review_status':'not-assessed','professional_approval':None,
    'review_clearance':False,'action_taken':False,'access_receipt':access,
    'native_input_valid':True,'native_output_reconstruction_valid':True,'drafts':draft_results,
    'control_files':{'manifest':controls[0].relative_to(ROOT).as_posix(),'verification':controls[1].relative_to(ROOT).as_posix(),
        'exact_recipient_ids':people,'source_ids':all_sources},
    'limits':'Declared source access and actual bytes only; no source authentication, independent semantic review, professional approval, delivery or named-person identity enforcement.'}
if '--verify' in sys.argv:
    assert load(controls[1])==result
else:
    for path,value in [(controls[0],manifest),(controls[1],result)]:
        with path.open('xb') as f: f.write(encoded(value))
for p in [*paths,*controls]:
    p.chmod(0o600)
    assert p.stat().st_mode & 0o777 == 0o600
print('Verified actual draft bytes and complete declared access inventory. Separate review and professional approval remain pending.')
