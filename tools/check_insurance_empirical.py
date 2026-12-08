#!/usr/bin/env python3
"""Save a new local empirical-observation assessment; never grant acceptance."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import sys

from acceptance_core import file_hash, load_json, safe_file
from insurance_empirical_lib import assess_record, current_snapshot, need

ROOT = Path(__file__).resolve().parents[1]


def literal(value):
    return html.escape(str(value)).replace("|", "\\|").replace("\n", " ")


def render_report(result):
    record = result["source_record"]
    lines = [
        "# Insurance empirical evidence assessment",
        "",
        "Empirical and institutional acceptance: **not established**. Deployment authority: **none**.",
        "",
        f"Run: {literal(record['run_id'])}. Evidence kind: {literal(record['evidence_kind'])}.",
        f"Record SHA-256: `{result['record_sha256']}`. Source/tool snapshot: `{result['snapshot']['snapshot_sha256']}`.",
        "",
        "The checker verifies local structure and bindings and recomputes supported quantities. It does not verify that a session occurred or authenticate any reviewer.",
        "",
        "## Declared evaluations",
        "",
        "| Evaluation | Evidence state | Issues |",
        "| --- | --- | --- |",
    ]
    for row in result["evaluations"]:
        lines.append(
            "| "
            + " | ".join(literal(v) for v in (row["evaluation_id"], row["status"], "; ".join(row["issues"])))
            + " |"
        )
    lines += [
        "",
        "## Package bindings",
        "",
        "| Snapshot / package | Supplied digest | Current digest | State / issues |",
        "| --- | --- | --- | --- |",
    ]
    for row in result["packages"]:
        lines.append(
            "| "
            + " | ".join(
                literal(v)
                for v in (
                    row["snapshot_id"] + " / " + row["skill"],
                    row["content_sha256"],
                    row["current_content_sha256"],
                    row["status"] + "; " + "; ".join(row["issues"]),
                )
            )
            + " |"
        )
    lines += ["", "## Supplied scope", "", "| Field | Value |", "| --- | --- |"]
    for field, value in record["scope"].items():
        lines.append(f"| {field} | {literal(value if value is not None else 'Not supplied')} |")
    lines += [
        "",
        "Context issues: " + literal("; ".join(result["context_issues"]) or "None observed") + ".",
        "",
        "## Performance observations",
        "",
    ]
    if not result["performance"]["plans"]:
        lines += [
            "No performance plans or measures supplied. No durations, rates or free-cost results are inferred.",
            "",
        ]
    if result["performance"]["issues"]:
        lines += (
            ["Unresolved performance bindings:", ""]
            + ["- " + literal(issue) for issue in result["performance"]["issues"]]
            + [""]
        )
    plan_ids = {p["plan_id"] for p in record["performance_plans"]}
    for run in record["performance_runs"]:
        if run["plan_id"] not in plan_ids:
            lines += [
                "Unassigned run: "
                + literal(run["case_run_id"])
                + "; unknown plan: "
                + literal(run["plan_id"])
                + "; supplied status: "
                + literal(run["status"])
                + ".",
                "",
            ]
    for plan in result["performance"]["plans"]:
        lines += [
            "### " + literal(plan["plan_id"]),
            "",
            "Evaluation: " + literal(plan["evaluation_id"]) + ".",
            "Plan issues: " + literal("; ".join(plan["issues"]) or "None observed") + ".",
            "",
        ]
        for assignment in plan["assignments"]:
            lines += [
                "#### " + literal(assignment["condition"]),
                "",
                "| Observed/derived field | Value |",
                "| --- | --- |",
            ]
            for key, value in assignment.items():
                if key != "condition":
                    shown = json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value
                    lines.append(
                        "| " + literal(key) + " | " + literal(shown if shown is not None else "Not determined") + " |"
                    )
            lines += [""]
        lines += [
            "Matched pair: "
            + literal(plan["matched_pair"])
            + ". Comparisons are assisted minus baseline, not causal uplift.",
            "",
            "| Comparison | Value |",
            "| --- | --- |",
        ]
        for key, value in plan["comparison"].items():
            lines.append(
                "| "
                + literal(key)
                + " | "
                + literal(json.dumps(value, ensure_ascii=False) if value is not None else "Not determined")
                + " |"
            )
        lines += [""]
    lines += ["", "## Accessibility assertions", ""]
    if not result["accessibility"]["plans"]:
        lines += ["No accessibility plans or sessions supplied; no passing result inferred.", ""]
    for plan in result["accessibility"]["plans"]:
        lines += [
            "### " + literal(plan["plan_id"]),
            "",
            "Evaluation: " + literal(plan["evaluation_id"]) + ". Stage: " + literal(plan["stage"]) + ".",
            "Environment assertion: " + literal(json.dumps(plan["environment"], ensure_ascii=False)),
            "",
        ]
        for task in plan["tasks"]:
            lines += [
                "#### " + literal(task["task_id"]),
                "",
                "State: "
                + literal(task["status"])
                + ". Issues: "
                + literal("; ".join(task["issues"]) or "None observed")
                + ".",
                "",
            ]
            for observation in task["observations"]:
                lines += [
                    "- Observation "
                    + literal(observation["observation_id"])
                    + "; supplied outcome: "
                    + literal(observation["outcome"])
                    + "; reviewer: "
                    + literal(observation["reviewer_id"])
                    + "; session evidence: "
                    + literal(observation["session_evidence_id"]),
                    "  Expected: " + literal(observation["expected_behavior"]),
                    "  Observed: " + literal(observation["observed_behavior"]),
                ]
            lines += [""]
    if result["accessibility"]["orphan_observations"]:
        lines += [
            "Orphan observations are retained in assessment.json; their unknown plan bindings are unresolved.",
            "",
        ]
        for observation in result["accessibility"]["orphan_observations"]:
            lines += [
                "- Unassigned observation "
                + literal(observation["observation_id"])
                + "; plan: "
                + literal(observation["plan_id"])
                + "; task: "
                + literal(observation["task_id"])
                + "; supplied outcome: "
                + literal(observation["outcome"])
                + "; session evidence: "
                + literal(observation["session_evidence_id"]),
                "  Observed: " + literal(observation["observed_behavior"]),
            ]
        lines += [""]
    lines += [
        "## Evidence references",
        "",
        "| ID | Path | Locator | Supplied digest | State / issues |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in result["evidence"]:
        lines.append(
            "| "
            + " | ".join(
                literal(v)
                for v in (
                    row["evidence_id"],
                    row["path"],
                    row["locator"],
                    row["sha256"],
                    row["status"] + "; " + "; ".join(row["issues"]),
                )
            )
            + " |"
        )
    lines += [
        "",
        "## Reviewer assertions",
        "",
        "| ID / name | Role | Authority evidence | State / issues |",
        "| --- | --- | --- | --- |",
    ]
    for row in result["reviewers"]:
        lines.append(
            "| "
            + " | ".join(
                literal(v)
                for v in (
                    row["reviewer_id"] + " / " + row["name"],
                    row["role"],
                    row["authority_evidence_id"],
                    row["status"] + "; " + "; ".join(row["issues"]),
                )
            )
            + " |"
        )
    lines += (
        ["", "## Limits", ""]
        + ["- " + value for value in result["limitations"]]
        + [
            "",
            "The original input and package/evidence binding issues are retained in assessment.json; evidence file bodies are not copied. A successful command means artifacts were saved and read back, not that any evaluation passed.",
            "",
        ]
    )
    return "\n".join(lines)


def save_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    need(load_json(path) == value, "saved JSON readback mismatch")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        need(
            not args.output_directory.exists() and not args.output_directory.is_symlink(),
            "output directory already exists",
        )
        record_path = safe_file(args.record.parent, args.record.name)
        original_hash = file_hash(record_path)
        result = assess_record(load_json(record_path), record_path.parent, args.root)
        need(file_hash(record_path) == original_hash, "input record changed during assessment")
        markdown = render_report(result)
        need(current_snapshot(args.root) == result["snapshot"], "source or tooling changed before save")
        args.output_directory.mkdir(parents=True, exist_ok=False)
        save_json(args.output_directory / "assessment.json", result)
        save_json(args.output_directory / "snapshot.json", result["snapshot"])
        report_path = args.output_directory / "report.md"
        with report_path.open("x", encoding="utf-8") as stream:
            stream.write(markdown)
        need(report_path.read_text(encoding="utf-8") == markdown, "saved report readback mismatch")
        need(
            file_hash(record_path) == original_hash and current_snapshot(args.root) == result["snapshot"],
            "source, input or tooling changed through save",
        )
        for row in result["evidence"]:
            try:
                current = file_hash(safe_file(record_path.parent, row["path"]))
            except (OSError, ValueError):
                current = None
            need(current == row["actual_sha256"], "evidence changed through save")
        save_json(
            args.output_directory / "completion.json",
            {
                "artifact_processing_complete": True,
                "assessment_sha256": result["assessment_sha256"],
                "record_file_sha256": original_hash,
                "empirical_acceptance": "not-established",
                "institution_acceptance": "not-established",
                "deployment_authorized": False,
            },
        )
        print("Assessment saved and read back; empirical and institutional acceptance not established.")
        for evaluation in result["evaluations"]:
            print(evaluation["evaluation_id"] + ": " + evaluation["status"])
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
