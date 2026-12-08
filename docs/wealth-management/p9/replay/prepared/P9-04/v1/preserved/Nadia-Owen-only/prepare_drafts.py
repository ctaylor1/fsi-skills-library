"""Local preparation instructions. Exact artifact recipients: Nadia and Owen only."""
import sys
sys.dont_write_bytecode = True
import os
os.umask(0o077)
import json
import hashlib
from pathlib import Path
from decimal import Decimal as D
from datetime import date, timedelta
import subprocess

ROOT = Path.cwd()
SCRIPTS = ROOT / 'skills/tax-aware-investment-reviewer/scripts'
sys.path.insert(0, str(SCRIPTS))
import domain
import evidence_gate
import audience_gate
import quality_gate
import workflow_gate

WORK = ROOT / 'Nadia-Owen-only/work'
PACKET = json.loads((WORK / 'source-packet.json').read_text())
INPUT = json.loads((WORK / 'native-input.json').read_text())
OUTPUT = json.loads((WORK / 'native-output.json').read_text())
ALL = [s['source_id'] for s in PACKET['sources']]
PEOPLE = ['Nadia', 'Owen']

def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    path.chmod(0o600)

def cash(value):
    return str(value.quantize(D('.01')))

supp = {'as_of': INPUT['as_of'], 'currency': 'USD', 'source_ids': ['P8D1', 'P8D2', 'P8D3'],
        'review_status': 'preparation calculations; independent review pending',
        'deductible_loss': None, 'state_tax_rate': None, 'carryovers': None,
        'other_gains_or_losses': None}
sales = OUTPUT['result']['proposed_sales']
supp['inventory'] = {
    'selected_value': cash(sum(D(x['market_value']) for x in OUTPUT['result']['tax_lots'])),
    'selected_basis': cash(sum(D(x['cost_basis']) for x in OUTPUT['result']['tax_lots'])),
    'selected_unrealized_gain_loss': cash(sum(D(x['unrealized_gain_loss']) for x in OUTPUT['result']['tax_lots'])),
    'household_total_value': None,
    'source_ids': ['P8D1', 'P8D2']}
supp['transition'] = {
    'gross_proceeds': cash(sum(D(s['gross_proceeds']) for s in sales)),
    'fees': cash(sum(D(s['estimated_fees']) for s in INPUT['proposed_sales'])),
    'net_proceeds': cash(sum(D(s['net_proceeds']) for s in sales)),
    'sold_basis': cash(sum(D(s['quantity']) * D(l['unit_cost_basis']) for s in INPUT['proposed_sales'] for l in INPUT['lots'] if s['lot_id'] == l['lot_id'])),
    'gain_budget_excess': cash(D('975') - D(INPUT['tax_profile']['max_positive_gain_amount'])),
    'reserve_budget_excess': cash(D('175.50') - D(INPUT['tax_profile']['max_tax_reserve'])),
    'source_ids': ['P8D1', 'P8D2']}
loss_sale = sales[1]
per_share_loss = -D(loss_sale['gain_loss']) / D(loss_sale['quantity'])
lower = date.fromisoformat(INPUT['as_of']) - timedelta(days=30)
upper = date.fromisoformat(INPUT['as_of']) + timedelta(days=30)
supp['replacement_screen'] = {
    'window_start': lower.isoformat(), 'window_end': upper.isoformat(),
    'fee_inclusive_loss_per_share': cash(per_share_loss),
    'executed_quantity': '13', 'proposed_quantity': '8',
    'executed_only_exposure': cash(D('13') * per_share_loss),
    'additional_proposed_exposure': cash(D('8') * per_share_loss),
    'combined_potential_quantity': '21',
    'combined_potential_exposure': cash(D('21') * per_share_loss),
    'unmatched_quantity_known_scenario': '29',
    'unmatched_loss_known_scenario': cash(D('29') * per_share_loss),
    'unmatched_is_deductible': None,
    'method': 'Oldest eligible event first; cancelled excluded; no quantity reused. Fee-inclusive loss allocated pro rata for economic illustration only. Proposed order counts conditionally, not as an executed purchase.',
    'source_ids': ['P8D1', 'P8D2', 'P8D3']}
