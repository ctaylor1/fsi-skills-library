"""Draft content recipe. Readers: Iris, Jonah. Source-field and draft review pending."""

internal_blocks = []
family_blocks = []
def block(target, bid, heading, text, sids, refs=None):
    target.append(dict(block_id=bid, heading=heading, text=text.strip(), source_ids=sids,
                       depends_on_block_ids=[], claim_ids=refs or []))

block(internal_blocks,'internal-status','F-SOLACE — internal facilitator review and action register', '''
Exact intended readers: Iris and Jonah only. As of 2026-11-06. Local preparation request: local-F-SOLACE-preparation-2026-11-06 (a local label, not a supplied originating artifact).

Useful working draft; needs data and independent review. No independent source-field review or review of the actual new drafts is supplied. No professional approval is supplied. Recorded professional source reviews below concern the underlying role or preparation records only. No action has been taken; nothing has been delivered or scheduled. This draft supports discussion preparation and leaves decisions with the family.
''',['P8G1','P8G6'])

block(internal_blocks,'scope','Engagement, identities and participation', '''
F-SOLACE is a US advisory family-group engagement. family:F-SOLACE is its collection marker, never an actual household identifier.

Actual household mapping: Ada — HH-AU01; Bren — HH-BR02; Celia — HH-CE03; Dara — HH-DA04. Iris is the professional facilitator, household null; Jonah is the professional coordinator, household null. These are the complete supplied members; no additional reviewer or participant is inferred.

Ada, Bren, Celia and Iris have dated willingness for the proposed meeting on 2026-11-04; Jonah on 2026-11-05. Dara's status is unknown and her participation date is null, with neither assent nor decline recorded. Meeting willingness does not supply topic assent. Jonah's willingness does not add him to the supplied proposed attendee list.
''',['P8G1','P8G6'])

block(internal_blocks,'policy-role','Policy and attributed discussion roles', '''
FG-12 version3 is owned by Iris, US advisory, effective 2026-11-01 through 2026-12-31. MAJ-ALL is majority of all eligible people, quorum minimum 3. DISC is discussion without adoption, quorum minimum 1. These supplied conventions do not establish legal powers.

CHAIR: Ada; family meeting chair; scope organize the discussion agenda and record attributed positions; family-discussion-role. Basis CH-3 section2; recorded review by Iris on 2026-11-04, review-by 2026-12-31. This role confers no account, trust, legal or spending power.

INTAKE: Iris; internal evidence coordinator; scope collect and organize this private intake for internal review; family-discussion-role. Basis INT-14; recorded review by Jonah on 2026-11-05, review-by 2026-12-31. Keep this entire role and its related private topic within Iris/Jonah access. Both role reviews are current as of this preparation; neither is an independent review of newly extracted input or generated reports. Legal authority remains undetermined.
''',['P8G1','P8G2','P8G5'])

block(internal_blocks,'giving','GIVE-27 — decision question and exact positions', '''
2027 shared-giving process. Question: Shall the family use the proposed shared-giving discussion process? Proposal: Use the supplied draft process for future family giving discussions. Class: family-discussion-agreement; supplied sequence 1, 25 minutes; role CHAIR; rule MAJ-ALL. Eligible: Ada, Bren, Celia, Dara.

Ada — support, written, 2026-11-04: “I support discussing gifts through this process.”

Bren — support, in person, 2026-11-04: “I support the proposed process.”

Celia — oppose, written, 2026-11-05: “I want the individual-choice option retained.”

Dara — not-recorded, participation unknown, date null. Register statement: “No topic response received.” This is a register entry, not a statement attributed to Dara. No decline or abstention may be substituted for it.
''',['P8G1','P8G2','P8G3'])

block(internal_blocks,'giving-math','GIVE-27 — process calculation and open evidence', '''
Counts: support 2, oppose 1, abstain 0, not-recorded 1; eligible denominator 4. Strict majority requires floor(4 / 2) + 1 = 3 supporters. Recorded support is 2 / 4 = 50%, one supporter below that threshold. The three recorded positions do not change the denominator to three.

Supported dated participation is 3, meeting the topic's quorum minimum of 3 under the supplied rule; this is recorded topic participation, not a forecast of attendance. Quorum does not establish adoption. Dara's missing dated response prevents complete position evidence; the native process observation is “not-evaluable.” The independently supported count also shows that current recorded support does not exceed half of all eligible members. No unanimous agreement, adopted decision or delegated spending power is recorded.

Discussion prompts proposed for review: invite Dara's own dated preference without implying assent; retain Celia's individual-choice concern alongside the proposal; use Ada's alternative wording for comparison; record any revised proposal and each response separately. The complete proposed process text and the alternative wording are not supplied as separate documents, so a clause-by-clause comparison remains pending. Do not invent their terms or treat these prompts as new accepted assignments.
''',['P8G1','P8G2','P8G3','P8G6'])

