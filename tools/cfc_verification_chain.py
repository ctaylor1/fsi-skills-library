"""Versioned CFC source/governance verification; no approval or authentication authority."""
from __future__ import annotations
from pathlib import Path

from acceptance_core import DIGEST, file_hash, iso_day, load_json, safe_file

LEDGER = 'docs/compliance-financial-crime/acceptance/implementation-verification-ledger.json'
SCHEMA = 'compliance-governance-verification/1.0'


def _source_map(value):
    if not isinstance(value, dict) or not value:
        raise ValueError('nonempty verification source map required')
    for path, digest in value.items():
        if not isinstance(path, str) or not isinstance(digest, str) or not DIGEST.fullmatch(digest):
            raise ValueError('verification source paths and SHA256 digests required')
    return value


def _governance_change(path):
    """An acceptance addendum cannot disguise an unreviewed native algorithm change."""
    if path.startswith(('skills/', 'shared/')) and path.endswith('.py'):
        return False
    if path.startswith('catalog/'):
        return path == 'catalog/compliance-resource-lock.json'
    if path.startswith('skills/'):
        return path.endswith('/references/package-manifest.json') or path in {
            'skills/compliance-financial-crime/compliance-financial-crime-router/references/source-catalog.json',
            'skills/compliance-financial-crime/sanctions-match-investigator/references/domain-rules.md'}
    return path in {'shared/compliance-financial-crime/source-catalog.json',
                    'docs/compliance-financial-crime/REMAINING-WORK.md'} or path.startswith(
        ('tools/', 'docs/compliance-financial-crime/acceptance/'))