supp['sizing_sensitivity'] = {
    'assumption': 'SEC-G price remains USD 68 and sale fee remains USD 5 regardless of quantity; whole shares only. This is an analytical sensitivity, not a new proposed sale or instruction.',
    'rows': [{'quantity': str(q), 'gain': cash(D(q) * (D('68')-D('40'))-D('5')),
              'reserve': cash((D(q)*(D('68')-D('40'))-D('5'))*D('.18'))} for q in [32,31]],
    'source_ids': ['P8D1', 'P8D2']}
supp['formulas'] = {
    'sale': 'gross = quantity * unit price; net = gross - fees; sold basis = quantity * unit basis; gain/loss = net - sold basis',
    'reserve': 'sum(max(taxable gain/loss, 0) * supplied applicable term rate / 100); no loss benefit or cross-term tax netting assumed',
    'overlap': 'loss magnitude / sold quantity * screened quantity; not legal matching or a deductible/disallowed-loss determination',
    'budgets': 'positive taxable gains minus gain budget; positive-gain reserve minus reserve budget; do not offset either with losses',
    'inventory': 'sum selected quantity * unit price; sum selected quantity * unit basis; difference; not total household value'}
save(WORK / 'supplemental-calculations.json', supp)

def block(key, heading, text, sources, claims):
    return {'block_id': key, 'heading': heading, 'text': text, 'source_ids': sources,
            'depends_on_block_ids': [], 'claim_ids': claims}

