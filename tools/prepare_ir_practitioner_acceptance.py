#!/usr/bin/env python3
"""Prepare version-bound practitioner review materials; record no acceptance."""
import argparse
from datetime import date
import hashlib
import html
import json
from pathlib import Path, PurePosixPath
import re
import sys

from ir_readiness_lib import (RECORD_SCHEMA, SCOPE_FIELDS, assess_portable, load_json,
                              portfolio_snapshot, stable_hash)

ROOT = Path(__file__).resolve().parents[1]
GUIDE = 'docs/investment-research/practitioner-acceptance'
CONTROL_FILES = (
    'tools/prepare_ir_practitioner_acceptance.py',
    GUIDE + '/review-plan.json', GUIDE + '/rubric.json', GUIDE + '/protocol.md',
    GUIDE + '/submission-guide.md',
)


def encoded(value):
    return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n'


def text(value):
    return html.escape(str(value)).replace('|', '\\|').replace('\n', ' ')


def text_list(value):
    return isinstance(value, list) and bool(value) and all(isinstance(x, str) and x.strip() for x in value)


def validate_plan(snapshot, plan):
    if (not isinstance(plan, dict) or plan.get('schema_version') != 'ir-practitioner-plan/1.0'
            or plan.get('status') != 'proposed-not-approved'):
        raise ValueError('practitioner plan must be proposed and use its declared schema')
    owned = set(snapshot['acceptance_packages'])
    groups = plan.get('groups')
    if not isinstance(groups, list) or not groups:
        raise ValueError('plan requires reviewer groups')
    names, ids = [], []
    for group in groups:
        if (not isinstance(group, dict) or not isinstance(group.get('id'), str)
                or not re.fullmatch(r'[a-z][a-z0-9-]*', group['id'])
                or any(not text_list(group.get(k)) for k in
                       ('packages', 'reviewer_roles', 'source_requirements', 'independent_checks', 'adverse_checks'))):
            raise ValueError('review group requires a safe ID, packages, roles and review requirements')
        names.extend(group['packages']); ids.append(group['id'])
    if len(ids) != len(set(ids)) or len(names) != len(set(names)) or set(names) != owned:
        raise ValueError('review groups must assign every IR package exactly once; shared owners remain separate')
    families = {row['id']: row for row in snapshot['request_families']}
    pilot = plan.get('pilot_family_ids')
    if (not text_list(pilot) or len(set(pilot)) != len(pilot) or not set(pilot) <= set(families)
            or any(families[x]['primary_skill'] not in owned for x in pilot)):
        raise ValueError('pilot requires unique registered families with IR primary ownership')
    if not isinstance(plan.get('pilot_rationale'), str) or not plan['pilot_rationale'].strip() or not text_list(plan.get('scope_exclusions')):
        raise ValueError('pilot rationale and scope exclusions are required')
    family_overrides = plan.get('family_overrides', {})
    if not isinstance(family_overrides, dict) or not set(family_overrides) <= set(families):
        raise ValueError('family detail must identify registered families')
    for detail in family_overrides.values():
        if (not isinstance(detail, dict)
                or set(detail) != {'reviewer_roles', 'source_requirements', 'independent_checks', 'adverse_checks'}
                or any(not text_list(value) for value in detail.values())):
            raise ValueError('family detail requires roles, sources, independent checks and adverse checks')
    declared = {(p['name'], x['eval']['id']) for p in snapshot['packages']
                if p['name'] in owned for x in p['unexecuted_evaluations']}
    overrides = plan.get('declaration_overrides')
    if not isinstance(overrides, list):
        raise ValueError('declaration overrides must be an explicit list')
    seen = set()
    for row in overrides:
        if not isinstance(row, dict) or any(not isinstance(row.get(k), str) or not row[k].strip()
                                           for k in ('package', 'eval_id', 'reason', 'current_expectation')):
            raise ValueError('declaration override needs package, case, reason and current expectation')
        key = (row['package'], row['eval_id'])
        if key not in declared or key in seen:
            raise ValueError('declaration override must identify one existing owned case')
        seen.add(key)


