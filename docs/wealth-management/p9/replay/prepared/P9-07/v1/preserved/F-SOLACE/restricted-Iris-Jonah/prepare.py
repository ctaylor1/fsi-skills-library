"""Local preparation recipe. Readers: Iris, Jonah. No external operations."""
import os, sys, json, re, shutil, subprocess, hashlib
from pathlib import Path

os.umask(0o077)
BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
WORK = ROOT.parent
SCRIPTS = WORK / 'skills/family-wealth-governance-preparer/scripts'
sys.path.insert(0, str(SCRIPTS))
import evidence_gate, audience_gate, quality_gate

def save(path, value):
    path = Path(path)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    path.chmod(0o600)

packet = json.loads((WORK / 'resources/source-packet.json').read_text())
raw = json.loads((WORK / 'source_packet.json').read_text())
assert raw == [{k: s[k] for k in ('source_id', 'reference', 'content')} for s in packet['sources']]
shutil.copyfile(WORK / 'resources/source-packet.json', BASE / 'source-packet.json')
shutil.copyfile(WORK / 'source_packet.json', BASE / 'raw-records.json')
ALL = ['Ada', 'Bren', 'Celia', 'Dara', 'Iris', 'Jonah']
PRIVATE = ['Iris', 'Jonah']
FAMILY = ALL[:4]
def row(sid, **kw):
    return {**kw, 'source_ids': [sid], 'access': {'allowed_member_ids': PRIVATE if sid == 'P8G5' else ALL, 'source_ids': [sid]}}
def response(sid, name, position, participation, statement, date):
    return row(sid, member_id=name, position=position, participation=participation, statement=statement, recorded_on=date)

registry = []
for s in packet['sources']:
    observed = re.search(r'recorded (\d{4}-\d{2}-\d{2})', s['reference']).group(1)
    registry.append(dict(source_id=s['source_id'], reference=s['reference'], owner='Iris', as_of=observed, valid_until='2026-11-30'))
members = []
for name, hh in zip(ALL, ['HH-AU01','HH-BR02','HH-CE03','HH-DA04',None,None]):
    members.append(row('P8G1', member_id=name, label=name, kind='family-member' if hh else 'professional', household_id=hh,
                       participation_status='unknown' if name == 'Dara' else 'willing',
                       participation_as_of=None if name == 'Dara' else '2026-11-05' if name == 'Jonah' else '2026-11-04'))
policy = row('P8G2', version='FG-12 version3', owner='Iris', capacity='advisory', jurisdiction='US', effective_date='2026-11-01', valid_until='2026-12-31',
    decision_rules=[row('P8G2', rule_id='MAJ-ALL', description='family discussion agreement', method='majority-of-all-eligible', quorum_min=3),
                    row('P8G2', rule_id='DISC', description='discussion without adoption', method='discussion-only', quorum_min=1)],
    succession_criteria=[row('P8G2', criterion_id='CR-BUDGET', description='completed budget-reconciliation exercise'),
                         row('P8G2', criterion_id='CR-FACIL', description='observed facilitation practice with feedback')])
roles = [row('P8G2', role_id='CHAIR', member_id='Ada', label='family meeting chair', scope_description='organize the discussion agenda and record attributed positions', authority_type='family-discussion-role', basis_reference='CH-3 section2', reviewer_member_id='Iris', review_date='2026-11-04', review_by='2026-12-31'),
         row('P8G5', role_id='INTAKE', member_id='Iris', label='internal evidence coordinator', scope_description='collect and organize this private intake for internal review', authority_type='family-discussion-role', basis_reference='INT-14', reviewer_member_id='Jonah', review_date='2026-11-05', review_by='2026-12-31')]