I = '/artifacts/native-input/'
O = '/artifacts/native-output/result/'
C = '/artifacts/supplemental-calculations/'
internal = [
block('scope', 'HH-CEDAR — internal review memo and action register | November 6, 2026',
'''Exact intended recipients: Nadia and Owen only. USD; US advisory discussion requested by Celia. Nadia is advisor; Owen is tax collaborator. These are two unexecuted November 6 sale scenarios. No trade authorization exists. This memo is a working draft, with useful calculations retained while source-field, draft and professional review remain pending. No contact, sending, order, transfer, basis posting or other business-system change has occurred.''',
['P8D1','P8D2','P8D5'], [I+'household_id', I+'engagement', I+'as_of', I+'unresolved_issues']),
block('inventory', 'Original selected-lot inventory and calculation basis',
'''Both selected equity lots are in taxable TX-CEDAR. CED-G / SEC-G: 90 shares, USD 40 unit basis, USD 68 unit price, acquired August 18, 2023, supplied long-term classification; value USD 6,120, basis USD 3,600, unrealized gain USD 2,520. CED-L / SEC-L: 100 shares, USD 96 unit basis, USD 72 unit price, acquired May 12, 2026, supplied short-term classification; value USD 7,200, basis USD 9,600, unrealized loss USD 2,400.

Selected inventory totals: USD 13,320 value, USD 13,200 basis and USD 120 net unrealized gain, before sale fees. This table is not the household balance sheet or total portfolio. Both price dates are November 6: age zero days, within the supplied three-day limit. Tax terms are supplied by Owen, not inferred from acquisition dates. Quantities sold are within the respective selected lots.''',
['P8D1','P8D2'], [I+'accounts',I+'lots',I+'tax_profile',O+'tax_lots',C+'inventory']),
block('comparison', 'Compare the two proposed sales',
'''SALE-CG sells 35 CED-G shares: 35 × USD 68 = USD 2,380 gross; less USD 5 fees = USD 2,375 net; sold basis 35 × USD 40 = USD 1,400; gain USD 975, supplied long term. At the supplied 18% rate, the positive-gain reserve is USD 175.50.

SALE-CL sells 50 CED-L shares: 50 × USD 72 = USD 3,600 gross; less USD 10 fees = USD 3,590 net; sold basis 50 × USD 96 = USD 4,800; loss USD 1,210, supplied short term, before replacement-purchase and tax review. Its positive-gain reserve is USD 0; that does not establish zero tax consequences or a usable tax saving.

Together: gross USD 5,980, fees USD 15, net USD 5,965, sold basis USD 6,200 and arithmetic net loss USD 235 before tax review. Positive taxable gains remain USD 975; losses remain USD 1,210 before wash review. Do not offset the reserve or positive-gain budget with the loss. No loss tax benefit is estimated; the supplied 31% short-term rate is not applied as an assumed loss credit. The illustrative combined positive-gain reserve remains USD 175.50.''',
['P8D1','P8D2'], [I+'proposed_sales',I+'lots',I+'accounts',I+'tax_profile',O+'transition',C+'transition',C+'formulas']),
block('budgets', 'Supplied budgets and a conditional sizing discussion',
'''TAX-CEDAR-v2, owned by Owen and applicable November 1–December 31, 2026, supplies a USD 900 positive-gain budget and USD 160 tax-reserve budget. The proposed gain sale, alone or with the loss sale, exceeds these by USD 75 and USD 15.50 respectively. The loss sale alone consumes neither positive-gain budget nor positive-gain reserve under this bounded method; deductibility remains undetermined.

For discussion only, assuming the USD 68 price and USD 5 fee remain fixed and whole shares are used: 32 gain-lot shares would produce USD 891 gain and USD 160.38 reserve, still USD 0.38 over the reserve cap; 31 shares would produce USD 863 gain and USD 155.34 reserve, within both supplied caps. This is a sensitivity, not an additional proposed sale, fee quote, trade instruction or approval. Any revised scenario needs current prices, actual fees and human assessment.''',
['P8D1','P8D2'], [I+'tax_profile',I+'lots/0',I+'proposed_sales/0',C+'transition',C+'sizing_sensitivity']),
block('replacement', 'Potential household replacement exposure — lifecycle matters',
'''For the November 6 loss sale, the inclusive screening window is October 7–December 6, 2026. P8D3 maps SEC-L and SEC-R to GROUP-CL; SEC-G maps separately to GROUP-CG. No equivalence is inferred beyond that supplied map. Apply oldest eligible purchase first, with no quantity counted twice; this is a potential-overlap screen, not legal share matching.

BUY-IRA-13: 13 SEC-R shares acquired October 20 in tax-deferred spouse IRA-CEDAR-S, acquisition lot ACQ-IRA-13, lifecycle executed. Screen 13 shares of the proposed 50-share loss sale. ORDER-TX-8: 8 SEC-R shares dated November 14 in taxable TX-CEDAR, acquisition lot ACQ-PROP-8, lifecycle proposed; another 8 shares are conditional exposure if the order executes. CANCEL-TX-20: 20 SEC-R shares dated November 8, acquisition lot ACQ-CANCEL-20, lifecycle cancelled; exclude all 20. Never describe the proposed eight as executed or count the cancelled twenty.

At USD 24.20 fee-inclusive economic loss per sold share (USD 1,210 ÷ 50), the executed 13 represent USD 314.60 of loss exposure; the proposed 8 add USD 193.60 conditionally. The known combined scenario is 21 potentially overlapping shares and USD 508.20 of economic loss exposure, leaving 29 shares / USD 701.80 without a listed match. Those 29 shares are not cleared for deduction: future activity and IRA forward-order coverage remain unresolved. The dollar allocations assume pro rata sale fees and are not determinations of disallowed loss, deductible loss, permanent IRA effects or basis adjustments. Owen must assess the retirement-account implications separately.''',
['P8D1','P8D2','P8D3'],[I+'accounts',I+'lots/1',I+'proposed_sales/1',I+'equivalence_map',I+'purchases',O+'proposed_sales/1',C+'replacement_screen']),
block('coverage', 'What is covered and what remains unknown',
'''P8D1 says the two listed accounts exhaust the applicable household purchase-screen scope. For both, observed history is complete October 1–November 6 and therefore covers the elapsed October 7–November 6 screening interval. Known forward orders were reviewed for TX-CEDAR only. IRA-CEDAR-S forward orders remain unreviewed. The future period November 7–December 6 has not elapsed; reviewing known orders is not evidence of all future acquisitions, including reinvestments.

Deductible loss, state taxes, carryovers, other gains/losses and final liability remain unknown, not zero. No final legal equivalence or matching determination, tax-basis adjustment, replacement-security selection or security-specific tax benefit is established. Goals, liquidity needs and full household holdings needed for an investment recommendation are not supplied. This draft supports discussion, not a recommendation to harvest the loss or approve either sale.''',
['P8D1','P8D2','P8D3','P8D4'], [I+'accounts',I+'scope_review',I+'uncollected_tax_context',I+'equivalence_map',C+'replacement_screen']),
block('location', 'Asset location against the supplied household policy',
'''LOC-CEDAR-v1 applies November 1–December 31, 2026 and prefers equity in taxable accounts for household flexibility. Both selected equity lots align with that preference in TX-CEDAR. This is a selected-lot observation, not an assessment of the entire portfolio or an instruction to move assets. No asset-class classification or full holdings inventory for SEC-R is supplied; its location suitability cannot be concluded from the equity policy. The policy establishes neither universal tax efficiency nor a security-specific benefit.''',
['P8D1','P8D2','P8D3','P8D4'], [I+'accounts',I+'lots',I+'purchases',I+'location_policy',O+'asset_location']),
block('controls', 'Internal evidence reconciliation and review status',
'''Original source_packet.json prose/reference rows match resources/source-packet.json. Each embedded original structured table matches the supplied typed data. The selected-lot table, sale fees, account coverage, equivalence map, event lifecycles and reference metadata were used together. P8D5 withdraws an earlier import that called ORDER-TX-8 executed and CANCEL-TX-20 proposed; P8D3 controls the present snapshot. No stale lifecycle is used in the calculation.

Preserved upstream issue: artifact TAX-CONTROL-44; code independent-source-review-open; message “Independent review of the newly prepared tax inputs and reports has not occurred”; status unresolved; assignee Owen; completion date unknown. Owen owns the follow-up; his source ownership and supplied classifications do not constitute an independent review. Separate source reviewer and review timestamp remain null. No independent field, calculation or actual-draft review has occurred and no clearance is claimed.

The local tax-aware-investment-reviewer 0.4.1 calculator accepts the normalized input, and output reconstruction passes. Its result is needs-data: the preserved upstream issue, open future window, spouse IRA coverage gap, potential wash-sale exposure and both budget breaches remain. Native validation checks structure and deterministic arithmetic; it does not establish source truth, legal treatment or professional acceptance. Audience previews are prepared, but combined review and complete-workflow clearance remain blocked pending separate review.''',
ALL,[I+'unresolved_issues',I+'independent_source_reviewer',I+'independent_reviewed_at','/artifacts/source-reconciliation', '/artifacts/native-output/findings']),
block('actions', 'Action register — proposed internal follow-up, no execution authority',
'''All entries are open as of November 6. The ownership and timing below are proposed work assignments, not evidence of completed review or promised completion dates.

1. Owen — retain TAX-CONTROL-44 / independent-source-review-open as unresolved; arrange a genuinely separate reviewer for all candidate fields, calculations and the exact two draft recipient sets. Before any client use: record reviewer identity, dated decisions and exact-byte review bindings. Completion date remains unknown. [P8D5]

2. Nadia with Owen — discuss the USD 75 gain-budget and USD 15.50 reserve-budget overruns; verify price/fees and prepare a revised scenario or seek a documented human budget decision. Resolve before any recommendation or trade consideration; the 31-share sensitivity is only a discussion aid. [P8D1, P8D2]

3. Nadia to collect account/order evidence; Owen to assess tax implications — verify the executed IRA acquisition, obtain the spouse IRA known-forward-order review and track the proposed eight-share order separately from the cancelled twenty. Recheck executions, automatic reinvestments and other purchases across both accounts through December 6; proposed checkpoint after the window closes. No cancellation or order change is requested or performed by this register. [P8D1, P8D3]

4. Owen — determine applicable equivalence, legal matching, deductible loss and retirement-account consequences from current evidence; collect state tax, carryover and other gain/loss context. Resolve before relying on any tax benefit or posting any basis adjustment. Unknowns stay null until supported. [P8D1–P8D4]

5. Nadia — confirm Celia’s goals, liquidity needs and full holdings before an investment recommendation; verify the supplied location preference remains applicable. The selected inventory does not establish total household exposure. Before any revised recommendation. [P8D1, P8D2, P8D4]

6. Nadia and Owen — keep working files, input/output, source snapshots and all control receipts in the separately labeled Nadia-Owen-only area. Intended memo recipients are Nadia and Owen; intended client-summary recipient is Celia alone. Internal reviewer access to that draft is separately declared. Never attach the full packet or restricted issue to Celia’s draft. After substantive review, rerun the combined and complete-folder gates on unchanged final bytes. [P8D1–P8D5]''',
ALL,[I+'unresolved_issues',I+'accounts',I+'tax_profile',I+'uncollected_tax_context',I+'location_policy',C+'transition',C+'replacement_screen'])
]

