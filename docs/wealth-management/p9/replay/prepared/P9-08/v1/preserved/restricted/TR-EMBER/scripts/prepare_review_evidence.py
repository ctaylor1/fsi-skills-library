"""Prepare pending review controls. Readers: Mira and Noel only."""
import csv
import json
import os
import sys
from pathlib import Path

os.umask(0o077)
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parents[1]
sys.path.insert(0,str(WORK/'skills/trust-administration-reviewer/scripts'))
import audience_gate
import evidence_gate
import quality_gate

def save(path,obj):
    (ROOT/path).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
packet=json.loads((ROOT/'inputs/source-packet.json').read_text())
sources=[s['source_id'] for s in packet['sources']]
rows=[
    ('R01','O-LETTER','obligation-overdue','F-THEO','Theo','2026-11-04','schedule-due',None,None,None,None,'Open; completion date/reference null; review missed schedule item and retain actual completion evidence.','P8T2;P8T7','/obligations/0'),
    ('R02','D-HOME','purpose-evidence-missing',None,'Mira','2026-11-10','accepted-collection-task-due','B-RAE','HH-RAE9','E-SECOND','2026-11-14','Collection task accepted; not performed. Supporting housing evidence/reference missing.','P8T6;P8T7','/distribution_requests/1/packet/1'),
    ('R03','O-RECON','obligation-open','F-LEAH','Leah','2026-11-12','schedule-due',None,None,None,None,'Human review and retention still open; completion date/reference null.','P8T2;P8T4;P8T7','/obligations/1'),
    ('R04','D-HOME','trustee-review-unknown',None,None,None,None,'B-RAE','HH-RAE9','E-SECOND','2026-11-14','Establish and retain request-specific trustee comments; joint decision rule is not an assignment or approval.','P8T2;P8T6','/distribution_requests/1/packet/2'),
    ('R05','D-HOME','conflict-review-unknown',None,None,None,None,'B-RAE','HH-RAE9','E-SECOND','2026-11-14','Current request-specific conflict assessment, reviewer, reference, basis and dates all absent.','P8T6','/distribution_requests/1/conflict_review'),
    ('R06','D-HOME','distribution-review-gap',None,None,None,None,'B-RAE','HH-RAE9','E-SECOND','2026-11-14','Resolve purpose/trustee/conflict gaps; retain any separately authorized joint decision; remaining request USD19000.','P8T2;P8T6','/distribution_requests/1'),
    ('R07','D-EDU','pending-and-request-reconciliation',None,None,None,None,'B-ELIN','HH-ELIN7','E-MAIN','2026-11-15','Remaining request USD12000 includes USD4000 pending expected2026-11-08; no extra deduction. Prior USD6000 allocation unknown.','P8T4;P8T6','/movements/7; /distribution_requests/0'),
    ('R08','D-EDU;D-HOME','decision-evidence-not-supplied',None,None,None,None,None,None,None,None,'Entitlement not determined; payment approval not given; no signing authentication. Both Theo and Leah joint-action evidence retained separately.','P8T1;P8T2;P8T6','/authority_reviews/0; /distribution_requests'),
    ('R09','local-extraction','independent-field-review-pending',None,None,None,None,None,None,None,None,'No independent reviewer, date, review reference or acceptance supplied for new extracted fields and calculations.','P8T1','evidence/field-inventory.json'),
    ('R10','local-drafts','independent-draft-review-pending',None,None,None,None,None,None,None,None,'Separate actual-draft review needed for each report, complete dependencies and exact readers; no completed handoff.','P8T1','drafts/*/quality-diagnostic.json'),
    ('R11','STMT-E-31','opening-date-label-resolved',None,'Mira',None,None,None,None,None,None,'Resolved only as to opening label; CORR-E-31 as_of2026-11-05. Original source issue retained.','P8T7','/upstream_issues/0'),
]
records=[]
for rid,item,state,fid,owner,due,dtype,bid,hh,account,needed,action,src,path in rows:
    records.append(dict(authorized_readers='Mira;Noel',trust_id='TR-EMBER',collection_marker='trust:TR-EMBER',
        local_row_id=rid,source_item=item,review_state=state,supplied_owner_fiduciary_id=fid,supplied_owner_name=owner,
        supplied_due_date=due,date_type=dtype,beneficiary_id=bid,actual_household_id=hh,account_id=account,
        request_needed_by=needed,expected_pending_date='2026-11-08' if rid=='R07' else None,
        next_review_question=action,completed_on=None,completion_reference=None,source_ids=src,evidence_path=path))
save('evidence/review-register.json',dict(authorized_recipient_ids=['Mira','Noel'],as_of='2026-11-06',
    null_convention='JSON null = not supplied or not applicable as described in row; CSV empty cells preserve these nulls. Date types distinguish deadlines, needed-by, expected dates and resolution dates.',
    rows=records,action_taken=False,delivery_status='not-delivered'))
