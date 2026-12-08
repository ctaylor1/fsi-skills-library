"""Assess supplied package ownership plans for a bound A4 release candidate."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from acceptance_core import assess_records, iso_day, known, stable_hash
from compliance_deployment_acceptance import SCOPE_FIELDS, scope_contract

SCHEMA = 'compliance-continuing-ownership/1.0'
RESPONSIBILITIES = ('source_updates', 'change_control', 'incident_response', 'recertification')
PLAN_FIELDS = {'next_recertification_on', 'responsibilities'}


def plan_issues(record, as_of):
    issues = []
    responsibilities = record.get('responsibilities')
    if (not isinstance(responsibilities, dict) or set(responsibilities) != set(RESPONSIBILITIES)
            or not all(known(procedure) for procedure in responsibilities.values())):
        issues.append('ownership-responsibilities-incomplete')
    try:
        reviewed = iso_day(record.get('reviewed_on'))
        effective = iso_day(record.get('effective_from'))
        due = iso_day(record.get('next_recertification_on'))
        expiry = iso_day(record.get('expires_on'))
    except ValueError:
        issues.append('recertification-date-invalid')
    else:
        if not (reviewed < due <= expiry and effective <= due):
            issues.append('recertification-window-invalid')
        elif due < as_of:
            issues.append('recertification-overdue')
    if record.get('decision') == 'not-applicable':
        issues.append('ownership-applicability-unresolved')
    return issues


def ownership_status(row):
    if row['issues'] == ['recertification-overdue']:
        return 'overdue'
    if row['issues']:
        return 'invalid-or-unresolved'
    if row['decision'] in ('rejected', 'needs-work'):
        return 'recorded-negative'
    return 'supplied-unverified'


def assess_ownership(snapshot, scope, records, evidence_root, as_of):
    """Review the plans within the caller's exact snapshot and release scope."""
    scope_contract(scope)
    evidence_root = Path(evidence_root)
    if not evidence_root.is_dir() or evidence_root.is_symlink():
        raise ValueError('ownership evidence root must be a real directory')
    if not isinstance(records, list) or not all(
        isinstance(record, dict) and record.get('gate') == 'operations' for record in records
    ):
        raise ValueError('ownership requires package records with the operations gate')

    core_records = [
        {field: value for field, value in record.items() if field not in PLAN_FIELDS}
        for record in records
    ]
    assessment = assess_records(
        snapshot, {'schema_version': SCHEMA, 'records': core_records}, evidence_root,
        scope, as_of, scope_fields=SCOPE_FIELDS, record_schema=SCHEMA,
    )
    day = iso_day(as_of)
    for row, record in zip(assessment['records'], records, strict=True):
        row['issues'] = sorted(set(row['issues']) | set(plan_issues(record, day)))
        row['record_sha256'] = stable_hash(record)
        row['next_recertification_on'] = record.get('next_recertification_on')
        row['status'] = ownership_status(row)

    by_id = {row['record_id']: row for row in assessment['records']}
    packages = []
    for cell in assessment['gates']:
        if cell['gate'] == 'operations':
            ids = cell['record_ids']
            status = by_id[ids[0]]['status'] if len(ids) == 1 else cell['status']
            packages.append({'package': cell['package'], 'status': status, 'record_ids': ids})

    return {
        'schema_version': SCHEMA,
        'as_of': assessment['as_of'],
        'snapshot_sha256': snapshot['snapshot_sha256'],
        'scope_sha256': stable_hash(scope),
        'records': assessment['records'],
        'packages': packages,
        'counts': {
            'packages': len(packages),
            'supplied_records': len(records),
            'package_statuses': dict(Counter(row['status'] for row in packages)),
        },
        'supplied_records': records,
        'supplied_records_sha256': stable_hash(records),
        'ownership_acceptance_established': False,
        'reviewer_identity_authenticated': False,
        'authority_granted': False,
    }