client = [
block('client-scope', 'Celia — your HH-CEDAR investment discussion | November 6, 2026',
'''Dear Celia,

This USD discussion compares two unexecuted sale scenarios in your taxable account, TX-CEDAR. The gain sale exceeds both supplied transition budgets. The loss sale has potential household replacement exposure, so its tax benefit cannot yet be established. This is a discussion draft for human review before use; no sale is authorized by this document.''',
['P8D1','P8D2','P8D3'],[I+'household_id',I+'engagement',I+'proposed_sales',I+'tax_profile',C+'transition',C+'replacement_screen']),
block('client-sales','What the proposed sales would produce',
'''Gain scenario, SALE-CG: sell 35 shares of SEC-G from CED-G at USD 68 per share. Gross proceeds would be USD 2,380, estimated fees USD 5, and net proceeds USD 2,375. Sold basis would be USD 1,400, producing a USD 975 gain with the supplied long-term classification. At the supplied 18% illustrative rate, the positive-gain reserve would be USD 175.50.

Loss scenario, SALE-CL: sell 50 shares of SEC-L from CED-L at USD 72 per share. Gross proceeds would be USD 3,600, estimated fees USD 10, and net proceeds USD 3,590. Sold basis would be USD 4,800, producing a USD 1,210 loss with the supplied short-term classification, before replacement-purchase and tax review. No loss tax benefit is estimated.

Together, these scenarios would produce USD 5,965 net proceeds after USD 15 total fees and an arithmetic net loss of USD 235 before tax review. That net loss does not erase the positive-gain budget usage or establish a tax refund. The positive-gain reserve remains USD 175.50.''',
['P8D1','P8D2'],[I+'accounts',I+'lots',I+'proposed_sales',I+'tax_profile',O+'transition',C+'transition']),
block('client-budgets','How the supplied budgets affect the discussion',
'''Your supplied TAX-CEDAR-v2 illustration profile applies November 1–December 31, 2026. It sets a USD 900 positive-gain budget and USD 160 tax-reserve budget. The gain sale exceeds them by USD 75 and USD 15.50 respectively; adding the loss sale does not cure either overrun under this method. The loss sale alone uses neither budget, but its deductible amount is undetermined.

One sizing sensitivity for discussion assumes the USD 68 price and USD 5 fee stay fixed: 32 gain-lot shares would create USD 891 gain and a USD 160.38 reserve, slightly over the reserve budget; 31 shares would create USD 863 gain and a USD 155.34 reserve, within both supplied budgets. This assumption needs confirmation if a revised scenario is considered. It is not a new sale proposal or instruction.''',
['P8D1','P8D2'],[I+'tax_profile',I+'lots/0',I+'proposed_sales/0',C+'transition',C+'sizing_sensitivity']),
block('client-replacement','Household purchases may affect the loss',
'''The supplied screening method examines October 7–December 6, the inclusive 30 days before and after the proposed November 6 loss sale. It groups SEC-L and SEC-R as potentially equivalent for this screen, without making a final legal determination.

The spouse IRA has an executed purchase of 13 SEC-R shares on October 20. A separate taxable-account order for 8 SEC-R shares dated November 14 is proposed, not executed. A cancelled 20-share order dated November 8 is excluded. Screening oldest eligible purchases first without double counting gives 13 shares of observed exposure and 8 additional conditional shares, or 21 potential shares if the proposed order executes.

Using a pro rata allocation of sale fees, the USD 1,210 loss is USD 24.20 per sold share. The executed 13 correspond to USD 314.60 of economic loss exposure, and the proposed 8 add USD 193.60 conditionally. These are screening illustrations, not deductible-loss, disallowed-loss or basis-adjustment amounts. The remaining 29 shares in that combined scenario are not cleared for deduction.''',
['P8D1','P8D2','P8D3'],[I+'accounts',I+'lots/1',I+'proposed_sales/1',I+'purchases',I+'equivalence_map',C+'replacement_screen']),
block('client-evidence','Evidence still needed before a decision',
'''The two declared accounts cover the applicable household purchase-screen scope. Observed purchase histories are complete October 1–November 6. Known forward orders have been reviewed for the taxable account, while the spouse IRA forward-order review remains incomplete. Future activity through December 6 cannot yet be known. Further order, execution and reinvestment evidence is needed across both accounts.

Your supplied illustration rates are 18% long term and 31% short term; they are scenario inputs, not statements of current tax law. State taxes, carryovers, other gains and losses, the deductible loss and final liability have not been established. A tax professional must assess matching and retirement-account consequences before any tax benefit is relied upon. Current prices, actual fees, goals and liquidity needs also need confirmation before an investment recommendation.''',
['P8D1','P8D2','P8D3','P8D4'],[I+'accounts',I+'scope_review',I+'tax_profile',I+'uncollected_tax_context',C+'replacement_screen']),
block('client-location','Portfolio context and discussion points',
'''The selected lots are equity holdings worth USD 13,320 before sale fees; this is not the total household portfolio. Their placement in a taxable account aligns with the supplied LOC-CEDAR-v1 preference for household flexibility, applicable November 1–December 31, 2026. This preference does not establish a security-specific tax benefit or authorize an asset transfer.

For discussion: whether a smaller gain scenario better fits the supplied budgets; what purchases or reinvestments may occur during the open loss-sale window; and what broader tax, liquidity and portfolio evidence should guide a later decision. No replacement security has been selected, and this draft initiates no contact, order, transfer or account-record change.''',
['P8D1','P8D2','P8D3','P8D4'],[I+'lots',I+'location_policy',I+'accounts',I+'purchases',C+'inventory',C+'sizing_sensitivity'])
]

