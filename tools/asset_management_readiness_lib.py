"""AM acceptance evidence adapter; institutional decisions remain supplied/unverified."""
from pathlib import Path

from acceptance_core import assess_portable as core_portable
from acceptance_core import assess_records as core_records
from acceptance_core import file_hash, known, load_json, package_snapshot, safe_file, stable_hash

SCHEMA = 'asset-management-readiness/1.0'
RECORD_SCHEMA = 'asset-management-review-records/1.0'
PORTABLE_SCHEMA = 'portable-asset-management/1.0'
SCOPE_FIELDS = ('institution', 'environment', 'capacity', 'subject_type', 'object_id', 'mandate_id',
                'book_basis', 'currency', 'jurisdiction', 'method', 'method_version', 'engine_profile',
                'source_profile', 'audience')
CONTROL_FILES = (
    'docs/BUILD-STANDARDS.md', 'docs/asset-management/SOURCE-GOVERNANCE.md',
    'docs/asset-management/acceptance/requirements.json',
    'docs/asset-management/acceptance/receipt-schema.json',
    'catalog/asset-management-capabilities.json', 'catalog/asset-management-migrations.json',
    'catalog/asset-management-phase2-capabilities.json', 'catalog/asset-management-phase3-capabilities.json',
    'catalog/asset-management-phase4-capabilities.json', 'catalog/investment-resource-lock.json',
    'shared/asset-management/investment_contract.py', 'shared/asset-management/specialist_contract.py',
    'shared/asset-management/specialist-engine-contract.md', 'shared/asset-management/gateway-contract.md',
    'tools/acceptance_core.py', 'tools/portable_eval_core.py', 'tools/asset_management_readiness_lib.py',
    'tools/check_asset_management_readiness.py', 'tools/run_asset_management_portable.py',
)


def portfolio_paths(root):
    """Same affected population as the existing AM runner; validate AM ownership separately."""
    root = Path(root)
    moves = load_json(root / 'catalog/asset-management-migrations.json')['migrations']
    paths = {row['new_path'] for row in moves}
    phases = {}
    for phase in (2, 3, 4):
        phases[phase] = load_json(root / f'catalog/asset-management-phase{phase}-capabilities.json')
        paths.update(row['path'] for row in phases[phase]['new_packages'].values())
    paths.add('skills/asset-management/asset-management-router')
    caps = load_json(root / 'catalog/asset-management-capabilities.json')['capabilities']
    am = {row['name']: row for row in caps if row['category'] == 'Asset Management' and row['support_status'] != 'planned'}
    installed = {p.parent.name for p in (root / 'skills/asset-management').glob('*/SKILL.md')}
    if installed != set(am):
        raise ValueError('AM installed inventory differs from capability support manifest')
    if {Path(p).name for p in paths if p.startswith('skills/asset-management/')} != set(am):
        raise ValueError('AM approved phase inventory differs from capability support manifest')
    return sorted(paths), am, phases[4].get('expanded_packages', {})


def evaluation_contract(evaluations):
    if not isinstance(evaluations, dict) or not isinstance(evaluations.get('evals'), list):
        raise ValueError('evaluation manifest requires an evals array')  # noqa: TRY004 - preserve the public validation error contract.
    checks, not_run, seen = [], [], set()
    for collection in ('evals', 'planned_natural_language_evals'):
        rows = evaluations.get(collection, [])
        if not isinstance(rows, list):
            raise ValueError('evaluation collection must be an array')  # noqa: TRY004 - preserve the public validation error contract.
        for case in rows:
            if not isinstance(case, dict) or not known(case.get('id')) or case['id'] in seen:
                raise ValueError('evaluations require unique known IDs')
            seen.add(case['id'])
            if 'command' in case:
                if collection != 'evals' or not known(case['command']) or type(case.get('expect_exit')) is not int:
                    raise ValueError('executable evaluation needs a command and integer expected exit')
                contains = case.get('expect_contains', [])
                if not isinstance(contains, list) or any(not isinstance(x, str) for x in contains):
                    raise ValueError('expect_contains must be a string array')
                checks.append({k: case[k] for k in ('id', 'command', 'expect_exit')} | {'expect_contains': contains})
            else:
                not_run.append({'collection': collection, 'eval': case, 'execution_status': 'not-run'})
    if not checks:
        raise ValueError('package requires executable checks')
    return checks, not_run


