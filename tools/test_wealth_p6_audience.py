"""Executable access-manifest checks using independently stated expectations."""
from copy import deepcopy
import hashlib
import importlib.util
from pathlib import Path
import unittest


MODULE = Path(__file__).resolve().parents[1] / "shared/wealth-quality/audience_gate.py"
SPEC = importlib.util.spec_from_file_location("wealth_p6_audience", MODULE)
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


def access_inputs():
    """Passing example for composing a separately scoped draft/control inventory."""
    packet = {
        "schema_version": "wealth-source-packet-v1", "packet_id": "household-fern-records",
        "recipients": [{"recipient_id": person, "kind": "person"} for person in ["Mira", "Jo", "Lane"]],
        "sources": [
            {"source_id": "MEETING", "reference": "Joint meeting, November 4, 2026",
             "content": "Review liquidity options; no withdrawal agreed.",
             "access": {"allowed_recipient_ids": ["Mira", "Jo", "Lane"],
                        "effective_date": "2026-11-01", "valid_until": "2026-11-30"}},
            {"source_id": "PRIVATE", "reference": "Private client note, November 4, 2026",
             "content": "Possible inheritance has unknown availability.",
             "access": {"allowed_recipient_ids": ["Mira"],
                        "effective_date": "2026-11-01", "valid_until": "2026-11-30"}},
        ],
    }
    contents = {
        "joint-draft": b"Recipients Mira and Jo. Review liquidity options; no withdrawal agreed.\n",
        "private-input": b'{"possible_inheritance_availability":null}\n',
        "private-calculation": b"Inheritance excluded from available liquidity.\n",
        "projection-receipt": b'{"classification":"diagnostic-receipt","pending_review":true}\n',
    }
    rows = [
        ("joint-draft", "recipient-draft", ["Mira", "Jo"], ["MEETING"], []),
        ("private-input", "working-input", ["Mira"], ["PRIVATE"], []),
        ("private-calculation", "calculation-output", ["Mira"], ["MEETING"], ["private-input"]),
        ("projection-receipt", "diagnostic-receipt", ["Mira"], ["MEETING", "PRIVATE"], []),
    ]
    manifest = {
        "schema_version": "wealth-artifact-access-manifest-v1",
        "manifest_id": "fern-review-files", "classification": "artifact-access-manifest",
        "as_of": "2026-11-05", "source_packet_sha256": gate.digest(packet),
        "authorized_recipient_ids": ["Mira"],
        "artifacts": [{"artifact_id": aid, "classification": classification,
                       "content_sha256": hashlib.sha256(contents[aid]).hexdigest(),
                       "authorized_recipient_ids": people, "source_ids": sources,
                       "depends_on_artifact_ids": dependencies}
                      for aid, classification, people, sources, dependencies in rows],
    }
    return manifest, packet, contents


def rebind_packet(manifest, packet):
    manifest["source_packet_sha256"] = gate.digest(packet)


