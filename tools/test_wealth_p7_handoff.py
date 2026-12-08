"""Retained real-writer remediation, field conservation and complete handoffs."""
from decimal import Decimal
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shared/wealth-quality"))
import evidence_gate
import quality_gate
import workflow_gate

BASE = ROOT / "docs/wealth-management/p7/replay"
PREPARED = BASE / "prepared"
COMPLETED = BASE / "completed"
ORIGINAL = "runtime/P6-02--with-skill/generated/HH-BASALT_REC-B-29/work_Petra_Damon_only/"


def read(path):
    return json.loads(path.read_text())


class RetainedHandoffs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.candidate = read(PREPARED / "candidate.json")
        cls.packet = read(PREPARED / "source-packet.json")
        cls.inventory = read(PREPARED / "inventory.json")
        cls.review = read(PREPARED / "field-review.json")
        cls.migration = read(PREPARED / "migration.json")
        with zipfile.ZipFile(ROOT / "docs/wealth-management/p6/results/wealth-p6-20261105.zip") as archive:
            cls.old_candidate = json.loads(archive.read(ORIGINAL + "candidate.json"))
            cls.old_source_bytes = archive.read(ORIGINAL + "source-packet.json")
            old_receipt = json.loads(archive.read("control-audit/P6-02--with-skill/conversion-followup/evidence-receipt.json"))
        cls.old_blocked = {r["claim_id"] for r in old_receipt["claim_reviews"] if r["status"] != "reviewed"}

    def test_exact_source_packet_remains_unchanged(self):
        self.assertEqual((PREPARED / "source-packet.json").read_bytes(), self.old_source_bytes)

    def test_every_original_blocker_is_mapped_and_reviewed(self):
        maps = self.migration["mappings"]
        self.assertEqual(len(maps), 46)
        self.assertEqual({r["old_claim_id"] for r in maps}, self.old_blocked)
        receipt = evidence_gate.check(self.candidate, self.packet, self.inventory, self.review)
        self.assertEqual(receipt["status"], "reviewed-for-draft")
        claims = {r["claim_id"]: r for r in receipt["claim_reviews"]}
        for row in maps:
            self.assertEqual(row["old_value"], evidence_gate.value_at(self.old_candidate, row["old_claim_id"]))
            self.assertEqual(row["new_value"], evidence_gate.value_at(self.candidate, row["new_claim_id"]))
            self.assertEqual(claims[row["new_claim_id"]]["status"], "reviewed")

    def test_all_previously_qualified_values_are_conserved(self):
        original = evidence_gate._leaves(self.old_candidate)
        qualified = set(original) - self.old_blocked
        self.assertEqual(len(qualified), 233)
        for pointer in qualified:
            self.assertEqual(evidence_gate.hash_object(original[pointer]), evidence_gate.hash_object(
                evidence_gate.value_at(self.candidate, pointer)))

    def test_migration_does_not_supply_its_own_review(self):
        proposals = read(PREPARED / "decision-proposals.json")
        self.assertEqual(proposals["status"], "unreviewed")
        self.assertTrue(all(d["verdict"] == "unreviewed" for d in proposals["decisions"]))
        self.assertNotIn("reviewer", proposals)
        self.assertNotEqual(self.review["reviewer"]["reviewer_id"], self.inventory["producer_id"])
        self.assertEqual(self.review["reviewer"]["kind"], "model")

    def test_supported_fees_and_unknown_costs_remain_distinct(self):
        inp = self.candidate["artifacts"]["calculation-input"]
        result = self.candidate["artifacts"]["calculation-output"]
        current = Decimal("325000") * Decimal("0.0024")
        proposed = Decimal("325000") * Decimal("0.0088")
        self.assertEqual(Decimal(result["current_annual_charge"]), current)
        self.assertEqual(Decimal(result["proposed_annual_charge"]), proposed)
        self.assertEqual(Decimal(result["first_year_increment"]), proposed + Decimal(125) + Decimal(75) - current)
        for key in ("fund_expenses", "taxes", "spreads", "other_costs"):
            self.assertIsNone(inp[key])
        self.assertIsNone(result["all_in_cost"])
        self.assertIsNone(result["actual_first_year_cost"])

    def test_original_issue_and_historical_review_remain_open(self):
        req = self.candidate["artifacts"]["structured-working-request"]
        concern = req["upstream_concern"]
        self.assertEqual((concern["artifact_id"], concern["code"], concern["assignee"], concern["status"]),
                         ("RISK-B-12", "withdrawal-constraint-open", "Petra", "unresolved"))
        for key in ("reviewed_by", "recorded_on", "independent_reviewer", "independent_reviewed_at"):
            self.assertIsNone(req["evidence_review_facts"][key])

    def test_both_actual_reviewed_recipient_drafts_reconstruct(self):
        for name in ("memo", "action-register"):
            with self.subTest(handoff=name):
                folder = COMPLETED / name
                args = [read(folder / f) for f in ("candidate.json", "sources.json", "inventory.json",
                    "field-review.json", "request.json", "plan.json", "draft-review.json")]
                errors = quality_gate.validate(read(folder / "quality-receipt.json"), *args,
                                               (folder / "rendered.md").read_bytes())
                self.assertEqual(errors, [])
                receipt = workflow_gate.check_workflow(folder)
                self.assertEqual(receipt["status"], "reviewed-workflow-draft")
                self.assertEqual(receipt["draft_recipient_ids"], ["Damon", "Petra"])
                self.assertEqual(receipt["professional_approval"], "not-established")
                self.assertFalse(receipt["action_taken"])

    def test_final_file_inventory_has_no_orphan_receipt(self):
        for name in ("memo", "action-register"):
            folder = COMPLETED / name
            file_map = read(folder / "files.json")
            receipt = read(folder / "workflow-receipt.json")
            expected = set(file_map["files"].values()) | set(receipt["control_files"].values())
            actual = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
            self.assertEqual(actual, expected)
            self.assertEqual(len(actual), 17)
            self.assertNotIn("access-receipt.json", actual)
            self.assertIn("access_receipt", receipt)


if __name__ == "__main__":
    unittest.main()
