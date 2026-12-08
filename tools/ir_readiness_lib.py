"""Version-bound Investment Research evidence inventory; no approval authority."""
from __future__ import annotations

from pathlib import Path
import re

from acceptance_core import (
    assess_portable as core_portable,
    assess_records as core_records,
    file_hash,
    known,
    load_json,
    package_snapshot,
    safe_file,
    stable_hash,
)

SCHEMA = 'ir-readiness/1.0'
RECORD_SCHEMA = 'ir-review-records/1.0'
PORTABLE_SCHEMA = 'ir-readiness-portable/1.0'
SCOPE_FIELDS = (
    'institution', 'environment', 'purpose', 'audience', 'subject_type', 'subject_id',
    'issuer_profile', 'accounting_basis', 'currency', 'unit', 'period', 'jurisdiction',
    'method', 'method_version', 'source_profile', 'information_barrier',
)
REQUEST_MATRIX = 'docs/investment-research/workflow-completion-2026-11-05/requests.json'
SHARED_OWNERS = {
    'financials-normalizer': ('skills/finance-operations/financials-normalizer', 'Finance & Operations'),
    'document-version-comparator': ('skills/data-ai-model-governance/document-version-comparator', 'Data, AI & Model Governance'),
}
ADAPTER_IDS = frozenset((
    'forecast-to-dcf', 'capital-structure-to-liquidity', 'terms-to-covenant',
    'dcf-to-reconciliation', 'model-review-to-initiation', 'model-update-to-three-statement',
    'model-update-to-dcf', 'event-impact-to-quality', 'macro-observations-to-theme',
))
CONTROL_FILES = (
    'docs/BUILD-STANDARDS.md',
    'docs/investment-research/acceptance/requirements.json',
    'docs/investment-research/acceptance/receipt-schema.json',
    'docs/investment-research/acceptance/observation-schema.json',
    'catalog/investment-research-capabilities.json', 'catalog/investment-research-routes.json',
    'catalog/investment-research-adapters.json', 'catalog/investment-research-migrations.json',
    'catalog/investment-research-phase2-capabilities.json',
    'catalog/investment-research-phase3-capabilities.json',
    'catalog/investment-research-phase4-capabilities.json',
    'catalog/investment-resource-lock.json',
    'shared/investment-research/evidence-standard.md',
    'shared/investment-research/research-records.schema.json',
    'shared/investment-research/research_runtime.py',
    'shared/investment-research/analysis_contract.py',
    'shared/investment-research/reviewed_handoffs.py',
    'shared/investment-data/native_integrity.py',
    'tools/acceptance_core.py', 'tools/portable_eval_core.py',
    'tools/ir_readiness_lib.py', 'tools/run_ir_readiness_portable.py',
    'tools/check_ir_readiness.py', 'tools/ir_observations.py', REQUEST_MATRIX,
)
VERSION = re.compile(r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\Z')
PLACEHOLDERS = frozenset((
    'unknown', 'na', 'none', 'null', 'pending', 'not supplied', 'not available',
    'not applicable', 'unspecified', 'missing', 'tbd', 'to be determined',
    'latest', 'current', 'default', 'any', 'all', '*',
))


def native_version(path):
    """Read the repository's explicit frontmatter release scalar without YAML dependencies."""
    text = Path(path).read_text(encoding='utf-8')
    if not text.startswith('---\n') or '\n---\n' not in text[4:]:
        raise ValueError('native package requires frontmatter')
    frontmatter = text.split('\n---\n', 1)[0]
    lines = frontmatter.splitlines()[1:]
    metadata_headers = [i for i, line in enumerate(lines) if line == 'metadata:']
    if len(metadata_headers) != 1:
        raise ValueError('native package requires one explicit metadata block')
    metadata = []
    for line in lines[metadata_headers[0] + 1:]:
        if line and not line[0].isspace():
            break
        metadata.append(line)
    matches = re.findall(r'^  aws-fsi-version:\s*([^\n]+)$', '\n'.join(metadata), re.M)
    if len(matches) != 1:
        raise ValueError('native package requires one aws-fsi-version scalar')
    scalar = matches[0].strip()
    if len(scalar) >= 2 and scalar[0] == scalar[-1] and scalar[0] in {'"', "'"}:
        scalar = scalar[1:-1]
    if not VERSION.fullmatch(scalar):
        raise ValueError('native package version must be major.minor.patch')
    return scalar


def evaluation_contract(evaluations):
    if not isinstance(evaluations, dict) or not isinstance(evaluations.get('evals'), list):
        raise ValueError('evaluation manifest requires an evals array')
    checks, not_run, seen = [], [], set()
    for collection in ('evals', 'planned_natural_language_evals'):
        rows = evaluations.get(collection, [])
        if not isinstance(rows, list):
            raise ValueError('evaluation collection must be an array')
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
    if not any(c['expect_exit'] == 0 for c in checks) or not any(c['expect_exit'] != 0 for c in checks):
        raise ValueError('package requires positive and negative executable checks')
    return checks, not_run


def _unique(rows, key, label):
    if not isinstance(rows, list) or any(not isinstance(row, dict) or not known(row.get(key)) for row in rows):
        raise ValueError(label + ' requires object rows with known ' + key)
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError('duplicate ' + label + ' ' + key)
    return result


def portfolio_snapshot(root):
    root = Path(root).resolve()
    document = load_json(safe_file(root, 'catalog/investment-research-capabilities.json'))
    capabilities = _unique(document.get('capabilities'), 'name', 'capability')
    if (document.get('target_count') != 42 or len(capabilities) != 42
            or {row.get('id') for row in capabilities.values()} != {f'IR-{i:03d}' for i in range(1, 43)}
            or document.get('retained_legacy') != []):
        raise ValueError('readiness profile requires exactly 42 current native capabilities and no duplicate legacy packages')
    installed = {p.parent.name for p in (root / 'skills/investment-research').glob('*/SKILL.md')}
    if installed != set(capabilities):
        raise ValueError('IR installed inventory differs from 42-capability registry')
    shared = _unique(document.get('shared_owners'), 'name', 'shared owner')
    if set(shared) != set(SHARED_OWNERS) or any(
        (shared[name].get('path'), shared[name].get('category')) != expected
        for name, expected in SHARED_OWNERS.items()
    ):
        raise ValueError('shared owner inventory must contain the two explicit adjacent owners')
    catalog = _unique(load_json(safe_file(root, 'catalog/skills-catalog.json')).get('skills'), 'name', 'catalog')
    router = 'skills/investment-research/investment-research-router/references/'
    if load_json(safe_file(root, router + 'capabilities.json')) != document:
        raise ValueError('canonical and bundled capability registries differ')
    packages = []
    for name, row in sorted((capabilities | shared).items()):
        relative = row.get('path')
        if not isinstance(relative, str) or Path(relative).name != name:
            raise ValueError('package name/path mismatch')
        if name in capabilities:
            if (relative != 'skills/investment-research/' + name
                    or row.get('category') != 'Investment Research'
                    or row.get('support_status') != 'bounded-native'
                    or row.get('authority') != 'draft-only'
                    or row.get('professional_acceptance') != 'not-established'):
                raise ValueError('unsupported native capability scope or authority: ' + name)
        if name not in catalog or catalog[name].get('category') != row.get('category'):
            raise ValueError('native/adjacent catalog ownership drift: ' + name)
        skill = safe_file(root, relative + '/SKILL.md')
        version = native_version(skill)
        if catalog[name].get('version') != version or (name in capabilities and row.get('package_version') != version):
            raise ValueError('native/catalog/capability version mismatch: ' + name)
        contents = package_snapshot(root / relative)
        manifest = load_json(safe_file(root, relative + '/references/package-manifest.json'))
        manifest_files = {p: h for p, h in contents['files'].items() if p != 'references/package-manifest.json'}
        if (manifest.get('schema_version') != 'portable-skill-package/1.0'
                or manifest.get('skill') != name or manifest.get('files') != manifest_files):
            raise ValueError('native package manifest inventory/hash mismatch: ' + name)
        evaluations = load_json(safe_file(root, relative + '/evals/evals.json'))
        checks, not_run = evaluation_contract(evaluations)
        packages.append({
            'name': name, 'path': relative, 'category': row['category'], 'version': version,
            'risk_tier': catalog[name].get('risk_tier'), 'primary_user': catalog[name].get('primary_user'),
            'catalog_row': catalog[name], 'capability': row,
            'acceptance_owner': 'Investment Research' if name in capabilities else 'adjacent-domain',
            'checks_manifest_sha256': stable_hash(evaluations), 'expected_checks': checks,
            'unexecuted_evaluations': not_run, **contents,
        })
    adapter_document = load_json(safe_file(root, 'catalog/investment-research-adapters.json'))
    adapters = _unique(adapter_document.get('adapters'), 'id', 'adapter')
    if set(adapters) != ADAPTER_IDS:
        raise ValueError('reviewed adapter inventory must contain exactly the nine approved IDs')
    for adapter in adapters.values():
        if (adapter.get('producer') not in capabilities or adapter.get('receiver') not in capabilities
                or not known(adapter.get('mapping')) or not known(adapter.get('scope'))):
            raise ValueError('adapter dependency or mapping is unresolved')
    declared_adapter_ids = set()
    for phase in (2, 3, 4):
        phase_document = load_json(safe_file(root, f'catalog/investment-research-phase{phase}-capabilities.json'))
        declared_adapter_ids.update(phase_document['reviewed_adapters'])
    routes = load_json(safe_file(root, 'catalog/investment-research-routes.json'))
    if (declared_adapter_ids != ADAPTER_IDS or routes.get('reviewed_adapters') != adapter_document['adapters']
            or load_json(safe_file(root, router + 'adapters.json')) != adapter_document
            or load_json(safe_file(root, router + 'routes.json')) != routes):
        raise ValueError('canonical, phase and bundled adapter/route inventory mismatch')
    matrix = load_json(safe_file(root, REQUEST_MATRIX))
    families = _unique(matrix.get('families'), 'id', 'request family')
    if set(families) != {f'R{i:02d}' for i in range(1, 28)}:
        raise ValueError('request inventory must contain exactly R01 through R27')
    for family in families.values():
        if (family.get('primary_skill') not in catalog or family.get('full_request_end_to_end_acceptance') is not False
                or any(not known(family.get(k)) for k in ('request', 'intent', 'supported_slice', 'positive_execution', 'adverse_execution'))):
            raise ValueError('request family has unresolved ownership/scope or unsupported acceptance')
    result = {
        'schema_version': SCHEMA, 'investment_research_packages': 42, 'shared_packages': 2,
        'acceptance_packages': sorted(capabilities), 'packages': packages,
        'adapter_ids': sorted(adapters), 'adapter_inventory': adapter_document['adapters'],
        'request_families': matrix['families'], 'request_family_ids': sorted(families),
        'adapter_execution': 'not-assessed-registry-inventory-only',
        'request_execution': 'not-assessed-registry-inventory-only',
        'control_files': {p: file_hash(safe_file(root, p)) for p in CONTROL_FILES},
        'scope': '42 IR-owned acceptance packages; two adjacent owners are included only for software portability. Adapter/family inventories are not executed workflow evidence.',
    }
    result['snapshot_sha256'] = stable_hash(result)
    return result


def validate_scope(scope):
    if not isinstance(scope, dict) or set(scope) != set(SCOPE_FIELDS):
        raise ValueError('assessment scope must contain exactly ' + ', '.join(SCOPE_FIELDS))
    for field, value in scope.items():
        if value is not None and not known(value):
            raise ValueError(field + ' must be known text or explicit null')
        if isinstance(value, str):
            normalized = ' '.join(value.strip().lower().replace('/', '').replace('-', ' ').split())
            if normalized in PLACEHOLDERS:
                raise ValueError(field + ' requires an explicit scope identifier, not a placeholder or floating alias')
    return scope


def assess_records(snapshot, packet, evidence_root, scope, as_of):
    validate_scope(scope)
    owned = set(snapshot.get('acceptance_packages', []))
    selected = [p for p in snapshot['packages'] if p['name'] in owned]
    if not selected:
        raise ValueError('select at least one IR-owned acceptance package')
    selection = {**snapshot, 'packages': selected}
    return core_records(selection, packet, evidence_root, scope, as_of,
                        scope_fields=SCOPE_FIELDS, record_schema=RECORD_SCHEMA)


def assess_portable(snapshot, report):
    if isinstance(report, dict) and report.get('schema_version') == 'ir-portable-evidence/1.0':
        return {'status': 'legacy-summary-only',
                'issues': ['legacy-report-lacks-current-snapshot-and-command-observations'],
                'report_sha256': stable_hash(report), 'source_authentication': 'not-performed',
                'professional_acceptance_established': False}
    result = core_portable(snapshot, report, report_schema=PORTABLE_SCHEMA)
    if result['status'] != 'matching-supplied-software-report':
        return result
    issues = []
    packages = {p['name']: p for p in snapshot['packages']}
    checks, planned_count = [], 0
    for row in report['packages']:
        checks.extend(row['checks'])
        expected = packages[row['name']].get('unexecuted_evaluations', [])
        planned_count += len(expected)
        planned = row.get('planned_unexecuted')
        if (not isinstance(planned, list) or any(not isinstance(x, dict) for x in planned)
                or [x.get('eval') for x in planned] != [x['eval'] for x in expected]
                or any(x.get('execution_status') != 'not-run' or set(x) != {'eval', 'execution_status', 'reason'} for x in planned)):
            issues.append('unexecuted-evaluation-coverage-mismatch')
        if any(check.get('runtime_failures') != [] for check in row['checks']):
            issues.append('runtime-failure-screen-missing-or-failed')
    expected_counts = {'command_count': len(checks), 'executed_count': len(checks),
                       'passed_count': len(checks), 'failed_count': 0,
                       'planned_unexecuted_count': planned_count}
    if any(type(report.get(k)) is not int or report[k] != value for k, value in expected_counts.items()):
        issues.append('summary-count-mismatch')
    if (report.get('deployment_authorized', False) is not False
            or report.get('professional_acceptance_established', False) is not False
            or report.get('full_blueprint_acceptance', False) is not False):
        issues.append('unsupported-authority-claim')
    if issues:
        result['status'] = 'invalid-or-failed'
        result['issues'] = sorted(set(issues))
    return result
