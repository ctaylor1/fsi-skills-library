#!/usr/bin/env python3
"""P6 evidence binding and representation checks using fresh synthetic records."""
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
spec = importlib.util.spec_from_file_location("wealth_p6_evidence_gate", SCRIPT)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def fixture():
    packet = {
        "schema_version": gate.PACKET, "packet_id": "raw-valley-41",
        "recipients": [{"recipient_id": "advisor-valley", "kind": "person"}],
        "sources": [
            {"source_id": "CUST", "reference": "Synthetic transaction statement, 2026-11-03",
             "content": "Proposed gross proceeds are 9650.00. Currency is not supplied.",
             "data": {"gross": "9650.00"}},
            {"source_id": "FEE", "reference": "Synthetic fee quote, 2026-11-04",
             "content": "Proposed transaction fee is 24.75.", "data": {"fee": "24.75"}},
        ],
    }
    candidate = gate.bundle_artifacts({
        "trade-input": {"gross": "9650.00", "fee": "24.75", "currency": None},
        "calculation": {"net": "9625.25"},
    })
    candidate["local_metadata"] = {
        "schema_version": gate.LOCAL_METADATA, "artifact_kind": "review-packet",
        "label": "Working transaction comparison", "working_as_of": "2026-11-05",
        "delivery_status": "not-delivered",
        "file_references": [{"path": "working/input.json", "role": "candidate"},
                            {"path": "resources/raw.json", "role": "source-packet"}],
    }
    candidate["packet_context"] = {
        "packet_id": packet["packet_id"], "schema_version": packet["schema_version"],
        "source_ids": ["CUST", "FEE"], "source_reference": packet["sources"][0]["reference"],
        "authorized_recipient_ids": ["advisor-valley"],
    }
    inventory = gate.make_inventory(candidate, packet, "synthetic-extractor")
    review = {
        "schema_version": gate.REVIEW,
        **{k: inventory[k] for k in ("candidate_sha256", "source_packet_sha256", "inventory_sha256")},
        "reviewer": {"reviewer_id": "synthetic-peer", "kind": "human", "independent_from_producer": True},
        "reviewed_at": "2026-11-05T14:00:00Z", "review_reference": "synthetic-field-review-41",
        "decisions": [],
    }
    packet_pointers = {
        "/packet_context/packet_id": "/packet_id",
        "/packet_context/schema_version": "/schema_version",
        "/packet_context/source_ids/0": "/sources/0/source_id",
        "/packet_context/source_ids/1": "/sources/1/source_id",
        "/packet_context/source_reference": "/sources/0/reference",
        "/packet_context/authorized_recipient_ids/0": "/recipients/0/recipient_id",
    }
    for field in inventory["fields"]:
        path = field["claim_id"]
        row = {"claim_id": path, "classification": "supported", "verdict": "supported",
               "subject_check": "matched", "field_check": "matched", "evidence": [],
               "rationale": "Synthetic review of this declared field and its exact detached context."}
        if path.startswith("/local_metadata/"):
            row.update(classification="local-metadata", subject_check="not-applicable")
        elif path in packet_pointers:
            row.update(classification="packet-metadata", packet_binding={"pointer": packet_pointers[path]})
        elif path.endswith("/currency"):
            row.update(classification="unknown", rationale="Missing currency remains null; no inference from location.")
        elif path == "/artifacts/calculation/net":
            row.update(classification="derived", derivation={
                "operation": "difference", "operands": ["/artifacts/trade-input/gross", "/artifacts/trade-input/fee"],
                "unit": "supplied units; currency unspecified"})
        else:
            key = path.rsplit("/", 1)[1]
            row["value_binding"] = {"source_id": "CUST" if key == "gross" else "FEE", "pointer": "/data/" + key}
        review["decisions"].append(row)
    return candidate, packet, inventory, review


def decision(review, pointer):
    return next(row for row in review["decisions"] if row["claim_id"] == pointer)


def rebind(candidate, packet, inventory, review):
    fresh = gate.make_inventory(candidate, packet, inventory["producer_id"])
    inventory.clear(); inventory.update(fresh)
    review.update({k: inventory[k] for k in ("candidate_sha256", "source_packet_sha256", "inventory_sha256")})


