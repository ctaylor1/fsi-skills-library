"""Source maintenance must not erase expiry gaps or rewrite earlier case evidence."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shared/payments"))
from payment_foundation import select_profile, load_rail_profile
from check_payment_sources import inspect, REGISTRIES


class SourceHistoryTests(unittest.TestCase):
    def setUp(self):
        self.old = {"profile_id": "RAIL", "version": "old", "reviewed_on": "2026-09-18",
                    "review_due": "2026-10-18", "source_refs": ["https://example.test/old"]}
        self.current = dict(self.old, version="new", reviewed_on="2026-11-06",
                            review_due="2026-12-06", source_refs=["https://example.test/new"],
                            history=[deepcopy(self.old)])

    def test_historical_case_keeps_exact_old_reference(self):
        self.assertEqual(select_profile(self.current, "2026-09-18"), self.old)
        self.assertEqual(select_profile(self.current, "2026-10-18"), self.old)

    def test_expiry_gap_cannot_borrow_a_future_review(self):
        selected = select_profile(self.current, "2026-10-25")
        self.assertEqual(selected, self.old)
        self.assertLess(selected["review_due"], "2026-10-25")

    def test_new_review_and_future_expiry_keep_latest_version(self):
        for day in ["2026-11-06", "2027-01-01"]:
            self.assertEqual(select_profile(self.current, day)["version"], "new")
        self.assertNotIn("history", select_profile(self.current))
        selected = select_profile(self.current)
        selected["source_refs"].clear()
        self.assertTrue(self.current["source_refs"])

    def test_missing_and_prepublication_are_not_current(self):
        self.assertIsNone(select_profile(None, "2026-11-06"))
        self.assertGreater(select_profile(self.current, "2026-01-01")["reviewed_on"], "2026-01-01")

    def test_inventory_detects_stale_and_ambiguous_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); folder = root / "shared/payments"; folder.mkdir(parents=True)
            for filename in REGISTRIES:
                (folder / filename).write_text(json.dumps({"profiles": {"RAIL": self.current}}))
            result = inspect("2026-10-25", root)
            self.assertEqual(result["errors"], [])
            self.assertEqual(result["not_current"], 4)
            self.current["history"].append(deepcopy(self.old))
            (folder / REGISTRIES[0]).write_text(json.dumps({"profiles": {"RAIL": self.current}}))
            self.assertTrue(inspect("2026-11-06", root)["errors"])

    def test_fednow_refresh_does_not_change_historical_funding_basis(self):
        old = load_rail_profile("US-FEDNOW", "2026-09-18")
        new = load_rail_profile("US-FEDNOW", "2026-11-06")
        self.assertNotEqual(old["source_refs"], new["source_refs"])
        self.assertEqual(old["funding"], new["funding"])
        self.assertEqual(inspect("2026-11-06")["errors"], [])

    def test_noncanonical_date_cannot_extend_freshness(self):
        bad = dict(self.old, review_due="20261010")
        with self.assertRaises(ValueError):
            select_profile(bad, "2026-11-06")
        with self.assertRaises(ValueError):
            select_profile(self.current, "20261106")

    def test_empty_reference_and_compact_expiry_fail_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); folder = root / "shared/payments"; folder.mkdir(parents=True)
            for invalid in [dict(self.old, review_due="20261010"),
                            dict(self.old, source_refs=[""]), dict(self.old, source_refs=["  "]),
                            dict(self.old, source_refs=[], source_basis=[{"url": ""}]),
                            dict(self.old, history=None)]:
                with self.subTest(profile=invalid):
                    for filename in REGISTRIES:
                        (folder / filename).write_text(json.dumps({"profiles": {"RAIL": invalid}}))
                    result = inspect("2026-11-06", root)
                    self.assertTrue(result["errors"])
                    self.assertEqual(result["current"], 0)


if __name__ == "__main__":
    unittest.main()
