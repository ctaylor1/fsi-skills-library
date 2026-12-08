"""Real CLI handoffs reject altered inputs and preserve issue identities."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('p10_native', ROOT / 'docs/wealth-management/p10/native_handoff.py')
n = importlib.util.module_from_spec(spec)
spec.loader.exec_module(n)


class NativeHandoffs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.runs = {}
        for case in n.CROSSWALKS:
            folder = Path(cls.temp.name) / case
            record = n.run(case, folder)
            cls.runs[case] = (n.load(folder / 'rebalance/output.json'),
                              n.load(n.PUBLIC / case / 'tax-input.json'), record)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_actual_outputs_reconcile_and_remain_unapproved(self):
        for _, _, record in self.runs.values():
            self.assertEqual(len(record['actual_output_reconciliations']), 2)
            self.assertTrue(all(row['matched'] for row in record['actual_output_reconciliations']))
            self.assertTrue(record['original_issues_preserved'])
            self.assertGreater(record['new_findings_carried'], 0)
            self.assertFalse(record['action_taken'])
            self.assertEqual(record['professional_approval'], 'not-established')

    def rejected(self, mutate, upstream=False):
        for case, (original, tax, _) in self.runs.items():
            with self.subTest(case=case):
                u, t = deepcopy(original), deepcopy(tax)
                mutate(u if upstream else t)
                with self.assertRaises((ValueError, KeyError)):
                    n.tax_request(case, u, t)

    def test_altered_upstream_derived_bridge_rejected(self):
        self.rejected(lambda u: u['result']['lot_bridge']['existing_lots'][0].update(after_quantity='999'), True)

    def test_wrong_household_rejected(self):
        self.rejected(lambda t: t.update(household_id='WRONG'))

    def test_conflicting_source_identity_rejected(self):
        self.rejected(lambda t: t['sources'][0].update(owner='Different owner'))

    def test_issue_owner_and_due_date_preserved(self):
        for key in ('assignee', 'due_date'):
            self.rejected(lambda t: t['unresolved_issues'][0].update({key: 'changed'}))

    def test_changed_quantity_basis_and_fees_rejected(self):
        self.rejected(lambda t: t['proposed_sales'][0].update(quantity=1))
        self.rejected(lambda t: t['lots'][0].update(unit_cost_basis=1))
        self.rejected(lambda t: t['proposed_sales'][0].update(estimated_fees=99))

    def test_omitted_or_duplicate_mapped_sale_rejected(self):
        self.rejected(lambda t: t['proposed_sales'].pop())
        self.rejected(lambda t: t['proposed_sales'][0].update(sale_id='UNKNOWN'))
        self.rejected(lambda t: t['proposed_sales'].append(deepcopy(t['proposed_sales'][0])))

    def test_issue_message_and_state_cannot_be_silently_changed(self):
        self.rejected(lambda t: t['unresolved_issues'][0].update(message='Resolved'))
        self.rejected(lambda t: t['unresolved_issues'][0].update(status='resolved'))


if __name__ == '__main__':
    unittest.main()