class EvidenceRepresentationTests(unittest.TestCase):
    def setUp(self):
        self.c, self.p, self.i, self.r = fixture()

    def run_gate(self):
        return gate.check(self.c, self.p, self.i, self.r)

    def assert_blocked(self, pointer=None):
        out = self.run_gate()
        self.assertEqual("blocked", out["status"])
        self.assertIsNone(out["projected_input"])
        if pointer:
            self.assertIn(pointer, out["withheld_claim_ids"])
        return out

    def test_complete_bundle_preserves_unknowns_and_independent_economics(self):
        out = self.run_gate()
        self.assertEqual("reviewed-for-draft", out["status"])
        self.assertEqual(self.c, out["projected_input"])
        self.assertIsNone(out["projected_input"]["artifacts"]["trade-input"]["currency"])
        net = next(r for r in out["reviewed_fields"] if r["claim_id"] == "/artifacts/calculation/net")
        self.assertEqual("9625.25", net["value"])
        self.assertEqual(["CUST", "FEE"], net["source_ids"])
        self.assertEqual([], gate.validate_receipt(out, self.c, self.p, self.i, self.r))
        self.assertFalse(out["professional_approval"])

    def test_local_metadata_is_explicitly_not_source_assurance(self):
        rows = [r for r in self.run_gate()["claim_reviews"] if r["claim_id"].startswith("/local_metadata/")]
        self.assertTrue(rows)
        self.assertTrue(all(r["assurance"] == "reviewed-local-declaration-only" for r in rows))
        self.assertTrue(all(r["source_ids"] == [] for r in rows))

    def test_local_metadata_can_retain_sensitive_context_citation(self):
        row = decision(self.r, "/local_metadata/label")
        quote = "Proposed transaction fee"
        row["evidence"] = [{"source_id": "FEE", "field": "content", "start": 0,
                            "end": len(quote), "quote": quote}]
        out = self.run_gate()
        self.assertEqual("reviewed-for-draft", out["status"])
        self.assertEqual(["FEE"], next(r for r in out["claim_reviews"] if r["claim_id"] == row["claim_id"])["source_ids"])

    def test_local_namespace_cannot_exempt_financial_or_origin_fields(self):
        for name, value in (("currency", "USD"), ("loss_capacity", 60000),
                            ("artifact_id", "UNSUPPLIED-UPSTREAM"), ("approved", True),
                            ("reviewer", "Pat"), ("priority", 1)):
            with self.subTest(name=name):
                c, p, i, r = fixture(); c["local_metadata"][name] = value
                row = copy.deepcopy(decision(r, "/local_metadata/label")); row["claim_id"] = "/local_metadata/" + name
                r["decisions"].append(row); rebind(c, p, i, r)
                out = gate.check(c, p, i, r)
                self.assertEqual("blocked", out["status"])
                self.assertIn(row["claim_id"], out["withheld_claim_ids"])

    def test_factual_path_cannot_be_relabeled_local_metadata(self):
        row = decision(self.r, "/artifacts/trade-input/gross")
        row.pop("value_binding"); row.update(classification="local-metadata", subject_check="not-applicable")
        self.assert_blocked(row["claim_id"])

    def test_unsupported_currency_stays_blocked_beside_valid_metadata(self):
        self.c["artifacts"]["trade-input"]["currency"] = "USD"
        row = decision(self.r, "/artifacts/trade-input/currency")
        row.update(classification="supported", verdict="unsupported")
        rebind(self.c, self.p, self.i, self.r)
        self.assert_blocked(row["claim_id"])

    def test_local_metadata_requires_review_and_cannot_be_arithmetic(self):
        decision(self.r, "/local_metadata/label")["verdict"] = "unreviewed"
        self.assert_blocked("/local_metadata/label")
        decision(self.r, "/local_metadata/label")["verdict"] = "supported"
        decision(self.r, "/artifacts/calculation/net")["derivation"]["operands"] = ["/local_metadata/label"]
        self.assert_blocked("/artifacts/calculation/net")

    def test_local_posture_and_dates_cannot_claim_delivery_or_invalid_date(self):
        for key, value in (("delivery_status", "delivered"), ("delivery_status", True),
                           ("working_as_of", "2026-02-30"), ("working_as_of", "20261105"),
                           ("artifact_kind", "approved-advice"), ("schema_version", "unknown")):
            with self.subTest(key=key, value=value):
                c, p, i, r = fixture(); c["local_metadata"][key] = value; rebind(c, p, i, r)
                self.assertEqual("blocked", gate.check(c, p, i, r)["status"])

    def test_local_paths_are_not_network_or_traversal_claims(self):
        for path in ("/private/input.json", "../input.json", "a/../../input.json", "https://example.com/input", "C:\\input", "a\nsecret", "."):
            with self.subTest(path=path):
                c, p, i, r = fixture(); c["local_metadata"]["file_references"][0]["path"] = path; rebind(c, p, i, r)
                self.assertEqual("blocked", gate.check(c, p, i, r)["status"])

    def test_packet_identity_retains_all_source_dependencies(self):
        rows = {r["claim_id"]: r for r in self.run_gate()["claim_reviews"]}
        for pointer in ("/packet_context/packet_id", "/packet_context/schema_version", "/packet_context/authorized_recipient_ids/0"):
            self.assertEqual(["CUST", "FEE"], rows[pointer]["source_ids"])
            self.assertEqual("packet-metadata", rows[pointer]["classification"])
        self.assertEqual(["CUST"], rows["/packet_context/source_reference"]["source_ids"])
        self.assertEqual(["FEE"], rows["/packet_context/source_ids/1"]["source_ids"])

    def test_packet_id_and_reference_mismatch_block_even_with_supported_verdict(self):
        for key in ("packet_id", "source_reference"):
            c, p, i, r = fixture(); c["packet_context"][key] = "invented"; rebind(c, p, i, r)
            out = gate.check(c, p, i, r)
            self.assertIn("/packet_context/" + key, out["withheld_claim_ids"])

    def test_packet_binding_cannot_populate_origin_or_client_facts(self):
        for name in ("artifact_id", "upstream_artifact_id", "account_id", "household_id", "currency", "priority"):
            with self.subTest(name=name):
                c, p, i, r = fixture(); c[name] = p["packet_id"]
                row = copy.deepcopy(decision(r, "/packet_context/packet_id")); row["claim_id"] = "/" + name
                r["decisions"].append(row); rebind(c, p, i, r)
                self.assertIn(row["claim_id"], gate.check(c, p, i, r)["withheld_claim_ids"])

    def test_packet_binding_does_not_bypass_evidence_classification(self):
        row = decision(self.r, "/packet_context/packet_id"); row["classification"] = "supported"
        self.assert_blocked(row["claim_id"])

    def test_packet_data_content_and_access_are_not_metadata_exemptions(self):
        for pointer in ("/sources/0/data/gross", "/sources/0/content", "/sources/0/access", "", "/sources"):
            c, p, i, r = fixture(); decision(r, "/packet_context/packet_id")["packet_binding"]["pointer"] = pointer
            self.assertEqual("blocked", gate.check(c, p, i, r)["status"])

    def test_source_reference_cannot_bind_from_wrong_row(self):
        decision(self.r, "/packet_context/source_reference")["packet_binding"]["pointer"] = "/sources/1/reference"
        self.assert_blocked("/packet_context/source_reference")

    def test_recipient_registry_requires_unique_explicit_people(self):
        for change in (lambda p: p["recipients"].append(copy.deepcopy(p["recipients"][0])),
                       lambda p: p["recipients"][0].update(kind="group"),
                       lambda p: p.update(recipients=[])):
            c, p, i, r = fixture(); change(p); rebind(c, p, i, r)
            self.assertIn("/packet_context/authorized_recipient_ids/0", gate.check(c, p, i, r)["withheld_claim_ids"])

    def test_packet_binding_requires_subject_and_field_review(self):
        for key, value in (("subject_check", "not-applicable"), ("field_check", "mismatch"), ("verdict", "unreviewed")):
            c, p, i, r = fixture(); decision(r, "/packet_context/packet_id")[key] = value
            self.assertEqual("blocked", gate.check(c, p, i, r)["status"])

    def test_packet_metadata_cannot_supply_arithmetic_operand(self):
        decision(self.r, "/artifacts/calculation/net")["derivation"]["operands"] = ["/packet_context/packet_id"]
        self.assert_blocked("/artifacts/calculation/net")

    def test_packet_changes_invalidate_existing_review(self):
        self.p["packet_id"] = "another-packet"
        self.assert_blocked()

    def test_cross_artifact_derived_claim_requires_complete_dependencies(self):
        decision(self.r, "/artifacts/trade-input/fee")["verdict"] = "unreviewed"
        out = self.assert_blocked("/artifacts/calculation/net")
        self.assertIn("/artifacts/trade-input/fee", out["withheld_claim_ids"])

    def test_cross_artifact_value_mutation_cannot_reuse_review(self):
        self.c["artifacts"]["calculation"]["net"] = "9650.00"
        self.assert_blocked()
        rebind(self.c, self.p, self.i, self.r)
        self.assert_blocked("/artifacts/calculation/net")

    def test_bundle_preserves_exact_addresses_and_never_invents_origins(self):
        raw = {"input/A~1": {"value": "7"}, "calc-Z": {"total": "7"}}
        bundled = gate.bundle_artifacts(raw)
        self.assertEqual({"artifacts": raw}, bundled)
        inv = gate.make_inventory(bundled, self.p, "extractor")
        self.assertIn("/artifacts/input~1A~01/value", [r["claim_id"] for r in inv["fields"]])
        raw["input/A~1"]["value"] = "9"
        self.assertEqual("7", bundled["artifacts"]["input/A~1"]["value"])
        self.assertNotIn("status", bundled)
        self.assertNotIn("artifact_id", bundled)

    def test_bundle_rejects_missing_or_nonobject_artifacts(self):
        for value in (None, [], {}, {"": {"a": 1}}, {"a": {}}, {"a": [1]}, {"a": None}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                gate.bundle_artifacts(value)

    def test_new_metadata_receipt_tampering_is_reconstructed(self):
        out = self.run_gate()
        row = next(r for r in out["claim_reviews"] if r["claim_id"] == "/packet_context/packet_id")
        row["source_ids"] = []
        self.assertTrue(gate.validate_receipt(out, self.c, self.p, self.i, self.r))

    def test_malformed_metadata_and_bindings_block_without_crash(self):
        for value in (None, False, 1, "", [], {}, {"pointer": []}, {"pointer": "/sources/00/source_id"}):
            with self.subTest(value=value):
                c, p, i, r = fixture(); decision(r, "/packet_context/packet_id")["packet_binding"] = value
                self.assertEqual("blocked", gate.check(c, p, i, r)["status"])
        for key in ("artifact_kind", "file_references", "working_as_of", "label"):
            c, p, i, r = fixture(); c["local_metadata"][key] = []
            # Rebuild a complete decision inventory even when the field shape changes.
            fresh = gate.make_inventory(c, p, i["producer_id"])
            by_id = {d["claim_id"]: d for d in r["decisions"]}
            template = copy.deepcopy(decision(r, "/local_metadata/label"))
            r["decisions"] = [by_id.get(f["claim_id"], dict(template, claim_id=f["claim_id"])) for f in fresh["fields"]]
            rebind(c, p, i, r)
            expected = "reviewed-for-draft" if key == "file_references" else "blocked"
            self.assertEqual(expected, gate.check(c, p, i, r)["status"])

    def test_cli_bundle_and_full_review_roundtrip(self):
        with tempfile.TemporaryDirectory(prefix="wealth-p6-evidence-") as temp:
            folder = Path(temp); raw = {"input": {"observed": None}, "calculation": {"result": None}}
            mapping = folder / "artifacts.json"; mapping.write_text(json.dumps(raw))
            run = subprocess.run([sys.executable, "-B", str(SCRIPT), "bundle", "--artifacts", str(mapping)], capture_output=True, text=True)
            self.assertEqual(0, run.returncode, run.stdout + run.stderr)
            self.assertEqual({"artifacts": raw}, json.loads(run.stdout))
            for name, value in (("candidate", self.c), ("sources", self.p), ("inventory", self.i), ("review", self.r)):
                (folder / (name + ".json")).write_text(json.dumps(value))
            common = sum((["--" + name, str(folder / (name + ".json"))] for name in ("candidate", "sources", "inventory", "review")), [])
            run = subprocess.run([sys.executable, "-B", str(SCRIPT), "check", *common], capture_output=True, text=True)
            self.assertEqual(0, run.returncode, run.stdout + run.stderr)
            self.assertEqual("reviewed-for-draft", json.loads(run.stdout)["status"])

    def test_legacy_example_remains_compatible(self):
        args = gate.example(); out = gate.check(*args)
        self.assertEqual("reviewed-for-draft", out["status"])
        self.assertEqual([], gate.validate_receipt(out, *args))


class BasisPointConversionTests(unittest.TestCase):
    def args(self, bps="45", amount="2.25"):
        c, p, i, r = gate.example()
        c.update(quoted_basis_points=bps, quoted_fee=amount)
        p["sources"][0]["data"]["quoted_basis_points"] = bps
        p["sources"][0]["content"] += " Supplied fee quote is " + bps + " basis points."
        rebind(c, p, i, r)
        common = {"verdict": "supported", "subject_check": "matched", "field_check": "matched",
                  "evidence": [], "rationale": "Synthetic fee quote and same supplied balance; exact basis-point definition."}
        r["decisions"].extend([
            dict(common, claim_id="/quoted_basis_points", classification="supported",
                 value_binding={"source_id": "DEMO-1", "pointer": "/data/quoted_basis_points"}),
            dict(common, claim_id="/quoted_fee", classification="derived",
                 derivation={"operation": "basis-points-amount", "operands": ["/value", "/quoted_basis_points"], "unit": "USD"}),
        ])
        return c, p, i, r

    def test_basis_point_quote_does_not_require_manufactured_source_constant(self):
        result = gate.check(*self.args())
        self.assertEqual(result["status"], "reviewed-for-draft")
        row = next(r for r in result["claim_reviews"] if r["claim_id"] == "/quoted_fee")
        self.assertEqual(row["source_ids"], ["DEMO-1"])

    def test_fractional_basis_points_remain_exact_without_implicit_cent_rounding(self):
        self.assertEqual(gate.check(*self.args("0.5", "0.025"))["status"], "reviewed-for-draft")

    def test_explicit_zero_quote_is_not_unknown(self):
        self.assertEqual(gate.check(*self.args("0", "0"))["status"], "reviewed-for-draft")

    def test_wrong_fee_is_withheld(self):
        self.assertIn("/quoted_fee", gate.check(*self.args(amount="2.26"))["withheld_claim_ids"])

    def test_wrong_arity_is_withheld(self):
        for operands in (["/value"], ["/value", "/quoted_basis_points", "/value"]):
            c, p, i, r = self.args()
            decision(r, "/quoted_fee")["derivation"]["operands"] = operands
            self.assertIn("/quoted_fee", gate.check(c, p, i, r)["withheld_claim_ids"])

    def test_unknown_quote_cannot_become_zero_or_a_fee(self):
        c, p, i, r = self.args()
        c["quoted_basis_points"] = None
        d = decision(r, "/quoted_basis_points"); d["classification"] = "unknown"; d.pop("value_binding")
        rebind(c, p, i, r)
        self.assertIn("/quoted_fee", gate.check(c, p, i, r)["withheld_claim_ids"])

    def test_custom_divisor_is_not_a_supported_assumption(self):
        c, p, i, r = self.args()
        decision(r, "/quoted_fee")["derivation"]["divisor"] = 100
        self.assertIn("/quoted_fee", gate.check(c, p, i, r)["withheld_claim_ids"])


if __name__ == "__main__":
    unittest.main()
