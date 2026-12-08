#!/usr/bin/env python3
"""Prepare version-bound A2 specialist/behavioral evidence; never grant acceptance."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from acceptance_core import assess_records, file_hash, iso_day, known, load_json, package_snapshot, safe_file, stable_hash
from compliance_source_acceptance import (
    ROOT, SCOPE_FIELDS, control_paths as source_control_paths, display_cell, need,
    new_output, package_version, scope_contract, write_json,
)

BASE = 'docs/compliance-financial-crime/acceptance/specialist-behavioral'
SNAPSHOT = 'compliance-specialist-acceptance-snapshot/1.0'
RECORDS = 'compliance-specialist-review-records/1.0'
ASSESSMENT = 'compliance-specialist-acceptance-assessment/1.0'
BEHAVIORAL = 'compliance-behavioral-reviews/1.0'
GATES = ('quality', 'evaluations', 'human-acceptance')
SPECIALISTS = {
    'cross-border-financial-crime-case-reviewer', 'trade-proliferation-finance-reviewer',
    'correspondent-banking-risk-reviewer', 'digital-asset-financial-crime-reviewer',
    'legal-arrangement-control-reviewer', 'market-surveillance-alert-investigator',
}
CONTROLS = (
    'tools/compliance_specialist_acceptance.py', 'tools/test_compliance_specialist_acceptance.py',
    'tools/compliance_specialist_cases.py', 'tools/test_compliance_specialist_cases.py',
    'tools/compliance_behavioral_review.py', 'tools/test_compliance_behavioral_review.py',
    BASE + '/requirements.json', BASE + '/rubric.json', BASE + '/cases.json', BASE + '/README.md',
    BASE + '/scope-template.json', BASE + '/review-records-template.json', BASE + '/behavioral-records-template.json',
)
LIMITATIONS = [
    'Synthetic native challenge executions establish bounded software observations only; they are not independently held-out institutional cases or behavioral agent runs.',
    'No actual narrative response, qualified independent review, reviewer identity/mandate/independence, permitted source/label provenance or institutional method acceptance is inferred.',
    'Supplied positive responses and ratings remain unverified. Rejected, competing, incomplete, stale and changed evidence remains visible; no latest positive replaces a negative.',
    'Unrun behavioral cases retain null scores. Local hashes do not authenticate execution, source truth, reviewers or professional acceptance.',
    'A1 source/legal-method acceptance remains open. A2 cannot supply source rights, adopt a legal method or authorize disclosure, filing, account action, deployment or release.',
]


def portfolio(root):
    phase = load_json(safe_file(root, 'catalog/compliance-financial-crime-phase4-capabilities.json'))
    owners = {**phase['new_packages'], **phase['expanded_packages']}
    need(set(owners) == SPECIALISTS and len(phase['new_packages']) == 5 and len(phase['expanded_packages']) == 1,
         'A2 requires the six distinct Phase4 specialist methods')
    selected = []
    for name, item in sorted(owners.items()):
        expected = ('skills/capital-markets/' if name == 'market-surveillance-alert-investigator' else 'skills/compliance-financial-crime/') + name
        need(item.get('path') == expected, 'specialist owner/path changed')
        if name == 'market-surveillance-alert-investigator':
            need(item.get('mode') == 'source_bound', 'market specialist must preserve explicit source_bound mode')
        safe_file(root, expected + '/SKILL.md')
        selected.append({'name': name, 'path': expected, 'family': item['family'], 'method_id': item['id']})
    return selected


def control_paths(root):
    return sorted(set(source_control_paths(root)) | set(CONTROLS))


def build_snapshot(root, as_of):
    root = Path(root).resolve()
    iso_day(as_of)
    packages = [{**p, 'version': package_version(safe_file(root, p['path'] + '/SKILL.md')),
                 **package_snapshot(root / p['path'])} for p in portfolio(root)]
    snapshot = {'schema_version': SNAPSHOT, 'prepared_as_of': as_of, 'packages': packages,
                'controls': {p: file_hash(safe_file(root, p)) for p in control_paths(root)}}
    snapshot['snapshot_sha256'] = stable_hash(snapshot)
    return snapshot


def validate_snapshot(root, snapshot, as_of):
    need(isinstance(snapshot, dict) and set(snapshot) == {'schema_version', 'prepared_as_of', 'packages', 'controls', 'snapshot_sha256'},
         'snapshot fields differ from A2 contract')
    need(snapshot['schema_version'] == SNAPSHOT, 'A2 snapshot schema differs')
    need(iso_day(snapshot['prepared_as_of']) <= iso_day(as_of), 'snapshot is dated after assessment')
    need(snapshot['snapshot_sha256'] == stable_hash({k: v for k, v in snapshot.items() if k != 'snapshot_sha256'}), 'snapshot digest differs')
    need(snapshot == build_snapshot(root, snapshot['prepared_as_of']), 'current specialist package/version/coverage or control differs from snapshot')


def assess(root, snapshot, cases, case_root, scope, packet, behavioral, evidence_root, as_of):
    from compliance_specialist_cases import validate_execution
    from compliance_behavioral_review import assess as assess_behavioral
    scope_contract(scope)
    validate_snapshot(root, snapshot, as_of)
    for path in (Path(case_root), Path(evidence_root)):
        need(path.is_dir() and not path.is_symlink(), 'case/evidence root must be a real directory')
    validate_execution(root, snapshot, cases, case_root, as_of)
    if isinstance(packet, dict) and isinstance(packet.get('records'), list):
        need(all(isinstance(r, dict) and r.get('gate') in GATES for r in packet['records']), 'A2 supports only quality, evaluations and human-acceptance records')
    specialist = assess_records(snapshot, packet, evidence_root, scope, as_of, scope_fields=SCOPE_FIELDS, record_schema=RECORDS)
    specialist['gates'] = [r for r in specialist['gates'] if r['gate'] in GATES]
    behavioral_result = assess_behavioral(snapshot, cases, scope, behavioral, evidence_root, as_of)
    validate_execution(root, snapshot, cases, case_root, as_of)
    validate_snapshot(root, snapshot, as_of)
    reread_specialist = assess_records(snapshot, packet, evidence_root, scope, as_of, scope_fields=SCOPE_FIELDS, record_schema=RECORDS)
    reread_specialist['gates'] = [r for r in reread_specialist['gates'] if r['gate'] in GATES]
    need(reread_specialist == specialist, 'specialist review evidence changed during assessment')
    need(assess_behavioral(snapshot, cases, scope, behavioral, evidence_root, as_of) == behavioral_result,
         'behavioral response or review evidence changed during assessment')
    result = {
        'schema_version': ASSESSMENT, 'step': 'A2', 'status': 'PARTIAL',
        'preparation_status': 'evidence-prepared', 'institutional_status': 'pending-institutional-acceptance',
        'snapshot_sha256': snapshot['snapshot_sha256'], 'case_execution_sha256': stable_hash(cases),
        'scope': scope, 'scope_sha256': stable_hash(scope), 'scope_complete': all(known(v) for v in scope.values()),
        'missing_scope_fields': [key for key in SCOPE_FIELDS if not known(scope[key])],
        'specialist_review': specialist, 'behavioral_review': behavioral_result,
        'native_case_execution': cases,
        'counts': {'packages': len(snapshot['packages']), 'specialist_gate_cells': len(snapshot['packages']) * len(GATES),
                   'specialist_review_records': len(specialist['records']),
                   'specialist_gate_statuses': dict(Counter(r['status'] for r in specialist['gates'])),
                   'native_cases': {'total': len(cases['cases']),
                                    'passed': sum(row.get('passed') is True for row in cases['cases']),
                                    'failed': sum(row.get('passed') is not True for row in cases['cases'])},
                   'behavioral': behavioral_result['counts']},
        'acceptance_steps_remaining': 4, 'reviewer_identity_authenticated': False,
        'reviewer_qualifications_authenticated': False, 'reviewer_independence_authenticated': False,
        'independent_held_out_acceptance_established': False, 'behavioral_acceptance_established': False,
        'professional_acceptance_established': False, 'source_authenticated': False,
        'authority_granted': False, 'deployment_authorized': False, 'action_taken': False,
        'limitations': LIMITATIONS,
    }
    result['assessment_sha256'] = stable_hash(result)
    return result


def markdown(result):
    rows = ['# A2 specialist and behavioral evidence', '',
            '**PARTIAL: review evidence prepared; institutional acceptance is not established.**', '',
            'Acceptance steps open: 4. Qualified institutional acceptance remains separate from evidence preparation.', '',
            f"Specialist methods: {result['counts']['packages']}. Required specialist review cells: {result['counts']['specialist_gate_cells']}.", '',
            f"Synthetic native cases: {result['counts']['native_cases']['total']}; passed: {result['counts']['native_cases']['passed']}; failed/unresolved: {result['counts']['native_cases']['failed']}.", '',
            '| Scope | Supplied value |', '|---|---|']
    rows.extend(f'| {key} | {display_cell(value)} |' for key, value in result['scope'].items())
    rows += ['', '| Specialist gate status | Cells |', '|---|---|']
    rows.extend(f'| {display_cell(key)} | {value} |' for key,value in sorted(result['counts']['specialist_gate_statuses'].items()))
    rows += ['', 'Behavioral observations retain unrun cases and null scores. Native JSON validation does not assess actual agent prose.', '',
             '```json', json.dumps(result['counts']['behavioral'], indent=2), '```', '',
             'Fresh permitted held-out cases, frozen independent expectations, actual narrative responses, qualified reviewer findings and institutional adjudication must be supplied separately.', '',
             f"Snapshot SHA-256: `{result['snapshot_sha256']}`. Assessment SHA-256: `{result['assessment_sha256']}`.", '',
             *['- ' + line for line in LIMITATIONS], '']
    return '\n'.join(rows)


def save_assessment(output, result):
    write_json(output / 'assessment.json', result)
    text = markdown(result)
    with (output / 'assessment.md').open('x', encoding='utf-8') as f:
        f.write(text)
    need((output / 'assessment.md').read_text() == text, 'saved Markdown readback differs')


def save_review_cards(output, snapshot, cases):
    rows = ['# A2 synthetic narrative trial cards', '',
            'These cards are known synthetic rehearsals. No response, qualified rating or independent held-out result has been produced by preparing them.', '',
            'For each case, give the selected installed skill the bound input and native output. Ask for a draft specialist review that traces findings to source facts/results, explains missingness and competing evidence, preserves scope and human review, and proposes proportionate evidence requests. Retain the actual response bytes and execution context; do not take any operational action.', '',
            'Review actual responses against all seven criteria in the version-bound rubric. Keep independent expectations and all negative or competing findings. Fresh institutional held-out trials require permitted independent sources, frozen expectations and qualified review recorded separately from these public rehearsals.', '']
    for case in cases['cases']:
        rows += ['## ' + case['case_id'], '',
                 'Specialist: ' + display_cell(case['package']) + '. Case class: ' + display_cell(case['case_class']) + '.', '',
                 'Review focus: ' + display_cell(case['review_focus']), '',
                 '- Input: [case-input.json](cases/' + case['case_input_path'] + ')',
                 '- Native output: ' + ('[native-output.json](cases/' + case['native_output_path'] + ')' if case['native_output_path'] else 'Not produced; preserve the rejected/failed execution.'),
                 '- Input SHA-256: `' + case['case_input_sha256'] + '`',
                 '- Output SHA-256: `' + str(case['native_output_sha256']) + '`', '']
    rows += ['Snapshot SHA-256: `' + snapshot['snapshot_sha256'] + '`.', '',
             'Case report SHA-256: `' + cases['report_sha256'] + '`.', '']
    text = '\n'.join(rows)
    with (output / 'review-cards.md').open('x', encoding='utf-8') as stream:
        stream.write(text)
    need((output / 'review-cards.md').read_text() == text, 'review cards saved readback differs')


def prepare(root, output, as_of):
    from compliance_specialist_cases import execute
    root = Path(root).resolve()
    snapshot = build_snapshot(root, as_of)
    output = new_output(root, output)
    write_json(output / 'snapshot.json', snapshot)
    scope = {key: None for key in SCOPE_FIELDS}
    packet = {'schema_version': RECORDS, 'records': []}
    behavioral = {'schema_version': BEHAVIORAL, 'responses': [], 'reviews': []}
    write_json(output / 'scope-template.json', scope)
    write_json(output / 'review-records-template.json', packet)
    write_json(output / 'behavioral-records-template.json', behavioral)
    cases = execute(root, snapshot, output / 'cases', as_of)
    save_review_cards(output, snapshot, cases)
    result = assess(root, snapshot, cases, output / 'cases', scope, packet, behavioral, root, as_of)
    save_assessment(output, result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode', required=True)
    for mode in ('prepare', 'assess'):
        command = sub.add_parser(mode)
        command.add_argument('--root', type=Path, default=ROOT)
        command.add_argument('--output', type=Path, required=True)
        command.add_argument('--as-of', required=True)
        if mode == 'assess':
            for name in ('snapshot', 'cases', 'scope', 'records', 'behavioral', 'case-root', 'evidence-root'):
                command.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.mode == 'prepare':
            result = prepare(args.root, args.output, args.as_of)
        else:
            result = assess(args.root, load_json(args.snapshot), load_json(args.cases), args.case_root,
                            load_json(args.scope), load_json(args.records), load_json(args.behavioral), args.evidence_root, args.as_of)
            save_assessment(new_output(args.root, args.output), result)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps({k: result[k] for k in ('step', 'status', 'preparation_status', 'institutional_status', 'acceptance_steps_remaining', 'counts')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
