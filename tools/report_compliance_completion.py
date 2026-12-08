#!/usr/bin/env python3
"""Report implementation versus externally owned acceptance work; no approval actions."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from cfc_verification_chain import current_verification

ROOT = Path(__file__).resolve().parents[1]


def required_verification_paths(root, phase4):
    """Bind delegated implementations and helpers, not merely CLI dispatch stubs."""
    required = set()
    packages = {**phase4['new_packages'], **phase4['expanded_packages']}
    packages['compliance-financial-crime-router'] = {
        'path': 'skills/compliance-financial-crime/compliance-financial-crime-router'}
    for owner, item in packages.items():
        folder = root / item['path']
        for file in folder.rglob('*'):
            if (file.is_file() or file.is_symlink()) and '__pycache__' not in file.parts and file.suffix != '.pyc' and file.name != '.DS_Store':
                required.add(str(file.relative_to(root)))
        mandatory = ['SKILL.md', 'scripts/calculate_or_transform.py', 'scripts/validate_input.py',
                     'scripts/validate_output.py', 'evals/evals.json', 'references/package-manifest.json']
        if owner != 'compliance-financial-crime-router':
            mandatory += ['scripts/test_phase4.py', 'scripts/foundation_contract.py',
                          'scripts/specialist_contract.py', 'scripts/native_integrity.py',
                          'scripts/phase4_market.py' if owner == 'market-surveillance-alert-investigator' else 'scripts/domain.py']
        required.update(item['path'] + '/' + name for name in mandatory)
    for folder in ('shared/compliance-financial-crime',):
        required.update(str(file.relative_to(root)) for file in (root / folder).rglob('*')
                        if (file.is_file() or file.is_symlink()) and '__pycache__' not in file.parts
                        and file.suffix != '.pyc' and file.name != '.DS_Store')
    required.update({'catalog/compliance-financial-crime-capabilities.json',
                     'catalog/compliance-financial-crime-phase4-capabilities.json',
                     'catalog/compliance-resource-lock.json', 'tools/report_compliance_completion.py'})
    for relative in ('tools/cfc_verification_chain.py', 'tools/test_cfc_verification_chain.py',
                     'tools/compliance_source_acceptance.py', 'tools/test_compliance_source_acceptance.py',
                     'tools/acceptance_core.py',
                     'docs/compliance-financial-crime/acceptance/source-method/requirements.json',
                     'docs/compliance-financial-crime/acceptance/source-method/scope-template.json',
                     'docs/compliance-financial-crime/acceptance/source-method/records-template.json',
                     'docs/compliance-financial-crime/acceptance/source-method/README.md',
                     'docs/compliance-financial-crime/acceptance/closeout.json',
                     'docs/compliance-financial-crime/REMAINING-WORK.md',
                     'docs/compliance-financial-crime/acceptance/implementation-verification-ledger.json'):
        if (root / relative).exists():
            required.add(relative)
    if ((root / 'tools/compliance_specialist_acceptance.py').exists()
            or (root / 'docs/compliance-financial-crime/acceptance/specialist-behavioral').exists()):
        # Once installed, all A2 adapters and their review contracts are mandatory.
        required.update('tools/' + name for name in (
            'compliance_specialist_acceptance.py', 'test_compliance_specialist_acceptance.py',
            'compliance_specialist_cases.py', 'test_compliance_specialist_cases.py',
            'compliance_behavioral_review.py', 'test_compliance_behavioral_review.py'))
        required.update('docs/compliance-financial-crime/acceptance/specialist-behavioral/' + name
                        for name in ('requirements.json', 'rubric.json', 'cases.json', 'README.md',
                                     'scope-template.json', 'review-records-template.json', 'behavioral-records-template.json'))
    if ((root / 'tools/compliance_deployment_acceptance.py').exists()
            or (root / 'docs/compliance-financial-crime/acceptance/deployment-operations').exists()):
        required.update('tools/' + name for name in (
            'compliance_deployment_acceptance.py', 'test_compliance_deployment_acceptance.py',
            'compliance_operations_rehearsal.py', 'test_compliance_operations_rehearsal.py'))
        required.update('docs/compliance-financial-crime/acceptance/deployment-operations/' + name
                        for name in ('requirements.json', 'README.md', 'RUNBOOK.md',
                                     'scope-template.json', 'records-template.json'))
    if ((root / 'tools/compliance_release_acceptance.py').exists()
            or (root / 'docs/compliance-financial-crime/acceptance/release-ownership').exists()):
        required.update('tools/' + name for name in (
            'compliance_release_acceptance.py', 'test_compliance_release_acceptance.py',
            'compliance_continuing_ownership.py', 'test_compliance_continuing_ownership.py'))
        required.update('docs/compliance-financial-crime/acceptance/release-ownership/' + name
                        for name in ('requirements.json', 'README.md', 'RUNBOOK.md',
                                     'scope-template.json', 'records-template.json'))
    return required


def report(root=ROOT):
    root = Path(root)
    tracker = json.loads((root / 'docs/compliance-financial-crime/acceptance/closeout.json').read_text())
    phase4 = json.loads((root / 'catalog/compliance-financial-crime-phase4-capabilities.json').read_text())
    if tracker.get('schema_version') != 'compliance-closeout/1.0' or tracker.get('authority_granted') is not False:
        raise ValueError('supported review-only closeout tracker required')
    steps = tracker.get('steps', [])
    if [s.get('id') for s in steps] != ['A1', 'A2', 'A3', 'A4']:
        raise ValueError('four distinct external acceptance steps required')
    allowed = {'pending-external-evidence', 'evidence-prepared-pending-institutional-acceptance'}
    if any(s.get('status') not in allowed for s in steps):
        raise ValueError('acceptance transitions are unsupported without a separately verified institutional process')
    evidence = root / phase4['verification_record']
    gaps = []
    if phase4.get('implementation_status') != 'implemented-bounded-verification-complete' or not evidence.is_file():
        gaps.append('Phase4 implementation or final verification record remains incomplete')
    else:
        verification = current_verification(root, phase4['verification_record'], tracker['as_of'])
        gaps.extend(verification['issues'])
        for relative in sorted(required_verification_paths(root, phase4)):
            if relative not in verification['source_files']:
                gaps.append('Final verification omits specialist runtime evidence: ' + relative)
    previous = {1: 'phase1-validation', 2: 'phase2-validation', 3: 'phase3-validation'}
    missing_previous = [phase for phase, folder in previous.items()
                        if not (root / 'docs/compliance-financial-crime' / folder / 'README.md').is_file()]
    phases_remaining = len(missing_previous) + int(bool(gaps))
    prepared = [s['id'] for s in steps if s['status'] == 'evidence-prepared-pending-institutional-acceptance']
    return {'as_of': tracker['as_of'], 'implementation_phases_total': 4,
            'implementation_phases_remaining': phases_remaining,
            'implementation_phases_completed': 4 - phases_remaining,
            'acceptance_steps_remaining': len(steps), 'acceptance_steps': steps,
            'acceptance_steps_implemented_not_accepted': prepared,
            'acceptance_workflows_prepared': len(prepared),
            'acceptance_workflows_remaining': len(steps) - len(prepared),
            'implementation_gaps': gaps, 'missing_prior_phase_records': missing_previous,
            'professional_acceptance': 'not-established', 'source_authentication': 'not-established',
            'authority_granted': False, 'release_performed': False,
            'scope': 'Bounded software roadmap status; external evidence and institutional acceptance are separate.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    result = report()
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Implementation phases remaining: {result['implementation_phases_remaining']} of 4")
        print(f"External acceptance steps remaining: {result['acceptance_steps_remaining']}")
        print(f"Acceptance workflows still to implement: {result['acceptance_workflows_remaining']}")
        for step in result['acceptance_steps']:
            print(step['id'] + ': ' + step['title'] + ' — ' + step['status'])
        for gap in result['implementation_gaps']:
            print('Unresolved: ' + gap)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
