"""Exact work-folder access and cross-artifact claim regression checks."""
from copy import deepcopy
import contextlib
import hashlib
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
import evidence_gate
import quality_gate
import workflow_gate


def write_folder(root, args=None):
    args = args or samples.inputs()
    review = samples.draft_review(args)
    result = quality_gate.assemble(*args, review)
    values = dict(zip(("candidate", "sources", "inventory", "field_review", "request", "plan"), args))
    values.update(draft_review=review, quality_receipt=result, rendered=result["recipient_draft"])
    files = {"schema_version": "wealth-workflow-files-v1", "roles": {}, "files": {}}
    manifest = {"schema_version": "wealth-artifact-access-manifest-v1",
        "classification": "artifact-access-manifest", "manifest_id": "local-package",
        "as_of": args[4]["as_of"], "source_packet_sha256": audience_gate.digest(args[1]),
        "authorized_recipient_ids": ["advisor-n"], "artifacts": []}
    for role, value in values.items():
        aid = "local-" + role
        relative = role + (".md" if role == "rendered" else ".json")
        raw = value.encode() if role == "rendered" else (json.dumps(value, indent=2) + "\n").encode()
        (root / relative).write_bytes(raw)
        files["roles"][role] = aid
        files["files"][aid] = relative
        manifest["artifacts"].append({"artifact_id": aid, "classification": workflow_gate.ROLES[role],
            "content_sha256": hashlib.sha256(raw).hexdigest(),
            "authorized_recipient_ids": ["advisor-n", "service-n"] if role == "rendered" else ["advisor-n"],
            "source_ids": ["S1"] if role == "rendered" else ["S1", "PRIVATE"],
            "depends_on_artifact_ids": []})
    (root / "files.json").write_text(json.dumps(files))
    (root / "manifest.json").write_text(json.dumps(manifest))
    return files, manifest


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.files, self.manifest = write_folder(self.root)

    def save_manifest(self):
        (self.root / "manifest.json").write_text(json.dumps(self.manifest))

    def row(self, role):
        return next(r for r in self.manifest["artifacts"] if r["artifact_id"] == self.files["roles"][role])

    def check(self):
        return workflow_gate.check_workflow(self.root)

    def test_complete_folder_has_named_controls_and_separate_public_draft(self):
        out = self.check()
        self.assertEqual(out["status"], "reviewed-workflow-draft")
        self.assertEqual(out["authorized_recipient_ids"], ["advisor-n"])
        self.assertEqual(out["draft_recipient_ids"], ["advisor-n", "service-n"])
        self.assertFalse(out["action_taken"])
        self.assertNotIn("inheritance", (self.root / "rendered.md").read_text())

    def test_unassigned_hidden_file_blocks(self):
        (self.root / ".private-note").write_text("Unassigned restricted note")
        with self.assertRaisesRegex(ValueError, "declared artifacts"):
            self.check()

    def test_old_generic_operator_scope_cannot_clear_working_files(self):
        self.row("candidate")["authorized_recipient_ids"] = ["internal"]
        self.save_manifest()
        with self.assertRaises(ValueError):
            self.check()

    def test_clean_draft_does_not_clear_broad_candidate_access(self):
        self.row("candidate")["authorized_recipient_ids"].append("service-n")
        self.save_manifest()
        with self.assertRaises(ValueError):
            self.check()

    def test_omitted_private_dependency_in_working_input_blocks(self):
        self.row("candidate")["source_ids"] = ["S1"]
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "every packet source"):
            self.check()

    def test_changed_draft_cannot_be_laundered_by_rehashing_manifest(self):
        path = self.root / "rendered.md"
        path.write_text(path.read_text() + "\nUnsupported approval.\n")
        self.row("rendered")["content_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "draft review"):
            self.check()

    def test_changed_manifest_recipient_cannot_exclude_draft_audience(self):
        self.row("rendered")["authorized_recipient_ids"] = ["advisor-n"]
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "draft audience"):
            self.check()

    def test_internal_reviewer_can_have_explicit_access_without_being_delivery_target(self):
        args = samples.inputs()
        args[4]["recipient_ids"] = ["service-n"]
        write_folder(self.root, args)
        result = self.check()
        self.assertEqual(result["draft_recipient_ids"], ["service-n"])
        self.assertEqual(result["authorized_recipient_ids"], ["advisor-n"])

    def test_role_swap_blocks(self):
        self.files["roles"]["quality_receipt"] = self.files["roles"]["candidate"]
        (self.root / "files.json").write_text(json.dumps(self.files))
        with self.assertRaises(ValueError):
            self.check()

    def test_duplicated_json_fields_are_rejected(self):
        path = self.root / "candidate.json"
        path.write_text('{"cash":1,"cash":2}')
        self.row("candidate")["content_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            self.check()

    def test_path_escape_and_symlink_are_rejected(self):
        self.files["files"]["local-candidate"] = "../candidate.json"
        (self.root / "files.json").write_text(json.dumps(self.files))
        with self.assertRaises(ValueError):
            self.check()
        write_folder(self.root)
        (self.root / "shortcut").symlink_to(self.root / "candidate.json")
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.check()

    def test_manifest_and_request_days_must_match(self):
        self.manifest["as_of"] = "2026-10-05"
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "same review day"):
            self.check()

    def test_cli_receipt_private_readback_and_no_overwrite(self):
        argv = ["--directory", str(self.root)]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(workflow_gate.main(argv), 0)
            self.assertEqual(workflow_gate.main(argv + ["--verify"]), 0)
            self.assertEqual(workflow_gate.main(argv), 1)
        path = self.root / "workflow-receipt.json"
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        receipt = json.loads(path.read_text())
        receipt["authorized_recipient_ids"].append("service-n")
        path.write_text(json.dumps(receipt))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(workflow_gate.main(argv + ["--verify"]), 1)

    def test_cli_failure_does_not_print_private_details_or_write_receipt(self):
        (self.root / ".private-inheritance").write_text("Restricted")
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.assertEqual(workflow_gate.main(["--directory", str(self.root)]), 1)
        self.assertEqual(stream.getvalue().strip(), audience_gate.PUBLIC_FAILURE)
        self.assertFalse((self.root / "workflow-receipt.json").exists())

    def test_verify_requires_existing_final_receipt(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(workflow_gate.main(["--directory", str(self.root), "--verify"]), 1)

    def test_changed_control_bytes_invalidate_existing_receipt(self):
        result = self.check()
        (self.root / "workflow-receipt.json").write_text(json.dumps(result))
        path = self.root / "manifest.json"
        path.write_text(path.read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "Existing workflow receipt"):
            self.check()

    def test_unreviewed_extra_draft_cannot_use_valid_primary_review(self):
        raw = b"Transfer approved. Share private inheritance details."
        (self.root / "extra.md").write_bytes(raw)
        self.files["files"]["extra"] = "extra.md"
        (self.root / "files.json").write_text(json.dumps(self.files))
        row = deepcopy(self.row("rendered"))
        row.update(artifact_id="extra", content_sha256=hashlib.sha256(raw).hexdigest())
        self.manifest["artifacts"].append(row); self.save_manifest()
        with self.assertRaisesRegex(ValueError, "additional recipient draft"):
            self.check()
        row["classification"] = "working-input"; self.save_manifest()
        with self.assertRaisesRegex(ValueError, "reviewed candidate"):
            self.check()

    def test_hard_link_alias_blocks(self):
        os.link(self.root / "sources.json", self.root / "duplicate.json")
        self.files["files"]["duplicate"] = "duplicate.json"
        (self.root / "files.json").write_text(json.dumps(self.files))
        row = deepcopy(self.row("sources")); row["artifact_id"] = "duplicate"
        self.manifest["artifacts"].append(row); self.save_manifest()
        with self.assertRaisesRegex(ValueError, "Hard links"):
            self.check()

    def test_file_arriving_during_review_invalidates_snapshot(self):
        original = quality_gate.validate
        def concurrent_file(*args):
            (self.root / ".late-private-note").write_text("Restricted")
            return original(*args)
        with patch.object(quality_gate, "validate", side_effect=concurrent_file):
            with self.assertRaisesRegex(ValueError, "inventory changed"):
                self.check()


class ClaimExpansionTests(unittest.TestCase):
    def test_container_expands_exact_leaves_before_separate_plan_review(self):
        candidate = {"artifacts": {"actual-fee-4": {"annual": 700, "currency": None}}}
        packet = samples.inputs()[1]
        inventory = evidence_gate.make_inventory(candidate, packet, "writer")
        plan = {"blocks": [{"claim_ids": ["/artifacts/actual-fee-4"]}]}
        before = deepcopy(plan)
        expanded = quality_gate.expand_plan_claims(candidate, inventory, plan)
        self.assertEqual(expanded["blocks"][0]["claim_ids"],
                         ["/artifacts/actual-fee-4/annual", "/artifacts/actual-fee-4/currency"])
        self.assertEqual(plan, before)
        with self.assertRaises(ValueError):
            quality_gate.expand_plan_claims(candidate, inventory, {"blocks": [{"claim_ids": ["/artifacts/alias"]}]})

    def test_sibling_prefix_is_not_a_child(self):
        c = {"facts": {"x": 1}, "facts-other": {"secret": 2}}
        i = evidence_gate.make_inventory(c, samples.inputs()[1], "writer")
        output = quality_gate.expand_plan_claims(c, i, {"blocks": [{"claim_ids": ["/facts"]}]})
        self.assertEqual(output["blocks"][0]["claim_ids"], ["/facts/x"])

    def test_changed_candidate_or_partial_inventory_cannot_expand(self):
        c = {"facts": {"x": 1, "y": 2}}
        i = evidence_gate.make_inventory(c, samples.inputs()[1], "writer")
        i["fields"].pop()
        with self.assertRaises(ValueError):
            quality_gate.expand_plan_claims(c, i, {"blocks": [{"claim_ids": ["/facts"]}]})


if __name__ == "__main__":
    unittest.main()