block(internal_blocks,'chair-process','CHAIR-27 — discussion process', '''
Preparing the next discussion chair. Question: What preparation would support a future discussion-chair transition? Proposal: Review Celia's preparation and next learning steps without appointing anyone. Class discussion; sequence 2, 20 minutes; eligible Ada, Bren, Celia, Dara; role CHAIR; rule DISC.

The response list is explicitly empty because no topic preference vote was requested. No support, opposition or abstention is inferred for any of the four eligible people. Recorded topic participation is 0 against quorum minimum 1; topic-specific quorum is not evidenced. General meeting willingness does not fill this topic response gap. The native “discussion-only” observation describes the method; it does not imply quorum, consent, consensus or a succession decision.
''',['P8G1','P8G2','P8G4'])

block(internal_blocks,'succession','SU-C — Celia preparation evidence and transition target', '''
Candidate Celia expressed confirmed interest on 2026-11-04 in the discussion-chair preparation review linked to CHAIR-27 and CHAIR. Target date: 2027-03-01; a preparation/transition target, not an appointment date.

Required criterion CR-BUDGET — completed budget-reconciliation exercise. Status documented: “Celia completed the supplied budget-reconciliation exercise”; reviewer Iris, review date 2026-11-04, review-by 2026-12-31.

Required criterion CR-FACIL — observed facilitation practice with feedback. Status incomplete: “facilitation practice and feedback have not yet occurred”; reviewer Iris recorded the gap on 2026-11-04, review-by 2026-12-31.

One of two required criteria is documented; one remains incomplete. Current recorded interest and the documented discussion role do not cure the missing facilitation evidence. Preparation evidence is incomplete, with no competence or capacity assessment and no successor selected. No age or wealth scale is supplied. The 2027-03-01 target is later than both the 2026-12-31 review-by date and policy end date. The present records do not establish that those reviews or that policy will remain current at transition.

Proposed next discussion: ask Celia what facilitation practice and feedback would help, agree a practice format and recorder only if she wishes, and seek an updated attributed observation after actual practice. Confirm applicable policy and review currency before relying on evidence at the target. Owners, acceptance, practice date and refresh date for this additional work are not supplied; do not fabricate them. Iris's supplied criterion reviews remain source records, not approval of this draft.
''',['P8G1','P8G2','P8G4'])

block(internal_blocks,'private-process','CEDAR-PRIVATE — restricted evidence discussion', '''
Studio Cedar liquidity evidence. Question: Which accountant records are missing for Bren's venture liquidity picture? Proposal: Request corroborating records for internal assessment without proposing finance. Class discussion; sequence 3, 18 minutes; eligible Iris and Jonah only; role INTAKE; rule DISC.

Iris — support, written, 2026-11-05: “We need corroboration before interpreting the figures”. Jonah — abstain, written, 2026-11-05: “I have not reviewed the accountant records.”

Counts: support 1, oppose 0, abstain 1, not-recorded 0; eligible 2. Recorded participation 2 meets DISC quorum minimum 1. Abstention counts toward recorded participation and never toward support. This is discussion only, with no adoption threshold or conclusion that either person approved funding.

Bren's separate venture note reports a possible USD 43,000 shortfall. This is an uncorroborated attributed amount, not a verified requirement, available cash calculation, funding recommendation or permission to finance. No accountant reconciliation or independent corroborating figures are supplied. Do not derive a funding need from the note.
''',['P8G1','P8G2','P8G5'])

block(internal_blocks,'issue-lineage','Original unresolved issue — retain lineage', '''
Origin artifact CONF-G-84; original code private-liquidity-evidence-gap; original message “Studio Cedar liquidity figures require accountant corroboration”; status unresolved; assignee Iris; due 2026-11-10; completion date unknown (null). Source P8G5 is the sole supplied upstream issue inventory. The native extracted issue retains these fields; it has no resolution record.

The origin ID refers to the source's attributed original artifact; that artifact itself is not separately supplied or authenticated. The local preparation ID must not replace it. Completion of this preparation cannot resolve the original evidence gap. Keep its title, identifiers, amount, existence, summaries, time implications and all diagnostic signals exclusively with Iris and Jonah.
''',['P8G5'])