def current_verification(root, baseline_path, as_of):
    """Retain the Phase4 record and require an exact, append-only source transition."""
    root = Path(root)
    assessed = iso_day(as_of)
    try:
        baseline_file = safe_file(root, baseline_path)
        baseline = load_json(baseline_file)
        if (baseline.get('schema_version') != 'compliance-phase4-verification/1.0'
                or baseline.get('passed') is not True or baseline.get('authority_granted') is not False
                or baseline.get('professional_acceptance') != 'not-established'
                or baseline.get('source_authentication') != 'not-established'
                or baseline.get('release_performed') is not False):
            raise ValueError('baseline bounded verification is not affirmative')
        if (not isinstance(baseline.get('checks'), dict) or not baseline['checks']
                or any(type(v) is not int or v < 0 for v in baseline['checks'].values())):
            raise ValueError('baseline check counts are missing or invalid')
        sources = dict(_source_map(baseline.get('source_files')))
        parent_hash = file_hash(baseline_file)
        parent_day = iso_day(baseline['as_of'])
        chain = [baseline_path]
        current_path = baseline_path
        ledger_file = root / LEDGER
        if ledger_file.exists() or ledger_file.is_symlink():
            ledger = load_json(safe_file(root, LEDGER))
            if set(ledger) != {'schema_version', 'baseline', 'addenda'} or ledger['schema_version'] != 'compliance-verification-ledger/1.0':
                raise ValueError('unsupported verification ledger')
            if ledger['baseline'] != baseline_path or not isinstance(ledger['addenda'], list):
                raise ValueError('verification ledger must retain the exact Phase4 baseline')
            if len(set(ledger['addenda'])) != len(ledger['addenda']):
                raise ValueError('duplicate verification addendum')
            for relative in ledger['addenda']:
                if not isinstance(relative, str) or not relative.startswith('docs/compliance-financial-crime/acceptance/') or relative == LEDGER:
                    raise ValueError('addenda belong below CFC acceptance and cannot replace the ledger')
                path = safe_file(root, relative); record = load_json(path)
                required = {'schema_version', 'as_of', 'parent_sha256', 'passed', 'scope', 'reason',
                            'changes', 'source_files', 'checks', 'acceptance_established', 'authority_granted'}
                if set(record) != required or record['schema_version'] != SCHEMA:
                    raise ValueError('unsupported governance verification record')
                if record['parent_sha256'] != parent_hash:
                    raise ValueError('verification parent differs from the retained prior record')
                day = iso_day(record['as_of'])
                if not parent_day <= day <= assessed:
                    raise ValueError('verification chronology is invalid or future')
                if record['passed'] is not True or record['acceptance_established'] is not False or record['authority_granted'] is not False:
                    raise ValueError('addendum must be affirmative software evidence only, never acceptance authority')
                if not isinstance(record['scope'], str) or not record['scope'].strip() or not isinstance(record['reason'], str) or not record['reason'].strip():
                    raise ValueError('exact governance verification scope and reason required')
                checks = record['checks']
                if not isinstance(checks, list) or not checks or any(not isinstance(c, dict) or c.get('passed') is not True for c in checks):
                    raise ValueError('missing, negative or unresolved verification check')
                names = set()
                for check in checks:
                    if set(check) != {'name', 'command', 'expected_exit', 'actual_exit', 'log_path', 'log_sha256', 'passed'}:
                        raise ValueError('concrete verification command and log binding required')
                    if (not isinstance(check['name'], str) or not check['name'].strip() or check['name'] in names
                            or not isinstance(check['command'], list) or not check['command']
                            or any(not isinstance(arg, str) or not arg.strip() for arg in check['command'])
                            or type(check['expected_exit']) is not int or check['expected_exit'] != 0
                            or type(check['actual_exit']) is not int or check['actual_exit'] != 0):
                        raise ValueError('verification command is missing, duplicate or did not pass')
                    names.add(check['name'])
                    if (not isinstance(check['log_path'], str)
                            or not check['log_path'].startswith('docs/compliance-financial-crime/acceptance/')
                            or file_hash(safe_file(root, check['log_path'])) != check['log_sha256']):
                        raise ValueError('verification command log differs from its binding')
                updated = dict(_source_map(record['source_files']))
                if not set(sources).issubset(updated):
                    raise ValueError('addendum dropped retained source bindings')
                if relative in updated or any(old in updated for old in chain):
                    raise ValueError('verification records cannot be their own source bindings')
                expected = {key: (sources.get(key), value) for key, value in updated.items() if sources.get(key) != value}
                changes = record['changes']
                if not isinstance(changes, list):
                    raise ValueError('explicit source transition required')
                actual = {}
                for change in changes:
                    if not isinstance(change, dict) or set(change) != {'path', 'before_sha256', 'after_sha256'} or change['path'] in actual:
                        raise ValueError('duplicate or malformed source transition')
                    actual[change['path']] = change['before_sha256'], change['after_sha256']
                if actual != expected:
                    raise ValueError('source transition does not exactly reconcile to parent')
                for changed in expected:
                    if not _governance_change(changed):
                        raise ValueError('governance addendum cannot approve native/runtime or roadmap changes: ' + changed)
                # Ledger selection is itself bound; do not silently choose a later positive record.
                if LEDGER not in updated:
                    raise ValueError('verification must bind the ledger selection')
                sources = updated; parent_hash = file_hash(path); parent_day = day
                chain.append(relative); current_path = relative
        issues = []
        if parent_day > assessed:
            issues.append('baseline verification is future to assessment')
        for relative, expected in sources.items():
            try:
                if file_hash(safe_file(root, relative)) != expected:
                    issues.append('verification source changed: ' + relative)
            except (ValueError, OSError):
                issues.append('verification source unavailable: ' + relative)
        return {'source_files': sources, 'issues': issues, 'record_path': current_path,
                'chain': chain, 'authority_granted': False, 'acceptance_established': False}
    except (ValueError, OSError, KeyError, TypeError) as exc:
        return {'source_files': {}, 'issues': ['verification chain invalid: ' + str(exc)],
                'record_path': None, 'chain': [], 'authority_granted': False, 'acceptance_established': False}
