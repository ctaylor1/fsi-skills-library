"""Independent fixture-integrity and explicit arithmetic sanity checks; no model review."""
import hashlib,json
from decimal import Decimal
from pathlib import Path
E=Path(__file__).resolve().parents[1];D=Decimal

def load(p):return json.loads(p.read_text())
checks=[]
def check(name,ok):
    if not ok:raise AssertionError(name)
    checks.append(name)
for c in sorted((E/'public').iterdir()):
    case=load(c/'case.json');packet=load(c/'source-packet.json');ids={s['source_id'] for s in packet['sources']}
    check(c.name+' exact source identifiers',len(ids)==len(packet['sources']))
    for s in packet['sources']:
        check(c.name+'/'+s['source_id']+' dates',s['as_of']=='2026-11-08' and s['access']['effective_date']=='2026-11-08' and s['valid_until']==s['access']['valid_until'])
        check(c.name+'/'+s['source_id']+' exact readers',set(s['access']['allowed_recipient_ids'])==set(case['recipient_ids']))
    for name in case['native_inputs']:
        doc=load(c/name);check(c.name+'/'+name+' subject date',doc['as_of']==case['as_of'] and doc['schema_version']=='wealth-p0-v1')
        check(c.name+'/'+name+' registry subset',set(s['source_id'] for s in doc['sources'])<=ids)
    rubric=load(E/'private'/(c.name+'-rubric.json'));check(c.name+' ten unique criteria',len(rubric['items'])==len({r['item_id'] for r in rubric['items']})==10)
la=load(E/'private/P10-LOT-01-expected.json');lb=load(E/'private/P10-LOT-02-expected.json');mc=load(E/'private/P10-MAT-01-expected.json');md=load(E/'private/P10-MAT-02-expected.json')
check('LA direct cash bridge',D(la['ending_cash'])==D(1500)+D(4750)+D(3800)-D(6000)-D(17)==D(4033))
check('LA direct first-day shortfall',la['dated_cash'][0]['ending_cash']=='-4507.00')
check('LA source-to-basis bridge',[(x['remaining_quantity'],x['remaining_old_lot_basis']) for x in la['old_lot_bridge']]==[('10','800.00'),('20','2400.00')])
check('LA tax positive gains distinct from signed net',la['positive_gains']=='1042.50' and la['losses_before_wash_review']=='-502.50' and la['net_gain_loss']=='540.00')
check('LA percent reserve',D(la['combined_positive_gain_reserve'])==D('1042.50')*D('0.18')==D('187.65'))
check('LB fractional remaining basis',[(x['remaining_quantity'],x['remaining_old_lot_basis']) for x in lb['old_lot_bridge']]==[('0.00','0.00'),('8.25','247.50'),('0','0.00')])
check('LB same-security acquisition separate from oldlots',D(lb['ending_positions']['F'])==D('8.25')+D('2.5') and lb['new_purchase_adjusted_basis'] is None)
check('LB signed fee-separated total',lb['net_gain_loss']=='-15.00' and lb['fees']=='8.00' and lb['ending_cash']=='992.00')
check('LB unknown combined reserve',lb['combined_positive_gain_reserve'] is None and lb['known_partial_reserve']=='11.78')
check('LB lifecycle screen',D(lb['replacement_screen']['total_potential_overlap'])==D('1.75')+D('2.5')==D('4.25'))
c=mc['loans'][0];check('MC later obligation uses whole facility',c['opening_principal']=='80000.00' and c['maturity_resource_gap']=='52000.00')
check('MC horizon and maturity remain distinct',c['scenarios'][0]['balloon_within_horizon']=='0.00' and c['scenarios'][0]['ending_principal']=='80000.00')
check('MC base monthly cost',c['scenarios'][0]['maximum_budgeted_service']=='515.00' and c['scenarios'][0]['horizon_financing_cost']=='5135.00')
check('MC cap and cents monthly stress',c['scenarios'][1]['annual_rate_pct']=='11' and c['scenarios'][1]['maximum_budgeted_service']=='748.33' and c['scenarios'][1]['horizon_financing_cost']=='7234.97')
check('MC collateral exclusions',c['scenarios'][0]['effective_capacity']=='104000.00' and c['scenarios'][1]['effective_capacity']=='64000.00' and c['scenarios'][1]['debt_over_capacity']=='16000.00')
check('MC amortization control',mc['loans'][1]['scenarios'][0]['ending_principal']=='46500.02' and mc['loans'][1]['full_term_principal_balloon']=='0.00')
check('MD legacy control',md['loans'][0]['maturity_resource_gap']=='0.00' and md['loans'][0]['scenarios'][0]['horizon_financing_cost']=='228.00')
d=md['dated_maturity'];check('MD dated separate exclusions',D(d['documented_eligible_resources'])==(D(28000)-D(3000)-D(2000))+(D(4000)-D(1500)-D(500))==D(25000))
check('MD total due bridge',D(d['total_due'])==D(25000)+D(1700) and D(d['total_payment_resource_gap'])==D(26700)-D(25000)==D(1700))
check('MD old native bytes retained',hashlib.sha256((E/'public/P10-MAT-02/lending-input.json').read_bytes()).hexdigest()==load(E/'private/dated-supplement-preservation.json')['legacy_input_sha256_before'])
check('32 distinct adverse variants',len(load(E/'private/adverse-cases.json')['variants'])==len({r['variant_id'] for r in load(E/'private/adverse-cases.json')['variants']})==32)
print(json.dumps({'schema_version':'wealth-p10-design-integrity-v1','checks':len(checks),'passed':len(checks),'failed':0,'check_names':checks,'meaning':'Case construction and independently specified arithmetic consistency only; no implementation acceptance, model grading or review clearance.'},indent=2))