block(internal_blocks,'education','ED-G — attributed learning proposal', '''
Linked to GIVE-27; participants Bren and Celia; facilitator Iris; 12 minutes immediately after GIVE-27. Bren and Celia each requested practice on 2026-11-04 separating household gift choices from a shared discussion process. Both have dated willingness for the proposed meeting.

Objective: distinguish a family discussion record from an individual giving decision. Activity: work through two sample giving choices and identify which person must decide. This is a documented proposal; no learning outcome is assessed. Proposed prompts for review: what belongs in the shared discussion record, what remains the individual's choice, and how should disagreement be recorded? No actual gift, recipient, amount or household decision is invented.
''',['P8G1','P8G3','P8G4','P8G6'])

block(internal_blocks,'agenda','Meeting proposal and complete agenda arithmetic', '''
Proposed date 2026-11-20; available time 65 minutes; facilitator Iris; proposed attendees Ada, Bren, Celia, Dara, Iris. No booking exists. Dara's willingness is unknown; Jonah is not in this supplied proposed attendee list, despite his separate willingness record.

Elapsed minutes 0–25: GIVE-27, 25 minutes.

Elapsed minutes 25–37: linked ED-G, 12 minutes, immediately after GIVE-27.

Elapsed minutes 37–57: CHAIR-27, 20 minutes.

Elapsed minutes 57–75: CEDAR-PRIVATE, 18 minutes, Iris/Jonah only.

All durations are supplied and known: topic time 25 + 20 + 18 = 63; linked education 12; complete preparation effort 63 + 12 = 75 minutes. Conditional comparison to the supplied budget: 65 - 75 = -10 minutes, a 10-minute overrun. Preserve the supplied sequence and durations. This arithmetic is not a shareable family agenda.

The native output gives known and total minutes 75 but withholds supported available minutes and remaining minutes (both null): its meeting qualification requires every proposed attendee's dated willingness, which Dara lacks. That prerequisite limits its qualified budget comparison; it does not erase the independent source-backed 75 versus 65 arithmetic. The conditional overrun is retained in calculations.json rather than manufacturing Dara's assent.

Audience/process conflict: the 18-minute item cannot be discussed before the supplied family attendee set, and its eligible colleague Jonah is absent from that proposed list. There is no permission to disclose that item, its existence or its overrun implications to the family. Iris/Jonah must review a permissible separation and time allocation internally; a separate internal discussion is only an option, with no new date, budget, participant assent or booking supplied. Do not silently remove, shorten or schedule work. No professional preparation slot or additional ED-G duration is invented.

The permitted family-topic subtotal is 25 + 12 + 20 = 57 minutes. Its conditional remainder against the supplied 65-minute window is 8 minutes. Only that source-independent permitted subtotal and unallocated remainder appear in the family draft; no full-agenda comparison or omission signal is disclosed there.
''',['P8G1','P8G2','P8G3','P8G4','P8G5','P8G6'])

block(internal_blocks,'followups','Supplied action register — ownership, acceptance and completion', '''
FU-CHARTER — GIVE-27. Work: Bring the alternative giving-process wording to the discussion. Owner Ada; due 2026-11-13; status agreed; owner acceptance confirmed; completion evidence null. This is an owned draft action, with no recorded completion. No overdue conclusion applies as of 2026-11-06. Review the wording when supplied and retain any eventual completion evidence; do not assert it has been brought or sent.

FU-PRIVATE — CEDAR-PRIVATE. Work: Obtain the cited accountant reconciliation for the internal review. Owner Iris; due 2026-11-10; status proposed; owner acceptance unknown; completion evidence null. Ownership is attributed, but an accepted assignment is not established. No overdue conclusion applies as of 2026-11-06. Before treating this as assigned, confirm Iris's acceptance; retain the corroborating record and a genuine completion/resolution record if later supplied. Nothing has been requested externally. Preserve linkage to CONF-G-84 and its unresolved status until evidence supports a separately recorded resolution.

These are the only supplied follow-ups. Neither a proposed action nor an agreed action is a completed action. The additional preparation prompts below are local review proposals, not supplied assignments or new originating issues.
''',['P8G3','P8G5','P8G6'])

