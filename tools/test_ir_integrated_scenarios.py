#!/usr/bin/env python3
"""Actual canonical scenario math, dependency controls and original reconstruction."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
NAME = 'scenario-sensitivity-generator'
PACKAGES = {'workflow': NAME, 'operating': 'three-statement-model-builder',
            'valuation': 'dcf-modeler', 'credit': 'issuer-credit-researcher',
            'handoff': 'investment-research-router'}


def manifest(package):
    path = package / 'references/package-manifest.json'
    doc = json.loads(path.read_text())
    doc['files'] = {str(p.relative_to(package)): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in sorted(package.rglob('*')) if p.is_file() and p != path
                    and '__pycache__' not in p.parts and p.name != '.DS_Store' and p.suffix != '.pyc'}
    path.write_text(json.dumps(doc, indent=2) + '\n')


class IntegratedScenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix='ir-integrated-test-')
        cls.addClassCleanup(cls.directory.cleanup)
        cls.root = Path(cls.directory.name)
        cls.packages = {}
        for role, name in PACKAGES.items():
            destination = cls.root / 'skills/investment-research' / name
            shutil.copytree(ROOT / 'skills/investment-research' / name, destination,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.DS_Store'))
            # Detached installation binds its copied inventory; drift cases below
            # then mutate files without refreshing this reviewed manifest.
            manifest(destination)
            cls.packages[role] = destination
        (cls.root / 'catalog').mkdir()
        for name in ('investment-research-capabilities.json', 'investment-research-adapters.json'):
            shutil.copyfile(ROOT / 'catalog' / name, cls.root / 'catalog' / name)
        cls.fixture = json.loads((cls.packages['workflow'] / 'evals/files/integrated-input.json').read_text())
        # Each test request explicitly pins this isolated installation. The saved
        # package fixture separately pins the release used by acceptance evidence.
        for role, package in cls.packages.items():
            cls.fixture['expected_package_versions'][role] = re.search(
                r'^  aws-fsi-version:\s*"([^"]+)"', (package / 'SKILL.md').read_text(), re.M)[1]
        scripts = cls.packages['workflow'] / 'scripts'
        saved = {k: sys.modules.pop(k, None) for k in ('analysis_contract', 'native_integrity', 'research_runtime')}
        sys.path.insert(0, str(scripts))
        try:
            spec = importlib.util.spec_from_file_location('_integrated_scenario_tests', scripts / 'integrated_scenarios.py')
            cls.module = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.module)
        finally:
            sys.path.pop(0)
            for key, value in saved.items():
                sys.modules.pop(key, None)
                if value is not None: sys.modules[key] = value
        cls.result = cls.module.compute(copy.deepcopy(cls.fixture), cls.root)

    def request(self):
        return copy.deepcopy(self.fixture)

    def check(self, document):
        return self.module.validate_request(document, self.root)

    def cli(self, args, raw=None):
        proc = subprocess.run([sys.executable, '-B', str(self.packages['workflow'] / 'scripts/integrated_scenarios.py'), *args],
                              input=raw, capture_output=True, text=True,
                              env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}, timeout=90)
        self.assertNotIn('Traceback', proc.stdout + proc.stderr)
        return proc

    def test_actual_operating_and_credit_arithmetic(self):
        base, downside, missing = self.result['runs']
        self.assertEqual(base['native_outputs']['operating']['results']['forecast_rows'][0]['revenue'], 1000 * 1.1)
        first = downside['native_outputs']['operating']['results']['forecast_rows'][0]
        revenue = 1000 * 1.05
        self.assertEqual(first['revenue'], revenue)
        self.assertAlmostEqual(first['ebit'], revenue * (.35 - .25) - 50)
        working_capital = round(revenue / 365 * 45, 6) + round(revenue * .65 / 365 * 60, 6) + revenue * .05 - round(revenue * .65 / 365 * 55, 6) - revenue * .04
        previous_wc = 123.29 + 98.63 + 50 - 90.41 - 40
        expected_ufcf = (revenue * (.35 - .25) - 50) * .75 + 50 - revenue * .06 - (working_capital - previous_wc)
        self.assertAlmostEqual(first['ufcf'], expected_ufcf, places=6)
        credit = downside['credit_sensitivity']['hypothetical_results']
        self.assertEqual(credit['credit_metrics']['reported_ebitda']['gross_leverage_x'], 400 / 80)
        self.assertEqual(credit['credit_metrics']['reported_ebitda']['interest_coverage_x'], 80 / 20)
        self.assertEqual(credit['cash_flow']['free_cash_flow'], 60 - 30)
        self.assertEqual(credit['credit_metrics']['analyst_adjusted_ebitda']['ebitda'], 80 + 10)

    def test_dcf_consumes_exact_native_forecasts_and_independent_discounting(self):
        run = self.result['runs'][1]
        rows = run['native_outputs']['operating']['results']['forecast_rows']
        dcf = run['native_outputs']['valuation']['results']
        terminal = rows[-1]['ufcf'] * 1.02 / (.12 - .02)
        enterprise = sum(row['ufcf'] / 1.12 ** (i + .5) for i, row in enumerate(rows)) + terminal / 1.12 ** len(rows)
        self.assertAlmostEqual(dcf['enterprise_value'], enterprise)
        self.assertAlmostEqual(dcf['equity_value'], enterprise - 50 + 10)
        self.assertAlmostEqual(dcf['value_per_share'], (enterprise - 40) / 10)
        self.assertEqual(run['reviewed_handoff']['adapter_id'], 'forecast-to-dcf')
        self.assertEqual(run['reviewed_handoff']['producer_output_hash'], self.module.canonical_hash(run['native_outputs']['operating']))

    def test_null_credit_remains_unknown_and_independent_metrics_survive(self):
        run = self.result['runs'][2]
        self.assertEqual(run['status'], 'partial')
        credit = run['credit_sensitivity']['hypothetical_results']
        self.assertIsNone(credit['cash_flow']['ffo_to_debt'])
        self.assertEqual(credit['credit_metrics']['reported_ebitda']['gross_leverage_x'], 4)
        self.assertTrue(any('funds_from_operations' in x for x in run['unresolved_issues']))

    def test_credit_shocks_cannot_be_exported_as_reported_native_packets(self):
        for i, run in enumerate(self.result['runs']):
            self.assertNotIn('credit', run['native_outputs'])
            credit = run['credit_sensitivity']
            self.assertFalse(credit['eligible_as_reported_evidence'])
            self.assertFalse(credit['eligible_for_native_handoff'])
            self.assertEqual(credit['effect_basis'], 'hypothetical-reported-period-sensitivity' if i else 'supplied-reported-baseline')
            self.assertNotIn('schema_version', credit)
        self.assertFalse(self.result['live_records_changed'])
        self.assertEqual(self.result['execution'], 'offline-native-computation-only')

    def test_baseline_scenario_model_claim_period_and_method_versions_preserved(self):
        out = self.result; request = self.fixture
        self.assertEqual(out['baseline_hash'], self.module.canonical_hash(request['baseline']))
        self.assertEqual(out['input_hash'], self.module.canonical_hash(request))
        self.assertEqual(out['scenario_set_version'], 'set-v1')
        for branch, model in request['baseline']['models'].items():
            self.assertEqual(out['model_identities'][branch]['model_version'], model['model_version'])
        for change in out['runs'][1]['changes']:
            self.assertEqual(change['claim_version'], 'claim-v2')
            self.assertEqual(change['baseline_claim_version'], 'claim-v1')
            self.assertEqual(change['context'], out['branch_contexts'][change['branch']])
        self.assertEqual(out['runs'][1]['scenario_version'], 'scenario-v1')
        for role, record in out['package_records'].items():
            self.assertEqual(record['package_version'], request['expected_package_versions'][role])

    def test_original_request_not_mutated(self):
        d = self.request(); before = copy.deepcopy(d)
        d['scenarios'] = d['scenarios'][:1]; before = copy.deepcopy(d)
        self.module.compute(d, self.root)
        self.assertEqual(d, before)

    def test_inherited_findings_reach_all_runs_and_native_outputs(self):
        d = self.request(); d['scenarios'] = d['scenarios'][:1]
        d['unresolved_issues'] = ['Independent source-text review still open']
        out = self.module.compute(d, self.root)
        for run in out['runs']:
            self.assertEqual(run['status'], 'partial')
            self.assertIn(d['unresolved_issues'][0], run['unresolved_issues'])
            for native in run['native_outputs'].values():
                self.assertIn(d['unresolved_issues'][0], native['unresolved_issues'])

    def test_zero_credit_cash_flow_is_not_missing(self):
        d = self.request(); d['scenarios'] = [d['scenarios'][1]]
        d['scenarios'][0]['assumptions'][0]['value'] = 0
        out = self.module.compute(d, self.root)['runs'][1]['credit_sensitivity']
        self.assertEqual(out['hypothetical_results']['cash_flow']['ffo_to_debt'], 0)
        self.assertFalse(any('funds_from_operations' in x for x in out['unresolved_issues']))

    def test_changed_debt_never_invents_reconciliation(self):
        d = self.request(); d['scenarios'] = d['scenarios'][:1]
        row = copy.deepcopy(d['drivers'][3]); row['driver_id'] = 'debt'; row['mappings'][0].update(field='gross_debt', baseline_value=400)
        d['drivers'].append(row); assumption = copy.deepcopy(d['scenarios'][0]['assumptions'][-1]); assumption.update(driver_id='debt', value=500)
        d['scenarios'][0]['assumptions'] = [assumption]
        run = self.module.compute(d, self.root)['runs'][1]
        self.assertEqual(run['status'], 'partial')
        self.assertIsNone(run['credit_sensitivity']['hypothetical_results']['credit_metrics']['reported_ebitda']['gross_leverage_x'])
        self.assertTrue(any('does not equal reported gross debt' in x for x in run['unresolved_issues']))

    def test_duplicate_scenario_or_baseline_identity_rejects(self):
        for value in ('base', self.fixture['scenarios'][0]['scenario_id']):
            d = self.request(); d['scenarios'][1]['scenario_id'] = value
            with self.assertRaisesRegex(ValueError, 'duplicate scenario'): self.check(d)

    def test_duplicate_or_unknown_driver_rejects(self):
        for value in ('growth', 'unknown'):
            d = self.request(); d['scenarios'][0]['assumptions'][1]['driver_id'] = value
            with self.assertRaisesRegex(ValueError, 'unknown/duplicate'): self.check(d)

    def test_overlapping_target_rejects(self):
        d = self.request(); d['drivers'][1]['mappings'] = copy.deepcopy(d['drivers'][0]['mappings'])
        with self.assertRaisesRegex(ValueError, 'overlapping'): self.check(d)

    def test_forbidden_date_source_or_ledger_override_rejects(self):
        for field in ('as_of', 'sources', 'debt_reconciliation', 'forecast_rows', '../scripts/engine'):
            d = self.request(); d['drivers'][0]['mappings'][0]['field'] = field
            with self.assertRaisesRegex(ValueError, 'unsupported driver'): self.check(d)

    def test_period_basis_and_implied_forecast_to_credit_mapping_reject(self):
        d = self.request(); d['drivers'][0]['mappings'][0]['context']['period']['end'] = '2030-12-31'
        with self.assertRaisesRegex(ValueError, 'period/basis'): self.check(d)
        d = self.request(); d['drivers'][0]['mappings'].append(d['drivers'][3]['mappings'][0]); d['drivers'].pop(3)
        with self.assertRaisesRegex(ValueError, 'cross-period/basis'): self.check(d)

    def test_context_or_source_version_drift_rejects(self):
        for key, value in (('audience', 'external-client'), ('as_of', '2026-10-21')):
            d = self.request(); d['baseline']['models']['credit']['input'][key] = value
            with self.assertRaises(ValueError): self.check(d)
        d = self.request(); d['baseline']['models']['valuation']['input']['sources'][0]['version'] = 'new'
        with self.assertRaisesRegex(ValueError, 'context differs'): self.check(d)

    def test_ineligible_source_rejects_before_release(self):
        d = self.request(); d['sources'][0]['permission_status'] = 'denied'
        with self.assertRaises(ValueError): self.module.compute(d, self.root)

    def test_unbound_assumption_and_missing_claim_version_reject(self):
        d = self.request(); d['scenarios'][0]['assumptions'][0]['evidence_refs'] = []
        with self.assertRaisesRegex(ValueError, 'evidence required'): self.check(d)
        d = self.request(); del d['drivers'][0]['claim_version']
        with self.assertRaisesRegex(ValueError, 'claim_version'): self.check(d)

    def test_baseline_value_drift_and_boolean_override_reject(self):
        d = self.request(); d['drivers'][0]['mappings'][0]['baseline_value'] = .3
        with self.assertRaisesRegex(ValueError, 'baseline value'): self.check(d)
        d = self.request(); d['scenarios'][0]['assumptions'][0]['value'] = True
        with self.assertRaisesRegex(ValueError, 'finite JSON number'): self.check(d)

    def test_populated_dcf_forecasts_reject_instead_of_overwriting(self):
        d = self.request(); d['baseline']['models']['valuation']['input']['forecast_rows'] = [{'year': 2026}]
        with self.assertRaisesRegex(ValueError, 'explicitly empty'): self.check(d)

    def test_native_version_pin_drift_rejects(self):
        for role in PACKAGES:
            d = self.request(); d['expected_package_versions'][role] = '999.0.0'
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, 'expected package version differs'):
                self.check(d)

    def test_modified_or_extra_native_file_rejects(self):
        package = self.packages['credit']; path = package / 'scripts/domain.py'; original = path.read_bytes()
        try:
            path.write_bytes(original + b'\n# changed\n')
            with self.assertRaisesRegex(ValueError, 'manifest drift'): self.check(self.request())
        finally: path.write_bytes(original)
        extra = package / 'scripts/unreviewed.py'
        try:
            extra.write_text('pass\n')
            with self.assertRaisesRegex(ValueError, 'manifest drift'): self.check(self.request())
        finally: extra.unlink()

    def test_future_credit_reported_period_rejects_public_input_and_compute(self):
        d = self.request(); d['scenarios'] = d['scenarios'][:1]
        credit = d['baseline']['models']['credit']['input']; credit['financials']['period']['end'] = '2030-09-30'
        for driver in d['drivers']:
            for mapping in driver['mappings']:
                if mapping['branch'] == 'credit': mapping['context']['period']['end'] = '2030-09-30'
        path = self.root / 'future.json'; path.write_text(json.dumps(d))
        for args in ([str(path)], ['--validate-input', str(path)]):
            result = self.cli([*args, '--library-root', str(self.root)])
            self.assertEqual(result.returncode, 1)
            self.assertIn('reported period', result.stdout + result.stderr)

    def test_native_timeout_is_controlled(self):
        with patch.object(self.module.subprocess, 'run', side_effect=subprocess.TimeoutExpired('native', 30)):
            with self.assertRaisesRegex(ValueError, 'timed out'):
                self.module.native(self.packages['operating'], self.fixture['baseline']['models']['operating']['input'])

    def test_output_reconstruction_rejects_mutations_and_wrong_original(self):
        original = self.root / 'original.json'; original.write_text(json.dumps(self.fixture))
        path = self.root / 'output.json'; path.write_text(json.dumps(self.result))
        args = ['--validate-output', str(path), '--input', str(original), '--library-root', str(self.root)]
        self.assertEqual(self.cli(args).returncode, 0)
        changed = copy.deepcopy(self.result); changed['runs'][1]['credit_sensitivity']['eligible_as_reported_evidence'] = True
        path.write_text(json.dumps(changed)); self.assertEqual(self.cli(args).returncode, 1)
        path.write_text(json.dumps(self.result)); wrong = self.request(); wrong['scenario_set_version'] = 'changed'
        original.write_text(json.dumps(wrong)); self.assertEqual(self.cli(args).returncode, 1)

    def test_missing_dependencies_and_detached_original_reject_cleanly(self):
        path = self.root / 'input.json'; path.write_text(json.dumps(self.fixture))
        self.assertIn('explicit --library-root', self.cli([str(path)]).stderr)
        empty = self.root / 'empty'; empty.mkdir(exist_ok=True)
        self.assertIn('required installed package unavailable', self.cli([str(path), '--library-root', str(empty)]).stderr)
        result = self.cli(['--validate-output', str(path), '--library-root', str(self.root)])
        self.assertIn('detached --input ORIGINAL', result.stderr)

    def test_duplicate_json_keys_reject_cleanly(self):
        path = self.root / 'duplicate.json'; path.write_text('{"schema_version":"a","schema_version":"b"}')
        result = self.cli([str(path), '--library-root', str(self.root)])
        self.assertEqual(result.returncode, 1); self.assertIn('duplicate JSON object key', result.stderr)


if __name__ == '__main__':
    unittest.main()
