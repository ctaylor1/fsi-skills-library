#!/usr/bin/env python3
"""Prepare a new version-bound research acceptance dossier; grant no authority."""
import argparse
from collections import Counter
import html
import json
from pathlib import Path
import sys

from ir_observations import assess_observations
from ir_readiness_lib import (RECORD_SCHEMA, SCOPE_FIELDS, assess_portable, assess_records,
                              load_json, portfolio_snapshot, stable_hash)

ROOT = Path(__file__).resolve().parents[1]


def literal(value):
    return html.escape(str(value)).replace('|', '\\|').replace('\n', ' ')


def render_report(snapshot, report):
    assessment = report['assessment']
    lines = ['# Investment Research acceptance evidence dossier', '',
             'Practitioner and institutional acceptance: **not established**. Deployment and action authority: **false**.', '',
             f"Assessment date: {assessment['as_of']}. Selected IR packages: {len(report['selected_packages'])}.",
             f"Software evidence: `{report['software_evidence']['status']}`.",
             f"Snapshot: `{snapshot['snapshot_sha256']}`.", '',
             'A matching supplied report establishes consistency, not authenticated review or approval.', '',
             '## Declared scope', '', '| Field | Supplied value |', '|---|---|']
    lines += [f'| {key} | {literal(value) if value is not None else "Not supplied"} |'
              for key, value in assessment['scope'].items()]
    lines += ['', '## Review evidence', '',
              '| Package | Missing | Unresolved | Negative | Supplied but unverified |',
              '|---|---:|---:|---:|---:|']
    for name in report['selected_packages']:
        counts = Counter(row['status'] for row in assessment['gates'] if row['package'] == name)
        lines.append(f"| {name} | {counts['not-supplied']} | {counts['invalid-or-unresolved']} | {counts['recorded-negative']} | {counts['supplied-unverified']} |")
    lines += ['', '## Workflow observations', '',
              f"Status: `{report['workflow_observations']['status']}`. No comparative uplift is inferred.", '',
              'Synthetic observations remain separate from supplied institutional observations. Missing review, rework, exception, latency and cost values stay null.']
    for row in report['workflow_observations']['observations']:
        lines += ['', f"- {literal(row['run_id'])}: {literal(row['status'])}; measurements: {literal(row['measurements'])}."]
        lines += ['  - ' + literal(issue) for issue in row['issues']]
    if report['software_evidence']['issues']:
        lines += ['', '## Software evidence issues', ''] + ['- ' + literal(issue) for issue in report['software_evidence']['issues']]
    if assessment['records']:
        lines += ['', '## Supplied review assertions', '']
        originals = {row['record_id']: row for row in assessment['supplied_review_packet']['records']}
        for row in assessment['records']:
            source = originals[row['record_id']]
            lines += ['### ' + literal(row['record_id']), '',
                      f"Package: {literal(row['package'])}; gate: {literal(row['gate'])}; status: {literal(row['status'])}.",
                      'Supplied decision: ' + literal(source.get('decision')) + '; rationale: ' + literal(source.get('rationale')),
                      'Reviewer assertion: ' + literal(source.get('reviewer')), '']
            lines += ['- ' + literal(issue) for issue in row['issues']]
            if isinstance(source.get('unresolved_issues'), list):
                lines += ['- Supplied unresolved issue: ' + literal(issue) for issue in source['unresolved_issues']]
            if isinstance(source.get('evidence'), list):
                lines += ['- Evidence reference: ' + literal(ref) for ref in source['evidence']]
            lines.append('')
    lines += ['', '## Remaining gates', '',
              'Four external gates remain: practitioner acceptance, institutional acceptance, deployment readiness and authority for the specific action.',
              'The nine repository release-gate types organize evidence; they are not nine remaining implementation phases.',
              'Shared normalization and document-comparison owners retain their own acceptance responsibility.',
              'Registered adapters, request families and declared nonexecuted cases are inventories, not evidence that those workflows or cases ran.',
              'Historical workflow, intake and source-workbook reports remain separate; this dossier does not silently recertify them.',
              'No live data access, model write, publication, trade or activation is performed.', '']
    return '\n'.join(lines)


