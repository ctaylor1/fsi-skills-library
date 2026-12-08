"""Validate retained workflow observations without inventing measured performance."""
import math
import re
from collections import Counter

from acceptance_core import DIGEST, file_hash, iso_day, known, safe_file, stable_hash

SCHEMA = 'ir-workflow-observations/1.0'
METRICS = ('elapsed_seconds', 'human_review_minutes', 'rework_minutes',
           'exception_count', 'cost_amount', 'cost_currency')
FIELDS = {'run_id', 'package', 'content_sha256', 'scope', 'observed_on',
          'evidence_kind', 'task_family', 'condition', 'task_id', 'output_status',
          'measurements', 'evidence'}


def finite_nonnegative(value):
    if type(value) not in {int, float}:
        return False
    try:
        return math.isfinite(value) and value >= 0
    except OverflowError:
        return False


def assess_observations(snapshot, packet, evidence_root, scope, as_of):
    """Check source-bound supplied measurements; no inferred costs, uplift or approval."""
    from ir_readiness_lib import validate_scope

    day = iso_day(as_of)
    validate_scope(scope)
    result = {'schema_version': 'ir-workflow-observation-assessment/1.0',
              'status': 'not-supplied', 'observations': [], 'counts': {},
              'professional_acceptance_established': False,
              'institution_acceptance': 'not-established', 'deployment_authorized': False,
              'action_taken': False, 'comparative_uplift': None,
              'source_authentication': 'not-performed'}
    if packet is None:
        return result
    if (not isinstance(packet, dict)
            or set(packet) != {'schema_version', 'snapshot_sha256', 'observations'}
            or packet.get('schema_version') != SCHEMA
            or packet.get('snapshot_sha256') != snapshot['snapshot_sha256']
            or not isinstance(packet.get('observations'), list)):
        raise ValueError('observations require the current snapshot, schema and observations array')
    packages = {row['name']: row for row in snapshot['packages']}
    owners = set(snapshot['acceptance_packages'])
    families = {f'R{i:02d}' for i in range(1, 28)}
    seen = set()
    for row in packet['observations']:
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError('observation requires exactly the documented fields')
        if not known(row['run_id']) or row['run_id'] in seen or not known(row['task_id']):
            raise ValueError('run IDs must be unique; task IDs must be explicit')
        seen.add(row['run_id'])
        if not isinstance(row['package'], str) or row['package'] not in owners or row['package'] not in packages:
            raise ValueError('observations require a selected IR-owned package')
        if not isinstance(row['task_family'], str) or row['task_family'] not in families:
            raise ValueError('unknown representative request family')
        for field, choices in [('evidence_kind', {'synthetic', 'institutional'}),
                               ('condition', {'baseline', 'with-skills'}),
                               ('output_status', {'complete', 'partial', 'blocked', 'failed'})]:
            if not isinstance(row[field], str) or row[field] not in choices:
                raise ValueError('invalid observation ' + field)
        metrics = row['measurements']
        if not isinstance(metrics, dict) or set(metrics) != set(METRICS):
            raise ValueError('measurement fields must be explicit, with null for unmeasured values')
        for field in METRICS[:-1]:
            value = metrics[field]
            if value is not None and not finite_nonnegative(value):
                raise ValueError(field + ' must be a finite nonnegative number or null')
        if metrics['exception_count'] is not None and type(metrics['exception_count']) is not int:
            raise ValueError('exception_count must be an integer or null')
        currency = metrics['cost_currency']
        if ((metrics['cost_amount'] is None) != (currency is None)
                or currency is not None and (not isinstance(currency, str) or not re.fullmatch('[A-Z]{3}', currency))):
            raise ValueError('cost amount and three-letter currency must be supplied together or both null')
        issues = []
        if row['content_sha256'] != packages[row['package']]['content_sha256']:
            issues.append('package-changed')
        if row['scope'] != scope:
            issues.append('scope-mismatch')
        if not all(known(value) for value in scope.values()):
            issues.append('assessment-scope-unknown')
        try:
            if iso_day(row['observed_on']) > day:
                issues.append('observation-in-future')
        except ValueError:
            issues.append('observation-date-invalid')
        refs = row['evidence']
        if not isinstance(refs, list) or not refs:
            issues.append('evidence-missing')
        else:
            paths = set()
            for ref in refs:
                if (not isinstance(ref, dict) or set(ref) != {'path', 'sha256', 'locator'}
                        or not isinstance(ref.get('path'), str)
                        or not isinstance(ref.get('sha256'), str) or not DIGEST.fullmatch(ref['sha256'])
                        or not known(ref.get('locator'))):
                    issues.append('evidence-reference-invalid')
                    continue
                if ref['path'] in paths:
                    issues.append('duplicate-evidence')
                paths.add(ref['path'])
                try:
                    if file_hash(safe_file(evidence_root, ref['path'])) != ref['sha256']:
                        issues.append('evidence-changed')
                except (OSError, ValueError):
                    issues.append('evidence-unavailable')
        status = ('invalid-or-unresolved' if issues else 'synthetic-observation'
                  if row['evidence_kind'] == 'synthetic' else 'supplied-unverified')
        result['observations'].append({
            'run_id': row['run_id'], 'package': row['package'], 'task_family': row['task_family'],
            'condition': row['condition'], 'task_id': row['task_id'], 'output_status': row['output_status'],
            'evidence_kind': row['evidence_kind'], 'measurements': dict(metrics),
            'missing_measurements': [field for field in METRICS if metrics[field] is None],
            'status': status, 'issues': sorted(set(issues)), 'record_sha256': stable_hash(row)})
    result['counts'] = dict(Counter(row['status'] for row in result['observations']))
    result['status'] = ('invalid-or-unresolved' if result['counts'].get('invalid-or-unresolved')
                        else 'supplied-observations' if result['observations'] else 'not-supplied')
    result['supplied_packet'] = packet
    result['supplied_packet_sha256'] = stable_hash(packet)
    return result