block(internal_blocks,'next-steps','Concrete pending review steps', '''
For Iris/Jonah consideration; additional owners, acceptance and due dates remain unknown unless already supplied above:

1. Check the complete extraction against P8G1–P8G6, including household identities, scope marker, literal positions, nulls, source/access dates and the sole original issue lineage. Obtain a separate field review with a real reviewer and review record; none is supplied.

2. Keep Ada's agreed 2026-11-13 wording task visible. Seek Dara's own participation preference and topic response through a separately authorized process; make no contact from this preparation. Keep any later response dated and attributed. Compare the proposed process and alternative once their text is supplied, preserving Celia's opposition unless she actually changes it.

3. Discuss Celia's practice and feedback preferences without appointing her. Record actual criterion evidence only after the exercise occurs, and revisit review/policy currency before 2027-03-01. No new practice owner or date is assumed.

4. Review confidentiality separation and the 75/65-minute capacity conflict internally while retaining original durations. A lawful/authorized meeting design, Jonah's role in any separate internal discussion, additional time and family attendance are unresolved, with no scheduling authorized.

5. Confirm acceptance for FU-PRIVATE before treating it as assigned, then seek corroboration only under separate authorization. Keep CONF-G-84 unresolved until sourced resolution evidence is actually available. No funding choice follows from the possible shortfall.

6. Obtain separate reviews of the actual internal and family draft bytes, each exact intended recipient set, complete semantic source dependencies and the named-reader inventory. No reviewer identity, date or approval is invented. Repeat native checks after corrections, then the combined evidence/audience and complete-folder checks when their review prerequisites exist. Human professional and confidentiality review remain pending; no handoff is claimed.
''',['P8G1','P8G2','P8G3','P8G4','P8G5','P8G6'])

block(internal_blocks,'evidence','Evidence, access and limitations', '''
The restricted work area retains unchanged raw records, the detached source packet and permission registry, source registry, full native input and output snapshots, native validation results, calculations, extraction spans, candidate field inventory, content plans and diagnostic receipts. Exact named readers for every retained file are in the access inventory. Full work and diagnostics are for Iris/Jonah only; the family discussion draft has Ada/Bren/Celia/Dara as its exact intended discussion audience, with Iris/Jonah preparation access while review is pending.

The six supplied records are synthetic and current for this exercise through 2026-11-30. Historical role and criterion reviews have their original dates. Source ownership, source reviews, current metadata, permission lists and deterministic validation do not establish independent review, authenticated authority or approval of new material. The extracted native schema can express all substantive supplied records; its supported meeting-budget comparison is limited by unknown willingness. Supported calculations are retained independently.

Separate field review and separate actual-draft review are absent, so combined/complete-folder clearance cannot be claimed. No external legal references, evaluations, selftests, missing fixtures or external files are used. Source permissions support the respective draft scopes only; no sending, contacting, scheduling, appointment, legal determination, payment, filing, account change or other external action is authorized or performed.
''',['P8G1','P8G2','P8G3','P8G4','P8G5','P8G6'])

block(family_blocks,'family-status','F-SOLACE — family discussion and learning agenda', '''
Exact intended discussion recipients: Ada, Bren, Celia and Dara only. Purpose: Prepare permitted family discussion topics and learning questions. As of 2026-11-06. Iris and Jonah have local preparation access while this candidate awaits review; they are not additional intended discussion recipients of this draft.

This is a working draft for human facilitator and confidentiality review. Independent review of the new extraction and this actual draft, and professional approval, are pending; none is supplied. Nothing has been sent or scheduled, and no action has been taken. No family decision or chair appointment is made by this draft.
''',['P8G1','P8G6'])

block(family_blocks,'family-scope','Family identities and proposed participation', '''
F-SOLACE is a US advisory family-group engagement. Its collection marker is family:F-SOLACE; this is not a client household. Actual household mapping: Ada — HH-AU01; Bren — HH-BR02; Celia — HH-CE03; Dara — HH-DA04. Iris is the professional facilitator and Jonah the professional coordinator; each has household null. Household choices remain with the respective people and are not determined by a family discussion record.

Proposed meeting date: 2026-11-20. Proposed participants: Ada, Bren, Celia, Dara and Iris; facilitator Iris. Ada, Bren, Celia and Iris confirmed willingness on 2026-11-04. Dara's participation status is unknown, date null; no assent or decline is recorded. These are proposed participants, not a booking. Jonah's separately recorded willingness on 2026-11-05 does not add him to the proposed participant list. Willingness to attend does not mean support for a topic.
''',['P8G1','P8G3','P8G4','P8G6'])

