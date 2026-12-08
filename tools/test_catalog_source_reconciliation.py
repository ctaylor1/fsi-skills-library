"""Catalog-source maintenance preserves source values and approved metadata."""

import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import build_catalog_from_xlsx as catalog


class WorkbookMetadataTests(unittest.TestCase):
    def test_source_columns_and_deliberate_blanks_win_over_addition(self):
        source = {
            "name": "reviewer", "description": "Revised source description",
            "primary_user": "", "human_approval": "", "archetype": "Analyze & review",
            "skill_type": "Analysis and evaluation skills",
        }
        addition = {
            "name": "reviewer", "description": "Old description", "primary_user": "Old user",
            "human_approval": "Old approval", "archetype": "Model & calculate",
            "version": "0.2", "owner": "Recorded owner", "provisional": True,
            "source": "approved-record", "skill_type": "Artifact-creation skills",
        }
        before = deepcopy((source, addition))
        result = catalog.apply_changes([source], [addition], {}, workbook_source=True)[0]
        self.assertEqual(result["description"], "Revised source description")
        self.assertEqual(result["primary_user"], "")
        self.assertEqual(result["human_approval"], "")
        self.assertEqual(result["archetype"], "Analyze & review")
        self.assertEqual(result["version"], "0.2")
        self.assertEqual(result["owner"], "Recorded owner")
        self.assertIs(result["provisional"], True)
        self.assertEqual(result["source"], "approved-record")
        self.assertEqual(result["skill_type"], "Artifact-creation skills")
        self.assertEqual((source, addition), before)

    def test_blank_optional_approval_retains_approved_omission_only(self):
        sources = [
            {"name": "sparse", "human_approval": "", "primary_user": ""},
            {"name": "explicit", "human_approval": ""},
            {"name": "source-only", "human_approval": ""},
        ]
        additions = [{"name": "sparse", "version": "1"}, {"name": "explicit", "human_approval": ""}]
        rows = {r["name"]: r for r in catalog.apply_changes(sources, additions, {}, workbook_source=True)}
        self.assertNotIn("human_approval", rows["sparse"])
        self.assertEqual(rows["sparse"]["primary_user"], "")
        self.assertEqual(rows["explicit"]["human_approval"], "")
        self.assertEqual(rows["source-only"]["human_approval"], "")

    def test_nonblank_approval_is_not_hidden_by_approved_omission(self):
        result = catalog.apply_changes(
            [{"name": "reviewer", "human_approval": "Actual source requirement"}],
            [{"name": "reviewer", "version": "1"}], {}, workbook_source=True,
        )
        self.assertEqual(result[0]["human_approval"], "Actual source requirement")

    def test_explicit_override_remains_authoritative(self):
        result = catalog.apply_changes(
            [{"name": "reviewer", "description": "Source", "human_approval": ""}],
            [{"name": "reviewer", "version": "1"}],
            {"updates": {"reviewer": {"version": "2", "description": "Approved", "human_approval": ""}}},
            workbook_source=True,
        )
        self.assertEqual(result, [{"name": "reviewer", "description": "Approved", "version": "2", "human_approval": ""}])

    def test_merged_legacy_addition_metadata_reaches_current_source_identity(self):
        source = [{"name": "merged-reviewer", "description": "Current workbook"}]
        addition = [{"name": "legacy-helper", "description": "Legacy", "version": "1", "source": "brief"}]
        changes = {"renames": {"legacy-helper": "merged-reviewer", "old-reviewer": "merged-reviewer"}}
        result = catalog.apply_changes(source, addition, changes, workbook_source=True)
        self.assertEqual(result, [{"name": "merged-reviewer", "description": "Current workbook", "version": "1", "source": "brief"}])

    def test_current_addition_wins_legacy_metadata_collision(self):
        source = [{"name": "current", "description": "Workbook"}]
        additions = [
            {"name": "legacy", "version": "old", "owner": "Legacy"},
            {"name": "current", "version": "current", "owner": "Current"},
        ]
        result = catalog.apply_changes(source, additions, {"renames": {"legacy": "current"}}, workbook_source=True)
        self.assertEqual(result, [{"name": "current", "description": "Workbook", "version": "current", "owner": "Current"}])

    def test_renamed_source_columns_win_over_earlier_merged_addition(self):
        result = catalog.apply_changes(
            [{"name": "old-source", "description": "New source value", "human_approval": ""}],
            [{"name": "old-helper", "description": "Legacy helper", "human_approval": "Legacy approval", "version": "1"}],
            {"renames": {"old-helper": "current", "old-source": "current"}}, workbook_source=True,
        )
        self.assertEqual(result, [{"name": "current", "description": "New source value", "human_approval": "", "version": "1"}])

    def test_unrelated_addition_cannot_supply_metadata(self):
        rows = catalog.apply_changes(
            [{"name": "source-row", "description": "Source"}],
            [{"name": "other-row", "version": "1", "source": "other"}], {}, workbook_source=True,
        )
        self.assertEqual(rows[0], {"name": "source-row", "description": "Source"})
        self.assertEqual(rows[1], {"name": "other-row", "version": "1", "source": "other"})

    def test_false_metadata_values_are_not_inferred_or_discarded(self):
        result = catalog.apply_changes(
            [{"name": "reviewer"}], [{"name": "reviewer", "provisional": False, "owner": ""}], {},
            workbook_source=True,
        )
        self.assertIs(result[0]["provisional"], False)
        self.assertEqual(result[0]["owner"], "")

    def test_default_mode_preserves_existing_refresh_and_workbook_precedence(self):
        addition = {"name": "reviewer", "provisional": True, "source": "brief", "version": "2"}
        prior = {**addition, "version": "1"}
        self.assertEqual(catalog.apply_changes([prior], [addition], {}), [addition])
        prior = {"name": "reviewer", "version": "already-recorded"}
        self.assertEqual(catalog.apply_changes([prior], [addition], {}), [prior])

    def test_duplicate_identities_still_fail(self):
        for source, additions in [([{"name": "x"}, {"name": "x"}], []), ([], [{"name": "x"}, {"name": "x"}])]:
            with self.subTest(source=source, additions=additions), self.assertRaises(ValueError):
                catalog.apply_changes(source, additions, {}, workbook_source=True)

    def test_current_catalog_reapplication_is_unchanged(self):
        root = Path(__file__).resolve().parents[1]
        current = json.loads((root / "catalog/skills-catalog.json").read_text())["skills"]
        additions = json.loads((root / "catalog/provisional-additions.json").read_text())
        overrides = json.loads((root / "catalog/approved-overrides.json").read_text())
        self.assertEqual(catalog.apply_changes(current, additions, overrides), current)

    def test_cli_enables_source_metadata_only_for_source_mode(self):
        with tempfile.TemporaryDirectory(prefix="catalog-source-test-") as directory:
            root = Path(directory)
            data = root / "catalog"
            data.mkdir()
            source = root / "source.xlsx"
            source.touch()
            row = {"name": "reviewer", "description": "Source"}
            addition = {"name": "reviewer", "description": "Old", "version": "1"}
            (data / "provisional-additions.json").write_text(json.dumps([addition]))
            with patch.object(catalog, "REPO", root), patch.object(catalog, "build", return_value=[row]) as build:
                with patch("sys.argv", ["build_catalog_from_xlsx.py", "--source", str(source)]):
                    self.assertEqual(catalog.main(), 0)
                self.assertEqual(json.loads((data / "skills-catalog.json").read_text())["skills"], [{**row, "version": "1"}])
                build.assert_called_once_with(str(source))
            # Existing-catalog mode keeps a non-provisional live value; no source load.
            (data / "skills-catalog.json").write_text(json.dumps({"skills": [{**row, "version": "live"}]}))
            with patch.object(catalog, "REPO", root), patch.object(catalog, "build") as build:
                with patch("sys.argv", ["build_catalog_from_xlsx.py", "--from-current"]):
                    self.assertEqual(catalog.main(), 0)
                self.assertEqual(json.loads((data / "skills-catalog.json").read_text())["skills"], [{**row, "version": "live"}])
                build.assert_not_called()


if __name__ == "__main__":
    unittest.main()
