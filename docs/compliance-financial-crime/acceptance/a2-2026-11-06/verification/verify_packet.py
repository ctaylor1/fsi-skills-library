"""Verify installed A2 bytes, missingness and preservation; never authenticate acceptance."""
import json
import re
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tools'))
from acceptance_core import file_hash, load_json, safe_file
from compliance_specialist_acceptance import assess, portfolio, validate_snapshot
from compliance_source_acceptance import validate_snapshot as validate_a1_snapshot
BASE = ROOT / 'docs/compliance-financial-crime/acceptance/a2-2026-11-06'
prepared = BASE / 'prepared'
original = load_json(BASE / 'initial-source-state.json')['files']
checks = {}
history = [p for p in original if re.match(r'docs/compliance-financial-crime/phase[1-4]-validation/', p) or p.startswith('docs/compliance-financial-crime/acceptance/a1-2026-11-06/')]
checks['phase1_to4_and_A1_history_bytes_preserved'] = bool(history) and all(file_hash(safe_file(ROOT,p)) == original[p] for p in history)
packages = portfolio(ROOT)
prefixes = tuple(p['path'] + '/' for p in packages)
native = [p for p in original if p.startswith(prefixes)]
current = {str(p.relative_to(ROOT)) for owner in packages for p in (ROOT / owner['path']).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc' and p.name != '.DS_Store'}
checks['all_six_installed_specialist_files_and_scope_unchanged'] = set(native) == current and all(file_hash(safe_file(ROOT,p)) == original[p] for p in native)
shared = [p for p in original if p.startswith('shared/compliance-financial-crime/') or p.startswith('catalog/compliance-')]
checks['shared_native_rules_catalog_scope_and_resource_pins_unchanged'] = bool(shared) and all(file_hash(safe_file(ROOT,p)) == original[p] for p in shared)
a1 = ROOT / 'docs/compliance-financial-crime/acceptance/a1-2026-11-06/prepared/snapshot.json'
validate_a1_snapshot(ROOT, load_json(a1), '2026-11-06')
checks['A1_all46_package_control_snapshot_still_matches'] = True
snapshot = load_json(prepared / 'snapshot.json')
validate_snapshot(ROOT,snapshot,'2026-11-06')
checks['A2_current_exact_six_package_and_control_snapshot_matches'] = len(snapshot['packages']) == 6
cases = load_json(prepared / 'cases/cases-result.json')
checks['18_synthetic_cases_54_recorded_commands_and_zero_failures'] = len(cases['cases']) == 18 and all(r['passed'] for r in cases['cases']) and cases['counts']['native_commands'] == 54 and cases['counts']['passed_cases'] == 18
checks['18_independent_heldout_requirements_stay_missing'] = len(cases['independent_held_out_requirements']) == 18 and all(r['status'] == 'not-supplied' and r['executed'] is False and r['independence_authenticated'] is False for r in cases['independent_held_out_requirements'])
checks['case_artifact_hashes_match_installed_bytes'] = all(file_hash(safe_file(prepared / 'cases',p)) == sha for p,sha in cases['files'].items())
scope = load_json(prepared / 'scope-template.json')
records = load_json(prepared / 'review-records-template.json')
behavioral = load_json(prepared / 'behavioral-records-template.json')
checks['no_invented_scope_reviewers_responses_or_ratings'] = len(scope) == 8 and all(v is None for v in scope.values()) and records['records'] == [] and behavioral['responses'] == [] and behavioral['reviews'] == []
result = assess(ROOT,snapshot,cases,prepared/'cases',scope,records,behavioral,ROOT,'2026-11-06')
checks['actual_saved_assessment_equals_fresh_replay'] = load_json(prepared / 'assessment.json') == result
checks['18_specialist_gate_cells_remain_missing'] = result['counts']['specialist_gate_statuses'] == {'not-supplied': 18}
checks['126_behavioral_cells_stay_unrun_and_unscored'] = result['counts']['behavioral']['behavioral_statuses'] == {'not-run': 126} and result['counts']['behavioral']['scored_rubric_cells'] == 0 and all(r['score'] is None for r in result['behavioral_review']['rubric_cells'])
checks['all_acceptance_authority_flags_false_and_four_steps_open'] = result['status'] == 'PARTIAL' and result['acceptance_steps_remaining'] == 4 and all(result[k] is False for k in ('professional_acceptance_established','behavioral_acceptance_established','independent_held_out_acceptance_established','reviewer_identity_authenticated','reviewer_qualifications_authenticated','reviewer_independence_authenticated','source_authenticated','authority_granted','deployment_authorized','action_taken'))
text = (prepared / 'review-cards.md').read_text()
checks['all18_review_cards_bind_real_input_output_artifacts'] = all('## ' + case['case_id'] in text and ('cases/' + case['case_input_path']) in text and case['case_input_sha256'] in text and case['native_output_sha256'] in text for case in cases['cases'])
tracker = load_json(ROOT / 'docs/compliance-financial-crime/acceptance/closeout.json')
checks['A1_A2_evidence_prepared_with_A3_A4_still_pending'] = [s['status'] for s in tracker['steps']] == ['evidence-prepared-pending-institutional-acceptance'] * 2 + ['pending-external-evidence'] * 2
report = {'schema_version':'compliance-a2-packet-readback/1.0','as_of':'2026-11-06','passed':all(checks.values()),'checks':checks,'counts':{'preserved_historical_files':len(history),'unchanged_specialist_files':len(native),'unchanged_shared_catalog_files':len(shared),'bound_case_artifacts':len(cases['files'])},'professional_acceptance_established':False,'source_authenticated':False,'authority_granted':False,'scope':'Local artifact consistency, exact replay and preservation only; no semantic narrative grade, reviewer authentication or institutional acceptance.'}
(Path(__file__).parent / 'packet-readback.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
raise SystemExit(int(not report['passed']))
