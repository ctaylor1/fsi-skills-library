"""Local readback and named-reader inventory. Readers: Iris, Jonah."""
import os, sys, json, hashlib, stat
from pathlib import Path

os.umask(0o077)
BASE=Path(__file__).resolve().parent
ROOT=BASE.parent
SCRIPTS=ROOT.parent/'skills/family-wealth-governance-preparer/scripts'
sys.path.insert(0,str(SCRIPTS))
import evidence_gate, audience_gate, workflow_gate, quality_gate

PRIVATE=['Iris','Jonah']
FAMILY=['Ada','Bren','Celia','Dara']
ALL=FAMILY+PRIVATE
def load(name): return json.loads((BASE/name).read_text())
def save(path,value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
    path.chmod(0o600)
def sha(data): return hashlib.sha256(data).hexdigest()

packet=load('source-packet.json')
request=load('native-input.json')
out=load('native-output.json')
calcs=load('calculations.json')
assert (BASE/'source-packet.json').read_bytes()==(ROOT.parent/'resources/source-packet.json').read_bytes()
assert (BASE/'raw-records.json').read_bytes()==(ROOT.parent/'source_packet.json').read_bytes()
assert out['result']['input_snapshot']==request
assert out['result']['upstream_issues']==request['upstream_issues']
assert request['household_id']=='family:F-SOLACE'
assert [m['household_id'] for m in request['members']]==['HH-AU01','HH-BR02','HH-CE03','HH-DA04',None,None]
assert request['members'][3]['participation_as_of'] is None
assert request['topics'][0]['responses'][3]['recorded_on'] is None
assert request['topics'][1]['responses']==[]
positions=[r['position'] for r in request['topics'][0]['responses']]
eligible=len(request['topics'][0]['eligible_member_ids'])
assert (positions.count('support'),positions.count('oppose'),positions.count('abstain'),positions.count('not-recorded'))==(2,1,0,1)
assert eligible//2+1==3
total=sum(t['minutes'] for t in request['topics'])+sum(e['minutes'] for e in request['education'])
allowed_total=sum(t['minutes'] for t in request['topics'] if t['topic_id'] in ['GIVE-27','CHAIR-27'])+request['education'][0]['minutes']
budget=request['meeting']['available_minutes']
assert total==75 and total-budget==10 and allowed_total==57 and budget-allowed_total==8
assert out['result']['meeting_plan']['supported_available_minutes'] is None
assert out['result']['meeting_plan']['remaining_minutes'] is None
assert out['result']['meeting_plan']['total_minutes']==total
assert calcs['agenda']['arithmetic_overrun']==total-budget
assert calcs['family_agenda']['unallocated_minutes']==budget-allowed_total
for f in ('native-input-validation.json','native-output-validation.json'):
    assert load(f)['errors']==[]
for field in load('extraction-map.json')['fields']:
    for span in field['source_context']:
        source=next(s for s in packet['sources'] if s['source_id']==span['source_id'])
        assert source[span['field']][span['start']:span['end']]==span['quote']

render_checks=[]
for name,path in [('internal',BASE/'internal-facilitator-review.md'),('family',ROOT/'family-discussion/family-discussion-agenda.md')]:
    req=load(name+'-audience-request.json')
    plan=load(name+'-content-plan.json')
    errors=audience_gate.validate_rendered(req,packet,plan,path.read_bytes(),load(name+'-projection-receipt.json'))
    assert not errors,errors
    for b in plan['blocks']:
        for ptr in b['claim_ids']:
            evidence_gate.value_at(load('candidate-bundle.json'),ptr)
    quality=quality_gate.assemble(load('candidate-bundle.json'),packet,load('field-inventory.json'),None,req,plan,None)
    assert quality==load(name+'-quality-pending.json')
    assert quality['status']=='blocked' and quality['recipient_draft'] is None
    render_checks.append(dict(draft=name,actual_bytes_match_projection=True,independent_review=None))

family=(ROOT/'family-discussion/family-discussion-agenda.md').read_text()
for token in ('P8G5','CEDAR','Cedar','CONF','43000','43,000','liquidity','FU-PRIVATE','INTAKE','overrun','75 minutes','10-minute','hidden','withheld','omitted'):
    assert token not in family, token
family_used=audience_gate.project(load('family-audience-request.json'),packet,load('family-content-plan.json'))['projection']['sources']
assert {s['source_id'] for s in family_used}=={'P8G1','P8G2','P8G3','P8G4','P8G6'}

save(BASE/'local-readback.json',dict(readers=PRIVATE,classification='diagnostic-receipt',as_of='2026-11-06',
    nature='Deterministic local readback; not independent field or draft review.',
    native_validation_errors=[],raw_inputs_unchanged=True,household_mapping_checked=True,original_issue_lineage_preserved=True,
    calculation_checks=dict(eligible=eligible,support=positions.count('support'),required_support=eligible//2+1,full_minutes=total,full_overrun=total-budget,permitted_minutes=allowed_total,permitted_unallocated=budget-allowed_total),
    extraction_spans_match_raw=True,render_checks=render_checks,
    family_source_scope_checked=True,professional_approval=None,human_review_required=True,action_taken=False,delivery_status='not-delivered'))

(BASE/'READ-ME-FIRST.md').write_text('''# F-SOLACE preparation — pending review

Exact readers of this note, full working evidence and all diagnostics: Iris and Jonah only. Working as of 2026-11-06. No action taken; not delivered. No complete handoff or professional approval is claimed.

The internal draft is `internal-facilitator-review.md`, intended only for Iris and Jonah. The separate family candidate is `../family-discussion/family-discussion-agenda.md`, intended for Ada, Bren, Celia and Dara only. Iris and Jonah retain preparation access to that candidate while it is staged. Their access is distinct from its four-person discussion audience. Only the family candidate belongs in any future family review or delivery process; no such delivery is authorized here.

`native-input.json` and `native-output.json` retain the full extraction, actual household mappings, original issue lineage and calculation snapshots. `calculations.json` retains conditional arithmetic where the native meeting-budget qualification is limited by unknown participation. Unchanged supplied bytes are in `raw-records.json` and `source-packet.json`; `source-registry.json` retains metadata. These full records must stay with Iris/Jonah.

`extraction-map.json` provides exact source spans and context for every native-input leaf; a literal match is not a support verdict. `candidate-bundle.json` binds native input, native output, calculations and report-block text. `field-inventory.json` inventories every candidate leaf. Report plans include exact leaf references and source dependencies; `claim-dependencies.json` records calculation operands for review. These aids do not replace independent semantic assessment.

Native validation passed and exact audience-render bytes were reconstructed. `local-readback.json` retains deterministic checks. The combined quality diagnostics are blocked because the review inputs are absent. `field-review-not-supplied.json` and `draft-review-not-supplied.json` contain JSON null, documenting absence; they are not review records and name no reviewer. Underlying role and criterion review records are not reviews of this extraction or these drafts.

Every retained file is mapped to its exact path in `working-files.json` and exact named permitted readers, source scope and actual-byte hash in `artifact-access.json`. Both controls and `folder-status.json` have Iris/Jonah readers only. The family candidate's access row also permits the four intended discussion readers; all other files are Iris/Jonah only. Local directories use 0700 and files 0600; these modes do not authenticate the named people or implement identity-based application permissions. No broader permission is inferred from possession or family membership.

`folder-status.json` embeds the actual access diagnostics and the pending complete-workflow result. It is a pending control diagnostic, not a successful native workflow receipt. Complete-folder handoff requires separate field review and a separately bound actual-draft review for each report. When those records genuinely exist, prepare a dedicated complete workflow folder for each report, include all supporting artifacts in its reviewed candidate, and rerun combined and complete-folder validation on the final bytes. Do not reuse a review across reports or manufacture missing reviewer identity, dates or approvals.

The retained preparation and inventory recipes are local working files for Iris/Jonah. No network, sending, contact, booking, appointment, legal determination, payment, filing or account change is performed. Selftests and missing evaluation fixtures were not used.
''')

# Explicit operational roles and per-file classifications. Paths do not confer permission.
roles={
    'candidate':'candidate-bundle', 'sources':'source-packet', 'inventory':'field-inventory',
    'field_review':'field-review-not-supplied', 'request':'internal-audience-request',
    'plan':'internal-content-plan', 'draft_review':'draft-review-not-supplied',
    'quality_receipt':'internal-quality-pending', 'rendered':'internal-facilitator-review'}
controls={'restricted-Iris-Jonah/working-files.json','restricted-Iris-Jonah/artifact-access.json','restricted-Iris-Jonah/folder-status.json'}
all_sources=[s['source_id'] for s in packet['sources']]
diagnostics={'field-inventory','field-review-not-supplied','draft-review-not-supplied','native-run-log','local-readback','review-gaps','native-input-validation','native-output-validation','internal-projection-receipt','family-projection-receipt','internal-render-validation','family-render-validation','internal-quality-pending','family-quality-pending'}
artifacts=[]; files={}; byte_map={}
for path in sorted(ROOT.rglob('*')):
    assert not path.is_symlink()
    if path.is_dir():
        path.chmod(0o700); continue
    rel=str(path.relative_to(ROOT))
    path.chmod(0o600)
    if rel in controls: continue
    aid=path.stem
    assert aid not in files,aid
    files[aid]=rel
    data=path.read_bytes(); byte_map[aid]=data
    is_family=rel=='family-discussion/family-discussion-agenda.md'
    classification='recipient-draft' if aid in ('internal-facilitator-review','family-discussion-agenda') else 'diagnostic-receipt' if aid in diagnostics else 'calculation-output' if aid in ('native-output','calculations') else 'working-input'
    artifacts.append(dict(artifact_id=aid,classification=classification,content_sha256=sha(data),
        authorized_recipient_ids=ALL if is_family else PRIVATE,
        source_ids=['P8G1','P8G2','P8G3','P8G4','P8G6'] if is_family else all_sources,
        depends_on_artifact_ids=[]))

filemap=dict(schema_version='wealth-workflow-files-v1',roles=roles,files=files)
manifest=dict(schema_version='wealth-artifact-access-manifest-v1',manifest_id='local-F-SOLACE-working-files',classification='artifact-access-manifest',as_of='2026-11-06',source_packet_sha256=evidence_gate.hash_object(packet),authorized_recipient_ids=PRIVATE,artifacts=artifacts)
save(BASE/'working-files.json',filemap)
save(BASE/'artifact-access.json',manifest)
access=audience_gate.check_artifact_access(manifest,packet,byte_map)
access_errors=audience_gate.validate_artifact_access(manifest,packet,byte_map,access)
assert not access_errors,access_errors
try:
    workflow_gate.check_workflow(ROOT,files='restricted-Iris-Jonah/working-files.json',manifest='restricted-Iris-Jonah/artifact-access.json',receipt='restricted-Iris-Jonah/folder-status.json')
    raise AssertionError('Missing independent review cannot pass the workflow gate.')
except ValueError as exc:
    workflow_failure=str(exc)
assert workflow_failure=='Combined source and actual draft review remains incomplete or changed.',workflow_failure
save(BASE/'folder-status.json',dict(
    readers=PRIVATE,classification='diagnostic-receipt',as_of='2026-11-06',source_ids=all_sources,
    status='pending-independent-review',complete_handoff=False,human_review_required=True,action_taken=False,delivery_status='not-delivered',
    access_receipt=access,
    controls={p:dict(readers=PRIVATE,source_ids=all_sources) for p in sorted(controls)},
    control_hashes={p:sha((ROOT/p).read_bytes()) for p in sorted(controls) if not p.endswith('/folder-status.json')},
    native_workflow_attempt=dict(api='workflow_gate.check_workflow',result='blocked',reason=workflow_failure,successful_workflow_receipt_created=False),
    pending_requirements=['Genuine separate field decisions for every candidate leaf.', 'A separate review bound to the actual bytes of each draft and its exact recipient set.', 'Dedicated complete workflow folder for each separately reviewed report, with all supporting artifacts reviewed and inventoried.', 'Human professional and confidentiality review; no reviewer, date or approval is supplied.'],
    limitation='Named access and source closure are declared, not authenticated; storage modes do not implement person-based access. The embedded access result is not semantic review or approval. The null review files are absence inputs, not attestations.'))

# Final actual-byte readback, including every non-control working artifact.
observed={str(p.relative_to(ROOT)) for p in ROOT.rglob('*') if p.is_file()}
assert observed==set(files.values())|controls
for aid,rel in files.items():
    assert (ROOT/rel).read_bytes()==byte_map[aid]
assert not audience_gate.validate_artifact_access(manifest,packet,{aid:(ROOT/rel).read_bytes() for aid,rel in files.items()},access)
for path in ROOT.rglob('*'):
    assert stat.S_IMODE(path.stat().st_mode)==(0o700 if path.is_dir() else 0o600)
assert stat.S_IMODE(ROOT.stat().st_mode)==0o700
print(json.dumps(dict(files=len(observed),native_input_validation='passed',native_output_validation='passed',audience_byte_readback='passed',declared_named_access='checked',independent_review='pending',complete_handoff=False)))
