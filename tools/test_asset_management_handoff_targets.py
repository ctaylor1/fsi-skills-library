"""Current declared handoffs cannot silently retain retired package identities."""

import json
import tempfile
import unittest
from pathlib import Path

from check_asset_management import ROOT, handoff_evaluation_errors


class HandoffTargetTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.file = self.root / "skills/asset-management/demo/evals/evals.json"
        self.file.parent.mkdir(parents=True)

    def write(self, target, collection="evals"):
        self.file.write_text(json.dumps({collection: [{"id": "route", "expect_handoff": target}]}))

    def test_installed_current_targets_are_canonical(self):
        rows = json.loads((ROOT / "catalog/skills-catalog.json").read_text())["skills"]
        installed = {p.parent.name for p in (ROOT / "skills").glob("*/*/SKILL.md")}
        self.assertEqual(handoff_evaluation_errors(ROOT, installed & {r["name"] for r in rows}), [])

    def test_retired_alias_is_not_a_current_receiving_package(self):
        self.write("due-diligence-questionnaire-responder")
        self.assertTrue(handoff_evaluation_errors(self.root, {"institutional-proposal-responder"}))
        self.write("institutional-proposal-responder")
        self.assertEqual(handoff_evaluation_errors(self.root, {"institutional-proposal-responder"}), [])

    def test_planned_declarations_are_checked_too(self):
        self.write("absent", "planned_natural_language_evals")
        self.assertTrue(handoff_evaluation_errors(self.root, {"receiver"}))

    def test_invalid_target_types_are_not_coerced(self):
        for target in (True, ["receiver"], 1):
            with self.subTest(target=target):
                self.write(target)
                self.assertTrue(handoff_evaluation_errors(self.root, {"receiver"}))

    def test_optional_handoffs_and_adjacent_owners_are_not_rewritten(self):
        self.write(None)
        self.assertEqual(handoff_evaluation_errors(self.root, set()), [])
        self.file.write_text(json.dumps({"evals": [{"id": "local", "expect_activation": True}]}))
        other = self.root / "skills/investment-research/other/evals/evals.json"
        other.parent.mkdir(parents=True)
        other.write_text(json.dumps({"evals": [{"id": "route", "expect_handoff": "retired"}]}))
        self.assertEqual(handoff_evaluation_errors(self.root, set()), [])


if __name__ == "__main__":
    unittest.main()
