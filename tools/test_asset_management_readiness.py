"""AM scope/evidence snapshot tests using disposable minimal portfolios."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import asset_management_readiness_lib as am
import check_asset_management_readiness as cli
from acceptance_core import file_hash, stable_hash


def dump(root, name, value):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, indent=2) + '\n')


def repository(root):
    router = 'skills/asset-management/asset-management-router'
    adjacent = 'skills/investment-research/source-reviewer'
    for path in (router, adjacent):
        p = root / path
        (p / 'scripts').mkdir(parents=True)
        (p / 'SKILL.md').write_text('---\nname: ' + p.name + '\n---\nReview only.\n')
        (p / 'scripts/check.py').write_text("print('PASS')\n")
        dump(root, path + '/evals/evals.json', {'evals': [
            {'id': 'check', 'command': 'python -B scripts/check.py', 'expect_exit': 0, 'expect_contains': ['PASS']},
            {'id': 'behavior', 'type': 'trigger_positive', 'query': 'Review evidence'}]})
    dump(root, 'catalog/skills-catalog.json', {'skills': [
        {'name': 'asset-management-router', 'category': 'Asset Management', 'version': '1'},
        {'name': 'source-reviewer', 'category': 'Investment Research', 'version': '1'},
        {'name': 'unrelated', 'category': 'Other', 'version': '1'}]})
    dump(root, 'catalog/asset-management-migrations.json', {'migrations': [{'new_path': router}, {'new_path': adjacent}]})
    for phase in (2, 3, 4):
        dump(root, f'catalog/asset-management-phase{phase}-capabilities.json', {'new_packages': {}, 'expanded_packages': {}})
    dump(root, 'catalog/asset-management-capabilities.json', {'capabilities': [
        {'name': 'asset-management-router', 'category': 'Asset Management', 'support_status': 'implemented-router'}]})
    for name in am.CONTROL_FILES:
        p = root / name
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('{}\n' if p.suffix == '.json' else 'Synthetic control only\n')


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        repository(self.root)
        self.snapshot = am.portfolio_snapshot(self.root)
        self.selection = {**self.snapshot, 'packages': [self.snapshot['packages'][0]]}
        self.scope = {k: 'SYN-' + k for k in am.SCOPE_FIELDS}
        self.scope.update(currency='USD', audience='internal-review', method_version='v1')
        evidence = self.root / 'evidence.txt'
        evidence.write_text('Synthetic review evidence for testing; not an actual institutional acceptance.\n')
        self.receipt = {'record_id': 'R1', 'package': 'asset-management-router', 'gate': 'quality',
                            'content_sha256': self.selection['packages'][0]['content_sha256'], 'scope': self.scope,
                            'reviewer': {'name': 'Supplied Person', 'role': 'method reviewer', 'authority_basis': 'Supplied mandate'},
                            'reviewed_on': '2026-11-05', 'effective_from': '2026-11-01', 'expires_on': '2026-12-31',
                            'decision': 'accepted', 'rationale': 'Supplied finding', 'evidence_kind': 'institutional',
                            'evidence': [{'path': 'evidence.txt', 'sha256': file_hash(evidence), 'locator': 'entire synthetic note'}],
                            'unresolved_issues': []}

    def assess(self, receipt=None, scope=None):
        return am.assess_records(self.selection, {'schema_version': am.RECORD_SCHEMA, 'records': [receipt or self.receipt]},
                                 self.root, scope or self.scope, '2026-11-05')

    def test_review_population_separate_from_portability(self):
        self.assertEqual(self.snapshot['asset_management_packages'], 1)
        self.assertEqual(self.snapshot['adjacent_packages'], 1)
        self.assertEqual(self.snapshot['acceptance_packages'], ['asset-management-router'])
        with self.assertRaisesRegex(ValueError, 'adjacent'):
            cli.build_dossier(self.root, self.scope, {'schema_version': am.RECORD_SCHEMA, 'records': []}, self.root,
                              '2026-11-05', packages=['source-reviewer'])

    def test_unknown_institution_stays_missing(self):
        _, result, markdown = cli.build_dossier(self.root, dict.fromkeys(am.SCOPE_FIELDS),
            {'schema_version': am.RECORD_SCHEMA, 'records': []}, self.root, '2026-11-05')
        self.assertEqual(len(result['assessment']['gates']), 9)
        self.assertEqual({x['status'] for x in result['assessment']['gates']}, {'not-supplied'})
        self.assertFalse(result['deployment_authorized'])
        self.assertIn('Not supplied', markdown)

    def test_unknown_scope_does_not_turn_receipt_into_acceptance(self):
        scope = dict(self.scope, mandate_id=None)
        receipt = {**self.receipt, 'scope': scope}
        self.assertEqual(self.assess(receipt, scope)['records'][0]['status'], 'invalid-or-unresolved')

    def test_complete_assertions_remain_unverified(self):
        result = self.assess()
        self.assertEqual(result['records'][0]['status'], 'supplied-unverified')
        self.assertEqual(result['acceptance'], 'not-established')
        self.assertFalse(result['deployment_authorized'])

    def test_every_am_scope_dimension_is_bound(self):
        for field in am.SCOPE_FIELDS:
            with self.subTest(field=field):
                record = copy.deepcopy(self.receipt)
                record['scope'][field] = 'DIFFERENT'
                self.assertIn('scope-mismatch', self.assess(record)['records'][0]['issues'])

    def test_floating_method_and_engine_pins_fail(self):
        for field in ('method', 'method_version', 'engine_profile', 'source_profile'):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'pinned'):
                self.assess(scope=dict(self.scope, **{field: 'latest'}))

    def test_changed_package_and_evidence_remain_unresolved(self):
        record = copy.deepcopy(self.receipt)
        record['content_sha256'] = '0' * 64
        record['evidence'][0]['sha256'] = '1' * 64
        self.assertEqual(set(self.assess(record)['records'][0]['issues']), {'package-changed', 'evidence-changed'})

    def test_real_negative_kept_and_duplicate_not_overridden(self):
        record = dict(self.receipt, decision='rejected')
        self.assertEqual(next(x for x in self.assess(record)['gates'] if x['gate'] == 'quality')['status'], 'recorded-negative')
        packet = {'schema_version': am.RECORD_SCHEMA, 'records': [record, dict(self.receipt, record_id='R2')]}
        result = am.assess_records(self.selection, packet, self.root, self.scope, '2026-11-05')
        self.assertEqual({x['status'] for x in result['records']}, {'invalid-or-unresolved'})

    def test_synthetic_never_fills_institution_gate(self):
        self.assertIn('non-institutional-evidence', self.assess(dict(self.receipt, evidence_kind='synthetic'))['records'][0]['issues'])

    def test_manifest_command_and_all_package_bytes_bound(self):
        path = 'skills/asset-management/asset-management-router/evals/evals.json'
        data = json.loads((self.root / path).read_text())
        data['evals'][0]['expect_exit'] = 1
        dump(self.root, path, data)
        self.assertNotEqual(am.portfolio_snapshot(self.root)['snapshot_sha256'], self.snapshot['snapshot_sha256'])

    def test_adjacent_source_changes_bound_unrelated_catalog_is_not(self):
        catalog = json.loads((self.root / 'catalog/skills-catalog.json').read_text())
        catalog['skills'][2]['version'] = 'other'
        dump(self.root, 'catalog/skills-catalog.json', catalog)
        self.assertEqual(am.portfolio_snapshot(self.root)['snapshot_sha256'], self.snapshot['snapshot_sha256'])
        (self.root / 'skills/investment-research/source-reviewer/scripts/check.py').write_text('changed\n')
        self.assertNotEqual(am.portfolio_snapshot(self.root)['snapshot_sha256'], self.snapshot['snapshot_sha256'])

    def test_scope_inventory_drift_rejected(self):
        dump(self.root, 'catalog/asset-management-capabilities.json', {'capabilities': []})
        with self.assertRaisesRegex(ValueError, 'inventory'): am.portfolio_snapshot(self.root)

    def test_duplicate_eval_id_and_boolean_exit_rejected(self):
        with self.assertRaisesRegex(ValueError, 'unique'):
            am.evaluation_contract({'evals': [{'id': 'same'}, {'id': 'same'}]})
        with self.assertRaisesRegex(ValueError, 'integer'):
            am.evaluation_contract({'evals': [{'id': 'one', 'command': 'python scripts/a.py', 'expect_exit': False}]})

    def test_nonexecuted_prompts_are_preserved(self):
        self.assertEqual(len(self.snapshot['packages'][0]['unexecuted_evaluations']), 1)
        self.assertEqual(self.snapshot['packages'][0]['unexecuted_evaluations'][0]['execution_status'], 'not-run')

    def test_old_unbound_software_report_not_accepted(self):
        self.assertEqual(am.assess_portable(self.snapshot, {'passed': True})['status'], 'invalid-or-failed')

    def test_source_drift_during_dossier_fails(self):
        later = dict(self.snapshot, snapshot_sha256='changed')
        with patch.object(cli, 'portfolio_snapshot', side_effect=[self.snapshot, later]), self.assertRaisesRegex(ValueError, 'changed'):
            cli.build_dossier(self.root, self.scope, {'schema_version': am.RECORD_SCHEMA, 'records': []}, self.root, '2026-11-05')

    def test_saved_content_and_no_overwrite(self):
        snapshot, result, markdown = cli.build_dossier(self.root, self.scope,
            {'schema_version': am.RECORD_SCHEMA, 'records': []}, self.root, '2026-11-05')
        destination = self.root / 'dossier'
        cli.save_dossier(destination, snapshot, result, markdown)
        self.assertEqual(json.loads((destination / 'readiness.json').read_text()), result)
        digest = stable_hash(result)
        with self.assertRaises(FileExistsError): cli.save_dossier(destination, snapshot, {}, 'replace')
        self.assertEqual(stable_hash(json.loads((destination / 'readiness.json').read_text())), digest)

    def test_software_summary_and_unexecuted_claims_are_bound(self):
        from run_asset_management_portable import run_portfolio
        report = run_portfolio(self.root, self.snapshot, workers=1)
        self.assertEqual(am.assess_portable(self.snapshot, report)['status'], 'matching-supplied-software-report')
        for field in ('command_count', 'executed_count', 'passed_count', 'failed_count', 'planned_unexecuted_count'):
            altered = copy.deepcopy(report)
            altered[field] += 1
            with self.subTest(field=field):
                self.assertIn('summary-count-mismatch', am.assess_portable(self.snapshot, altered)['issues'])
        altered = copy.deepcopy(report)
        altered['packages'][0]['planned_unexecuted'] = []
        self.assertIn('unexecuted-evaluation-coverage-mismatch', am.assess_portable(self.snapshot, altered)['issues'])
        altered = copy.deepcopy(report)
        altered['packages'][0]['planned_unexecuted'][0]['execution_status'] = 'passed'
        self.assertIn('unexecuted-evaluation-coverage-mismatch', am.assess_portable(self.snapshot, altered)['issues'])

    def test_runtime_screen_and_deployment_claim_not_silent(self):
        from run_asset_management_portable import run_portfolio
        report = run_portfolio(self.root, self.snapshot, workers=1)
        report['packages'][0]['checks'][0]['runtime_failures'] = ['Traceback']
        self.assertIn('runtime-failure-screen-missing-or-failed', am.assess_portable(self.snapshot, report)['issues'])
        report['deployment_authorized'] = True
        self.assertIn('unsupported-authority-claim', am.assess_portable(self.snapshot, report)['issues'])

    def test_explicit_date_required_by_cli(self):
        with self.assertRaises(SystemExit): cli.main(['--output-directory', str(self.root / 'out')])

    def test_rendered_supplied_text_does_not_inject_html(self):
        record = copy.deepcopy(self.receipt)
        record['rationale'] = '<script>alert(1)</script>|misleading\nheading'
        _, _, markdown = cli.build_dossier(self.root, self.scope, {'schema_version': am.RECORD_SCHEMA, 'records': [record]},
                                           self.root, '2026-11-05')
        self.assertNotIn('<script>', markdown)
        self.assertIn('&lt;script&gt;', markdown)


if __name__ == '__main__': unittest.main()