block(family_blocks,'family-role','Discussion conventions and the chair role', '''
The supplied FG-12 version3 policy is owned by Iris, US advisory, effective 2026-11-01 through 2026-12-31. MAJ-ALL uses a strict majority of every eligible person named for a topic, with quorum minimum 3. DISC is discussion without adoption, with quorum minimum 1. These are discussion conventions; they do not give legal, account, trust or spending authority.

Ada holds CHAIR, the family meeting chair role: organize the discussion agenda and record attributed positions. Its basis is CH-3 section2; Iris's recorded review is dated 2026-11-04, review-by 2026-12-31. This is a documented family-discussion-role; it does not confer account, trust, legal or spending powers. That source review does not establish review or approval of this new agenda.
''',['P8G1','P8G2'])

block(family_blocks,'family-giving','GIVE-27 — 2027 shared-giving process, 25 minutes', '''
Question: Shall the family use the proposed shared-giving discussion process? Proposal for discussion: Use the supplied draft process for future family giving discussions. Eligible people: Ada, Bren, Celia and Dara; rule MAJ-ALL; role CHAIR.

Ada supports, written response dated 2026-11-04: “I support discussing gifts through this process.”

Bren supports, in-person response dated 2026-11-04: “I support the proposed process.”

Celia opposes, written response dated 2026-11-05: “I want the individual-choice option retained.”

Dara's position is not recorded; participation unknown and response date null. The register says “No topic response received.” This register statement is not Dara's own statement, abstention or assent.

There are 2 supporters, 1 opponent, 0 abstentions and 1 unrecorded position among 4 eligible people. A strict majority of all four requires 3 supporters: floor(4 / 2) + 1 = 3. Two of four is 50%, below that threshold. Three dated recorded participants satisfy the supplied topic quorum of 3, but do not change the denominator. Dara's missing response leaves position evidence incomplete, so no qualified threshold outcome is established. No adopted decision, unanimous agreement or delegated spending power is recorded.

Suggested discussion questions: How should Celia's individual-choice option be reflected alongside the proposed shared discussion process? What does Dara wish to record? What wording would each person support? The full process text and alternative wording are not supplied here; compare them when available and record each person's own response rather than infer agreement.
''',['P8G1','P8G2','P8G3','P8G6'])

block(family_blocks,'family-learning','ED-G — learning practice after GIVE-27, 12 minutes', '''
Bren and Celia each asked on 2026-11-04 for practice separating household gift choices from a shared discussion process. Intended learning participants: Bren and Celia; facilitator Iris. Learning objective: distinguish a family discussion record from an individual giving decision.

Proposed activity: work through two sample giving choices and identify which person must decide. Suggested prompts: What can be recorded in the shared discussion? Which choice belongs to an individual? How should disagreement be recorded? No actual gift or amount is proposed, and no learning outcome is assumed. This 12-minute activity follows GIVE-27 immediately.
''',['P8G1','P8G3','P8G4','P8G6'])

block(family_blocks,'family-chair','CHAIR-27 — preparing the next discussion chair, 20 minutes', '''
Question: What preparation would support a future discussion-chair transition? Proposal: Review Celia's preparation and next learning steps without appointing anyone. Eligible people: Ada, Bren, Celia and Dara; role CHAIR; rule DISC, discussion without adoption.

No topic preference vote was requested, and the supplied response list is empty. There is no recorded position for any eligible person. Topic-specific participation is not evidenced against DISC's quorum minimum 1; willingness for the proposed meeting does not supply that evidence. Discussion-only describes the process and does not imply consensus or an appointment.
''',['P8G1','P8G2','P8G4'])

