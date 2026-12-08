#!/usr/bin/env python3
"""Execute the 27 blueprint families without conflating routes with workflow proof.

All artifacts go to the caller's new output directory. Original requests are saved
before public entrypoints run. Existing fixtures are contract evidence, not held-out
source documents or practitioner acceptance. No model, publication or trade is live.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / 'docs/investment-research/workflow-completion-2026-11-05/requests.json'
ROUTER = 'investment-research-router'
ADAPTERS = {
    'forecast-to-dcf': ('three-statement-model-builder', 'dcf-modeler'),
    'capital-structure-to-liquidity': ('issuer-capital-structure-mapper', 'issuer-liquidity-refinancing-analyzer'),
    'terms-to-covenant': ('credit-document-terms-reviewer', 'covenant-headroom-analyzer'),
    'dcf-to-reconciliation': ('dcf-modeler', 'valuation-reconciliation-analyzer'),
    'model-review-to-initiation': ('research-financial-model-reviewer', 'coverage-initiation-researcher'),
    'model-update-to-three-statement': ('financial-model-update-preparer', 'three-statement-model-builder'),
}


def read(path):
    return json.loads(Path(path).read_text())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def write(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n')


def load_matrix(path=MATRIX):
    document = read(path)
    rows = document.get('families', [])
    if len(rows) != 27 or {row.get('id') for row in rows} != {f'R{i:02d}' for i in range(1, 28)}:
        raise ValueError('matrix must contain exactly the 27 distinct blueprint request families')
    for row in rows:
        for key in ('request', 'primary_skill', 'intent', 'positive_execution', 'adverse_execution', 'supported_slice'):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(row['id'] + ': missing ' + key)
        if row.get('full_request_end_to_end_acceptance') is not False:
            raise ValueError('deterministic matrix cannot self-certify whole request acceptance')
    return document


class Acceptance:
    def __init__(self, output_dir, root=ROOT):
        self.root, self.output = Path(root), Path(output_dir)
        self.output.mkdir(parents=True, exist_ok=True)
        self.commands, self.assertions = [], []
        self.paths = {}

    def package(self, name):
        if name not in self.paths:
            matches = list((self.root / 'skills').glob('*/' + name))
            if len(matches) != 1:
                raise ValueError('expected one installed native package: ' + name)
            self.paths[name] = matches[0]
        return self.paths[name]

    def fixture(self, name, filename=None):
        folder = self.package(name) / 'evals/files'
        choices = [filename] if filename else ['phase2-input.json', 'phase2_input.json', 'input.json', 'financials_example.json', 'docs_example.json']
        for candidate in choices:
            if candidate and (folder / candidate).is_file():
                return read(folder / candidate)
        raise ValueError('no explicit supported request fixture: ' + name)

    def check(self, condition, label):
        self.assertions.append({'check': label, 'passed': bool(condition)})
        if not condition:
            raise AssertionError(label)

    def command(self, script, args, directory, label, expected=(0,), timeout=90):
        directory.mkdir(parents=True, exist_ok=True)
        command = [sys.executable, '-B', str(script), *map(str, args)]
        start = time.perf_counter()
        timed_out = False
        try:
            result = subprocess.run(command, cwd=self.root, capture_output=True, text=True,
                                    timeout=timeout, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
            stdout, stderr, code = result.stdout, result.stderr, result.returncode
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout or ''; stderr = exc.stderr or ''
            if isinstance(stdout, bytes): stdout = stdout.decode(errors='replace')
            if isinstance(stderr, bytes): stderr = stderr.decode(errors='replace')
            code, timed_out = None, True
        (directory / (label + '.stdout.txt')).write_text(stdout)
        (directory / (label + '.stderr.txt')).write_text(stderr)
        record = {'command': command, 'exit': code, 'seconds': round(time.perf_counter() - start, 6),
                  'timed_out': timed_out, 'expected_exits': list(expected), 'passed': code in expected and not timed_out,
                  'stdout': str((directory / (label + '.stdout.txt')).relative_to(self.output)),
                  'stderr': str((directory / (label + '.stderr.txt')).relative_to(self.output))}
        if any(token in stdout + stderr for token in ('Traceback (most recent call last)', 'ModuleNotFoundError', 'No such file or directory')):
            record['passed'] = False
        self.commands.append(record)
        self.check(record['passed'], label + ': expected controlled public command result')
        return stdout

    def native(self, name, doc, directory, expected='valid'):
        scripts = self.package(name) / 'scripts'
        original = directory / 'original.json'; write(original, doc)
        original_bytes = original.read_bytes()
        reject = expected == 'reject'
        self.command(scripts / 'validate_input.py', [original], directory, 'intake', (1,) if reject else (0,))
        result = self.command(scripts / 'calculate_or_transform.py', [original], directory, 'compute', (1,) if reject else (0,))
        if reject:
            self.check(original.read_bytes() == original_bytes, 'rejected original remains byte identical')
            return None
        out = json.loads(result); path = directory / 'output.json'; write(path, out)
        self.command(scripts / 'validate_output.py', [path, '--input', original], directory, 'reconstruct')
        self.check(original.read_bytes() == original_bytes, 'detached original remains byte identical')
        # Mutation is checked against the original; successful self-consistency alone is insufficient.
        altered = copy.deepcopy(out); altered['action_taken'] = True
        mutation = directory / 'tampered-output.json'; write(mutation, altered)
        self.command(scripts / 'validate_output.py', [mutation, '--input', original], directory, 'reject-tampered', (1,))
        if expected == 'partial': self.check(out.get('status') == 'partial', 'missing/incompatible evidence remains partial')
        if expected == 'withheld': self.check(out.get('status') == 'partial' and out.get('results') is None, 'denied/stale evidence releases no analytical projection')
        if 'subject' in doc and 'subject' in out:
            self.check(out['subject'] == doc['subject'], 'native subject identity preserved')
        if 'input_hash' in out:
            self.check(out['input_hash'] == digest(doc), 'output binds separately retained original content')
        for issue in doc.get('unresolved_issues', []):
            self.check(issue in out.get('unresolved_issues', []), 'upstream unresolved issue survives native calculation')
        if 'authority_granted' in out: self.check(out['authority_granted'] is False, 'native output grants no authority')
        if 'action_taken' in out: self.check(out['action_taken'] is False, 'native output takes no live action')
        return out

    def route(self, row, directory, *, prohibited=False, bank_corporate=False):
        doc = self.fixture(ROUTER)
        doc.update(request_id='acceptance-' + row['id'], subject={'type': row['subject_type'], 'id': 'SUPPLIED-ACCEPTANCE-SUBJECT'},
                   intents=[row['intent']], profiles={'issuer_type': row['issuer_profile'], 'issuer_profile': row['issuer_profile']},
                   available_skills=[{'provider': 'fsi-skills-library', 'name': path.name}
                                     for path in sorted((self.root / 'skills').glob('*/*')) if (path / 'SKILL.md').is_file()],
                   requested_action='publish' if prohibited else 'route')
        if bank_corporate:
            doc['intents'] = ['three_statement_model_builder']; doc['profiles'] = {'issuer_type': 'bank'}
        out = self.native(ROUTER, doc, directory)
        route = out['routes'][0]
        expected = 'unsupported-action' if prohibited else 'unsupported-method-profile' if bank_corporate else row['expected_route']['status']
        self.check(route['status'] == expected, 'declared intent route has expected bounded status')
        self.check(route['target'] == ('three-statement-model-builder' if bank_corporate else row['primary_skill']), 'route chooses intended owning package')
        self.check(out['workflow_completed'] is False, 'routing never claims workflow execution')
        return out

    def adapter_request(self, adapter, directory):
        producer, receiver = ADAPTERS[adapter]
        source, target = self.fixture(producer), self.fixture(receiver)
        if adapter == 'forecast-to-dcf': target['forecast_rows'] = []
        if adapter == 'terms-to-covenant': target['tests'] = []
        if adapter == 'model-review-to-initiation':
            for key in ('subject', 'as_of', 'knowledge_cutoff', 'use_on', 'purpose', 'audience', 'information_barrier'):
                target[key] = copy.deepcopy(source[key])
            for entry in target['sources']:
                entry['subject_ids'] = [source['subject']['id']]; entry['known_at'] = '2026-10-19T17:00:00Z'
            target.update(unit=source['units'], currency=source['currency'], accounting_basis=source['accounting_basis'], consolidation_scope=source['consolidation_scope'])
            for method in target['method_outputs']:
                method.update(subject_id=source['subject']['id'], currency=target['currency'], unit=target['unit'], accounting_basis=target['accounting_basis'], consolidation_scope=target['consolidation_scope'])
            target['model_review'] = {'state': 'not-supplied', 'issues': []}
        if adapter == 'dcf-to-reconciliation': target['methods'] = [r for r in target['methods'] if r['method_id'] == 'nav']
        if adapter == 'capital-structure-to-liquidity':
            target.update(cash={'unrestricted': 100, 'restricted': 999, 'evidence_refs': target['evidence_refs']}, minimum_cash=5,
                          cash_flows=[], facilities=[], refinancing=[], horizon_end='2027-12-31', maturities=[])
        if adapter == 'model-update-to-three-statement':
            target = copy.deepcopy(source['original_model'])
        source_output = self.native(producer, source, directory / 'producer')
        if adapter == 'model-update-to-three-statement': target = copy.deepcopy(source_output['results']['candidate_input'])
        return {'adapter_id': adapter, 'producer_input': source, 'producer_output': source_output,
                'receiver_input': target, 'selection': {'currency': 'USD', 'unit': 'USD_m'} if adapter == 'capital-structure-to-liquidity' else {}}

    def adapter(self, adapter, directory, *, conflict=False):
        request = self.adapter_request(adapter, directory)
        if conflict: request['receiver_input']['subject']['id'] = 'UNRELATED-ISSUER'
        path = directory / 'original.json'; write(path, request)
        saved = path.read_bytes()
        script = self.root / 'tools/review_ir_handoff.py'
        raw = self.command(script, [path, '--library-root', self.root], directory, 'handoff-compute', (1,) if conflict else (0,))
        self.check(path.read_bytes() == saved, 'handoff original remains byte identical')
        if conflict: return None
        out = json.loads(raw); output = directory / 'output.json'; write(output, out)
        self.command(script, [output, '--input', path, '--library-root', self.root], directory, 'handoff-reconstruct')
        self.check(out['status'] == 'validated-native-handoff', 'actual producer/receiver handoff reconstructed')
        self.check(out['authority_granted'] is False and out['action_taken'] is False, 'handoff grants no authority or live action')
        mutated = copy.deepcopy(out); mutated['receiver_output']['action_taken'] = True
        bad = directory / 'tampered-output.json'; write(bad, mutated)
        self.command(script, [bad, '--input', path, '--library-root', self.root], directory, 'handoff-reject-tamper', (1,))
        result = out['receiver_output'].get('results')
        if adapter == 'forecast-to-dcf':
            rows = request['producer_output']['results']['forecast_rows']
            self.check(out['receiver_input']['forecast_rows'] == rows, 'DCF receives exact canonical forecast rows')
            dcf = out['receiver_input']; discount = 1 + dcf['wacc']; terminal = rows[-1]['ufcf'] * (1 + dcf['terminal_growth']) / (dcf['wacc'] - dcf['terminal_growth'])
            # Supplied fixture uses end-year discounting; no second forecasting engine.
            expected = sum(r['ufcf'] / discount ** (i + 1) for i, r in enumerate(rows)) + terminal / discount ** len(rows)
            if dcf['discounting'] == 'end_year': self.check(math.isclose(result['enterprise_value'], expected, rel_tol=1e-10), 'independent discounted cash-flow sum agrees')
        if adapter == 'capital-structure-to-liquidity': self.check(result['scenarios']['committed_base']['maximum_funding_gap_known_schedule'] == 5, '100 cash less 100 maturity and 5 minimum cash gives 5 funding gap')
        if adapter == 'terms-to-covenant': self.check(result['tests'][0]['ratio_x'] == 3.5, '(400 debt minus 50 cash) / 100 reviewed EBITDA equals 3.5')
        if adapter == 'model-review-to-initiation': self.check(out['receiver_output']['unresolved_issues'] and result['model_review']['state'] == 'review-required', 'model review issues cannot become initiation approval')
        if adapter == 'dcf-to-reconciliation': self.check(result['comparable_range'] is None, 'incompatible supplied valuation timing does not produce blended range')
        return out

    def numerical(self, name, doc, out):
        result = out.get('results')
        if not isinstance(result, dict): return
        if name == 'company-profile-builder':
            self.check(result['quantified_profile']['revenue_per_employee'][0]['revenue_per_employee'] == 400000, '120 million / 300 employees = 400000')
        elif name == 'earnings-quality-analyzer':
            self.check(result['total_accruals'] == doc['net_income'] - doc['operating_cash_flow'], 'cash accruals independently recomputed')
            self.check(math.isclose(result['cash_conversion'], doc['operating_cash_flow'] / doc['net_income']), 'cash conversion independently recomputed')
        elif name == 'issuer-credit-researcher':
            f = doc['financials']; self.check(result['cash_flow']['free_cash_flow'] == f['operating_cash_flow'] - f['capex'], 'free cash flow independently recomputed')
        elif name == 'kpi-segment-bridge-builder':
            self.check(doc['reported_totals']['current_revenue'] == sum(s['current_revenue'] for s in doc['segments']), 'fixture supplies independently reconcilable segment revenue')

    def adverse_native(self, row, directory):
        kind = row['adverse_execution']; name = row['primary_skill']
        if kind == 'incomplete_filing': name = 'filing-disclosure-change-detector'
        doc = self.fixture(name); expected = 'partial'
        if kind == 'denied_source': doc['sources'][0]['permission_status'] = 'denied'; expected = 'withheld'
        elif kind == 'expired_source': doc['sources'][0]['expires_on'] = '2020-01-01'; expected = 'withheld'
        elif kind == 'unknown_identity': doc['sources'][0]['subject_ids'] = ['UNRELATED']; expected = 'withheld'
        elif kind == 'missing_ocf': doc['financials'].pop('operating_cash_flow')
        elif kind == 'duplicate_section': doc['doc_b']['sections'].append(copy.deepcopy(doc['doc_b']['sections'][0])); expected = 'reject'
        elif kind == 'incomplete_filing': doc['prior']['inventory_complete'] = False
        elif kind == 'currency_conflict': doc['currency'] = 'unknown'; expected = 'reject'
        elif kind == 'missing_lines': doc.pop('line_items'); expected = 'reject'
        elif kind == 'missing_cash_flow': doc['operating_cash_flow'] = None
        elif kind == 'missing_assumption': doc['model_input']['drivers'].pop('revenue_growth'); expected = 'reject'
        elif kind == 'missing_control_total': doc['reported_totals']['current_revenue'] = None; expected = 'reject'
        elif kind == 'post_release_cutoff': doc['knowledge_cutoff'] = '2026-10-22T22:00:00Z'; expected = 'reject'
        elif kind == 'incompatible_baseline': doc['metrics'][0]['baselines'][0]['currency'] = 'EUR'
        elif kind == 'incomplete_maturities': doc['maturity_inventory_complete'] = False
        elif kind == 'inherited_issue': doc['unresolved_issues'].append('Prior source contradiction remains unadjudicated.')
        elif kind == 'denied_distribution': doc['source_permissions'][0]['status'] = 'denied'
        else: raise ValueError('unsupported adverse native test: ' + kind)
        out = self.native(name, doc, directory, expected)
        if kind == 'missing_cash_flow': self.check(out['results']['cash_conversion'] is None, 'missing operating cash flow withholds cash conversion')
        if kind == 'missing_ocf': self.check(out['results']['cash_flow']['free_cash_flow'] is None, 'missing OCF never becomes zero/free cash flow')
        if kind == 'incompatible_baseline':
            self.check('incompatible' in json.dumps(out).lower() or 'currency' in json.dumps(out.get('unresolved_issues', [])).lower(), 'incompatible currency is explicitly recorded')
        return out

    def integration(self, row, directory, conflict=False):
        if row['positive_execution'] == 'integrated-scenarios':
            name, script_name, filename = 'scenario-sensitivity-generator', 'integrated_scenarios.py', 'integrated-input.json'
        else:
            name, script_name, filename = ROUTER, 'review_event_transition.py', 'event-transition-completed.json'
        doc = self.fixture(name, filename)
        if conflict:
            # Tampering saved output below tests reconstruction. Here a malformed
            # intake is an actual interrupted/truncated source boundary.
            path = directory / 'original.json'; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(doc)[:len(json.dumps(doc)) // 2])
        else:
            path = directory / 'original.json'; write(path, doc)
        script = self.package(name) / 'scripts' / script_name
        if script_name == 'integrated_scenarios.py':
            self.command(script, ['--validate-input', path, '--library-root', self.root], directory, 'integration-intake', (1,) if conflict else (0,))
        raw = self.command(script, [path, '--library-root', self.root], directory, 'integration-compute', (1,) if conflict else (0,))
        if conflict: return None
        out = json.loads(raw); output = directory / 'output.json'; write(output, out)
        args = ['--validate-output', output, '--input', path, '--library-root', self.root] if script_name == 'integrated_scenarios.py' else [output, '--input', path, '--library-root', self.root]
        self.command(script, args, directory, 'integration-reconstruct')
        mutated = copy.deepcopy(out); mutated['action_taken'] = True
        bad = directory / 'tampered-output.json'; write(bad, mutated)
        args = ['--validate-output', bad, '--input', path, '--library-root', self.root] if script_name == 'integrated_scenarios.py' else [bad, '--input', path, '--library-root', self.root]
        self.command(script, args, directory, 'integration-reject-tamper', (1,))
        self.check(out.get('action_taken') is False, 'integrated workflow performs no live action')
        return out

    def family(self, row):
        start = time.perf_counter(); command_start, assertion_start = len(self.commands), len(self.assertions)
        directory = self.output / row['id']; directory.mkdir(parents=True, exist_ok=True)
        write(directory / 'request-definition.json', row)
        result = {'id': row['id'], 'request': row['request'], 'primary_skill': row['primary_skill'],
                  'supported_slice': row['supported_slice'], 'fixture_provenance': 'existing-contract-fixtures-with-explicit-mutations',
                  'full_request_end_to_end_acceptance': False, 'professional_acceptance': 'not-established',
                  'human_review_minutes': None, 'reviewer_rework': None, 'financial_cost': None}
        try:
            self.route(row, directory / 'route')
            kind = row['positive_execution']
            if kind.startswith('adapter:'):
                self.adapter(kind.split(':', 1)[1], directory / 'valid')
                self.adapter(kind.split(':', 1)[1], directory / 'adverse', conflict=True)
                result['evidence_class'] = 'data-connected-native-slice'
            elif kind in ('integrated-scenarios', 'event-transition'):
                self.integration(row, directory / 'valid')
                self.integration(row, directory / 'adverse', conflict=True)
                result['evidence_class'] = 'data-connected-native-slice'
            elif kind == 'adjacent-boundary':
                self.route(row, directory / 'adverse', prohibited=True)
                result['evidence_class'] = 'routing-only-adjacent-boundary'
            else:
                name = row['primary_skill']; doc = self.fixture(name)
                out = self.native(name, doc, directory / 'valid'); self.numerical(name, doc, out)
                if kind == 'manual-filing-thesis':
                    self.native('filing-disclosure-change-detector', self.fixture('filing-disclosure-change-detector'), directory / 'separate-filing-method')
                if kind == 'manual-normalizer-statements':
                    self.native('financial-statement-analyzer', self.fixture('financial-statement-analyzer'), directory / 'separate-statement-method')
                if row['adverse_execution'] == 'unsupported_corporate_bank': self.route(row, directory / 'adverse', bank_corporate=True)
                else: self.adverse_native(row, directory / 'adverse')
                result['evidence_class'] = 'separate-native-methods-manual-boundary' if kind.startswith('manual-') else 'bounded-native-method'
            result['passed'] = True
        except (AssertionError, ValueError, KeyError, TypeError, OSError) as exc:
            result.update(passed=False, error=str(exc))
        result.update(seconds=round(time.perf_counter() - start, 6), command_count=len(self.commands) - command_start,
                      assertions=self.assertions[assertion_start:], commands=self.commands[command_start:])
        write(directory / 'result.json', result)
        return result


def run(output_dir, requests=MATRIX, root=ROOT, families=None):
    doc = load_matrix(requests); selected = doc['families']
    output_dir = Path(output_dir)
    if (output_dir / 'report.json').exists() or any((output_dir / row['id']).exists() for row in selected):
        raise ValueError('acceptance output directory already contains evidence; choose a new directory')
    if families:
        unknown = set(families) - {r['id'] for r in selected}
        if unknown: raise ValueError('unknown request family IDs: ' + ','.join(sorted(unknown)))
        selected = [r for r in selected if r['id'] in families]
    runner = Acceptance(output_dir, root)
    write(runner.output / 'requests.json', doc)
    results = [runner.family(row) for row in selected]
    report = {'schema_version': 'ir-workflow-acceptance/1.0', 'families_executed': len(results),
              'families_passed': sum(r['passed'] for r in results), 'all_27_families_executed': len(results) == 27,
              'contract_checks_passed': all(r['passed'] for r in results), 'full_blueprint_acceptance': False,
              'commands': len(runner.commands), 'command_failures': sum(not c['passed'] for c in runner.commands),
              'deterministic_seconds': round(sum(c['seconds'] for c in runner.commands), 6),
              'human_review_minutes': None, 'reviewer_rework': None, 'financial_cost': None,
              'natural_language_routing': 'separate-evaluation-required', 'source_authentication': 'not-established',
              'professional_acceptance': 'not-established', 'institutional_acceptance': 'not-established',
              'deployment_authorized': False, 'action_taken': False,
              'artifacts_sha256': {str(p.relative_to(runner.output)): hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in sorted(runner.output.rglob('*')) if p.is_file() and p.name != 'report.json'},
              'results': results, 'errors': [{'id': r['id'], 'error': r.get('error')} for r in results if not r['passed']]}
    write(runner.output / 'report.json', report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--output-dir', type=Path); group.add_argument('--report', type=Path)
    parser.add_argument('--requests', type=Path, default=MATRIX)
    parser.add_argument('--library-root', type=Path, default=ROOT)
    parser.add_argument('--families', help='Comma-separated R01...R27 subset; subsets never claim all-family coverage')
    args = parser.parse_args(argv)
    out = args.output_dir or args.report.parent
    report = run(out, args.requests, args.library_root, set(args.families.split(',')) if args.families else None)
    if args.report and args.report != out / 'report.json': write(args.report, report)
    print(json.dumps({k: v for k, v in report.items() if k not in ('results', 'artifacts_sha256')}, indent=2))
    return int(not report['contract_checks_passed'])


if __name__ == '__main__':
    raise SystemExit(main())
