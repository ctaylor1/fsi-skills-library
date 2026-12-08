#!/usr/bin/env python3
"""Prepare a new version-bound AM evidence dossier; never approve deployment."""
import argparse
import html
import json
import sys
from collections import Counter
from pathlib import Path

from asset_management_readiness_lib import (
    RECORD_SCHEMA,
    SCOPE_FIELDS,
    assess_portable,
    assess_records,
    load_json,
    portfolio_snapshot,
    stable_hash,
)

ROOT = Path(__file__).resolve().parents[1]


def literal(value):
    return html.escape(str(value)).replace('|', '\\|').replace('\n', ' ')


def render_report(snapshot, report):
    assessment = report['assessment']
    lines = ['# Asset Management acceptance evidence dossier', '',
             'Institutional acceptance: **not established**. Deployment authorized: **false**.', '',
             f"Assessment date: {assessment['as_of']}. Selected AM packages: {len(report['selected_packages'])}.",
             f"Software evidence: `{report['software_evidence']['status']}`.",
             f"Snapshot: `{snapshot['snapshot_sha256']}`.", '',
             'A matching report verifies supplied content consistency. It does not authenticate the source, reviewer or approval.',
             '', '## Exact review scope', '', '| Field | Supplied value |', '|---|---|']
    lines += [f'| {key} | {literal(value) if value is not None else "Not supplied"} |' for key, value in assessment['scope'].items()]
    lines += ['', '## Gate evidence', '', '| Package | Missing | Unresolved | Negative | Supplied but unverified |', '|---|---:|---:|---:|---:|']
    for name in report['selected_packages']:
        counts = Counter(row['status'] for row in assessment['gates'] if row['package'] == name)
        lines.append(f"| {name} | {counts['not-supplied']} | {counts['invalid-or-unresolved']} | {counts['recorded-negative']} | {counts['supplied-unverified']} |")
    if report['software_evidence']['issues']:
        lines += ['', '## Software evidence issues', ''] + ['- ' + literal(x) for x in report['software_evidence']['issues']]
    if assessment['records']:
        lines += ['', '## Supplied review assertions', '', 'Reviewer identities, evidence and authority remain unverified.', '']
        originals = {r['record_id']: r for r in assessment['supplied_review_packet']['records']}
        for row in assessment['records']:
            source = originals[row['record_id']]
            lines += ['### ' + literal(row['record_id']), '',
                      f"Package: {literal(row['package'])}; gate: {literal(row['gate'])}; status: {literal(row['status'])}.",
                      'Supplied decision: ' + literal(source.get('decision')) + '; rationale: ' + literal(source.get('rationale')),
                      'Reviewer assertion: ' + literal(source.get('reviewer')),
                      'Review/effective/expiry: ' + ' / '.join(literal(source.get(k)) for k in ('reviewed_on', 'effective_from', 'expires_on')), '']
            lines += ['- ' + literal(x) for x in row['issues']]
            if isinstance(source.get('unresolved_issues'), list):
                lines += ['- Supplied unresolved issue: ' + literal(x) for x in source['unresolved_issues']]
            if isinstance(source.get('evidence'), list):
                lines += ['- Evidence reference: ' + literal(x) for x in source['evidence']]
            lines += ['']
    lines += ['', '## Remaining work', '',
              'Obtain institution-specific source/license/entitlement evidence, method and engine acceptance, actual professional reviews and operational evidence for the exact selected scope.',
              'Nonexecuted trigger, behavioral, accessibility, latency and cost cases remain untested; software checks do not fill those gates.',
              'Neutral research and other adjacent packages keep their own professional owners. This dossier does not grant them AM acceptance.',
              'External source-workbook reconciliation is not assessed. No live service, trading, posting, distribution, token transfer or deployment is authorized.', '']
    return '\n'.join(lines)


def build_dossier(root, scope, records, evidence_root, as_of, portable=None, packages=None):
    snapshot = portfolio_snapshot(root)
    am = set(snapshot['acceptance_packages'])
    selected = sorted(am if packages is None else set(packages))
    if not selected or any(name not in am for name in selected):
        raise ValueError('select at least one AM-owned package; adjacent owners cannot receive AM acceptance records')
    selection = {**snapshot, 'packages': [p for p in snapshot['packages'] if p['name'] in selected]}
    assessment = assess_records(selection, records, evidence_root, scope, as_of)
    software = assess_portable(snapshot, portable)
    report = {'schema_version': 'asset-management-readiness-dossier/1.0', 'snapshot_sha256': snapshot['snapshot_sha256'],
              'selected_packages': selected, 'assessment': assessment, 'software_evidence': software,
              'portable_report': portable, 'workbook_reconciliation': 'not-assessed',
              'institution_acceptance': 'not-established', 'deployment_authorized': False, 'action_taken': False}
    report['dossier_sha256'] = stable_hash(report)
    if portfolio_snapshot(root)['snapshot_sha256'] != snapshot['snapshot_sha256']:
        raise ValueError('package/policy/tooling snapshot changed during dossier preparation')
    return snapshot, report, render_report(snapshot, report)


def save_dossier(directory, snapshot, report, markdown):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    for name, value in [('snapshot.json', snapshot), ('readiness.json', report)]:
        path = directory / name
        with path.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
        if load_json(path) != value:
            raise ValueError('saved dossier JSON readback mismatch')
    path = directory / 'report.md'
    with path.open('x', encoding='utf-8') as stream:
        stream.write(markdown)
    if path.read_text(encoding='utf-8') != markdown:
        raise ValueError('saved Markdown readback mismatch')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--as-of', required=True, help='Explicit assessment date YYYY-MM-DD')
    p.add_argument('--scope', type=Path)
    p.add_argument('--records', type=Path)
    p.add_argument('--portable-report', type=Path)
    p.add_argument('--package', action='append')
    p.add_argument('--output-directory', required=True, type=Path)
    args = p.parse_args(argv)
    try:
        if args.output_directory.exists() or args.output_directory.is_symlink():
            raise ValueError('output directory already exists; choose a new evidence destination')
        scope = load_json(args.scope) if args.scope else {key: None for key in SCOPE_FIELDS}
        records = load_json(args.records) if args.records else {'schema_version': RECORD_SCHEMA, 'records': []}
        portable = load_json(args.portable_report) if args.portable_report else None
        snapshot, report, markdown = build_dossier(args.root, scope, records, args.records.parent if args.records else args.root,
                                                   args.as_of, portable, args.package)
        save_dossier(args.output_directory, snapshot, report, markdown)
        print(f"Saved dossier for {len(report['selected_packages'])} AM packages; software evidence: {report['software_evidence']['status']}.")
        print('Institution acceptance: not-established. Deployment authorized: false.')
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