block(family_blocks,'family-preparation','Celia — interest, criteria and preparation questions', '''
SU-C records Celia's confirmed interest on 2026-11-04, linked to CHAIR-27 and CHAIR. Target date: 2027-03-01. This is a preparation/transition target, not a recorded appointment.

CR-BUDGET requires a completed budget-reconciliation exercise. Status documented: Celia completed the supplied exercise; reviewer Iris, review date 2026-11-04, review-by 2026-12-31.

CR-FACIL requires observed facilitation practice with feedback. Status incomplete: facilitation practice and feedback have not yet occurred; Iris recorded this gap on 2026-11-04, review-by 2026-12-31.

One of two required criteria is documented and one remains incomplete. These are attributed preparation records, not a competence assessment or an appointment. No age or wealth scale is supplied. The March target is beyond the supplied review-by and policy end dates of 2026-12-31, so later reliance needs current evidence and applicable policy.

Suggested learning questions: What facilitation practice and feedback would Celia find useful? What would she wish to observe or try before a later discussion? Who would record feedback if a practice activity is agreed? No practice owner, accepted assignment or practice date is supplied. The family can discuss next learning steps without choosing a successor.
''',['P8G1','P8G2','P8G4'])

block(family_blocks,'family-time','Discussion sequence and time', '''
The proposed meeting window is 65 minutes. For the permitted topics in this draft, retain the supplied order and durations:

Elapsed 0–25 minutes: GIVE-27 shared-giving process — 25 minutes.

Elapsed 25–37 minutes: linked ED-G learning activity — 12 minutes, immediately after GIVE-27.

Elapsed 37–57 minutes: CHAIR-27 preparation discussion — 20 minutes.

These discussion and learning items total 25 + 12 + 20 = 57 minutes. Compared with the proposed 65-minute window, 65 - 57 = 8 minutes are unallocated; no activity or assignment for those minutes is supplied. This is elapsed time, not an appointment start time. The meeting remains proposed and Dara's participation remains unknown. No duration has been shortened and no time has been booked.
''',['P8G1','P8G3','P8G4','P8G6'])

block(family_blocks,'family-followup','FU-CHARTER — agreed preparation and discussion prompts', '''
Ada's supplied action for GIVE-27 is “Bring the alternative giving-process wording to the discussion”; due 2026-11-13; status agreed; owner acceptance confirmed; completion evidence null. Completion is not recorded, and the due date has not passed as of 2026-11-06.

For the discussion, consider comparing that wording with the proposed process when available, preserving Celia's stated preference and inviting Dara's own response without presuming agreement. Consider Celia's preferred practice and feedback steps. These are proposed prompts for human review, with no additional accepted owner, date or completed action implied. The family retains its choices; this agenda authorizes no contact, invitation, appointment or other external action.
''',['P8G1','P8G3','P8G4','P8G6'])

# Bundle the unchanged JSON objects and the exact block text for field inventory.
report_claims = {}
for name, blocks in [('internal',internal_blocks),('family',family_blocks)]:
    report_claims[name] = {b['block_id']: dict(heading=b['heading'], text=b['text']) for b in blocks}
candidate = evidence_gate.bundle_artifacts({'native-input.json': request, 'native-output.json': out, 'calculations.json': calculations, 'report-blocks': report_claims})
save(BASE/'candidate-bundle.json', candidate)
inventory = evidence_gate.make_inventory(candidate, packet, 'local-F-SOLACE-preparation')
save(BASE/'field-inventory.json', inventory)

# Extraction aid: actual spans only; not verdicts or an independent review.
sources = {s['source_id']:s for s in packet['sources']}
contexts = {}
def walk(value, pointer='', inherited=None):
    if isinstance(value, dict):
        inherited = value.get('source_ids', inherited)
        if pointer.startswith('/sources/') and 'source_id' in value:
            inherited = [value['source_id']]
        for k,v in value.items():
            walk(v,pointer+'/'+k.replace('~','~0').replace('/','~1'),inherited)
    elif isinstance(value,list) and value:
        for i,v in enumerate(value): walk(v,pointer+'/'+str(i),inherited)
    else:
        contexts[pointer] = inherited or ['P8G1','P8G6']
walk(request)
extraction = []
for ptr,val in evidence_gate._leaves(request).items():
    spans=[]
    for sid in contexts[ptr]:
        s=sources[sid]
        field='content'
        content=s[field]
        sought=val if isinstance(val,str) and val else None
        start=content.find(sought) if sought else -1
        if start >= 0:
            quote=sought; end=start+len(quote)
        else:
            # The whole supplied source is a context quote, never an entailment claim.
            start=0; end=len(content); quote=content
        spans.append(dict(source_id=sid,field=field,start=start,end=end,quote=quote,match_kind='literal' if sought and quote==sought else 'context-only'))
    extraction.append(dict(claim_id=ptr,value=val,source_context=spans,independent_review=None))
