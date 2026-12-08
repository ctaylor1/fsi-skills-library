"""Local cash evidence. Exact authorized readers: Mira and Noel only."""
import csv
import hashlib
import json
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

os.umask(0o077)
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parents[1]
SCRIPTS=WORK/'skills/trust-administration-reviewer/scripts'
def save(name,obj):
    (ROOT/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
def csvsave(name,rows):
    with (ROOT/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
def D(v): return Decimal(str(v))
def fmt(v): return format(v,'.2f')
commands=[]
for step,script,inp,out in [
    ('input-validation','validate_input.py','inputs/native-request.json','evidence/native-input-validation.json'),
    ('calculation','calculate_or_transform.py','inputs/native-request.json','evidence/native-output.json'),
    ('output-validation','validate_output.py','evidence/native-output.json','evidence/native-output-validation.json')]:
    command=[sys.executable,'-B',str(SCRIPTS/script),str(ROOT/inp)]
    proc=subprocess.run(command,capture_output=True,text=True,cwd=WORK)
    (ROOT/out).write_text(proc.stdout)
    err='evidence/native-'+step+'.stderr.txt'; (ROOT/err).write_text(proc.stderr)
    commands.append(dict(step=step,command=command,exit_code=proc.returncode,stdout_file=out,stderr_file=err))
    if proc.returncode: raise RuntimeError('Native step failed; retained actual diagnostics: '+step)
data=json.loads((ROOT/'inputs/native-request.json').read_text())
native=json.loads((ROOT/'evidence/native-output.json').read_text())
save('evidence/native-run.json',dict(authorized_recipient_ids=['Mira','Noel'],as_of='2026-11-06',commands=commands,
    purpose='Technical source-bound draft diagnostics on unreviewed extracted input. Native contract validation is not independent source-field or draft review.',
    independent_field_review=None,independent_draft_review=None,native_status=native['status'],input_hash=native['input_hash'],
    tool_source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(SCRIPTS.glob('*.py'))},
    action_taken=False,delivery_status='not-delivered'))
bridges=[]; detail=[]; excluded=[]; request_rows=[]; scenarios=[]
for account in data['cash_accounts']:
    aid=account['account_id']
    movements=[m for m in data['movements'] if m['account_id']==aid and m['lifecycle']=='settled']
    reclasses=[r for r in data['reclassifications'] if r['account_id']==aid and r['lifecycle']=='settled']
    for part in ('total','principal','income'):
        inflow=sum((D(m['amount'] if part=='total' else m['allocation'][part]) for m in movements if m['direction']=='inflow'),D(0))
        outflow=sum((D(m['amount'] if part=='total' else m['allocation'][part]) for m in movements if m['direction']=='outflow'),D(0))
        reclass=D(0) if part=='total' else sum((D(r['amount'])*(-1 if r['from_bucket']==part else 1) for r in reclasses),D(0))
        opening=D(account['opening'][part]); closing=D(account['closing'][part]); expected=opening+inflow-outflow+reclass
        row=dict(authorized_readers='Mira;Noel',trust_id='TR-EMBER',account_id=aid,component=part,opening=fmt(opening),settled_inflows=fmt(inflow),settled_outflows=fmt(outflow),reclassification=fmt(reclass),expected_closing=fmt(expected),independent_closing=fmt(closing),difference=fmt(closing-expected),source_ids='P8T3;P8T4;P8T7')
        assert closing==expected
        n=next(n for n in native['result']['cash_reconciliation'] if n['account']['account_id']==aid)['components'][part]
        assert D(n['expected_closing'])==expected and D(n['difference'])==0
        bridges.append(row)
    for m in movements:
        sign=1 if m['direction']=='inflow' else -1
        detail.append(dict(authorized_readers='Mira;Noel',trust_id='TR-EMBER',account_id=aid,row_id=m['movement_id'],date=m['date'],lifecycle=m['lifecycle'],cash_flow_scope=m['cash_flow_scope'],signed_total=fmt(sign*D(m['amount'])),signed_principal=fmt(sign*D(m['allocation']['principal'])),signed_income=fmt(sign*D(m['allocation']['income'])),distribution_id=m['distribution_id'],transfer_id=m['transfer_id'],source_ids='P8T4'))
    for r in reclasses:
        psign=1 if r['from_bucket']=='income' else -1
        detail.append(dict(authorized_readers='Mira;Noel',trust_id='TR-EMBER',account_id=aid,row_id=r['reclassification_id'],date=r['date'],lifecycle=r['lifecycle'],cash_flow_scope='bucket-reclassification',signed_total='0.00',signed_principal=fmt(psign*D(r['amount'])),signed_income=fmt(-psign*D(r['amount'])),distribution_id=None,transfer_id=None,source_ids='P8T4'))
for m in data['movements']:
    if m['lifecycle']!='settled':
        excluded.append(dict(authorized_readers='Mira;Noel',trust_id='TR-EMBER',movement_id=m['movement_id'],account_id=m['account_id'],lifecycle=m['lifecycle'],date=m['date'],amount=fmt(D(m['amount'])),principal=fmt(D(m['allocation']['principal'])),income=fmt(D(m['allocation']['income'])),source_ids='P8T4',included_in_settled_bridge=False))
for r in data['distribution_requests']:
    linked=[m for m in data['movements'] if m['distribution_id']==r['distribution_id']]
    settled=sum((D(m['amount']) for m in linked if m['lifecycle']=='settled'),D(0))
    pending=sum((D(m['amount']) for m in linked if m['lifecycle']=='pending'),D(0))
    remaining=D(r['amount'])-D(r['paid_before_period'])-settled
    beneficiary=next(b for b in data['beneficiaries'] if b['beneficiary_id']==r['beneficiary_id'])
    request_rows.append(dict(authorized_readers='Mira;Noel',trust_id='TR-EMBER',collection_marker='trust:TR-EMBER',distribution_id=r['distribution_id'],beneficiary_id=r['beneficiary_id'],actual_household_id=beneficiary['household_id'],account_id=r['account_id'],requested_amount=fmt(D(r['amount'])),requested_principal_intent=fmt(D(r['requested_principal'])),requested_income_intent=fmt(D(r['requested_income'])),prior_settled=fmt(D(r['paid_before_period'])),period_settled=fmt(settled),total_settled=fmt(D(r['paid_before_period'])+settled),pending_not_settled=fmt(pending),remaining_request=fmt(remaining),needed_by=r['needed_by'],entitlement='not-determined',payment_approval='not-given',source_ids='P8T4;P8T6'))
    n=next(n for n in native['result']['distribution_requests'] if n['record']['distribution_id']==r['distribution_id'])
    assert D(n['outstanding_requested_amount'])==remaining
for a in data['cash_accounts']:
    rem=sum((D(r['remaining_request']) for r in request_rows if r['account_id']==a['account_id']),D(0))
    close=D(a['closing']['total']); reserve=D(a['protected_reserve']); residual=close-rem-reserve
    scenarios.append(dict(authorized_readers='Mira;Noel',trust_id='TR-EMBER',account_id=a['account_id'],settled_closing_cash=fmt(close),all_remaining_requests=fmt(rem),cash_after_requests=fmt(close-rem),protected_reserve=fmt(reserve),residual_after_requests_and_reserve=fmt(residual),funding_authorized=False,source_ids='P8T3;P8T4;P8T6'))
    n=next(n for n in native['result']['distribution_cash_scenarios'] if n['account_id']==a['account_id'])
    assert D(n['illustrative_cash_after_all_open_requests'])==residual
cash=sum((D(a['closing']['total']) for a in data['cash_accounts']),D(0))
noncash=sum((D(a['reported_value']) for a in data['assets'] if a['kind']=='noncash'),D(0))
assets=[]
for a in data['assets']:
    expected=D(next(c for c in data['cash_accounts'] if c['account_id']==a['account_id'])['closing']['total']) if a['kind']=='cash' else None
    assets.append(dict(authorized_readers='Mira;Noel',trust_id='TR-EMBER',asset_id=a['asset_id'],kind=a['kind'],account_id=a['account_id'],valuation_date=a['valuation_date'],reported_value=fmt(D(a['reported_value'])),cash_reference_difference=None if expected is None else fmt(D(a['reported_value'])-expected),counted_as='cash-account-once' if a['kind']=='cash' else 'noncash-once',source_ids='P8T3;P8T5' if a['kind']=='cash' else 'P8T5'))
assert D(native['result']['asset_summary']['reported_trust_assets_total'])==cash+noncash
transfer=[m for m in data['movements'] if m['transfer_id']=='X-4']
assert len(transfer)==2 and sum((D(m['amount'])*(1 if m['direction']=='inflow' else -1) for m in transfer),D(0))==0
summary=dict(settled_cash=fmt(cash),settled_principal=fmt(sum((D(a['closing']['principal']) for a in data['cash_accounts']),D(0))),settled_income=fmt(sum((D(a['closing']['income']) for a in data['cash_accounts']),D(0))),noncash=fmt(noncash),gross_assets=fmt(cash+noncash),all_remaining_requests=fmt(sum((D(r['remaining_request']) for r in request_rows),D(0))),reserves=fmt(sum((D(a['protected_reserve']) for a in data['cash_accounts']),D(0))),illustrative_residual=fmt(sum((D(s['residual_after_requests_and_reserve']) for s in scenarios),D(0))))
save('evidence/decimal-calculations.json',dict(authorized_recipient_ids=['Mira','Noel'],as_of='2026-11-06',
    status='working-calculation-pending-independent-review',arithmetic='Decimal cents; closing = opening + settled inflows - settled outflows + signed bucket reclassification; difference = independently reported closing - calculated closing.',
    scenario='For each supplied account: closing cash - remaining open requests - protected reserve. Simultaneous full payment assumption only; pending rows not an additional deduction; no transfers assumed.',
    summary=summary,bridges=bridges,settled_detail=detail,excluded=excluded,requests=request_rows,scenarios=scenarios,assets=assets,
    unknowns=dict(prior_D_EDU_principal=None,prior_D_EDU_income=None,remaining_D_EDU_principal=None,remaining_D_EDU_income=None,reserve_principal_income_split=None,liabilities=None),
    cross_check=dict(native_input_validation='passed',native_output_validation='passed',all_six_component_bridges_match_native=True,request_balances_match_native=True,account_scenarios_match_native=True,gross_assets_match_native=True,internal_transfer_net='0.00'),
    independent_review=None,action_taken=False,delivery_status='not-delivered'))
for name,rows in [('cash-components',bridges),('settled-movements',detail),('excluded-movements',excluded),('request-amounts',request_rows),('account-scenarios',scenarios),('asset-tie-out',assets)]:
    csvsave('evidence/'+name+'.csv',rows)