def control_hashes(root):
    result = {}
    for relative in CONTROL_FILES:
        path = root / relative
        if path.is_symlink() or not path.is_file():
            raise ValueError('preparation control must be a retained regular file: ' + relative)
        result[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def validate_rubric(rubric):
    if (not isinstance(rubric, dict) or rubric.get('schema_version') != 'ir-practitioner-rubric/1.0'
            or rubric.get('status') != 'proposed-not-approved'
            or any(rubric.get(k) is not False for k in ('professional_acceptance_established',
                       'deployment_authorized', 'specific_action_authorized', 'action_taken'))
            or rubric.get('institution_acceptance') != 'not-established'):
        raise ValueError('rubric must remain proposed and grant no acceptance or authority')
    dimensions, blocks = rubric.get('dimensions'), rubric.get('critical_blocks')
    expected = {'scope-routing', 'source-fidelity', 'numerical-reconciliation', 'economic-judgment',
                'handoff-integrity', 'controls-uncertainty', 'usability-accessibility', 'workflow-performance'}
    if (not isinstance(dimensions, list) or len(dimensions) != 8
            or any(not isinstance(d, dict) or not isinstance(d.get('id'), str) for d in dimensions)
            or {d['id'] for d in dimensions} != expected
            or not isinstance(blocks, list) or not blocks
            or any(not isinstance(b, dict) or not isinstance(b.get('id'), str) for b in blocks)):
        raise ValueError('rubric requires the eight review dimensions and explicit critical blocks')
    block_ids = {b['id'] for b in blocks}
    if (len(block_ids) != len(blocks)
            or any(not text_list(d.get('evidence_required')) or not text_list(d.get('critical_block_codes'))
                   or not set(d['critical_block_codes']) <= block_ids for d in dimensions)
            or not isinstance(rubric.get('scoring'), dict) or set(rubric['scoring']) != {'0', '1', '2', 'null'}
            or not isinstance(rubric.get('decision_rules'), dict)
            or rubric['decision_rules'].get('adoption_required_before_execution') is not True
            or rubric.get('external_gate_types') != ['practitioner-acceptance', 'institutional-acceptance',
                                                    'deployment-readiness', 'specific-action-authority']):
        raise ValueError('rubric has incomplete evidence, critical-block, scoring or external-gate controls')


def render_cards(title, cards):
    lines = ['# ' + title, '', 'Proposed review designs only. No held-out source packets, answers, runs or decisions have been supplied.', '']
    for row in cards:
        lines += ['## ' + text(row['case_id']), '', text(row['request']), '',
                  '**Scope:** ' + text(row['supported_slice']), '',
                  '**IR packages:** ' + text(', '.join(row['ir_packages']) or 'None; adjacent owner'),
                  '**Other owners:** ' + text(', '.join(row['other_owner_packages']) or 'None'),
                  '**Reviewer roles:** ' + text('; '.join(row['reviewer_roles'])), '',
                  '### Original sources to obtain', '']
        lines += ['- ' + text(x) for x in row['source_requirements']]
        lines += ['', '### Independent review work', ''] + ['- ' + text(x) for x in row['independent_checks']]
        lines += ['', '### Adverse variants', ''] + ['- ' + text(x) for x in row['adverse_checks']]
        lines += ['', 'Before execution: select a permitted fresh source case; complete exact scope; freeze independent expectations, numerical tolerances and the review rubric. Run both normal and adverse variants. Use the case-review and observation worksheets; retain partial/blocked outcomes. Do not copy repository fixture answers.', '']
    return '\n'.join(lines)


def build_pack(root, as_of, portable):
    root = Path(root)
    if not isinstance(as_of, str) or date.fromisoformat(as_of).isoformat() != as_of:
        raise ValueError('as-of must be a real YYYY-MM-DD date')
    before = control_hashes(root)
    snapshot = portfolio_snapshot(root)
    software = assess_portable(snapshot, portable)
    if software['status'] != 'matching-supplied-software-report':
        raise ValueError('prepare a matching current portable software report first')
    plan = load_json(root / GUIDE / 'review-plan.json')
    rubric = load_json(root / GUIDE / 'rubric.json')
    validate_plan(snapshot, plan)
    validate_rubric(rubric)
    dimensions = rubric['dimensions']
    groups = {name: group for group in plan['groups'] for name in group['packages']}
    packages = {p['name']: p for p in snapshot['packages']}
    owned = set(snapshot['acceptance_packages'])
    families = snapshot['request_families']
    scope = {key: None for key in SCOPE_FIELDS}
    package_cards, family_cards, declarations = [], [], []
    for name in sorted(owned):
        p, group = packages[name], groups[name]
        family_ids = [f['id'] for f in families if name in [f['primary_skill'], *f['supporting_skills']]]
        package_cards.append({
            'case_id': 'P-' + name, 'package': name, 'content_sha256': p['content_sha256'],
            'version': p['version'], 'path': p['path'], 'group_id': group['id'],
            'request': 'Review the supported native method and output of ' + name + '.',
            'supported_slice': p['catalog_row']['description'],
            'family_ids': family_ids, 'ir_packages': [name], 'other_owner_packages': [],
            'reviewer_roles': group['reviewer_roles'], 'source_requirements': group['source_requirements'],
            'independent_checks': group['independent_checks'], 'adverse_checks': group['adverse_checks'],
            'scope': dict(scope), 'review_status': 'not-started', 'decision': None,
            'evidence': [], 'actual_source_case': None,
            'observation_contract': 'registered-family-required' if family_ids else 'supplemental-evidence-attachment-only',
        })
    for family in families:
        all_names = list(dict.fromkeys([family['primary_skill'], *family['supporting_skills']]))
        ir_names = [name for name in all_names if name in owned]
        applicable = list({groups[name]['id']: groups[name] for name in ir_names}.values())
        def merged(key):
            detail = plan.get('family_overrides', {}).get(family['id'], {})
            return list(dict.fromkeys([*detail.get(key, []), *(x for group in applicable for x in group[key])]))
        family_cards.append({
            'case_id': 'F-' + family['id'], 'task_family': family['id'],
            'request': family['request'], 'supported_slice': family['supported_slice'],
            'primary_skill': family['primary_skill'], 'ir_packages': ir_names,
            'other_owner_packages': [name for name in all_names if name not in owned],
            'reviewer_roles': merged('reviewer_roles') + ([] if family['primary_skill'] in owned else ['Adjacent workflow owner']),
            'source_requirements': merged('source_requirements'), 'independent_checks': merged('independent_checks'),
            'adverse_checks': [family['adverse_condition'], *merged('adverse_checks')],
            'proposed_pilot': family['id'] in plan['pilot_family_ids'],
            'review_status': 'not-started', 'actual_source_case': None, 'decision': None,
            'variants': ['normal', 'adverse'], 'conditions': ['baseline', 'with-skills'],
            'authority': 'draft-only; no acceptance or action permission',
        })
    overrides = {(r['package'], r['eval_id']): r for r in plan['declaration_overrides']}
    for p in snapshot['packages']:
        for item in p['unexecuted_evaluations']:
            override = overrides.get((p['name'], item['eval']['id']))
            declarations.append({'package': p['name'], 'acceptance_owner': p['acceptance_owner'],
                                 'content_sha256': p['content_sha256'], 'original_declaration': item,
                                 'execution_status': 'not-run', 'review_disposition': 'owner-triage-required',
                                 'current_expectation_override': override,
                                 'retirement_or_replacement_approved': False})
    case_plan = {'schema_version': 'ir-practitioner-case-plan/1.0', 'status': 'proposed-not-approved',
                 'package_cards': package_cards, 'family_cards': family_cards,
                 'pilot_family_ids': plan['pilot_family_ids'], 'pilot_rationale': plan['pilot_rationale'],
                 'scope_exclusions': plan['scope_exclusions'], 'execution_status': 'not-started'}
    case_form = {'schema_version': 'ir-practitioner-case-review-draft/1.0', 'case_id': None,
                 'package': None, 'content_sha256': None, 'scope': scope,
                 'reviewer': {'name': None, 'role': None, 'authority_basis': None, 'conflicts': None},
                 'independent_reviewer': None, 'source_evidence': [], 'expectation_evidence': [],
                 'expectations_frozen_before_outputs': None, 'numerical_tolerances': None,
                 'performance_limits': None, 'completed_on': None,
                 'scores': [{'dimension': d['id'], 'score': None, 'applicability': None,
                             'rationale': None, 'evidence': []} for d in dimensions],
                 'findings': [], 'decision': None, 'decision_rationale': None,
                 'actual_review_completed': False, 'professional_acceptance_established': False}
    observation = {'schema_version': 'ir-practitioner-observation-draft/1.0', 'case_id': None,
                   'run_id': None, 'package': None, 'content_sha256': None, 'scope': scope,
                   'task_family': None, 'task_id': None, 'condition': None, 'variant': None,
                   'observed_on': None, 'evidence_kind': None, 'output_status': None,
                   'run_context': {'operator': None, 'model_backend_version': None, 'tool_versions': None,
                                   'input_hashes': [], 'time_budget': None, 'tool_budget': None,
                                   'condition_order': None, 'source_access': None},
                   'measurements': {k: None for k in ('elapsed_seconds', 'human_review_minutes', 'rework_minutes',
                                                     'exception_count', 'cost_amount', 'cost_currency')},
                   'measurement_method': None, 'evidence': []}
    artifacts = {
        'snapshot.json': encoded(snapshot), 'case-plan.json': encoded(case_plan),
        'declared-case-register.json': encoded({'schema_version': 'ir-practitioner-declarations/1.0', 'cases': declarations}),
        'portable.json': encoded(portable), 'review-plan.json': encoded(plan), 'rubric.json': encoded(rubric),
        'protocol.md': (root / GUIDE / 'protocol.md').read_text(encoding='utf-8'),
        'submission-guide.md': (root / GUIDE / 'submission-guide.md').read_text(encoding='utf-8'),
        'package-review-cards.md': render_cards('Package practitioner review cards', package_cards),
        'workflow-review-cards.md': render_cards('Workflow practitioner review cards', family_cards),
        'forms/scope.json': encoded(scope), 'forms/case-review.json': encoded(case_form),
        'forms/run-observation.json': encoded(observation),
        'forms/review-records.json': encoded({'schema_version': RECORD_SCHEMA, 'records': []}),
        'forms/observations.json': encoded({'schema_version': 'ir-workflow-observations/1.0',
                                           'snapshot_sha256': snapshot['snapshot_sha256'], 'observations': []}),
        'forms/pilot-selection.json': encoded({'status': 'proposal-awaiting-owner-selection',
              'proposed_family_ids': plan['pilot_family_ids'], 'selected_family_ids': [], 'selected_packages': [],
              'institution': None, 'accountable_owner': None, 'reviewers': [], 'source_case_custodian': None,
              'review_schedule': None, 'approved_case_protocol_evidence': [], 'selection_confirmed': False}),
        'forms/source-register.json': encoded({'schema_version': 'ir-practitioner-source-register-draft/1.0',
              'sources': [], 'entry_template': {'source_id': None, 'path': None, 'sha256': None, 'locator': None,
              'issuer_or_subject': None, 'document_version': None, 'knowledge_date': None, 'economic_period': None,
              'original_or_transformation': None, 'extraction_mapping': None, 'rights_owner': None,
              'permitted_purpose': None, 'permitted_audience': None, 'authentication_evidence': [],
              'used_in_training_or_existing_fixtures': None, 'holdout_custodian': None}}),
        'forms/issue-log.json': encoded({'schema_version': 'ir-practitioner-issue-log-draft/1.0', 'issues': [],
              'entry_template': {'issue_id': None, 'case_id': None, 'package': None, 'severity': None,
              'observed': None, 'expected': None, 'evidence': [], 'assigned_owner': None,
              'status': None, 'retest_case_id': None, 'disposition_reviewer': None}}),
    }
    # Preserve working links when the handbook is copied into a detached packet.
    for name in ('protocol.md', 'submission-guide.md'):
        def local_link(match):
            label, target = match.groups()
            if target.startswith(('http:', 'https:', '#', '/')) or not target.startswith('../'):
                return match.group(0)
            resolved = (root / GUIDE / target).resolve()
            return '[' + label + '](' + str(resolved) + ')'
        artifacts[name] = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', local_link, artifacts[name])
    lines = ['# Practitioner acceptance review packet', '',
             '**Preparation complete; practitioner acceptance remains open.**', '',
             f'Prepared {as_of}. Covers {len(package_cards)} IR package review cards, {len(family_cards)} historical workflow families and {len(declarations)} unexecuted declarations.', '',
             '## Your next involvement', '',
             '1. Choose the pilot and exact institutional purpose/audience, subjects and methods in [pilot selection](forms/pilot-selection.json). The six proposed families are a diagnostic first cohort, not full-library acceptance.',
             '2. Nominate a qualified lead and independent reviewers for the selected research/accounting/valuation/credit methods, plus a custodian for fresh permitted source cases. Actual identities and authority remain unfilled.',
             '3. Supply approved held-out source packets and agree case-specific financial tolerances, review/performance limits and a review session. Complete the source register and freeze expectations before outputs are seen.', '',
             '## Proposed pilot', '', '| Family | Request |', '|---|---|']
    lines += [f"| {f['task_family']} | {text(f['request'])} |" for f in family_cards if f['proposed_pilot']]
    lines += ['', '## Conduct and retain the review', '',
              'Follow [the protocol](protocol.md) and [proposed rubric](rubric.json). Use the [workflow cards](workflow-review-cards.md), [package cards](package-review-cards.md), [case worksheet](forms/case-review.json), [run worksheet](forms/run-observation.json) and [issue log](forms/issue-log.json). Copy blank worksheets per actual case/run; blanks are not submitted reviews.', '',
              'The [declaration register](declared-case-register.json) retains original wording and four separately documented current routing expectations. Every declaration remains not run and needs owner triage. New package cards ensure methods with no declaration still receive review coverage.', '',
              'No real held-out source cases, independent answers, practitioner scores, identities or decisions are fabricated. Synthetic rehearsals must stay labeled synthetic. Supplemental package cards without a registered R-family retain their measurements as receipt attachments; do not invent R-family mappings.', '',
              'Export only completed, truthfully labeled records using the existing IR review-record and observation contracts. The copied empty packets are valid containers, not approval. Retain raw sources, inputs, outputs, independent work, reviewer findings and adjudication evidence together. See [submission instructions](submission-guide.md) for commands. Repository reference links in the copied handbook point to this source checkout; keep that checkout accessible for linked contracts and tools.', '',
              '**Four external gates remain:** practitioner acceptance, institutional acceptance, deployment readiness and specific-action authority. Completing this preparation does not close the first gate. Once actual practitioner acceptance is established for a defined scope, three gate types remain for that scope. Original package-delivery phases remaining: zero.', '']
    artifacts['START-HERE.md'] = '\n'.join(lines)
    counts = {'ir_packages': len(package_cards), 'shared_portability_dependencies': len(snapshot['shared_packages']) if isinstance(snapshot['shared_packages'], list) else snapshot['shared_packages'],
              'historical_families': len(family_cards), 'proposed_pilot_families': len(plan['pilot_family_ids']),
              'declared_not_run': len(declarations),
              'ir_declared_not_run': sum(r['acceptance_owner'] == 'Investment Research' for r in declarations),
              'shared_declared_not_run': sum(r['acceptance_owner'] != 'Investment Research' for r in declarations),
              'stale_declarations_with_current_expectations': len(overrides),
              'package_cards_without_historical_family': sum(not r['family_ids'] for r in package_cards)}
    preparation = {'schema_version': 'ir-practitioner-preparation/1.0', 'as_of': as_of,
                   'preparation_status': 'prepared-for-owner-selection', 'counts': counts,
                   'snapshot_sha256': snapshot['snapshot_sha256'], 'software_evidence': software,
                   'preparation_control_sha256': before,
                   'artifact_sha256': {p: hashlib.sha256(v.encode('utf-8')).hexdigest() for p, v in artifacts.items()},
                   'actual_practitioner_runs': 0, 'actual_practitioner_decisions': 0,
                   'practitioner_acceptance': 'not-established', 'institution_acceptance': 'not-established',
                   'deployment_authorized': False, 'specific_action_authorized': False,
                   'original_delivery_phases_remaining': 0, 'external_gate_types_remaining': 4}
    preparation['preparation_sha256'] = stable_hash(preparation)
    artifacts['preparation.json'] = encoded(preparation)
    if control_hashes(root) != before or portfolio_snapshot(root) != snapshot:
        raise ValueError('source snapshot or practitioner controls changed during preparation')
    return artifacts


def save_pack(directory, artifacts):
    for name, value in artifacts.items():
        path = PurePosixPath(name)
        if (not isinstance(value, str) or path.is_absolute() or '..' in path.parts
                or str(path) != name or not path.parts or '\\' in name):
            raise ValueError('artifact paths must be canonical relative file paths')
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    for name, value in artifacts.items():
        destination = directory / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('x', encoding='utf-8') as stream:
            stream.write(value)
        if destination.read_text(encoding='utf-8') != value:
            raise ValueError('practitioner packet readback mismatch')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--as-of', required=True)
    parser.add_argument('--portable-report', type=Path, required=True)
    parser.add_argument('--output-directory', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.output_directory.exists() or args.output_directory.is_symlink():
            raise ValueError('output directory already exists; choose a new destination')
        artifacts = build_pack(args.root, args.as_of, load_json(args.portable_report))
        save_pack(args.output_directory, artifacts)
        print('Prepared practitioner review packet. No actual reviews or acceptance recorded; four external gates remain.')
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
