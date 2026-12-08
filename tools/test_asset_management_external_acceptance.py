"""Offline synthetic checks; no gateway, engine, institution or reviewer is contacted."""

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import asset_management_external_acceptance as external
from acceptance_core import file_hash, load_json, stable_hash

ROOT = Path(__file__).resolve().parents[1]
DAY = "2026-11-05"


def gateway_fixture():
    policy = {
        "schema_version": "investment-data-gateway/1.0",
        "policy_id": "SYN-POLICY",
        "version": "1",
        "approval_reference": "synthetic-policy-only",
        "principal": "SYN-PRINCIPAL",
        "base_url": "https://gateway.example.invalid",
        "approved_origins": ["https://gateway.example.invalid"],
        "token_env": "SYNTHETIC_REPLAY_TOKEN",
        "datasets": {"positions": {"purposes": ["review"], "audiences": ["internal-review"]}},
        "timeout_seconds": 1,
        "max_attempts": 2,
        "max_bytes": 100000,
        "receipt_max_age_seconds": 60,
    }
    request = {
        "request_id": "SYN-REQUEST",
        "dataset": "positions",
        "object_id": "SYN-PORTFOLIO",
        "as_of": "2026-10-04",
        "knowledge_cutoff": "2026-10-04",
        "purpose": "review",
        "audience": "internal-review",
    }
    binding = dict(
        request,
        request_sha256=stable_hash(request),
        nonce="SYN-NONCE",
        principal=policy["principal"],
        schema_version=policy["schema_version"],
    )
    permission = dict(
        binding,
        operation="read",
        allowed=True,
        license_version="SYN-LICENSE-1",
        checked_at=DAY + "T12:00:00Z",
        expires_at=DAY + "T12:05:00Z",
    )
    records = [{"instrument_id": "SYN-ASSET", "quantity": "1"}]
    snapshot = dict(binding, snapshot_id="SYN-SNAPSHOT", records=records, records_sha256=stable_hash(records))
    capture = {
        "schema_version": external.GATEWAY,
        "request": request,
        "nonce": "SYN-NONCE",
        "clock_values": [DAY + "T12:00:01Z", DAY + "T12:00:02Z", DAY + "T12:00:03Z"],
        "exchanges": [
            {"operation": "/v1/permissions", "response": permission, "error": None},
            {"operation": "/v1/snapshots", "response": snapshot, "error": None},
        ],
        "revocation": None,
    }
    return policy, capture


def engine_fixture():
    doc = load_json(ROOT / "skills/asset-management/portfolio-hedge-reviewer/evals/files/advanced_derivatives.json")
    return {
        "schema_version": external.ENGINE,
        "review": doc,
        "request": copy.deepcopy(doc["engine_request"]),
        "result": copy.deepcopy(doc["engine_result"]),
        "benchmark": copy.deepcopy(doc["independent_benchmark"]),
    }


class ExternalAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shared_temp = tempfile.TemporaryDirectory()
        cls.policy, _ = gateway_fixture()
        request = engine_fixture()["request"]
        cls.pins = {key: request[key] for key in external.PINS}
        cls.scope = {key: "synthetic-" + key for key in external.SCOPE_FIELDS}
        cls.scope.update(
            object_id="SYN-PORTFOLIO",
            currency="USD",
            audience="internal-review",
            method=request["method_id"],
            method_version=request["method_version"],
        )
        cls.base_plan = external.prepare(
            ROOT,
            Path(cls.shared_temp.name) / "plan",
            DAY,
            packages=["portfolio-hedge-reviewer"],
            scope=cls.scope,
            services={"gateway_policy": cls.policy, "engine_pins": cls.pins},
        )

    @classmethod
    def tearDownClass(cls):
        cls.shared_temp.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.plan = copy.deepcopy(self.base_plan)
        self.counter = 0
        evidence = self.write("Synthetic fixture assertion. No operational authority or real execution.")
        self.packet = {
            "schema_version": external.RECORDS,
            "plan_sha256": self.plan["plan_sha256"],
            "provisions": [
                {"id": key, "owner": "SYNTHETIC-OWNER", "evidence": evidence} for key in external.PROVISIONS
            ],
            "observations": [],
        }
        self.reference = evidence

    def write(self, value):
        self.counter += 1
        name = str(self.counter) + ".json"
        (self.path / name).write_text(json.dumps(value, allow_nan=False), encoding="utf-8")
        return {"path": name, "sha256": file_hash(self.path / name)}

    def observation(self, case_id, capture, **changes):
        row = {
            "observation_id": "SYN-" + str(len(self.packet["observations"])),
            "case_id": case_id,
            "scope_sha256": stable_hash(self.plan["scope"]),
            "observed_at": DAY + "T13:00:00Z",
            "evidence_kind": "synthetic",
            "execution_kind": "synthetic",
            "capture": self.write(capture),
            "reviewer": {"id": "SYN-REVIEWER", "role": "Synthetic fixture role", "authority": self.reference},
            "outcome": "pass",
            "rationale": "Synthetic contract exercise only",
            "supporting": [self.reference],
        }
        row.update(changes)
        self.packet["observations"].append(row)
        return row

    def assess(self):
        with patch("socket.create_connection", side_effect=AssertionError("network forbidden")):
            return external.assess(ROOT, self.plan, self.packet, self.path, DAY)

    def reseal(self):
        self.plan["plan_sha256"] = stable_hash({key: value for key, value in self.plan.items() if key != "plan_sha256"})
        self.packet["plan_sha256"] = self.plan["plan_sha256"]

    def gateway(self, case_id):
        _, capture = gateway_fixture()
        permission = capture["exchanges"][0]["response"]
        if case_id == "gateway-denied-read":
            permission["allowed"] = False
            capture["clock_values"] = []
            capture["exchanges"] = capture["exchanges"][:1]
        elif case_id == "gateway-binding-tamper":
            permission["nonce"] = "OTHER"
            capture["clock_values"] = []
            capture["exchanges"] = capture["exchanges"][:1]
        elif case_id in {"gateway-stale-permission", "gateway-expired-permission"}:
            if case_id == "gateway-stale-permission":
                permission["checked_at"] = DAY + "T11:58:00Z"
            else:
                permission["expires_at"] = DAY + "T12:00:00Z"
            capture["clock_values"] = capture["clock_values"][:1]
            capture["exchanges"] = capture["exchanges"][:1]
        elif case_id == "gateway-content-tamper":
            capture["exchanges"][1]["response"]["records"][0]["quantity"] = "2"
            capture["clock_values"] = capture["clock_values"][:2]
        elif case_id == "gateway-revoked-read":
            capture["revocation"] = {
                "request_sha256": stable_hash(capture["request"]),
                "principal": self.policy["principal"],
                "effective_at": DAY + "T12:00:00Z",
                "reason": "Synthetic controlled revocation",
                "evidence_id": "SYN-REVOCATION",
            }
            capture["exchanges"][1].update(error="denied", response=None)
            capture["clock_values"] = capture["clock_values"][:1]
        elif case_id == "gateway-transient-recovery":
            capture["exchanges"].insert(0, {"operation": "/v1/permissions", "response": None, "error": "transient"})
        return capture

    def owner(self, case_id):
        return {
            "schema_version": external.MANUAL,
            "case_id": case_id,
            "scope_sha256": stable_hash(self.plan["scope"]),
            "checks": {
                key: {"outcome": "pass", "observation": "Synthetic observation only", "evidence": self.reference}
                for key in external.OWNER_CHECKS[case_id]
            },
            "unresolved_issues": [],
        }

    def test_all_gateway_cases_exercise_native_connector_without_network(self):
        for case_id, value in external.CASES.items():
            if value[0] == "gateway":
                self.observation(case_id, self.gateway(case_id))
        report = self.assess()
        for case in report["cases"]:
            if external.CASES[case["case_id"]][0] == "gateway":
                self.assertEqual(case["status"], "synthetic-replay-only", case)
                self.assertTrue(case["observations"][0]["replay"]["mechanical_expectation_met"])
        self.assertEqual(report["live_tests_executed_by_checker"], 0)
        self.assertFalse(report["deployment_authorized"])

    def test_all_engine_cases_exercise_pinned_native_contract(self):
        for case_id, value in external.CASES.items():
            if value[0] != "engine":
                continue
            capture = engine_fixture()
            if case_id == "engine-request-tamper":
                capture["request"]["input"]["calendar_version"] = "OTHER"
            elif case_id == "engine-unit-tamper":
                capture["result"]["values"][0]["unit"] = "EUR"
            elif case_id == "engine-unsupported-method":
                capture["result"]["status"] = "unsupported"
            elif case_id == "engine-benchmark-breach":
                capture["result"]["values"][0]["value"] = "101"
            self.observation(case_id, capture)
        report = self.assess()
        self.assertEqual(report["counts"], {"not-run": 11, "synthetic-replay-only": 5})
        self.assertEqual(report["external_acceptance"], "not-established")

    def test_empty_real_packet_retains_unknown_scope_and_owners(self):
        self.plan["scope"] = dict.fromkeys(external.SCOPE_FIELDS)
        self.plan["services"] = {"gateway_policy": None, "engine_pins": None}
        self.reseal()
        self.packet["provisions"] = []
        report = self.assess()
        self.assertEqual(report["counts"], {"not-run": 16})
        self.assertEqual(len(report["missing_scope_fields"]), 14)
        self.assertEqual(len(report["missing_provisions"]), 9)

    def test_unknown_provision_rejected(self):
        self.packet["provisions"][0]["id"] = "invented"
        with self.assertRaisesRegex(ValueError, "unknown/duplicate"):
            self.assess()

    def test_missing_scope_and_provision_cannot_be_complete(self):
        self.plan["scope"]["institution"] = None
        self.reseal()
        self.packet["provisions"] = []
        self.observation("gateway-approved-read", self.gateway("gateway-approved-read"))
        self.assertEqual(self.assess()["cases"][0]["status"], "incomplete-or-unresolved")

    def test_institutional_label_never_authenticates_capture(self):
        self.observation(
            "gateway-approved-read",
            self.gateway("gateway-approved-read"),
            evidence_kind="institutional",
            execution_kind="captured-live",
        )
        report = self.assess()
        self.assertEqual(report["cases"][0]["status"], "supplied-capture-unverified")
        self.assertEqual(report["external_acceptance"], "not-established")

    def test_failed_claim_and_later_pass_remain_conflicting(self):
        capture = self.gateway("gateway-approved-read")
        self.observation("gateway-approved-read", capture, outcome="fail")
        self.observation("gateway-approved-read", capture)
        case = self.assess()["cases"][0]
        self.assertEqual(case["status"], "conflicting-observations")
        self.assertEqual(case["observations"][0]["status"], "recorded-failure")

    def test_unrelated_engine_issue_cannot_impersonate_benchmark_breach(self):
        capture = engine_fixture()
        capture["result"]["unresolved_issues"] = ["Synthetic unrelated issue"]
        self.observation("engine-benchmark-breach", capture)
        self.assertEqual(self.assess()["cases"][12]["status"], "recorded-failure")

    def test_engine_version_mismatch_rejected(self):
        capture = engine_fixture()
        capture["request"]["engine_version"] = "OTHER"
        self.observation("engine-complete-challenge", capture)
        with self.assertRaisesRegex(ValueError, "pinned plan"):
            self.assess()

    def test_engine_other_audience_rejected(self):
        capture = engine_fixture()
        capture["review"]["audience"] = "external"
        self.observation("engine-complete-challenge", capture)
        with self.assertRaisesRegex(ValueError, "scope differs"):
            self.assess()

    def test_engine_future_observation_rejected(self):
        capture = engine_fixture()
        capture["result"]["observed_on"] = "2026-11-06"
        self.observation("engine-complete-challenge", capture)
        with self.assertRaisesRegex(ValueError, "exceeds observation"):
            self.assess()

    def test_gateway_revocation_must_bind_principal(self):
        capture = self.gateway("gateway-revoked-read")
        capture["revocation"]["principal"] = "OTHER"
        self.observation("gateway-revoked-read", capture)
        self.assertEqual(self.assess()["cases"][6]["status"], "recorded-failure")

    def test_gateway_wrong_response_binding_cannot_pass_success(self):
        capture = self.gateway("gateway-approved-read")
        capture["exchanges"][0]["response"]["request_sha256"] = "0" * 64
        capture["exchanges"] = capture["exchanges"][:1]
        capture["clock_values"] = []
        self.observation("gateway-approved-read", capture)
        self.assertEqual(self.assess()["cases"][0]["status"], "recorded-failure")

    def test_gateway_recovery_requires_actual_transient_capture(self):
        self.observation("gateway-transient-recovery", self.gateway("gateway-approved-read"))
        self.assertEqual(self.assess()["cases"][7]["status"], "recorded-failure")

    def test_gateway_retry_exhaustion_does_not_deliver(self):
        capture = self.gateway("gateway-transient-recovery")
        capture["exchanges"] = [copy.deepcopy(capture["exchanges"][0])] * 2
        capture["clock_values"] = []
        self.observation("gateway-transient-recovery", capture)
        case = self.assess()["cases"][7]
        self.assertEqual(case["status"], "recorded-failure")
        self.assertFalse(case["observations"][0]["replay"]["delivered_snapshot_in_replay"])

    def test_extra_wire_exchange_rejected(self):
        capture = self.gateway("gateway-approved-read")
        capture["exchanges"].append(copy.deepcopy(capture["exchanges"][1]))
        self.observation("gateway-approved-read", capture)
        with self.assertRaisesRegex(ValueError, "unconsumed"):
            self.assess()

    def test_gateway_clock_after_observation_rejected(self):
        capture = self.gateway("gateway-approved-read")
        capture["clock_values"][-1] = DAY + "T14:00:00Z"
        self.observation("gateway-approved-read", capture)
        with self.assertRaisesRegex(ValueError, "clock exceeds"):
            self.assess()

    def test_owner_cases_require_exact_specific_checks(self):
        for case_id in external.OWNER_CHECKS:
            self.observation(case_id, self.owner(case_id))
        self.assertEqual(self.assess()["counts"], {"not-run": 13, "synthetic-replay-only": 3})

    def test_missing_owner_check_rejected(self):
        capture = self.owner("source-fidelity-and-license")
        capture["checks"].pop("source-conflicts")
        self.observation("source-fidelity-and-license", capture)
        with self.assertRaisesRegex(ValueError, "owner checks fields differ"):
            self.assess()

    def test_failed_owner_check_overrides_supplied_pass(self):
        capture = self.owner("source-fidelity-and-license")
        capture["checks"]["source-conflicts"]["outcome"] = "fail"
        self.observation("source-fidelity-and-license", capture)
        self.assertEqual(self.assess()["cases"][13]["status"], "recorded-failure")

    def test_unresolved_owner_observation_withheld(self):
        capture = self.owner("source-fidelity-and-license")
        capture["unresolved_issues"] = ["Synthetic unresolved conflict"]
        self.observation("source-fidelity-and-license", capture)
        self.assertEqual(self.assess()["cases"][13]["status"], "incomplete-or-unresolved")

    def test_scope_mismatch_rejected(self):
        self.observation("gateway-approved-read", self.gateway("gateway-approved-read"), scope_sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "scope binding"):
            self.assess()

    def test_future_and_preplan_observations_rejected(self):
        for value in ("2026-11-06T00:00:00Z", "2026-11-04T23:59:59Z"):
            self.packet["observations"] = []
            self.observation("gateway-approved-read", self.gateway("gateway-approved-read"), observed_at=value)
            with self.assertRaisesRegex(ValueError, "predates plan or is future"):
                self.assess()

    def test_changed_evidence_rejected(self):
        row = self.observation("gateway-approved-read", self.gateway("gateway-approved-read"))
        (self.path / row["capture"]["path"]).write_text("{}")
        with self.assertRaisesRegex(ValueError, "changed evidence"):
            self.assess()

    def test_evidence_symlink_rejected(self):
        row = self.observation("gateway-approved-read", self.gateway("gateway-approved-read"))
        (self.path / "link.json").symlink_to(self.path / row["capture"]["path"])
        row["capture"]["path"] = "link.json"
        with self.assertRaisesRegex(ValueError, "symbolic links"):
            self.assess()

    def test_evidence_traversal_rejected(self):
        self.packet["provisions"][0]["evidence"] = {"path": "../escape.json", "sha256": "0" * 64}
        with self.assertRaisesRegex(ValueError, "traverse"):
            self.assess()

    def test_control_and_package_drift_rejected(self):
        for key in ("controls", "packages"):
            self.plan = copy.deepcopy(self.base_plan)
            if key == "controls":
                self.plan[key][external.CONTROLS[0]] = "0" * 64
            else:
                self.plan[key]["portfolio-hedge-reviewer"]["content_sha256"] = "0" * 64
            self.reseal()
            with self.assertRaisesRegex(ValueError, "changed"):
                self.assess()

    def test_floating_versions_and_unknown_scope_text_rejected(self):
        for value in (" latest ", "unknown"):
            self.plan = copy.deepcopy(self.base_plan)
            self.plan["scope"]["method_version"] = value
            self.reseal()
            with self.assertRaises(ValueError):
                self.assess()

    def test_duplicate_observation_rejected(self):
        row = self.observation("gateway-approved-read", self.gateway("gateway-approved-read"))
        self.packet["observations"].append(copy.deepcopy(row))
        with self.assertRaisesRegex(ValueError, "duplicate observation"):
            self.assess()

    def test_atomic_history_is_not_overwritten(self):
        report = self.assess()
        output = self.path / "report"
        external.save_report(output, report, self.packet)
        self.assertEqual(load_json(output / "report.json"), report)
        self.assertEqual(load_json(output / "observations.json"), self.packet)
        with self.assertRaisesRegex(ValueError, "exists"):
            external.save_report(output, report, self.packet)


if __name__ == "__main__":
    unittest.main()
