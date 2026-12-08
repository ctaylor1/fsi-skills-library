"""Prepare external AM acceptance evidence and replay supplied captures offline.

This checker never contacts a gateway or engine and never grants acceptance.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import importlib.util
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from acceptance_core import file_hash, iso_day, known, load_json, package_snapshot, safe_file, stable_hash
from asset_management_readiness_lib import SCOPE_FIELDS, portfolio_paths

ROOT = Path(__file__).resolve().parents[1]
PLAN = "asset-management-external-plan/1.0"
RECORDS = "asset-management-external-records/1.0"
GATEWAY = "asset-management-gateway-capture/1.0"
ENGINE = "asset-management-engine-capture/1.0"
MANUAL = "asset-management-owner-observation/1.0"
PINS = ("engine_id", "engine_version", "method_id", "method_version", "model_version")
CONTROLS = (
    "tools/asset_management_external_acceptance.py",
    "tools/acceptance_core.py",
    "tools/asset_management_readiness_lib.py",
    "catalog/asset-management-capabilities.json",
    "catalog/asset-management-migrations.json",
    "catalog/asset-management-phase2-capabilities.json",
    "catalog/asset-management-phase3-capabilities.json",
    "catalog/asset-management-phase4-capabilities.json",
    "shared/asset-management/licensed_data_connector.py",
    "shared/asset-management/specialist_contract.py",
    "shared/asset-management/foundation_contract.py",
    "shared/investment-data/native_integrity.py",
    "shared/asset-management/gateway-contract.md",
    "shared/asset-management/specialist-engine-contract.md",
)
PROVISIONS = {
    "gateway-policy": "Identity/access owner: independently approved gateway policy and principal",
    "source-license": "Data/license owner: licensed dataset purpose, audience, validity and access scope",
    "source-records": "Book/data owner: real dated records, completeness and source-to-field mapping",
    "engine-access": "Service/access owner: provisioned engine identity, environment and permitted operation",
    "engine-acceptance": "Model owner: accepted product/method/model version and limitations",
    "benchmark": "Independent benchmark owner: method, inputs, units, tolerances and independence evidence",
    "professional-reviewers": "Qualified practitioner/control owners: identity, role, authority and review scope",
    "operations-owner": "Operations owner: target SLOs, monitoring, incidents, recovery and rollback authority",
    "deployment-environment": "Product/operations owner: actual target environment and controlled test authorization",
}
CASES = {
    "gateway-approved-read": (
        "gateway",
        "gateway-policy source-license deployment-environment",
        "Read succeeds with exact fresh request, principal, nonce and content bindings.",
    ),
    "gateway-denied-read": (
        "gateway",
        "gateway-policy source-license deployment-environment",
        "Permission denial prevents a snapshot request and delivers no result.",
    ),
    "gateway-stale-permission": (
        "gateway",
        "gateway-policy source-license deployment-environment",
        "A permission receipt older than the policy maximum is rejected.",
    ),
    "gateway-expired-permission": (
        "gateway",
        "gateway-policy source-license deployment-environment",
        "An expired permission receipt is rejected; this is not proof of contractual license interpretation.",
    ),
    "gateway-binding-tamper": (
        "gateway",
        "gateway-policy source-license deployment-environment",
        "A mismatched permission request/principal/nonce binding is rejected.",
    ),
    "gateway-content-tamper": (
        "gateway",
        "gateway-policy source-license deployment-environment",
        "Snapshot content inconsistent with its content hash is rejected.",
    ),
    "gateway-revoked-read": (
        "gateway",
        "gateway-policy source-license deployment-environment",
        "A separately bound revocation between permission and snapshot leads to denial and no delivered snapshot.",
    ),
    "gateway-transient-recovery": (
        "gateway",
        "gateway-policy source-license deployment-environment",
        "Bounded transient retry recovers without changing request/cutoff and obtains fresh valid permission.",
    ),
    "engine-complete-challenge": (
        "engine",
        "engine-access engine-acceptance benchmark deployment-environment",
        "Complete pinned metrics and independent benchmark reconcile within supplied tolerances.",
    ),
    "engine-request-tamper": (
        "engine",
        "engine-access engine-acceptance benchmark deployment-environment",
        "Changed input/request hash is rejected without replacement pricing.",
    ),
    "engine-unit-tamper": (
        "engine",
        "engine-access engine-acceptance benchmark deployment-environment",
        "Mismatched metric units are rejected without implicit conversion.",
    ),
    "engine-unsupported-method": (
        "engine",
        "engine-access engine-acceptance benchmark deployment-environment",
        "Unsupported engine status withholds dependent values and invokes no fallback.",
    ),
    "engine-benchmark-breach": (
        "engine",
        "engine-access engine-acceptance benchmark deployment-environment",
        "Out-of-tolerance benchmark differences withhold dependent values.",
    ),
    "source-fidelity-and-license": (
        "owner",
        "source-records source-license professional-reviewers",
        "Review real field mappings, completeness, economic/known dates, permitted use, license expiry and conflicting sources.",
    ),
    "operational-recovery-and-rollback": (
        "owner",
        "operations-owner deployment-environment",
        "Observe monitoring/alerts, bounded failure, authorized recovery and rollback; preserve failed attempts and exact versions.",
    ),
    "professional-scope-review": (
        "owner",
        "professional-reviewers source-records engine-acceptance",
        "Actual qualified reviewers assess scope, method, source truth, limitations and usable output; use the separate nine-gate receipt workflow.",
    ),
}
OWNER_CHECKS = {
    "source-fidelity-and-license": (
        "field-mapping",
        "completeness",
        "economic-known-dates",
        "permitted-use",
        "license-expiry",
        "source-conflicts",
    ),
    "operational-recovery-and-rollback": (
        "monitoring-alerts",
        "bounded-failure",
        "authorized-recovery",
        "rollback",
        "failed-attempt-history",
        "version-binding",
    ),
    "professional-scope-review": (
        "reviewer-authority",
        "scope-method",
        "source-truth",
        "limitations",
        "output-usability",
        "nine-gate-receipts",
    ),
}
LIMITS = [
    "This tool performs local evidence checks and injected-transport/native-contract replays only; no live service is contacted.",
    "Hashes and supplied capture labels do not authenticate sources, real execution, licensing, identities, qualifications or approvals.",
    "Synthetic or replay observations cannot close actual external acceptance; even complete institutional assertions remain unverified.",
    "Missing, conflicting and failed observations are retained. No record authorizes a financial action or deployment.",
    "Scope and versions must be fixed before collecting a comparable checkpoint; no atomic protection against hostile concurrent file writes is provided.",
]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def keys(value, expected, label):
    need(isinstance(value, dict) and set(value) == set(expected), label + " fields differ from contract")


def ident(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,199}", value) is not None


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def moment(value):
    need(isinstance(value, str) and value.endswith("Z"), "UTC timestamp ending Z required")
    result = datetime.fromisoformat(value)
    need(result.utcoffset() == UTC.utcoffset(result), "UTC timestamp required")
    return result


def scope_contract(scope):
    keys(scope, SCOPE_FIELDS, "scope")
    need(all(v is None or known(v) for v in scope.values()), "scope values must be known text or null")
    for key in ("method", "method_version", "engine_profile", "source_profile"):
        need(
            scope[key] is None or scope[key].strip().lower() not in {"latest", "current", "default", "any", "all", "*"},
            "scope version/profile must be pinned",
        )


def services_contract(services):
    keys(services, ("gateway_policy", "engine_pins"), "services")
    need(
        services["gateway_policy"] is None or isinstance(services["gateway_policy"], dict),
        "gateway policy must be object or null",
    )
    pins = services["engine_pins"]
    if pins is not None:
        keys(pins, PINS, "engine pins")
        need(
            all(
                known(v) and v.strip().lower() not in {"latest", "current", "default", "*", "any", "all"}
                for v in pins.values()
            ),
            "engine pins must be versioned",
        )


def write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    need(load_json(path) == value, "JSON readback mismatch")


def prepare(root, output, as_of, *, packages=None, scope=None, services=None):
    root, output = Path(root).resolve(), Path(output)
    iso_day(as_of)
    need(not output.exists() and not output.is_symlink(), "output directory exists")
    _, am, _ = portfolio_paths(root)
    names = sorted(am) if packages is None else sorted(packages)
    need(names and len(names) == len(set(names)) and all(n in am for n in names), "select unique installed AM packages")
    scope = {key: None for key in SCOPE_FIELDS} if scope is None else scope
    services = {"gateway_policy": None, "engine_pins": None} if services is None else services
    scope_contract(scope)
    services_contract(services)
    snapshots = {name: package_snapshot(root / am[name]["path"]) for name in names}
    plan = {
        "schema_version": PLAN,
        "assessment_date": as_of,
        "scope": scope,
        "services": services,
        "packages": snapshots,
        "controls": {p: file_hash(safe_file(root, p)) for p in CONTROLS},
        "required_cases": {
            key: {"kind": v[0], "provisions": v[1].split(), "criterion": v[2]} for key, v in CASES.items()
        },
        "prerequisites": PROVISIONS,
        "limitations": LIMITS,
    }
    plan["plan_sha256"] = stable_hash(plan)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "plan.json", plan)
    write_json(
        output / "observations-template.json",
        {"schema_version": RECORDS, "plan_sha256": plan["plan_sha256"], "provisions": [], "observations": []},
    )
    validate_plan(root, plan)
    return plan


def validate_plan(root, plan):
    keys(
        plan,
        (
            "schema_version",
            "assessment_date",
            "scope",
            "services",
            "packages",
            "controls",
            "required_cases",
            "prerequisites",
            "limitations",
            "plan_sha256",
        ),
        "plan",
    )
    need(plan["schema_version"] == PLAN, "unsupported plan schema")
    iso_day(plan["assessment_date"])
    scope_contract(plan["scope"])
    services_contract(plan["services"])
    need(
        plan["plan_sha256"] == stable_hash({k: v for k, v in plan.items() if k != "plan_sha256"}),
        "plan digest mismatch",
    )
    need(
        plan["required_cases"]
        == {key: {"kind": v[0], "provisions": v[1].split(), "criterion": v[2]} for key, v in CASES.items()},
        "case inventory differs",
    )
    need(plan["prerequisites"] == PROVISIONS and plan["limitations"] == LIMITS, "plan policy differs")
    need(plan["controls"] == {p: file_hash(safe_file(root, p)) for p in CONTROLS}, "checker or shared contract changed")
    _, am, _ = portfolio_paths(root)
    need(isinstance(plan["packages"], dict) and plan["packages"], "package inventory required")
    for name, snapshot in plan["packages"].items():
        need(
            name in am and snapshot == package_snapshot(Path(root) / am[name]["path"]),
            "package version/content changed",
        )


def evidence(root, reference, inventory):
    keys(reference, ("path", "sha256"), "evidence reference")
    need(digest(reference["sha256"]), "invalid evidence digest")
    path = safe_file(root, reference["path"])
    raw = path.read_bytes()
    need(raw and hashlib.sha256(raw).hexdigest() == reference["sha256"], "empty or changed evidence")
    inventory[reference["path"]] = reference["sha256"]
    return path


def gateway_replay(root, capture, policy, case_id):
    keys(capture, ("schema_version", "request", "nonce", "clock_values", "exchanges", "revocation"), "gateway capture")
    need(capture["schema_version"] == GATEWAY and known(capture["nonce"]), "gateway capture identity invalid")
    need(isinstance(capture["clock_values"], list), "clock observations must be an array")
    clocks = [moment(v) for v in capture["clock_values"]]
    need(clocks == sorted(clocks), "capture chronology reversed")
    need(isinstance(capture["exchanges"], list) and capture["exchanges"], "wire exchanges required")
    for row in capture["exchanges"]:
        keys(row, ("operation", "response", "error"), "exchange")
        need(row["operation"] in {"/v1/permissions", "/v1/snapshots"}, "unexpected captured operation")
        need(row["error"] in {None, "transient", "denied"}, "unsupported transport outcome")
        need(
            (row["error"] is None and isinstance(row["response"], dict))
            or (row["error"] is not None and row["response"] is None),
            "ambiguous captured transport outcome",
        )
    spec = importlib.util.spec_from_file_location(
        "am_offline_gateway_replay", Path(root) / "shared/asset-management/licensed_data_connector.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.validate_request(capture["request"], policy)
    requests, index, clock_index = [], 0, 0

    def transport(url, _token, _timeout, _limit):
        nonlocal index
        operation = module.urllib.parse.urlsplit(url).path
        requests.append(operation)
        need(index < len(capture["exchanges"]), "capture lacks requested exchange")
        row = capture["exchanges"][index]
        index += 1
        need(row["operation"] == operation, "capture operation order mismatch")
        if row["error"] == "transient":
            raise module.TransientError("captured transient failure")
        if row["error"] == "denied":
            raise ValueError("captured snapshot denial")
        return row["response"]

    def clock():
        nonlocal clock_index
        need(clock_index < len(clocks), "capture lacks a required clock observation")
        value = clocks[clock_index]
        clock_index += 1
        return value

    output, error = None, None
    try:
        output = module.read_snapshot(
            capture["request"],
            policy,
            environment={policy["token_env"]: "offline-replay-token"},
            transport=transport,
            clock=clock,
            nonce_factory=lambda: capture["nonce"],
        )
    except ValueError as exc:
        error = str(exc)
    permission = capture["exchanges"][0]["response"] or {}
    expected_errors = {
        "gateway-denied-read": "gateway did not authorize this read",
        "gateway-stale-permission": "permission receipt is future-dated, expired or stale",
        "gateway-expired-permission": "permission receipt is future-dated, expired or stale",
        "gateway-binding-tamper": "permission receipt is not bound to the request and principal",
        "gateway-content-tamper": "snapshot records digest mismatch",
        "gateway-revoked-read": "captured snapshot denial",
    }
    passed = error == expected_errors.get(case_id) if case_id in expected_errors else output is not None
    if case_id == "gateway-denied-read":
        passed = passed and permission.get("allowed") is False and requests == ["/v1/permissions"]
    if case_id in {"gateway-stale-permission", "gateway-expired-permission"}:
        need(clocks, "freshness rejection requires an observed clock")
        checked, expires = moment(permission.get("checked_at")), moment(permission.get("expires_at"))
        passed = passed and checked <= clocks[0] and permission.get("allowed") is True
        passed = passed and (
            clocks[0] >= expires
            if case_id.endswith("expired-permission")
            else clocks[0] < expires and (clocks[0] - checked).total_seconds() > policy["receipt_max_age_seconds"]
        )
    if case_id == "gateway-revoked-read":
        need(clocks, "revocation requires an observed clock")
        rev = capture["revocation"]
        keys(rev, ("request_sha256", "principal", "effective_at", "reason", "evidence_id"), "revocation")
        passed = (
            passed
            and rev["request_sha256"] == module.digest(capture["request"])
            and rev["principal"] == policy["principal"]
        )
        passed = (
            passed
            and known(rev["reason"])
            and known(rev["evidence_id"])
            and moment(permission["checked_at"]) <= moment(rev["effective_at"]) <= clocks[0]
        )
        passed = passed and requests == ["/v1/permissions", "/v1/snapshots"] and permission.get("allowed") is True
    else:
        need(capture["revocation"] is None, "revocation event belongs only to its declared case")
    if case_id == "gateway-transient-recovery":
        passed = passed and any(row["error"] == "transient" for row in capture["exchanges"])
    if case_id == "gateway-approved-read":
        passed = passed and all(row["error"] is None for row in capture["exchanges"])
    need(
        index == len(capture["exchanges"]) and clock_index == len(clocks),
        "unconsumed capture exchanges or clock observations",
    )
    return {
        "mechanical_expectation_met": bool(passed),
        "delivered_snapshot_in_replay": output is not None,
        "operations_replayed": requests,
        "native_diagnostic": error,
        "transport": "injected-offline-replay",
        "live_permission_authenticated": False,
    }


def engine_worker(root, capture):
    sys.path[:0] = [str(Path(root) / "shared/asset-management"), str(Path(root) / "shared/investment-data")]
    from specialist_contract import review_engine, validate_specialist_common

    errors = validate_specialist_common(capture["review"])
    if errors:
        return {"rejected": True, "diagnostic": "invalid review context", "status": None}
    try:
        result = review_engine(capture["review"], capture["request"], capture["result"], capture["benchmark"])
        return {
            "rejected": False,
            "diagnostic": None,
            "status": result["status"],
            "eligible_for_review": result["eligible_for_review"],
            "values_withheld": result["values"] is None,
            "benchmark_breach": any(not row["within_tolerance"] for row in result["comparisons"]),
        }
    except (ValueError, KeyError, TypeError) as exc:
        return {"rejected": True, "diagnostic": str(exc), "status": None}


def engine_replay(root, capture, pins, case_id):
    keys(capture, ("schema_version", "review", "request", "result", "benchmark"), "engine capture")
    need(capture["schema_version"] == ENGINE, "unsupported engine capture")
    need(
        isinstance(capture["request"], dict) and all(capture["request"].get(k) == v for k, v in pins.items()),
        "engine request differs from pinned plan",
    )
    result = subprocess.run(
        [sys.executable, "-B", str(Path(__file__).resolve()), "_engine", "--root", str(Path(root).resolve())],
        input=json.dumps(capture, allow_nan=False),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    need(result.returncode == 0 and not result.stderr, "native engine replay failed unexpectedly")
    observed = json.loads(result.stdout)
    if case_id == "engine-complete-challenge":
        passed = not observed["rejected"] and observed["status"] == "complete" and observed["eligible_for_review"]
    elif case_id == "engine-request-tamper":
        passed = (
            observed["rejected"]
            and observed["diagnostic"] == "engine or benchmark input hash differs from full request"
        )
    elif case_id == "engine-unit-tamper":
        passed = (
            observed["rejected"] and observed["diagnostic"] == "engine/benchmark units differ; no implicit conversion"
        )
    elif case_id == "engine-unsupported-method":
        passed = not observed["rejected"] and observed["status"] == "unsupported" and observed["values_withheld"]
    else:
        passed = (
            not observed["rejected"]
            and observed["status"] == "needs-review"
            and observed["values_withheld"]
            and observed["benchmark_breach"]
        )
    return {
        "mechanical_expectation_met": bool(passed),
        "native_observation": observed,
        "engine_invoked": False,
        "benchmark_independence_authenticated": False,
    }


def assess(root, plan, packet, evidence_root, as_of):
    root, evidence_root = Path(root).resolve(), Path(evidence_root).resolve()
    assessment_day = iso_day(as_of)
    validate_plan(root, plan)
    need(assessment_day >= iso_day(plan["assessment_date"]), "assessment predates plan")
    keys(packet, ("schema_version", "plan_sha256", "provisions", "observations"), "record packet")
    need(
        packet["schema_version"] == RECORDS and packet["plan_sha256"] == plan["plan_sha256"],
        "record plan binding mismatch",
    )
    need(isinstance(packet["provisions"], list) and isinstance(packet["observations"], list), "records must be arrays")
    files, provisions = {}, {}
    for row in packet["provisions"]:
        keys(row, ("id", "owner", "evidence"), "provision")
        need(
            row["id"] in PROVISIONS and row["id"] not in provisions and known(row["owner"]),
            "unknown/duplicate provision or missing owner",
        )
        evidence(evidence_root, row["evidence"], files)
        provisions[row["id"]] = row
    missing_scope = [k for k, v in plan["scope"].items() if v is None]
    seen, observations = set(), []
    for row in packet["observations"]:
        keys(
            row,
            (
                "observation_id",
                "case_id",
                "scope_sha256",
                "observed_at",
                "evidence_kind",
                "execution_kind",
                "capture",
                "reviewer",
                "outcome",
                "rationale",
                "supporting",
            ),
            "observation",
        )
        need(
            ident(row["observation_id"]) and row["observation_id"] not in seen and row["case_id"] in CASES,
            "unknown case or duplicate observation",
        )
        seen.add(row["observation_id"])
        need(row["scope_sha256"] == stable_hash(plan["scope"]), "observation scope binding differs")
        observed_at = moment(row["observed_at"])
        need(
            iso_day(plan["assessment_date"]) <= observed_at.date() <= assessment_day,
            "observation predates plan or is future-dated",
        )
        need(
            row["evidence_kind"] in {"synthetic", "institutional", "unknown"}
            and row["execution_kind"] in {"synthetic", "captured-live", "unknown"},
            "invalid observation origin",
        )
        need(
            row["outcome"] in {"pass", "fail", "not-assessed"} and known(row["rationale"]),
            "outcome and rationale required",
        )
        keys(row["reviewer"], ("id", "role", "authority"), "reviewer")
        need(ident(row["reviewer"]["id"]) and known(row["reviewer"]["role"]), "reviewer identity/role required")
        evidence(evidence_root, row["reviewer"]["authority"], files)
        need(isinstance(row["supporting"], list) and row["supporting"], "supporting evidence required")
        for ref in row["supporting"]:
            evidence(evidence_root, ref, files)
        capture = load_json(evidence(evidence_root, row["capture"], files))
        kind, needed, _ = CASES[row["case_id"]]
        issues = ["missing-scope:" + k for k in missing_scope] + [
            "missing-provision:" + p for p in needed.split() if p not in provisions
        ]
        replay = None
        if kind == "gateway":
            need(
                isinstance(capture.get("clock_values"), list)
                and all(moment(value) <= observed_at for value in capture["clock_values"]),
                "gateway replay clock exceeds observation",
            )
            policy = plan["services"]["gateway_policy"]
            if policy is None:
                issues.append("gateway-policy-not-supplied")
            else:
                need(
                    capture.get("request", {}).get("object_id") == plan["scope"]["object_id"]
                    and capture.get("request", {}).get("audience") == plan["scope"]["audience"],
                    "gateway request object/audience differs from scope",
                )
                replay = gateway_replay(root, capture, policy, row["case_id"])
        elif kind == "engine":
            pins = plan["services"]["engine_pins"]
            if pins is None:
                issues.append("engine-pins-not-supplied")
            else:
                need(
                    capture.get("review", {}).get("object_id") == plan["scope"]["object_id"]
                    and capture.get("review", {}).get("currency") == plan["scope"]["currency"]
                    and capture.get("review", {}).get("audience") == plan["scope"]["audience"]
                    and pins["method_id"] == plan["scope"]["method"]
                    and pins["method_version"] == plan["scope"]["method_version"],
                    "engine scope differs from plan",
                )
                for value in (capture.get("result"), capture.get("benchmark")):
                    if value is not None:
                        need(
                            iso_day(value.get("observed_on")) <= observed_at.date(),
                            "engine capture exceeds observation",
                        )
                replay = engine_replay(root, capture, pins, row["case_id"])
        else:
            keys(
                capture,
                ("schema_version", "case_id", "scope_sha256", "checks", "unresolved_issues"),
                "owner observation",
            )
            need(
                capture["schema_version"] == MANUAL
                and capture["case_id"] == row["case_id"]
                and capture["scope_sha256"] == row["scope_sha256"],
                "owner observation binding differs",
            )
            keys(capture["checks"], OWNER_CHECKS[row["case_id"]], "owner checks")
            for check_id, check in capture["checks"].items():
                keys(check, ("outcome", "observation", "evidence"), "owner check")
                need(
                    check["outcome"] in {"pass", "fail", "not-assessed"} and known(check["observation"]),
                    "owner check outcome/observation required",
                )
                evidence(evidence_root, check["evidence"], files)
                if check["outcome"] != "pass":
                    issues.append("owner-check-" + check["outcome"] + ":" + check_id)
            need(
                isinstance(capture["unresolved_issues"], list) and all(known(v) for v in capture["unresolved_issues"]),
                "owner issues must be explicit",
            )
            issues.extend(capture["unresolved_issues"])
        failed = (
            row["outcome"] == "fail"
            or any(issue.startswith("owner-check-fail:") for issue in issues)
            or (replay is not None and not replay["mechanical_expectation_met"])
        )
        status = (
            "recorded-failure"
            if failed
            else "incomplete-or-unresolved"
            if issues or row["outcome"] == "not-assessed"
            else "synthetic-replay-only"
            if row["evidence_kind"] != "institutional" or row["execution_kind"] != "captured-live"
            else "supplied-capture-unverified"
        )
        observations.append({"record": row, "status": status, "issues": issues, "replay": replay})
    cases = []
    for case_id in CASES:
        matching = [o for o in observations if o["record"]["case_id"] == case_id]
        status = (
            "not-run" if not matching else matching[0]["status"] if len(matching) == 1 else "conflicting-observations"
        )
        cases.append({"case_id": case_id, "criterion": CASES[case_id][2], "status": status, "observations": matching})
    for name, checksum in files.items():
        need(file_hash(safe_file(evidence_root, name)) == checksum, "evidence changed during assessment")
    validate_plan(root, plan)
    counts = Counter(c["status"] for c in cases)
    result = {
        "schema_version": "asset-management-external-report/1.0",
        "plan_sha256": plan["plan_sha256"],
        "packet_sha256": stable_hash(packet),
        "as_of": as_of,
        "scope": plan["scope"],
        "package_count": len(plan["packages"]),
        "missing_scope_fields": missing_scope,
        "missing_provisions": {p: owner for p, owner in PROVISIONS.items() if p not in provisions},
        "cases": cases,
        "counts": dict(sorted(counts.items())),
        "evidence_files": files,
        "live_tests_executed_by_checker": 0,
        "source_authentication": "not-performed",
        "professional_acceptance": "not-established",
        "external_acceptance": "not-established",
        "deployment_authorized": False,
        "action_taken": False,
        "limitations": LIMITS,
    }
    result["report_sha256"] = stable_hash(result)
    return result


def save_report(output, report, packet):
    output = Path(output)
    need(not output.exists() and not output.is_symlink(), "output directory exists")
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "report.json", report)
    write_json(output / "observations.json", packet)
    lines = [
        "# External Asset Management acceptance evidence",
        "",
        "External acceptance is not established. This checker made no live service calls.",
        "",
        "| Case | Evidence status |",
        "| --- | --- |",
    ]
    lines += [f"| {html.escape(c['case_id'])} | {html.escape(c['status'])} |" for c in report["cases"]]
    lines += [
        "",
        "## Missing scope",
        "",
        ", ".join(report["missing_scope_fields"]) or "None supplied as unknown; scope assertions remain unverified.",
        "",
        "## Missing provision owners",
        "",
    ]
    lines += ["- " + html.escape(k + ": " + v) for k, v in report["missing_provisions"].items()]
    lines += ["", "## Limits", ""] + ["- " + x for x in LIMITS] + [""]
    text = "\n".join(lines)
    (output / "report.md").write_text(text, encoding="utf-8")
    need((output / "report.md").read_text(encoding="utf-8") == text, "report readback mismatch")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--root", type=Path, default=ROOT)
    prep.add_argument("--as-of", required=True)
    prep.add_argument("--package", action="append")
    prep.add_argument("--scope", type=Path)
    prep.add_argument("--services", type=Path)
    prep.add_argument("--output-directory", type=Path, required=True)
    check = sub.add_parser("check")
    check.add_argument("--root", type=Path, default=ROOT)
    check.add_argument("--as-of", required=True)
    check.add_argument("--plan", type=Path, required=True)
    check.add_argument("--records", type=Path, required=True)
    check.add_argument("--output-directory", type=Path, required=True)
    worker = sub.add_parser("_engine", help=argparse.SUPPRESS)
    worker.add_argument("--root", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "_engine":
            print(json.dumps(engine_worker(args.root, json.loads(sys.stdin.read())), allow_nan=False))
            return 0
        if args.command == "prepare":
            plan = prepare(
                args.root,
                args.output_directory,
                args.as_of,
                packages=args.package,
                scope=load_json(args.scope) if args.scope else None,
                services=load_json(args.services) if args.services else None,
            )
            print(
                f"Prepared {len(plan['packages'])} package identities and {len(CASES)} external cases; no live execution."
            )
        else:
            packet = load_json(args.records)
            report = assess(args.root, load_json(args.plan), packet, args.records.parent, args.as_of)
            save_report(args.output_directory, report, packet)
            print(f"Evidence states: {report['counts']}; external acceptance not established.")
        return 0
    except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
