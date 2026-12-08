"""Actual-file finalization, explicit access declarations, and failed-state checks."""
from copy import deepcopy
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_wealth_p5_handoffs as samples

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared/wealth-quality"))
import audience_gate
import quality_gate
import workflow_gate


def write_reviewed_artifacts(root, recipient_ids=None):
    """Synthetic separately reviewed inputs; no control or declaration sidecar."""
    args = samples.inputs()
    args[4]["recipient_ids"] = recipient_ids or ["service-n"]
    review = samples.draft_review(args)
    result = quality_gate.assemble(*args, review)
    values = dict(zip(("candidate", "sources", "inventory", "field_review", "request", "plan"), args))
    values.update(draft_review=review, quality_receipt=result, rendered=result["recipient_draft"])
    declaration = {"schema_version": "wealth-workflow-declarations-v1", "manifest_id": "final-local-package",
        "as_of": args[4]["as_of"], "authorized_recipient_ids": ["advisor-n"], "roles": {}, "artifacts": []}
    for role, value in values.items():
        aid = "actual-" + role
        relative = role + (".md" if role == "rendered" else ".json")
        (root / relative).write_text(value if role == "rendered" else json.dumps(value, indent=2) + "\n")
        declaration["roles"][role] = aid
        declaration["artifacts"].append({"artifact_id": aid, "path": relative,
            "classification": workflow_gate.ROLES[role],
            "authorized_recipient_ids": ["advisor-n", "service-n"] if role == "rendered" and "service-n" in args[4]["recipient_ids"] else ["advisor-n"],
            "source_ids": ["S1"] if role == "rendered" and "service-n" in args[4]["recipient_ids"] else ["S1", "PRIVATE"],
            "depends_on_artifact_ids": []})
    return declaration


class WorkflowFinalizationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "work"
        self.root.mkdir()
        self.declaration = write_reviewed_artifacts(self.root)

    def row(self, role):
        return next(r for r in self.declaration["artifacts"] if r["artifact_id"] == self.declaration["roles"][role])

    def finalize(self):
        return workflow_gate.finalize_workflow(self.root, self.declaration)

    def test_prepare_is_read_only_and_not_semantic_clearance(self):
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        prepared = workflow_gate.prepare_workflow(self.root, self.declaration)
        self.assertEqual(prepared["status"], "prepared-unreviewed")
        self.assertEqual(prepared["semantic_review_status"], "not-assessed")
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})
        self.assertEqual(len(prepared["file_map"]["files"]), 9)
        self.assertNotIn("access_receipt", prepared)

    def test_complete_finalization_embeds_access_without_orphan(self):
        result = self.finalize()
        self.assertEqual(result["status"], "reviewed-workflow-draft")
        self.assertEqual(result["authorized_recipient_ids"], ["advisor-n"])
        self.assertEqual(result["draft_recipient_ids"], ["service-n"])
        self.assertEqual(result["access_receipt"]["status"], "declared-artifact-access-checked")
        self.assertEqual(len(list(self.root.iterdir())), 12)
        self.assertFalse((self.root / "access-receipt.json").exists())
        for name in ("files.json", "manifest.json", "workflow-receipt.json"):
            self.assertEqual((self.root / name).stat().st_mode & 0o777, 0o600)
        self.assertEqual(workflow_gate.check_workflow(self.root), result)

    def test_two_audiences_require_separate_complete_folders(self):
        first = self.finalize()
        other = self.base / "advisor"
        other.mkdir()
        declaration = write_reviewed_artifacts(other, ["advisor-n"])
        second = workflow_gate.finalize_workflow(other, declaration)
        self.assertNotIn("inheritance", (self.root / "rendered.md").read_text())
        self.assertIn("inheritance", (other / "rendered.md").read_text())
        self.assertEqual(first["draft_recipient_ids"], ["service-n"])
        self.assertEqual(second["draft_recipient_ids"], ["advisor-n"])
        self.assertNotEqual(first["file_sha256"]["actual-draft_review"], second["file_sha256"]["actual-draft_review"])

    def test_original_unlisted_access_receipt_pattern_blocks(self):
        path = self.root / "access-receipt.json"
        path.write_text('{"status":"declared-artifact-access-checked"}')
        with self.assertRaisesRegex(ValueError, "declared artifacts"):
            self.finalize()
        self.assertEqual(path.read_text(), '{"status":"declared-artifact-access-checked"}')
        self.assertFalse((self.root / "files.json").exists())

    def test_declaring_extra_diagnostic_is_not_semantic_review(self):
        (self.root / "access-receipt.json").write_text('{"status":"claimed-checked"}')
        row = deepcopy(self.row("inventory"))
        row.update(artifact_id="separate-access", path="access-receipt.json")
        self.declaration["artifacts"].append(row)
        prepared = workflow_gate.prepare_workflow(self.root, self.declaration)
        self.assertEqual(prepared["status"], "prepared-unreviewed")
        with self.assertRaisesRegex(ValueError, "reviewed candidate"):
            self.finalize()
        self.assertTrue((self.root / "files.json").exists())
        self.assertTrue((self.root / "manifest.json").exists())
        self.assertFalse((self.root / "workflow-receipt.json").exists())

    def test_any_existing_control_is_preserved_and_blocks(self):
        for name in ("files.json", "manifest.json", "workflow-receipt.json"):
            with self.subTest(name=name):
                path = self.root / name
                path.write_bytes(b"preexisting control")
                with self.assertRaisesRegex(ValueError, "new control"):
                    self.finalize()
                self.assertEqual(path.read_bytes(), b"preexisting control")
                path.unlink()

    def test_unlisted_hidden_and_missing_declared_files_block(self):
        path = self.root / ".restricted-note"
        path.write_text("Private")
        with self.assertRaisesRegex(ValueError, "declared artifacts"):
            self.finalize()
        path.unlink()
        (self.root / "rendered.md").unlink()
        with self.assertRaisesRegex(ValueError, "declared artifacts"):
            self.finalize()

    def test_changed_bytes_after_preparation_block_and_keep_partial_controls(self):
        original = workflow_gate.prepare_workflow
        def changed(*args, **kwargs):
            result = original(*args, **kwargs)
            path = self.root / "candidate.json"
            path.write_text(path.read_text() + "\n")
            return result
        with patch.object(workflow_gate, "prepare_workflow", side_effect=changed):
            with self.assertRaises(ValueError):
                self.finalize()
        self.assertTrue((self.root / "files.json").exists())
        self.assertTrue((self.root / "manifest.json").exists())
        self.assertFalse((self.root / "workflow-receipt.json").exists())

    def test_late_file_during_prepare_blocks_without_controls(self):
        original = audience_gate.check_artifact_access
        def late(*args, **kwargs):
            result = original(*args, **kwargs)
            (self.root / "late.json").write_text("{}")
            return result
        with patch.object(audience_gate, "check_artifact_access", side_effect=late):
            with self.assertRaisesRegex(ValueError, "changed during preparation"):
                self.finalize()
        self.assertFalse((self.root / "files.json").exists())

    def test_late_file_during_semantic_check_blocks(self):
        original = quality_gate.validate
        def late(*args, **kwargs):
            result = original(*args, **kwargs)
            (self.root / "late.json").write_text("{}")
            return result
        with patch.object(quality_gate, "validate", side_effect=late):
            with self.assertRaisesRegex(ValueError, "inventory changed"):
                self.finalize()
        self.assertFalse((self.root / "workflow-receipt.json").exists())

    def test_late_file_after_receipt_creation_fails_final_readback(self):
        original = workflow_gate._write_new_json
        def late(path, value):
            original(path, value)
            if path.name == "workflow-receipt.json":
                (self.root / "late.json").write_text("{}")
        with patch.object(workflow_gate, "_write_new_json", side_effect=late):
            with self.assertRaisesRegex(ValueError, "declared artifacts"):
                self.finalize()
        self.assertTrue((self.root / "workflow-receipt.json").exists())
        with self.assertRaises(ValueError):
            workflow_gate.check_workflow(self.root)

    def test_unknown_and_generic_people_block(self):
        for person in ("operator-only", "unknown-person"):
            self.row("candidate")["authorized_recipient_ids"] = [person]
            with self.assertRaises(ValueError):
                self.finalize()

    def test_known_person_without_private_permission_blocks(self):
        self.row("candidate")["authorized_recipient_ids"].append("service-n")
        with self.assertRaises(ValueError):
            self.finalize()

    def test_expired_supplied_permission_blocks(self):
        path = self.root / "sources.json"
        packet = json.loads(path.read_text())
        packet["sources"][0]["access"]["valid_until"] = "2026-10-03"
        path.write_text(json.dumps(packet))
        with self.assertRaises(ValueError):
            self.finalize()
        self.assertFalse((self.root / "files.json").exists())

    def test_fresh_hashes_cannot_clear_changed_draft_semantics(self):
        path = self.root / "rendered.md"
        path.write_text(path.read_text() + "\nTransfer approved.\n")
        with self.assertRaisesRegex(ValueError, "draft review"):
            self.finalize()
        self.assertTrue((self.root / "manifest.json").exists())
        self.assertFalse((self.root / "workflow-receipt.json").exists())

    def test_declared_second_draft_requires_its_own_workflow(self):
        (self.root / "second.md").write_bytes((self.root / "rendered.md").read_bytes())
        row = deepcopy(self.row("rendered"))
        row.update(artifact_id="second-draft", path="second.md")
        self.declaration["artifacts"].append(row)
        with self.assertRaisesRegex(ValueError, "additional recipient draft"):
            self.finalize()

    def test_incomplete_or_duplicate_declarations_do_not_infer_defaults(self):
        original = deepcopy(self.declaration)
        for key in ("source_ids", "authorized_recipient_ids", "classification"):
            self.declaration = deepcopy(original)
            del self.row("candidate")[key]
            with self.assertRaisesRegex(ValueError, "complete fields"):
                self.finalize()
        self.declaration = deepcopy(original)
        self.declaration["artifacts"].append(deepcopy(self.row("candidate")))
        with self.assertRaisesRegex(ValueError, "unique exact IDs"):
            self.finalize()

    def test_transitive_private_dependency_blocks_broad_draft(self):
        self.row("rendered")["depends_on_artifact_ids"] = [self.declaration["roles"]["candidate"]]
        with self.assertRaises(ValueError):
            self.finalize()

    def test_working_file_cannot_omit_private_source(self):
        self.row("candidate")["source_ids"] = ["S1"]
        with self.assertRaisesRegex(ValueError, "every packet source"):
            self.finalize()

    def test_role_classification_and_day_mismatch_block(self):
        self.row("candidate")["classification"] = "calculation-output"
        with self.assertRaisesRegex(ValueError, "classification"):
            self.finalize()
        self.row("candidate")["classification"] = "working-input"
        self.declaration["as_of"] = "2026-10-05"
        with self.assertRaisesRegex(ValueError, "same review day"):
            self.finalize()

    def test_alias_path_symlink_hardlink_and_control_collision_block(self):
        original = deepcopy(self.declaration)
        self.row("candidate")["path"] = "../candidate.json"
        with self.assertRaises(ValueError):
            self.finalize()
        self.declaration = deepcopy(original)
        self.row("candidate")["path"] = self.row("sources")["path"]
        with self.assertRaises(ValueError):
            self.finalize()
        self.declaration = deepcopy(original)
        self.row("candidate")["path"] = "files.json"
        with self.assertRaises(ValueError):
            self.finalize()
        self.declaration = deepcopy(original)
        extra = self.root / "alias.json"
        extra.symlink_to(self.root / "candidate.json")
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.finalize()
        extra.unlink()
        os.link(self.root / "candidate.json", extra)
        with self.assertRaisesRegex(ValueError, "Hard links"):
            self.finalize()

    def test_alias_controls_block(self):
        with self.assertRaisesRegex(ValueError, "distinct"):
            workflow_gate.finalize_workflow(self.root, self.declaration, files="same.json", manifest="same.json")

    def test_missing_review_blocks_and_preserves_originals(self):
        (self.root / "field_review.json").write_text("null\n")
        before = (self.root / "field_review.json").read_bytes()
        prepared = workflow_gate.prepare_workflow(self.root, self.declaration)
        self.assertEqual(prepared["semantic_review_status"], "not-assessed")
        with self.assertRaisesRegex(ValueError, "draft review"):
            self.finalize()
        self.assertEqual((self.root / "field_review.json").read_bytes(), before)
        self.assertTrue((self.root / "manifest.json").exists())
        self.assertFalse((self.root / "workflow-receipt.json").exists())

    def test_control_write_failure_does_not_delete_first_control(self):
        original = workflow_gate._write_new_json
        def fail(path, value):
            if path.name == "manifest.json":
                raise OSError("synthetic storage error")
            original(path, value)
        with patch.object(workflow_gate, "_write_new_json", side_effect=fail):
            with self.assertRaises(OSError):
                self.finalize()
        self.assertTrue((self.root / "files.json").exists())
        self.assertFalse((self.root / "manifest.json").exists())

    def test_cli_external_recipe_success_readback_and_no_overwrite(self):
        recipe = self.base / "declaration.json"
        recipe.write_text(json.dumps(self.declaration))
        args = ["--directory", str(self.root), "--declaration", str(recipe)]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(workflow_gate.main(args), 0)
            self.assertEqual(workflow_gate.main(["--directory", str(self.root), "--verify"]), 0)
            self.assertEqual(workflow_gate.main(args), 1)

    def test_cli_inside_recipe_duplicate_keys_and_private_failure_are_generic(self):
        recipe = self.root / "secret-declaration.json"
        recipe.write_text(json.dumps(self.declaration))
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.assertEqual(workflow_gate.main(["--directory", str(self.root), "--declaration", str(recipe)]), 1)
        self.assertEqual(stream.getvalue().strip(), audience_gate.PUBLIC_FAILURE)
        recipe = self.base / "declaration.json"
        recipe.write_text('{"schema_version":1,"schema_version":2}')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(workflow_gate.main(["--directory", str(self.root), "--declaration", str(recipe)]), 1)


if __name__ == "__main__":
    unittest.main()
