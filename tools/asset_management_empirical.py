"""Assess supplied AM empirical observations; never execute or approve a study."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

from acceptance_core import file_hash, known, load_json, package_snapshot, safe_file, stable_hash
from asset_management_readiness_lib import SCOPE_FIELDS
from insurance_empirical_metrics import decimal_text, decimal_value, microseconds

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "asset-management-empirical/1.0"
STATES = ["completed", "failed", "cancelled", "timed-out", "unfinished"]
CONDITIONS = ["baseline", "assisted"]
TOOLS = (
    "asset_management_empirical.py",
    "acceptance_core.py",
    "asset_management_readiness_lib.py",
    "insurance_empirical_metrics.py",
)
LIMITS = [
    "The checker reads supplied records and files; it runs no model, viewer, assistive technology or external service.",
    "Hashes bind bytes, not source truth, genuine sessions, reviewer identity, qualifications or permissions.",
    "Synthetic records test arithmetic only. Complete institutional assertions remain supplied and unverified.",
    "Paired differences are descriptive, not causal uplift; representative coverage and professional acceptance require separate review.",
    "Potential package/measurement slots are scoping aids, not mandatory evaluations or sufficient representative coverage.",
]


def need(value, message):
    if not value:
        raise ValueError(message)


def object_schema(properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def array_schema(items):
    return {"type": "array", "items": items}


TEXT = {"type": "string", "minLength": 1}
NULL_TEXT = {"type": ["string", "null"], "minLength": 1}
IDENT = {"type": "string", "pattern": r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,159}$"}
HASH = {"type": "string", "pattern": r"^[0-9a-f]{64}$"}
STAMP = {
    "type": ["string", "null"],
    "pattern": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})$",
}
BOOL_NULL = {"type": ["boolean", "null"]}
PACKAGE = object_schema({"skill": {"type": "string", "pattern": r"^[a-z0-9]+(?:-[a-z0-9]+)*$"}, "content_sha256": HASH})
ENVIRONMENT = object_schema(
    {
        field: NULL_TEXT
        for field in (
            "os",
            "os_version",
            "viewer",
            "viewer_version",
            "assistive_technology",
            "assistive_technology_version",
        )
    }
)
COMMON_PLAN = {
    "plan_id": IDENT,
    "plan_sha256": HASH,
    "case_id": IDENT,
    "stage": TEXT,
    "frozen_at": STAMP,
    "packages": array_schema(PACKAGE),
    "mapping_evidence_id": NULL_TEXT,
    "input_evidence_ids": array_schema(IDENT),
    "criteria_evidence_id": NULL_TEXT,
    "manifest_evidence_id": NULL_TEXT,
}
PERFORMANCE_PLAN = object_schema(
    {
        **COMMON_PLAN,
        "baseline_method": NULL_TEXT,
        "runtime_ids": object_schema({condition: NULL_TEXT for condition in CONDITIONS}),
        "eligible_items": array_schema(IDENT),
        "review_stage": {"enum": ["first-draft", "revised"]},
        "currency": {"type": ["string", "null"], "pattern": "^[A-Z]{3}$"},
        "cost_basis": {"enum": ["billed", "estimated", None]},
    }
)
PERFORMANCE_RUN = object_schema(
    {
        "run_id": IDENT,
        "plan_id": IDENT,
        "plan_sha256": HASH,
        "condition": {"enum": CONDITIONS},
        "runtime_id": NULL_TEXT,
        "status": {"enum": STATES},
        "input_evidence_ids": array_schema(IDENT),
        "criteria_evidence_id": NULL_TEXT,
        "output_evidence_id": NULL_TEXT,
        "timing_evidence_id": NULL_TEXT,
        "started_at": STAMP,
        "first_draft_at": STAMP,
        "review_finished_at": STAMP,
        "stopped_at": STAMP,
        "attempts": array_schema(
            object_schema(
                {"attempt_id": IDENT, "request_id": IDENT, "status": {"enum": STATES}, "evidence_id": NULL_TEXT}
            )
        ),
        "tokens": object_schema(
            {
                "input": {"type": ["integer", "null"], "minimum": 0},
                "output": {"type": ["integer", "null"], "minimum": 0},
                "evidence_id": NULL_TEXT,
            }
        ),
        "cost_coverage": object_schema({"complete": BOOL_NULL, "evidence_id": NULL_TEXT}),
        "costs": array_schema(
            object_schema(
                {
                    "charge_id": IDENT,
                    "attempt_ids": array_schema(IDENT),
                    "category": {"enum": ["provider", "other-service", "human-labor"]},
                    "currency": {"type": "string", "pattern": "^[A-Z]{3}$"},
                    "basis": {"enum": ["billed", "estimated"]},
                    "amount": {"type": ["string", "null"], "pattern": r"^[+-]?\d+(?:\.\d+)?$"},
                    "evidence_id": NULL_TEXT,
                    "usage_evidence_id": NULL_TEXT,
                    "rate_evidence_id": NULL_TEXT,
                }
            )
        ),
        "review": {
            "type": ["object", "null"],
            **{
                key: value
                for key, value in object_schema(
                    {
                        "assessment_id": IDENT,
                        "reviewer_id": NULL_TEXT,
                        "output_evidence_id": NULL_TEXT,
                        "review_stage": {"enum": ["first-draft", "revised"]},
                        "items": array_schema(
                            object_schema(
                                {
                                    "item_id": IDENT,
                                    "reviewed": BOOL_NULL,
                                    "requires_correction": BOOL_NULL,
                                    "evidence_id": NULL_TEXT,
                                }
                            )
                        ),
                    }
                ).items()
                if key != "type"
            },
        },
    }
)
ACCESS_PLAN = object_schema(
    {
        **COMMON_PLAN,
        "output_evidence_id": NULL_TEXT,
        "environment": ENVIRONMENT,
        "tasks": array_schema(object_schema({"task_id": IDENT, "expected_behavior": TEXT})),
    }
)
ACCESS_OBSERVATION = object_schema(
    {
        "observation_id": IDENT,
        "plan_id": IDENT,
        "plan_sha256": HASH,
        "task_id": IDENT,
        "reviewer_id": NULL_TEXT,
        "session_evidence_id": NULL_TEXT,
        "output_evidence_id": NULL_TEXT,
        "observed_at": STAMP,
        "environment": ENVIRONMENT,
        "outcome": {"enum": ["passed", "failed", "not-run"]},
        "observed_behavior": TEXT,
    }
)
RECORD_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "AM supplied empirical observations, not acceptance",
    **object_schema(
        {
            "schema_version": {"enum": [SCHEMA]},
            "study_id": NULL_TEXT,
            "as_of": STAMP,
            "source_kind": {"enum": ["unknown", "synthetic", "institutional"]},
            "scope": object_schema({name: NULL_TEXT for name in SCOPE_FIELDS}),
            "tool_snapshot_sha256": HASH,
            "protocol_evidence_id": NULL_TEXT,
            "packages": array_schema(PACKAGE),
            "evidence": array_schema(
                object_schema({"evidence_id": IDENT, "path": TEXT, "sha256": HASH, "locator": TEXT})
            ),
            "reviewers": array_schema(
                object_schema({"reviewer_id": IDENT, "name": TEXT, "role": TEXT, "authority_evidence_id": NULL_TEXT})
            ),
            "runtimes": array_schema(
                object_schema(
                    {
                        "runtime_id": IDENT,
                        "kind": {"enum": ["manual", "model", "other"]},
                        "name": NULL_TEXT,
                        "version": NULL_TEXT,
                        "model_identity": NULL_TEXT,
                        "model_version": NULL_TEXT,
                        "evidence_id": NULL_TEXT,
                    }
                )
            ),
            "performance_plans": array_schema(PERFORMANCE_PLAN),
            "performance_runs": array_schema(PERFORMANCE_RUN),
            "accessibility_plans": array_schema(ACCESS_PLAN),
            "accessibility_observations": array_schema(ACCESS_OBSERVATION),
        }
    ),
}


def validate(value, schema=RECORD_SCHEMA, label="record"):
    """Validate the documented JSON-schema subset without another dependency."""
    if "enum" in schema:
        need(value in schema["enum"] and not isinstance(value, (dict, list)), label + ": invalid enumerated value")
    types = schema.get("type")
    if types:
        types = types if isinstance(types, list) else [types]
        actual = (
            "null"
            if value is None
            else "boolean"
            if type(value) is bool
            else "integer"
            if type(value) is int
            else "string"
            if isinstance(value, str)
            else "array"
            if isinstance(value, list)
            else "object"
            if isinstance(value, dict)
            else "unsupported"
        )
        need(actual in types, label + ": unsupported value type")
    if value is None:
        return
    if isinstance(value, dict):
        need(set(value) == set(schema["required"]), label + ": missing or unexpected fields")
        for key, item in value.items():
            validate(item, schema["properties"][key], label + "." + key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            validate(item, schema["items"], f"{label}[{index}]")
    elif isinstance(value, str):
        need(len(value.strip()) >= schema.get("minLength", 0), label + ": empty text")
        if "pattern" in schema:
            need(re.fullmatch(schema["pattern"], value) is not None, label + ": invalid text format")
    elif type(value) is int:
        need(value >= schema.get("minimum", value), label + ": value below minimum")


def tool_snapshot():
    directory = Path(__file__).resolve().parent
    files = {name: file_hash(safe_file(directory, name)) for name in TOOLS}
    return {"files": files, "sha256": stable_hash(files)}


def empty_record(root=ROOT, skills=None):
    root = Path(root)
    installed = sorted(p.parent.name for p in (root / "skills/asset-management").glob("*/SKILL.md"))
    selected = installed if skills is None else list(skills)
    need(
        selected and len(selected) == len(set(selected)) and set(selected) <= set(installed),
        "select unique installed AM packages",
    )
    return {
        "schema_version": SCHEMA,
        "study_id": None,
        "as_of": None,
        "source_kind": "unknown",
        "scope": {field: None for field in SCOPE_FIELDS},
        "tool_snapshot_sha256": tool_snapshot()["sha256"],
        "protocol_evidence_id": None,
        "packages": [
            {
                "skill": name,
                "content_sha256": package_snapshot(root / "skills/asset-management" / name)["content_sha256"],
            }
            for name in selected
        ],
        "evidence": [],
        "reviewers": [],
        "runtimes": [],
        "performance_plans": [],
        "performance_runs": [],
        "accessibility_plans": [],
        "accessibility_observations": [],
    }


def plan_hash(plan):
    return stable_hash({key: value for key, value in plan.items() if key != "plan_sha256"})


def duplicates(values):
    return {value for value, count in Counter(values).items() if count > 1}


def refs_supported(values, valid):
    return bool(values) and len(values) == len(set(values)) and set(values) <= valid


def ratio(value):
    return {"numerator": value.numerator, "denominator": value.denominator}


def plan_issues(plan, record, valid_evidence, valid_packages, context):
    issues = list(context)
    if plan["plan_sha256"] != plan_hash(plan):
        issues.append("plan-hash-mismatch")
    selected = {row["skill"]: row["content_sha256"] for row in record["packages"]}
    names = [row["skill"] for row in plan["packages"]]
    if (
        not names
        or duplicates(names)
        or any(
            row["skill"] not in valid_packages or selected.get(row["skill"]) != row["content_sha256"]
            for row in plan["packages"]
        )
    ):
        issues.append("plan-package-binding-unresolved")
    if not refs_supported(plan["input_evidence_ids"], valid_evidence):
        issues.append("planned-input-evidence-unresolved")
    for key in ("mapping_evidence_id", "criteria_evidence_id", "manifest_evidence_id"):
        if plan[key] not in valid_evidence:
            issues.append(key + "-unresolved")
    try:
        need(plan["frozen_at"] is not None and record["as_of"] is not None, "missing time")
        need(microseconds(plan["frozen_at"]) <= microseconds(record["as_of"]), "future plan")
    except (ValueError, TypeError):
        issues.append("plan-chronology-unresolved")
    return issues


def review_metrics(run, plan, valid_evidence, valid_reviewers, duplicate_assessments):
    review = run["review"]
    result = {"eligible_count": len(plan["eligible_items"]), "reviewed_count": 0, "correction_count": 0, "rate": None}
    issues = []
    eligible = set(plan["eligible_items"])
    if not eligible or duplicates(plan["eligible_items"]):
        issues.append("eligible-item-inventory-invalid")
    if review is None:
        return result, issues + ["review-not-supplied"]
    if review["assessment_id"] in duplicate_assessments or review["reviewer_id"] not in valid_reviewers:
        issues.append("review-identity-unresolved")
    if (
        review["review_stage"] != plan["review_stage"]
        or review["output_evidence_id"] != run["output_evidence_id"]
        or review["output_evidence_id"] not in valid_evidence
    ):
        issues.append("review-output-or-stage-mismatch")
    items = review["items"]
    ids = [item["item_id"] for item in items]
    if duplicates(ids) or set(ids) - eligible:
        issues.append("review-item-identity-invalid")
    supported = [
        item
        for item in items
        if item["item_id"] in eligible
        and item["reviewed"] is True
        and type(item["requires_correction"]) is bool
        and item["evidence_id"] in valid_evidence
    ]
    if not issues:
        result["reviewed_count"] = len(supported)
        result["correction_count"] = sum(item["requires_correction"] for item in supported)
    if set(ids) != eligible or len(supported) != len(eligible):
        issues.append("review-coverage-incomplete")
    if not issues:
        result["rate"] = ratio(Fraction(result["correction_count"], len(eligible)))
    return result, issues


def cost_metrics(run, plan, valid_evidence, duplicate_charges, documents):
    issues, total = [], Fraction(0)
    attempts = {row["attempt_id"] for row in run["attempts"]}
    covered = set()
    if (
        run["cost_coverage"]["complete"] is not True
        or run["cost_coverage"]["evidence_id"] not in valid_evidence
        or not run["costs"]
    ):
        issues.append("cost-coverage-unresolved")
    coverage = documents.get(run["cost_coverage"]["evidence_id"])
    if (
        coverage
        != {
            "schema_version": "asset-management-cost-coverage/1.0",
            "run_id": run["run_id"],
            "complete": True,
            "attempt_ids": sorted(attempts),
        }
        or not isinstance(coverage, dict)
        or coverage.get("complete") is not True
    ):
        issues.append("cost-coverage-source-mismatch")
    for charge in run["costs"]:
        if charge["charge_id"] in duplicate_charges:
            issues.append("duplicate-charge-identity")
        if not refs_supported(charge["attempt_ids"], attempts):
            issues.append("cost-attempt-binding-unresolved")
        covered.update(charge["attempt_ids"])
        if charge["currency"] != plan["currency"] or charge["basis"] != plan["cost_basis"]:
            issues.append("cost-currency-or-basis-mismatch")
        if charge["evidence_id"] not in valid_evidence or (
            charge["basis"] == "estimated"
            and (charge["usage_evidence_id"] not in valid_evidence or charge["rate_evidence_id"] not in valid_evidence)
        ):
            issues.append("cost-evidence-unresolved")
        source = documents.get(charge["evidence_id"], {})
        expected = {key: charge[key] for key in ("charge_id", "attempt_ids", "category", "currency", "basis", "amount")}
        if (
            not isinstance(source, dict)
            or source.get("schema_version") != "asset-management-cost-source/1.0"
            or not isinstance(source.get("charges"), list)
            or [
                row
                for row in source["charges"]
                if isinstance(row, dict) and row.get("charge_id") == charge["charge_id"]
            ]
            != [expected]
        ):
            issues.append("cost-source-mismatch")
        try:
            amount = decimal_value(charge["amount"])
            if charge["basis"] == "estimated":
                usage, rate = (
                    documents.get(charge["usage_evidence_id"], {}),
                    documents.get(charge["rate_evidence_id"], {}),
                )
                need(isinstance(usage, dict) and isinstance(rate, dict), "usage and rate records")
                need(
                    set(usage) == {"schema_version", "charge_id", "quantity", "unit"}
                    and set(rate) == {"schema_version", "charge_id", "amount_per_unit", "unit", "currency"},
                    "usage and rate shape",
                )
                need(
                    usage["schema_version"] == "asset-management-cost-usage/1.0"
                    and rate["schema_version"] == "asset-management-cost-rate/1.0",
                    "usage and rate versions",
                )
                need(
                    usage["charge_id"] == rate["charge_id"] == charge["charge_id"]
                    and known(usage["unit"])
                    and usage["unit"] == rate["unit"]
                    and rate["currency"] == charge["currency"],
                    "usage and rate bindings",
                )
                need(
                    decimal_value(usage["quantity"]) * decimal_value(rate["amount_per_unit"]) == amount,
                    "estimate arithmetic",
                )
            total += amount
        except (ValueError, KeyError, TypeError):
            issues.append("cost-amount-unresolved")
    if not attempts or covered != attempts:
        issues.append("attempt-cost-coverage-incomplete")
    return (None if issues else decimal_text(total)), issues


def assignment(run, plan, record, valid_evidence, valid_reviewers, runtimes, collision, base_issues, documents):
    result = {
        "run_id": run["run_id"],
        "condition": run["condition"],
        "status": run["status"],
        "first_draft_seconds": None,
        "reviewed_packet_seconds": None,
        "elapsed_seconds": None,
        "elapsed_kind": None,
        "cost": None,
        "currency": plan["currency"],
        "cost_basis": plan["cost_basis"],
        "corrections": None,
        "tokens": {"input": None, "output": None},
        "issues": list(base_issues),
    }
    issues = result["issues"]
    if run["plan_sha256"] != plan["plan_sha256"]:
        issues.append("run-plan-binding-mismatch")
    if (
        not refs_supported(run["input_evidence_ids"], valid_evidence)
        or set(run["input_evidence_ids"]) != set(plan["input_evidence_ids"])
        or run["criteria_evidence_id"] != plan["criteria_evidence_id"]
    ):
        issues.append("run-input-or-criteria-mismatch")
    for attempt in run["attempts"]:
        if (
            attempt["attempt_id"] in collision["attempt"]
            or attempt["request_id"] in collision["request"]
            or attempt["evidence_id"] not in valid_evidence
        ):
            issues.append("attempt-binding-unresolved")
    if not run["attempts"] or (
        run["status"] == "completed"
        and (
            not any(row["status"] == "completed" for row in run["attempts"])
            or any(row["status"] == "unfinished" for row in run["attempts"])
        )
    ):
        issues.append("attempt-inventory-inconsistent")
    if run["runtime_id"] != plan["runtime_ids"][run["condition"]] or run["runtime_id"] not in runtimes:
        issues.append("runtime-binding-unresolved")
    if run["status"] == "completed" and run["output_evidence_id"] not in valid_evidence:
        issues.append("completed-output-unresolved")
    foundational = bool(issues)
    review, review_issues = review_metrics(run, plan, valid_evidence, valid_reviewers, collision["assessment"])
    cost, cost_issues = cost_metrics(run, plan, valid_evidence, collision["charge"], documents)
    token_source = documents.get(run["tokens"]["evidence_id"])
    token_bound = token_source == {
        "schema_version": "asset-management-token-source/1.0",
        "run_id": run["run_id"],
        "input": run["tokens"]["input"],
        "output": run["tokens"]["output"],
    } and all(token_source.get(key) is None or type(token_source.get(key)) is int for key in ("input", "output"))
    if not foundational:
        result["corrections"] = review
        result["cost"] = cost
        if run["tokens"]["evidence_id"] in valid_evidence and token_bound:
            result["tokens"] = {key: run["tokens"][key] for key in ("input", "output")}
    if any(run["tokens"][key] is not None for key in ("input", "output")) and (
        run["tokens"]["evidence_id"] not in valid_evidence or not token_bound
    ):
        issues.append("token-evidence-unresolved")
    issues.extend(review_issues + cost_issues)
    try:
        need(not foundational and run["timing_evidence_id"] in valid_evidence, "timing evidence")
        timing_source = {
            "schema_version": "asset-management-timing-source/1.0",
            **{
                key: run[key]
                for key in (
                    "run_id",
                    "plan_id",
                    "plan_sha256",
                    "status",
                    "started_at",
                    "first_draft_at",
                    "review_finished_at",
                    "stopped_at",
                )
            },
        }
        need(documents.get(run["timing_evidence_id"]) == timing_source, "timing source binding")
        start, stop = microseconds(run["started_at"]), microseconds(run["stopped_at"])
        need(microseconds(plan["frozen_at"]) <= start <= stop <= microseconds(record["as_of"]), "chronology")
        result["elapsed_seconds"] = decimal_text(Fraction(stop - start, 1_000_000))
        result["elapsed_kind"] = "completed" if run["status"] == "completed" else "censored"
        if run["status"] == "completed":
            draft, finish = microseconds(run["first_draft_at"]), microseconds(run["review_finished_at"])
            need(start <= draft <= finish <= stop, "completion chronology")
            result["first_draft_seconds"] = decimal_text(Fraction(draft - start, 1_000_000))
            if not review_issues:
                result["reviewed_packet_seconds"] = decimal_text(Fraction(finish - start, 1_000_000))
    except (ValueError, TypeError):
        result.update(first_draft_seconds=None, reviewed_packet_seconds=None, elapsed_seconds=None, elapsed_kind=None)
        issues.append("timing-or-chronology-unresolved")
    result["issues"] = sorted(set(issues))
    return result


def assess_record(root, evidence_root, record):
    validate(record)
    root, evidence_root = Path(root), Path(evidence_root)
    for collection, field in (
        ("packages", "skill"),
        ("evidence", "evidence_id"),
        ("reviewers", "reviewer_id"),
        ("runtimes", "runtime_id"),
        ("performance_runs", "run_id"),
        ("accessibility_observations", "observation_id"),
    ):
        need(not duplicates(row[field] for row in record[collection]), "duplicate " + collection + " identity")
    all_plans = record["performance_plans"] + record["accessibility_plans"]
    need(not duplicates(plan["plan_id"] for plan in all_plans), "duplicate plan identity")
    current_tools = tool_snapshot()
    context = ["scope-unknown:" + key for key, value in record["scope"].items() if not known(value)]
    if record["source_kind"] == "unknown":
        context.append("source-kind-unknown")
    if not known(record["study_id"]):
        context.append("study-identity-unknown")
    if record["tool_snapshot_sha256"] != current_tools["sha256"]:
        context.append("tool-snapshot-mismatch")
    try:
        microseconds(record["as_of"])
    except (ValueError, TypeError):
        context.append("assessment-cutoff-unknown")
    valid_evidence, evidence_results, identities, documents = set(), [], Counter(), {}
    candidates = []
    for row in record["evidence"]:
        issue = None
        try:
            path = safe_file(evidence_root, row["path"])
            identity = (path.stat().st_dev, path.stat().st_ino)
            identities[identity] += 1
            need(file_hash(path) == row["sha256"], "hash")
        except (OSError, ValueError):
            identity, issue = None, "file-binding-unresolved"
        candidates.append((row, identity, issue))
    for row, identity, issue in candidates:
        if identity is not None and identities[identity] > 1:
            issue = "evidence-file-alias"
        if issue is None:
            valid_evidence.add(row["evidence_id"])
            try:
                documents[row["evidence_id"]] = load_json(safe_file(evidence_root, row["path"]))
            except (ValueError, OSError, UnicodeError):
                pass
        evidence_results.append(
            {"evidence_id": row["evidence_id"], "status": "bound-unverified" if issue is None else issue}
        )
    if record["protocol_evidence_id"] not in valid_evidence:
        context.append("protocol-evidence-unresolved")
    package_results, valid_packages = [], set()
    for row in record["packages"]:
        try:
            current = package_snapshot(root / "skills/asset-management" / row["skill"])["content_sha256"]
        except (ValueError, OSError):
            current = None
        valid = current == row["content_sha256"]
        if valid:
            valid_packages.add(row["skill"])
        package_results.append({**row, "current_sha256": current, "matches": valid})
    valid_reviewers = {
        row["reviewer_id"]
        for row in record["reviewers"]
        if row["authority_evidence_id"] in valid_evidence and known(row["name"]) and known(row["role"])
    }
    runtimes = {
        row["runtime_id"]
        for row in record["runtimes"]
        if row["evidence_id"] in valid_evidence
        and known(row["name"])
        and known(row["version"])
        and (row["kind"] != "model" or (known(row["model_identity"]) and known(row["model_version"])))
    }
    runs = record["performance_runs"]
    collision = {
        "attempt": duplicates(a["attempt_id"] for run in runs for a in run["attempts"]),
        "request": duplicates(a["request_id"] for run in runs for a in run["attempts"]),
        "charge": duplicates(c["charge_id"] for run in runs for c in run["costs"]),
        "assessment": duplicates(run["review"]["assessment_id"] for run in runs if run["review"] is not None),
    }
    performance = []
    repeated_cases = duplicates((p["case_id"], p["stage"]) for p in record["performance_plans"])
    for plan in record["performance_plans"]:
        problems = plan_issues(plan, record, valid_evidence, valid_packages, context)
        if (plan["case_id"], plan["stage"]) in repeated_cases:
            problems.append("duplicate-case-stage-inventory")
        if not known(plan["baseline_method"]):
            problems.append("baseline-method-unresolved")
        assignments = []
        for condition in CONDITIONS:
            found = [run for run in runs if run["plan_id"] == plan["plan_id"] and run["condition"] == condition]
            if len(found) != 1:
                assignments.append(
                    {
                        "condition": condition,
                        "status": "missing" if not found else "conflicting",
                        "source_run_ids": [run["run_id"] for run in found],
                        "issues": ["assignment-coverage-unresolved"],
                        "observations": found,
                    }
                )
            else:
                assignments.append(
                    assignment(
                        found[0],
                        plan,
                        record,
                        valid_evidence,
                        valid_reviewers,
                        runtimes,
                        collision,
                        problems,
                        documents,
                    )
                )
        paired = all(row["status"] == "completed" and not row["issues"] for row in assignments)
        comparison = None
        if paired:
            baseline, assisted = assignments
            comparison = {
                field: decimal_text(decimal_value(assisted[field]) - decimal_value(baseline[field]))
                for field in ("first_draft_seconds", "reviewed_packet_seconds", "cost")
            }
            comparison["correction_rate_difference"] = ratio(
                Fraction(**assisted["corrections"]["rate"]) - Fraction(**baseline["corrections"]["rate"])
            )
        performance.append(
            {
                "plan_id": plan["plan_id"],
                "issues": problems,
                "assignments": assignments,
                "matched_pair": paired,
                "assisted_minus_baseline": comparison,
            }
        )
    access = []
    for plan in record["accessibility_plans"]:
        problems = plan_issues(plan, record, valid_evidence, valid_packages, context)
        task_ids = [task["task_id"] for task in plan["tasks"]]
        if not task_ids or duplicates(task_ids):
            problems.append("accessibility-task-inventory-invalid")
        if plan["output_evidence_id"] not in valid_evidence or not all(
            known(value) for value in plan["environment"].values()
        ):
            problems.append("accessibility-output-or-environment-unresolved")
        observations = [row for row in record["accessibility_observations"] if row["plan_id"] == plan["plan_id"]]
        if any(row["task_id"] not in task_ids for row in observations):
            problems.append("observation-outside-task-inventory")
        tasks = []
        for task_id in task_ids:
            found = [row for row in observations if row["task_id"] == task_id]
            issues = list(problems)
            if len(found) != 1:
                issues.append("task-observation-coverage-unresolved")
            for row in found:
                if (
                    row["plan_sha256"] != plan["plan_sha256"]
                    or row["reviewer_id"] not in valid_reviewers
                    or row["session_evidence_id"] not in valid_evidence
                    or row["output_evidence_id"] != plan["output_evidence_id"]
                    or row["environment"] != plan["environment"]
                ):
                    issues.append("session-binding-unresolved")
                session = documents.get(row["session_evidence_id"], {})
                expected = {key: value for key, value in row.items() if key != "session_evidence_id"}
                if (
                    not isinstance(session, dict)
                    or session.get("schema_version") != "asset-management-accessibility-session/1.0"
                    or not isinstance(session.get("observations"), list)
                    or sum(observation == expected for observation in session["observations"]) != 1
                ):
                    issues.append("session-source-mismatch")
                try:
                    need(
                        microseconds(plan["frozen_at"])
                        <= microseconds(row["observed_at"])
                        <= microseconds(record["as_of"]),
                        "chronology",
                    )
                except (ValueError, TypeError):
                    issues.append("session-chronology-unresolved")
            status = (
                "recorded-failure"
                if any(row["outcome"] == "failed" for row in found)
                else "incomplete-or-unresolved"
                if issues or any(row["outcome"] == "not-run" for row in found)
                else "supplied-pass-unverified"
            )
            tasks.append({"task_id": task_id, "status": status, "issues": sorted(set(issues)), "observations": found})
        access.append({"plan_id": plan["plan_id"], "issues": problems, "tasks": tasks})
    performance_ids = {p["plan_id"] for p in record["performance_plans"]}
    access_ids = {p["plan_id"] for p in record["accessibility_plans"]}
    slots = [
        {
            "skill": row["skill"],
            "kind": kind,
            "mapped_plan_ids": [
                p["plan_id"] for p in record[field] if row["skill"] in {x["skill"] for x in p["packages"]}
            ],
        }
        for row in record["packages"]
        for kind, field in (("performance", "performance_plans"), ("accessibility", "accessibility_plans"))
    ]
    report = {
        "schema_version": "asset-management-empirical-assessment/1.0",
        "record_sha256": stable_hash(record),
        "tool_snapshot": current_tools,
        "source_record": record,
        "context_issues": context,
        "evidence": evidence_results,
        "packages": package_results,
        "performance": performance,
        "accessibility": access,
        "orphan_performance_runs": [run for run in runs if run["plan_id"] not in performance_ids],
        "orphan_accessibility_observations": [
            row for row in record["accessibility_observations"] if row["plan_id"] not in access_ids
        ],
        "potential_plan_slots": slots,
        "slot_interpretation": "Scoping aid only. Workflow plans may cover multiple packages through explicit mapping; slots are neither mandatory evaluations nor sufficient coverage.",
        "observed_performance_assignments": len(runs),
        "observed_accessibility_assertions": len(record["accessibility_observations"]),
        "empirical_evidence": "not-observed"
        if not runs and not record["accessibility_observations"]
        else "synthetic-only"
        if record["source_kind"] == "synthetic"
        else "source-kind-unknown"
        if record["source_kind"] == "unknown"
        else "supplied-observations-unverified",
        "institution_acceptance": "not-established",
        "deployment_authorized": False,
        "action_taken": False,
        "limitations": LIMITS,
    }
    report["assessment_sha256"] = stable_hash(report)
    return report


def render_report(result):
    def literal(value):
        return html.escape(str(value)).replace("|", "\\|").replace("\n", " ")

    lines = [
        "# AM empirical evidence assessment",
        "",
        "Institutional acceptance is not established; deployment authority is none.",
        "",
        "Evidence: " + result["empirical_evidence"] + ".",
        "",
        f"Supplied assignments: {result['observed_performance_assignments']}; accessibility assertions: {result['observed_accessibility_assertions']}.",
        "",
        result["slot_interpretation"],
        "",
        "Context issues: " + literal("; ".join(result["context_issues"]) or "none recorded") + ".",
        "",
        "| Performance plan | Condition | Status | First draft seconds | Reviewed packet seconds | Cost | Issues |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for plan in result["performance"]:
        for row in plan["assignments"]:
            lines.append(
                "| "
                + " | ".join(
                    literal(value)
                    for value in (
                        plan["plan_id"],
                        row["condition"],
                        row["status"],
                        row.get("first_draft_seconds"),
                        row.get("reviewed_packet_seconds"),
                        row.get("cost"),
                        "; ".join(row["issues"]),
                    )
                )
                + " |"
            )
        lines += [
            "",
            "Matched pair: "
            + literal(plan["matched_pair"])
            + "; descriptive assisted-minus-baseline: "
            + literal(plan["assisted_minus_baseline"])
            + ".",
            "",
        ]
    lines += ["", "| Accessibility plan | Task | State | Issues |", "| --- | --- | --- | --- |"]
    for plan in result["accessibility"]:
        for task in plan["tasks"]:
            lines.append(
                "| "
                + " | ".join(
                    literal(value)
                    for value in (plan["plan_id"], task["task_id"], task["status"], "; ".join(task["issues"]))
                )
                + " |"
            )
    lines += (
        ["", "## Limits", ""]
        + ["- " + value for value in LIMITS]
        + [
            "",
            "Full per-assignment measures, expected inventories, unassigned observations and original assertions are retained in assessment.json.",
            "",
        ]
    )
    return "\n".join(lines)


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    need(load_json(path) == value, "saved JSON readback mismatch")


def save_assessment(root, record_path, output):
    record_path, output = Path(record_path), Path(output)
    need(not output.exists() and not output.is_symlink(), "output directory already exists")
    before = record_path.read_bytes()
    record = load_json(record_path)
    result = assess_record(root, record_path.parent, record)
    need(record_path.read_bytes() == before, "record changed during assessment")
    need(assess_record(root, record_path.parent, record) == result, "evidence or package changed during assessment")
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "assessment.json", result)
    write_json(output / "record.json", record)
    report = render_report(result)
    with (output / "report.md").open("x", encoding="utf-8") as stream:
        stream.write(report)
    need((output / "report.md").read_text() == report, "report readback mismatch")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--root", type=Path, default=ROOT)
    prepare.add_argument("--package", action="append", dest="skills")
    prepare.add_argument("--output", type=Path, required=True)
    assess = commands.add_parser("assess")
    assess.add_argument("--root", type=Path, default=ROOT)
    assess.add_argument("--record", type=Path, required=True)
    assess.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            record = empty_record(args.root, args.skills)
            validate(record)
            write_json(args.output, record)
            print(f"Prepared {len(record['packages'])} package bindings; no plans or observations invented.")
        else:
            result = save_assessment(args.root, args.record, args.output_directory)
            print("Saved empirical assessment: " + result["empirical_evidence"] + "; acceptance not established.")
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
