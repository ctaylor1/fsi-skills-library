from pathlib import Path
import json,sys,hashlib,re
ROOT=Path('/Users/taylor/DevRepo/Skills/fsi-skills-library');sys.path.insert(0,str(ROOT/'tools'))
from acceptance_core import load_json,file_hash,safe_file,stable_hash,assess_records
from compliance_specialist_acceptance import validate_snapshot,RECORDS,SCOPE_FIELDS,GATES
from compliance_specialist_cases import validate_execution,NAMES,CLASSES
from compliance_behavioral_review import assess as assess_behavior
BASE=ROOT/'docs/compliance-financial-crime/acceptance/a2-2026-11-06/prepared'
checks={};evidence={}
snapshot=load_json(BASE/'snapshot.json');cases=load_json(BASE/'cases/cases-result.json');assessment=load_json(BASE/'assessment.json');scope=load_json(BASE/'scope-template.json');records=load_json(BASE/'review-records-template.json');behavior=load_json(BASE/'behavioral-records-template.json')
validate_snapshot(ROOT,snapshot,'2026-11-06');checks['fresh_six_package_and_current_control_snapshot']=True
validate_execution(ROOT,snapshot,cases,BASE/'cases','2026-11-06');checks['exact_case_recipe_artifacts_and_isolated_native_reexecution']=True
checks['eighteen_cases_six_by_three_coverage']=len(cases['cases'])==18 and {(c['package'],c['case_class']) for c in cases['cases']}=={(n,c) for n in NAMES for c in CLASSES}
checks['all_eighteen_native_cases_pass_54_commands']=cases['passed'] is True and all(c['passed'] is True for c in cases['cases']) and sum(len(c['commands']) for c in cases['cases'])==54
checks['synthetic_public_fixtures_never_independent_heldout']=all(c['provenance_kind']=='synthetic-public-fixture-mutation' and c['independent_held_out'] is False for c in cases['cases'])
checks['eighteen_heldout_institutional_cells_explicitly_missing']=len(cases['independent_held_out_requirements'])==18 and all(c['status']=='not-supplied' and c['executed'] is False and c['independence_authenticated'] is False for c in cases['independent_held_out_requirements'])
checks['eight_scope_fields_null']=set(scope)==set(SCOPE_FIELDS) and all(v is None for v in scope.values())
checks['no_qualified_or_behavioral_records_invented']=records=={'schema_version':RECORDS,'records':[]} and behavior=={'schema_version':'compliance-behavioral-reviews/1.0','responses':[],'reviews':[]}
specialist=assess_records(snapshot,records,ROOT,scope,'2026-11-06',scope_fields=SCOPE_FIELDS,record_schema=RECORDS);specialist['gates']=[x for x in specialist['gates'] if x['gate'] in GATES]
checks['specialist_assessment_reproduces_all_18_missing_cells']=specialist==assessment['specialist_review'] and len(specialist['gates'])==18 and all(g['status']=='not-supplied' for g in specialist['gates'])
behavioral=assess_behavior(snapshot,cases,scope,behavior,ROOT,'2026-11-06')
checks['behavioral_saved_assessment_reproduces']=behavioral==assessment['behavioral_review']
checks['eighteen_actual_narratives_unrun_126_null_rubric_scores']=len(behavioral['cases'])==18 and all(c['status']=='not-run' for c in behavioral['cases']) and len(behavioral['rubric_cells'])==126 and all(c['status']=='not-run' and c['score'] is None and c['supplied_scores']==[] for c in behavioral['rubric_cells']) and behavioral['counts']['response_records']==behavioral['counts']['review_records']==behavioral['counts']['scored_rubric_cells']==0
checks['main_assessment_seal_and_exact_source_links']=assessment['assessment_sha256']==stable_hash({k:v for k,v in assessment.items() if k!='assessment_sha256'}) and assessment['snapshot_sha256']==snapshot['snapshot_sha256'] and assessment['native_case_execution']==cases and assessment['case_execution_sha256']==stable_hash(cases)
checks['acceptance_partially_prepared_all_auth_and_action_flags_false']=assessment['status']=='PARTIAL' and assessment['institutional_status']=='pending-institutional-acceptance' and assessment['preparation_status']=='evidence-prepared' and all(assessment[k] is False for k in ['reviewer_identity_authenticated','reviewer_qualifications_authenticated','reviewer_independence_authenticated','independent_held_out_acceptance_established','behavioral_acceptance_established','professional_acceptance_established','source_authenticated','authority_granted','deployment_authorized','action_taken'])
checks['four_acceptance_steps_remain']=assessment['acceptance_steps_remaining']==behavioral['acceptance_steps_remaining']==cases['acceptance_steps_remaining']==4
cards=(BASE/'review-cards.md').read_text();headers=re.findall(r'^## ([A-Za-z0-9_-]+)$',cards,re.M)
checks['eighteen_cards_and_bound_case_artifact_links']=headers==[c['case_id'] for c in cases['cases']] and all(str(BASE/'cases'/c['case_input_path']) and c['case_input_sha256'] in cards and c['native_output_sha256'] in cards for c in cases['cases']) and all((BASE/ref).is_file() for ref in re.findall(r'\]\((cases/[^)]+)\)',cards))
checks['review_cards_and_main_report_disclose_unrun_partial']=all(s in cards for s in ['known synthetic rehearsals','No response, qualified rating or independent held-out result']) and 'PARTIAL' in (BASE/'assessment.md').read_text() and 'Native JSON validation does not assess actual agent prose' in (BASE/'assessment.md').read_text()
baseline=load_json('/tmp/cfc-a2-baseline.json')['files']
history=[p for p in baseline if re.match(r'docs/compliance-financial-crime/phase[1-4]-validation/',p)]
a1=[p for p in baseline if p.startswith('docs/compliance-financial-crime/acceptance/a1-2026-11-06/')]
native=[p for p in baseline if (p.startswith('shared/compliance-financial-crime/') or any(p.startswith(package['path']+'/') for package in snapshot['packages']))]
checks['all_prior_phase_history_unchanged']=bool(history) and all(file_hash(safe_file(ROOT,p))==baseline[p] for p in history)
checks['all_a1_packet_bytes_unchanged']=bool(a1) and all(file_hash(safe_file(ROOT,p))==baseline[p] for p in a1)
checks['all_six_specialist_and_shared_native_package_bytes_unchanged']=bool(native) and all(file_hash(safe_file(ROOT,p))==baseline[p] for p in native)
for p in sorted(BASE.rglob('*')):
 if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc':evidence[str(p.relative_to(ROOT))]=file_hash(p)
