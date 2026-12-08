"""Bounded local empirical-observation checks; no authentication or acceptance."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path, PurePosixPath
import re

from acceptance_core import file_hash, known, package_snapshot, safe_file, stable_hash

SCHEMA = "insurance-empirical-observations/1.0"
SKILLS = ("health-utilization-review-packager", "health-claim-payment-reviewer")
EVALUATIONS = tuple(f"{skill}/{kind}" for skill in SKILLS for kind in ("planned-accessibility", "planned-latency-cost"))
TASKS = ("headings", "tables", "evidence-navigation", "conclusions-gaps")
SCOPE = ("institution", "environment", "market", "program", "product", "jurisdiction", "method")
TOOL_FILES = (
    "insurance_empirical_lib.py",
    "insurance_empirical_metrics.py",
    "check_insurance_empirical.py",
    "acceptance_core.py",
)
RUN_STATES = {"completed", "failed", "cancelled", "timed-out", "unfinished"}
LIMITS = [
    "Local hashes and complete records do not authenticate sources, reviewers, qualifications or actual execution.",
    "Calculated measures describe only supplied, internally consistent observations; synthetic arithmetic never closes a real empirical evaluation.",
    "Accessibility outcomes remain supplied assertions. No viewer or assistive-technology session is executed or independently verified.",
    "No representative coverage, causal benefit, professional acceptance, deployment or external action is established.",
]


def need(value, message):
    if not value:
        raise ValueError(message)


def exact(value, fields, label):
    need(isinstance(value, dict) and set(value) == set(fields.split()), f"{label}: exact fields required: {fields}")


def text(value, label, nullable=False, known_text=False):
    if nullable and value is None:
        return
    need(isinstance(value, str) and bool(value.strip()), label + ": nonempty text required")
    if known_text:
        need(known(value), label + ": known text or permitted null required")


def array(value, label, nonempty=False):
    need(isinstance(value, list) and (not nonempty or bool(value)), label + ": array required")


def ids(value, label, nonempty=False):
    array(value, label, nonempty)
    for item in value:
        text(item, label + " item")


def enum(value, allowed, label):
    need(isinstance(value, str) and value in allowed, label + ": invalid value")


def boolean(value, label, nullable=False):
    need(type(value) is bool or (nullable and value is None), label + ": boolean required")


def sha(value, label):
    need(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None, label + ": SHA-256 required")


def currency(value, label):
    need(
        isinstance(value, str) and re.fullmatch(r"[A-Z]{3}", value) is not None,
        label + ": three uppercase letters required",
    )


def amount(value, label):
    if value is None:
        return
    need(
        isinstance(value, str) and re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]{1,18})?", value) is not None,
        label + ": decimal string required",
    )
    need(sum(c in "0123456789" for c in value) <= 80, label + ": at most 80 digits permitted")


def no_floats(value):
    need(not isinstance(value, float), "JSON floating-point values are not permitted")
    if isinstance(value, dict):
        for item in value.values():
            no_floats(item)
    elif isinstance(value, list):
        for item in value:
            no_floats(item)


def unique(rows, field, label):
    values = [row[field] for row in rows]
    need(len(values) == len(set(values)), label + ": duplicate " + field)


def validate_structure(record):
    """Validate shapes only; source/identity consistency is reported separately."""
    no_floats(record)
    exact(
        record,
        "schema_version run_id evidence_kind scope protocol_evidence_id declared_evaluations packages reviewers evidence performance_plans performance_runs accessibility_plans accessibility_observations",
        "record",
    )
    need(record["schema_version"] == SCHEMA, "unsupported empirical record schema")
    text(record["run_id"], "run_id", nullable=True)
    enum(record["evidence_kind"], {"institutional", "synthetic", "unknown"}, "evidence_kind")
    exact(record["scope"], " ".join(SCOPE), "scope")
    for field in SCOPE:
        text(record["scope"][field], "scope." + field, nullable=True, known_text=True)
    text(record["protocol_evidence_id"], "protocol_evidence_id", nullable=True)
    ids(record["declared_evaluations"], "declared_evaluations")
    need(
        len(record["declared_evaluations"]) == 4 and set(record["declared_evaluations"]) == set(EVALUATIONS),
        "exactly the four declared evaluations required",
    )
    for collection in (
        "packages",
        "reviewers",
        "evidence",
        "performance_plans",
        "performance_runs",
        "accessibility_plans",
        "accessibility_observations",
    ):
        array(record[collection], collection)
    for row in record["evidence"]:
        exact(row, "evidence_id path sha256 locator", "evidence")
        for field in ("evidence_id", "path", "locator"):
            text(row[field], "evidence." + field)
        path = PurePosixPath(row["path"])
        need(
            not path.is_absolute()
            and row["path"] == path.as_posix()
            and "\\" not in row["path"]
            and all(part not in {"", ".", ".."} for part in row["path"].split("/")),
            "evidence path must be canonical, relative and contained",
        )
        sha(row["sha256"], "evidence.sha256")
    unique(record["evidence"], "evidence_id", "evidence")
    for row in record["packages"]:
        exact(row, "snapshot_id skill content_sha256", "package")
        text(row["snapshot_id"], "snapshot_id")
        enum(row["skill"], set(SKILLS), "package.skill")
        sha(row["content_sha256"], "package.content_sha256")
    unique(record["packages"], "snapshot_id", "packages")
    unique(record["packages"], "skill", "packages")
    for row in record["reviewers"]:
        exact(row, "reviewer_id name role authority_evidence_id", "reviewer")
        for field in row:
            text(row[field], "reviewer." + field, known_text=True)
    unique(record["reviewers"], "reviewer_id", "reviewers")
    for row in record["performance_plans"]:
        exact(
            row,
            "plan_id evaluation_id snapshot_id pairing_key comparison_stage review_stage baseline_method input_evidence_ids criteria_evidence_id manifest_evidence_id eligible_items currency cost_basis",
            "performance plan",
        )
        for field in (
            "plan_id",
            "snapshot_id",
            "pairing_key",
            "comparison_stage",
            "baseline_method",
            "criteria_evidence_id",
            "manifest_evidence_id",
        ):
            text(row[field], "plan." + field)
        enum(
            row["evaluation_id"],
            {x for x in EVALUATIONS if x.endswith("planned-latency-cost")},
            "performance evaluation",
        )
        enum(row["review_stage"], {"first-draft", "revised"}, "review_stage")
        ids(row["input_evidence_ids"], "input_evidence_ids", True)
        currency(row["currency"], "plan.currency")
        enum(row["cost_basis"], {"billed", "estimated"}, "cost_basis")
        array(row["eligible_items"], "eligible_items")
        for item in row["eligible_items"]:
            exact(item, "item_id evidence_id", "eligible item")
            text(item["item_id"], "eligible item_id")
            text(item["evidence_id"], "eligible evidence_id")
    for row in record["performance_runs"]:
        exact(
            row,
            "case_run_id plan_id condition status input_evidence_ids criteria_evidence_id output_evidence_id timing_evidence_id started_at first_draft_saved_at review_completed_at stopped_at attempts cost_coverage costs review",
            "performance run",
        )
        for field in ("case_run_id", "plan_id", "criteria_evidence_id"):
            text(row[field], "run." + field)
        enum(row["condition"], {"baseline", "assisted"}, "condition")
        enum(row["status"], RUN_STATES, "run.status")
        ids(row["input_evidence_ids"], "run.input_evidence_ids")
        for field in (
            "output_evidence_id",
            "timing_evidence_id",
            "started_at",
            "first_draft_saved_at",
            "review_completed_at",
            "stopped_at",
        ):
            text(row[field], "run." + field, nullable=True)
        array(row["attempts"], "attempts")
        for attempt in row["attempts"]:
            exact(attempt, "attempt_id request_id status evidence_id", "attempt")
            for field in ("attempt_id", "request_id", "evidence_id"):
                text(attempt[field], "attempt." + field)
            enum(attempt["status"], RUN_STATES, "attempt.status")
        exact(row["cost_coverage"], "complete evidence_id", "cost_coverage")
        boolean(row["cost_coverage"]["complete"], "cost_coverage.complete", True)
        text(row["cost_coverage"]["evidence_id"], "cost_coverage.evidence_id", nullable=True)
        array(row["costs"], "costs")
        for cost in row["costs"]:
            exact(
                cost,
                "cost_id charge_id attempt_ids category basis amount currency evidence_id usage_evidence_id rate_evidence_id",
                "cost",
            )
            for field in ("cost_id", "charge_id", "evidence_id"):
                text(cost[field], "cost." + field)
            ids(cost["attempt_ids"], "cost.attempt_ids", True)
            enum(cost["category"], {"provider", "other-service", "human-labor"}, "cost.category")
            enum(cost["basis"], {"billed", "estimated"}, "cost.basis")
            amount(cost["amount"], "cost.amount")
            currency(cost["currency"], "cost.currency")
            for field in ("usage_evidence_id", "rate_evidence_id"):
                text(cost[field], "cost." + field, nullable=True)
        if row["review"] is not None:
            review = row["review"]
            exact(review, "assessment_id review_stage reviewer_id output_evidence_id items", "review")
            for field in ("assessment_id", "reviewer_id", "output_evidence_id"):
                text(review[field], "review." + field)
            enum(review["review_stage"], {"first-draft", "revised"}, "review.review_stage")
            array(review["items"], "review.items")
            for item in review["items"]:
                exact(item, "item_id reviewed requires_correction evidence_id", "review item")
                text(item["item_id"], "review item_id")
                text(item["evidence_id"], "review evidence_id")
                boolean(item["reviewed"], "reviewed")
                boolean(item["requires_correction"], "requires_correction", True)
    for row in record["accessibility_plans"]:
        exact(
            row,
            "plan_id evaluation_id snapshot_id case_id stage artifact_evidence_id manifest_evidence_id environment required_task_ids",
            "accessibility plan",
        )
        for field in ("plan_id", "snapshot_id", "case_id", "stage", "artifact_evidence_id", "manifest_evidence_id"):
            text(row[field], "accessibility plan." + field)
        enum(
            row["evaluation_id"],
            {x for x in EVALUATIONS if x.endswith("planned-accessibility")},
            "accessibility evaluation",
        )
        exact(
            row["environment"],
            "environment_id os os_version viewer viewer_version assistive_technology assistive_technology_version configuration",
            "environment",
        )
        for field, value in row["environment"].items():
            text(value, "environment." + field, known_text=True)
        ids(row["required_task_ids"], "required_task_ids")
        need(
            len(row["required_task_ids"]) == 4 and set(row["required_task_ids"]) == set(TASKS),
            "all four required accessibility tasks must remain",
        )
    unique(record["performance_plans"] + record["accessibility_plans"], "plan_id", "plans")
    for row in record["accessibility_observations"]:
        exact(
            row,
            "observation_id plan_id task_id environment_id artifact_evidence_id reviewer_id observed_at expected_behavior observed_behavior outcome session_evidence_id",
            "accessibility observation",
        )
        for field in (
            "observation_id",
            "plan_id",
            "environment_id",
            "artifact_evidence_id",
            "reviewer_id",
            "observed_at",
            "expected_behavior",
            "observed_behavior",
            "session_evidence_id",
        ):
            text(row[field], "observation." + field)
        enum(row["task_id"], set(TASKS), "task_id")
        enum(row["outcome"], {"pass", "fail", "not-tested", "not-applicable"}, "accessibility outcome")
    unique(record["accessibility_observations"], "observation_id", "observations")


def current_snapshot(root):
    root = Path(root)
    packages = {}
    for skill in SKILLS:
        relative = "skills/insurance/" + skill
        safe_file(root, relative + "/SKILL.md")
        packages[skill] = package_snapshot(root / relative)
    directory = Path(__file__).resolve().parent
    result = {"packages": packages, "tools": {name: file_hash(safe_file(directory, name)) for name in TOOL_FILES}}
    result["snapshot_sha256"] = stable_hash(result)
    return result


def valid_timestamp(value):
    try:
        need(
            re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})",
                value,
            )
            is not None,
            "timestamp",
        )
        return datetime.fromisoformat(value.replace("Z", "+00:00")).utcoffset() is not None
    except (ValueError, TypeError):
        return False


def evaluate_accessibility(record, valid_evidence, valid_packages, valid_reviewers, context_issues):
    packages = {p["snapshot_id"]: p for p in record["packages"]}
    plans, global_issues = [], []
    ids_in_plans = {p["plan_id"] for p in record["accessibility_plans"]}
    orphan = [o for o in record["accessibility_observations"] if o["plan_id"] not in ids_in_plans]
    if orphan:
        global_issues.append("observations-reference-unknown-accessibility-plan")
    identities = Counter(
        (p["evaluation_id"], p["snapshot_id"], p["case_id"], p["stage"]) for p in record["accessibility_plans"]
    )
    environments = {}
    for plan in record["accessibility_plans"]:
        environments.setdefault(plan["environment"]["environment_id"], set()).add(stable_hash(plan["environment"]))
    for plan in record["accessibility_plans"]:
        issues = list(context_issues)
        package = packages.get(plan["snapshot_id"])
        if plan["snapshot_id"] not in valid_packages:
            issues.append("package-binding-unresolved")
        if package is None or plan["evaluation_id"].split("/")[0] != package["skill"]:
            issues.append("evaluation-package-mismatch")
        for field in ("artifact_evidence_id", "manifest_evidence_id"):
            if plan[field] not in valid_evidence:
                issues.append(field + "-unresolved")
        key = (plan["evaluation_id"], plan["snapshot_id"], plan["case_id"], plan["stage"])
        if identities[key] != 1:
            issues.append("duplicate-accessibility-plan-identity")
        if len(environments[plan["environment"]["environment_id"]]) != 1:
            issues.append("environment-identity-conflict")
        tasks = []
        for task_id in TASKS:
            observations = [
                o
                for o in record["accessibility_observations"]
                if o["plan_id"] == plan["plan_id"] and o["task_id"] == task_id
            ]
            task_issues = list(issues)
            if not observations:
                task_issues.append("observation-not-supplied")
            if len(observations) > 1:
                task_issues.append("multiple-observations-require-reconciliation")
            for observation in observations:
                if observation["environment_id"] != plan["environment"]["environment_id"]:
                    task_issues.append("environment-mismatch")
                if observation["artifact_evidence_id"] != plan["artifact_evidence_id"]:
                    task_issues.append("artifact-mismatch")
                if observation["session_evidence_id"] not in valid_evidence:
                    task_issues.append("session-evidence-unresolved")
                if observation["reviewer_id"] not in valid_reviewers:
                    task_issues.append("reviewer-unresolved")
                if not valid_timestamp(observation["observed_at"]):
                    task_issues.append("observation-timestamp-invalid")
                if observation["outcome"] in {"not-tested", "not-applicable"}:
                    task_issues.append("required-task-not-demonstrated")
            failure = any(o["outcome"] == "fail" for o in observations)
            status = (
                "recorded-failure"
                if failure
                else "missing"
                if not observations
                else "incomplete-or-unresolved"
                if task_issues
                else "supplied-pass-unverified"
            )
            tasks.append(
                {"task_id": task_id, "status": status, "issues": sorted(set(task_issues)), "observations": observations}
            )
        all_issues = sorted(set(issues + [issue for task in tasks for issue in task["issues"]]))
        status = (
            "recorded-failure"
            if any(t["status"] == "recorded-failure" for t in tasks)
            else "incomplete-or-unresolved"
            if all_issues
            else "supplied-observations-unverified"
        )
        plans.append(
            {
                "plan_id": plan["plan_id"],
                "evaluation_id": plan["evaluation_id"],
                "snapshot_id": plan["snapshot_id"],
                "stage": plan["stage"],
                "environment": plan["environment"],
                "tasks": tasks,
                "status": status,
                "issues": all_issues,
            }
        )
    evaluations = []
    for evaluation_id in EVALUATIONS:
        if not evaluation_id.endswith("planned-accessibility"):
            continue
        selected = [p for p in plans if p["evaluation_id"] == evaluation_id]
        issues = sorted(set(global_issues + [issue for p in selected for issue in p["issues"]]))
        status = (
            "not-supplied"
            if not selected
            else "recorded-failure"
            if any(p["status"] == "recorded-failure" for p in selected)
            else "incomplete-or-unresolved"
            if issues
            else "synthetic-only"
            if record["evidence_kind"] == "synthetic"
            else "supplied-observations-unverified"
            if record["evidence_kind"] == "institutional"
            else "incomplete-or-unresolved"
        )
        if selected and record["evidence_kind"] == "unknown":
            issues.append("evidence-kind-unknown")
        evaluations.append(
            {
                "evaluation_id": evaluation_id,
                "status": status,
                "issues": issues,
                "plan_ids": [p["plan_id"] for p in selected],
            }
        )
    return {"plans": plans, "evaluations": evaluations, "issues": global_issues, "orphan_observations": orphan}


def assess_record(record, evidence_root, root):
    """Recompute supported observations while retaining every original assertion."""
    from insurance_empirical_metrics import evaluate_performance

    validate_structure(record)
    snapshot = current_snapshot(root)
    evidence, valid_evidence = [], set()
    for row in record["evidence"]:
        issues, actual = [], None
        try:
            actual = file_hash(safe_file(evidence_root, row["path"]))
            if actual != row["sha256"]:
                issues.append("evidence-changed")
        except (OSError, ValueError):
            issues.append("evidence-unavailable")
        if not issues:
            valid_evidence.add(row["evidence_id"])
        evidence.append(
            {
                **row,
                "actual_sha256": actual,
                "issues": issues,
                "status": "unresolved" if issues else "matching-file-unverified",
            }
        )
    packages, valid_packages = [], set()
    for row in record["packages"]:
        actual = snapshot["packages"][row["skill"]]["content_sha256"]
        issues = [] if row["content_sha256"] == actual else ["package-changed"]
        if not issues:
            valid_packages.add(row["snapshot_id"])
        packages.append(
            {
                **row,
                "current_content_sha256": actual,
                "issues": issues,
                "status": "unresolved" if issues else "matching-package",
            }
        )
    reviewers, valid_reviewers = [], set()
    for row in record["reviewers"]:
        issues = [] if row["authority_evidence_id"] in valid_evidence else ["authority-evidence-unresolved"]
        if not issues:
            valid_reviewers.add(row["reviewer_id"])
        reviewers.append(
            {
                **row,
                "issues": issues,
                "status": "unresolved" if issues else "supplied-unverified",
                "identity_authenticated": False,
            }
        )
    context_issues = []
    if record["run_id"] is None:
        context_issues.append("run-id-not-supplied")
    if any(value is None for value in record["scope"].values()):
        context_issues.append("scope-incomplete")
    if record["protocol_evidence_id"] not in valid_evidence:
        context_issues.append("protocol-evidence-unresolved")
    performance = evaluate_performance(record, valid_evidence, valid_packages, valid_reviewers, context_issues)
    accessibility = evaluate_accessibility(record, valid_evidence, valid_packages, valid_reviewers, context_issues)
    by_evaluation = {r["evaluation_id"]: r for r in performance["evaluations"] + accessibility["evaluations"]}
    result = {
        "schema_version": "insurance-empirical-assessment/1.0",
        "source_record": record,
        "record_sha256": stable_hash(record),
        "context_issues": context_issues,
        "evidence": evidence,
        "packages": packages,
        "reviewers": reviewers,
        "performance": performance,
        "accessibility": accessibility,
        "evaluations": [by_evaluation[name] for name in EVALUATIONS],
        "snapshot": snapshot,
        "empirical_acceptance": "not-established",
        "institution_acceptance": "not-established",
        "source_authentication": "not-performed",
        "reviewer_identity_authenticated": False,
        "deployment_authorized": False,
        "action_taken": False,
        "limitations": LIMITS,
    }
    result["assessment_sha256"] = stable_hash(result)
    need(current_snapshot(root) == snapshot, "source packages or checker tooling changed during assessment")
    # A second read detects ordinary source-file mutation during assessment.
    for row in evidence:
        try:
            after = file_hash(safe_file(evidence_root, row["path"]))
        except (OSError, ValueError):
            after = None
        need(after == row["actual_sha256"], "evidence changed during assessment")
    return result