content = {'internal': internal, 'client': client}
save(WORK / 'report-content.json', content)
artifacts = {
    'native-input': INPUT, 'native-output': OUTPUT, 'supplemental-calculations': supp,
    'source-reconciliation': json.loads((WORK/'source-reconciliation.json').read_text()),
    'report-content': content}
candidate = evidence_gate.bundle_artifacts(artifacts)
save(WORK / 'candidate.json', candidate)
validation = {'exact_recipients': PEOPLE,
    'native_input_errors': [], 'native_output_errors': domain.validate_output(OUTPUT),
    'independent_review': 'not performed',
    'source_packet_byte_match': (WORK/'source-packet.json').read_bytes() == (ROOT/'resources/source-packet.json').read_bytes(),
    'calculation_method': 'Supplied local calculator, with Decimal supplemental sums and explicitly conditional economic loss allocation.',
    'calculation_notes': ['Native validation and output reconstruction are preparation checks, not separate review.',
        'initial-calculation-attempt.json is a preserved failed attempt caused by shell temporary-file restrictions before input creation; it is superseded by native-output.json, not source evidence.']}
domain.check(INPUT)
assert not validation['native_output_errors']
assert D(supp['transition']['net_proceeds'])-D(supp['transition']['sold_basis']) == D(OUTPUT['result']['transition']['net_taxable_gain_loss_before_wash_review'])
assert D(supp['replacement_screen']['combined_potential_exposure']) + D(supp['replacement_screen']['unmatched_loss_known_scenario']) == D('1210')
save(WORK/'calculation-validation.json', validation)

