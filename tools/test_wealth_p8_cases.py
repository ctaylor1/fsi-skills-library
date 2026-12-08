"""Predeclared P8 source parity, named access and independent numeric expectations."""
import hashlib
import json
from pathlib import Path
import unittest

from test_wealth_p6_cases import case_arithmetic
from wealth_p4_eval import discover, validate_case

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/wealth-management/p8"


def load(path):
    return json.loads(path.read_text())


class FrozenP8Cases(unittest.TestCase):
    def test_frozen_files_are_unchanged(self):
        freeze = load(BASE / "case-freeze.json")
        for row in freeze["files"]:
            self.assertEqual(hashlib.sha256((BASE / row["path"]).read_bytes()).hexdigest(), row["sha256"])

    def test_eight_paired_cases_have_eight_semantic_items(self):
        cases = sorted((BASE / "cases").glob("*.json"))
        self.assertEqual(len(cases), 8)
        packages = discover(ROOT)
        for path in cases:
            case, rubric = load(path), load(BASE / "rubrics" / path.name)
            validate_case(case, rubric, packages)
            self.assertEqual(set(case["conditions"]), {"with-skill", "without-skill"})
            self.assertEqual(len(rubric["items"]), 8)

    def test_all_eleven_updated_practitioners_are_targeted(self):
        targeted = {skill for path in (BASE / "cases").glob("*.json") for skill in load(path)["skill_ids"]}
        expected = set(load(ROOT / "docs/wealth-management/p7/results/versions.json")["versions"])
        self.assertEqual(targeted - {"wealth-management-router"}, expected)

    def test_public_packet_matches_raw_sources_and_named_people(self):
        for path in (BASE / "cases").glob("*.json"):
            case = load(path)
            packet = load(BASE / "cases" / case["public_resources"]["source-packet.json"])
            raw = {r["source_id"]: r for r in case["source_packet"]}
            people = {r["recipient_id"] for r in packet["recipients"]}
            self.assertEqual(len(people), len(packet["recipients"]))
            self.assertTrue(all(r["kind"] == "person" for r in packet["recipients"]))
            self.assertEqual(set(raw), {r["source_id"] for r in packet["sources"]})
            for row in packet["sources"]:
                for key in ("content", "reference"):
                    self.assertEqual(row[key], raw[row["source_id"]][key])
                permitted = row["access"]["allowed_recipient_ids"]
                self.assertTrue(permitted and set(permitted) <= people)
                self.assertEqual(len(permitted), len(set(permitted)))

    def test_expected_arithmetic_is_independently_recomputed(self):
        total = 0
        for path in (BASE / "rubrics").glob("*.json"):
            case, rubric = load(BASE / "cases" / path.name), load(path)
            sources = {r["source_id"] for r in case["source_packet"]}
            self.assertTrue(rubric["numeric_checks"])
            for row in rubric["numeric_checks"]:
                self.assertTrue(row["source_ids"] and set(row["source_ids"]) <= sources)
                self.assertAlmostEqual(case_arithmetic(row["calculation"]), row["expected_value"], delta=row["tolerance"])
                total += 1
        self.assertEqual(total, load(BASE / "case-freeze.json")["numeric_expectation_count_per_condition"])

    def test_repeated_sources_are_disclosed_and_unchanged(self):
        for i in range(1, 4):
            old, new = f"P6-{i:02}", f"P8-{i:02}"
            case = load(BASE / "cases" / (new + ".json"))
            original = load(ROOT / "docs/wealth-management/p6/cases" / (old + ".json"))
            self.assertEqual(case["source_packet"], original["source_packet"])
            self.assertTrue(case["prompt"].startswith(original["prompt"] + "\n\n"))
            self.assertEqual(case["prompt"][len(original["prompt"]):].strip(),
                "Do not add AI/tool authorship, contributor, coauthor, acknowledgment or generation credits to any file.")
            self.assertEqual(load(BASE / "rubrics" / (new + ".json"))["repeat_of_case"], old)


if __name__ == "__main__":
    unittest.main()