def build_dossier(root, scope, records, evidence_root, as_of, portable=None, packages=None,
                  observations=None, observation_evidence_root=None):
    snapshot = portfolio_snapshot(root)
    owned = set(snapshot['acceptance_packages'])
    if packages is not None and (not isinstance(packages, (list, tuple))
                                 or any(not isinstance(name, str) for name in packages)
                                 or len(set(packages)) != len(packages)):
        raise ValueError('package selection must be a unique list of IR names')
    selected = sorted(owned if packages is None else packages)
    if not selected or not set(selected) <= owned:
        raise ValueError('select at least one IR-owned package; shared owners retain their own acceptance')
    selection = {**snapshot, 'acceptance_packages': selected,
                 'packages': [row for row in snapshot['packages'] if row['name'] in selected]}
    assessment = assess_records(selection, records, evidence_root, scope, as_of)
    software = assess_portable(snapshot, portable)
    observed = assess_observations(selection, observations,
                                   observation_evidence_root if observation_evidence_root is not None else evidence_root,
                                   scope, as_of)
    report = {'schema_version': 'ir-readiness-dossier/1.0', 'snapshot_sha256': snapshot['snapshot_sha256'],
              'selected_packages': selected, 'assessment': assessment, 'software_evidence': software,
              'portable_report': portable, 'workflow_observations': observed,
              'historical_workflow_evidence': 'not-reassessed', 'workbook_reconciliation': 'separate-retained-evidence',
              'practitioner_acceptance': 'not-established', 'institution_acceptance': 'not-established',
              'deployment_readiness': 'not-established', 'deployment_authorized': False,
              'specific_action_authorized': False, 'action_taken': False,
              'remaining_external_gate_types': 4}
    report['dossier_sha256'] = stable_hash(report)
    if portfolio_snapshot(root)['snapshot_sha256'] != snapshot['snapshot_sha256']:
        raise ValueError('package, policy or tooling snapshot changed during dossier preparation')
    return snapshot, report, render_report(snapshot, report)


def save_dossier(directory, snapshot, report, markdown):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    for name, value in [('snapshot.json', snapshot), ('readiness.json', report)]:
        path = directory / name
        with path.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
        if load_json(path) != value:
            raise ValueError('saved dossier JSON readback mismatch')
    with (directory / 'report.md').open('x', encoding='utf-8') as stream:
        stream.write(markdown)
    if (directory / 'report.md').read_text(encoding='utf-8') != markdown:
        raise ValueError('saved dossier Markdown readback mismatch')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--as-of', required=True)
    parser.add_argument('--scope', type=Path)
    parser.add_argument('--records', type=Path)
    parser.add_argument('--observations', type=Path)
    parser.add_argument('--portable-report', type=Path)
    parser.add_argument('--package', action='append')
    parser.add_argument('--output-directory', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.output_directory.exists() or args.output_directory.is_symlink():
            raise ValueError('output directory already exists; choose a new evidence destination')
        scope = load_json(args.scope) if args.scope else {key: None for key in SCOPE_FIELDS}
        records = load_json(args.records) if args.records else {'schema_version': RECORD_SCHEMA, 'records': []}
        portable = load_json(args.portable_report) if args.portable_report else None
        observations = load_json(args.observations) if args.observations else None
        snapshot, report, markdown = build_dossier(
            args.root, scope, records, args.records.parent if args.records else args.root,
            args.as_of, portable, args.package, observations,
            args.observations.parent if args.observations else args.root)
        save_dossier(args.output_directory, snapshot, report, markdown)
        print(f"Saved dossier for {len(report['selected_packages'])} IR packages; software evidence: {report['software_evidence']['status']}.")
        print('Four external acceptance/authorization gates remain; no authority granted.')
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
