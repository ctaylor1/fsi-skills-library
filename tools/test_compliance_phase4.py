"""Actual specialist natives, scope profiles and preserved common-contract boundaries."""
from __future__ import annotations
import copy
import json
from pathlib import Path
import sys
import hashlib
import tempfile
import unittest
import yaml
from test_compliance_phase1 import (ROOT, package, calculate, load, native_validate,
    build_packet, validate_packet, build_handoff, validate_handoff)
from report_compliance_completion import report

SCOPE = load(ROOT / 'catalog/compliance-financial-crime-phase4-capabilities.json')
NAMES = list(SCOPE['new_packages']) + list(SCOPE['expanded_packages'])


def fixture(name):
    folder = package(name) / 'evals/files'
    return load(folder / ('phase4_input_complete.json' if name in SCOPE['expanded_packages'] else 'input_complete.json'))


def validator(name):
    return lambda output, original: native_validate(package(name), output, original)


class SpecialistIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {}
        for name in NAMES:
            doc = fixture(name); result = calculate(name, doc)
            packet = build_packet(doc, result, producer=name, native_validator=validator(name))
            cls.cases[name] = doc, result, packet

    def test_six_actual_specialist_packet_bindings(self):
        for name, (doc, result, packet) in self.cases.items():
            with self.subTest(name=name):
                self.assertEqual(validate_packet(packet, doc, producer=name, native_validator=validator(name)), [])
                self.assertEqual(result['source_truth'], 'unverified')
                self.assertFalse(result['action_taken']); self.assertTrue(result['human_review_required'])
                self.assertEqual(result['approval'], 'not_requested')
                self.assertEqual(result['context']['sector'], doc['workflow']['context']['sector'])
                self.assertEqual(result['context']['activity'], doc['workflow']['context']['activity'])

    def test_native_authority_forgery_rejected_for_every_specialist(self):
        for name, (doc, result, packet) in self.cases.items():
            altered = copy.deepcopy(result); altered['approval'] = 'approved'
            with self.subTest(name=name):
                self.assertTrue(native_validate(package(name), altered, doc))
                forged = copy.deepcopy(packet); forged['native_output']['action_taken'] = True
                self.assertTrue(validate_packet(forged, doc, producer=name, native_validator=validator(name)))

    def test_original_input_and_sector_cannot_be_rebound(self):
        for name, (doc, result, packet) in self.cases.items():
            changed = copy.deepcopy(doc); changed['workflow']['context']['sector'] = 'OTHER-SECTOR'
            with self.subTest(name=name):
                self.assertTrue(validate_packet(packet, changed, producer=name, native_validator=validator(name)))

    def test_explicit_unknown_profile_is_partial_without_professional_approval(self):
        for name, (doc, result, packet) in self.cases.items():
            changed = copy.deepcopy(doc); changed['data']['profile']['adopted']['value'] = None
            with self.subTest(name=name):
                result = calculate(name, changed)
                self.assertEqual(native_validate(package(name), result, changed), [])
                self.assertEqual(result['status'], 'needs-evidence')
                self.assertTrue(result['unresolved_issues']); self.assertFalse(result['action_taken'])
                self.assertEqual(result['approval'], 'not_requested')

    def test_jointly_relabelled_profile_and_context_cannot_select_unrelated_activity(self):
        for name, (doc, result, packet) in self.cases.items():
            changed = copy.deepcopy(doc)
            changed['workflow']['context']['activity'] = 'unrelated-loan-servicing'
            claim = changed['data']['profile']['activity']; claim['value'] = 'unrelated-loan-servicing'
            for source in changed['sources']:
                for fact in source['facts']:
                    if fact['fact_id'] in claim['fact_ids']:
                        fact['value'] = 'unrelated-loan-servicing'
                        fact['excerpt'] = 'Synthetic unrelated activity; it cannot select this native specialist method.'
            with self.subTest(name=name), self.assertRaises(ValueError):
                calculate(name, changed)

    def test_actual_profile_review_cannot_postdate_its_source_receipt(self):
        for name, (doc, result, packet) in self.cases.items():
            changed = copy.deepcopy(doc)
            refs = changed['data']['profile']['reviewed_on']['source_refs']
            for source in changed['sources']:
                if source['source_ref'] in refs:
                    source['publication_date'] = '2026-11-03'; source['received_at'] = '2026-11-03'
            with self.subTest(name=name):
                result = calculate(name, changed)
                def profiles(value):
                    if isinstance(value, dict):
                        if value.get('contract_version') == 'compliance-specialist-profile/1.0':
                            yield value
                        else:
                            for item in value.values(): yield from profiles(item)
                    elif isinstance(value, list):
                        for item in value: yield from profiles(item)
                reviews = list(profiles(result['results']))
                self.assertEqual(len(reviews), 1)
                review = reviews[0]
                self.assertFalse(review['eligible'])
                self.assertTrue(any('postdates its cited source receipt' in gap for gap in review['gaps']))
                self.assertEqual(result['status'], 'needs-evidence')
                self.assertFalse(result['action_taken'])

    def test_same_native_reassessment_preserves_sources_and_open_issues(self):
        for name, (doc, result, packet) in self.cases.items():
            target = copy.deepcopy(doc)
            target['workflow']['unresolved_issues'] = copy.deepcopy(packet['unresolved_issues'])
            supplemental = {'receiver': copy.deepcopy(target)}
            mappings = [{'target_field': key, 'source': 'supplemental', 'source_pointer': '/receiver/' + key,
                'basis': 'Synthetic identical native review; no schema or audience change',
                'reviewed_by': 'SYNTHETIC-REVIEWER', 'source_refs': [s['source_ref'] for s in target['sources']]}
                for key in target]
            kwargs = dict(producer=name, target_skill=name, producer_validator=validator(name),
                          receiver_validator=lambda native, owner=name: native_validate(package(owner), native),
                          supplemental_inputs=supplemental)
            with self.subTest(name=name):
                handoff = build_handoff(packet, doc, target, mappings=mappings, **kwargs)
                self.assertEqual(validate_handoff(handoff, doc, **kwargs), [])
                self.assertFalse(handoff['authority_granted'])
                target['workflow']['context']['jurisdiction'] = 'ANOTHER-JURISDICTION'
                supplemental['receiver'] = copy.deepcopy(target)
                with self.assertRaises(ValueError):
                    build_handoff(packet, doc, target, mappings=mappings, **kwargs)

    def test_common_packet_cannot_implicitly_convert_specialist_to_generic_case(self):
        name = 'cross-border-financial-crime-case-reviewer'
        doc, result, packet = self.cases[name]
        target = copy.deepcopy(doc)
        mappings = [{'target_field': key, 'source': 'source_input', 'source_pointer': '/' + key,
            'basis': 'Synthetic unsupported conversion attempt', 'reviewed_by': 'SYNTHETIC-REVIEWER',
            'source_refs': [s['source_ref'] for s in doc['sources']]} for key in target]
        with self.assertRaises(ValueError):
            build_handoff(packet, doc, target, mappings=mappings, producer=name,
                target_skill='financial-crime-case-investigator', producer_validator=validator(name),
                receiver_validator=lambda native: native_validate(package('financial-crime-case-investigator'), native))

    def test_metadata_regenerates_without_default_jurisdictions_or_taxonomy(self):
        from spec_card import card
        rows = {row['name']: row for row in load(ROOT / 'catalog/skills-catalog.json')['skills']}
        allowed = {'Explain & summarize', 'Analyze & review', 'Model & calculate', 'Draft & package',
                   'Reconcile & validate', 'Monitor & alert', 'Investigate & casework', 'Domain workflow', 'Orchestrate & resolve'}
        for name in NAMES:
            actual = yaml.safe_load((package(name) / 'SKILL.md').read_text().split('---', 2)[1])['metadata']
            generated = yaml.safe_load(card(rows[name])[0])['metadata']
            with self.subTest(name=name):
                self.assertEqual(generated, {key: actual[key] for key in generated})
                self.assertIn(generated['aws-fsi-archetype'], allowed)
                self.assertNotIn('US (default)', generated['aws-fsi-jurisdictions'])

    def test_remaining_work_keeps_external_acceptance_separate(self):
        status = report(ROOT)
        self.assertEqual(status['implementation_phases_total'], 4)
        self.assertIn(status['implementation_phases_remaining'], [0, 1])
        self.assertEqual(status['acceptance_steps_remaining'], 4)
        self.assertFalse(status['authority_granted']); self.assertFalse(status['release_performed'])
        self.assertEqual(status['professional_acceptance'], 'not-established')

    def test_partial_dispatch_only_verification_cannot_close_the_phase(self):
        with tempfile.TemporaryDirectory(prefix='cfc-closeout-') as directory:
            root = Path(directory)
            for rel in ('docs/compliance-financial-crime/acceptance/closeout.json',
                        'catalog/compliance-financial-crime-phase4-capabilities.json'):
                target = root / rel; target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text((ROOT / rel).read_text())
            phase = copy.deepcopy(SCOPE); phase['implementation_status'] = 'implemented-bounded-verification-complete'
            (root / 'catalog/compliance-financial-crime-phase4-capabilities.json').write_text(json.dumps(phase))
            for index in (1, 2, 3):
                previous = root / f'docs/compliance-financial-crime/phase{index}-validation/README.md'
                previous.parent.mkdir(parents=True); previous.write_text('Historical bounded verification')
            hashes = {}
            for item in list(phase['new_packages'].values()) + list(phase['expanded_packages'].values()):
                for file in ('SKILL.md', 'scripts/calculate_or_transform.py', 'scripts/validate_input.py',
                             'scripts/validate_output.py', 'scripts/test_phase4.py', 'evals/evals.json'):
                    relative = item['path'] + '/' + file
                    target = root / relative; target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text('Synthetic dispatch stub; delegated domain is intentionally unbound')
                    hashes[relative] = hashlib.sha256(target.read_bytes()).hexdigest()
            omitted = root / phase['new_packages']['cross-border-financial-crime-case-reviewer']['path'] / 'scripts/domain.py'
            omitted.write_text('Unverified delegated runtime')
            final = root / phase['verification_record']; final.parent.mkdir(parents=True, exist_ok=True)
            final.write_text(json.dumps({'passed': True, 'source_files': hashes}))
            status = report(root)
            self.assertEqual(status['implementation_phases_remaining'], 1)
            self.assertTrue(any('scripts/domain.py' in gap for gap in status['implementation_gaps']))
            self.assertEqual(status['acceptance_steps_remaining'], 4)


if __name__ == '__main__':
    unittest.main()
