#!/usr/bin/env python3
"""Detached P7 representation tests; synthetic data, no model evaluation calls."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "shared/wealth-quality/evidence_gate.py"
spec = importlib.util.spec_from_file_location("wealth_p7_evidence_gate", SCRIPT)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def citation(packet, source_id):
    source = next(s for s in packet["sources"] if s["source_id"] == source_id)
    return {"source_id": source_id, "field": "content", "start": 0,
            "end": len(source["content"]), "quote": source["content"]}


def decision(review, pointer):
    return next(row for row in review["decisions"] if row["claim_id"] == pointer)


def rebind(c, p, inventory, review):
    fresh = gate.make_inventory(c, p, inventory["producer_id"])
    inventory.clear(); inventory.update(fresh)
    review.update({k: fresh[k] for k in ("candidate_sha256", "source_packet_sha256", "inventory_sha256")})


def fixture():
    packet = {"schema_version": gate.PACKET, "packet_id": "raw-river-7", "sources": [
        {"source_id": "AMOUNT-7", "reference": "Synthetic River custody extract",
         "content": "River account balance is USD 92000.", "data": {"amount": "92000"}},
        {"source_id": "COST-7", "reference": "Synthetic River annual fee quote",
         "content": "River account quote is 35 annual basis points; same constant balance for one full year.",
         "data": {"bps": "35"}},
        {"source_id": "STATE-7", "reference": "Synthetic River review register",
         "content": "RISK-Q7-8 has code liquidity-open. Review is pending; no approval record is supplied.",
         "data": {"origin_artifact_id": "RISK-Q7-8", "code": "liquidity-open"}},
    ]}
    c = {"local_metadata": {"schema_version": gate.LOCAL_METADATA,
                           "working_as_of": "2026-11-06", "basis_point_definition": gate.BASIS_POINT_DEFINITION,
                           "labels": [{"kind": "heading", "value": "Cost comparison"},
                                      {"kind": "check-id", "value": "costs"},
                                      {"kind": "issue-code", "value": "local-cost-review-open"}]},
         "input": {"amount": "92000", "bps": "35", "approval": None,
                   "origin_artifact_id": "RISK-Q7-8", "code": "liquidity-open"},
         "calculation": {"fee": "322"},
         "display": {"heading": "Cost comparison", "check_id": "costs",
                     "issues": [{"code": "local-cost-review-open"}]}}
    derivation = {"operation": "basis-points-amount", "operands": ["/input/amount", "/input/bps"], "unit": "USD"}
    template = {"segments": [{"literal": "Quoted annual fee USD "},
                              {"claim_id": "/calculation/fee", "format": "decimal-2"},
                              {"literal": ". Approval: "}, {"claim_id": "/input/approval"},
                              {"literal": ". Working date: "}, {"claim_id": "/local_metadata/working_as_of"}]}
    c["calculation_description"] = {"formula": gate.render_formula(c, derivation, c["calculation"]["fee"])}
    c["memo"] = {"text": gate.render_text(c, template)}
    inventory = gate.make_inventory(c, packet, "synthetic-preparer-7")
    review = {"schema_version": gate.REVIEW,
              **{k: inventory[k] for k in ("candidate_sha256", "source_packet_sha256", "inventory_sha256")},
              "reviewer": {"reviewer_id": "synthetic-peer-7", "kind": "model", "independent_from_producer": True},
              "reviewed_at": "2026-11-06T12:00:00Z", "review_reference": "synthetic-representation-regression",
              "decisions": []}
    for field in inventory["fields"]:
        pointer = field["claim_id"]
        row = {"claim_id": pointer, "classification": "supported", "verdict": "supported",
               "subject_check": "matched", "field_check": "matched", "evidence": [],
               "rationale": "Synthetic review of the exact River account fact or explicitly declared presentation field."}
        if pointer.startswith("/local_metadata/"):
            row.update(classification="local-metadata", subject_check="not-applicable")
            if pointer.startswith("/local_metadata/labels/"):
                row["evidence"] = [citation(packet, "COST-7")]
        elif pointer.startswith("/input/"):
            key = pointer.rsplit("/", 1)[1]
            if key == "approval":
                row.update(classification="unknown", evidence=[citation(packet, "STATE-7")])
            else:
                row["value_binding"] = {"source_id": "AMOUNT-7" if key == "amount" else "COST-7" if key == "bps" else "STATE-7", "pointer": "/data/" + key}
        elif pointer == "/calculation/fee":
            row.update(classification="derived", derivation=derivation)
        elif pointer.startswith("/display/"):
            index = 0 if pointer.endswith("heading") else 1 if pointer.endswith("check_id") else 2
            row.update(classification="local-reference", subject_check="not-applicable",
                       local_binding={"pointer": f"/local_metadata/labels/{index}/value"})
        elif pointer.endswith("/formula"):
            row.update(classification="formula-text", formula_binding={"claim_id": "/calculation/fee"})
        else:
            row.update(classification="templated-text", text_template=template,
                       evidence=[citation(packet, "COST-7"), citation(packet, "STATE-7")],
                       rationale="The literal prose states only the supplied annual quote and absent approval; no human review is asserted. Referenced amounts, uncertainty and working date retain their distinct meanings.")
        review["decisions"].append(row)
    return c, packet, inventory, review


class P7RepresentationTests(unittest.TestCase):
    def setUp(self):
        self.c, self.p, self.i, self.r = fixture()

    def output(self):
        return gate.check(self.c, self.p, self.i, self.r)

    def blocked(self, pointer):
        out = self.output()
        self.assertEqual("blocked", out["status"])
        self.assertIsNone(out["projected_input"])
        self.assertIn(pointer, out["withheld_claim_ids"])
        self.assertEqual([], gate.validate_receipt(out, self.c, self.p, self.i, self.r))
        return out

    def refresh(self):
        rebind(self.c, self.p, self.i, self.r)

    def test_complete_supported_representation(self):
        out = self.output()
        self.assertEqual("reviewed-for-draft", out["status"])
        self.assertEqual(self.c, out["projected_input"])
        self.assertEqual([], gate.validate_receipt(out, self.c, self.p, self.i, self.r))
        self.assertFalse(out["identity_authenticated"])
        self.assertFalse(out["professional_approval"])

    def test_exact_formula_has_no_manufactured_source_constant(self):
        self.assertEqual("basis-points-amount(92000, 35) = 322 USD", self.c["calculation_description"]["formula"])

    def test_formula_inherits_both_numeric_sources(self):
        row = next(r for r in self.output()["claim_reviews"] if r["claim_id"].endswith("/formula"))
        self.assertEqual(["AMOUNT-7", "COST-7"], row["source_ids"])

    def test_text_inherits_literals_all_dependencies_and_unknown_context(self):
        row = next(r for r in self.output()["claim_reviews"] if r["claim_id"] == "/memo/text")
        self.assertEqual(["AMOUNT-7", "COST-7", "STATE-7"], row["source_ids"])
        self.assertEqual("Quoted annual fee USD 322.00. Approval: unknown. Working date: 2026-11-06", self.c["memo"]["text"])

    def test_local_reference_inherits_declaration_evidence(self):
        rows = {r["claim_id"]: r for r in self.output()["claim_reviews"]}
        self.assertEqual(["COST-7"], rows["/display/check_id"]["source_ids"])
        self.assertEqual("reviewed-local-declaration-reference-only", rows["/display/check_id"]["assurance"])

    def test_genuine_origin_code_remains_source_bound(self):
        row = next(r for r in self.output()["claim_reviews"] if r["claim_id"] == "/input/code")
        self.assertEqual("supported", row["classification"])
        self.assertEqual(["STATE-7"], row["source_ids"])

    def test_changed_label_value_requires_rebinding_and_matching(self):
        self.c["display"]["heading"] = "Approved account"
        self.refresh(); self.blocked("/display/heading")

    def test_changed_declaration_invalidates_bound_review(self):
        self.c["local_metadata"]["labels"][0]["value"] = "Other"
        self.blocked("/display/heading")

    def test_declaration_kind_mismatch_blocks_reference(self):
        self.c["local_metadata"]["labels"][0]["kind"] = "check-id"
        self.c["local_metadata"]["labels"][0]["value"] = "costs"
        self.refresh(); self.blocked("/display/heading")

    def test_unreviewed_declaration_blocks_reference(self):
        decision(self.r, "/local_metadata/labels/1/value")["verdict"] = "unreviewed"
        self.blocked("/display/check_id")

    def test_unreviewed_kind_blocks_reference(self):
        decision(self.r, "/local_metadata/labels/1/kind")["verdict"] = "unreviewed"
        self.blocked("/display/check_id")

    def test_reference_requires_reserved_exact_pointer(self):
        for pointer in ("/input/bps", "/local_metadata/labels/01/value", "/local_metadata/labels/0/kind"):
            with self.subTest(pointer=pointer):
                decision(self.r, "/display/check_id")["local_binding"] = {"pointer": pointer}
                self.blocked("/display/check_id")

    def test_local_reference_cannot_populate_approval(self):
        row = decision(self.r, "/input/approval")
        row.update(classification="local-reference", local_binding={"pointer": "/local_metadata/labels/0/value"})
        self.c["input"]["approval"] = "Cost comparison"
        self.refresh(); self.blocked("/input/approval")

    def test_local_issue_cannot_replace_nonlocal_origin_code(self):
        row = decision(self.r, "/input/code")
        row.pop("value_binding")
        row.update(classification="local-reference", local_binding={"pointer": "/local_metadata/labels/2/value"})
        self.c["input"]["code"] = "local-cost-review-open"
        self.refresh(); self.blocked("/input/code")

    def test_local_issue_requires_explicit_local_prefix(self):
        self.c["local_metadata"]["labels"][2]["value"] = "liquidity-open"
        self.c["display"]["issues"][0]["code"] = "liquidity-open"
        self.refresh(); self.blocked("/display/issues/0/code")

    def test_local_issue_under_upstream_collection_is_blocked(self):
        self.c["display"]["upstream_issues"] = self.c["display"].pop("issues")
        decision(self.r, "/display/issues/0/code")["claim_id"] = "/display/upstream_issues/0/code"
        self.refresh(); self.blocked("/display/upstream_issues/0/code")

    def check_enclosing_origin(self, through_array):
        self.c["display"]["issues"] = [{"origin_artifact_id": "RISK-Q7-8", "details":
            [{"code": "local-cost-review-open"}] if through_array else {"code": "local-cost-review-open"}}]
        path = "/display/issues/0/details/" + ("0/" if through_array else "") + "code"
        decision(self.r, "/display/issues/0/code")["claim_id"] = path
        row = copy.deepcopy(decision(self.r, "/input/origin_artifact_id"))
        row["claim_id"] = "/display/issues/0/origin_artifact_id"
        self.r["decisions"].append(row)
        self.refresh(); self.blocked(path)

    def test_local_issue_cannot_hide_origin_through_nested_object(self):
        self.check_enclosing_origin(False)

    def test_local_issue_cannot_hide_origin_through_nested_array(self):
        self.check_enclosing_origin(True)

    def test_arbitrary_factual_extensions_to_metadata_block(self):
        self.c["local_metadata"]["labels"][0]["approval"] = True
        self.refresh(); self.blocked("/display/heading")

    def test_fixed_math_definition_cannot_change(self):
        self.c["local_metadata"]["basis_point_definition"] = "1 basis point = 1/100; approved fee"
        self.refresh(); self.blocked("/local_metadata/basis_point_definition")

    def test_unmigrated_heading_is_not_new_legacy_whitelist(self):
        row = decision(self.r, "/display/heading"); row.pop("local_binding"); row["classification"] = "local-label"
        self.blocked("/display/heading")

    def test_working_date_cannot_be_used_as_source_observation_metadata(self):
        self.c["input"]["as_of"] = self.c["local_metadata"]["working_as_of"]
        row = copy.deepcopy(decision(self.r, "/local_metadata/working_as_of")); row["claim_id"] = "/input/as_of"
        self.r["decisions"].append(row)
        self.refresh(); self.blocked("/input/as_of")

    def test_text_cannot_render_wrong_amount(self):
        self.c["memo"]["text"] = self.c["memo"]["text"].replace("322.00", "323.00")
        self.refresh(); self.blocked("/memo/text")

    def test_formula_cannot_render_wrong_operation_or_result(self):
        self.c["calculation_description"]["formula"] = "basis-points-amount(92000, 35) = 323 USD"
        self.refresh(); self.blocked("/calculation_description/formula")

    def test_formula_requires_reviewed_derived_operand(self):
        decision(self.r, "/calculation_description/formula")["formula_binding"] = {"claim_id": "/input/amount"}
        self.blocked("/calculation_description/formula")

    def test_formula_inherits_blocked_numeric_dependency(self):
        decision(self.r, "/input/bps")["verdict"] = "unreviewed"
        self.blocked("/calculation_description/formula")
        self.blocked("/memo/text")

    def test_formula_binding_only_allowed_on_formula_leaf(self):
        self.c["calculation_description"]["amount"] = self.c["calculation_description"].pop("formula")
        decision(self.r, "/calculation_description/formula")["claim_id"] = "/calculation_description/amount"
        self.refresh(); self.blocked("/calculation_description/amount")

    def test_text_requires_matched_subject(self):
        decision(self.r, "/memo/text")["subject_check"] = "not-applicable"
        self.blocked("/memo/text")

    def test_literals_require_own_citations_not_only_inherited_sources(self):
        decision(self.r, "/memo/text")["evidence"] = []
        self.blocked("/memo/text")

    def test_literal_only_template_is_not_an_exemption(self):
        decision(self.r, "/memo/text")["text_template"] = {"segments": [{"literal": self.c["memo"]["text"]}]}
        self.blocked("/memo/text")

    def test_reviewer_rejection_blocks_approval_smuggling_in_literal(self):
        row = decision(self.r, "/memo/text")
        row["text_template"]["segments"][0]["literal"] = "Client approved the fee USD "
        row["verdict"] = "unsupported"
        row["rationale"] = "Supplied records do not establish client approval; reject the added literal assertion."
        self.c["memo"]["text"] = gate.render_text(self.c, row["text_template"])
        self.refresh(); self.blocked("/memo/text")

    def test_honest_boundary_false_semantic_judgment_cannot_be_machine_detected(self):
        row = decision(self.r, "/memo/text")
        row["text_template"]["segments"][0]["literal"] = "Client approved the fee USD "
        self.c["memo"]["text"] = gate.render_text(self.c, row["text_template"])
        self.refresh()
        # The inaccurate separate judgment is intentionally retained to expose the
        # documented limit: exact rendering is not entailment or authentication.
        self.assertEqual("reviewed-for-draft", self.output()["status"])
        self.assertFalse(self.output()["professional_approval"])

    def test_template_cannot_reclassify_origin_or_approval_leaf(self):
        for pointer in ("/input/origin_artifact_id", "/input/approval"):
            with self.subTest(pointer=pointer):
                row = decision(self.r, pointer)
                row.pop("value_binding", None)
                row.update(classification="templated-text", text_template={"segments": [{"claim_id": "/input/amount"}]})
                self.blocked(pointer)

    def test_decimal_display_cannot_implicitly_round(self):
        with self.assertRaises(ValueError):
            gate.render_text({"value": "1.235"}, {"segments": [{"claim_id": "/value", "format": "decimal-2"}]})
        self.assertEqual("1.20", gate.render_text({"value": "1.200"}, {"segments": [{"claim_id": "/value", "format": "decimal-2"}]}))

    def test_plain_unknown_and_boolean_are_explicit(self):
        self.assertEqual("unknown/false", gate.render_text({"x": None, "y": False}, {"segments": [
            {"claim_id": "/x"}, {"literal": "/"}, {"claim_id": "/y"}]}))

    def test_unknown_cannot_be_rendered_as_money(self):
        with self.assertRaises(ValueError):
            gate.render_text({"x": None}, {"segments": [{"claim_id": "/x", "format": "decimal-2"}]})

    def test_containers_and_missing_paths_cannot_hide_unreviewed_fields(self):
        for pointer in ("/input", "/absent"):
            with self.subTest(pointer=pointer):
                decision(self.r, "/memo/text")["text_template"] = {"segments": [{"claim_id": pointer}]}
                self.blocked("/memo/text")

    def test_empty_container_is_not_a_text_scalar(self):
        with self.assertRaises(ValueError):
            gate.render_text({"x": []}, {"segments": [{"claim_id": "/x"}]})

    def test_formula_cycle_blocks_without_crash(self):
        decision(self.r, "/calculation_description/formula")["formula_binding"] = {"claim_id": "/calculation_description/formula"}
        self.blocked("/calculation_description/formula")

    def test_text_cycle_blocks_without_crash(self):
        decision(self.r, "/memo/text")["text_template"] = {"segments": [{"claim_id": "/memo/text"}]}
        self.blocked("/memo/text")

    def test_representation_values_cannot_feed_financial_arithmetic(self):
        for pointer in ("/display/check_id", "/calculation_description/formula", "/memo/text", "/local_metadata/basis_point_definition"):
            with self.subTest(pointer=pointer):
                decision(self.r, "/calculation/fee")["derivation"]["operands"] = [pointer, "/input/bps"]
                self.blocked("/calculation/fee")

    def test_extra_rendering_fields_and_formats_block(self):
        for segment in ({"literal": "x", "claim_id": "/input/amount"},
                        {"claim_id": "/input/amount", "format": "evaluate-python"},
                        {"claim_id": "/input/amount", "precision": 2}, None):
            with self.subTest(segment=segment):
                decision(self.r, "/memo/text")["text_template"] = {"segments": [segment]}
                self.blocked("/memo/text")

    def test_binding_classification_mismatch_blocks(self):
        decision(self.r, "/memo/text")["classification"] = "supported"
        self.blocked("/memo/text")

    def test_review_omission_blocks_whole_candidate(self):
        self.r["decisions"].pop()
        self.blocked("/memo/text")

    def test_typed_receipt_tamper_remains_detected(self):
        out = self.output(); out["identity_authenticated"] = 0
        self.assertTrue(gate.validate_receipt(out, self.c, self.p, self.i, self.r))

    def test_cli_serialization_works_with_all_new_classes(self):
        with tempfile.TemporaryDirectory(prefix="wealth-p7-evidence-") as tmp:
            folder = Path(tmp)
            for name, value in (("candidate", self.c), ("sources", self.p), ("inventory", self.i), ("review", self.r)):
                (folder / (name + ".json")).write_text(json.dumps(value))
            args = [part for name in ("candidate", "sources", "inventory", "review") for part in ("--" + name, str(folder / (name + ".json")))]
            run = subprocess.run([sys.executable, "-B", str(SCRIPT), "check", *args], capture_output=True, text=True)
            self.assertEqual(0, run.returncode, run.stdout + run.stderr)
            self.assertEqual("reviewed-for-draft", json.loads(run.stdout)["status"])


if __name__ == "__main__":
    unittest.main()