result={'schema_version':'compliance-a2-independent-readback/1.0','as_of':'2026-11-06','passed':all(checks.values()),'checks':checks,'counts':{'checks':len(checks),'historical_phase_files_unchanged':len(history),'a1_packet_files_unchanged':len(a1),'specialist_and_shared_native_package_files_unchanged':len(native),'prepared_artifacts_readback':len(evidence),'native_cases_passed':18,'native_commands':54,'specialist_review_cells_not_supplied':18,'independent_heldout_cells_not_supplied':18,'behavioral_rubric_cells_unrun':126},'prepared_artifact_sha256':evidence,'source_authenticated':False,'reviewer_identity_authenticated':False,'professional_acceptance_established':False,'authority_granted':False,'remaining_acceptance_steps':4,'limitations':['Independent engineering artifact/readback checks only; not qualified professional or institutional acceptance.','Native reproducibility does not establish actual narrative execution or review; all126 rubric cells remain unrun/null.','No authenticity, licensing, label truth, scope/method adoption, reviewer qualifications/mandate/independence or release authority established.']}
Path('/tmp/cfc-a2-independent-readback.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'passed':result['passed'],'counts':result['counts'],'failed':[k for k,v in checks.items() if not v]},indent=2))
raise SystemExit(int(not result['passed']))
