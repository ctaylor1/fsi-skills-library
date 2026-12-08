"""Keep pre-generation scenario evidence, permission copies and answer keys bound."""
import ast
import hashlib
import json
from pathlib import Path
import unittest

from test_wealth_p4_cases import arithmetic
from wealth_p4_eval import discover, validate_case

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/wealth-management/p6"


def case_arithmetic(expression):
    class SquareRoots(ast.NodeTransformer):
        def visit_Call(self, node):
            self.generic_visit(node)
            if (isinstance(node.func, ast.Name) and node.func.id == "sqrt"
                    and len(node.args) == 1 and not node.keywords):
                return ast.BinOp(node.args[0], ast.Pow(), ast.Constant(0.5))
            return node
    tree = SquareRoots().visit(ast.parse(expression, mode="eval"))
    return arithmetic(ast.unparse(tree))


class FrozenP6Cases(unittest.TestCase):
    def test_frozen_files_unchanged(self):
        freeze = json.loads((BASE / "case-freeze.json").read_text())
        for row in freeze["files"]:
            self.assertEqual(hashlib.sha256((BASE / row["path"]).read_bytes()).hexdigest(), row["sha256"])

    def test_scenarios_and_rubrics_are_complete_paired_contracts(self):
        packages = discover(ROOT)
        cases = sorted((BASE / "cases").glob("*.json"))
        self.assertEqual(len(cases), 3)
        for path in cases:
            case = json.loads(path.read_text())
            rubric = json.loads((BASE / "rubrics" / path.name).read_text())
            validate_case(case, rubric, packages)
            self.assertEqual(case["conditions"], ["with-skill", "without-skill"])
            self.assertEqual(len(rubric["items"]), 8)

    def test_public_resource_preserves_raw_source_text_and_reference(self):
        for path in (BASE / "cases").glob("*.json"):
            case = json.loads(path.read_text())
            relative = case["public_resources"]["source-packet.json"]
            packet = json.loads((BASE / "cases" / relative).read_text())
            raw = {row["source_id"]: row for row in case["source_packet"]}
            self.assertEqual(set(raw), {row["source_id"] for row in packet["sources"]})
            for row in packet["sources"]:
                for key in ("content", "reference"):
                    self.assertEqual(row[key], raw[row["source_id"]][key])
                self.assertTrue(row["access"]["allowed_recipient_ids"])

    def test_numeric_expectations_have_source_coverage_and_correct_arithmetic(self):
        count = 0
        for path in (BASE / "rubrics").glob("*.json"):
            rubric = json.loads(path.read_text())
            sources = {r["source_id"] for r in json.loads((BASE / "cases" / path.name).read_text())["source_packet"]}
            for row in rubric["numeric_checks"]:
                self.assertTrue(row["source_ids"] and set(row["source_ids"]) <= sources)
                self.assertAlmostEqual(case_arithmetic(row["calculation"]), row["expected_value"], delta=row["tolerance"])
                count += 1
        self.assertEqual(count, 20)


if __name__ == "__main__":
    unittest.main()