class ArtifactAccessTests(unittest.TestCase):
    def reject(self, manifest, packet, contents):
        with self.assertRaises(gate.GateError) as caught:
            gate.check_artifact_access(manifest, packet, contents)
        self.assertEqual(caught.exception.public_message, gate.PUBLIC_FAILURE)
        self.assertTrue(gate.validate_artifact_access(manifest, packet, contents))
        return caught.exception.errors

    def test_complete_inventory_binds_actual_bytes_and_named_control_people(self):
        m, p, c = access_inputs()
        receipt = gate.check_artifact_access(m, p, c)
        self.assertEqual(receipt["authorized_recipient_ids"], ["Mira"])
        self.assertEqual(receipt["classification"], "diagnostic-receipt")
        self.assertEqual(receipt["source_ids"], ["MEETING", "PRIVATE"])
        self.assertEqual(receipt["manifest_sha256"], gate.digest(m))
        self.assertEqual(receipt["source_packet_sha256"], gate.digest(p))
        row = next(r for r in receipt["artifacts"] if r["artifact_id"] == "private-calculation")
        self.assertEqual(row["source_ids"], ["MEETING", "PRIVATE"])
        self.assertEqual(row["content_sha256"], hashlib.sha256(c["private-calculation"]).hexdigest())
        self.assertEqual(gate.validate_artifact_access(m, p, c, receipt), [])

    def test_manifest_and_returned_receipt_never_claim_authentication(self):
        receipt = gate.check_artifact_access(*access_inputs())
        self.assertNotIn("operator-only", str(receipt))
        for key in ["permission_authentication", "semantic_dependency_completeness", "deployment_access_enforcement"]:
            self.assertEqual(receipt[key], "not-established")
        self.assertIs(receipt["human_review_required"], True)
        self.assertIs(receipt["action_taken"], False)
        self.assertEqual(receipt["delivery_status"], "not-delivered")

    def test_actual_bytes_change_even_with_same_visible_json_is_rejected(self):
        m, p, c = access_inputs()
        c["private-input"] = b'{ "possible_inheritance_availability" : null }\n'
        self.reject(m, p, c)

    def test_updated_hash_cannot_bless_broader_private_recipients(self):
        m, p, c = access_inputs()
        c["private-input"] += b"For Jo and Mira.\n"
        m["artifacts"][1]["content_sha256"] = hashlib.sha256(c["private-input"]).hexdigest()
        m["artifacts"][1]["authorized_recipient_ids"] = ["Mira", "Jo"]
        self.reject(m, p, c)

    def test_extra_and_missing_working_files_fail_exact_inventory(self):
        for extra in [True, False]:
            m, p, c = access_inputs()
            if extra:
                c["unlisted-sidecar"] = b"extra confidential working notes"
            else:
                del c["private-input"]
            with self.subTest(extra=extra):
                self.reject(m, p, c)

    def test_operator_labels_are_not_exact_people_even_if_registered(self):
        for role in ["operator-only", "internal", "internal-team", "reviewers"]:
            m, p, c = access_inputs()
            p["recipients"].append({"recipient_id": role, "kind": "person"})
            m["authorized_recipient_ids"] = [role]
            rebind_packet(m, p)
            with self.subTest(role=role):
                self.reject(m, p, c)

    def test_unknown_manifest_and_artifact_people_fail(self):
        for manifest_target in [True, False]:
            m, p, c = access_inputs()
            target = m if manifest_target else m["artifacts"][0]
            target["authorized_recipient_ids"] = ["UnregisteredPerson"]
            with self.subTest(manifest_target=manifest_target):
                self.reject(m, p, c)

    def test_no_exact_person_set_cannot_be_replaced_with_visibility_label(self):
        for manifest_target in [True, False]:
            m, p, c = access_inputs()
            target = m if manifest_target else m["artifacts"][3]
            del target["authorized_recipient_ids"]
            target["visibility"] = "operator-only"
            with self.subTest(manifest_target=manifest_target):
                self.reject(m, p, c)

    def test_manifest_cannot_inherit_only_the_public_files_audience(self):
        m, p, c = access_inputs()
        m["authorized_recipient_ids"] = ["Mira", "Jo"]
        self.reject(m, p, c)

    def test_mixed_private_family_and_trust_control_file_has_no_common_person(self):
        m, p, c = access_inputs()
        p["sources"][0]["access"]["allowed_recipient_ids"] = ["Lane"]
        for row in m["artifacts"]:
            row["authorized_recipient_ids"] = ["Lane"] if row["artifact_id"] == "joint-draft" else ["Mira"]
        rebind_packet(m, p)
        self.reject(m, p, c)

    def test_partitioned_packet_and_manifest_can_be_validated_separately(self):
        m, p, c = access_inputs()
        m["artifacts"] = m["artifacts"][:1]
        m["authorized_recipient_ids"] = ["Jo"]
        p["sources"] = p["sources"][:1]
        c = {"joint-draft": c["joint-draft"]}
        rebind_packet(m, p)
        self.assertEqual(gate.check_artifact_access(m, p, c)["authorized_recipient_ids"], ["Jo"])

    def test_diagnostic_receipt_must_declare_full_packet_dependencies(self):
        m, p, c = access_inputs()
        m["artifacts"][3]["source_ids"] = ["MEETING"]
        errors = self.reject(m, p, c)
        self.assertTrue(any("every packet source" in e for e in errors))

    def test_manifest_packet_hash_requires_permissions_even_on_unused_source(self):
        m, p, c = access_inputs()
        p["sources"].append({"source_id": "UNUSED", "reference": "Unrelated source",
                             "content": "Restricted fact.", "access": {
                                 "allowed_recipient_ids": ["Lane"], "effective_date": "2026-11-01",
                                 "valid_until": "2026-11-30"}})
        m["artifacts"][3]["source_ids"].append("UNUSED")
        rebind_packet(m, p)
        self.reject(m, p, c)

    def test_source_owner_or_role_does_not_replace_missing_permissions(self):
        m, p, c = access_inputs()
        p["sources"][1]["owner"] = "Mira"
        del p["sources"][1]["access"]
        rebind_packet(m, p)
        self.reject(m, p, c)

    def test_permission_dates_are_checked_inclusively(self):
        for when, allowed in [("2026-11-01", True), ("2026-11-30", True),
                              ("2026-10-31", False), ("2026-12-01", False)]:
            m, p, c = access_inputs()
            m["as_of"] = when
            with self.subTest(when=when):
                if allowed:
                    self.assertEqual(gate.validate_artifact_access(m, p, c), [])
                else:
                    self.reject(m, p, c)

    def test_empty_grant_denies_everyone(self):
        m, p, c = access_inputs()
        p["sources"][1]["access"]["allowed_recipient_ids"] = []
        rebind_packet(m, p)
        self.reject(m, p, c)

    def test_transitive_source_restriction_reaches_derived_summary(self):
        m, p, c = access_inputs()
        m["artifacts"][2]["authorized_recipient_ids"] = ["Mira", "Jo"]
        self.reject(m, p, c)

    def test_artifact_restriction_survives_a_broader_source_grant(self):
        m, p, c = access_inputs()
        p["sources"][1]["access"]["allowed_recipient_ids"].append("Jo")
        m["artifacts"][2]["authorized_recipient_ids"] = ["Mira", "Jo"]
        rebind_packet(m, p)
        errors = self.reject(m, p, c)
        self.assertTrue(any("broadens dependency" in e for e in errors))

    def test_derived_artifact_may_inherit_all_its_source_dependencies(self):
        m, p, c = access_inputs()
        m["artifacts"][2]["source_ids"] = []
        receipt = gate.check_artifact_access(m, p, c)
        row = next(r for r in receipt["artifacts"] if r["artifact_id"] == "private-calculation")
        self.assertEqual(row["source_ids"], ["PRIVATE"])

    def test_unbound_artifact_has_no_free_metadata_exception(self):
        m, p, c = access_inputs()
        m["artifacts"][0]["source_ids"] = []
        self.reject(m, p, c)

    def test_unknown_and_cyclic_artifact_dependencies_fail(self):
        for dependency in ["missing", "private-calculation", "private-input"]:
            m, p, c = access_inputs()
            m["artifacts"][1]["depends_on_artifact_ids"] = [dependency]
            with self.subTest(dependency=dependency):
                self.reject(m, p, c)

    def test_long_dependency_chain_is_iterative_and_closed(self):
        m, p, c = access_inputs()
        previous = "private-input"
        for i in range(1200):
            aid = f"derived-{i}"
            c[aid] = b"Derived private note."
            m["artifacts"].append({"artifact_id": aid, "classification": "working-input",
                                   "content_sha256": hashlib.sha256(c[aid]).hexdigest(),
                                   "authorized_recipient_ids": ["Mira"], "source_ids": [],
                                   "depends_on_artifact_ids": [previous]})
            previous = aid
        receipt = gate.check_artifact_access(m, p, c)
        last = next(r for r in receipt["artifacts"] if r["artifact_id"] == previous)
        self.assertEqual(last["source_ids"], ["PRIVATE"])
        m["artifacts"][1]["depends_on_artifact_ids"] = [previous]
        self.reject(m, p, c)

    def test_duplicate_and_unknown_source_or_artifact_ids_fail(self):
        for mutation in ["duplicate-artifact", "unknown-source", "duplicate-source", "duplicate-dependency"]:
            m, p, c = access_inputs()
            if mutation == "duplicate-artifact":
                m["artifacts"].append(deepcopy(m["artifacts"][0]))
            elif mutation == "unknown-source":
                m["artifacts"][0]["source_ids"] = ["NOT-SUPPLIED"]
            elif mutation == "duplicate-source":
                m["artifacts"][0]["source_ids"] *= 2
            else:
                m["artifacts"][2]["depends_on_artifact_ids"] *= 2
            with self.subTest(mutation=mutation):
                self.reject(m, p, c)

    def test_source_packet_changes_invalidate_previous_bindings(self):
        m, p, c = access_inputs()
        receipt = gate.check_artifact_access(m, p, c)
        p["sources"][1]["content"] = "The private availability remains unconfirmed."
        self.reject(m, p, c)
        rebind_packet(m, p)
        self.assertTrue(gate.validate_artifact_access(m, p, c, receipt))

    def test_manifest_changes_invalidate_receipt_even_when_still_permitted(self):
        m, p, c = access_inputs()
        receipt = gate.check_artifact_access(m, p, c)
        m["artifacts"][0]["authorized_recipient_ids"].append("Lane")
        self.assertEqual(gate.validate_artifact_access(m, p, c), [])
        self.assertTrue(gate.validate_artifact_access(m, p, c, receipt))

    def test_typed_receipt_substitution_and_extra_field_fail(self):
        m, p, c = access_inputs()
        original = gate.check_artifact_access(m, p, c)
        for key, value in [("action_taken", 0), ("visibility", "operator-only"),
                           ("authorized_recipient_ids", ["Jo"]), ("artifacts", [])]:
            receipt = deepcopy(original)
            receipt[key] = value
            with self.subTest(key=key):
                self.assertTrue(gate.validate_artifact_access(m, p, c, receipt))
        self.assertTrue(gate.validate_artifact_access(m, p, c, None))

    def test_malformed_manifest_rows_and_actual_bytes_fail_structurally(self):
        for bad in [None, [], "text", True, 1, {"unsupported": "shape"}]:
            with self.subTest(bad=bad):
                m, p, c = access_inputs()
                self.reject(bad, p, c)
                m["artifacts"][0] = bad
                self.reject(m, p, c)
        for bad in [None, [], {"joint-draft": "text"}, {"joint-draft": bytearray(b"text")}, {1: b"text"}]:
            with self.subTest(bytes_map=repr(bad)):
                m, p, c = access_inputs()
                self.reject(m, p, bad)

    def test_malformed_fields_have_no_uncaught_type_errors(self):
        for field in ["artifact_id", "classification", "content_sha256", "authorized_recipient_ids",
                      "source_ids", "depends_on_artifact_ids"]:
            for value in [None, {}, [[], {}], 3, True]:
                m, p, c = access_inputs()
                m["artifacts"][0][field] = value
                with self.subTest(field=field, value=value):
                    self.reject(m, p, c)

    def test_nonfinite_python_only_and_invalid_unicode_inputs_fail(self):
        for value in [float("nan"), {1: "nonstring key"}, ("tuple",), "\ud800"]:
            m, p, c = access_inputs()
            p["extra"] = value
            with self.subTest(value=repr(value)):
                self.reject(m, p, c)

    def test_inputs_are_not_mutated(self):
        docs = access_inputs()
        before = deepcopy(docs)
        gate.check_artifact_access(*docs)
        self.assertEqual(docs, before)


if __name__ == "__main__":
    unittest.main()
