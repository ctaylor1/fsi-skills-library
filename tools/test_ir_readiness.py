"""Independent boundary tests for supplied research acceptance evidence."""
from __future__ import annotations

import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ir_readiness_lib as ir
import check_ir_readiness as cli
from ir_observations import assess_observations
from acceptance_core import file_hash, stable_hash


ROOT = Path(__file__).resolve().parents[1]


def dump(root, name, value):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')
    return path


def exact_scope():
    values = {field: 'test-' + field for field in ir.SCOPE_FIELDS}
    values.update(institution='Synthetic Research Firm', environment='offline-test',
                  purpose='internal-research', audience='research-reviewers',
                  subject_type='issuer', subject_id='ISSUER-SYN-1',
                  issuer_profile='nonfinancial-corporate', accounting_basis='US-GAAP',
                  currency='USD', unit='millions', period='FY2025',
                  jurisdiction='US', method='annual-corporate-dcf', method_version='1.0.0',
                  source_profile='supplied-reviewed-filings-v1', information_barrier='public-information')
    return values


def refresh_manifest(package):
    files = {path.relative_to(package).as_posix(): file_hash(path)
             for path in sorted(package.rglob('*')) if path.is_file()
             and path != package / 'references/package-manifest.json'}
    dump(package, 'references/package-manifest.json', {
        'schema_version': 'portable-skill-package/1.0', 'skill': package.name, 'files': files})


def minimal_library(root):
    """Real release identities with tiny independently controlled executable methods."""
    for relative in ir.CONTROL_FILES:
        source = ROOT / relative
        destination = root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        # The tests exercise content binding, not the semantic contents of policy
        # documents still being authored in the shared checkout.
        destination.write_bytes(source.read_bytes() if source.exists() else b'{}\n')
    document = json.loads((root / 'catalog/investment-research-capabilities.json').read_text())
    catalog = json.loads((ROOT / 'catalog/skills-catalog.json').read_text())
    dump(root, 'catalog/skills-catalog.json', catalog)
    catalog_by = {row['name']: row for row in catalog['skills']}
    for row in document['capabilities'] + document['shared_owners']:
        package = root / row['path']
        package.mkdir(parents=True)
        version = catalog_by[row['name']]['version']
        (package / 'SKILL.md').write_text('---\nname: ' + row['name'] +
            '\nmetadata:\n  aws-fsi-version: "' + version + '"\n---\nSynthetic test method.\n')
        (package / 'scripts').mkdir()
        (package / 'scripts/check.py').write_text(
            "import sys\nif '--reject' in sys.argv:\n print('rejected supplied input')\n raise SystemExit(1)\nprint('PASS')\n")
        dump(package, 'evals/evals.json', {'evals': [
            {'id': 'valid', 'command': 'python -B scripts/check.py', 'expect_exit': 0, 'expect_contains': ['PASS']},
            {'id': 'adverse', 'command': 'python -B scripts/check.py --reject', 'expect_exit': 1,
             'expect_contains': ['rejected supplied input']},
            {'id': 'intake', 'query': 'Decide whether the supplied task is supported.'}]})
        if row['name'] == 'investment-research-router':
            for name in ('capabilities', 'adapters', 'routes'):
                dump(package, 'references/' + name + '.json',
                     json.loads((root / ('catalog/investment-research-' + name + '.json')).read_text()))
        refresh_manifest(package)
    return document


class SnapshotAndCliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='ir-readiness-library-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.registry = minimal_library(self.root)
        self.snapshot = ir.portfolio_snapshot(self.root)
        self.scope = exact_scope()
        self.router = self.root / 'skills/investment-research/investment-research-router'

    def packet(self):
        return {'schema_version': ir.RECORD_SCHEMA, 'records': []}

    def test_release_population_is_42_owned_plus_two_shared(self):
        self.assertEqual(self.snapshot['investment_research_packages'], 42)
        self.assertEqual(self.snapshot['shared_packages'], 2)
        self.assertEqual(len(self.snapshot['packages']), 44)
        self.assertEqual(len(self.snapshot['acceptance_packages']), 42)
        self.assertEqual(len(self.snapshot['adapter_inventory']), 9)
        self.assertEqual(len(self.snapshot['request_families']), 27)
        self.assertNotIn('financials-normalizer', self.snapshot['acceptance_packages'])

    def test_shared_dependency_changes_are_bound_but_unrelated_catalog_is_not(self):
        catalog = json.loads((self.root / 'catalog/skills-catalog.json').read_text())
        unrelated = next(row for row in catalog['skills'] if row['name'] not in
                         {package['name'] for package in self.snapshot['packages']})
        unrelated['version'] = '99.0.0'
        dump(self.root, 'catalog/skills-catalog.json', catalog)
        self.assertEqual(ir.portfolio_snapshot(self.root)['snapshot_sha256'], self.snapshot['snapshot_sha256'])
        shared = self.root / 'skills/finance-operations/financials-normalizer'
        (shared / 'scripts/check.py').write_text("print('changed adjacent implementation')\n")
        refresh_manifest(shared)
        self.assertNotEqual(ir.portfolio_snapshot(self.root)['snapshot_sha256'], self.snapshot['snapshot_sha256'])

    def test_native_catalog_and_capability_versions_must_agree(self):
        catalog = json.loads((self.root / 'catalog/skills-catalog.json').read_text())
        next(row for row in catalog['skills'] if row['name'] == 'investment-research-router')['version'] = '99.0.0'
        dump(self.root, 'catalog/skills-catalog.json', catalog)
        with self.assertRaisesRegex(ValueError, 'version'):
            ir.portfolio_snapshot(self.root)

    def test_native_version_change_cannot_hide_behind_refreshed_manifest(self):
        skill = self.router / 'SKILL.md'
        version = next(row['version'] for row in self.snapshot['packages'] if row['name'] == 'investment-research-router')
        skill.write_text(skill.read_text().replace('"' + version + '"', '"99.0.0"'))
        refresh_manifest(self.router)
        with self.assertRaisesRegex(ValueError, 'version'):
            ir.portfolio_snapshot(self.root)

    def test_missing_catalog_version_is_not_inferred_from_package_presence(self):
        catalog = json.loads((self.root / 'catalog/skills-catalog.json').read_text())
        next(row for row in catalog['skills'] if row['name'] == 'macroeconomic-researcher').pop('version')
        dump(self.root, 'catalog/skills-catalog.json', catalog)
        with self.assertRaisesRegex(ValueError, 'version'):
            ir.portfolio_snapshot(self.root)

    def test_modified_and_extra_package_files_invalidate_manifest(self):
        (self.router / 'unlisted.txt').write_text('Unlisted artifact.\n')
        with self.assertRaisesRegex(ValueError, 'manifest'):
            ir.portfolio_snapshot(self.root)

    def test_package_symlink_cannot_be_hash_laundered(self):
        (self.router / 'linked.txt').symlink_to(self.router / 'SKILL.md')
        with self.assertRaisesRegex(ValueError, 'symbolic'):
            ir.portfolio_snapshot(self.root)

    def test_installed_unregistered_method_rejects_snapshot(self):
        extra = self.root / 'skills/investment-research/unregistered/SKILL.md'
        extra.parent.mkdir()
        extra.write_text('Extra method.\n')
        with self.assertRaisesRegex(ValueError, 'inventory'):
            ir.portfolio_snapshot(self.root)

    def test_bundled_registry_drift_rejects_even_with_manifest_refresh(self):
        document = copy.deepcopy(self.registry)
        document['capabilities'][0]['package_version'] = '99.0.0'
        dump(self.router, 'references/capabilities.json', document)
        refresh_manifest(self.router)
        with self.assertRaisesRegex(ValueError, 'bundled'):
            ir.portfolio_snapshot(self.root)

    def test_adapter_omission_cannot_claim_nine_reviewed_pairings(self):
        path = self.root / 'catalog/investment-research-adapters.json'
        document = json.loads(path.read_text())
        document['adapters'].pop()
        dump(self.root, 'catalog/investment-research-adapters.json', document)
        with self.assertRaisesRegex(ValueError, 'nine'):
            ir.portfolio_snapshot(self.root)

    def test_request_omission_cannot_claim_all_27_families(self):
        document = json.loads((self.root / ir.REQUEST_MATRIX).read_text())
        document['families'].pop()
        dump(self.root, ir.REQUEST_MATRIX, document)
        with self.assertRaisesRegex(ValueError, 'R01 through R27'):
            ir.portfolio_snapshot(self.root)

    def test_prompt_only_cases_remain_unexecuted(self):
        for package in self.snapshot['packages']:
            self.assertEqual(len(package['unexecuted_evaluations']), 1)
            self.assertEqual(package['unexecuted_evaluations'][0]['execution_status'], 'not-run')

    def test_duplicate_eval_ids_and_boolean_exit_are_invalid(self):
        with self.assertRaises(ValueError):
            ir.evaluation_contract({'evals': [{'id': 'same'}, {'id': 'same'}]})
        with self.assertRaises(ValueError):
            ir.evaluation_contract({'evals': [{'id': 'positive', 'command': 'python scripts/check.py', 'expect_exit': False}]})

    def test_zero_receipts_produces_378_missing_owned_gates(self):
        _, report, _ = cli.build_dossier(self.root, dict.fromkeys(ir.SCOPE_FIELDS), self.packet(), self.root, '2026-11-05')
        self.assertEqual(len(report['assessment']['gates']), 42 * 9)
        self.assertEqual({row['status'] for row in report['assessment']['gates']}, {'not-supplied'})
        self.assertEqual(report['remaining_external_gate_types'], 4)
        self.assertFalse(report['deployment_authorized'])

    def test_adjacent_owner_and_empty_selection_cannot_receive_ir_review(self):
        for selection in [[], ['financials-normalizer'], ['missing-method']]:
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                cli.build_dossier(self.root, self.scope, self.packet(), self.root, '2026-11-05', packages=selection)

    def test_selected_subset_cannot_silently_accept_an_unselected_receipt(self):
        receipt = {'record_id': 'R-1', 'package': 'company-profile-builder', 'gate': 'quality'}
        with self.assertRaises(ValueError):
            cli.build_dossier(self.root, self.scope, {'schema_version': ir.RECORD_SCHEMA, 'records': [receipt]},
                              self.root, '2026-11-05', packages=['investment-research-router'])

    def test_source_change_during_dossier_construction_aborts(self):
        changed = dict(self.snapshot, snapshot_sha256='changed')
        with patch.object(cli, 'portfolio_snapshot', side_effect=[self.snapshot, changed]), self.assertRaisesRegex(ValueError, 'changed'):
            cli.build_dossier(self.root, self.scope, self.packet(), self.root, '2026-11-05')

    def test_save_and_cli_refuse_to_overwrite_prior_evidence(self):
        snapshot, report, markdown = cli.build_dossier(self.root, self.scope, self.packet(), self.root, '2026-11-05')
        destination = self.root / 'dossier'
        cli.save_dossier(destination, snapshot, report, markdown)
        prior = (destination / 'readiness.json').read_bytes()
        with self.assertRaises(FileExistsError):
            cli.save_dossier(destination, snapshot, {}, 'replace')
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            status = cli.main(['--root', str(self.root), '--as-of', '2026-11-05', '--output-directory', str(destination)])
        self.assertEqual(status, 1)
        self.assertEqual((destination / 'readiness.json').read_bytes(), prior)

    def test_cli_malformed_json_is_a_controlled_error_without_output(self):
        bad = self.root / 'scope.json'
        bad.write_text('{bad JSON')
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            status = cli.main(['--root', str(self.root), '--as-of', '2026-11-05', '--scope', str(bad),
                               '--output-directory', str(self.root / 'out')])
        self.assertEqual(status, 1)
        self.assertNotIn('Traceback', stderr.getvalue())
        self.assertFalse((self.root / 'out').exists())

    def test_cli_requires_explicit_review_date(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.main(['--output-directory', str(self.root / 'out')])

    def test_supplied_scope_cannot_inject_html_or_add_report_rows(self):
        scope = dict(self.scope, institution='<script>alert(1)</script>|forged\nrow')
        _, _, markdown = cli.build_dossier(self.root, scope, self.packet(), self.root, '2026-11-05')
        self.assertNotIn('<script>', markdown)
        self.assertIn('&lt;script&gt;', markdown)
        self.assertNotIn('forged\nrow', markdown)


class PortableReportTests(unittest.TestCase):
    """Use a real two-command execution, then challenge the supplied evidence."""

    def setUp(self):
        SnapshotAndCliTests.setUp(self)
        # Keep the real 44-package snapshot, while executing only one tiny
        # independently selected package through the public package runner.
        from run_ir_readiness_portable import run_package
        package = next(row for row in self.snapshot['packages'] if row['name'] == 'investment-research-router')
        self.selection = {**self.snapshot, 'packages': [package]}
        observed = run_package(self.root, package)
        self.report = {
            'schema_version': ir.PORTABLE_SCHEMA, 'snapshot_sha256': self.selection['snapshot_sha256'],
            'source_snapshot_sha256_before': self.selection['snapshot_sha256'],
            'source_snapshot_sha256_after': self.selection['snapshot_sha256'],
            'software_checks_passed': True, 'institution_acceptance': 'not-established', 'action_taken': False,
            'packages': [observed], 'errors': [], 'command_count': 2, 'executed_count': 2,
            'passed_count': 2, 'failed_count': 0, 'planned_unexecuted_count': 1,
            'deployment_authorized': False, 'professional_acceptance_established': False,
            'full_blueprint_acceptance': False,
        }

    def assess_report(self, report=None):
        return ir.assess_portable(self.selection, self.report if report is None else report)

    def test_actual_positive_and_expected_negative_execution_match(self):
        self.assertEqual(self.assess_report()['status'], 'matching-supplied-software-report')
        self.assertEqual([check['actual_exit'] for check in self.report['packages'][0]['checks']], [0, 1])

    def test_legacy_aggregate_cannot_be_current_version_bound_evidence(self):
        result = self.assess_report({'schema_version': 'ir-portable-evidence/1.0', 'packages': 44, 'checks': 313, 'passed': 313})
        self.assertEqual(result['status'], 'legacy-summary-only')
        self.assertFalse(result['professional_acceptance_established'])

    def test_forged_totals_do_not_override_actual_command_observations(self):
        for field in ['command_count', 'executed_count', 'passed_count', 'failed_count', 'planned_unexecuted_count']:
            report = copy.deepcopy(self.report)
            report[field] += 1
            with self.subTest(field=field):
                self.assertIn('summary-count-mismatch', self.assess_report(report)['issues'])

    def test_true_pass_flag_cannot_hide_wrong_negative_exit(self):
        report = copy.deepcopy(self.report)
        report['packages'][0]['checks'][1]['actual_exit'] = 0
        self.assertIn('command-observation-mismatch', self.assess_report(report)['issues'])

    def test_runtime_failure_or_unexecuted_prompt_cannot_be_counted_as_passed(self):
        for mutate in [lambda r: r['packages'][0]['checks'][1].update(runtime_failures=['Traceback']),
                       lambda r: r['packages'][0]['planned_unexecuted'][0].update(execution_status='passed')]:
            report = copy.deepcopy(self.report)
            mutate(report)
            self.assertEqual(self.assess_report(report)['status'], 'invalid-or-failed')

    def test_omitted_command_or_modified_copy_invalidates_software_evidence(self):
        report = copy.deepcopy(self.report)
        report['packages'][0]['checks'].pop()
        self.assertIn('command-coverage-mismatch', self.assess_report(report)['issues'])
        report = copy.deepcopy(self.report)
        report['packages'][0]['copy_after']['files']['SKILL.md'] = '0' * 64
        self.assertIn('package-integrity-mismatch', self.assess_report(report)['issues'])

    def test_forged_professional_deployment_or_blueprint_claim_rejects(self):
        for field in ['professional_acceptance_established', 'deployment_authorized', 'full_blueprint_acceptance']:
            report = copy.deepcopy(self.report)
            report[field] = True
            with self.subTest(field=field):
                self.assertIn('unsupported-authority-claim', self.assess_report(report)['issues'])

    def test_actual_runtime_failure_is_not_successful_negative_evidence(self):
        from run_ir_readiness_portable import run_package
        (self.router / 'scripts/check.py').write_text(
            "import sys\nif '--reject' in sys.argv:\n print('rejected supplied input')\n"
            " print('Traceback (most recent call last):')\n raise SystemExit(1)\nprint('PASS')\n")
        refresh_manifest(self.router)
        snapshot = ir.portfolio_snapshot(self.root)
        pinned = next(row for row in snapshot['packages'] if row['name'] == 'investment-research-router')
        result = run_package(self.root, pinned)
        negative = next(row for row in result['checks'] if row['id'] == 'adverse')
        self.assertEqual(negative['actual_exit'], 1)
        self.assertFalse(negative['passed'])
        self.assertTrue(negative['runtime_failures'])
        self.assertFalse(result['software_checks_passed'])


class ReviewRecordTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='ir-receipt-test-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        evidence = self.root / 'review.txt'
        evidence.write_text('Synthetic test evidence. No real reviewer or approval.\n')
        self.scope = exact_scope()
        self.snapshot = {
            'snapshot_sha256': 'a' * 64,
            'acceptance_packages': ['investment-research-router'],
            'packages': [{'name': 'investment-research-router', 'version': '0.5.0',
                          'category': 'Investment Research', 'acceptance_owner': 'Investment Research',
                          'content_sha256': 'b' * 64}],
        }
        self.receipt = {
            'record_id': 'R-1', 'package': 'investment-research-router', 'gate': 'quality',
            'content_sha256': 'b' * 64, 'scope': copy.deepcopy(self.scope),
            'reviewer': {'name': 'Supplied Reviewer', 'role': 'method owner',
                         'authority_basis': 'Unverified synthetic appointment'},
            'reviewed_on': '2026-11-01', 'effective_from': '2026-11-01', 'expires_on': '2026-11-30',
            'decision': 'accepted', 'rationale': 'Synthetic reviewed result',
            'evidence_kind': 'institutional',
            'evidence': [{'path': 'review.txt', 'sha256': file_hash(evidence), 'locator': 'Entire synthetic note'}],
            'unresolved_issues': [],
        }

    def assess(self, records=None, scope=None):
        return ir.assess_records(self.snapshot,
            {'schema_version': ir.RECORD_SCHEMA, 'records': [self.receipt] if records is None else records},
            self.root, self.scope if scope is None else scope, '2026-11-05')

    def test_complete_receipt_is_consistency_evidence_not_approval(self):
        result = self.assess()
        self.assertEqual(result['records'][0]['status'], 'supplied-unverified')
        self.assertEqual(result['acceptance'], 'not-established')
        self.assertFalse(result['records'][0]['reviewer_identity_authenticated'])
        self.assertFalse(result['records'][0]['professional_acceptance_established'])
        self.assertFalse(result['deployment_authorized'])
        self.assertFalse(result['action_taken'])

    def test_all_nine_positive_receipts_do_not_grant_authority(self):
        from acceptance_core import GATES
        records = [dict(copy.deepcopy(self.receipt), record_id=gate, gate=gate) for gate in GATES]
        result = self.assess(records)
        self.assertEqual(len(result['gates']), 9)
        self.assertEqual({row['status'] for row in result['gates']}, {'supplied-unverified'})
        self.assertEqual(result['acceptance'], 'not-established')
        self.assertFalse(result['deployment_authorized'])

    def test_missing_evidence_stays_missing_instead_of_zero_or_pass(self):
        result = self.assess([])
        self.assertEqual(len(result['gates']), 9)
        self.assertEqual({row['status'] for row in result['gates']}, {'not-supplied'})

    def test_every_scope_dimension_is_bound_to_the_review(self):
        for field in ir.SCOPE_FIELDS:
            receipt = copy.deepcopy(self.receipt)
            receipt['scope'][field] = 'different-' + field
            with self.subTest(field=field):
                self.assertIn('scope-mismatch', self.assess([receipt])['records'][0]['issues'])

    def test_explicit_unknown_scope_does_not_validate_a_matching_unknown(self):
        scope = dict(self.scope, issuer_profile=None)
        receipt = dict(copy.deepcopy(self.receipt), scope=scope)
        result = self.assess([receipt], scope)
        self.assertIn('assessment-scope-unknown', result['records'][0]['issues'])

    def test_floating_versions_and_placeholder_scope_are_rejected(self):
        for field, value in [('method_version', 'latest'), ('source_profile', '*'),
                             ('method', 'current'), ('institution', 'unknown')]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.assess(scope=dict(self.scope, **{field: value}))

    def test_expired_future_and_invalid_review_dates_remain_unresolved(self):
        for changes in [{'expires_on': '2026-11-04'}, {'reviewed_on': '2026-11-06'},
                        {'effective_from': '2026-11-06'}, {'expires_on': '2026-02-30'}]:
            with self.subTest(changes=changes):
                result = self.assess([dict(self.receipt, **changes)])
                self.assertEqual(result['records'][0]['status'], 'invalid-or-unresolved')
                self.assertTrue(any(issue.startswith('review-') for issue in result['records'][0]['issues']))

    def test_changed_artifact_or_evidence_cannot_reuse_receipt(self):
        receipt = copy.deepcopy(self.receipt)
        receipt['content_sha256'] = 'c' * 64
        receipt['evidence'][0]['sha256'] = 'd' * 64
        self.assertEqual(set(self.assess([receipt])['records'][0]['issues']), {'package-changed', 'evidence-changed'})

    def test_mutated_evidence_is_detected_without_editing_the_receipt(self):
        (self.root / 'review.txt').write_text('Different source body.\n')
        self.assertIn('evidence-changed', self.assess()['records'][0]['issues'])

    def test_evidence_symlink_and_traversal_are_not_accepted(self):
        (self.root / 'alias.txt').symlink_to(self.root / 'review.txt')
        for location in ['alias.txt', '../review.txt', str(self.root / 'review.txt')]:
            receipt = copy.deepcopy(self.receipt)
            receipt['evidence'][0]['path'] = location
            with self.subTest(location=location):
                self.assertIn('evidence-unavailable', self.assess([receipt])['records'][0]['issues'])

    def test_missing_locator_source_or_unresolved_issue_cannot_be_cleared_by_accepted(self):
        for mutate in [lambda r: r['evidence'][0].update(locator=''),
                       lambda r: r.update(evidence=[]),
                       lambda r: r.update(unresolved_issues=['Unreconciled EBITDA']),
                       lambda r: r.update(evidence_kind='synthetic')]:
            receipt = copy.deepcopy(self.receipt)
            mutate(receipt)
            self.assertEqual(self.assess([receipt])['records'][0]['status'], 'invalid-or-unresolved')

    def test_rejection_survives_and_later_positive_needs_reconciliation(self):
        rejection = dict(copy.deepcopy(self.receipt), decision='rejected')
        result = self.assess([rejection])
        self.assertEqual(next(row for row in result['gates'] if row['gate'] == 'quality')['status'], 'recorded-negative')
        positive = dict(copy.deepcopy(self.receipt), record_id='R-2')
        result = self.assess([rejection, positive])
        self.assertEqual({row['status'] for row in result['records']}, {'invalid-or-unresolved'})
        self.assertTrue(all('multiple-records-require-reconciliation' in row['issues'] for row in result['records']))

    def test_unknown_or_adjacent_owner_cannot_receive_ir_acceptance(self):
        for name in ['missing-method', 'financials-normalizer']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.assess([dict(self.receipt, package=name)])

    def test_duplicate_record_identifier_and_wrong_domain_schema_reject(self):
        with self.assertRaises(ValueError):
            self.assess([self.receipt, copy.deepcopy(self.receipt)])
        with self.assertRaises(ValueError):
            ir.assess_records(self.snapshot, {'schema_version': 'insurance-review-records/1.0', 'records': []},
                              self.root, self.scope, '2026-11-05')


class WorkflowObservationTests(unittest.TestCase):
    def setUp(self):
        ReviewRecordTests.setUp(self)
        self.snapshot['request_families'] = [{'id': 'R%02d' % number} for number in range(1, 28)]
        self.row = {
            'run_id': 'OBS-1', 'package': 'investment-research-router', 'content_sha256': 'b' * 64,
            'scope': copy.deepcopy(self.scope), 'observed_on': '2026-11-05',
            'evidence_kind': 'synthetic', 'task_family': 'R01', 'condition': 'with-skills',
            'task_id': 'CASE-1', 'output_status': 'partial',
            'measurements': {'elapsed_seconds': 3.5, 'human_review_minutes': None,
                             'rework_minutes': None, 'exception_count': 0,
                             'cost_amount': None, 'cost_currency': None},
            'evidence': copy.deepcopy(self.receipt['evidence']),
        }

    def assess(self, rows=None, scope=None, packet=None):
        if packet is None:
            packet = {'schema_version': 'ir-workflow-observations/1.0',
                      'snapshot_sha256': self.snapshot['snapshot_sha256'],
                      'observations': [self.row] if rows is None else rows}
        return assess_observations(self.snapshot, packet, self.root,
                                   self.scope if scope is None else scope, '2026-11-05')

    def test_missing_packet_does_not_become_zero_cost_or_acceptance(self):
        result = assess_observations(self.snapshot, None, self.root, self.scope, '2026-11-05')
        self.assertEqual(result['status'], 'not-supplied')
        self.assertFalse(result['professional_acceptance_established'])
        self.assertFalse(result['deployment_authorized'])

    def test_synthetic_measurements_preserve_null_and_zero_distinctly(self):
        result = self.assess()
        observed = result['observations'][0]
        self.assertEqual(observed['status'], 'synthetic-observation')
        self.assertEqual(observed['measurements']['exception_count'], 0)
        self.assertIsNone(observed['measurements']['human_review_minutes'])
        self.assertIsNone(observed['measurements']['rework_minutes'])
        self.assertIsNone(observed['measurements']['cost_amount'])
        self.assertFalse(result['professional_acceptance_established'])
        self.assertFalse(result['action_taken'])

    def test_institutional_label_is_still_a_supplied_unverified_assertion(self):
        result = self.assess([dict(self.row, evidence_kind='institutional')])
        self.assertEqual(result['observations'][0]['status'], 'supplied-unverified')
        self.assertEqual(result['institution_acceptance'], 'not-established')

    def test_every_numeric_measure_rejects_negative_nonfinite_boolean_and_text(self):
        fields = ('elapsed_seconds', 'human_review_minutes', 'rework_minutes', 'exception_count', 'cost_amount')
        for field in fields:
            for value in (-1, True, '12', float('nan'), float('inf'), float('-inf')):
                row = copy.deepcopy(self.row)
                row['measurements'][field] = value
                if field == 'cost_amount':
                    row['measurements']['cost_currency'] = 'USD'
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.assess([row])

    def test_exception_count_requires_integer_observation(self):
        row = copy.deepcopy(self.row)
        row['measurements']['exception_count'] = 1.5
        with self.assertRaises(ValueError):
            self.assess([row])

    def test_unbounded_integer_and_floating_scope_fail_with_controlled_errors(self):
        row = copy.deepcopy(self.row)
        row['measurements']['elapsed_seconds'] = 10 ** 1000
        with self.assertRaises(ValueError):
            self.assess([row])
        scope = dict(self.scope, method_version='latest')
        with self.assertRaises(ValueError):
            self.assess([dict(self.row, scope=scope)], scope)

    def test_omitted_measurement_cannot_be_substituted_for_explicit_unknown(self):
        row = copy.deepcopy(self.row)
        del row['measurements']['human_review_minutes']
        with self.assertRaises(ValueError):
            self.assess([row])

    def test_cost_requires_currency_and_amount_together(self):
        for amount, currency in [(2, None), (None, 'USD'), (1, 'usd'), (1, 'US'), (1, '')]:
            row = copy.deepcopy(self.row)
            row['measurements'].update(cost_amount=amount, cost_currency=currency)
            with self.subTest(amount=amount, currency=currency), self.assertRaises(ValueError):
                self.assess([row])

    def test_actual_zero_cost_with_currency_remains_a_measured_zero(self):
        row = copy.deepcopy(self.row)
        row['measurements'].update(cost_amount=0, cost_currency='USD')
        observed = self.assess([row])['observations'][0]
        self.assertEqual(observed['measurements']['cost_amount'], 0)
        self.assertEqual(observed['measurements']['cost_currency'], 'USD')

    def test_case_family_must_be_one_of_all_27_named_families(self):
        for number in range(1, 28):
            result = self.assess([dict(self.row, task_family='R%02d' % number)])
            self.assertEqual(result['observations'][0]['status'], 'synthetic-observation')
        for value in ['R00', 'R28', 'R1', '', None]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.assess([dict(self.row, task_family=value)])

    def test_snapshot_and_package_bindings_cannot_be_reused_after_change(self):
        packet = {'schema_version': 'ir-workflow-observations/1.0', 'snapshot_sha256': 'f' * 64,
                  'observations': [self.row]}
        with self.assertRaises(ValueError):
            self.assess(packet=packet)
        result = self.assess([dict(self.row, content_sha256='e' * 64)])
        self.assertEqual(result['observations'][0]['status'], 'invalid-or-unresolved')

    def test_every_scope_dimension_is_bound_to_measured_case(self):
        for field in ir.SCOPE_FIELDS:
            row = copy.deepcopy(self.row)
            row['scope'][field] = 'different-' + field
            with self.subTest(field=field):
                self.assertEqual(self.assess([row])['observations'][0]['status'], 'invalid-or-unresolved')

    def test_unknown_scope_and_future_observation_stay_unresolved(self):
        scope = dict(self.scope, institution=None)
        row = dict(copy.deepcopy(self.row), scope=scope)
        self.assertEqual(self.assess([row], scope)['observations'][0]['status'], 'invalid-or-unresolved')
        self.assertEqual(self.assess([dict(self.row, observed_on='2026-11-06')])['observations'][0]['status'],
                         'invalid-or-unresolved')

    def test_missing_changed_or_unsafe_evidence_does_not_support_observation(self):
        cases = [[], [{'path': 'review.txt', 'sha256': 'e' * 64, 'locator': 'Entire note'}],
                 [{'path': '../review.txt', 'sha256': self.row['evidence'][0]['sha256'], 'locator': 'Entire note'}]]
        for evidence in cases:
            with self.subTest(evidence=evidence):
                self.assertEqual(self.assess([dict(self.row, evidence=evidence)])['observations'][0]['status'],
                                 'invalid-or-unresolved')

    def test_duplicate_run_identity_unknown_package_and_unrecognized_metrics_reject(self):
        with self.assertRaises(ValueError):
            self.assess([self.row, copy.deepcopy(self.row)])
        with self.assertRaises(ValueError):
            self.assess([dict(self.row, package='unknown-method')])
        row = copy.deepcopy(self.row)
        row['measurements']['invented_uplift'] = 1
        with self.assertRaises(ValueError):
            self.assess([row])

    def test_baseline_and_with_skills_observations_are_not_automatic_uplift(self):
        baseline = dict(copy.deepcopy(self.row), run_id='OBS-baseline', condition='baseline')
        result = self.assess([baseline, self.row])
        self.assertEqual(len(result['observations']), 2)
        self.assertFalse(result['professional_acceptance_established'])
        self.assertNotIn('uplift', result)
        self.assertNotIn('average_cost', result)


if __name__ == '__main__':
    unittest.main()