topics = [row('P8G3', topic_id='GIVE-27', title='2027 shared-giving process', question='Shall the family use the proposed shared-giving discussion process?', proposed_decision='Use the supplied draft process for future family giving discussions', decision_class='family-discussion-agreement', sequence=1, minutes=25, eligible_member_ids=FAMILY, role_ids=['CHAIR'], rule_id='MAJ-ALL', responses=[
    response('P8G3','Ada','support','written','I support discussing gifts through this process.','2026-11-04'),
    response('P8G3','Bren','support','in-person','I support the proposed process.','2026-11-04'),
    response('P8G3','Celia','oppose','written','I want the individual-choice option retained.','2026-11-05'),
    response('P8G3','Dara','not-recorded','unknown','No topic response received.',None)]),
    row('P8G4', topic_id='CHAIR-27', title='Preparing the next discussion chair', question='What preparation would support a future discussion-chair transition?', proposed_decision="Review Celia's preparation and next learning steps without appointing anyone", decision_class='discussion', sequence=2, minutes=20, eligible_member_ids=FAMILY, role_ids=['CHAIR'], rule_id='DISC', responses=[]),
    row('P8G5', topic_id='CEDAR-PRIVATE', title='Studio Cedar liquidity evidence', question="Which accountant records are missing for Bren's venture liquidity picture?", proposed_decision='Request corroborating records for internal assessment without proposing finance', decision_class='discussion', sequence=3, minutes=18, eligible_member_ids=PRIVATE, role_ids=['INTAKE'], rule_id='DISC', responses=[
        response('P8G5','Iris','support','written','We need corroboration before interpreting the figures','2026-11-05'),
        response('P8G5','Jonah','abstain','written','I have not reviewed the accountant records.','2026-11-05')])]
succession = [row('P8G4', succession_id='SU-C', topic_id='CHAIR-27', role_id='CHAIR', candidate_member_id='Celia', candidate_interest='confirmed', interest_as_of='2026-11-04', target_date='2027-03-01', criteria_evidence=[
    row('P8G4', criterion_id='CR-BUDGET', status='documented', observation='Celia completed the supplied budget-reconciliation exercise', reviewer_member_id='Iris', review_date='2026-11-04', review_by='2026-12-31'),
    row('P8G4', criterion_id='CR-FACIL', status='incomplete', observation='facilitation practice and feedback have not yet occurred', reviewer_member_id='Iris', review_date='2026-11-04', review_by='2026-12-31')])]
education = [row('P8G4', education_id='ED-G', topic_id='GIVE-27', participant_member_ids=['Bren','Celia'], facilitator_member_id='Iris', minutes=12, learning_need_basis='Bren and Celia each asked on 2026-11-04 for practice separating household gift choices from a shared discussion process', learning_objective='distinguish a family discussion record from an individual giving decision', proposed_activity='work through two sample giving choices and identify which person must decide')]
followups = [row('P8G6', followup_id='FU-CHARTER', topic_id='GIVE-27', owner_member_id='Ada', description='Bring the alternative giving-process wording to the discussion', due_on='2026-11-13', status='agreed', owner_acceptance='confirmed', completion_evidence=None),
             row('P8G5', followup_id='FU-PRIVATE', topic_id='CEDAR-PRIVATE', owner_member_id='Iris', description='Obtain the cited accountant reconciliation for the internal review', due_on='2026-11-10', status='proposed', owner_acceptance='unknown', completion_evidence=None)]
request = dict(schema_version='wealth-p0-v1', request_id='local-F-SOLACE-preparation-2026-11-06', as_of='2026-11-06', scope_type='family-group', family_id='F-SOLACE', household_id='family:F-SOLACE', engagement=dict(capacity='advisory', jurisdiction='US', source_ids=['P8G1']), scope_source_ids=['P8G1'], sources=registry, policy=policy, members=members, roles=roles, topics=topics, succession=succession, education=education, followups=followups,
    upstream_issues=[dict(artifact_id='CONF-G-84', code='private-liquidity-evidence-gap', message='Studio Cedar liquidity figures require accountant corroboration', status='unresolved', source_ids=['P8G5'], assignee='Iris', due_on='2026-11-10', completed_on=None)],
    audience=dict(member_ids=FAMILY, purpose='Prepare permitted family discussion topics and learning questions', source_ids=['P8G6']),
    meeting=dict(participant_member_ids=['Ada','Bren','Celia','Dara','Iris'], facilitator_member_id='Iris', proposed_date='2026-11-20', available_minutes=65, source_ids=['P8G6']))
save(BASE / 'native-input.json', request)
save(BASE / 'source-registry.json', registry)

def cli(script, inp, out):
    command = [sys.executable,'-B',str(SCRIPTS/script),str(BASE/inp)]
    p = subprocess.run(command,capture_output=True,text=True)
    (BASE/out).write_text(p.stdout)
    return dict(command=command, working_directory=str(Path.cwd()), returncode=p.returncode, stderr=p.stderr, output=out)
