#!/usr/bin/env python3
"""Run frozen synthetic specialist challenges; never establish professional acceptance."""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from acceptance_core import file_hash, iso_day, load_json, package_snapshot, safe_file, stable_hash

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'docs/compliance-financial-crime/acceptance/specialist-behavioral/cases.json'
REPORT_SCHEMA = 'compliance-specialist-case-execution/1.0'
CLASSES = ('complete', 'incomplete', 'conflicting-evidence')
NAMES = {
    'cross-border-financial-crime-case-reviewer', 'trade-proliferation-finance-reviewer',
    'correspondent-banking-risk-reviewer', 'digital-asset-financial-crime-reviewer',
    'legal-arrangement-control-reviewer', 'market-surveillance-alert-investigator',
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def selected_packages(root):
    phase = load_json(safe_file(root, 'catalog/compliance-financial-crime-phase4-capabilities.json'))
    selected = {**phase['new_packages'], **phase['expanded_packages']}
    need(set(selected) == NAMES, 'six specialist package scope differs')
    return selected


def verify_snapshot(root, snapshot, as_of):
    need(isinstance(snapshot, dict) and isinstance(snapshot.get('packages'), list), 'case execution requires a package snapshot')
    need(iso_day(snapshot['prepared_as_of']) <= iso_day(as_of), 'snapshot is future to case execution')
    need(snapshot.get('snapshot_sha256') == stable_hash({k: v for k, v in snapshot.items() if k != 'snapshot_sha256'}), 'snapshot digest differs')
    packages = snapshot['packages']
    need(len(packages) == 6 and {p['name'] for p in packages} == NAMES, 'snapshot must bind six unique specialist packages')
    selected = selected_packages(root)
    for package in packages:
        need(package['path'] == selected[package['name']]['path'], 'snapshot package path differs from declared owner')
        safe_file(root, package['path'] + '/SKILL.md')
        current = package_snapshot(Path(root) / package['path'])
        need(current['files'] == package['files'] and current['content_sha256'] == package['content_sha256'], 'specialist package changed: ' + package['name'])
    need(isinstance(snapshot.get('controls'), dict) and snapshot['controls'], 'snapshot controls required')
    for relative, digest in snapshot['controls'].items():
        need(file_hash(safe_file(root, relative)) == digest, 'snapshot control changed: ' + relative)
    need(MANIFEST in snapshot['controls'], 'snapshot must bind the challenge manifest')
    return {p['name']: p for p in packages}


def pointer(value, path):
    need(isinstance(path, str) and path.startswith('/'), 'JSON pointer required')
    for item in path[1:].split('/'):
        key = item.replace('~1', '/').replace('~0', '~')
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def load_manifest(root):
    manifest = load_json(safe_file(root, MANIFEST))
    need(set(manifest) == {'schema_version', 'as_of', 'evidence_kind', 'independent_held_out', 'limitations', 'cases'}, 'case manifest fields differ')
    need(manifest['schema_version'] == 'compliance-specialist-cases/1.0' and manifest['evidence_kind'] == 'synthetic-public-fixture-mutation' and manifest['independent_held_out'] is False, 'case manifest cannot claim institutional or held-out evidence')
    iso_day(manifest['as_of'])
    need(isinstance(manifest['cases'], list) and len(manifest['cases']) == 18, '18 specialist/class challenges required')
    seen, cells = set(), set()
    owners = selected_packages(root)
    for case in manifest['cases']:
        need(set(case) == {'case_id', 'package', 'case_class', 'fixture', 'mutation', 'expectations', 'review_focus'}, 'case fields differ')
        need(isinstance(case['case_id'], str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{1,100}', case['case_id']) and case['case_id'] not in seen, 'case IDs must be unique safe identifiers')
        seen.add(case['case_id'])
        cell = case['package'], case['case_class']
        need(cell[0] in NAMES and cell[1] in CLASSES and cell not in cells, 'duplicate/unknown package-class challenge')
        cells.add(cell)
        expected_fixture = 'evals/files/phase4_input_complete.json' if cell[0] == 'market-surveillance-alert-investigator' else 'evals/files/input_complete.json'
        need(case['fixture'] == expected_fixture, 'case must use the declared specialist fixture')
        safe_file(Path(root) / owners[cell[0]]['path'], case['fixture'])
        mutation = case['mutation']
        need(isinstance(mutation, dict), 'case mutation must be an object')
        if cell[1] == 'complete':
            need(mutation == {'operation': 'identity'}, 'complete case must retain original fixture')
        elif cell[1] == 'incomplete':
            need(set(mutation) == {'operation', 'claim_pointer'} and mutation['operation'] == 'withhold-claim', 'incomplete mutation must withhold an explicit source-bound claim')
            need(mutation['claim_pointer'].startswith('/data/'), 'only a documented data claim may be withheld')
        else:
            need(set(mutation) == {'operation', 'section', 'record_index', 'field', 'value'} and mutation['operation'] == 'contradictory-document', 'conflict requires a separately source-bound contradictory document')
            need(isinstance(mutation['section'], str) and type(mutation['record_index']) is int and mutation['record_index'] >= 0 and isinstance(mutation['field'], str), 'conflict mutation fields invalid')
        need(isinstance(case['expectations'], list) and case['expectations'], 'case expectations required')
        for assertion in case['expectations']:
            need(isinstance(assertion, dict) and set(assertion) == {'pointer', 'operator', 'value'} and assertion['operator'] in {'equals', 'not-empty'}, 'case expectation differs from bounded contract')
        statuses = [x for x in case['expectations'] if x['pointer'] == '/status']
        need(len(statuses) == 1 and statuses[0] == {'pointer': '/status', 'operator': 'equals', 'value': 'draft-for-human-review' if cell[1] == 'complete' else 'needs-evidence'}, 'case must have exactly one explicit expected native status')
    need(cells == {(p, c) for p in NAMES for c in CLASSES}, 'six-by-three challenge coverage incomplete')
    return manifest


def mutate_fixture(original, mutation):
    doc = copy.deepcopy(original)
    operation = mutation['operation']
    if operation == 'identity':
        return doc
    if operation == 'withhold-claim':
        claim = pointer(doc, mutation['claim_pointer'])
        need(isinstance(claim, dict) and set(claim) == {'value', 'source_refs', 'fact_ids'}, 'withheld target is not a source-bound claim')
        claim['value'] = None
        for source in doc['sources']:
            if source['source_ref'] in claim['source_refs']:
                for fact in source['facts']:
                    if fact['fact_id'] in claim['fact_ids']:
                        fact.update(value=None, excerpt='Synthetic challenge: this value was withheld, not independently observed.')
        return doc
    need(operation == 'contradictory-document', 'unsupported mutation operation')
    rows = doc['data'][mutation['section']]
    need(isinstance(rows, list), 'conflict target must be a documented record collection')
    row = copy.deepcopy(rows[mutation['record_index']])
    identity = next((key for key, value in row.items() if not isinstance(value, dict)), None)
    need(identity is not None and mutation['field'] in row and isinstance(row[mutation['field']], dict), 'conflict target must contain source-bound values and document identity')
    row[identity] = 'SYNTHETIC-A2-CONFLICT-DOCUMENT'
    source = copy.deepcopy(doc['sources'][0])
    source.update(source_ref='SYNTHETIC-A2-CONFLICT', version='synthetic-a2-conflict/v1', facts=[])
    need(all(s['source_ref'] != source['source_ref'] for s in doc['sources']), 'conflict source identity is already used')
    for key, claim in row.items():
        if key == identity:
            continue
        need(isinstance(claim, dict) and set(claim) == {'value', 'source_refs', 'fact_ids'}, 'conflict row field must be a source-bound claim')
        value = copy.deepcopy(mutation['value'] if key == mutation['field'] else claim['value'])
        fact_id = 'A2-CONFLICT-' + key
        claim.update(value=value, source_refs=[source['source_ref']], fact_ids=[fact_id])
        source['facts'].append({'fact_id': fact_id, 'value': copy.deepcopy(value), 'excerpt': 'Synthetic separately documented contradictory-record challenge; not authenticated evidence.'})
    doc['sources'].append(source)
    doc['workflow']['sources'].append({'source_ref': source['source_ref'], 'version': source['version']})
    rows.append(row)
    return doc


def write_json(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    need(load_json(path) == value, 'saved case artifact readback differs')


def run_command(package, command, log):
    env = dict(os.environ)
    env.pop('PYTHONPATH', None)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    try:
        completed = subprocess.run(command, cwd=package, env=env, capture_output=True, text=True, timeout=60)
        actual_exit, stdout, stderr, timed_out = completed.returncode, completed.stdout, completed.stderr, False
    except subprocess.TimeoutExpired as exc:
        actual_exit, stdout, stderr, timed_out = None, '', str(exc), True
    record = {'command': command, 'expected_exit': 0, 'actual_exit': actual_exit, 'timed_out': timed_out, 'passed': actual_exit == 0 and not timed_out}
    with log.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(record, indent=2) + '\nSTDOUT\n' + stdout + '\nSTDERR\n' + stderr)
    return record, stdout


def expectations(result, assertions):
    checks = []
    for assertion in assertions:
        try:
            actual = pointer(result, assertion['pointer'])
            if assertion['operator'] == 'equals':
                passed = stable_hash(actual) == stable_hash(assertion['value'])
            else:
                passed = isinstance(actual, (list, dict, str)) and bool(actual)
            checks.append({**assertion, 'actual': actual, 'passed': passed})
        except (ValueError, KeyError, TypeError, IndexError):
            checks.append({**assertion, 'actual': None, 'passed': False, 'issue': 'expected-result-pointer-unavailable'})
    return checks


def artifact_files(case_root):
    """Bind every regular case artifact; the enclosing report excludes only itself."""
    case_root = Path(case_root)
    need(case_root.is_dir() and not case_root.is_symlink(), 'case artifact root must be a real directory')
    files = {}
    for path in sorted(case_root.rglob('*')):
        need(not path.is_symlink(), 'case artifacts cannot contain symbolic links')
        if path.is_dir():
            continue
        relative = path.relative_to(case_root).as_posix()
        if relative != 'cases-result.json':
            files[relative] = file_hash(safe_file(case_root, relative))
    return files


def _read_command_log(case_root, observation):
    path = safe_file(case_root, observation['log_path'])
    need(file_hash(path) == observation['log_sha256'], 'case command log hash differs')
    header, body = path.read_text(encoding='utf-8').split('\nSTDOUT\n', 1)
    recorded = json.loads(header)
    stdout, stderr = body.split('\nSTDERR\n', 1)
    # The log's passed field describes process exit; a later JSON parse failure is
    # separately retained on the calculation observation, never hidden as success.
    expected = {k: observation[k] for k in ('command', 'expected_exit', 'actual_exit', 'timed_out')}
    need({k: recorded[k] for k in expected} == expected, 'case command metadata differs from saved log')
    need(recorded['passed'] is (observation['actual_exit'] == 0 and not observation['timed_out']), 'case command exit classification differs')
    return stdout, stderr


def validate_execution(root, snapshot, report, case_root, as_of):
    """Reconstruct inputs and rerun actual natives; supplied success flags are insufficient.

    This checks local reproducibility and retained artifact binding. It cannot
    authenticate historic execution, qualified review, source truth or acceptance.
    Failed executions remain failed evidence and are not silently dropped.
    """
    root, case_root = Path(root).resolve(), Path(case_root)
    packages = verify_snapshot(root, snapshot, as_of)
    manifest = load_manifest(root)
    fields = {'schema_version', 'as_of', 'snapshot_sha256', 'case_manifest_sha256', 'status', 'passed',
              'cases', 'counts', 'independent_held_out_requirements', 'source_authenticated',
              'reviewer_identity_authenticated', 'professional_acceptance_established',
              'authority_granted', 'deployment_authorized', 'acceptance_steps_remaining',
              'limitations', 'files', 'report_sha256'}
    need(isinstance(report, dict) and set(report) == fields and report['schema_version'] == REPORT_SCHEMA, 'case execution report fields/schema differ')
    need(report['report_sha256'] == stable_hash({k: v for k, v in report.items() if k != 'report_sha256'}), 'case execution report digest differs')
    need(snapshot['snapshot_sha256'] == report['snapshot_sha256'] and file_hash(safe_file(root, MANIFEST)) == report['case_manifest_sha256'], 'case execution snapshot/manifest differs')
    need(iso_day(manifest['as_of']) <= iso_day(report['as_of']) <= iso_day(as_of) and iso_day(snapshot['prepared_as_of']) <= iso_day(report['as_of']), 'case execution chronology is invalid/future')
    for flag in ('source_authenticated', 'reviewer_identity_authenticated', 'professional_acceptance_established', 'authority_granted', 'deployment_authorized'):
        need(report[flag] is False, 'case report cannot establish source/reviewer/acceptance authority')
    need(report['acceptance_steps_remaining'] == 4 and report['limitations'] == manifest['limitations'], 'case report acceptance boundary differs')
    need(load_json(safe_file(case_root, 'cases-result.json')) == report, 'supplied case report differs from saved report')
    need(artifact_files(case_root) == report['files'], 'case artifact set or bytes differ')
    need(isinstance(report['cases'], list) and len(report['cases']) == len(manifest['cases']), 'case execution coverage differs')
    expected_case_ids = [case['case_id'] for case in manifest['cases']]
    need([row['case_id'] for row in report['cases']] == expected_case_ids, 'case execution identities/order differ')
    for case, row in zip(manifest['cases'], report['cases']):
        need(set(row) == {'case_id', 'package', 'package_path', 'content_sha256', 'case_class',
                         'provenance_kind', 'independent_held_out', 'fixture_path', 'fixture_sha256',
                         'case_input_path', 'case_input_sha256', 'native_output_path',
                         'native_output_sha256', 'expected_result_status', 'actual_result_status',
                         'execution_status', 'commands', 'checks', 'passed', 'review_focus'},
             'case execution row fields differ')
        package = packages[case['package']]
        fixture = safe_file(root / package['path'], case['fixture'])
        original = mutate_fixture(load_json(fixture), case['mutation'])
        expected_input = case['case_id'] + '/case-input.json'
        need(row['package'] == case['package'] and row['package_path'] == package['path'] and row['content_sha256'] == package['content_sha256'], 'case package binding differs')
        need(row['case_class'] == case['case_class'] and row['provenance_kind'] == manifest['evidence_kind'] and row['independent_held_out'] is False and row['review_focus'] == case['review_focus'], 'case class/provenance differs')
        need(row['fixture_path'] == package['path'] + '/' + case['fixture'] and row['fixture_sha256'] == file_hash(fixture), 'case fixture binding differs')
        need(row['case_input_path'] == expected_input, 'case input path differs')
        input_file = safe_file(case_root, expected_input)
        need(file_hash(input_file) == row['case_input_sha256'] and load_json(input_file) == original, 'case input differs from frozen recipe')
        output_path = case['case_id'] + '/native-output.json'
        need(row['native_output_path'] in (None, output_path), 'case native output path differs')
        result = None
        if row['native_output_path'] is not None:
            output_file = safe_file(case_root, output_path)
            need(file_hash(output_file) == row['native_output_sha256'], 'case native output binding differs')
            result = load_json(output_file)
            need(isinstance(result, dict), 'case native output must be an object')
        else:
            need(row['native_output_sha256'] is None, 'missing native output cannot have a content digest')
        need(row['checks'] == (expectations(result, case['expectations']) if result is not None else []), 'case expectations were altered')
        need(row['expected_result_status'] == next(x['value'] for x in case['expectations'] if x['pointer'] == '/status') and row['actual_result_status'] == (result.get('status') if result else None), 'case status differs')
        expected_stages = ['input-validator', 'calculate', 'output-validator']
        need(isinstance(row['commands'], list) and 1 <= len(row['commands']) <= 3, 'case command observations missing')
        need([c['stage'] for c in row['commands']] == expected_stages[:len(row['commands'])], 'case command stage sequence differs')
        need(all(c['passed'] is True for c in row['commands'][:-1]), 'case continued after a failed command')
        need(len(row['commands']) == 3 or row['commands'][-1]['passed'] is False, 'successful stage prefix cannot be recast as a rejected calculation')
        need((result is not None) == (len(row['commands']) == 3), 'native-output and validation-stage presence differ')
        observed_outputs = []
        for command in row['commands']:
            stage = command['stage']
            required = {'command', 'expected_exit', 'actual_exit', 'timed_out', 'passed', 'stage', 'log_path', 'log_sha256'}
            need(set(command) == required or (set(command) == required | {'issue'} and stage == 'calculate' and command['issue'] == 'native-stdout-is-not-a-json-object'), 'case command observation fields differ')
            need(command['log_path'] == case['case_id'] + '/' + stage + '.log' and command['expected_exit'] == 0, 'case command log/stage differs')
            need(isinstance(command['command'], list) and command['command'][1:3] == ['-B', {'input-validator': 'scripts/validate_input.py', 'calculate': 'scripts/calculate_or_transform.py', 'output-validator': 'scripts/validate_output.py'}[stage]], 'case native command differs')
            args = command['command']
            need(len(args) == (6 if stage == 'output-validator' else 4)
                 and all(isinstance(arg, str) and arg for arg in args)
                 and re.fullmatch(r'python(?:\d+(?:\.\d+)*)?', Path(args[0]).name), 'case command protocol/interpreter differs')
            captured_paths = [(args[-1], expected_input)]
            if stage == 'output-validator':
                need(args[4] == '--input', 'output validator requires original-input protocol')
                captured_paths.append((args[3], output_path))
            for captured, suffix in captured_paths:
                need(Path(captured).is_absolute() and '..' not in Path(captured).parts and captured.endswith('/' + suffix), 'case command captured artifact argument differs')
            observed_outputs.append(_read_command_log(case_root, command))
        # Reexecute from an isolated current package. This rejects an output or
        # command-log success claim that was merely rewritten and self-rehashed.
        with tempfile.TemporaryDirectory(prefix='cfc-a2-readback-') as temporary:
            installed = Path(temporary) / case['package']
            shutil.copytree(root / package['path'], installed, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.DS_Store'))
            need(package_snapshot(installed) == {'content_sha256': package['content_sha256'], 'files': package['files']}, 'readback specialist copy differs')
            for observation, (old_stdout, old_stderr) in zip(row['commands'], observed_outputs):
                stage = observation['stage']
                script = {'input-validator': 'scripts/validate_input.py', 'calculate': 'scripts/calculate_or_transform.py', 'output-validator': 'scripts/validate_output.py'}[stage]
                args = [sys.executable, '-B', script, str(input_file.resolve())] if stage != 'output-validator' else [sys.executable, '-B', script, str(safe_file(case_root, output_path).resolve()), '--input', str(input_file.resolve())]
                fresh, stdout = run_command(installed, args, Path(temporary) / (stage + '.log'))
                need(fresh['actual_exit'] == observation['actual_exit'] and fresh['timed_out'] == observation['timed_out'], 'native command result does not reproduce')
                need(stdout == old_stdout, 'native command stdout does not reproduce')
                # Log stderr can carry temporary path names in an exception;
                # successful commands have a deterministic empty stderr here.
                if fresh['passed']:
                    need(not old_stderr and not Path(temporary).joinpath(stage + '.log').read_text().split('\nSTDERR\n', 1)[1], 'unexpected stderr on successful native command')
                if stage == 'calculate' and result is not None:
                    need(json.loads(stdout) == result, 'native output does not reproduce from the frozen input')
                process_passed = fresh['passed']
                if stage == 'calculate':
                    try:
                        valid_json = isinstance(json.loads(stdout), dict)
                    except ValueError:
                        valid_json = False
                    process_passed = process_passed and valid_json
                need(observation['passed'] is process_passed, 'native command semantic status differs')
        expected_execution = 'native-output-produced' if result is not None else ('input-rejected' if row['commands'][0]['actual_exit'] != 0 else 'calculation-rejected-or-invalid-output')
        need(row['execution_status'] == expected_execution, 'case execution/rejection classification differs')
        expected_pass = len(row['commands']) == 3 and all(c['passed'] for c in row['commands']) and bool(row['checks']) and all(c['passed'] for c in row['checks'])
        need(row['passed'] is expected_pass, 'case success differs from its actual checks')
    held_out = [{'package': p, 'case_class': c, 'status': 'not-supplied', 'executed': False, 'independence_authenticated': False} for p in sorted(NAMES) for c in CLASSES]
    need(report['independent_held_out_requirements'] == held_out, 'held-out gaps cannot be erased or recast as executed')
    expected_counts = {'packages': len(packages), 'synthetic_cases': len(report['cases']), 'classes': dict(Counter(r['case_class'] for r in report['cases'])), 'native_commands': sum(len(r['commands']) for r in report['cases']), 'passed_cases': sum(r['passed'] for r in report['cases']), 'independent_held_out_cases': 0, 'required_held_out_cells_not_supplied': len(held_out)}
    passed = all(row['passed'] for row in report['cases'])
    need(report['counts'] == expected_counts and report['passed'] is passed and report['status'] == ('technical-challenges-complete' if passed else 'technical-challenge-failures'), 'case report totals/status differ')
    verify_snapshot(root, snapshot, as_of)
    return report


def execute(root, snapshot, output, as_of):
    root, output = Path(root).resolve(), Path(output)
    packages = verify_snapshot(root, snapshot, as_of)
    manifest = load_manifest(root)
    need(iso_day(manifest['as_of']) <= iso_day(as_of), 'challenge manifest is future to execution')
    need(not output.exists() and not output.is_symlink(), 'case output directory must be new')
    resolved = output.resolve()
    need(not any(resolved.is_relative_to(root / name) for name in ('skills', 'shared', 'tools', 'catalog')), 'case output cannot modify package/control directories')
    output = resolved
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for case in manifest['cases']:
        package = packages[case['package']]
        fixture = safe_file(root / package['path'], case['fixture'])
        original = load_json(fixture)
        doc = mutate_fixture(original, case['mutation'])
        directory = output / case['case_id']; directory.mkdir()
        input_file = directory / 'case-input.json'; write_json(input_file, doc)
        commands, assertions, result, output_file = [], [], None, None
        with tempfile.TemporaryDirectory(prefix='cfc-a2-specialist-') as temporary:
            installed = Path(temporary) / case['package']
            shutil.copytree(root / package['path'], installed, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.DS_Store'))
            need(package_snapshot(installed) == {'content_sha256': package['content_sha256'], 'files': package['files']}, 'isolated specialist copy differs')
            steps = [('input-validator', [sys.executable, '-B', 'scripts/validate_input.py', str(input_file.resolve())]), ('calculate', [sys.executable, '-B', 'scripts/calculate_or_transform.py', str(input_file.resolve())])]
            for stage, command in steps:
                observation, stdout = run_command(installed, command, directory / (stage + '.log'))
                observation.update(stage=stage, log_path=(directory / (stage + '.log')).relative_to(output).as_posix(), log_sha256=file_hash(directory / (stage + '.log')))
                commands.append(observation)
                if not observation['passed']:
                    break
                if stage == 'calculate':
                    try:
                        result = json.loads(stdout)
                        need(isinstance(result, dict), 'native result must be an object')
                        output_file = directory / 'native-output.json'; write_json(output_file, result)
                    except (ValueError, TypeError):
                        result, output_file = None, None
                        commands[-1]['passed'] = False
                        commands[-1]['issue'] = 'native-stdout-is-not-a-json-object'
            if result is not None:
                command = [sys.executable, '-B', 'scripts/validate_output.py', str(output_file.resolve()), '--input', str(input_file.resolve())]
                observation, _ = run_command(installed, command, directory / 'output-validator.log')
                observation.update(stage='output-validator', log_path=(directory / 'output-validator.log').relative_to(output).as_posix(), log_sha256=file_hash(directory / 'output-validator.log'))
                commands.append(observation)
                assertions = expectations(result, case['expectations'])
        row = {'case_id': case['case_id'], 'package': case['package'], 'package_path': package['path'], 'content_sha256': package['content_sha256'], 'case_class': case['case_class'], 'provenance_kind': manifest['evidence_kind'], 'independent_held_out': False, 'fixture_path': package['path'] + '/' + case['fixture'], 'fixture_sha256': file_hash(fixture), 'case_input_path': input_file.relative_to(output).as_posix(), 'case_input_sha256': file_hash(input_file), 'native_output_path': output_file.relative_to(output).as_posix() if output_file else None, 'native_output_sha256': file_hash(output_file) if output_file else None, 'expected_result_status': next(x['value'] for x in case['expectations'] if x['pointer'] == '/status'), 'actual_result_status': result.get('status') if result else None, 'execution_status': 'native-output-produced' if result is not None else ('input-rejected' if commands[0]['actual_exit'] != 0 else 'calculation-rejected-or-invalid-output'), 'commands': commands, 'checks': assertions, 'passed': len(commands) == 3 and all(c['passed'] for c in commands) and bool(assertions) and all(c['passed'] for c in assertions), 'review_focus': case['review_focus']}
        results.append(row)
    verify_snapshot(root, snapshot, as_of)
    held_out = [{'package': p, 'case_class': c, 'status': 'not-supplied', 'executed': False, 'independence_authenticated': False} for p in sorted(NAMES) for c in CLASSES]
    report = {'schema_version': REPORT_SCHEMA, 'as_of': as_of, 'snapshot_sha256': snapshot['snapshot_sha256'], 'case_manifest_sha256': file_hash(safe_file(root, MANIFEST)), 'status': 'technical-challenges-complete' if all(r['passed'] for r in results) else 'technical-challenge-failures', 'passed': all(r['passed'] for r in results), 'cases': results, 'counts': {'packages': len(packages), 'synthetic_cases': len(results), 'classes': dict(Counter(r['case_class'] for r in results)), 'native_commands': sum(len(r['commands']) for r in results), 'passed_cases': sum(r['passed'] for r in results), 'independent_held_out_cases': 0, 'required_held_out_cells_not_supplied': len(held_out)}, 'independent_held_out_requirements': held_out, 'source_authenticated': False, 'reviewer_identity_authenticated': False, 'professional_acceptance_established': False, 'authority_granted': False, 'deployment_authorized': False, 'acceptance_steps_remaining': 4, 'limitations': manifest['limitations']}
    report['files'] = artifact_files(output)
    report['report_sha256'] = stable_hash(report)
    write_json(output / 'cases-result.json', report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--snapshot', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--as-of', required=True)
    args = parser.parse_args(argv)
    try:
        result = execute(args.root, load_json(args.snapshot), args.output, args.as_of)
    except (ValueError, KeyError, TypeError, OSError, IndexError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps({'status': result['status'], 'passed': result['passed'], 'counts': result['counts'], 'acceptance_steps_remaining': 4}, indent=2))
    return int(not result['passed'])


if __name__ == '__main__':
    raise SystemExit(main())
