"""Installed AM versions must survive catalog projections without becoming unknown."""
import json
import tempfile
import unittest
from pathlib import Path

from check_asset_management import ROOT, version_errors


class AssetManagementVersionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.entry = self.root / 'skills/asset-management/demo/SKILL.md'
        self.entry.parent.mkdir(parents=True)
        self.write('0.4.0')
        self.row = {'name': 'demo', 'category': 'Asset Management', 'version': '0.4.0'}

    def write(self, version):
        self.entry.write_text('---\nname: demo\nmetadata:\n  aws-fsi-version: ' + version + '\n---\n# Demo\n')

    def test_current_64_package_versions_match(self):
        rows = json.loads((ROOT / 'catalog/skills-catalog.json').read_text())['skills']
        self.assertEqual(sum(row['category'] == 'Asset Management' for row in rows), 64)
        self.assertEqual(version_errors(ROOT, rows), [])

    def test_missing_and_nonstring_catalog_versions_fail(self):
        for value in (None, '', ' ', 0.4):
            with self.subTest(value=value):
                self.assertTrue(version_errors(self.root, [{**self.row, 'version': value}]))
        del self.row['version']
        self.assertTrue(version_errors(self.root, [self.row]))

    def test_stale_catalog_version_fails(self):
        errors = version_errors(self.root, [{**self.row, 'version': '0.2.0'}])
        self.assertTrue(any('version mismatch' in error for error in errors))

    def test_quoted_versions_and_prereleases_match(self):
        for source, version in [("'0.4.0'", '0.4.0'), ('"0.4.0"', '0.4.0'), ('0.4.0-rc.1', '0.4.0-rc.1')]:
            with self.subTest(source=source):
                self.write(source)
                self.assertEqual(version_errors(self.root, [{**self.row, 'version': version}]), [])

    def test_body_version_cannot_replace_missing_frontmatter_metadata(self):
        self.entry.write_text('---\nname: demo\n---\n  aws-fsi-version: 0.4.0\n')
        self.assertTrue(version_errors(self.root, [self.row]))

    def test_duplicate_metadata_is_not_silently_accepted(self):
        self.entry.write_text('---\nname: demo\nmetadata:\n  aws-fsi-version: 0.4.0\n  aws-fsi-version: 0.2.0\n---\n')
        self.assertTrue(version_errors(self.root, [self.row]))

    def test_missing_or_wrong_owner_catalog_record_fails(self):
        self.assertTrue(version_errors(self.root, []))
        self.assertTrue(version_errors(self.root, [{**self.row, 'category': 'Investment Research'}]))

    def test_adjacent_domains_are_not_subject_to_am_version_rules(self):
        other = self.root / 'skills/investment-research/other/SKILL.md'
        other.parent.mkdir(parents=True)
        other.write_text('---\nname: other\n---\n')
        self.assertEqual(version_errors(self.root, [self.row, {'name': 'other', 'category': 'Investment Research'}]), [])


if __name__ == '__main__':
    unittest.main()