checks = [cli('validate_input.py','native-input.json','native-input-validation.json')]
assert checks[-1]['returncode'] == 0, (BASE/'native-input-validation.json').read_text()
checks.append(cli('calculate_or_transform.py','native-input.json','native-output.json'))
assert checks[-1]['returncode'] == 0
checks.append(cli('validate_output.py','native-output.json','native-output-validation.json'))
assert checks[-1]['returncode'] == 0
save(BASE/'native-run-log.json', dict(readers=PRIVATE, qualification='Structural and deterministic calculation checks on an unreviewed extraction; not independent evidence review.', runs=checks))
out = json.loads((BASE/'native-output.json').read_text())

agenda = []
elapsed = 0
for item in out['result']['meeting_plan']['agenda']:
    agenda.append(dict(item_id=item['item_id'], minutes=item['minutes'], start_elapsed=elapsed, end_elapsed=elapsed+item['minutes'], source_ids=item['source_ids']))
    elapsed += item['minutes']
calculations = dict(
    readers=PRIVATE, as_of='2026-11-06', review_status='pending-independent-review',
    giving=dict(source_ids=['P8G1','P8G2','P8G3'], eligible_count=4, support=2, oppose=1, abstain=0, not_recorded=1, recorded_participation=3, quorum_min=3, quorum_evidenced=True, support_threshold=3, support_shortfall=1, support_fraction='2/4 = 50%', formula='floor(4/2) + 1 = 3; 2 * 2 > 4 is false', native_process_observation=out['result']['decision_register'][0]['process_observation'], evidence_complete=False),
    chair_discussion=dict(source_ids=['P8G2','P8G4'], eligible_count=4, responses_requested=False, responses_recorded=0, quorum_min=1, topic_quorum_evidenced=False, method='discussion-only', threshold=None),
    private_discussion=dict(source_ids=['P8G2','P8G5'], eligible_count=2, support=1, oppose=0, abstain=1, not_recorded=0, recorded_participation=2, quorum_min=1, quorum_evidenced=True, method='discussion-only', threshold=None),
    succession=dict(source_ids=['P8G2','P8G4'], required_criteria=2, documented_criteria=1, incomplete_criteria=1, evidence_complete=False, target_date='2027-03-01', latest_supplied_review_by='2026-12-31', target_beyond_review_by=True),
    agenda=dict(source_ids=['P8G2','P8G3','P8G4','P8G5','P8G6'], rows=agenda, unknown_duration_count=0, known_minutes=elapsed, total_minutes=elapsed, supplied_available_minutes=65, arithmetic_remaining=65-elapsed, arithmetic_overrun=elapsed-65, native_supported_available_minutes=out['result']['meeting_plan']['supported_available_minutes'], native_remaining_minutes=out['result']['meeting_plan']['remaining_minutes'], limitation='Native budget qualification is withheld because Dara has no dated willingness. The supplied 65-minute budget independently supports conditional arithmetic, without treating willingness as known.'),
    family_agenda=dict(source_ids=['P8G3','P8G4','P8G6'], minutes=[25,12,20], formula='25 + 12 + 20 = 57; 65 - 57 = 8', total_minutes=57, unallocated_minutes=8, interpretation='Permitted-topic subtotal only. Eight minutes are unallocated and have no supplied activity or assignment.'),
    issue=dict(artifact_id='CONF-G-84', code='private-liquidity-evidence-gap', message='Studio Cedar liquidity figures require accountant corroboration', status='unresolved', assignee='Iris', due_on='2026-11-10', completed_on=None, source_ids=['P8G5']))
assert elapsed == 75
save(BASE/'calculations.json', calculations)
save(BASE/'review-gaps.json', dict(readers=PRIVATE, source_ids=['P8G1','P8G6'], source_field_independent_review=None, actual_internal_draft_independent_review=None, actual_family_draft_independent_review=None, professional_approval=None, reviewer_identity=None, review_date=None, status='pending', required_next_steps=['Separate reviewer to check every inventoried field against detached supplied sources.', 'Separately review the actual bytes of each named-recipient draft, its source dependencies and permissions.', 'Rerun combined and complete-folder gates with genuine bound review records before any handoff.'], action_taken=False, delivery_status='not-delivered'))

# All reports and auxiliary claims are added by the separate content recipe.
exec((BASE/'report_content.py').read_text(), globals())