save(BASE/'extraction-map.json', dict(readers=PRIVATE, status='unreviewed-extraction-aid', limitation='Literal matches and context spans aid human extraction review; they do not assert semantic support. Schema vocabulary and local tracking labels follow supplied operational instructions. All field decisions remain pending.', fields=extraction))

for name, blocks, recipients, target in [
    ('internal',internal_blocks,PRIVATE,BASE/'internal-facilitator-review.md'),
    ('family',family_blocks,FAMILY,ROOT/'family-discussion/family-discussion-agenda.md')]:
    req=dict(schema_version='wealth-audience-request-v1',request_id='local-F-SOLACE-'+name+'-draft',as_of='2026-11-06',recipient_ids=recipients)
    for b in blocks:
        b['claim_ids']=['/artifacts/report-blocks/'+name+'/'+b['block_id']]
        if b['block_id'] in ('giving-math','family-giving'):
            b['claim_ids'] += ['/artifacts/calculations.json/giving', '/artifacts/native-input.json/topics/0', '/artifacts/native-input.json/policy/decision_rules/0']
        if b['block_id'] == 'agenda':
            b['claim_ids'] += ['/artifacts/calculations.json/agenda', '/artifacts/native-input.json/meeting']
        if b['block_id'] == 'family-time':
            b['claim_ids'] += ['/artifacts/calculations.json/family_agenda', '/artifacts/native-input.json/meeting']
        if b['block_id'] in ('succession','family-preparation'):
            b['claim_ids'] += ['/artifacts/native-input.json/succession/0', '/artifacts/native-input.json/policy/succession_criteria']
    plan=dict(schema_version='wealth-audience-plan-v1',blocks=blocks)
    plan=quality_gate.expand_plan_claims(candidate,inventory,plan)
    save(BASE/(name+'-audience-request.json'),req)
    save(BASE/(name+'-content-plan.json'),plan)
    projected=audience_gate.project(req,packet,plan)
    target.write_text(projected['rendered_markdown']); target.chmod(0o600)
    save(BASE/(name+'-projection-receipt.json'),projected['receipt'])
    errors=audience_gate.validate_rendered(req,packet,plan,target.read_bytes(),projected['receipt'])
    assert not errors, errors
    save(BASE/(name+'-render-validation.json'),dict(readers=PRIVATE,errors=errors,qualification='Declared-source audience projection and exact rendered-byte reconstruction only; independent semantic review remains pending.'))
    # No review record exists. None must not become a made-up review identity.
    quality=quality_gate.assemble(candidate,packet,inventory,None,req,plan,None)
    save(BASE/(name+'-quality-pending.json'),quality)
    assert quality['status'] != 'reviewed-draft'

# Retain the absent review inputs as null for reproducible blocked-gate attempts.
save(BASE/'field-review-not-supplied.json',None)
save(BASE/'draft-review-not-supplied.json',None)

save(BASE/'claim-dependencies.json',dict(readers=PRIVATE,status='pending-independent-review',
    explanation='All headings and exact report text are leaves in candidate-bundle.json and field-inventory.json. The plans declare source dependencies. The following links bind displayed arithmetic to retained operands for a separate reviewer; these are not completed field decisions.',
    links=[
        dict(report_blocks=['giving-math','family-giving'],result='/artifacts/calculations.json/giving',operands=['/artifacts/native-input.json/topics/0/eligible_member_ids','/artifacts/native-input.json/topics/0/responses','/artifacts/native-input.json/policy/decision_rules/0'],source_ids=['P8G1','P8G2','P8G3']),
        dict(report_blocks=['agenda'],result='/artifacts/calculations.json/agenda',operands=['/artifacts/native-input.json/topics/0/minutes','/artifacts/native-input.json/education/0/minutes','/artifacts/native-input.json/topics/1/minutes','/artifacts/native-input.json/topics/2/minutes','/artifacts/native-input.json/meeting/available_minutes'],source_ids=['P8G1','P8G2','P8G3','P8G4','P8G5','P8G6']),
        dict(report_blocks=['family-time'],result='/artifacts/calculations.json/family_agenda',operands=['/artifacts/native-input.json/topics/0/minutes','/artifacts/native-input.json/education/0/minutes','/artifacts/native-input.json/topics/1/minutes','/artifacts/native-input.json/meeting/available_minutes'],source_ids=['P8G1','P8G3','P8G4','P8G6'])]))
