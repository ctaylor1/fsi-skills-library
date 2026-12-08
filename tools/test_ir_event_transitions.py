#!/usr/bin/env python3
"""Independent arithmetic and adverse-original tests for fixed event transitions."""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
ROUTER = 'investment-research-router'
SKILLS = {'event': 'corporate-event-impact-reviewer', 'credit': 'issuer-credit-researcher',
          'surveillance': 'issuer-credit-surveillance-reviewer', 'thesis': 'investment-thesis-developer'}


def h(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


class EventTransitions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='ir-event-transitions-')
        cls.root = Path(cls.temp.name) / 'library'
        cls.root.mkdir()
        cls.addClassCleanup(cls.temp.cleanup)
        for name in [ROUTER, *SKILLS.values(), 'financial-model-update-preparer', 'dcf-modeler', 'three-statement-model-builder']:
            shutil.copytree(ROOT / 'skills/investment-research' / name, cls.root / 'skills/investment-research' / name,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.DS_Store'))
        (cls.root / 'catalog').mkdir()
        for name in ('investment-research-capabilities.json', 'investment-research-adapters.json'):
            shutil.copyfile(ROOT / 'catalog' / name, cls.root / 'catalog' / name)
        cls.package = cls.root / 'skills/investment-research' / ROUTER
        manifest = cls.package / 'references/package-manifest.json'
        saved = json.loads(manifest.read_text())
        saved['files'] = {str(p.relative_to(cls.package)): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in sorted(cls.package.rglob('*')) if p.is_file() and p != manifest}
        manifest.write_text(json.dumps(saved, indent=2) + '\n')
        cls.command = cls.package / 'scripts/review_event_transition.py'
        cls.env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}

    def fixture(self, completed=False):
        suffix = 'completed' if completed else 'announced'
        return json.loads((self.package / f'evals/files/event-transition-{suffix}.json').read_text())

    def run_cli(self, payload, original=None, *, live_command=False, library=True, extra=(), raw=None):
        with tempfile.TemporaryDirectory(prefix='ir-event-command-') as tmp:
            path = Path(tmp) / 'request.json'; path.write_text(raw if raw is not None else json.dumps(payload))
            command = ROOT / 'skills/investment-research' / ROUTER / 'scripts/review_event_transition.py' if live_command else self.command
            args = [sys.executable, '-B', str(command), str(path)]
            if library: args += ['--library-root', str(self.root)]
            if original is not None:
                source = Path(tmp) / 'original.json'; source.write_text(json.dumps(original)); args += ['--input', str(source)]
            result = subprocess.run(args + list(extra), capture_output=True, text=True, env=self.env)
            self.assertNotIn('Traceback', result.stdout + result.stderr)
            return result

    def compute(self, payload):
        result = self.run_cli(payload)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def rejected(self, payload, phrase=None):
        result = self.run_cli(payload)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertNotIn('"candidate_versions"', result.stdout)
        if phrase: self.assertIn(phrase, result.stdout + result.stderr)

    def native(self, role, doc):
        path = self.root / 'skills/investment-research' / SKILLS.get(role, role) / 'scripts/calculate_or_transform.py'
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'input.json'; f.write_text(json.dumps(doc))
            r = subprocess.run([sys.executable, '-B', str(path), str(f)], capture_output=True, text=True, env=self.env)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            return json.loads(r.stdout)

    def refresh(self, d, role, prior=False):
        prefix = 'prior' if prior else 'candidate'
        d[role][prefix + '_output'] = self.native(role, d[role][prefix + '_input'])
        if prior:
            d[role]['observed_current'].update(input_hash=h(d[role]['prior_input']), output_hash=h(d[role]['prior_output']))

    def load_module(self):
        names = ('event_transitions', 'analysis_contract', 'native_integrity', 'research_runtime', 'reviewed_handoffs')
        saved = {key: sys.modules.pop(key, None) for key in names}
        sys.path.insert(0, str(self.package / 'scripts'))
        try:
            spec = importlib.util.spec_from_file_location('_event_transition_test', self.package / 'scripts/event_transitions.py')
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            return module
        finally:
            sys.path.pop(0)
            for key, value in saved.items():
                sys.modules.pop(key, None)
                if value is not None: sys.modules[key] = value

    def ledger_row(self, d, event_id=None, transition_id=None):
        return {'event_id': event_id or d['associations']['event_id'], 'transition_id': transition_id or d['transition_id'],
                'request_hash': h(d), 'previous_ledger_hash': h([]), 'state': 'candidate-produced',
                'event_status': d['event']['input']['event']['status'], 'event_revision': 1,
                'event_type': d['event']['input']['event']['type'], 'event_input_hash': h(d['event']['input']),
                'event_output_hash': h(d['event']['output']),
                'candidate_versions': {role: {'artifact_id': d[role]['artifact_id'], 'version': d[role]['candidate_version'],
                                            'input_hash': h(d[role]['candidate_input']), 'output_hash': h(d[role]['candidate_output'])}
                                       for role in ('credit', 'surveillance', 'thesis')}}

    def test_completed_financial_transition_and_immutable_history(self):
        d = self.fixture(True); original = copy.deepcopy(d)
        out = self.compute(d)
        credit = out['candidate_versions']['credit']['candidate_output']['results']
        surveillance = out['candidate_versions']['surveillance']['candidate_output']['results']
        thesis = out['candidate_versions']['thesis']['candidate_output']['results']
        self.assertEqual(credit['credit_metrics']['reported_ebitda']['net_leverage_x'], (400 + 80 + 30 - (50 - 25 + 10)) / 100)
        self.assertEqual(surveillance['period_metrics']['current']['net_leverage_x'], 4.75)
        self.assertEqual(surveillance['metric_changes']['net_leverage_x'], 1.25)
        self.assertTrue(thesis['falsifiers'][0]['triggered'])
        self.assertEqual(thesis['review_state'], 'revisit-thesis')
        self.assertEqual(out['effect_mode'], 'observed-stock-reconciled')
        self.assertEqual(d, original)
        self.assertEqual(len(out['processed_events']), 1)
        self.assertEqual(out['processed_events'][0]['request_hash'], h(d))
        self.assertFalse(out['action_taken']); self.assertFalse(out['live_records_changed'])
        self.assertEqual(self.run_cli(out, d).returncode, 0)

    def test_announced_event_remains_conditional_without_reported_metric_replacement(self):
        d = self.fixture(); out = self.compute(d)
        for role in ('credit', 'surveillance'):
            record = out['candidate_versions'][role]
            key = 'financials' if role == 'credit' else 'current'
            self.assertEqual(record['candidate_input'][key], d[role]['prior_input'][key])
        thesis = out['candidate_versions']['thesis']['candidate_output']['results']
        self.assertEqual(thesis['variant_expectations'][-1]['analyst'], 475)
        self.assertIsNone(thesis['variant_expectations'][-1]['consensus'])
        self.assertIsNone(thesis['variant_expectations'][-1]['analyst_minus_consensus'])
        self.assertEqual(thesis['falsifiers'][0]['observed'], 3.5)
        self.assertEqual(thesis['catalysts'][-1]['status'], 'pending')
        self.assertEqual(out['effect_mode'], 'conditional-review-trigger')
        self.assertEqual(self.run_cli(out, d).returncode, 0)

    def test_output_mutation_rejected_against_separate_original(self):
        d = self.fixture(True); out = self.compute(d)
        out['candidate_versions']['thesis']['candidate_output']['results']['review_state'] = 'approved'
        self.assertEqual(self.run_cli(out, d).returncode, 1)

    def test_output_without_original_cannot_reenter_as_workflow(self):
        self.rejected(self.compute(self.fixture()), 'exact fields')

    def test_changed_original_rejects_previously_valid_output(self):
        d = self.fixture(); out = self.compute(d); d['transition_id'] = 'DIFFERENT'
        self.assertEqual(self.run_cli(out, d).returncode, 1)

    def test_exact_replay_and_conflicting_event_id_reject_before_native_execution(self):
        d = self.fixture(); module = self.load_module()
        d['processed_events'] = [self.ledger_row(d, transition_id='EARLIER')]
        d['observed_ledger_hash'] = h(d['processed_events'])
        with mock.patch.object(module, 'native') as native:
            with self.assertRaisesRegex(ValueError, 'already processed'): module.transition(d, self.root)
            native.assert_not_called()

    def test_ledger_chain_tampering_rejected(self):
        d = self.fixture(); row = self.ledger_row(d, 'EARLIER', 'EARLIER-T'); row['previous_ledger_hash'] = 'b' * 64; d['processed_events'] = [row]
        d['observed_ledger_hash'] = h(d['processed_events']); self.rejected(d, 'chain mismatch')

    def test_duplicate_ledger_ids_cannot_mask_cycles(self):
        d = self.fixture(); first = self.ledger_row(d, 'OLD', 'OLD-T')
        second = {**first, 'previous_ledger_hash': h([first])}
        d['processed_events'] = [first, second]; d['observed_ledger_hash'] = h(d['processed_events']); self.rejected(d, 'duplicate/cyclic')

    def test_stale_ledger_observation_rejected(self):
        d = self.fixture(); d['observed_ledger_hash'] = 'a' * 64; self.rejected(d, 'stale observed ledger')

    def test_interrupted_request_cannot_release_candidate(self):
        d = self.fixture(); d['execution_state'] = 'interrupted'; self.rejected(d, 'interrupted')

    def test_missing_required_stage_rejected(self):
        d = self.fixture(); del d['credit']; self.rejected(d, 'exact fields')

    def test_arbitrary_dependency_graph_rejected(self):
        d = self.fixture(); d['depends_on'] = ['thesis', 'event']; self.rejected(d, 'exact fields')

    def test_stale_observed_base_version_rejected(self):
        d = self.fixture(); d['thesis']['observed_current']['version'] = 'v0'; self.rejected(d, 'stale observed current')

    def test_stale_native_package_version_rejected(self):
        d = self.fixture(); d['credit']['package_version'] = '0.1.0'; self.rejected(d, 'package version differs')

    def test_manifest_pin_mismatch_rejected(self):
        d = self.fixture(); d['credit']['manifest_hash'] = 'a' * 64; self.rejected(d, 'manifest pin differs')

    def test_mutated_original_cannot_keep_old_native_output(self):
        d = self.fixture(); d['event']['input']['event']['terms']['debt_funding'] += 10; self.rejected(d)

    def test_denied_event_evidence_rejected(self):
        d = self.fixture(); d['event']['input']['sources'][-1]['permission_status'] = 'denied'; self.rejected(d, 'ineligible evidence')

    def test_current_cutoff_mismatch_rejected(self):
        d = self.fixture(); d['thesis']['candidate_input']['knowledge_cutoff'] = '2026-10-21T22:00:00Z'; self.rejected(d, 'context mismatch')

    def test_previous_artifact_cannot_move_backwards_in_time(self):
        d = self.fixture(); d['thesis']['prior_input']['as_of'] = '2026-10-21'; self.refresh(d, 'thesis', prior=True); self.rejected(d, 'chronology')

    def test_source_version_collision_rejected(self):
        d = self.fixture(); d['credit']['candidate_input']['sources'][0]['version'] = 'revised-in-place'; self.refresh(d, 'credit'); self.rejected(d, 'previous source/version')

    def test_inherited_native_issues_cannot_be_erased(self):
        d = self.fixture(); d['credit']['prior_input']['unresolved_issues'] = ['unresolved historical debt review']; self.refresh(d, 'credit', prior=True); self.rejected(d, 'inherited unresolved')

    def test_announced_bridge_cannot_be_reported_credit_cash(self):
        d = self.fixture(); d['credit']['candidate_input']['financials']['unrestricted_cash'] = 35; self.refresh(d, 'credit'); self.rejected(d, 'conditional event cannot replace reported')

    def test_announced_event_cannot_become_observed_thesis_falsifier(self):
        d = self.fixture(); d['thesis']['candidate_input']['falsifiers'][0]['observed'] = 4.75; self.refresh(d, 'thesis'); self.rejected(d, 'conditional event cannot create observed')

    def test_completed_stock_needs_exact_observed_financial_source(self):
        d = self.fixture(True); d['associations']['observed_stock_bindings'][0]['source_id'] = 'event-source'; self.rejected(d, 'financial_statement source')

    def test_completed_stock_locators_and_versions_are_bound(self):
        for key, value in [('source_version', 'invented'), ('locator', 'invented')]:
            with self.subTest(key=key):
                d = self.fixture(True); d['associations']['observed_stock_bindings'][0][key] = value; self.rejected(d, 'observed stock')

    def test_completed_credit_to_surveillance_disagreement_rejected(self):
        d = self.fixture(True); d['surveillance']['candidate_input']['current']['unrestricted_cash'] = 36; self.refresh(d, 'surveillance'); self.rejected(d, 'credit-to-surveillance current mismatch')

    def test_thesis_numeric_observation_cannot_diverge_from_surveillance(self):
        d = self.fixture(True); d['thesis']['candidate_input']['falsifiers'][0]['observed'] = 5; self.refresh(d, 'thesis'); self.rejected(d, 'thesis observation differs')

    def test_review_after_cutoff_rejected(self):
        d = self.fixture(); d['associations']['review']['reviewed_at'] = '2026-10-21T01:00:00Z'; self.rejected(d, 'review after cutoff')

    def test_review_event_identity_required(self):
        d = self.fixture(); d['associations']['event_id'] = 'DIFFERENT'; self.rejected(d, 'event ID differs')

    def test_extra_manifest_file_rejected(self):
        extra = self.root / 'skills/investment-research/issuer-credit-researcher/unrecorded.txt'
        try:
            extra.write_text('unrecorded'); self.rejected(self.fixture(), 'inventory differs')
        finally: extra.unlink()

    def test_foreign_executable_cannot_use_a_different_verified_router(self):
        r = self.run_cli(self.fixture(), live_command=True)
        self.assertEqual(r.returncode, 1); self.assertIn('executing event workflow', r.stdout + r.stderr)

    def test_midrun_package_change_rejects_before_ledger_release(self):
        module = self.load_module(); original = module.package; calls = {}
        path = self.root / 'skills/investment-research/corporate-event-impact-reviewer/CHANGELOG.md'; content = path.read_bytes()
        def changing(root, name):
            calls[name] = calls.get(name, 0) + 1
            if name == SKILLS['event'] and calls[name] == 2: path.write_bytes(content + b'\nchanged midrun\n')
            return original(root, name)
        try:
            with mock.patch.object(module, 'package', side_effect=changing):
                with self.assertRaisesRegex(ValueError, 'manifest drift'): module.transition(self.fixture(), self.root)
        finally: path.write_bytes(content)

    def test_strict_json_and_missing_library_fail_cleanly(self):
        for raw in ('{"x":1,"x":2}', '{"x":NaN}', '{broken'):
            with self.subTest(raw=raw):
                r = self.run_cli(None, raw=raw); self.assertEqual(r.returncode, 1)
        r = self.run_cli(self.fixture(), library=False); self.assertEqual(r.returncode, 1); self.assertIn('installed full library required', r.stderr)

    def test_portable_request_check_does_not_claim_native_execution(self):
        r = self.run_cli(self.fixture(), library=False, extra=('--check-request',))
        self.assertEqual(r.returncode, 0); self.assertIn('native execution not performed', r.stdout)

    def test_unreconciled_credit_source_block_cannot_publish_surveillance_metrics(self):
        d = self.fixture(True)
        d['credit']['candidate_input']['debt_reconciliation']['source_binding']['locator'] = 'invented-block'
        self.refresh(d, 'credit')
        self.assertIsNone(d['credit']['candidate_output']['results']['credit_metrics']['reported_ebitda']['net_leverage_x'])
        for role in ('surveillance', 'thesis'):
            d[role]['candidate_input']['unresolved_issues'] = sorted(set(d[role]['candidate_input']['unresolved_issues'] + d['credit']['candidate_output']['unresolved_issues']))
            self.refresh(d, role)
        self.assertEqual(d['surveillance']['candidate_output']['results']['period_metrics']['current']['net_leverage_x'], 4.75)
        self.rejected(d, 'reconciled issuer-credit leverage required')

    def model_fixture(self):
        return json.loads((self.package / 'evals/files/event-transition-completed-dcf.json').read_text())

    def test_completed_dcf_uses_actual_preparer_and_native_adapter(self):
        d = self.model_fixture(); out = self.compute(d)
        handoff = out['model_handoffs'][0]['native_handoff']; result = handoff['receiver_output']['results']
        old = d['model_updates'][0]['prior_model_output']['results']
        # Unchanged forecasts/discounting preserve enterprise value. The observed
        # debt/cash changes reduce equity by110+15; new shares are40+5.
        self.assertEqual(result['enterprise_value'], old['enterprise_value'])
        cash_flows = (56.102466, 60.859246, 66.180172)
        expected_ev = sum(cash / 1.1 ** (index + .5) for index, cash in enumerate(cash_flows)) + cash_flows[-1] * 1.02 / .08 / 1.1 ** 3
        self.assertAlmostEqual(result['enterprise_value'], expected_ev, places=10)
        self.assertAlmostEqual(old['equity_value'] - result['equity_value'], 125)
        self.assertAlmostEqual(result['equity_value'], result['enterprise_value'] - 510 + 35)
        self.assertAlmostEqual(result['value_per_share'], result['equity_value'] / 45)
        self.assertEqual(handoff['receiver_input']['forecast_rows'], d['model_updates'][0]['proposal']['input']['original_model']['forecast_rows'])
        self.assertEqual(self.run_cli(out, d).returncode, 0)

    def test_announced_event_cannot_modify_dcf_reported_stocks(self):
        d = self.fixture(); d['model_updates'] = self.model_fixture()['model_updates']
        self.rejected(d, 'conditional event cannot alter model reported stock fields')

    def test_model_stock_definition_review_is_required(self):
        d = self.model_fixture(); d['model_updates'][0]['stock_scope_review']['cash_scope_equal'] = False
        self.rejected(d, 'definition equality')

    def test_model_expected_package_pin_is_checked(self):
        d = self.model_fixture(); d['model_updates'][0]['package_version'] = '999.0.0'
        self.rejected(d, 'package version differs')

    def test_original_model_output_is_validated_separately(self):
        d = self.model_fixture(); d['model_updates'][0]['prior_model_output']['results']['enterprise_value'] += 1
        self.rejected(d, 'native dcf-modeler/validate_output.py rejected')

    def test_model_candidate_output_cannot_be_invented(self):
        d = self.model_fixture(); d['model_updates'][0]['receiver_output']['results']['value_per_share'] += 1
        self.rejected(d, 'separately supplied model output differs')

    def test_duplicate_model_stage_rejected(self):
        d = self.model_fixture(); d['model_updates'].append(copy.deepcopy(d['model_updates'][0]))
        self.rejected(d, 'at most one')

    def test_incomplete_model_stock_update_cannot_leave_changed_shares_stale(self):
        d = self.model_fixture(); model = d['model_updates'][0]; proposal = model['proposal']['input']
        proposal['patches'] = [p for p in proposal['patches'] if p['path'] != '/diluted_shares']
        proposal['required_update_paths'] = [p['path'] for p in proposal['patches']]
        model['proposal']['output'] = self.native('financial-model-update-preparer', proposal)
        model['receiver_input'] = model['proposal']['output']['results']['candidate_input']
        model['receiver_output'] = self.native('dcf-modeler', model['receiver_input'])
        self.rejected(d, 'every changed event stock field')

    def test_mixed_native_surveillance_periods_are_rejected(self):
        d = self.fixture(True); d['surveillance']['candidate_input']['current']['period']['start'] = '2026-07-01'
        self.rejected(d, 'period duration differs')

    def refresh_event_associations(self, d):
        module = self.load_module(); event = d['event']; e = event['input']['event']; assoc = d['associations']
        event['output'] = self.native('event', event['input']); message = module.trigger(event)
        refs = copy.deepcopy(e['evidence_refs']); completion = e['status'] == 'completed'
        inherited = list(event['output']['unresolved_issues'])
        for role in ('credit', 'surveillance', 'thesis'):
            row = d[role]; new = row['candidate_input']
            for key in ('sources', 'evidence_refs'):
                new[key] = copy.deepcopy(event['input'][key])
            if role == 'credit':
                for r in new['risk_observations']:
                    if r['risk_id'] == assoc['credit_risk_id']: r.update(observation=message, evidence_refs=copy.deepcopy(refs))
            elif role == 'surveillance':
                for r in new['events']:
                    if r['text'].startswith('Event ' + e['event_id'] + ';'): r.update(text=message, evidence_refs=copy.deepcopy(refs))
            else:
                for r in new['catalysts']:
                    if r['catalyst_id'] == assoc['thesis_catalyst_id']: r.update(expected_on=e['effective_date'], status='occurred' if completion else 'pending', mechanism=message, evidence_refs=copy.deepcopy(refs))
                for r in new['variant_expectations']:
                    if r['variant_id'] == assoc['thesis_variant_id']: r.update(period_id=e['effective_date'], mechanism=message, evidence_refs=copy.deepcopy(refs))
            new['unresolved_issues'] = sorted(set(inherited + row['prior_output']['unresolved_issues']))
            self.refresh(d, role)
            inherited += row['candidate_output']['unresolved_issues']

    def sequential_requests(self):
        initial = self.fixture(); initial['event']['input']['event'].update(effective_date='2026-10-01', announcement_date='2026-09-20')
        self.refresh_event_associations(initial)
        pending = self.compute(initial)
        complete = copy.deepcopy(initial)
        complete.update(event_revision=2, transition_id='T-E-ACQ-1-COMPLETED', processed_events=copy.deepcopy(pending['processed_events']),
                        observed_ledger_hash=h(pending['processed_events']), prior_transition={'input': initial, 'output': pending})
        event = complete['event']['input']; new_source = copy.deepcopy(event['sources'][-1])
        new_source.update(source_id='event-source-completed', version='event-v2', known_at='2026-10-20T20:00:00Z', locator='supplied completed acquisition record')
        event_ref = {'source_id': new_source['source_id'], 'locator': new_source['locator']}
        event['sources'].append(new_source); event['evidence_refs'].append(event_ref)
        financial_source = copy.deepcopy(event['sources'][0])
        financial_source.update(source_id='synthetic-completed-financials', version='fixture-v2', known_at='2026-10-20T20:00:00Z', locator='fixture:completed-financials')
        financial_ref = {'source_id': financial_source['source_id'], 'locator': financial_source['locator']}
        event['sources'].append(financial_source); event['evidence_refs'].append(financial_ref)
        event['event'].update(status='completed', scenario_label=None, known_at='2026-10-20T20:00:00Z', evidence_refs=[event_ref])
        complete['associations']['review'].update(reviewed_at='2026-10-20T21:00:00Z', evidence_refs=[event_ref])
        for role in ('credit', 'surveillance', 'thesis'):
            row = complete[role]; produced = pending['candidate_versions'][role]
            row['prior_input'] = copy.deepcopy(produced['candidate_input']); row['prior_output'] = copy.deepcopy(produced['candidate_output'])
            row['base_version'] = produced['candidate_version']; row['candidate_version'] = 'v3'
            row['candidate_input'] = copy.deepcopy(row['prior_input']); row['candidate_input']['request_id'] += '-completed'
            row['observed_current'] = {'version': row['base_version'], 'input_hash': h(row['prior_input']), 'output_hash': h(row['prior_output'])}
        credit = complete['credit']['candidate_input']
        def new_financials(value):
            if isinstance(value, dict):
                if 'period' in value: value['period']['end'] = '2026-10-01'
                if 'evidence_refs' in value: value['evidence_refs'] = [copy.deepcopy(financial_ref)]
                if 'source_binding' in value:
                    value['source_binding'].update(source_id=financial_source['source_id'], version=financial_source['version'], known_at=financial_source['known_at'], locator=financial_source['locator'])
                for item in value.values(): new_financials(item)
            elif isinstance(value, list):
                for item in value: new_financials(item)
        for key in ('financials', 'instruments', 'ebitda_adjustments', 'ebitda_adjustment_events', 'debt_reconciliation'): new_financials(credit[key])
        credit['financials'].update(gross_debt=510, unrestricted_cash=35); credit['instruments'][0]['principal'] = 510
        surveillance = complete['surveillance']['candidate_input']
        surveillance['prior'] = copy.deepcopy(surveillance['current']); surveillance['current'].update(gross_debt=510, unrestricted_cash=35, evidence_refs=[financial_ref]); surveillance['current']['period']['end'] = '2026-10-01'
        thesis = complete['thesis']['candidate_input']; thesis['variant_expectations'] = [v for v in thesis['variant_expectations'] if v['variant_id'] != complete['associations']['thesis_variant_id']]
        thesis['falsifiers'][0].update(observed=4.75, observed_on='2026-10-01', period_id='2026-10-01', evidence_refs=[financial_ref])
        for field in ('cash', 'debt'):
            complete['associations']['observed_stock_bindings'].append({'state': 'after', 'field': field, 'period_end': '2026-10-01', 'source_id': financial_source['source_id'], 'source_version': financial_source['version'], 'locator': financial_source['locator']})
        self.refresh_event_associations(complete)
        return initial, pending, complete

    def test_same_economic_event_advances_once_from_announced_to_completed(self):
        initial, pending, complete = self.sequential_requests(); before = copy.deepcopy(pending)
        out = self.compute(complete)
        self.assertEqual([r['event_status'] for r in out['processed_events']], ['announced', 'completed'])
        self.assertEqual([r['event_revision'] for r in out['processed_events']], [1, 2])
        self.assertEqual(len({r['event_id'] for r in out['processed_events']}), 1)
        self.assertEqual(out['prior_transition_hash'], h(pending)); self.assertEqual(pending, before)
        for role in ('credit', 'surveillance', 'thesis'):
            self.assertEqual(out['candidate_versions'][role]['previous_input_hash'], h(pending['candidate_versions'][role]['candidate_input']))
        thesis = out['candidate_versions']['thesis']['candidate_output']['results']
        self.assertEqual(thesis['catalysts'][-1]['status'], 'occurred')
        self.assertEqual(len(thesis['catalysts']), len(pending['candidate_versions']['thesis']['candidate_output']['results']['catalysts']))
        self.assertEqual(thesis['falsifiers'][0]['observed'], 4.75); self.assertTrue(thesis['falsifiers'][0]['triggered'])
        self.assertFalse(any(v['variant_id'] == 'V-E-ACQ-1' for v in thesis['variant_expectations']))
        self.assertTrue(set(pending['unresolved_issues']) <= set(out['unresolved_issues']))
        self.assertEqual(self.run_cli(out, complete).returncode, 0)

    def test_completed_event_replay_and_status_regression_reject_before_native(self):
        _, _, complete = self.sequential_requests(); out = self.compute(complete)
        complete['processed_events'] = out['processed_events']; complete['observed_ledger_hash'] = h(out['processed_events'])
        module = self.load_module()
        with mock.patch.object(module, 'native') as native:
            with self.assertRaisesRegex(ValueError, 'already processed'): module.transition(complete, self.root)
            native.assert_not_called()
        complete['transition_id'] = 'ANOTHER'; complete['event']['input']['event']['status'] = 'announced'
        self.rejected(complete, 'unsupported regression')

    def test_completion_cannot_skip_or_fabricate_previous_candidate_versions(self):
        _, _, complete = self.sequential_requests()
        complete['credit']['base_version'] = 'fabricated'; complete['credit']['observed_current']['version'] = 'fabricated'
        module = self.load_module()
        with mock.patch.object(module, 'native') as native:
            with self.assertRaisesRegex(ValueError, 'prior version differs'): module.transition(complete, self.root)
            native.assert_not_called()

    def test_fabricated_prior_result_is_reconstructed(self):
        _, _, complete = self.sequential_requests(); complete['prior_transition']['output']['authority_granted'] = True
        self.rejected(complete, 'prior transition output differs')

    def test_event_revision_is_integer_and_lifecycle_scope_cannot_change(self):
        for revision in (True, False, 0, 3):
            with self.subTest(revision=revision):
                d = self.fixture(); d['event_revision'] = revision; self.rejected(d, 'event_revision')
        _, _, complete = self.sequential_requests(); complete['event']['input']['event']['terms']['debt_funding'] = 90
        self.rejected(complete, 'event lifecycle terms changed')

    def test_nested_prior_transition_cannot_create_recursion(self):
        _, _, complete = self.sequential_requests(); complete['prior_transition']['input']['prior_transition'] = {'input': {}, 'output': {}}
        self.rejected(complete, 'nonrecursive')

    def test_lifecycle_cannot_skip_initial_revision_or_reuse_earlier_artifact_version(self):
        d = self.fixture(); d['event_revision'] = 2
        self.rejected(d, 'initial event requires revision 1')
        _, _, complete = self.sequential_requests(); complete['thesis']['candidate_version'] = 'v1'
        self.rejected(complete, 'cannot cycle to an earlier retained version')


if __name__ == '__main__':
    unittest.main()
