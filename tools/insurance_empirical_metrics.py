"""Exact, evidence-bound reductions of supplied Insurance trial observations.

The caller validates the record's structure. This module checks semantic bindings
and computes only supported per-assignment measures; it does not execute a trial.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction
import re


CONDITIONS = ("baseline", "assisted")
STATUSES = ("completed", "failed", "cancelled", "timed-out", "unfinished")
CATEGORIES = ("provider", "other-service", "human-labor")
EVALUATIONS = (
    "health-utilization-review-packager/planned-latency-cost",
    "health-claim-payment-reviewer/planned-latency-cost",
)
AMOUNT = re.compile(r"^[+-]?\d+(?:\.\d+)?$")
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})$")


def decimal_value(value):
    """Parse bounded decimal text exactly, without Decimal context rounding."""
    if not isinstance(value, str) or not AMOUNT.fullmatch(value):
        raise ValueError("amount requires a nonexponent decimal string")
    digits = value.lstrip("+-").replace(".", "")
    places = len(value.split(".")[1]) if "." in value else 0
    if len(digits) > 80 or places > 18:
        raise ValueError("amount exceeds supported decimal precision")
    return Fraction(value)


def decimal_text(value):
    """Render a terminating Fraction exactly; refuse an accidental repeating value."""
    value = Fraction(value)
    numerator, denominator = value.numerator, value.denominator
    twos = fives = 0
    while denominator % 2 == 0:
        denominator //= 2
        twos += 1
    while denominator % 5 == 0:
        denominator //= 5
        fives += 1
    if denominator != 1:
        raise ValueError("nonterminating value must be represented as a ratio")
    places = max(twos, fives)
    scaled = abs(numerator) * 2 ** (places - twos) * 5 ** (places - fives)
    digits = str(scaled).rjust(places + 1, "0")
    if places:
        digits = (digits[:-places] + "." + digits[-places:]).rstrip("0").rstrip(".")
    return ("-" if numerator < 0 else "") + digits


def microseconds(value):
    if not isinstance(value, str) or not STAMP.fullmatch(value):
        raise ValueError("timestamp requires an explicit timezone and at most six fractional digits")
    moment = datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    delta = moment - datetime(1970, 1, 1, tzinfo=timezone.utc)
    return (delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds


def _known(value):
    return (
        isinstance(value, str)
        and bool(value.strip())
        and value.strip().lower() not in {"unknown", "none", "null", "pending", "n/a", "not supplied"}
    )


def _duplicates(values):
    return {key for key, count in Counter(values).items() if count > 1}


def _refs_supported(values, valid):
    return bool(values) and len(values) == len(set(values)) and all(value in valid for value in values)


def _fraction_record(value):
    return {"numerator": value.numerator, "denominator": value.denominator}


def _collision_inventory(runs):
    attempts = [attempt for run in runs for attempt in run["attempts"]]
    costs = [cost for run in runs for cost in run["costs"]]
    basis_by_attempt_category = defaultdict(set)
    for cost in costs:
        for attempt in cost["attempt_ids"]:
            basis_by_attempt_category[(attempt, cost["category"])].add(cost["basis"])
    return {
        "run_ids": _duplicates(run["case_run_id"] for run in runs),
        "attempt_ids": _duplicates(attempt["attempt_id"] for attempt in attempts),
        "request_ids": _duplicates(attempt["request_id"] for attempt in attempts),
        "cost_ids": _duplicates(cost["cost_id"] for cost in costs),
        "charge_ids": _duplicates(cost["charge_id"] for cost in costs),
        "assessment_ids": _duplicates(run["review"]["assessment_id"] for run in runs if run["review"] is not None),
        "mixed_basis": {key for key, bases in basis_by_attempt_category.items() if len(bases) > 1},
    }


def _plan_issues(plan, record, valid_evidence, valid_packages, context_issues, duplicate_pairs):
    common, review, cost = list(context_issues), [], []
    packages = {package["snapshot_id"]: package for package in record["packages"]}
    package = packages.get(plan["snapshot_id"])
    if plan["snapshot_id"] not in valid_packages:
        common.append("package-binding-unresolved")
    if package is None or plan["evaluation_id"] != package["skill"] + "/planned-latency-cost":
        common.append("evaluation-package-mismatch")
    if plan["evaluation_id"] not in EVALUATIONS:
        common.append("unsupported-performance-evaluation")
    if plan["plan_id"] in duplicate_pairs:
        common.append("duplicate-pairing-identity")
    if not all(_known(plan[key]) for key in ("pairing_key", "comparison_stage", "baseline_method")):
        common.append("comparison-definition-unresolved")
    if not _refs_supported(plan["input_evidence_ids"], valid_evidence):
        common.append("planned-input-evidence-unresolved")
    for field in ("criteria_evidence_id", "manifest_evidence_id"):
        if plan[field] not in valid_evidence:
            common.append(field.replace("_", "-") + "-unresolved")
    items = plan["eligible_items"]
    if not items:
        review.append("eligible-item-inventory-empty")
    if _duplicates(item["item_id"] for item in items):
        review.append("duplicate-eligible-item")
    if any(item["evidence_id"] not in valid_evidence for item in items):
        review.append("eligible-item-evidence-unresolved")
    if plan["review_stage"] not in {"first-draft", "revised"}:
        review.append("review-stage-unresolved")
    if not isinstance(plan["currency"], str) or not re.fullmatch(r"[A-Z]{3}", plan["currency"]):
        cost.append("currency-unresolved")
    if plan["cost_basis"] not in {"billed", "estimated"}:
        cost.append("cost-basis-unresolved")
    return common, review, cost


def _empty_assignment(plan, condition, source_runs):
    return {
        "condition": condition,
        "case_run_id": source_runs[0]["case_run_id"] if len(source_runs) == 1 else None,
        "source_run_ids": [run["case_run_id"] for run in source_runs],
        "status": source_runs[0]["status"]
        if len(source_runs) == 1
        else "missing"
        if not source_runs
        else "conflicting",
        "issues": [],
        "first_draft_seconds": None,
        "reviewed_packet_seconds": None,
        "observed_elapsed_seconds": None,
        "elapsed_kind": None,
        "cost_total": None,
        "cost_by_category": None,
        "currency": plan["currency"],
        "cost_basis": plan["cost_basis"],
        "eligible_item_count": None,
        "reviewed_item_count": None,
        "items_requiring_correction_count": None,
        "correction_rate": None,
    }


def _run_common(run, plan, valid_evidence, collisions, common):
    problems = list(common)
    if run["case_run_id"] in collisions["run_ids"]:
        problems.append("duplicate-case-run-id")
    if (
        len(run["input_evidence_ids"]) != len(set(run["input_evidence_ids"]))
        or set(run["input_evidence_ids"]) != set(plan["input_evidence_ids"])
        or not _refs_supported(run["input_evidence_ids"], valid_evidence)
    ):
        problems.append("observed-input-binding-mismatch")
    if run["criteria_evidence_id"] != plan["criteria_evidence_id"] or run["criteria_evidence_id"] not in valid_evidence:
        problems.append("observed-criteria-binding-mismatch")
    if run["status"] not in STATUSES:
        problems.append("run-status-invalid")
    if run["status"] == "completed" and not run["attempts"]:
        problems.append("completed-run-attempts-missing")
    if run["status"] == "completed" and run["attempts"]:
        if not any(attempt["status"] == "completed" for attempt in run["attempts"]):
            problems.append("completed-run-without-completed-attempt")
        if any(attempt["status"] == "unfinished" for attempt in run["attempts"]):
            problems.append("completed-run-has-unfinished-attempt")
    for attempt in run["attempts"]:
        if attempt["attempt_id"] in collisions["attempt_ids"]:
            problems.append("duplicate-attempt-id")
        if attempt["request_id"] in collisions["request_ids"]:
            problems.append("duplicate-request-identity")
        if attempt["evidence_id"] not in valid_evidence:
            problems.append("attempt-evidence-unresolved")
        if attempt["status"] not in STATUSES:
            problems.append("attempt-status-invalid")
    return problems


def _review(run, plan, valid_evidence, valid_reviewers, collisions, blocked, plan_review, result):
    problems = list(blocked) + list(plan_review)
    eligible = {item["item_id"] for item in plan["eligible_items"]}
    if not problems:
        result["eligible_item_count"] = len(eligible)
    review = run["review"]
    if review is None:
        return problems + ["review-not-supplied"]
    if review["assessment_id"] in collisions["assessment_ids"]:
        problems.append("duplicate-assessment-id")
    if review["review_stage"] != plan["review_stage"]:
        problems.append("review-stage-mismatch")
    if review["reviewer_id"] not in valid_reviewers:
        problems.append("reviewer-binding-unresolved")
    if review["output_evidence_id"] != run["output_evidence_id"] or review["output_evidence_id"] not in valid_evidence:
        problems.append("review-output-binding-mismatch")
    items = review["items"]
    ids = [item["item_id"] for item in items]
    duplicate_ids = _duplicates(ids)
    if duplicate_ids:
        problems.append("duplicate-reviewed-item")
    if set(ids) - eligible:
        problems.append("review-item-outside-plan")
    if set(ids) != eligible:
        problems.append("review-item-coverage-incomplete")
    identity_valid = (
        not blocked
        and not plan_review
        and not any(
            problem in problems
            for problem in (
                "duplicate-assessment-id",
                "review-stage-mismatch",
                "reviewer-binding-unresolved",
                "review-output-binding-mismatch",
                "duplicate-reviewed-item",
                "review-item-outside-plan",
            )
        )
    )
    supported = []
    for item in items:
        if item["item_id"] not in eligible or item["item_id"] in duplicate_ids:
            continue
        if item["reviewed"] is not True or type(item["requires_correction"]) is not bool:
            problems.append("item-review-incomplete")
        elif item["evidence_id"] not in valid_evidence:
            problems.append("item-review-evidence-unresolved")
        else:
            supported.append(item)
    if identity_valid:
        result["reviewed_item_count"] = len(supported)
        result["items_requiring_correction_count"] = sum(item["requires_correction"] for item in supported)
    if not problems and eligible and len(supported) == len(eligible):
        result["correction_rate"] = {
            "numerator": sum(item["requires_correction"] for item in supported),
            "denominator": len(eligible),
        }
    return problems


def _cost(run, plan, valid_evidence, collisions, blocked, plan_cost, result):
    problems = list(blocked) + list(plan_cost)
    coverage = run["cost_coverage"]
    if coverage["complete"] is not True or coverage["evidence_id"] not in valid_evidence:
        problems.append("cost-coverage-unresolved")
    attempts = {attempt["attempt_id"] for attempt in run["attempts"]}
    amounts = {category: Fraction(0) for category in CATEGORIES}
    for cost in run["costs"]:
        if cost["cost_id"] in collisions["cost_ids"]:
            problems.append("duplicate-cost-row-id")
        if cost["charge_id"] in collisions["charge_ids"]:
            problems.append("duplicate-economic-charge")
        if (
            not cost["attempt_ids"]
            or len(cost["attempt_ids"]) != len(set(cost["attempt_ids"]))
            or not set(cost["attempt_ids"]) <= attempts
        ):
            problems.append("cost-attempt-binding-mismatch")
        if any((attempt, cost["category"]) in collisions["mixed_basis"] for attempt in cost["attempt_ids"]):
            problems.append("actual-and-estimated-charge-conflict")
        if cost["basis"] != plan["cost_basis"]:
            problems.append("cost-basis-mismatch")
        if cost["currency"] != plan["currency"]:
            problems.append("cost-currency-mismatch")
        if cost["category"] not in CATEGORIES:
            problems.append("cost-category-invalid")
        if cost["evidence_id"] not in valid_evidence:
            problems.append("cost-evidence-unresolved")
        if cost["basis"] == "estimated" and any(
            cost[field] not in valid_evidence for field in ("usage_evidence_id", "rate_evidence_id")
        ):
            problems.append("estimate-usage-or-rate-unresolved")
        try:
            amount = decimal_value(cost["amount"])
        except (ValueError, TypeError, ZeroDivisionError):
            problems.append("cost-amount-unresolved")
        else:
            if cost["category"] in amounts:
                amounts[cost["category"]] += amount
    if not problems:
        result["cost_by_category"] = {category: decimal_text(amount) for category, amount in amounts.items()}
        result["cost_total"] = decimal_text(sum(amounts.values(), Fraction(0)))
    return problems


def _timing(run, valid_evidence, blocked, review_issues, result):
    problems = list(blocked)
    if run["timing_evidence_id"] not in valid_evidence:
        problems.append("timing-evidence-unresolved")
    times, chronology = {}, []
    fields = ("started_at", "first_draft_saved_at", "review_completed_at", "stopped_at")
    for field in fields:
        value = run[field]
        if value is None:
            times[field] = None
            continue
        try:
            times[field] = microseconds(value)
        except (ValueError, TypeError, OverflowError):
            chronology.append("invalid-timestamp:" + field)
            times[field] = None
    ordered = [(field, times[field]) for field in fields if times[field] is not None]
    if any(left[1] > right[1] for left, right in zip(ordered, ordered[1:])):
        chronology.append("invalid-event-chronology")
    problems.extend(chronology)
    if times["started_at"] is None:
        problems.append("start-time-not-observed")
    if not problems:
        start = times["started_at"]
        draft = times["first_draft_saved_at"]
        reviewed = times["review_completed_at"]
        stopped = times["stopped_at"]
        if draft is not None and run["output_evidence_id"] in valid_evidence:
            result["first_draft_seconds"] = decimal_text(Fraction(draft - start, 1_000_000))
        if reviewed is not None and run["status"] == "completed" and not review_issues:
            result["reviewed_packet_seconds"] = decimal_text(Fraction(reviewed - start, 1_000_000))
        if stopped is not None:
            result["observed_elapsed_seconds"] = decimal_text(Fraction(stopped - start, 1_000_000))
            result["elapsed_kind"] = "completed-window" if run["status"] == "completed" else "noncompleted-observed"
    if run["first_draft_saved_at"] is None:
        problems.append("first-draft-time-not-observed")
    elif run["output_evidence_id"] not in valid_evidence:
        problems.append("draft-output-evidence-unresolved")
    if run["status"] == "completed":
        if run["review_completed_at"] is None:
            problems.append("completed-review-time-not-observed")
        if review_issues:
            problems.append("completed-review-evidence-unresolved")
    elif run["stopped_at"] is None:
        problems.append("noncompleted-cutoff-not-observed")
    return problems


def _pair_comparison(assignments, matched):
    result = {
        "difference_direction": "assisted-minus-baseline",
        "first_draft_seconds_difference": None,
        "reviewed_packet_seconds_difference": None,
        "cost_difference": None,
        "correction_rate_difference": None,
    }
    if not matched:
        return result
    baseline, assisted = assignments
    for field, key in (
        ("first_draft_seconds", "first_draft_seconds_difference"),
        ("reviewed_packet_seconds", "reviewed_packet_seconds_difference"),
        ("cost_total", "cost_difference"),
    ):
        if baseline[field] is not None and assisted[field] is not None:
            result[key] = decimal_text(Fraction(assisted[field]) - Fraction(baseline[field]))
    if baseline["correction_rate"] is not None and assisted["correction_rate"] is not None:
        rates = [
            Fraction(row["correction_rate"]["numerator"], row["correction_rate"]["denominator"]) for row in assignments
        ]
        result["correction_rate_difference"] = _fraction_record(rates[1] - rates[0])
    return result


def evaluate_performance(record, valid_evidence, valid_packages, valid_reviewers, context_issues):
    """Reduce validated-shaped observations, keeping unsupported metrics null."""
    plans, runs = record["performance_plans"], record["performance_runs"]
    packages = {package["snapshot_id"]: package for package in record["packages"]}
    by_pair = defaultdict(list)
    for plan in plans:
        package = packages.get(plan["snapshot_id"], {})
        identity = (
            package.get("skill"),
            package.get("content_sha256"),
            plan["pairing_key"],
            plan["comparison_stage"],
            plan["review_stage"],
        )
        by_pair[(plan["evaluation_id"], *identity)].append(plan["plan_id"])
    duplicate_pairs = {name for names in by_pair.values() if len(names) > 1 for name in names}
    collisions = _collision_inventory(runs)
    by_assignment = defaultdict(list)
    for run in runs:
        by_assignment[(run["plan_id"], run["condition"])].append(run)
    findings = []
    plan_names = {plan["plan_id"] for plan in plans}
    for run in runs:
        if run["plan_id"] not in plan_names:
            findings.append("run-has-no-plan:" + run["case_run_id"])
    results, status_counts = [], Counter()
    for plan in plans:
        common, review_issues, cost_issues = _plan_issues(
            plan, record, valid_evidence, valid_packages, context_issues, duplicate_pairs
        )
        assignments = []
        for condition in CONDITIONS:
            source_runs = by_assignment[(plan["plan_id"], condition)]
            result = _empty_assignment(plan, condition, source_runs)
            status_counts[result["status"]] += 1
            if len(source_runs) != 1:
                result["issues"] = sorted(
                    set(common + ["assignment-not-observed" if not source_runs else "multiple-assignment-observations"])
                )
            else:
                run = source_runs[0]
                blocked = _run_common(run, plan, valid_evidence, collisions, common)
                review = _review(run, plan, valid_evidence, valid_reviewers, collisions, blocked, review_issues, result)
                costs = _cost(run, plan, valid_evidence, collisions, blocked, cost_issues, result)
                timing = _timing(run, valid_evidence, blocked, review, result)
                result["issues"] = sorted(set(blocked + review + costs + timing))
            assignments.append(result)
        matched = all(row["status"] == "completed" and not row["issues"] for row in assignments)
        results.append(
            {
                "plan_id": plan["plan_id"],
                "evaluation_id": plan["evaluation_id"],
                "snapshot_id": plan["snapshot_id"],
                "pairing_key": plan["pairing_key"],
                "comparison_stage": plan["comparison_stage"],
                "review_stage": plan["review_stage"],
                "issues": sorted(set(common + review_issues + cost_issues)),
                "assignments": assignments,
                "matched_pair": matched,
                "comparison": _pair_comparison(assignments, matched),
            }
        )
    evaluations = []
    for evaluation_id in EVALUATIONS:
        selected = [row for row in results if row["evaluation_id"] == evaluation_id]
        issues = sorted(
            set(findings)
            | {issue for row in selected for issue in row["issues"]}
            | {issue for row in selected for assignment in row["assignments"] for issue in assignment["issues"]}
        )
        if not selected:
            status = "not-supplied"
        elif issues or record["evidence_kind"] == "unknown":
            status = "incomplete-or-unresolved"
        elif any(assignment["status"] != "completed" for row in selected for assignment in row["assignments"]):
            status = "recorded-noncompletion"
        else:
            status = "synthetic-only" if record["evidence_kind"] == "synthetic" else "supplied-observations-unverified"
        evaluations.append(
            {
                "evaluation_id": evaluation_id,
                "status": status,
                "issues": issues,
                "plan_ids": [row["plan_id"] for row in selected],
            }
        )
    return {
        "plans": results,
        "assigned_count": len(plans) * 2 if plans else None,
        "observed_count": len(runs) if plans else None,
        "status_counts": dict(sorted(status_counts.items())),
        "issues": sorted(set(findings)),
        "evaluations": evaluations,
    }