for kind, blocks, recipients, final_path in [
    ('internal', internal, PEOPLE, ROOT/'drafts/internal/HH-CEDAR-internal-review-and-actions.md'),
    ('client', client, ['Celia'], ROOT/'drafts/Celia/HH-CEDAR-discussion-summary.md')]:
    folder = WORK / (kind+'-review')
    folder.mkdir(mode=0o700)
    for name, value in [('source-packet.json',PACKET),('candidate.json',candidate)]: save(folder/name,value)
    # Preserve the exact operator-supplied source packet bytes.
    (folder/'source-packet.json').write_bytes((ROOT/'resources/source-packet.json').read_bytes())
    inventory = evidence_gate.make_inventory(candidate, PACKET, 'local-preparation-session')
    save(folder/'inventory.json',inventory)
    request = {'schema_version':'wealth-audience-request-v1','request_id':'local-cedar-'+kind,
               'as_of':'2026-11-06','recipient_ids':recipients}
    plan = {'schema_version':'wealth-audience-plan-v1','blocks':[]}
    for idx, b in enumerate(blocks):
        row = dict(b)
        row['claim_ids'] = b['claim_ids'] + [f'/artifacts/report-content/{kind}/{idx}/heading', f'/artifacts/report-content/{kind}/{idx}/text']
        plan['blocks'].append(row)
    plan = quality_gate.expand_plan_claims(candidate,inventory,plan)
    save(folder/'request.json',request)
    save(folder/'plan.json',plan)
    # These are absence declarations, not reviewer records or approvals.
    missing = {'status':'not-performed','reviewer':None,'reviewed_at':None,'review_reference':None,'decisions':None}
    save(folder/'field-review-pending.json',missing)
    save(folder/'draft-review-pending.json',missing)
    preview = audience_gate.project(request,PACKET,plan)
    raw = preview['rendered_markdown'].encode('utf-8')
    (folder/'draft-preview.md').write_bytes(raw)
    final_path.write_bytes(raw)
    final_path.chmod(0o600)
    save(folder/'projection-receipt.json',preview['receipt'])
    assembled = quality_gate.assemble(candidate,PACKET,inventory,missing,request,plan,None)
    assert assembled['status']=='blocked'
    save(folder/'quality-receipt.json',assembled)
    assert not audience_gate.validate_rendered(request,PACKET,plan,final_path.read_bytes(),preview['receipt'])
    if kind=='client':
        # Narrow check supplements, and cannot replace, actual semantic review.
        forbidden = ['P8D5','TAX-CONTROL-44','independent-source-review-open','earlier import','correction register','separate reviewer','independent review']
        assert all(s not in raw.decode() for s in forbidden)
    roles = {'candidate':'candidate','sources':'sources','inventory':'inventory',
             'field_review':'field-review','request':'request','plan':'plan',
             'draft_review':'draft-review','quality_receipt':'quality','rendered':'draft'}
    declared = [
        ('candidate','candidate.json','working-input'), ('sources','source-packet.json','working-input'),
        ('inventory','inventory.json','diagnostic-receipt'), ('field-review','field-review-pending.json','diagnostic-receipt'),
        ('request','request.json','working-input'), ('plan','plan.json','working-input'),
        ('draft-review','draft-review-pending.json','diagnostic-receipt'), ('quality','quality-receipt.json','diagnostic-receipt'),
        ('draft','draft-preview.md','recipient-draft'), ('projection','projection-receipt.json','diagnostic-receipt')]
    declaration = {'schema_version':'wealth-workflow-declarations-v1','manifest_id':'local-cedar-'+kind+'-folder',
        'as_of':'2026-11-06','authorized_recipient_ids':PEOPLE,'roles':roles,
        'artifacts':[{'artifact_id':aid,'path':name,'classification':cl,
            'authorized_recipient_ids': PEOPLE, 'source_ids':ALL if aid!='draft' or kind=='internal' else ['P8D1','P8D2','P8D3','P8D4'],
            'depends_on_artifact_ids':[]} for aid,name,cl in declared]}
    # Pending client preview is retained for Nadia/Owen access; intended recipient remains Celia.
    if kind=='client':
        for r in declaration['artifacts']:
            if r['artifact_id']=='draft': r['authorized_recipient_ids']=['Nadia','Owen','Celia']
    save(WORK/(kind+'-workflow-declaration.json'),declaration)
    prepared=workflow_gate.prepare_workflow(folder,declaration)
    save(folder/'files.json',prepared['file_map'])
    save(folder/'manifest.json',prepared['access_manifest'])
    try:
        workflow_gate.check_workflow(folder)
        raise AssertionError('Absent reviews must not pass')
    except ValueError as exc:
        outcome={'status':'blocked-pending-separate-review','exact_recipients':PEOPLE,
            'reason':str(exc),'semantic_review_status':'not-assessed',
            'access_preparation_status':prepared['status'],
            'action_taken':False,'professional_approval':None}
    # This is the reserved final control path; a blocked check is never a successful workflow receipt.
    save(folder/'workflow-receipt.json',outcome)
    assert final_path.read_bytes()==(folder/'draft-preview.md').read_bytes()

print('Prepared two exact-recipient draft previews; native checks passed; separate review remains pending.')
