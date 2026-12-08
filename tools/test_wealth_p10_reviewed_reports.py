"""Retained P10 reviews must bind the actual source, draft and full folder."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'docs/wealth-management/p10'
sys.path.insert(0, str(ROOT / 'shared/wealth-quality'))
import evidence_gate
import workflow_gate


def load(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ReviewedReports(unittest.TestCase):
    def setUp(self):
        self.selected = load(BASE / 'results/selected-revisions.json')

    def cases(self):
        for name, revision in self.selected.items():
            yield name, BASE / 'replay/prepared' / name / revision, BASE / 'replay/completed' / name / revision

    def test_four_expected_cases_retain_frozen_original_packets(self):
        self.assertEqual(set(self.selected), {'P10-LOT-01', 'P10-LOT-02', 'P10-MAT-01', 'P10-MAT-02'})
        for name, prepared, _ in self.cases():
            self.assertEqual((prepared / 'source-packet.json').read_bytes(),
                             (BASE / 'evaluation-design/public' / name / 'source-packet.json').read_bytes())
            case = load(prepared / 'case.json')
            self.assertEqual(digest(prepared / 'source-packet.json'), case['source_packet_bytes_sha256'])

    def test_actual_reviews_are_separate_from_unreviewed_producers(self):
        counts = Counter()
        for _, prepared, _ in self.cases():
            case, proposals, review = [load(prepared / n) for n in ('case.json', 'decision-proposals.json', 'field-review.json')]
            self.assertNotEqual(review['reviewer']['reviewer_id'], case['producer_id'])
            self.assertTrue(review['reviewer']['independent_from_producer'])
            self.assertTrue(all(d['verdict'] == d['field_check'] == 'unreviewed' for d in proposals['decisions']))
            self.assertEqual({d['claim_id'] for d in proposals['decisions']}, {d['claim_id'] for d in review['decisions']})
            counts.update(d['classification'] for d in review['decisions'])
            receipt = evidence_gate.check(load(prepared / 'candidate.json'), load(prepared / 'source-packet.json'),
                                          load(prepared / 'inventory.json'), review)
            self.assertEqual(receipt['status'], 'reviewed-for-draft')
        self.assertEqual(sum(counts.values()), 1156)
        self.assertEqual(counts['derived'], 242)
        self.assertEqual(counts['unknown'], 20)

    def test_missing_decision_and_changed_candidate_block(self):
        for _, prepared, _ in self.cases():
            candidate, packet, inventory, review = [load(prepared / n) for n in ('candidate.json', 'source-packet.json', 'inventory.json', 'field-review.json')]
            missing = deepcopy(review)
            missing['decisions'].pop()
            self.assertEqual(evidence_gate.check(candidate, packet, inventory, missing)['status'], 'blocked')
            changed = deepcopy(candidate)
            changed['unreviewed_added_fact'] = 'Approved'
            self.assertEqual(evidence_gate.check(changed, packet, inventory, review)['status'], 'blocked')

    def test_actual_folders_reconstruct_and_match_exact_recipient_pairs(self):
        pairs = {'P10-LOT-01': {'Amara', 'Theo'}, 'P10-LOT-02': {'Nora', 'Elias'},
                 'P10-MAT-01': {'Luca', 'Sana'}, 'P10-MAT-02': {'Freya', 'Dev'}}
        total = 0
        for name, prepared, completed in self.cases():
            record = load(completed / 'results.json')
            self.assertEqual(len(record['reports']), 1)
            self.assertEqual(record['delivery_status'], 'not-delivered')
            for report in record['reports']:
                folder = completed / report['report_id']
                receipt = workflow_gate.check_workflow(folder)
                self.assertEqual(receipt['status'], 'reviewed-workflow-draft')
                self.assertEqual(receipt['professional_approval'], 'not-established')
                self.assertFalse(receipt['action_taken'])
                self.assertEqual(set(load(folder / 'request.json')['recipient_ids']), pairs[name])
                actual = {p.name: digest(p) for p in folder.iterdir() if p.is_file()}
                self.assertEqual(actual, report['files_sha256'])
                self.assertEqual(len(actual), 12)
                self.assertEqual((folder / 'rendered.md').read_bytes(),
                                 (prepared / 'reports' / report['report_id'] / 'proposed.md').read_bytes())
                total += len(actual)
        self.assertEqual(total, 48)

    def test_all_twenty_retained_mutations_blocked(self):
        total = 0
        for _, _, completed in self.cases():
            for report in load(completed / 'results.json')['reports']:
                mutations = report['altered_file_tests']
                self.assertEqual(len(mutations), 5)
                self.assertEqual(len({m['case'] for m in mutations}), 5)
                self.assertTrue(all(m['blocked'] and m['diagnostic'] for m in mutations))
                total += len(mutations)
        self.assertEqual(total, 20)


if __name__ == '__main__':
    unittest.main()
