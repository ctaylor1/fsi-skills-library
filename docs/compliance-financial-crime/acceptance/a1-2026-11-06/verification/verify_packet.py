"""Read back retained A1 artifacts and current bytes; no source/legal authentication."""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path


def verify(root):
    root = Path(root).resolve()
    sys.path.insert(0, str(root / 'tools'))
    from acceptance_core import file_hash, load_json, safe_file
    from compliance_source_acceptance import assess, portfolio
    base = root / 'docs/compliance-financial-crime/acceptance/a1-2026-11-06'
    checks = {}
    original = load_json(base / 'initial-source-state.json')['files']
    history = [p for p in original if re.match(r'docs/compliance-financial-crime/phase[1-4]-validation/', p)]
    checks['historical_phase_records_unchanged'] = bool(history) and all(file_hash(safe_file(root, p)) == original[p] for p in history)
    packages = portfolio(root)
    prefixes = tuple(p['path'] + '/' for p in packages)
    scripts = [p for p in original if p.startswith(prefixes) and '/scripts/' in p]
    checks['all_affected_native_scripts_unchanged'] = bool(scripts) and all(file_hash(safe_file(root, p)) == original[p] for p in scripts)
    current_scripts = {str(p.relative_to(root)) for package in packages for p in (root / package['path'] / 'scripts').rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
    checks['no_new_or_removed_affected_native_scripts'] = current_scripts == set(scripts)
    manifest = load_json(base / 'workbook/manifest.json')
    checks['all_copied_workbook_artifacts_match_original_manifest'] = all(file_hash(safe_file(base / 'workbook', p['path'])) == p['sha256'] for p in manifest['artifacts'])
    baseline = load_json(base / 'workbook/baseline.json')
    checks['original_local_source_workbook_unchanged'] = file_hash(Path(baseline['source'])) == baseline['source_sha256_before']
    checks['catalog_and_workbook_inputs_unchanged_since_reconciliation'] = all(file_hash(safe_file(root, p)) == sha for p, sha in baseline['inputs'].items())
    independent = load_json(base / 'workbook/independent-readback.json')
    checks['independent_workbook_readback_12_checks_pass'] = independent['status'] == 'PASS' and len(independent['checks']) == 12 and all(independent['checks'].values())
    review = load_json(base / 'public-sources/review.json')
    catalog = load_json(root / review['current_catalog']['path'])
    checks['public_review_binds_current_catalog'] = file_hash(root / review['current_catalog']['path']) == review['current_catalog']['sha256']
    checks['public_review_retains_explicit_nonacceptance'] = review['institutional_acceptance'] == 'not-established' and review['authority_granted'] is False and catalog['institutional_approval'] == 'not-established'
    checks['39_canonical_and_27_additional_exact_reviews'] = len(review['canonical_reviews']) == 39 and len(review['additional_reviews']) == 27 and {r['url'] for r in review['canonical_reviews']} == {r['url'] for r in catalog['sources']}
    dependencies = {}
    for package in packages:
        for f in (root / package['path'] / 'references').glob('*source-map*.md'):
            for url in re.findall(r'https?://[^\s<>`)\]]+', f.read_text()):
                url = url.split('#')[0].rstrip('/.,;')
                dependencies.setdefault(url, set()).add(str(f.relative_to(root)))
    checks['current_source_map_inventory_matches_review'] = {u: sorted(paths) for u, paths in dependencies.items()} == {u: sorted(paths) for u, paths in review['source_map_dependencies'].items()}
    all_urls = {r['url'] for r in review['canonical_reviews'] + review['additional_reviews']}
    checks['66_exact_url_union_covered_without_inferred_aliases'] = len(all_urls) == 66 and all_urls == set(dependencies) | {r['url'] for r in catalog['sources']}
    corrections = load_json(base / 'public-sources/corrections.json')
    before = load_json(base / 'public-sources/source-catalog.before.json')
    checks['historical_source_catalog_and_correction_ledger_bind'] = file_hash(base / 'public-sources/source-catalog.before.json') == corrections['before_sha256'] and file_hash(root / review['current_catalog']['path']) == corrections['after_sha256']
    changes = {(r['source_id'], r['field']): (r['before'], r['after']) for r in corrections['changes']}
    actual = {(x['source_id'], key): (x[key], y[key]) for x, y in zip(before['sources'], catalog['sources']) for key in x if key != 'reviewed_on' and x[key] != y[key]}
    checks['exact_base_field_corrections_and_unchanged_reference_only_status'] = changes == actual and [s['source_id'] for s in before['sources']] == [s['source_id'] for s in catalog['sources']] and all(x['implementation'] == y['implementation'] for x,y in zip(before['sources'],catalog['sources']))
    packet = base / 'prepared'
    result = assess(root, load_json(packet / 'snapshot.json'), load_json(packet / 'scope-template.json'), load_json(packet / 'records-template.json'), root, '2026-11-06')
    checks['saved_assessment_matches_fresh_current_package_readback'] = result == load_json(packet / 'assessment.json')
    checks['actual_missing_scope_92_cells_and_four_steps_preserved'] = result['status'] == 'PARTIAL' and result['acceptance_steps_remaining'] == 4 and result['counts']['packages'] == 46 and result['counts']['gate_statuses'] == {'not-supplied': 92} and len(result['missing_scope_fields']) == 8 and result['professional_acceptance_established'] is False
    checks['no_publisher_pdf_bundled'] = not list((base / 'public-sources').rglob('*.pdf'))
    return {'schema_version': 'compliance-a1-packet-readback/1.0', 'as_of': '2026-11-06', 'passed': all(checks.values()), 'checks': checks, 'counts': {'historical_phase_files': len(history), 'unchanged_native_scripts': len(scripts), 'copied_workbook_artifacts': len(manifest['artifacts'])}, 'institutional_acceptance': 'not-established', 'source_authenticated': False, 'authority_granted': False, 'scope': 'Artifact consistency/readback and preservation only, not truth, legal review, licensing, label authentication or acceptance.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.root)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    raise SystemExit(int(not result['passed']))
