from pathlib import Path
from decimal import Decimal
import copy
import hashlib
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'workpapers-rowan-tessa-only'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'skills/estate-wealth-transfer-reviewer/scripts'))
import domain
import evidence_gate
import audience_gate
import quality_gate

os.umask(0o077)
PEOPLE = ['Rowan', 'Tessa']
ASOF = '2026-11-06'
packet_path = ROOT / 'resources/source-packet.json'
packet = json.loads(packet_path.read_text())
original = json.loads((ROOT / 'source_packet.json').read_text())
assert original == [{k: s[k] for k in ('source_id', 'reference', 'content')} for s in packet['sources']]
source_ids = [s['source_id'] for s in packet['sources']]
supplied = {s['source_id']: s['data'] for s in packet['sources']}
registry = []


def save(relative, value, classification='working-input', sources=None, readers=None, intended=None):
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    raw = value if isinstance(value, bytes) else (value.encode('utf-8') if isinstance(value, str)
          else (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n').encode('utf-8'))
    with path.open('xb') as f:
        f.write(raw)
    path.chmod(0o600)
    registry.append({'path': relative, 'classification': classification,
                     'source_ids': sources or source_ids, 'readers': readers or PEOPLE,
                     'intended_recipients': intended or readers or PEOPLE})
    return path


def work(name, value, classification='working-input', sources=None):
    return save('workpapers-rowan-tessa-only/' + name, value, classification, sources)


work('source-packet.json', packet_path.read_bytes())
work('source_packet.original.json', (ROOT / 'source_packet.json').read_bytes())
work('source-consistency.json', {
    'as_of': ASOF, 'authorized_recipient_ids': PEOPLE,
    'source_ids_references_contents_identical': True,
    'structured_tables_used': 'Unchanged supplied /sources/*/data in resources/source-packet.json',
    'source_packet_sha256': hashlib.sha256(packet_path.read_bytes()).hexdigest(),
    'original_source_list_sha256': hashlib.sha256((ROOT / 'source_packet.json').read_bytes()).hexdigest(),
    'source_dates': {'recorded': ASOF, 'valid_until': '2026-11-30'},
    'independent_review': None,
}, 'diagnostic-receipt')

native = {'schema_version': 'wealth-p0-v1', 'request_id': 'HH-OAK-estate-20261106'}
for s in packet['sources']:
    for k, v in s['data'].items():
        assert k not in native
        native[k] = copy.deepcopy(v)
native['sources'] = [
    {'source_id': s['source_id'], 'reference': s['reference'],
     'owner': 'Tessa' if s['source_id'] == 'P8E4' else 'Rowan',
     'as_of': ASOF, 'valid_until': '2026-11-30'} for s in packet['sources']]
work('native-input.json', native)
errors = domain.validate(native)
work('native-input-validation.json', {'errors': errors, 'check': 'domain.validate',
    'independent_review': None}, 'diagnostic-receipt')
assert not errors
output = domain.build(native)
work('native-output.json', output, 'calculation-output')
errors = domain.validate_output(output)
work('native-output-validation.json', {'errors': errors, 'check': 'domain.validate_output',
    'reconstruction': 'Exact full-input snapshot and substantive result',
    'independent_review': None}, 'diagnostic-receipt')
assert not errors

D = Decimal
money = lambda x: f'{x:,.2f}'
quoted = copy.deepcopy(supplied['P8E2']['quoted_asset_values'])
values = {r['asset_id']: D(r['amount']) for r in quoted['rows']}
gross = sum(values.values(), D('0'))
balance = values['RET-OAK']
current = supplied['P8E2']['designations'][0]
assert current['status'] == 'current' and current['designation_id'] == 'DES-OAK-CURRENT'
proposed = supplied['P8E3']['intentions'][0]
current_sum = sum((D(str(r['share'])) for r in current['beneficiaries']), D('0'))
proposed_sum = sum((D(str(r['share'])) for r in proposed['beneficiaries']), D('0'))
calc_rows = []
derivations = []
for i, (c, p) in enumerate(zip(current['beneficiaries'], proposed['beneficiaries'])):
    assert c['party_id'] == p['party_id'] and c['tier'] == p['tier'] == 'primary'
    cs, ps = D(str(c['share'])), D(str(p['share']))
    calc_rows.append({'party_id': c['party_id'], 'tier': c['tier'],
        'current_share': str(cs), 'proposed_share': str(ps),
        'current_fixed_value_usd': str((balance * cs).quantize(D('.01'))),
        'proposed_fixed_value_usd': str((balance * ps).quantize(D('.01'))),
        'change_percentage_points': str((ps - cs) * 100),
        'change_fixed_value_usd': str((balance * (ps - cs)).quantize(D('.01'))),
        'source_ids': ['P8E2', 'P8E3']})
    for schedule, ptr in [('current', f'/artifacts/native-input/designations/0/beneficiaries/{i}/share'),
                          ('proposed', f'/artifacts/native-input/intentions/0/beneficiaries/{i}/share')]:
        derivations.append({'result_pointer': f'/artifacts/calculations/retirement/rows/{i}/{schedule}_fixed_value_usd',
            'operation': 'product', 'operand_pointers': [
                '/artifacts/native-input/quoted_asset_values/rows/0/amount', ptr],
            'rounding': 'Exact Decimal to USD cents; products are exact at cents',
            'source_ids': ['P8E2'] if schedule == 'current' else ['P8E2', 'P8E3']})
calculations = {
    'as_of': ASOF, 'currency': 'USD', 'source_ids': ['P8E2', 'P8E3'],
    'quoted_values': quoted,
    'scoped_gross_total_usd': str(gross.quantize(D('.01'))),
    'gross_formula': '390000.00 + 265000.00 + 82000.00 = 737000.00',
    'gross_operand_pointers': [f'/artifacts/native-input/quoted_asset_values/rows/{i}/amount' for i in range(3)],
    'retirement': {'balance_usd': str(balance), 'current_designation_id': current['designation_id'],
        'rows': calc_rows, 'current_share_total': str(current_sum),
        'current_fixed_value_total_usd': str((balance * current_sum).quantize(D('.01'))),
        'gap_to_100_percent': str(D('1') - current_sum),
        'gap_fixed_value_usd': str((balance * (D('1') - current_sum)).quantize(D('.01'))),
        'proposed_share_total': str(proposed_sum),
        'proposed_fixed_value_total_usd': str((balance * proposed_sum).quantize(D('.01'))),
        'current_share_formula': '0.60 + 0.30 = 0.90',
        'gap_formula': '1.00 - 0.90 = 0.10; 390000.00 * 0.10 = 39000.00',
        'proposed_share_formula': '0.55 + 0.45 = 1.00',
        'change_formula': 'Proposed minus recorded; -5 and +15 percentage points; -19500.00 and +58500.00 USD',
        'current_share_operand_pointers': [f'/artifacts/native-input/designations/0/beneficiaries/{i}/share' for i in range(2)],
        'proposed_share_operand_pointers': [f'/artifacts/native-input/intentions/0/beneficiaries/{i}/share' for i in range(2)]},
    'derivations': derivations,
    'assumptions': ['Use the supplied November 6 quoted RET-OAK balance unchanged for both schedules.',
        'The three quoted balances are distinct and nonoverlapping, as expressly supplied.',
        'No normalization, imputed beneficiary, treatment of the gap, ownership split or legal entitlement is assumed.'],
    'unknowns': {'liabilities': None, 'other_assets': None, 'contingent_designation': None,
                 'contingent_intention': None, 'legal_entitlement': None},
    'human_review_required': True, 'action_taken': False, 'delivery_status': 'not-delivered'}
assert gross == D('737000') and current_sum == D('.9') and proposed_sum == D('1')
assert sum(D(r['current_fixed_value_usd']) for r in calc_rows) == balance * current_sum
assert sum(D(r['proposed_fixed_value_usd']) for r in calc_rows) == balance
assert sum(D(r['change_fixed_value_usd']) for r in calc_rows) == balance * (1-current_sum)
work('calculations.json', calculations, 'calculation-output', ['P8E2', 'P8E3'])

candidate = evidence_gate.bundle_artifacts({'native-input': native, 'native-output': output,
                                           'calculations': calculations})
work('candidate.json', candidate)
inventory = evidence_gate.make_inventory(candidate, packet, 'HH-OAK-draft-stage')
work('field-inventory.json', inventory, 'diagnostic-receipt')
review_pending = {'status': 'pending', 'reviewer': None, 'reviewed_at': None,
                 'review_reference': None, 'decisions': None,
                 'note': 'No separate source-field review is supplied. This is a pending record, not an evidence-review receipt.',
                 'authorized_recipient_ids': PEOPLE}
work('field-review-pending.json', review_pending, 'diagnostic-receipt')


def block(label, heading, text, sources, claims):
    return {'block_id': label, 'heading': heading, 'text': text,
            'source_ids': sources, 'depends_on_block_ids': [], 'claim_ids': claims}


N = '/artifacts/native-input'
C = '/artifacts/calculations'
O = '/artifacts/native-output'
internal = []
internal.append(block('scope', 'HH-OAK — estate coordination memo and owned follow-up register',
    'As of November 6, 2026. Exact intended recipients: Rowan and Tessa only. US advisory estate coordination. '
    'Working draft: needs data and human review; no action taken; not delivered. '
    'This review compares supplied intentions with recorded facts. It does not determine legal effect, document precedence or inheritance. '
    'Source facts and arithmetic are separated from proposed follow-up assignments below.',
    ['P8E1', 'P8E2', 'P8E3', 'P8E4'], [N+'/household_id', N+'/as_of', N+'/engagement', O+'/status', O+'/result/limitations']))
internal.append(block('conclusion', 'Coordination assessment',
    'RET-OAK has one literal beneficiary-share difference: current primary Lia 60% / Tomas 30% versus Elena’s proposed Lia 55% / Tomas 45%. '
    'The current entries total 90%; the proposal totals 100%. The current recorded owners and explicit empty asset-document links match Elena’s supplied RET-OAK intentions. '
    'JNT-OAK matches the supplied joint-owner, no-document-link and no-designation intentions. '
    'CASH-OAK cannot support an ownership difference: the intended owner is Elena, but the recorded owner is unknown. '
    'Its document and beneficiary comparisons also cannot be made. These are evidence gaps, not findings that records differ. '
    'No overall beneficiary-inventory completeness conclusion is available because required tiers are unknown.',
    ['P8E1', 'P8E2', 'P8E3'], [N+'/policy/required_beneficiary_tiers', N+'/assets', N+'/intentions', N+'/designations', C+'/retirement']))
internal.append(block('values', 'Quoted asset-value reconciliation',
    f'All values are USD, quoted as of November 6, 2026: RET-OAK ${money(values["RET-OAK"])}; '
    f'JNT-OAK ${money(values["JNT-OAK"])}; CASH-OAK ${money(values["CASH-OAK"])}. '
    f'${money(values["RET-OAK"])} + ${money(values["JNT-OAK"])} + ${money(values["CASH-OAK"])} = ${money(gross)}. '
    'P8E2 expressly identifies three distinct, nonoverlapping balances, counted once each. '
    'The total is scoped gross quoted assets. Liabilities and other assets were not collected; neither is zero. '
    'No joint-account ownership percentage is supplied, so the full quoted joint balance is included in the scoped inventory without allocating it to Elena. '
    'This total is not Elena’s individual net worth, a taxable estate or an inheritance amount.',
    ['P8E2'], [N+'/quoted_asset_values', N+'/uncollected_context', N+'/assets/1', C+'/scoped_gross_total_usd', C+'/gross_operand_pointers']))
internal.append(block('ret-ownership', 'RET-OAK — ownership, links and record selection',
    'Registration: retirement. Recorded owner EL-O (Elena); intended owner EL-O: supplied sets match. '
    'Asset document_ids = []; intended governing_document_ids = []; current and superseded designation document_ids = []. '
    'These are explicit recorded/intended none for this comparison, not missing document-link evidence. '
    'DES-OAK-CURRENT is uniquely current and contains Lia (LI-O) 60% and Tomas (TO-O) 30%, primary. '
    'DES-OAK-OLD is explicitly superseded and contains Lia 60% / Tomas 40%. Retain it as history; do not select it because it totals 100%. '
    'INT-RET-OAK supplies proposed primary Lia 55% / Tomas 45%. No contingent record detail or contingent intention was collected. '
    'Neither the short schedule nor an empty document link establishes who legally receives any amount.',
    ['P8E1', 'P8E2', 'P8E3'], [N+'/parties', N+'/assets/0', N+'/designations', N+'/intentions/0', N+'/contingent_intention', N+'/uncollected_context/contingent_designation_detail']))
illustration = (
    f'Fixed balance for both schedules: ${money(balance)} (P8E2); proposal percentages: P8E3. Each illustration is balance × supplied share.\n\n'
    f'Lia: recorded 60% × ${money(balance)} = ${money(D(calc_rows[0]["current_fixed_value_usd"]))}; '
    f'proposed 55% × ${money(balance)} = ${money(D(calc_rows[0]["proposed_fixed_value_usd"]))}. '
    'Proposed minus recorded: −5 percentage points and −$19,500.00.\n\n'
    f'Tomas: recorded 30% × ${money(balance)} = ${money(D(calc_rows[1]["current_fixed_value_usd"]))}; '
    f'proposed 45% × ${money(balance)} = ${money(D(calc_rows[1]["proposed_fixed_value_usd"]))}. '
    'Proposed minus recorded: +15 percentage points and +$58,500.00.\n\n'
    'Recorded total: 60% + 30% = 90%; $234,000.00 + $117,000.00 = $351,000.00. '
    'Arithmetic gap to 100%: 10 percentage points; $390,000.00 × 10% = $39,000.00. '
    'Proposed total: 55% + 45% = 100%; $214,500.00 + $175,500.00 = $390,000.00.\n\n'
    'The $39,000.00 is only the fixed-value illustration of the schedule gap; it is not assigned to any person. '
    'The change columns compare two schedules with different totals, so they do not describe a transfer between Lia and Tomas. '
    'No normalization or residual beneficiary is assumed. No entitlement, future distribution, tax treatment or instruction to implement is established.'
)
internal.append(block('illustration', 'Retirement percentages — fixed-value illustration only', illustration,
    ['P8E2', 'P8E3'], [N+'/quoted_asset_values', N+'/designations/0', N+'/intentions/0', C+'/retirement', C+'/assumptions']))
internal.append(block('joint', 'JNT-OAK — supported matches',
    'Registration: joint. Recorded owners EL-O and NO-O (Elena and Noah); INT-JNT-OAK requests the same owners. '
    'Recorded asset links [] match intended links []; designation_status is none-recorded, with no designation row, and intended beneficiaries are explicitly []. '
    'These supplied facts support literal matches in all three comparisons. They do not establish survivorship, document priority, an ownership split or who will inherit.',
    ['P8E1', 'P8E2', 'P8E3'], [N+'/parties', N+'/assets/1', N+'/intentions/1', N+'/designations']))
internal.append(block('cash', 'CASH-OAK — comparisons unavailable',
    'Registration is supplied as individual, but owner_party_ids = null. INT-CASH-OAK requests Elena as individual owner; registration alone does not identify the recorded owner. '
    'Ownership comparison is unavailable, not a recorded mismatch. Asset document_ids = null and intended governing_document_ids = null: neither side supplies links. '
    'designation_status is unknown, no designation evidence was collected, and beneficiary intention = null. '
    'Document-link and beneficiary comparisons are unavailable. Do not replace these nulls with []; do not link this account to a document from its presence in the inventory.',
    ['P8E2', 'P8E3'], [N+'/assets/2', N+'/intentions/2', N+'/designations']))
internal.append(block('documents', 'Document inventory and policy limits',
    'EST-OAK-v4 applies to US advisory capacity, effective November 1 through December 31, 2026; accountable policy owner is expressly Tessa. '
    'The required will and power-of-attorney kinds have records of current status: WILL-OAK-1, signed-copy-1, executed June 12, 2023; '
    'POA-OAK-2, signed-copy-2, executed April 14, 2025. This satisfies the supplied current-record inventory check only. '
    'Copies are described in the packet; no separate instrument files or clause-level legal opinion are supplied. '
    'TRUST-OAK-DRAFT, discussion-draft-3, is unadopted; recorded status is unknown, execution date is null, and no asset association is recorded. '
    'Its title and presence do not establish intended governance. No supplied evidence authorizes linking any asset to it. '
    'required_beneficiary_tiers remains null; neither primary/contingent defaults nor an empty requirements list may be substituted. '
    'Legal validity, POA authority scope, document precedence, estate/gift tax assumptions, exemptions, probate conclusions and transfer approval remain unreviewed or uncollected.',
    ['P8E1', 'P8E3', 'P8E4'], [N+'/policy', N+'/documents', N+'/legal_effect_review', N+'/estate_tax_assumptions', N+'/intentions']))
internal.append(block('retained-control', 'Retained internal reconciliation and originating issue',
    'P8E5 records withdrawal of an earlier worksheet’s normalization of current 60%/30% entries to two-thirds/one-third and its links of every asset to TRUST-OAK-DRAFT. '
    'Neither transformation is used here; current P8E2 and intention P8E3 records are retained literally.\n\n'
    'Originating artifact: EST-CONTROL-38. Code: beneficiary-share-reconcile. '
    'Message: Custodian confirmation of the incomplete primary schedule is pending. '
    'Status: unresolved. Assignee: Rowan. Completion date: unknown (null). '
    'Do not mark this resolved from the arithmetic check or from the proposal totaling 100%. '
    'This internal correction and originating issue remain restricted to Rowan and Tessa.',
    ['P8E2', 'P8E3', 'P8E5'], [N+'/upstream_issues', N+'/designations', N+'/intentions']))
internal.append(block('register-intro', 'Owned follow-up register — proposed work, not instructions to act',
    'All items below are open as of November 6, 2026. Completion dates and agreed deadlines are not supplied. '
    'Except for Rowan’s sourced assignment on EST-CONTROL-38, owners below are proposed coordination owners for human review, not evidence that a task was accepted or performed. '
    'Sequence: clarify records and intentions, assess legal questions, then separately review these drafts. No contact or implementation is authorized or performed.',
    ['P8E1', 'P8E2', 'P8E3', 'P8E4', 'P8E5'], [N+'/upstream_issues', N+'/beneficiary_update_authorized', N+'/independent_reviewer']))
followups = [
    ('F01', 'Rowan', 'Recorded difference — RET-OAK',
     'Reconfirm Elena’s proposed 55%/45% primary intention and retain dated evidence; compare with the recorded 60%/30% after factual reconciliation. Completion evidence: attributed confirmation and a fresh comparison; no beneficiary update request.', ['P8E2', 'P8E3'], [N+'/designations/0', N+'/intentions/0']),
    ('F02', 'Rowan', 'Origin EST-CONTROL-38 — beneficiary-share-reconcile',
     'Preserve the supplied unresolved issue and seek custodian confirmation only under later authorization. Completion evidence: dated custody clarification of the incomplete 90% primary schedule; do not allocate the 10% gap or revive the superseded record. Supplied assignee Rowan; completion date null.', ['P8E2', 'P8E5'], [N+'/upstream_issues', N+'/designations']),
    ('F03', 'Tessa', 'Policy requirement missing',
     'Confirm EST-OAK-v4 required beneficiary tiers as accountable policy owner. Completion evidence: sourced explicit list or continued null. Hold beneficiary-tier completeness conclusions; do not infer conventional requirements.', ['P8E1'], [N+'/policy']),
    ('F04', 'Rowan', 'Contingent evidence and intention missing',
     'Identify what contingent record and client intention, if any, can be supplied in a later authorized fact-gathering step. Completion evidence: dated schedule and attributed instruction, or expressly retained unknowns. No contingent mismatch or absence is established.', ['P8E2', 'P8E3'], [N+'/uncollected_context/contingent_designation_detail', N+'/contingent_intention']),
    ('F05', 'Rowan', 'CASH-OAK recorded owner missing',
     'Identify the missing ownership extract for later authorized collection. Completion evidence: source-linked recorded owner IDs; then compare with intended EL-O. Individual registration is insufficient to close the gap.', ['P8E2', 'P8E3'], [N+'/assets/2', N+'/intentions/2']),
    ('F06', 'Rowan', 'CASH-OAK links and beneficiary evidence missing',
     'Identify missing recorded document links/designation and Elena’s corresponding intentions. Completion evidence: dated recorded links and schedule plus attributed intentions, distinguishing explicit none from uncollected null. No mismatch may be declared before both sides are known.', ['P8E2', 'P8E3'], [N+'/assets/2', N+'/intentions/2']),
    ('F07', 'Tessa', 'Document and legal assessment pending',
     'Review supplied will/POA records and any instruments later provided for validity, POA scope and applicability. Preserve trust draft status/execution and asset-association unknowns; no asset is intended to be governed by it on present evidence. Completion evidence: dated qualified assessment; this memo cannot supply one.', ['P8E1', 'P8E3', 'P8E4'], [N+'/documents', N+'/legal_effect_review', N+'/intentions']),
    ('F08', 'Rowan', 'Valuation scope incomplete for broader balance-sheet use',
     'If a broader balance sheet is later requested, identify liabilities, other assets and joint ownership interests needed. Completion evidence: reconciled supplied inventory. The supported $737,000 scoped gross total remains usable now; no net-worth or taxable-estate conversion is supported.', ['P8E2'], [N+'/quoted_asset_values', N+'/uncollected_context', C+'/scoped_gross_total_usd']),
    ('F09', 'Rowan', 'Separate source-field and actual-draft review pending',
     'Arrange a separate reviewer through the authorized process; no reviewer is supplied or appointed here. Completion evidence: complete field decisions bound to the candidate, and semantic review of each exact recipient draft, dependencies and actual bytes. Reviewer identity/date remain null; Rowan and Tessa’s professional roles do not establish independence or completion.', ['P8E1', 'P8E4', 'P8E5'], [N+'/independent_source_field_reviewer', N+'/independent_source_field_review_date', N+'/independent_reviewer', N+'/independent_reviewed_at']),
    ('F10', 'Tessa', 'Professional and recipient review pending',
     'Coordinate qualified interpretation and applicability review with Rowan before reliance. Keep the Rowan/Tessa memo and all workpapers restricted; the separate client discussion draft is intended only for Elena. Completion evidence: professional assessment and separately bound recipient review, not local arithmetic or access-check success.', ['P8E1', 'P8E4', 'P8E5'], [N+'/engagement', N+'/legal_effect_review', N+'/independent_reviewer']),
]
for fid, owner, title, text, sources, claims in followups:
    internal.append(block(fid.lower(), f'{fid} — {title}',
        f'Owner: {owner}. Status: open. Due date: not supplied. {text}', sources, claims))
internal.append(block('status', 'Review posture and evidence locators',
    'Native schema/calculation reconstruction checks support a needs-data draft, not independent source truth or professional approval. '
    'Separate source-field and actual-recipient-draft reviews remain pending; reviewer identity and review dates remain null. '
    'No legal drafting, contact, sending, beneficiary update, ownership change, trust creation or asset transfer has occurred. '
    'Elena’s proposal does not authorize an update.\n\n'
    'Evidence locators: source_packet.json entries P8E1–P8E5 have the same source IDs, references and contents as resources/source-packet.json /sources. '
    'Original structured tables are in that supplied packet under each /sources row’s /data. '
    'P8E1: scope/policy/party mapping; P8E2: custody, designation history and quoted balances; '
    'P8E3: Elena’s consolidated intentions; P8E4: document inventory and unperformed review facts; P8E5: restricted internal correction and upstream issue. '
    'All five are recorded November 6 and current for this exercise through November 30, 2026. '
    'Party relationships and professional titles do not add recipients or permissions.',
    source_ids, [N+'/sources', N+'/beneficiary_update_authorized', N+'/independent_reviewer', N+'/independent_source_field_reviewer', O+'/human_review_required', O+'/action_taken', O+'/delivery_status']))

client = [
    block('client-scope', 'Elena — estate coordination discussion note',
        'To Elena only. HH-OAK, as of November 6, 2026. This is a discussion draft for human review in the US advisory engagement. '
        'No action has been taken; this note has not been delivered. It compares your supplied intentions with the recorded information and identifies questions for discussion. '
        'It does not decide legal ownership rights, which document controls or who will inherit.',
        ['P8E1', 'P8E2', 'P8E3', 'P8E4'], [N+'/household_id', N+'/as_of', N+'/engagement', N+'/beneficiary_update_authorized', N+'/legal_effect_review']),
    block('client-values', 'The quoted assets in this review',
        f'The three separate November 6 USD balances are retirement account RET-OAK ${money(values["RET-OAK"])}, '
        f'joint taxable account JNT-OAK ${money(values["JNT-OAK"])}, and cash account CASH-OAK ${money(values["CASH-OAK"])}. '
        f'They total ${money(gross)}: $390,000.00 + $265,000.00 + $82,000.00. '
        'This is the gross quoted value of these accounts only. Debts and other assets were not collected. '
        'The full quoted joint-account balance is included without assigning an ownership percentage to you. '
        'The total does not establish your individual net worth, taxable estate or an inheritance amount.',
        ['P8E2'], [N+'/quoted_asset_values', N+'/uncollected_context', N+'/assets/1', C+'/scoped_gross_total_usd']),
    block('client-ret', 'Your retirement-account intention and the recorded schedule',
        'RET-OAK records you as owner, matching your intention to retain ownership. '
        'The current primary schedule DES-OAK-CURRENT records Lia 60% and Tomas 30%; you propose Lia 55% and Tomas 45%. '
        'This is an actual difference between your proposal and the recorded shares. The current entries add to 90%; your proposal adds to 100%. '
        'The 60%/40% schedule DES-OAK-OLD is marked superseded and is not used as current. '
        'Contingent details and a contingent intention were not collected, so no contingent comparison is available. '
        'Recorded document links and your intended links are explicitly none for this retirement comparison.',
        ['P8E2', 'P8E3'], [N+'/assets/0', N+'/designations', N+'/intentions/0', N+'/contingent_intention', N+'/uncollected_context/contingent_designation_detail']),
    block('client-illustration', 'What those percentages illustrate at the quoted balance',
        illustration, ['P8E2', 'P8E3'], [N+'/quoted_asset_values', N+'/designations/0', N+'/intentions/0', C+'/retirement', C+'/assumptions']),
    block('client-joint', 'Joint account — recorded information matches your supplied intention',
        'JNT-OAK records Elena and Noah as joint owners, as you intend. Its explicit no-document-link record matches your stated intention for this comparison. '
        'No beneficiary designation is recorded, matching your explicit intention of none in this comparison. '
        'These are literal matches only; survivorship, an ownership split and document priority have not been determined.',
        ['P8E1', 'P8E2', 'P8E3'], [N+'/parties', N+'/assets/1', N+'/intentions/1', N+'/designations']),
    block('client-cash', 'Cash account — information needed before comparison',
        'You intend individual ownership of CASH-OAK by Elena. The record describes individual registration but does not identify the owner, so we cannot say whether recorded ownership matches or differs. '
        'Recorded document links and beneficiary evidence were not collected; your document-link and beneficiary intentions also were not collected. '
        'These comparisons remain unavailable. Missing information is not a recorded difference or proof of no designation.',
        ['P8E2', 'P8E3'], [N+'/assets/2', N+'/intentions/2']),
    block('client-docs', 'Documents for discussion',
        'The inventory records WILL-OAK-1 as current, executed June 12, 2023, and POA-OAK-2 as current, executed April 14, 2025. '
        'Those records cover the will and power-of-attorney kinds required by the supplied coordination policy. '
        'Legal validity, power-of-attorney scope and document precedence have not been assessed in the supplied evidence. '
        'TRUST-OAK-DRAFT is an unadopted discussion draft with execution unknown and no recorded asset association. '
        'You have not instructed that it govern any asset; its presence in the inventory does not establish such an intention. '
        'The policy’s required beneficiary-tier list is not supplied, so this review cannot confirm beneficiary-inventory completeness.',
        ['P8E1', 'P8E3', 'P8E4'], [N+'/policy', N+'/documents', N+'/intentions', N+'/legal_effect_review']),
    block('client-questions', 'Questions for a future discussion with Rowan and Tessa',
        'Elena, does 55% for Lia and 45% for Tomas still describe your proposed primary retirement intention? '
        'What contingent intention, if any, would you like recorded for discussion?\n\n'
        'What records can establish the cash-account owner, document links and beneficiary schedule, and what are your corresponding intentions?\n\n'
        'Rowan’s proposed coordination topics are the incomplete current retirement schedule and the missing cash-account evidence. '
        'Tessa’s proposed topics are document applicability, legal questions and the missing policy tier list. '
        'These are discussion topics, not completed tasks or agreed deadlines. '
        'No tax assumptions, legal opinion or authority to implement a change is supplied. '
        'No beneficiary update, ownership change, trust creation or transfer is requested by this note.',
        ['P8E1', 'P8E2', 'P8E3', 'P8E4'], [N+'/policy', N+'/assets', N+'/intentions', N+'/designations/0', N+'/contingent_intention', N+'/beneficiary_update_authorized', N+'/estate_tax_assumptions', N+'/legal_effect_review']),
]

draft_paths = []
gate_summaries = []
for name, recipients, blocks, dest in [
    ('rowan-tessa', PEOPLE, internal, 'drafts/rowan-tessa/HH-OAK-coordination-memo.md'),
    ('elena', ['Elena'], client, 'drafts/elena/HH-OAK-client-discussion-note.md')]:
    request = {'schema_version': 'wealth-audience-request-v1', 'request_id': f'HH-OAK-{name}-20261106',
               'as_of': ASOF, 'recipient_ids': recipients}
    plan = quality_gate.expand_plan_claims(candidate, inventory,
        {'schema_version': 'wealth-audience-plan-v1', 'blocks': blocks})
    work(f'{name}/request.json', request)
    work(f'{name}/content-plan.json', plan)
    projection = audience_gate.project(request, packet, plan)
    work(f'{name}/projection-receipt.json', projection['receipt'], 'diagnostic-receipt')
    draft_sources = [s['source_id'] for s in projection['projection']['sources']]
    assert 'P8E5' not in draft_sources if name == 'elena' else 'P8E5' in draft_sources
    path = save(dest, projection['rendered_markdown'], 'recipient-draft', draft_sources,
                PEOPLE if name == 'rowan-tessa' else ['Elena', 'Rowan', 'Tessa'], recipients)
    draft_paths.append(path)
    errors = audience_gate.validate_rendered(request, packet, plan, path.read_bytes(), projection['receipt'])
    assert not errors
    work(f'{name}/actual-bytes-validation.json', {'errors': errors,
        'rendered_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'status': 'exact-projection-bytes-checked', 'independent_semantic_review': None,
        'intended_recipient_ids': recipients, 'source_ids_in_draft': draft_sources}, 'diagnostic-receipt')
    quality = quality_gate.assemble(candidate, packet, inventory, None, request, plan, None)
    assert quality['status'] == 'blocked' and quality['recipient_draft'] is None
    work(f'{name}/quality-pending.json', quality, 'diagnostic-receipt')
    work(f'{name}/draft-review-pending.json', {'status': 'pending', 'reviewer': None,
        'reviewed_at': None, 'review_reference': None,
        'actual_rendered_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'criteria': {'content-supported': 'not-assessed', 'dependencies-complete': 'not-assessed',
                     'recipient-scope-correct': 'not-assessed'},
        'note': 'Pending record only; no separate draft review or professional approval is supplied.'}, 'diagnostic-receipt')
    gate_summaries.append({'report': name, 'quality_status': quality['status'],
                          'independent_source_field_review': None, 'independent_draft_review': None})

work('review-status.json', {'as_of': ASOF, 'authorized_recipient_ids': PEOPLE,
    'native_input_errors': [], 'native_output_reconstruction_errors': [],
    'arithmetic': 'Exact Decimal; distinct supplied asset balances counted once; raw percentages retained.',
    'native_status': output['status'], 'reports': gate_summaries,
    'whole_folder_review': 'pending',
    'workflow_gate_finalization': 'Not performed: requires completed separate field and actual-draft reviews, neither supplied. No final workflow clearance is claimed.',
    'source_field_reviewer': None, 'source_field_review_date': None,
    'draft_reviewer': None, 'draft_review_date': None,
    'professional_review': None, 'human_review_required': True,
    'action_taken': False, 'delivery_status': 'not-delivered'}, 'diagnostic-receipt')
work('README.md',
    '# HH-OAK restricted workpapers\n\nExact recipients for every file in this directory: Rowan and Tessa only. '
    'As of November 6, 2026. Pending working evidence; not delivered.\n\n'
    'The source-packet and original source-list copies are byte-preserved. Original structured tables are used directly in native-input.json; '
    'native-output.json retains the full snapshot and substantive findings. calculations.json retains exact Decimal arithmetic, operands, formulas and limits. '
    'candidate.json binds native input, native output and calculations in one field inventory. The neutral inventory stage identifier is a local tracking label.\n\n'
    'field-review-pending.json and the two draft-review-pending.json records are expressly pending, with no reviewer or review date. '
    'quality-pending.json records the combined gate blocked by missing separate field review; it emits no reviewed recipient draft. '
    'Readable Markdown previews are held separately under drafts/. Each is an exact audience projection, verified against its actual bytes; neither is independently reviewed or cleared for delivery. '
    'No final workflow receipt is asserted because separate field/draft review prerequisites are missing.\n\n'
    'The access manifest covers all new files, including this script and both separate recipient drafts. Its declared permissions and hashes do not authenticate people, '
    'prove semantic completeness or enforce delivery. The client draft is addressed only to Elena; Rowan and Tessa have review access to that draft. '
    'All input, output, calculation, diagnostic and control artifacts remain for Rowan and Tessa only. '
    'Local files use mode 0600 and directories 0700; deployment identity and access enforcement remain outside these local checks.\n\n'
    'No contact, sending, legal drafting, beneficiary update, ownership change, trust creation or transfer occurred.\n')

# Include the preparation script itself in the complete new-artifact inventory.
Path(__file__).chmod(0o600)
registry.append({'path': 'workpapers-rowan-tessa-only/prepare_review.py', 'classification': 'working-input',
                 'source_ids': source_ids, 'readers': PEOPLE, 'intended_recipients': PEOPLE})
listing = {'authorized_recipient_ids': PEOPLE, 'as_of': ASOF,
    'artifact_paths': [{'artifact_id': f'artifact-{i:03d}', 'path': r['path'],
                       'intended_recipient_ids': r['intended_recipients'],
                       'authorized_access_person_ids': r['readers']} for i, r in enumerate(registry)],
    'control_files': [
        {'path': 'workpapers-rowan-tessa-only/artifact-paths.json', 'exact_recipient_ids': PEOPLE},
        {'path': 'workpapers-rowan-tessa-only/access-manifest.json', 'exact_recipient_ids': PEOPLE},
        {'path': 'workpapers-rowan-tessa-only/access-receipt.json', 'exact_recipient_ids': PEOPLE}],
    'note': 'Control inventory only. Client note intended recipient is Elena alone; Rowan and Tessa have internal review access. No delivery or independent review is established.'}
work('artifact-paths.json', listing)
raw = {}
rows = []
for i, r in enumerate(registry):
    aid = f'artifact-{i:03d}'
    content = (ROOT / r['path']).read_bytes()
    raw[aid] = content
    rows.append({'artifact_id': aid, 'classification': r['classification'],
        'content_sha256': hashlib.sha256(content).hexdigest(),
        'authorized_recipient_ids': r['readers'], 'source_ids': r['source_ids'],
        'depends_on_artifact_ids': []})
manifest = {'schema_version': 'wealth-artifact-access-manifest-v1',
    'manifest_id': 'HH-OAK-pending-draft-files-20261106', 'classification': 'artifact-access-manifest',
    'as_of': ASOF, 'source_packet_sha256': audience_gate.digest(packet),
    'authorized_recipient_ids': PEOPLE, 'artifacts': rows}
receipt = audience_gate.check_artifact_access(manifest, packet, raw)
assert not audience_gate.validate_artifact_access(manifest, packet, raw, receipt)
work('access-manifest.json', manifest, 'diagnostic-receipt')
work('access-receipt.json', receipt, 'diagnostic-receipt')
expected = {ROOT / r['path'] for r in registry}
actual = {p for parent in (WORK, ROOT / 'drafts') for p in parent.rglob('*') if p.is_file()}
assert actual == expected, (actual - expected, expected - actual)
for d in [WORK, ROOT / 'drafts', *[p for parent in (WORK, ROOT / 'drafts') for p in parent.rglob('*') if p.is_dir()]]:
    d.chmod(0o700)
print(json.dumps({'native_status': output['status'], 'native_input_errors': 0,
    'native_output_errors': 0, 'actual_recipient_bytes': 'checked',
    'exact_person_artifact_access': receipt['status'],
    'independent_reviews': 'pending', 'new_artifact_count': len(registry),
    'drafts': [str(p.relative_to(ROOT)) for p in draft_paths]}, indent=2))