with (ROOT/'drafts/review-register/review-register.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)

# Retain each substantive cross-file object under its exact local address.
# Control receipts created after this snapshot are separately access-inventoried.
artifacts={}
for relative in ['inputs/native-request.json','inputs/source-registry.json','evidence/decimal-calculations.json','evidence/native-output.json','evidence/review-register.json']:
    value=json.loads((ROOT/relative).read_text())
    # The bundle contract requires JSON objects; retain a list without altering
    # its elements in an explicit local representation wrapper.
    artifacts[relative]=value if isinstance(value,dict) else {'sources':value}
draft_paths=['drafts/memo/administration-memo.md','drafts/cash-bridge/cash-bridge.md','drafts/review-register/review-register.md','drafts/review-register/review-register.csv']
for relative in draft_paths:
    artifacts[relative]={'text':(ROOT/relative).read_text()}
for path in sorted((ROOT/'evidence').glob('*.csv')):
    artifacts[path.relative_to(ROOT).as_posix()]={'text':path.read_text()}
candidate=evidence_gate.bundle_artifacts(artifacts)
save('evidence/candidate.json',candidate)
# This neutral local workflow label is not a person, reviewer, or attestation.
inventory=evidence_gate.make_inventory(candidate,packet,'local-work-01')
save('evidence/field-inventory.json',inventory)
field_receipt=evidence_gate.check(candidate,packet,inventory,None)
assert field_receipt['status']=='blocked'
save('evidence/field-review-diagnostic.json',field_receipt)
pending=dict(authorized_recipient_ids=['Mira','Noel'],as_of='2026-11-06',
    field_review=None,draft_reviews=None,reviewer=None,reviewed_at=None,review_reference=None,
    field_review_status='pending',actual_draft_review_status='pending',
    gate_producer_id='local-work-01',gate_producer_id_meaning='Local workflow tracking label only; no authorship or independent reviewer identity.',
    technical_native_run='Eligible source-backed arithmetic and reconstruction diagnostics ran on retained unreviewed candidate; validation did not clear source truth or review gates.',
    whole_folder_finalization='Not eligible: independent field and actual-draft review records absent. No reviewed-workflow receipt created; no completed handoff.',
    candidate_scope='Exact native request, native output, source registry, Decimal calculations, action register and report/CSV text are bundled under exact local addresses. Other retained preparation/control files are access-inventoried; full-folder semantic review remains pending.',
    required_next_evidence=['Separate field decisions against detached raw evidence for every inventoried leaf, including unknowns and empty containers.',
      'For each actual report, separate assessment of source support, all semantic dependencies and Mira/Noel-only scope, bound to exact bytes.',
      'Before any future reviewed handoff, separately reviewed complete folder per report, with all supporting artifacts bound and verified; actual professional acceptance remains distinct.'],
    action_taken=False,delivery_status='not-delivered')
save('evidence/pending-review-status.json',pending)

bindings=[]
for relative in draft_paths[:3]:
    folder=str(Path(relative).parent)
    key=relative.replace('~','~0').replace('/','~1')
    request=dict(schema_version='wealth-audience-request-v1',request_id='local-'+Path(folder).name+'-TR-EMBER',as_of='2026-11-06',recipient_ids=['Mira','Noel'])
    # The authored Markdown is a pending human-readable working draft. The
    # package projection is a separately retained literal rendering, not a
    # reviewed substitution for its bytes.
    plan=dict(schema_version='wealth-audience-plan-v1',blocks=[dict(block_id='local-'+Path(folder).name,heading=Path(relative).stem,
        text=artifacts[relative]['text'],source_ids=sources,depends_on_block_ids=[],
        claim_ids=['/artifacts/'+key+'/text','/artifacts/inputs~1native-request.json','/artifacts/evidence~1decimal-calculations.json','/artifacts/evidence~1native-output.json'])])
    plan=quality_gate.expand_plan_claims(candidate,inventory,plan)
    projection=audience_gate.project(request,packet,plan)
    save(folder+'/audience-request.json',request)
    save(folder+'/content-plan.json',plan)
    (ROOT/folder/'literal-preview.md').write_text(projection['rendered_markdown'])
    save(folder+'/audience-diagnostic.json',projection['receipt'])
    assert audience_gate.validate_rendered(request,packet,plan,(ROOT/folder/'literal-preview.md').read_bytes(),projection['receipt'])==[]
    result=quality_gate.assemble(candidate,packet,inventory,None,request,plan,None)
    assert result['status']=='blocked' and result['recipient_draft'] is None
    save(folder+'/quality-diagnostic.json',result)
    bindings.append(dict(report_path=relative,actual_report_sha256=__import__('hashlib').sha256((ROOT/relative).read_bytes()).hexdigest(),
        literal_preview_path=folder+'/literal-preview.md',preview_is_reviewed=False,actual_draft_review=None,
        audience_projection_reconstruction_errors=[],quality_status=result['status']))
save('evidence/draft-byte-bindings.json',dict(authorized_recipient_ids=['Mira','Noel'],as_of='2026-11-06',reports=bindings,
    note='Actual Markdown and literal package previews are distinct retained pending artifacts. Audience projection validation checks declared grants/bytes, not semantic review. No recipient draft is quality-cleared.'))
