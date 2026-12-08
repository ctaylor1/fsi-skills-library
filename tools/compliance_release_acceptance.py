#!/usr/bin/env python3
"""Prepare and inspect evidence for institutional release and continuing ownership."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from acceptance_core import assess_records, file_hash, iso_day, known, load_json, safe_file, stable_hash
from compliance_continuing_ownership import assess_ownership
from compliance_deployment_acceptance import (
    ROOT, SCOPE_FIELDS, build_snapshot as build_deployment_snapshot,
    configuration_observation, scope_contract,
)
from compliance_source_acceptance import display_cell, need, new_output, write_json

BASE = 'docs/compliance-financial-crime/acceptance/release-ownership'
SNAPSHOT = 'compliance-release-ownership-snapshot/1.0'
RECORDS = 'compliance-release-ownership-records/1.0'
ASSESSMENT = 'compliance-release-ownership-assessment/1.0'
HISTORY = {
    'A1': 'a1-2026-11-06',
    'A2': 'a2-2026-11-06',
    'A3': 'a3-2026-11-07',
}
ARTIFACTS = ('prepared/snapshot.json', 'prepared/assessment.json', 'verification/result.json')
CONTROLS = (
    'tools/compliance_release_acceptance.py', 'tools/test_compliance_release_acceptance.py',
    'tools/compliance_continuing_ownership.py', 'tools/test_compliance_continuing_ownership.py',
    BASE + '/requirements.json', BASE + '/README.md', BASE + '/RUNBOOK.md',
    BASE + '/scope-template.json', BASE + '/records-template.json',
)
STEP_GATES = {'A1': 'sources', 'A2': 'evaluations', 'A3': 'operations', 'A4': 'human-acceptance'}
DISPOSITION_FIELDS = {
    'record_id', 'step', 'snapshot_sha256', 'scope', 'reviewer', 'reviewed_on', 'effective_from',
    'expires_on', 'decision', 'rationale', 'evidence_kind', 'evidence', 'unresolved_issues',
}
LIMITATIONS = [
    'Institutional authorities authenticate people, mandates, control observations and release decisions.',
    'Historical A1 through A3 packets record technical preparation at the captured versions.',
    'Current positive assertions remain supplied-unverified. Institutional adjudication covers evidence sufficiency, scope mapping and exceptions.',
    'Continuing owners carry out source updates, incident response and recertification through the institution’s operating process.',
]


def history_paths(step):
    folder = 'docs/compliance-financial-crime/acceptance/' + HISTORY[step]
    return [f'{folder}/{artifact}' for artifact in ARTIFACTS]


def build_snapshot(root, as_of):
    root = Path(root).resolve()
    snapshot = build_deployment_snapshot(root, as_of)
    snapshot['schema_version'] = SNAPSHOT
    paths = set(CONTROLS)
    for step in HISTORY:
        paths.update(history_paths(step))
    for path in sorted(paths):
        snapshot['controls'][path] = file_hash(safe_file(root, path))
    snapshot.pop('snapshot_sha256')
    snapshot['snapshot_sha256'] = stable_hash(snapshot)
    return snapshot


def validate_snapshot(root, snapshot, as_of):
    need(isinstance(snapshot, dict) and snapshot.get('schema_version') == SNAPSHOT, 'A4 snapshot required')
    need(iso_day(snapshot['prepared_as_of']) <= iso_day(as_of), 'snapshot is dated after assessment')
    need(snapshot == build_snapshot(root, snapshot['prepared_as_of']), 'current package or control bytes differ from A4 snapshot')


def candidate_inventory(snapshot):
    return {
        'schema_version': 'compliance-release-inventory/1.0',
        'as_of': snapshot['prepared_as_of'],
        'snapshot_sha256': snapshot['snapshot_sha256'],
        'packages': [
            {**{key: package[key] for key in ('name', 'path', 'version', 'content_sha256')},
             'file_count': len(package['files'])}
            for package in snapshot['packages']
        ],
        'historical_evidence': [
            {'step': step, 'kind': 'technical-preparation',
             'artifacts': {path: snapshot['controls'][path] for path in history_paths(step)}}
            for step in HISTORY
        ],
        'authority_granted': False,
    }


def inspect_dispositions(snapshot, scope, dispositions, evidence_root, as_of, ownership, configuration):
    """Use the shared review rules for the release-level subject."""
    subject = 'release-inventory'
    core_snapshot = {'packages': [{'name': subject, 'content_sha256': snapshot['snapshot_sha256']}]}
    records = [
        {**{key: value for key, value in item.items() if key not in {'step', 'snapshot_sha256'}},
         'package': subject, 'gate': STEP_GATES[item['step']], 'content_sha256': snapshot['snapshot_sha256']}
        for item in dispositions
    ]
    result = assess_records(core_snapshot, {'schema_version': RECORDS, 'records': records},
                            evidence_root, scope, as_of, scope_fields=SCOPE_FIELDS, record_schema=RECORDS)
    rows = result['records']
    favorable_dates = []
    favorable_steps = set()
    for row, supplied in zip(rows, dispositions):
        row['step'] = supplied['step']
        row['record_sha256'] = stable_hash(supplied)
        if set(supplied) != DISPOSITION_FIELDS:
            row['issues'].append('record-fields')
        if supplied.get('snapshot_sha256') != snapshot['snapshot_sha256']:
            row['issues'].append('disposition-snapshot-mismatch')
        if row['decision'] == 'not-applicable':
            row['issues'].append('required-disposition-not-applicable')
        if row['decision'] == 'accepted':
            row['issues'].extend(configuration['issues'])
        if row['issues']:
            row['status'] = 'invalid-or-unresolved'
        if row['step'] in HISTORY and row['decision'] == 'accepted' and not row['issues']:
            favorable_steps.add(row['step'])
            favorable_dates.extend(iso_day(supplied[key]) for key in ('reviewed_on', 'effective_from'))

    favorable_owners = {
        record_id for package in ownership['packages'] if package['status'] == 'supplied-unverified'
        for record_id in package['record_ids']
    }
    for supplied in ownership['supplied_records']:
        if supplied.get('record_id') in favorable_owners:
            favorable_dates.extend(iso_day(supplied[key]) for key in ('reviewed_on', 'effective_from'))

    for row, supplied in zip(rows, dispositions):
        if row['step'] == 'A4' and row['decision'] == 'accepted' and not row['issues']:
            if favorable_steps != set(HISTORY):
                row['issues'].append('prerequisite-dispositions-incomplete')
            if len(favorable_owners) != len(snapshot['packages']):
                row['issues'].append('continuing-ownership-incomplete')
            decision_start = min(iso_day(supplied[key]) for key in ('reviewed_on', 'effective_from'))
            if favorable_dates and decision_start < max(favorable_dates):
                row['issues'].append('release-decision-predates-supporting-review')
        if row['issues']:
            row['status'] = 'invalid-or-unresolved'
        row['issues'] = sorted(set(row['issues']))
        del row['package'], row['gate']

    gates = {cell['gate']: cell for cell in result['gates']}
    invalid_steps = {row['step'] for row in rows if row['issues']}
    cells = [
        {'step': step, 'record_ids': gates[gate]['record_ids'],
         'status': 'invalid-or-unresolved' if step in invalid_steps else gates[gate]['status']}
        for step, gate in STEP_GATES.items()
    ]
    return cells, rows


def inspect_evidence(snapshot, scope, packet, evidence_root, as_of):
    configuration = configuration_observation(packet['configuration'], evidence_root, scope)
    ownership = assess_ownership(snapshot, scope, packet['ownership'], evidence_root, as_of)
    dispositions, rows = inspect_dispositions(snapshot, scope, packet['dispositions'], evidence_root, as_of,
                                              ownership, configuration)
    return {
        'configuration': configuration,
        'dispositions': dispositions,
        'disposition_records': rows,
        'ownership': ownership,
    }


def assess(root, snapshot, scope, packet, evidence_root, as_of):
    scope_contract(scope)
    validate_snapshot(root, snapshot, as_of)
    evidence_root = Path(evidence_root)
    need(evidence_root.is_dir() and not evidence_root.is_symlink(), 'evidence root must be a real directory')
    need(isinstance(packet, dict) and set(packet) == {
        'schema_version', 'snapshot_sha256', 'configuration', 'dispositions', 'ownership',
    } and packet['schema_version'] == RECORDS and packet['snapshot_sha256'] == snapshot['snapshot_sha256'],
         'A4 record packet must bind the current snapshot')
    need(isinstance(packet['dispositions'], list) and all(
        isinstance(row, dict) and isinstance(row.get('step'), str) and row['step'] in STEP_GATES
        for row in packet['dispositions']), 'dispositions must name A1, A2, A3 or A4')
    need(isinstance(packet['ownership'], list), 'ownership must be an array')

    result = inspect_evidence(snapshot, scope, packet, evidence_root, as_of)
    validate_snapshot(root, snapshot, as_of)
    need(result == inspect_evidence(snapshot, scope, packet, evidence_root, as_of),
         'configuration or review evidence changed during assessment')

    missing_scope = [key for key in SCOPE_FIELDS if not known(scope[key])]
    due_dispositions = [row['step'] for row in result['dispositions'] if row['status'] != 'supplied-unverified']
    due_owners = [row['package'] for row in result['ownership']['packages'] if row['status'] != 'supplied-unverified']
    result.update({
        'schema_version': ASSESSMENT, 'step': 'A4', 'status': 'PARTIAL',
        'as_of': as_of, 'preparation_status': 'evidence-prepared',
        'institutional_status': 'pending-institutional-acceptance',
        'scope': scope, 'scope_sha256': stable_hash(scope), 'snapshot_sha256': snapshot['snapshot_sha256'],
        'candidate_inventory_sha256': stable_hash(candidate_inventory(snapshot)),
        'evidence_due': {'scope_fields': missing_scope,
                         'configuration': result['configuration']['status'] != 'supplied-unverified',
                         'dispositions': due_dispositions, 'continuing_owners': due_owners,
                         'institutional_authentication_and_decision': True},
        'counts': {
            'packages': len(snapshot['packages']), 'disposition_slots': len(result['dispositions']),
            'ownership_slots': len(result['ownership']['packages']),
            'disposition_statuses': dict(Counter(row['status'] for row in result['dispositions'])),
            'ownership_statuses': result['ownership']['counts']['package_statuses'],
        },
        'supplied_review_packet': packet, 'supplied_packet_sha256': stable_hash(packet),
        'acceptance_steps_remaining': 4, 'institutional_approval_authenticated': False,
        'reviewer_identity_authenticated': False, 'deployment_authorized': False,
        'release_performed': False, 'authority_granted': False,
        'limitations': LIMITATIONS,
    })
    result['assessment_sha256'] = stable_hash(result)
    return result


def markdown(result):
    counts = result['counts']
    rows = [
        '# A4 release and continuing ownership evidence', '',
        '**PARTIAL. Institutional release and ownership decisions are pending.**', '',
        f"{counts['packages']} packages, {counts['disposition_slots']} release and prerequisite decisions, and {counts['ownership_slots']} continuing ownership records.",
        'Four formal acceptance steps remain open.', '',
        '| Scope field | Supplied value |', '| --- | --- |',
    ]
    rows.extend(f'| {key} | {display_cell(value)} |' for key, value in result['scope'].items())
    rows.extend(['', '| Decision | Evidence status |', '| --- | --- |'])
    rows.extend(f"| {row['step']} | {row['status']} |" for row in result['dispositions'])
    rows.extend(['', '| Continuing ownership status | Packages |', '| --- | --- |'])
    rows.extend(f'| {status} | {count} |' for status, count in sorted(counts['ownership_statuses'].items()))
    rows.extend([
        '', f"Target configuration evidence is {result['configuration']['status']}.", '',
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
    snapshot = build_snapshot(root, as_of)
    scope = dict.fromkeys(SCOPE_FIELDS)
    packet = {'schema_version': RECORDS, 'snapshot_sha256': snapshot['snapshot_sha256'],
              'configuration': None, 'dispositions': [], 'ownership': []}
    result = assess(root, snapshot, scope, packet, root, as_of)
    output = new_output(root, output)
    write_json(output / 'snapshot.json', snapshot)
    write_json(output / 'scope-template.json', scope)
    write_json(output / 'records-template.json', packet)
    write_json(output / 'candidate-inventory.json', candidate_inventory(snapshot))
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
            for name in ('snapshot', 'scope', 'records', 'evidence-root'):
                command.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.mode == 'prepare':
            result = prepare(args.root, args.output, args.as_of)
        else:
            result = assess(args.root, load_json(args.snapshot), load_json(args.scope),
                            load_json(args.records), args.evidence_root, args.as_of)
            save_assessment(new_output(args.root, args.output), result)
    except (ValueError, KeyError, TypeError, OSError) as error:
        print('ERROR: ' + str(error), file=sys.stderr)
        return 1
    print(json.dumps({key: result[key] for key in ('step', 'status', 'counts', 'acceptance_steps_remaining')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
