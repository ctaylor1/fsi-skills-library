#!/usr/bin/env python3
"""Prepare and inspect versioned A3 operational evidence locally."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from acceptance_core import DIGEST, assess_records, file_hash, iso_day, known, load_json, safe_file, stable_hash
from compliance_source_acceptance import (
    ROOT, SCOPE_FIELDS as INSTITUTION_FIELDS, build_snapshot as build_source_snapshot,
    display_cell, need, new_output, write_json,
)
from compliance_specialist_acceptance import CONTROLS as SPECIALIST_CONTROLS

BASE = 'docs/compliance-financial-crime/acceptance/deployment-operations'
SNAPSHOT = 'compliance-deployment-operations-snapshot/1.0'
RECORDS = 'compliance-deployment-operations-records/1.0'
ASSESSMENT = 'compliance-deployment-operations-assessment/1.0'
SCOPE_FIELDS = (*INSTITUTION_FIELDS, 'environment_id', 'release_id', 'configuration_sha256', 'service_principal_id')
GATES = ('tools', 'safety-compliance', 'operations')
CONTROLS = (
    'tools/compliance_deployment_acceptance.py', 'tools/test_compliance_deployment_acceptance.py',
    'tools/compliance_operations_rehearsal.py', 'tools/test_compliance_operations_rehearsal.py',
    BASE + '/requirements.json', BASE + '/README.md', BASE + '/RUNBOOK.md',
    BASE + '/scope-template.json', BASE + '/records-template.json',
)
PRIOR_EVIDENCE = tuple(
    f'docs/compliance-financial-crime/acceptance/{step}-2026-11-06/{artifact}'
    for step in ('a1', 'a2')
    for artifact in ('prepared/assessment.json', 'verification/result.json')
)
LIMITATIONS = [
    'Local rehearsals exercise installed package controls with synthetic inputs. Enterprise integration, service identity, source entitlement, monitoring, failover and rollback require evidence from the actual environment.',
    'Configuration and attachment checks establish local byte consistency. Institutional owners establish legality, completeness, reviewer identity and the validity of control observations.',
    'Missing, negative and competing reviews remain open for adjudication. Positive records remain supplied-unverified.',
    'A1 source and method acceptance, A2 specialist and behavioral acceptance, and A4 release signoff remain independently owned.',
]


def build_snapshot(root, as_of):
    root = Path(root).resolve()
    snapshot = build_source_snapshot(root, as_of)
    snapshot['schema_version'] = SNAPSHOT
    for path in sorted(set(SPECIALIST_CONTROLS + CONTROLS + PRIOR_EVIDENCE)):
        snapshot['controls'][path] = file_hash(safe_file(root, path))
    snapshot.pop('snapshot_sha256')
    snapshot['snapshot_sha256'] = stable_hash(snapshot)
    return snapshot


def validate_snapshot(root, snapshot, as_of):
    need(isinstance(snapshot, dict) and snapshot.get('schema_version') == SNAPSHOT, 'A3 snapshot required')
    need(iso_day(snapshot['prepared_as_of']) <= iso_day(as_of), 'snapshot is dated after assessment')
    need(snapshot == build_snapshot(root, snapshot['prepared_as_of']), 'current package or control bytes differ from A3 snapshot')


def scope_contract(scope):
    need(isinstance(scope, dict) and set(scope) == set(SCOPE_FIELDS), 'exact A3 scope fields required')
    need(all(value is None or known(value) for value in scope.values()), 'scope values require known text or null')
    for field in ('environment_id', 'release_id', 'service_principal_id'):
        value = scope[field]
        need(value is None or (value.strip() == value and value.lower() not in {
            'latest', 'current', 'default', 'any', 'all'
        } and '*' not in value and '?' not in value and value.isprintable()), f'{field} must identify a pinned target')
    digest = scope['configuration_sha256']
    need(digest is None or DIGEST.fullmatch(digest), 'configuration_sha256 must be a lowercase SHA-256 digest')


def configuration_observation(reference, evidence_root, scope):
    if reference is None:
        return {'status': 'not-supplied', 'observed_sha256': None, 'issues': ['configuration-not-supplied']}
    if (not isinstance(reference, dict) or set(reference) != {'path', 'sha256', 'locator'}
            or not isinstance(reference['path'], str) or not isinstance(reference['sha256'], str)
            or not DIGEST.fullmatch(reference['sha256']) or not known(reference['locator'])):
        return {'status': 'invalid-or-unresolved', 'observed_sha256': None, 'issues': ['configuration-reference-invalid']}
    issues = []
    observed = None
    if reference['sha256'] != scope['configuration_sha256']:
        issues.append('configuration-scope-mismatch')
    try:
        file = safe_file(evidence_root, reference['path'])
        observed = file_hash(file)
        if observed != reference['sha256']:
            issues.append('configuration-changed')
        if file.stat().st_size == 0:
            issues.append('configuration-empty')
    except (ValueError, OSError):
        issues.append('configuration-unavailable')
    return {'status': 'invalid-or-unresolved' if issues else 'supplied-unverified',
            'observed_sha256': observed, 'issues': issues}


def inspect_records(snapshot, scope, packet, evidence_root, as_of):
    configuration = configuration_observation(packet['configuration'], evidence_root, scope)
    core_packet = {'schema_version': RECORDS, 'records': packet['records']}
    result = assess_records(snapshot, core_packet, evidence_root, scope, as_of,
                            scope_fields=SCOPE_FIELDS, record_schema=RECORDS)
    result['gates'] = [row for row in result['gates'] if row['gate'] in GATES]
    if configuration['issues']:
        for row in result['records']:
            row['issues'] = sorted(set(row['issues']) | set(configuration['issues']))
            row['status'] = 'invalid-or-unresolved'
        for cell in result['gates']:
            if cell['record_ids']:
                cell['status'] = 'invalid-or-unresolved'
    result['configuration'] = configuration
    result['supplied_review_packet'] = packet
    result['supplied_packet_sha256'] = stable_hash(packet)
    return result


def assess(root, snapshot, scope, packet, evidence_root, rehearsal, rehearsal_root, as_of):
    from compliance_operations_rehearsal import validate

    scope_contract(scope)
    validate_snapshot(root, snapshot, as_of)
    for directory in (Path(evidence_root), Path(rehearsal_root)):
        need(directory.is_dir() and not directory.is_symlink(), 'evidence and rehearsal roots must be real directories')
    need(isinstance(packet, dict) and set(packet) == {'schema_version', 'snapshot_sha256', 'configuration', 'records'}
         and packet['schema_version'] == RECORDS and packet['snapshot_sha256'] == snapshot['snapshot_sha256']
         and isinstance(packet['records'], list), 'A3 record packet must bind the current snapshot')
    need(all(isinstance(row, dict) and row.get('gate') in GATES for row in packet['records']),
         'A3 supports only tools, safety-compliance and operations records')

    result = inspect_records(snapshot, scope, packet, evidence_root, as_of)
    validate(root, snapshot, rehearsal, rehearsal_root, as_of)
    validate_snapshot(root, snapshot, as_of)
    need(result == inspect_records(snapshot, scope, packet, evidence_root, as_of),
         'configuration or review evidence changed during assessment')
    requirements = load_json(safe_file(root, BASE + '/requirements.json'))
    result.update({
        'schema_version': ASSESSMENT, 'step': 'A3', 'status': 'PARTIAL',
        'preparation_status': 'evidence-prepared', 'institutional_status': 'pending-institutional-acceptance',
        'snapshot_sha256': snapshot['snapshot_sha256'], 'scope_sha256': stable_hash(scope),
        'missing_scope_fields': [key for key in SCOPE_FIELDS if scope[key] is None],
        'local_rehearsal': {'report_sha256': rehearsal['report_sha256'], 'status': rehearsal['status'],
                            'passed': rehearsal['passed'], 'counts': rehearsal['counts']},
        'gate_evidence_requirements': requirements['gate_evidence'],
        'counts': {
            'packages': len(snapshot['packages']), 'required_gate_cells': len(result['gates']),
            'supplied_records': len(result['records']),
            'gate_statuses': dict(Counter(row['status'] for row in result['gates'])),
        },
        'acceptance_steps_remaining': 4, 'institutional_environment_tested': False,
        'enterprise_access_authenticated': False, 'reviewer_identity_authenticated': False,
        'operational_acceptance_established': False, 'authority_granted': False,
        'limitations': LIMITATIONS,
    })
    result['assessment_sha256'] = stable_hash(result)
    return result


def markdown(result):
    counts = result['counts']
    local = result['local_rehearsal']
    rows = [
        '# A3 deployment and operational evidence', '',
        '**PARTIAL. Institutional deployment and operating reviews are pending.**', '',
        f"{counts['packages']} packages and {counts['required_gate_cells']} package review cells.", '',
        f"Local rehearsal passed {local['counts']['passed_cases']} of {local['counts']['cases']} cases.",
        'Four formal acceptance steps remain open.', '',
        '| Scope field | Supplied value |', '| --- | --- |',
    ]
    rows.extend(f'| {key} | {display_cell(value)} |' for key, value in result['scope'].items())
    rows.extend(['', '| Review status | Cells |', '| --- | --- |'])
    rows.extend(f'| {status} | {count} |' for status, count in sorted(counts['gate_statuses'].items()))
    rows.extend([
        '', f"Target configuration evidence is {result['configuration']['status']}.", '',
        'The institution needs to supply the target configuration, permission and integration records, security and privacy reviews, monitoring and recovery observations, and dated owner decisions.', '',
        f"Snapshot SHA-256 `{result['snapshot_sha256']}`.", '',
        f"Assessment SHA-256 `{result['assessment_sha256']}`.", '',
    ])
    return '\n'.join(rows)


def save_assessment(output, result):
    write_json(output / 'assessment.json', result)
    text = markdown(result)
    path = output / 'assessment.md'
    with path.open('x', encoding='utf-8') as stream:
        stream.write(text)
    need(path.read_text(encoding='utf-8') == text, 'saved assessment Markdown differs')


def prepare(root, output, as_of):
    from compliance_operations_rehearsal import run

    snapshot = build_snapshot(root, as_of)
    scope = {key: None for key in SCOPE_FIELDS}
    packet = {'schema_version': RECORDS, 'snapshot_sha256': snapshot['snapshot_sha256'],
              'configuration': None, 'records': []}
    output = new_output(root, output)
    write_json(output / 'snapshot.json', snapshot)
    write_json(output / 'scope-template.json', scope)
    write_json(output / 'records-template.json', packet)
    rehearsal_root = output / 'rehearsal'
    rehearsal = run(root, snapshot, rehearsal_root, as_of)
    result = assess(root, snapshot, scope, packet, root, rehearsal, rehearsal_root, as_of)
    save_assessment(output, result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='mode', required=True)
    for mode in ('prepare', 'assess'):
        command = commands.add_parser(mode)
        command.add_argument('--root', type=Path, default=ROOT)
        command.add_argument('--output', type=Path, required=True)
        command.add_argument('--as-of', required=True)
        if mode == 'assess':
            for name in ('snapshot', 'scope', 'records', 'evidence-root', 'rehearsal', 'rehearsal-root'):
                command.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.mode == 'prepare':
            result = prepare(args.root, args.output, args.as_of)
        else:
            result = assess(args.root, load_json(args.snapshot), load_json(args.scope),
                            load_json(args.records), args.evidence_root, load_json(args.rehearsal),
                            args.rehearsal_root, args.as_of)
            save_assessment(new_output(args.root, args.output), result)
    except (ValueError, KeyError, TypeError, OSError) as error:
        print('ERROR: ' + str(error), file=sys.stderr)
        return 1
    summary = {key: result[key] for key in ('step', 'status', 'counts', 'local_rehearsal', 'acceptance_steps_remaining')}
    print(json.dumps(summary, indent=2))
    return int(not result['local_rehearsal']['passed'])


if __name__ == '__main__':
    raise SystemExit(main())