def portfolio_snapshot(root):
    root = Path(root).resolve()
    paths, am, expanded = portfolio_paths(root)
    rows = load_json(root / 'catalog/skills-catalog.json')['skills']
    by_name = {}
    for row in rows:
        if row['name'] in by_name:
            raise ValueError('duplicate catalog name: ' + row['name'])
        by_name[row['name']] = row
    packages = []
    for relative in paths:
        name = Path(relative).name
        if name not in by_name:
            raise ValueError('affected package absent from catalog: ' + name)
        if name in am and by_name[name]['category'] != 'Asset Management':
            raise ValueError('AM catalog ownership drift: ' + name)
        safe_file(root, relative + '/SKILL.md')
        evaluations = load_json(safe_file(root, relative + '/evals/evals.json'))
        checks, not_run = evaluation_contract(evaluations)
        row = by_name[name]
        packages.append({
            'name': name, 'path': relative, 'category': row['category'], 'version': row.get('version'),
            'risk_tier': row.get('risk_tier'), 'primary_user': row.get('primary_user'), 'catalog_row': row,
            'acceptance_owner': 'Asset Management' if name in am else 'adjacent-domain',
            'capability': am.get(name), 'specialist_extension': expanded.get(name, {}).get('extension'),
            'checks_manifest_sha256': stable_hash(evaluations), 'expected_checks': checks,
            'unexecuted_evaluations': not_run, **package_snapshot(root / relative),
        })
    result = {
        'schema_version': SCHEMA, 'asset_management_packages': len(am),
        'adjacent_packages': len(packages) - len(am), 'acceptance_packages': sorted(am), 'packages': packages,
        'control_files': {p: file_hash(safe_file(root, p)) for p in CONTROL_FILES},
        'scope': 'AM acceptance ownership; affected migrated/shared packages included only for software portability. No external access or transitive installation assumed.',
    }
    result['snapshot_sha256'] = stable_hash(result)
    return result


def assess_records(snapshot, packet, evidence_root, scope, as_of):
    if isinstance(scope, dict):
        for field in ('method', 'method_version', 'engine_profile', 'source_profile'):
            value = scope.get(field)
            if isinstance(value, str) and value.strip().lower() in {'latest', 'current', 'default', 'any', 'all', '*'}:
                raise ValueError(field + ' requires a pinned scope identifier, not a floating alias')
    return core_records(snapshot, packet, evidence_root, scope, as_of,
                        scope_fields=SCOPE_FIELDS, record_schema=RECORD_SCHEMA)


def assess_portable(snapshot, report):
    result = core_portable(snapshot, report, report_schema=PORTABLE_SCHEMA)
    if result['status'] != 'matching-supplied-software-report':
        return result
    issues = []
    packages = {p['name']: p for p in snapshot['packages']}
    all_checks, planned_count = [], 0
    for row in report['packages']:
        all_checks.extend(row['checks'])
        planned = row.get('planned_unexecuted')
        expected = packages[row['name']].get('unexecuted_evaluations', [])
        planned_count += len(expected)
        if (not isinstance(planned, list) or any(not isinstance(x, dict) for x in planned)
                or [x.get('eval') for x in planned] != [x['eval'] for x in expected]
                or any(x.get('execution_status') != 'not-run' or set(x) != {'eval', 'execution_status', 'reason'} for x in planned)):
            issues.append('unexecuted-evaluation-coverage-mismatch')
        if any(check.get('runtime_failures') != [] for check in row['checks']):
            issues.append('runtime-failure-screen-missing-or-failed')
    expected_counts = {'command_count': len(all_checks), 'executed_count': len(all_checks),
                       'passed_count': len(all_checks), 'failed_count': 0,
                       'planned_unexecuted_count': planned_count}
    if any(type(report.get(k)) is not int or report[k] != v for k, v in expected_counts.items()):
        issues.append('summary-count-mismatch')
    if report.get('deployment_authorized', False) is not False or report.get('professional_acceptance_established', False) is not False:
        issues.append('unsupported-authority-claim')
    if issues:
        result['status'] = 'invalid-or-failed'
        result['issues'] = sorted(set(issues))
    return result
