#!/usr/bin/env python3
"""Version-bound supplied scenarios using installed native engines, offline only."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from analysis_contract import validate_base, evidence_gaps, references, number, require, load_json
from native_integrity import attach_source, canonical_hash, validate_reconstruction

VERSION = '1.0.0'
PACKAGES = {
    'workflow': 'scenario-sensitivity-generator',
    'operating': 'three-statement-model-builder',
    'valuation': 'dcf-modeler',
    'credit': 'issuer-credit-researcher',
    'handoff': 'investment-research-router',
}
CONTEXT = ('subject', 'as_of', 'use_on', 'knowledge_cutoff', 'purpose', 'audience',
           'information_barrier', 'sources', 'evidence_refs', 'pre_event', 'event_time')
OPERATING = {'revenue_growth', 'gross_margin', 'opex_pct_revenue', 'depreciation_rate',
             'capex_pct_revenue', 'dso', 'dio', 'dpo', 'other_current_assets_pct_revenue',
             'other_current_liabilities_pct_revenue', 'tax_rate', 'interest_rate',
             'debt_repayment', 'dividend_payout_ratio'}
VALUATION = {'wacc', 'terminal_growth'}
CREDIT = {'ebitda', 'gross_debt', 'unrestricted_cash', 'interest_expense',
          'operating_cash_flow', 'capex', 'funds_from_operations'}
TIMEOUT = 30


def text(value, label):
    require(isinstance(value, str) and bool(value.strip()), label + ' required')


def package(root, name, expected_version):
    """Check exact installed files and request-pinned native package version."""
    root = Path(root).resolve()
    folder = root / 'skills/investment-research' / name
    require(folder.is_dir() and folder.resolve().is_relative_to(root),
            'required installed package unavailable: ' + name)
    manifest_path = folder / 'references/package-manifest.json'
    require(manifest_path.is_file(), 'package manifest unavailable: ' + name)
    manifest = load_json(manifest_path.read_text())
    require(manifest.get('skill') == name and isinstance(manifest.get('files'), dict),
            'package manifest identity/shape mismatch: ' + name)
    actual = {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in folder.rglob('*') if p.is_file() and p != manifest_path
              and '__pycache__' not in p.parts and p.name != '.DS_Store' and p.suffix != '.pyc'}
    require(actual == manifest['files'], 'package manifest drift: ' + name)
    require(all((folder / rel).resolve().is_relative_to(folder.resolve()) for rel in actual),
            'unsafe package file path')
    match = re.search(r'^  aws-fsi-version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$',
                      (folder / 'SKILL.md').read_text(), re.MULTILINE)
    require(match is not None and match[1] == expected_version,
            'expected package version differs: ' + name)
    return folder, {'package': name, 'package_version': match[1],
                    'manifest_hash': canonical_hash(manifest)}


def invoke(folder, script, document, original=None, library_root=None):
    with tempfile.TemporaryDirectory(prefix='ir-integrated-scenario-') as tmp:
        path = Path(tmp) / 'document.json'
        path.write_text(json.dumps(document, allow_nan=False))
        args = [sys.executable, '-B', str(folder / 'scripts' / script), str(path)]
        if original is not None:
            retained = Path(tmp) / 'original.json'
            retained.write_text(json.dumps(original, allow_nan=False))
            args += ['--input', str(retained)]
        if library_root is not None:
            args += ['--library-root', str(library_root)]
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')}
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        try:
            result = subprocess.run(args, cwd=folder, text=True, capture_output=True,
                                    env=env, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            raise ValueError('native command timed out: ' + folder.name + '/' + script) from None
        require(result.returncode == 0,
                'native command rejected: ' + folder.name + '/' + script + ': ' +
                (result.stdout + result.stderr)[:900])
        if script in ('calculate_or_transform.py', 'review_handoff.py') and original is None:
            value = load_json(result.stdout)
            require(isinstance(value, dict), 'native result must be an object')
            return value


def native(folder, document):
    invoke(folder, 'validate_input.py', document)
    output = invoke(folder, 'calculate_or_transform.py', document)
    invoke(folder, 'validate_output.py', output, document)
    return output


def branch_context(branch, doc, operating):
    if branch == 'credit':
        f = doc['financials']
        return {'period': copy.deepcopy(f['period']),
                'basis': {k: f[k] for k in ('currency', 'unit', 'accounting_basis', 'consolidation_scope')},
                'measure_kind': 'reported-input-sensitivity'}
    model = operating['model_input']
    first = model['historical']['year'] + 1
    last = first + model['forecast_years'] - 1
    return {'period': {'start': f'{first}-01-01', 'end': f'{last}-12-31', 'fiscal_calendar_id': 'calendar'},
            'basis': {'currency': doc['currency'], 'unit': doc['units'],
                      'accounting_basis': doc['accounting_basis'], 'consolidation_scope': doc['consolidation_scope']},
            'measure_kind': 'forecast-assumption'}


def leaf(doc, branch, field):
    if branch == 'operating':
        return doc['model_input']['drivers'][field]['value']
    if branch == 'credit':
        return doc['financials'].get(field)
    return doc[field]


def set_leaf(doc, branch, field, value):
    if branch == 'operating':
        doc['model_input']['drivers'][field]['value'] = value
    elif branch == 'credit':
        doc['financials'][field] = value
    else:
        doc[field] = value


def validate_request(doc, root):
    validate_base(doc)
    require(doc.get('schema_version') == 'ir-integrated-scenarios/1.0', 'integrated scenario schema required')
    require(not evidence_gaps(doc), 'scenario evidence ineligible; no computation released')
    for key in ('scenario_set_id', 'scenario_set_version'):
        text(doc.get(key), key)
    baseline = doc.get('baseline')
    require(isinstance(baseline, dict), 'baseline required')
    for key in ('baseline_id', 'version'):
        text(baseline.get(key), 'baseline.' + key)
    pins = doc.get('expected_package_versions')
    require(isinstance(pins, dict) and set(pins) == set(PACKAGES), 'exact expected_package_versions required')
    packages = {}; records = {}
    for role, name in PACKAGES.items():
        packages[role], records[role] = package(root, name, pins[role])
    require(packages['workflow'].resolve() == Path(__file__).resolve().parents[1],
            'executing workflow must be the verified installed package')
    models = baseline.get('models')
    require(isinstance(models, dict) and set(models) == {'operating', 'valuation', 'credit'},
            'explicit operating, valuation and credit baseline models required')
    inputs = {}
    for branch, model in models.items():
        require(isinstance(model, dict), 'model declaration required')
        for key in ('model_id', 'model_version'):
            text(model.get(key), branch + '.' + key)
        value = model.get('input'); validate_base(value)
        require(value.get('schema_version') == 'ir-phase2/1.0', 'current native analytical contract required')
        for key in CONTEXT:
            require(value.get(key) == doc.get(key), branch + ' context differs: ' + key)
        require(not evidence_gaps(value), branch + ' evidence ineligible')
        inputs[branch] = value
    require(inputs['valuation'].get('forecast_rows') == [],
            'valuation forecast_rows must be explicitly empty for reviewed operating projection')
    require(inputs['operating'].get('issuer_type') == inputs['valuation'].get('issuer_type') == 'nonfinancial-corporate',
            'only corporate operating/valuation integration supported')
    require(inputs['credit'].get('issuer_profile') == 'nonfinancial-corporate', 'only corporate issuer-credit supported')
    contexts = {k: branch_context(k, value, inputs['operating']) for k, value in inputs.items()}
    require(contexts['operating'] == contexts['valuation'], 'operating/valuation period or basis mismatch')
    # Credit remains its explicitly supplied reported-period sensitivity. There is
    # no forecast-to-reported bridge or invented EBITDA/debt/economic-event ledger.
    drivers = doc.get('drivers'); require(isinstance(drivers, list) and bool(drivers), 'driver declarations required')
    indexed = {}; targets = set()
    for row in drivers:
        require(isinstance(row, dict), 'driver must be an object')
        for key in ('driver_id', 'claim_id', 'claim_version'):
            text(row.get(key), key)
        require(row['driver_id'] not in indexed, 'duplicate driver_id')
        references(doc, row.get('evidence_refs'), 'driver evidence'); require(bool(row['evidence_refs']), 'driver evidence required')
        mappings = row.get('mappings'); require(isinstance(mappings, list) and bool(mappings), 'explicit driver mappings required')
        common = None
        for mapping in mappings:
            require(isinstance(mapping, dict), 'mapping must be an object')
            branch, field = mapping.get('branch'), mapping.get('field')
            allowed = {'operating': OPERATING, 'valuation': VALUATION, 'credit': CREDIT}
            require(branch in allowed and field in allowed[branch], 'unsupported driver mapping')
            require((branch, field) not in targets, 'overlapping driver target')
            targets.add((branch, field))
            require(mapping.get('context') == contexts[branch], 'driver mapping period/basis mismatch')
            require(common is None or common == mapping['context'], 'cross-period/basis driver mapping unsupported')
            common = mapping['context']
            require('baseline_value' in mapping and canonical_hash(mapping['baseline_value']) == canonical_hash(leaf(inputs[branch], branch, field)),
                    'driver baseline value differs from immutable model')
        indexed[row['driver_id']] = row
    scenarios = doc.get('scenarios'); require(isinstance(scenarios, list) and 1 <= len(scenarios) <= 10, 'one to ten scenarios required')
    ids = {baseline['baseline_id']}
    for scenario in scenarios:
        require(isinstance(scenario, dict), 'scenario must be an object')
        for key in ('scenario_id', 'scenario_version'):
            text(scenario.get(key), key)
        require(scenario['scenario_id'] not in ids, 'duplicate scenario identity'); ids.add(scenario['scenario_id'])
        assumptions = scenario.get('assumptions'); require(isinstance(assumptions, list) and bool(assumptions), 'scenario assumptions required')
        seen = set()
        for assumption in assumptions:
            require(isinstance(assumption, dict), 'assumption must be an object')
            driver_id = assumption.get('driver_id')
            require(driver_id in indexed and driver_id not in seen, 'unknown/duplicate scenario driver'); seen.add(driver_id)
            for key in ('claim_id', 'claim_version'):
                text(assumption.get(key), 'scenario ' + key)
            references(doc, assumption.get('evidence_refs'), 'scenario evidence'); require(bool(assumption['evidence_refs']), 'scenario evidence required')
            require('value' in assumption, 'scenario value required; use explicit null for unknown credit evidence')
            mappings = indexed[driver_id]['mappings']
            number(assumption['value'], 'scenario value', nullable=all(m['branch'] == 'credit' for m in mappings))
    return packages, records, inputs, contexts, indexed


def compute(doc, library_root):
    root = Path(library_root).resolve()
    packages, records, originals, contexts, drivers = validate_request(doc, root)
    original_hash = canonical_hash(doc)
    runs = []; issues = list(doc.get('unresolved_issues', []))
    cases = [{'scenario_id': doc['baseline']['baseline_id'], 'scenario_version': doc['baseline']['version'], 'assumptions': []}] + doc['scenarios']
    for case in cases:
        inputs = copy.deepcopy(originals); changes = []
        for candidate in inputs.values():
            candidate['unresolved_issues'] = sorted(set(candidate.get('unresolved_issues', []) + doc.get('unresolved_issues', [])))
        for assumption in case['assumptions']:
            driver = drivers[assumption['driver_id']]
            for mapping in driver['mappings']:
                branch, field = mapping['branch'], mapping['field']
                before = leaf(inputs[branch], branch, field)
                set_leaf(inputs[branch], branch, field, assumption['value'])
                changes.append({'driver_id': driver['driver_id'], 'branch': branch, 'field': field,
                                'before': before, 'after': assumption['value'], 'context': mapping['context'],
                                'baseline_claim_id': driver['claim_id'], 'baseline_claim_version': driver['claim_version'],
                                'claim_id': assumption['claim_id'], 'claim_version': assumption['claim_version'],
                                'evidence_refs': assumption['evidence_refs']})
        operating = native(packages['operating'], inputs['operating'])
        handoff_request = {'adapter_id': 'forecast-to-dcf', 'producer_input': inputs['operating'],
                           'producer_output': operating, 'receiver_input': inputs['valuation']}
        handoff = invoke(packages['handoff'], 'review_handoff.py', handoff_request, library_root=root)
        invoke(packages['handoff'], 'review_handoff.py', handoff, handoff_request, library_root=root)
        require(handoff.get('adapter_id') == 'forecast-to-dcf' and handoff.get('status') == 'validated-native-handoff',
                'reviewed forecast handoff did not complete')
        require(handoff.get('producer') == PACKAGES['operating'] and handoff.get('receiver') == PACKAGES['valuation']
                and handoff.get('package_manifest_hashes') == {'producer': records['operating']['manifest_hash'],
                                                               'receiver': records['valuation']['manifest_hash']},
                'reviewed handoff must use the pinned canonical operating/valuation packages')
        credit = native(packages['credit'], inputs['credit'])
        outputs = {'operating': operating, 'valuation': handoff['receiver_output']}
        run_issues = sorted(set(issue for out in [*outputs.values(), credit] for issue in out.get('unresolved_issues', [])))
        issues.extend(case['scenario_id'] + ': ' + issue for issue in run_issues)
        runs.append({'scenario_id': case['scenario_id'], 'scenario_version': case['scenario_version'],
                     'baseline_id': doc['baseline']['baseline_id'], 'baseline_version': doc['baseline']['version'],
                     'changes': changes, 'native_outputs': outputs,
                     'credit_sensitivity': {
                         'effect_basis': 'hypothetical-reported-period-sensitivity' if case['assumptions'] else 'supplied-reported-baseline',
                         'eligible_as_reported_evidence': False, 'eligible_for_native_handoff': False,
                         'original_reported_input_hash': canonical_hash(originals['credit']),
                         'candidate_input_hash': canonical_hash(inputs['credit']),
                         'native_output_hash': canonical_hash(credit),
                         'native_method_id': credit['method_id'], 'native_method_version': credit['method_version'],
                         'hypothetical_results': credit['results'], 'unresolved_issues': credit['unresolved_issues'],
                         'native_status_for_supplied_scope': credit['status']},
                     'native_input_hashes': {'operating': canonical_hash(inputs['operating']),
                                             'valuation': canonical_hash(handoff['receiver_input']),
                                             'credit': canonical_hash(inputs['credit'])},
                     'reviewed_handoff': {k: handoff[k] for k in ('adapter_id', 'adapter_method_version', 'adapter_implementation_hash',
                                                                 'registry_hash', 'package_manifest_hashes', 'producer_input_hash',
                                                                 'producer_output_hash', 'mapping_exclusions')},
                     'status': 'partial' if run_issues else 'complete-for-supplied-scope', 'unresolved_issues': run_issues})
    require(canonical_hash(doc) == original_hash, 'original request mutated')
    # Recheck dependencies after execution; a mid-run source change invalidates
    # the batch instead of silently combining different native implementations.
    for role, name in PACKAGES.items():
        _, after = package(root, name, doc['expected_package_versions'][role])
        require(after == records[role], 'package changed during scenario execution: ' + name)
    result = {'schema_version': 'ir-integrated-scenario-result/1.0', 'method_id': PACKAGES['workflow'],
              'method_version': VERSION, 'request_id': doc['request_id'],
              'scenario_set_id': doc['scenario_set_id'], 'scenario_set_version': doc['scenario_set_version'],
              'baseline_hash': canonical_hash(doc['baseline']), 'package_records': records,
              'model_identities': {k: {field: v[field] for field in ('model_id', 'model_version')}
                                   for k, v in doc['baseline']['models'].items()},
              'branch_contexts': contexts, 'runs': runs,
              'status': 'partial' if issues else 'complete-for-supplied-scope', 'unresolved_issues': sorted(set(issues)),
              'scope': 'Reviewed operating forecasts to DCF; separately supplied reported-period credit sensitivities. No forecast-to-credit mapping or cross-period aggregation.',
              'source_assurance': 'supplied-not-authenticated', 'professional_acceptance': 'not-established',
              'authority_granted': False, 'action_taken': False, 'approval': 'not_requested',
              'execution': 'offline-native-computation-only', 'live_records_changed': False}
    return attach_source(result, doc)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', nargs='?', type=Path)
    parser.add_argument('--library-root', type=Path)
    parser.add_argument('--validate-input', type=Path)
    parser.add_argument('--validate-output', type=Path)
    parser.add_argument('--input', type=Path)
    args = parser.parse_args(argv)
    try:
        require(args.library_root is not None, 'explicit --library-root with installed native dependencies required')
        require(sum(x is not None for x in (args.request, args.validate_input, args.validate_output)) == 1,
                'select exactly one request, --validate-input or --validate-output')
        if args.validate_output:
            require(args.input is not None, 'detached --input ORIGINAL required')
            output = load_json(args.validate_output.read_text()); original = load_json(args.input.read_text())
            errors = []
            validate_reconstruction(output, lambda d: compute(d, args.library_root), errors, original)
            require(not errors, '; '.join(errors))
            print('integrated scenario output validation: 0 error(s)')
        else:
            require(args.input is None, '--input is only valid for output reconstruction')
            doc = load_json((args.request or args.validate_input).read_text())
            if args.validate_input:
                # Run the same complete native checks as computation: a structural
                # envelope pass must not masquerade as valid engine inputs.
                compute(doc, args.library_root)
                print('integrated scenario input validation: 0 error(s); native branches validated')
            else:
                print(json.dumps(compute(doc, args.library_root), indent=2, allow_nan=False))
        return 0
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError, OSError) as exc:
        print('ERROR:', str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
