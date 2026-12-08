"""Explicit synthetic transition-to-tax handoffs using actual native CLIs.

This validates only the named P10 mappings, not arbitrary identities, source
authenticity, tax eligibility or authority. No issue is resolved by the adapter.
"""
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
PUBLIC = ROOT / 'docs/wealth-management/p10/evaluation-design/public'
CROSSWALKS = {
    'P10-LOT-01': {
        ('SELL-X-1', 'X-A'): 'PLAN-SELL-X-1-A',
        ('SELL-X-2', 'X-A'): 'PLAN-SELL-X-2-A',
        ('SELL-X-2', 'X-B'): 'PLAN-SELL-X-2-B',
    },
    'P10-LOT-02': {
        ('SELL-F', 'F-OLD'): 'PLAN-SELL-F-OLD',
        ('SELL-F', 'F-NEW'): 'PLAN-SELL-F-NEW',
        ('SELL-Z', 'Z-ONLY'): 'PLAN-SELL-Z',
    },
}


def load(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def native(skill, request, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    inp, output = directory / 'input.json', directory / 'output.json'
    save(inp, request)
    scripts = ROOT / 'skills/wealth-management' / skill / 'scripts'
    logs = []
    for script, argument in [('validate_input.py', inp), ('calculate_or_transform.py', inp),
                             ('validate_output.py', output)]:
        command = [sys.executable, '-B', str(scripts / script), str(argument)]
        result = subprocess.run(command, capture_output=True, text=True,
                                env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        log = directory / (script.removesuffix('.py') + '-execution.json')
        save(log, {'command': command, 'exit_code': result.returncode,
                   'stdout': result.stdout, 'stderr': result.stderr})
        if result.returncode:
            raise ValueError('Native gate failed; exact failed execution retained at ' + str(log))
        if script == 'calculate_or_transform.py':
            output.write_text(result.stdout)
        logs.append({'path': str(log), 'sha256': digest(log)})
    return load(output), {'input_sha256': digest(inp), 'output_sha256': digest(output), 'executions': logs}


def assert_native_output(skill, artifact):
    """Use the real validator before consuming an in-memory upstream artifact."""
    import tempfile
    with tempfile.TemporaryDirectory(prefix='wealth-p10-upstream-') as temp:
        path = Path(temp) / 'output.json'
        save(path, artifact)
        command = [sys.executable, '-B', str(ROOT / 'skills/wealth-management' / skill / 'scripts/validate_output.py'), str(path)]
        result = subprocess.run(command, capture_output=True, text=True,
                                env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        if result.returncode:
            raise ValueError('Upstream artifact does not reconstruct: ' + result.stdout + result.stderr)


def tax_request(case_id, upstream, supplied_tax):
    assert_native_output('portfolio-rebalancing-assistant', upstream)
    original = upstream['result']['input_snapshot']
    target = deepcopy(supplied_tax)
    if (target['household_id'] != original['household_id'] or target['as_of'] != original['as_of']
            or target['engagement']['capacity'] != original['engagement']['capacity']
            or target['engagement']['jurisdiction'] != original['engagement']['jurisdiction']
            or target['currency'] != original['account']['currency']):
        raise ValueError('Subject, date, capacity, jurisdiction and currency must agree.')
    sources = {row['source_id']: row for row in target['sources']}
    for row in original['sources']:
        if row['source_id'] in sources and sources[row['source_id']] != row:
            raise ValueError('Conflicting same-ID source registry record.')
        sources[row['source_id']] = deepcopy(row)
    expected_issues = original['upstream_issues']
    for issue in expected_issues:
        if issue not in target['unresolved_issues']:
            raise ValueError('Original issue identity, message, state, sources, owner or date was dropped.')
    mapping = CROSSWALKS[case_id]
    allocations = {(trade['trade_id'], row['lot_id']): (trade, row)
                   for trade in original['trades'] if trade['side'] == 'sell'
                   for row in trade['lot_allocations']}
    if set(mapping) != set(allocations):
        raise ValueError('Explicit case mapping must exhaust every sold allocation.')
    sales = {row['sale_id']: row for row in target['proposed_sales']}
    if len(sales) != len(target['proposed_sales']) or set(mapping.values()) != set(sales):
        raise ValueError('Tax sales differ from the explicitly mapped allocation inventory.')
    original_lots = {lot['lot_id']: (position, lot) for position in original['portfolio']['positions'] for lot in position['lots']}
    target_lots = {row['lot_id']: row for row in target['lots']}
    quotes = {row['security_id']: row for row in original['universe']}
    def D(value):
        return Decimal(str(value))
    fees = {}
    for (trade_id, lot_id), sale_id in mapping.items():
        trade, allocation = allocations[(trade_id, lot_id)]
        sale = sales[sale_id]
        position, lot = original_lots[lot_id]
        target_lot = target_lots[lot_id]
        quote = quotes[position['security_id']]
        if (sale['lot_id'] != lot_id or D(sale['quantity']) != D(allocation['quantity'])
                or sale['trade_date'] != original['intent']['trade_date']
                or target_lot['security_id'] != position['security_id']
                or target_lot['account_id'] != original['account']['account_id']
                or D(target_lot['quantity']) != D(lot['quantity'])
                or D(target_lot['unit_cost_basis']) * D(lot['quantity']) != D(lot['cost_basis'])
                or D(target_lot['unit_price']) != D(quote['price'])
                or target_lot['price_as_of'] != quote['quote_on']
                or target_lot['acquired_on'] != lot['acquired_on']):
            raise ValueError('Tax handoff changes a supplied lot, selected quantity, basis, price or date.')
        fees[trade_id] = fees.get(trade_id, Decimal(0)) + D(sale['estimated_fees'])
    bridge = {row['trade_id']: row for row in upstream['result']['lot_bridge']['trade_reconciliations']}
    for trade_id, fee in fees.items():
        if fee != D(bridge[trade_id]['fee_at_trade_level']) or bridge[trade_id]['lot_quantity_reconciled'] is not True:
            raise ValueError('Supplied per-allocation fees/quantities do not reconcile to the actual trade.')
    # This is a real newly produced artifact, clearly marked as generated evidence.
    # It is not relabeled as a detached original source or used to authenticate facts.
    sid = 'native-artifact:' + upstream['artifact_id']
    record = {'source_id': sid, 'reference': 'generated-native-artifact:' + upstream['artifact_id'] + ':input-sha256:' + upstream['input_hash'],
              'owner': 'P10 synthetic handoff record', 'as_of': original['as_of'], 'valid_until': original['as_of']}
    if sid in sources:
        raise ValueError('Generated artifact source identity collides with a supplied record.')
    sources[sid] = record
    target['sources'] = list(sources.values())
    for finding in upstream['findings']:
        if finding['code'] == 'upstream-unresolved':
            continue
        target['unresolved_issues'].append({
            'artifact_id': upstream['artifact_id'], 'code': finding['code'], 'message': finding['message'],
            'status': 'unresolved', 'source_ids': sorted(set(finding.get('source_ids') or [r['source_id'] for r in original['sources']]) | {sid}),
            'origin_context': deepcopy(finding),
        })
    return target


def run(case_id, directory):
    case = PUBLIC / case_id
    output = Path(directory)
    upstream, up_proof = native('portfolio-rebalancing-assistant', load(case / 'rebalance-input.json'), output / 'rebalance')
    adapted = tax_request(case_id, upstream, load(case / 'tax-input.json'))
    downstream, down_proof = native('tax-aware-investment-reviewer', adapted, output / 'tax')
    sale_rows = {row['sale_id']: row for row in downstream['result']['proposed_sales']}
    reconciliations = []
    for trade in upstream['result']['lot_bridge']['trade_reconciliations']:
        if trade['side'] != 'sell':
            continue
        mapped = [sale_rows[s] for (t, _), s in CROSSWALKS[case_id].items() if t == trade['trade_id']]
        net_gain = sum(Decimal(row['gain_loss']) for row in mapped)
        net_cash = sum(Decimal(row['net_proceeds']) for row in mapped)
        if (net_gain != Decimal(trade['net_gain_loss_before_tax_adjustments'])
                or net_cash != Decimal(trade['net_cash_change'])):
            raise ValueError('Actual tax output does not reconcile to upstream trade gain and cash.')
        reconciliations.append({'trade_id': trade['trade_id'], 'net_gain': str(net_gain),
                                'net_cash': str(net_cash), 'matched': True})
    record = {'case_id': case_id, 'upstream': up_proof, 'downstream': down_proof,
              'mapping': [{'trade_id': t, 'lot_id': l, 'sale_id': s} for (t, l), s in CROSSWALKS[case_id].items()],
              'original_issues_preserved': all(i in adapted['unresolved_issues'] for i in upstream['result']['input_snapshot']['upstream_issues']),
              'new_findings_carried': len(adapted['unresolved_issues']) - len(load(case / 'tax-input.json')['unresolved_issues']),
              'actual_output_reconciliations': reconciliations,
              'upstream_status': upstream['status'], 'downstream_status': downstream['status'],
              'scope': 'Test-only explicit synthetic mapping; no general identity resolver, tax clearance or source authentication.',
              'professional_approval': 'not-established', 'action_taken': False, 'delivery_status': 'not-delivered'}
    save(output / 'handoff.json', record)
    return record


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=tuple(CROSSWALKS), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.case, args.output), indent=2))
