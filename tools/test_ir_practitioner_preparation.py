"""Regression checks for review preparation without manufactured acceptance."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import ir_readiness_lib as ir
from ir_observations import assess_observations
import prepare_ir_practitioner_acceptance as prepare


ROOT = Path(__file__).resolve().parents[1]
PORTABLE = ROOT / 'docs/investment-research/phase5-validation/portable.json'
AS_OF = '2026-11-06'
STALE_PACKAGES = {
    'comps-analysis-builder', 'dcf-modeler', 'kpi-segment-bridge-builder',
    'three-statement-model-builder',
}


class PractitionerPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = ir.portfolio_snapshot(ROOT)
        cls.portable = ir.load_json(PORTABLE)
        cls.plan = ir.load_json(ROOT / prepare.GUIDE / 'review-plan.json')
        cls.rubric = ir.load_json(ROOT / prepare.GUIDE / 'rubric.json')
        cls.artifacts = prepare.build_pack(ROOT, AS_OF, cls.portable)

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='ir-practitioner-test-')
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)

    def document(self, name):
        return json.loads(self.artifacts[name])

    def rejected_plan(self, mutate):
        plan = copy.deepcopy(self.plan)
        mutate(plan)
        with self.assertRaises(ValueError):
            prepare.validate_plan(self.snapshot, plan)

    def build_with_json(self, name, value):
        original = prepare.load_json

        def replacement(path):
            return copy.deepcopy(value) if Path(path).name == name else original(path)

        with patch.object(prepare, 'load_json', side_effect=replacement):
            return prepare.build_pack(ROOT, AS_OF, self.portable)

    def test_live_software_baseline_matches_without_acceptance(self):
        result = ir.assess_portable(self.snapshot, self.portable)
        self.assertEqual(result['status'], 'matching-supplied-software-report')
        self.assertEqual(result['issues'], [])
        self.assertFalse(result['professional_acceptance_established'])
        self.assertEqual(self.document('snapshot.json'), self.snapshot)

    def test_all_42_owned_packages_are_assigned_once_and_content_bound(self):
        cards = self.document('case-plan.json')['package_cards']
        assignments = [name for group in self.plan['groups'] for name in group['packages']]
        owned = set(self.snapshot['acceptance_packages'])
        self.assertEqual(len(owned), 42)
        self.assertEqual(len(assignments), 42)
        self.assertEqual(set(assignments), owned)
        self.assertEqual(len(cards), 42)
        self.assertEqual({row['package'] for row in cards}, owned)
        packages = {p['name']: p for p in self.snapshot['packages']}
        for card in cards:
            with self.subTest(package=card['package']):
                self.assertEqual(card['content_sha256'], packages[card['package']]['content_sha256'])
                self.assertEqual(card['version'], packages[card['package']]['version'])
                self.assertEqual(card['ir_packages'], [card['package']])

    def test_27_family_cards_preserve_registered_identity_and_owner_boundaries(self):
        cards = self.document('case-plan.json')['family_cards']
        families = {row['id']: row for row in self.snapshot['request_families']}
        self.assertEqual(len(cards), 27)
        self.assertEqual({row['task_family'] for row in cards}, set(families))
        owned = set(self.snapshot['acceptance_packages'])
        for card in cards:
            original = families[card['task_family']]
            expected = set([original['primary_skill'], *original['supporting_skills']])
            with self.subTest(family=card['task_family']):
                self.assertEqual(card['request'], original['request'])
                self.assertEqual(card['supported_slice'], original['supported_slice'])
                self.assertEqual(card['primary_skill'], original['primary_skill'])
                self.assertEqual(set(card['ir_packages']), expected & owned)
                self.assertEqual(set(card['other_owner_packages']), expected - owned)
                self.assertIn(original['adverse_condition'], card['adverse_checks'])
        self.assertTrue(all(next(c for c in cards if c['task_family'] == name)['other_owner_packages']
                            for name in ('R26', 'R27')))

    def test_six_pilot_families_are_proposed_and_ir_owned(self):
        plan = self.document('case-plan.json')
        self.assertEqual(len(plan['pilot_family_ids']), 6)
        cards = [c for c in plan['family_cards'] if c['proposed_pilot']]
        self.assertEqual({c['task_family'] for c in cards}, set(plan['pilot_family_ids']))
        self.assertTrue(all(c['primary_skill'] in self.snapshot['acceptance_packages'] for c in cards))
        selection = self.document('forms/pilot-selection.json')
        self.assertEqual(selection['selected_family_ids'], [])
        self.assertEqual(selection['selected_packages'], [])
        self.assertEqual(selection['reviewers'], [])
        self.assertIsNone(selection['accountable_owner'])
        self.assertFalse(selection['selection_confirmed'])

    def test_family_specific_review_work_is_retained_with_group_requirements(self):
        cards = {row['task_family']: row for row in self.document('case-plan.json')['family_cards']}
        groups = {name: group for group in self.plan['groups'] for name in group['packages']}
        self.assertEqual(len(self.plan['family_overrides']), 6)
        for family_id, detail in self.plan['family_overrides'].items():
            card = cards[family_id]
            for key, values in detail.items():
                with self.subTest(family=family_id, field=key):
                    self.assertTrue(set(values) <= set(card[key]))
                    for name in card['ir_packages']:
                        self.assertTrue(set(groups[name][key]) <= set(card[key]))

    def test_supplemental_package_cards_do_not_invent_family_identifiers(self):
        cards = self.document('case-plan.json')['package_cards']
        registered = {row['id']: row for row in self.snapshot['request_families']}
        supplemental = [c for c in cards if not c['family_ids']]
        self.assertTrue(supplemental)
        self.assertTrue({'macroeconomic-researcher', 'cross-asset-theme-researcher',
                         'sovereign-credit-researcher', 'public-finance-credit-researcher',
                         'structured-credit-researcher'} <= {c['package'] for c in supplemental})
        for card in cards:
            expected = {key for key, family in registered.items()
                        if card['package'] in [family['primary_skill'], *family['supporting_skills']]}
            self.assertEqual(set(card['family_ids']), expected)
            if not expected:
                self.assertEqual(card['case_id'], 'P-' + card['package'])
                self.assertEqual(card['observation_contract'], 'supplemental-evidence-attachment-only')

    def test_all_206_declarations_remain_not_run_with_original_content(self):
        rows = self.document('declared-case-register.json')['cases']
        expected = [(p['name'], p['acceptance_owner'], item) for p in self.snapshot['packages']
                    for item in p['unexecuted_evaluations']]
        self.assertEqual(len(rows), 206)
        self.assertEqual(sum(r['acceptance_owner'] == 'Investment Research' for r in rows), 188)
        self.assertEqual(sum(r['acceptance_owner'] != 'Investment Research' for r in rows), 18)
        self.assertEqual([(r['package'], r['acceptance_owner'], r['original_declaration']) for r in rows], expected)
        for row in rows:
            self.assertEqual(row['execution_status'], 'not-run')
            self.assertEqual(row['review_disposition'], 'owner-triage-required')
            self.assertFalse(row['retirement_or_replacement_approved'])

    def test_four_stale_declarations_have_separate_unapproved_dispositions(self):
        rows = [r for r in self.document('declared-case-register.json')['cases']
                if r['current_expectation_override'] is not None]
        self.assertEqual(len(rows), 4)
        self.assertEqual({r['package'] for r in rows}, STALE_PACKAGES)
        for row in rows:
            original = row['original_declaration']['eval']
            self.assertEqual(original['id'], 'routing-review')
            override = row['current_expectation_override']
            self.assertEqual(override['package'], row['package'])
            self.assertEqual(override['eval_id'], original['id'])
            self.assertIn('research-financial-model-reviewer', override['current_expectation'])
            self.assertNotEqual(original, override)
            self.assertEqual(row['execution_status'], 'not-run')

    def test_blank_review_and_observation_forms_fabricate_no_people_or_measurements(self):
        review = self.document('forms/case-review.json')
        observation = self.document('forms/run-observation.json')
        self.assertTrue(all(v is None for v in review['reviewer'].values()))
        self.assertIsNone(review['independent_reviewer'])
        self.assertIsNone(review['decision'])
        self.assertIsNone(review['completed_on'])
        self.assertFalse(review['actual_review_completed'])
        self.assertFalse(review['professional_acceptance_established'])
        self.assertEqual(review['source_evidence'], [])
        self.assertEqual(review['expectation_evidence'], [])
        self.assertEqual(len(review['scores']), 8)
        for row in review['scores']:
            self.assertIsNone(row['score'])
            self.assertIsNone(row['rationale'])
            self.assertEqual(row['evidence'], [])
        self.assertTrue(all(v is None for v in observation['measurements'].values()))
        for key in ('case_id', 'run_id', 'observed_on', 'evidence_kind', 'output_status'):
            self.assertIsNone(observation[key])
        self.assertEqual(observation['evidence'], [])

    def test_all_proposed_cards_remain_unexecuted(self):
        plan = self.document('case-plan.json')
        self.assertEqual(plan['status'], 'proposed-not-approved')
        self.assertEqual(plan['execution_status'], 'not-started')
        for card in plan['package_cards'] + plan['family_cards']:
            self.assertEqual(card['review_status'], 'not-started')
            self.assertIsNone(card['actual_source_case'])
            self.assertIsNone(card['decision'])

    def test_empty_forms_are_valid_containers_with_no_acceptance_credit(self):
        scope = self.document('forms/scope.json')
        self.assertEqual(set(scope), set(ir.SCOPE_FIELDS))
        self.assertTrue(all(value is None for value in scope.values()))
        packet = self.document('forms/review-records.json')
        self.assertEqual(packet, {'schema_version': ir.RECORD_SCHEMA, 'records': []})
        result = ir.assess_records(self.snapshot, packet, self.directory, scope, AS_OF)
        self.assertEqual(result['acceptance'], 'not-established')
        self.assertEqual(len(result['gates']), 378)
        self.assertTrue(all(gate['status'] == 'not-supplied' for gate in result['gates']))
        self.assertFalse(result['deployment_authorized'])
        self.assertFalse(result['action_taken'])
        observations = self.document('forms/observations.json')
        self.assertEqual(observations['snapshot_sha256'], self.snapshot['snapshot_sha256'])
        self.assertEqual(observations['observations'], [])
        measured = assess_observations(self.snapshot, observations, self.directory, scope, AS_OF)
        self.assertEqual(measured['status'], 'not-supplied')
        self.assertIsNone(measured['comparative_uplift'])
        self.assertFalse(measured['professional_acceptance_established'])

    def test_blank_case_worksheet_cannot_masquerade_as_submitted_receipt(self):
        packet = self.document('forms/review-records.json')
        packet['records'].append(self.document('forms/case-review.json'))
        with self.assertRaises(ValueError):
            ir.assess_records(self.snapshot, packet, self.directory,
                              self.document('forms/scope.json'), AS_OF)

    def test_scope_contract_rejects_missing_extra_and_floating_fields(self):
        blank = self.document('forms/scope.json')
        candidates = [dict(blank), dict(blank), dict(blank)]
        candidates[0].pop('subject_id')
        candidates[1]['extra_field'] = 'unexpected'
        candidates[2]['method_version'] = 'latest'
        for scope in candidates:
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                ir.validate_scope(scope)

    def test_preparation_never_closes_external_gates(self):
        status = self.document('preparation.json')
        self.assertEqual(status['actual_practitioner_runs'], 0)
        self.assertEqual(status['actual_practitioner_decisions'], 0)
        self.assertEqual(status['practitioner_acceptance'], 'not-established')
        self.assertEqual(status['institution_acceptance'], 'not-established')
        self.assertFalse(status['deployment_authorized'])
        self.assertFalse(status['specific_action_authorized'])
        self.assertEqual(status['original_delivery_phases_remaining'], 0)
        self.assertEqual(status['external_gate_types_remaining'], 4)
        self.assertEqual(status['counts']['declared_not_run'], 206)
        self.assertEqual(status['counts']['ir_declared_not_run'], 188)
        self.assertEqual(status['counts']['shared_declared_not_run'], 18)

    def test_artifact_hashes_bind_exact_utf8_bytes_and_independent_preparation_sources(self):
        status = self.document('preparation.json')
        self.assertEqual(set(status['artifact_sha256']), set(self.artifacts) - {'preparation.json'})
        for path, digest in status['artifact_sha256'].items():
            self.assertEqual(hashlib.sha256(self.artifacts[path].encode('utf-8')).hexdigest(), digest)
        self.assertEqual(status['snapshot_sha256'], self.snapshot['snapshot_sha256'])
        self.assertEqual(status['preparation_control_sha256'], prepare.control_hashes(ROOT))
        stored_hash = status.pop('preparation_sha256')
        self.assertEqual(stored_hash, ir.stable_hash(status))
        self.assertEqual(self.document('portable.json'), self.portable)

    def test_human_guide_and_cards_preserve_draft_and_source_requirements(self):
        for name in ('START-HERE.md', 'protocol.md', 'submission-guide.md',
                     'package-review-cards.md', 'workflow-review-cards.md'):
            self.assertTrue(self.artifacts[name].strip())
        self.assertIn('Four external gates remain', self.artifacts['START-HERE.md'])
        self.assertIn('held-out', self.artifacts['START-HERE.md'])
        self.assertEqual(self.document('forms/source-register.json')['sources'], [])
        self.assertEqual(self.document('forms/issue-log.json')['issues'], [])

    def test_plan_rejects_missing_or_duplicate_package_assignments(self):
        self.rejected_plan(lambda p: p['groups'][0]['packages'].pop())
        self.rejected_plan(lambda p: p['groups'][1]['packages'].append(p['groups'][0]['packages'][0]))

    def test_plan_rejects_shared_and_unknown_package_ownership(self):
        shared = next(p['name'] for p in self.snapshot['packages']
                      if p['name'] not in self.snapshot['acceptance_packages'])
        for name in (shared, 'nonexistent-ir-package'):
            with self.subTest(name=name):
                self.rejected_plan(lambda p: p['groups'][0]['packages'].__setitem__(0, name))

    def test_plan_rejects_duplicate_or_unsafe_group_ids(self):
        self.rejected_plan(lambda p: p['groups'][1].update(id=p['groups'][0]['id']))
        self.rejected_plan(lambda p: p['groups'][0].update(id='../outside'))

    def test_plan_requires_roles_sources_independent_and_adverse_review(self):
        for key in ('reviewer_roles', 'source_requirements', 'independent_checks', 'adverse_checks'):
            for value in ([], ['  '], 'declared-complete'):
                with self.subTest(field=key, value=value):
                    self.rejected_plan(lambda p: p['groups'][0].update({key: value}))

    def test_plan_rejects_empty_unknown_duplicate_or_adjacent_pilot(self):
        for pilot in ([], ['R99'], ['R10', 'R10'], ['R26']):
            with self.subTest(pilot=pilot):
                self.rejected_plan(lambda p: p.update(pilot_family_ids=pilot))

    def test_plan_requires_explicit_rationale_and_scope_exclusions(self):
        self.rejected_plan(lambda p: p.update(pilot_rationale=''))
        self.rejected_plan(lambda p: p.update(scope_exclusions=[]))
        self.rejected_plan(lambda p: p.update(scope_exclusions=[' ']))

    def test_plan_rejects_unknown_and_malformed_family_details(self):
        detail = copy.deepcopy(next(iter(self.plan['family_overrides'].values())))
        self.rejected_plan(lambda p: p['family_overrides'].update(R99=detail))
        for value in ([], {}, {'source_requirements': ['Only sources']}):
            with self.subTest(value=value):
                self.rejected_plan(lambda p: p['family_overrides'].update(R10=value))

    def test_plan_rejects_unknown_duplicate_or_incomplete_declaration_identity(self):
        self.rejected_plan(lambda p: p['declaration_overrides'][0].update(eval_id='nonexistent-receipt'))
        self.rejected_plan(lambda p: p['declaration_overrides'][0].update(package='shared-owner'))
        self.rejected_plan(lambda p: p['declaration_overrides'].append(copy.deepcopy(p['declaration_overrides'][0])))
        for field in ('package', 'eval_id', 'reason', 'current_expectation'):
            with self.subTest(field=field):
                self.rejected_plan(lambda p: p['declaration_overrides'][0].pop(field))

    def test_plan_rejects_schema_status_and_structure_changes(self):
        for value in (None, [], {}, {'schema_version': 'ir-practitioner-plan/1.0'}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                prepare.validate_plan(self.snapshot, value)
        self.rejected_plan(lambda p: p.update(status='accepted'))
        self.rejected_plan(lambda p: p.update(groups=[]))

    def test_build_rejects_invalid_calendar_dates(self):
        for value in ('2026-02-30', '20261106', '2026-1-6', '2026-11-06T00:00:00', '', None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                prepare.build_pack(ROOT, value, self.portable)

    def test_build_rejects_old_tampered_and_authority_claiming_software_reports(self):
        reports = [{'schema_version': 'ir-portable-evidence/1.0'}]
        changed = copy.deepcopy(self.portable)
        changed['snapshot_sha256'] = '0' * 64
        reports.append(changed)
        claimed = copy.deepcopy(self.portable)
        claimed['professional_acceptance_established'] = True
        reports.append(claimed)
        for report in reports:
            with self.subTest(schema=report.get('schema_version')), self.assertRaises(ValueError):
                prepare.build_pack(ROOT, AS_OF, report)

    def test_build_validates_loaded_plan_instead_of_trusting_status_declaration(self):
        plan = copy.deepcopy(self.plan)
        plan['groups'][0]['packages'].pop()
        with self.assertRaises(ValueError):
            self.build_with_json('review-plan.json', plan)

    def test_build_rejects_malformed_duplicate_or_accepted_rubric(self):
        candidates = [[], None, {}]
        duplicate = copy.deepcopy(self.rubric)
        duplicate['dimensions'][1]['id'] = duplicate['dimensions'][0]['id']
        candidates.append(duplicate)
        accepted = copy.deepcopy(self.rubric)
        accepted['professional_acceptance_established'] = True
        candidates.append(accepted)
        for rubric in candidates:
            with self.subTest(rubric_type=type(rubric).__name__), self.assertRaises(ValueError):
                self.build_with_json('rubric.json', rubric)

    def test_rubric_rejects_unknown_or_duplicated_critical_block_references(self):
        unknown = copy.deepcopy(self.rubric)
        unknown['dimensions'][0]['critical_block_codes'].append('not-a-defined-critical-block')
        duplicate = copy.deepcopy(self.rubric)
        duplicate['critical_blocks'].append(copy.deepcopy(duplicate['critical_blocks'][0]))
        missing = copy.deepcopy(self.rubric)
        missing['critical_blocks'] = []
        for rubric in (unknown, duplicate, missing):
            with self.subTest(blocks=len(rubric['critical_blocks'])), self.assertRaises(ValueError):
                prepare.validate_rubric(rubric)

    def test_rubric_rejects_missing_evidence_and_changed_review_dimensions(self):
        for field in ('evidence_required', 'critical_block_codes'):
            rubric = copy.deepcopy(self.rubric)
            rubric['dimensions'][0][field] = []
            with self.subTest(field=field), self.assertRaises(ValueError):
                prepare.validate_rubric(rubric)
        rubric = copy.deepcopy(self.rubric)
        rubric['dimensions'][0]['id'] = 'replaced-scope-review'
        with self.assertRaises(ValueError):
            prepare.validate_rubric(rubric)

    def test_rubric_rejects_any_forged_authority_or_acceptance(self):
        for field, value in (
                ('professional_acceptance_established', True), ('deployment_authorized', True),
                ('specific_action_authorized', True), ('action_taken', True),
                ('institution_acceptance', 'accepted'), ('status', 'approved')):
            rubric = copy.deepcopy(self.rubric)
            rubric[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                prepare.validate_rubric(rubric)

    def test_rubric_requires_null_scoring_adoption_and_all_external_gates(self):
        missing_null = copy.deepcopy(self.rubric)
        missing_null['scoring'].pop('null')
        adoption = copy.deepcopy(self.rubric)
        adoption['decision_rules']['adoption_required_before_execution'] = False
        collapsed_gates = copy.deepcopy(self.rubric)
        collapsed_gates['external_gate_types'] = ['practitioner-acceptance']
        for rubric in (missing_null, adoption, collapsed_gates):
            with self.subTest(gates=rubric['external_gate_types']), self.assertRaises(ValueError):
                prepare.validate_rubric(rubric)

    def test_source_snapshot_change_during_build_is_rejected(self):
        changed = copy.deepcopy(self.snapshot)
        changed['snapshot_sha256'] = '0' * 64
        with patch.object(prepare, 'portfolio_snapshot', side_effect=[self.snapshot, changed]), \
                self.assertRaisesRegex(ValueError, 'changed during preparation'):
            prepare.build_pack(ROOT, AS_OF, self.portable)

    def test_preparation_control_change_during_build_is_rejected(self):
        before = prepare.control_hashes(ROOT)
        changed = dict(before)
        changed[next(iter(changed))] = '0' * 64
        with patch.object(prepare, 'control_hashes', side_effect=[before, changed]), \
                self.assertRaisesRegex(ValueError, 'changed during preparation'):
            prepare.build_pack(ROOT, AS_OF, self.portable)

    def test_missing_or_symlink_preparation_control_is_rejected(self):
        control = Path(prepare.CONTROL_FILES[0])
        with self.assertRaises(ValueError):
            prepare.control_hashes(self.directory)
        target = self.directory / 'detached.py'
        target.write_text('retained content\n', encoding='utf-8')
        link = self.directory / control
        link.parent.mkdir(parents=True)
        link.symlink_to(target)
        with self.assertRaises(ValueError):
            prepare.control_hashes(self.directory)

    def test_markdown_cards_escape_source_markup_and_table_delimiters(self):
        card = copy.deepcopy(self.document('case-plan.json')['package_cards'][0])
        card['request'] = '<script>unsafe</script> | column\nnew line'
        card['source_requirements'] = ['<img src=x onerror=alert(1)>']
        rendered = prepare.render_cards('Review cards', [card])
        self.assertNotIn('<script>', rendered)
        self.assertNotIn('<img', rendered)
        self.assertIn('&lt;script&gt;', rendered)
        self.assertIn('\\|', rendered)

    def test_save_roundtrip_preserves_every_artifact_byte_and_checksums(self):
        destination = self.directory / 'new-pack'
        prepare.save_pack(destination, self.artifacts)
        for name, value in self.artifacts.items():
            with self.subTest(path=name):
                self.assertEqual((destination / name).read_bytes(), value.encode('utf-8'))
        self.assertEqual({str(p.relative_to(destination)) for p in destination.rglob('*') if p.is_file()},
                         set(self.artifacts))

    def test_save_never_overwrites_an_existing_directory_or_file(self):
        directory = self.directory / 'retained'
        directory.mkdir()
        original = directory / 'keep.json'
        original.write_bytes(b'{"retained": true}\n')
        before = original.read_bytes()
        with self.assertRaises(FileExistsError):
            prepare.save_pack(directory, {'keep.json': 'replacement'})
        self.assertEqual(original.read_bytes(), before)
        with self.assertRaises(FileExistsError):
            prepare.save_pack(original, {'other.json': 'replacement'})
        self.assertEqual(original.read_bytes(), before)

    def test_save_rejects_traversal_absolute_and_noncanonical_paths_before_writing(self):
        for name in ('../escape.json', '/tmp/escape.json', 'forms/../../escape.json',
                     'forms/./case.json', 'forms//case.json', 'forms\\case.json', '', '.'):
            with self.subTest(name=name):
                target = self.directory / 'rejected'
                with self.assertRaises(ValueError):
                    prepare.save_pack(target, {'valid.json': '{}', name: 'escape'})
                self.assertFalse(target.exists())
        self.assertFalse((self.directory / 'escape.json').exists())

    def test_save_rejects_non_text_artifacts_before_creating_directory(self):
        target = self.directory / 'rejected'
        with self.assertRaises(ValueError):
            prepare.save_pack(target, {'binary.json': b'{}'})
        self.assertFalse(target.exists())

    def test_save_does_not_follow_existing_destination_symlink(self):
        retained = self.directory / 'retained'
        retained.mkdir()
        link = self.directory / 'linked'
        link.symlink_to(retained, target_is_directory=True)
        with self.assertRaises(FileExistsError):
            prepare.save_pack(link, {'data.json': '{}'})
        self.assertEqual(list(retained.iterdir()), [])

    def run_cli(self, report, destination, as_of=AS_OF):
        return subprocess.run(
            [sys.executable, '-B', str(ROOT / 'tools/prepare_ir_practitioner_acceptance.py'),
             '--root', str(ROOT), '--as-of', as_of, '--portable-report', str(report),
             '--output-directory', str(destination)],
            capture_output=True, text=True, check=False, timeout=30,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
        )

    def test_real_cli_rejects_invalid_report_cleanly_without_output(self):
        for index, body in enumerate(('{not json', '{}')):
            report = self.directory / f'bad-{index}.json'
            report.write_text(body, encoding='utf-8')
            target = self.directory / f'output-{index}'
            result = self.run_cli(report, target)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn('ERROR:', result.stderr)
            self.assertNotIn('Traceback', result.stderr)
            self.assertFalse(target.exists())

    def test_real_cli_rejects_existing_destination_and_preserves_content(self):
        retained = self.directory / 'retained'
        retained.mkdir()
        (retained / 'keep.txt').write_text('original evidence', encoding='utf-8')
        result = self.run_cli(PORTABLE, retained)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('already exists', result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        self.assertEqual((retained / 'keep.txt').read_text(encoding='utf-8'), 'original evidence')
        self.assertEqual([p.name for p in retained.iterdir()], ['keep.txt'])

    def test_real_cli_requires_an_explicit_valid_date(self):
        target = self.directory / 'invalid-date'
        result = self.run_cli(PORTABLE, target, '2026-02-30')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        self.assertFalse(target.exists())

    def test_real_cli_success_saves_review_preparation_without_claiming_acceptance(self):
        target = self.directory / 'cli-pack'
        result = self.run_cli(PORTABLE, target)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('four external gates remain', result.stdout)
        preparation = ir.load_json(target / 'preparation.json')
        self.assertEqual(preparation['actual_practitioner_runs'], 0)
        self.assertEqual(preparation['practitioner_acceptance'], 'not-established')
        for relative, digest in preparation['artifact_sha256'].items():
            self.assertEqual(hashlib.sha256((target / relative).read_bytes()).hexdigest(), digest)


if __name__ == '__main__':
    unittest.main()
