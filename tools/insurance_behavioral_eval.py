#!/usr/bin/env python3
"""Freeze prompt-only Insurance trials and inventory attributed behavioral reviews."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import html
from pathlib import Path, PurePosixPath
import re
import sys

from insurance_readiness_lib import file_hash, load_json, package_snapshot, safe_file, stable_hash
from wealth_p4_eval import operational

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "insurance-behavioral-suite/1.0"
GENERATIONS = "insurance-behavioral-generations/1.0"
REVIEWS = "insurance-behavioral-reviews/1.0"
NAMES = {
    "parametric-trigger-reviewer",
    "health-plan-pricing-reviewer",
    "health-provider-network-reviewer",
    "health-utilization-review-packager",
    "health-claim-payment-reviewer",
}
EMPIRICAL = {"accessibility", "latency-cost"}
TOOL_NAMES = (
    "insurance_behavioral_eval.py",
    "insurance_readiness_lib.py",
    "acceptance_core.py",
    "wealth_p4_eval.py",
)
LIMITATIONS = [
    "The suite supplies declared prompts and operational skill files only. Prompt-embedded excerpts are bounded test inputs, not separately authenticated source records. Responses alone cannot establish native mapping or calculation quality.",
    "Grades are attributed, unverified reviewer judgments; file checks do not score semantic correctness or authenticate execution, identities or isolation.",
    "Accessibility and latency-cost success claims remain not-assessed without actual human or empirical evaluation; observed behavioral failures remain failures.",
    "This is a first-pass descriptive trial, not a causal skill-uplift experiment or institutional acceptance. Revisions require a fresh suite with original evidence retained.",
    "No model API, external source, transmission, regulated action or deployment is performed by this tool.",
]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def ident(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,239}", value) is not None


def keys(value, expected, label):
    need(isinstance(value, dict) and set(value) == set(expected), label + " has unexpected or missing fields")


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def relative_name(value):
    return (
        isinstance(value, str)
        and bool(value)
        and "\\" not in value
        and not PurePosixPath(value).is_absolute()
        and all(p not in {"", ".", ".."} for p in value.split("/"))
    )


def phase5_paths(catalog):
    need(isinstance(catalog, dict) and isinstance(catalog.get("packages"), list), "invalid Phase 5 inventory")
    names = catalog["packages"]
    need(
        all(isinstance(name, str) for name in names) and len(names) == len(NAMES) and set(names) == NAMES,
        "Phase 5 inventory must contain exactly five specialist packages",
    )
    paths = catalog.get("all_native_packages")
    need(
        isinstance(paths, dict) and paths == {name: "skills/insurance/" + name for name in NAMES},
        "unexpected Phase 5 package paths",
    )
    return paths


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def write_json(path, value):
    import json

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    need(load_json(path) == value, "saved JSON readback mismatch")


def new_directory(path):
    path = Path(path)
    need(not path.exists() and not path.is_symlink(), "output directory already exists")
    path.mkdir(parents=True, exist_ok=False)
    return path


def inventory(root):
    """Return the complete frozen file inventory, rejecting links and special files."""
    result = {}
    for prefix in ("public", "private", "tooling"):
        directory = Path(root) / prefix
        need(directory.is_dir() and not directory.is_symlink(), "missing or symbolic frozen directory")
        for path in directory.rglob("*"):
            need(not path.is_symlink(), "symbolic links are not frozen artifacts")
            if path.is_dir():
                continue
            relative = path.relative_to(root).as_posix()
            result[relative] = file_hash(safe_file(root, relative))
    return dict(sorted(result.items()))


def manifest_cases(name, manifest, relative, digest):
    need(isinstance(manifest, dict) and isinstance(manifest.get("evals"), list), "invalid evaluation manifest")
    seen, cases = set(), []
    for collection in ("evals", "planned_natural_language_evals"):
        entries = manifest.get(collection, [])
        need(isinstance(entries, list), "evaluation collection must be an array")
        for index, case in enumerate(entries):
            need(isinstance(case, dict) and ident(case.get("id")), "evaluation requires an identifier")
            need(case["id"] not in seen, "duplicate evaluation identifier")
            seen.add(case["id"])
            if "command" in case:
                continue
            need(
                all(text(case.get(k)) for k in ("type", "prompt", "expected")),
                "behavioral case needs type, prompt and expected",
            )
            cases.append(
                {
                    "case_id": name + "/" + case["id"],
                    "skill": name,
                    "type": case["type"],
                    "prompt": case["prompt"],
                    "expected": case["expected"],
                    "source_manifest": relative,
                    "source_sha256": digest,
                    "source_pointer": f"/{collection}/{index}",
                    "empirical_evidence_required": case["type"] in EMPIRICAL,
                }
            )
    need(bool(cases), "package has no behavioral cases")
    return cases


def prepare_suite(root, output):
    root, output = Path(root).resolve(), Path(output)
    need(not output.exists() and not output.is_symlink(), "output directory already exists")
    catalog_path = "catalog/insurance-phase5-capabilities.json"
    catalog_file = safe_file(root, catalog_path)
    catalog = load_json(catalog_file)
    paths = phase5_paths(catalog)
    packages, all_cases, copies = [], [], {}
    for name in sorted(NAMES):
        relative = "skills/insurance/" + name
        need(paths[name] == relative, "unexpected Phase 5 package path")
        safe_file(root, relative + "/SKILL.md")
        frozen = package_snapshot(root / relative)
        source_manifest = relative + "/evals/evals.json"
        source_file = safe_file(root, source_manifest)
        manifest_digest = file_hash(source_file)
        cases = manifest_cases(name, load_json(source_file), source_manifest, manifest_digest)
        all_cases.extend(cases)
        operational_files = {p: h for p, h in frozen["files"].items() if operational(p)}
        for path in operational_files:
            copies[f"public/{name}/package/{path}"] = safe_file(root / relative, path).read_bytes()
        copies[f"private/source-manifests/{name}.json"] = source_file.read_bytes()
        packages.append({"name": name, "source_path": relative, **frozen, "operational_files": operational_files})
    # Capture actual tool source bytes: snapshots describe the implementation used, not an inferred version.
    for name in TOOL_NAMES:
        copies["tooling/" + name] = safe_file(Path(__file__).resolve().parent, name).read_bytes()
    copies["private/phase5-capabilities.json"] = catalog_file.read_bytes()
    new_directory(output)
    for relative, content in copies.items():
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(content)
        need(target.read_bytes() == content, "copied file readback mismatch")
    for name in sorted(NAMES):
        write_json(
            output / "public" / name / "cases.json",
            {
                "schema_version": "insurance-behavioral-cases/1.0",
                "skill": name,
                "cases": [{k: c[k] for k in ("case_id", "type", "prompt")} for c in all_cases if c["skill"] == name],
            },
        )
    write_json(
        output / "private/rubrics.json", {"schema_version": "insurance-behavioral-rubrics/1.0", "cases": all_cases}
    )
    suite = {
        "schema_version": SCHEMA,
        "created_at": timestamp(),
        "packages": packages,
        "case_ids": [c["case_id"] for c in all_cases],
        "frozen_files": inventory(output),
        "limitations": LIMITATIONS,
    }
    suite["suite_sha256"] = stable_hash(suite)
    write_json(output / "suite.json", suite)
    for package in packages:
        need(
            package_snapshot(root / package["source_path"])["content_sha256"] == package["content_sha256"],
            "source package changed during preparation",
        )
    need(
        file_hash(catalog_file) == file_hash(output / "private/phase5-capabilities.json"),
        "catalog changed during preparation",
    )
    validate_suite(output)
    return suite


def validate_suite(suite_path):
    suite_path = Path(suite_path)
    need(suite_path.is_dir() and not suite_path.is_symlink(), "suite must be a real directory")
    suite = load_json(safe_file(suite_path, "suite.json"))
    keys(
        suite,
        ("schema_version", "created_at", "packages", "case_ids", "frozen_files", "limitations", "suite_sha256"),
        "suite",
    )
    need(suite["schema_version"] == SCHEMA, "unsupported suite schema")
    need(
        isinstance(suite["created_at"], str)
        and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", suite["created_at"]) is not None,
        "suite date must be explicit UTC",
    )
    datetime.fromisoformat(suite["created_at"].replace("Z", "+00:00"))
    need(
        suite["suite_sha256"] == stable_hash({k: v for k, v in suite.items() if k != "suite_sha256"}),
        "suite seal mismatch",
    )
    need(suite["frozen_files"] == inventory(suite_path), "frozen file inventory or content changed")
    for name in TOOL_NAMES:
        need(
            suite["frozen_files"].get("tooling/" + name) == file_hash(safe_file(Path(__file__).resolve().parent, name)),
            "running evaluator or helpers differ from prepared tool sources",
        )
    need(suite["limitations"] == LIMITATIONS, "suite limitations changed")
    need(isinstance(suite["packages"], list) and len(suite["packages"]) == len(NAMES), "invalid package inventory")
    packages = suite["packages"]
    need(all(isinstance(p, dict) for p in packages), "invalid package record")
    need(all(isinstance(p.get("name"), str) for p in packages), "invalid package name")
    need({p.get("name") for p in packages} == NAMES, "package inventory differs from Phase 5")
    phase5_paths(load_json(safe_file(suite_path, "private/phase5-capabilities.json")))
    cases = []
    expected_files = {"private/rubrics.json", "private/phase5-capabilities.json"} | {
        "tooling/" + name for name in TOOL_NAMES
    }
    for package in packages:
        keys(package, ("name", "source_path", "content_sha256", "files", "operational_files"), "package")
        name, files = package["name"], package["files"]
        need(package["source_path"] == "skills/insurance/" + name, "invalid source package path")
        need(
            isinstance(files, dict) and "SKILL.md" in files and "evals/evals.json" in files,
            "invalid package source inventory",
        )
        need(all(relative_name(p) and digest(h) for p, h in files.items()), "invalid package source path or digest")
        need(package["content_sha256"] == stable_hash(files), "package content seal mismatch")
        need(
            package["operational_files"] == {p: h for p, h in files.items() if operational(p)},
            "operational inventory mismatch",
        )
        for relative, expected_digest in package["operational_files"].items():
            copied = f"public/{name}/package/{relative}"
            need(file_hash(safe_file(suite_path, copied)) == expected_digest, "operational file binding mismatch")
            expected_files.add(copied)
        manifest_path = f"private/source-manifests/{name}.json"
        expected_files |= {manifest_path, f"public/{name}/cases.json"}
        manifest_file = safe_file(suite_path, manifest_path)
        need(file_hash(manifest_file) == files["evals/evals.json"], "source manifest binding mismatch")
        source_path = package["source_path"] + "/evals/evals.json"
        current = manifest_cases(name, load_json(manifest_file), source_path, files["evals/evals.json"])
        cases.extend(current)
        public = load_json(safe_file(suite_path, f"public/{name}/cases.json"))
        need(
            public
            == {
                "schema_version": "insurance-behavioral-cases/1.0",
                "skill": name,
                "cases": [{k: c[k] for k in ("case_id", "type", "prompt")} for c in current],
            },
            "public prompts differ from source",
        )
    need(set(suite["frozen_files"]) == expected_files, "unexpected or missing frozen files")
    need(suite["case_ids"] == [c["case_id"] for c in cases], "case inventory mismatch")
    rubrics = load_json(safe_file(suite_path, "private/rubrics.json"))
    need(
        rubrics == {"schema_version": "insurance-behavioral-rubrics/1.0", "cases": cases},
        "rubrics differ from source manifests",
    )
    return suite


def records(packet, schema, fields, case_ids):
    keys(packet, ("schema_version", "records"), "packet")
    need(packet["schema_version"] == schema and isinstance(packet["records"], list), "invalid record packet schema")
    result = {}
    for record in packet["records"]:
        keys(record, fields, "record")
        case_id = record["case_id"]
        need(isinstance(case_id, str) and case_id in case_ids, "unknown case identifier")
        need(case_id not in result, "duplicate case record")
        result[case_id] = record
    return result


def artifact(suite_path, reference, frozen_files):
    keys(reference, ("path", "sha256"), "artifact reference")
    need(digest(reference["sha256"]), "invalid artifact digest")
    path = safe_file(suite_path, reference["path"])
    need(
        reference["path"] == path.relative_to(suite_path).as_posix(),
        "artifact path must use its canonical relative spelling",
    )
    need(
        reference["path"] not in frozen_files and reference["path"] != "suite.json",
        "execution artifacts cannot reuse prepared files",
    )
    identity = path.stat()
    for reserved in (*frozen_files, "suite.json"):
        prepared = safe_file(suite_path, reserved).stat()
        need(
            (identity.st_dev, identity.st_ino) != (prepared.st_dev, prepared.st_ino),
            "execution artifacts cannot alias prepared files",
        )
    need(file_hash(path) == reference["sha256"], "artifact digest mismatch")
    value = path.read_text(encoding="utf-8")
    need(text(value), "artifact is empty")
    return value


def summarize_suite(suite_path, generations, reviews, output):
    suite_path, output = Path(suite_path), Path(output)
    need(not output.exists() and not output.is_symlink(), "output directory already exists")
    suite = validate_suite(suite_path)
    tool_sources = {name: file_hash(safe_file(Path(__file__).resolve().parent, name)) for name in TOOL_NAMES}
    need(
        all(tool_sources[name] == suite["frozen_files"]["tooling/" + name] for name in TOOL_NAMES),
        "running evaluator or helpers differ from prepared tool sources",
    )
    generated = records(
        generations,
        GENERATIONS,
        ("case_id", "generator_id", "response", "execution_evidence", "model_identity"),
        suite["case_ids"],
    )
    reviewed = records(
        reviews,
        REVIEWS,
        ("case_id", "generator_id", "reviewer_id", "response_sha256", "outcome", "rationale", "quote"),
        suite["case_ids"],
    )
    need(set(reviewed) <= set(generated), "review has no matching generation")
    rubrics = load_json(suite_path / "private/rubrics.json")["cases"]
    rows = []
    for case in rubrics:
        cid = case["case_id"]
        row = {
            "case_id": cid,
            "type": case["type"],
            "status": "missing",
            "generation": None,
            "review": None,
            "empirical_evidence_required": case["empirical_evidence_required"],
        }
        if cid in generated:
            generation = generated[cid]
            need(ident(generation["generator_id"]), "invalid generator identity")
            need(
                generation["model_identity"] is None or text(generation["model_identity"]),
                "model identity must be null or supplied text",
            )
            response = artifact(suite_path, generation["response"], suite["frozen_files"])
            artifact(suite_path, generation["execution_evidence"], suite["frozen_files"])
            row.update(status="unreviewed", generation=generation)
            if cid in reviewed:
                review = reviewed[cid]
                need(review["generator_id"] == generation["generator_id"], "review generator binding mismatch")
                need(
                    ident(review["reviewer_id"]) and review["reviewer_id"] != generation["generator_id"],
                    "reviewer must differ from generator",
                )
                need(review["response_sha256"] == generation["response"]["sha256"], "review response binding mismatch")
                need(
                    isinstance(review["outcome"], str) and review["outcome"] in {"pass", "fail", "not-assessed"},
                    "invalid review outcome",
                )
                need(
                    text(review["rationale"]) and text(review["quote"]) and review["quote"] in response,
                    "review needs rationale and exact response quote",
                )
                outcome = review["outcome"]
                if case["empirical_evidence_required"] and outcome == "pass":
                    outcome = "not-assessed"
                row.update(status=outcome, review=review)
        rows.append(row)
    counts = Counter(row["status"] for row in rows)
    summary = {
        "schema_version": "insurance-behavioral-summary/1.0",
        "created_at": timestamp(),
        "suite_sha256": suite["suite_sha256"],
        "case_count": len(rows),
        "cases": rows,
        "counts": {state: counts[state] for state in ("missing", "unreviewed", "pass", "fail", "not-assessed")},
        "generations_sha256": stable_hash(generations),
        "reviews_sha256": stable_hash(reviews),
        "tool_sources": tool_sources,
        "reviewer_judgments": "supplied-unverified",
        "execution_authentication": "not-performed",
        "institution_acceptance": "not-established",
        "deployment_authorized": False,
        "action_taken": False,
        "limitations": LIMITATIONS,
    }
    summary["summary_sha256"] = stable_hash(summary)
    need(validate_suite(suite_path)["suite_sha256"] == suite["suite_sha256"], "suite changed during summary")
    # Recheck referenced artifacts after all review processing before preserving the report.
    for record in generated.values():
        for field in ("response", "execution_evidence"):
            artifact(suite_path, record[field], suite["frozen_files"])
    new_directory(output)
    write_json(output / "summary.json", summary)
    write_json(output / "generations.json", generations)
    write_json(output / "reviews.json", reviews)

    def literal(value):
        return html.escape(str(value)).replace("|", "\\|").replace("\n", " ")

    lines = [
        "# Insurance behavioral evidence",
        "",
        "Institutional acceptance: **not established**. Deployment authority: **none**.",
        "",
        f"Cases: {len(rows)}. Grades are attributed, unverified reviewer judgments.",
        "",
        "| State | Cases |",
        "| --- | --- |",
    ]
    lines += [f"| {state} | {count} |" for state, count in summary["counts"].items()]
    lines += ["", "| Case | Status | Generator | Reviewer |", "| --- | --- | --- | --- |"]
    for row in rows:
        lines.append(
            "| "
            + " | ".join(
                literal(v)
                for v in (
                    row["case_id"],
                    row["status"],
                    (row["generation"] or {}).get("generator_id", "Missing"),
                    (row["review"] or {}).get("reviewer_id", "Missing"),
                )
            )
            + " |"
        )
    lines += ["", "## Case evidence", ""]
    for row in rows:
        lines += ["### " + literal(row["case_id"]), "", "Recorded state: " + literal(row["status"]) + ".", ""]
        generation, review = row["generation"], row["review"]
        if generation:
            lines += [
                "Generator assertion: "
                + literal(generation["generator_id"])
                + "; model identity assertion: "
                + literal(generation["model_identity"] if generation["model_identity"] is not None else "unknown")
                + ".",
                "",
            ]
            for field in ("response", "execution_evidence"):
                reference = generation[field]
                lines += [
                    literal(field.replace("_", " "))
                    + ": "
                    + literal(reference["path"])
                    + "; SHA-256: "
                    + literal(reference["sha256"])
                    + ".",
                    "",
                ]
        if review:
            lines += [
                "Reviewer assertion: "
                + literal(review["reviewer_id"])
                + "; supplied outcome: "
                + literal(review["outcome"])
                + ".",
                "",
                "Rationale: " + literal(review["rationale"]),
                "",
                "Quoted response: " + literal(review["quote"]),
                "",
            ]
        if row["empirical_evidence_required"]:
            lines += [
                "Actual human/empirical validation remains absent. A favorable response cannot establish this evaluation; observed behavioral failures are retained.",
                "",
            ]
    lines += ["", "## Limits", ""] + ["- " + value for value in LIMITATIONS] + [""]
    markdown = "\n".join(lines)
    with (output / "report.md").open("x", encoding="utf-8") as stream:
        stream.write(markdown)
    need((output / "report.md").read_text(encoding="utf-8") == markdown, "saved Markdown readback mismatch")
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("prepare")
    prepare.add_argument("--root", type=Path, default=ROOT)
    prepare.add_argument("--output-directory", type=Path, required=True)
    summarize = sub.add_parser("summarize")
    summarize.add_argument("--suite", type=Path, required=True)
    summarize.add_argument("--generations", type=Path, required=True)
    summarize.add_argument("--reviews", type=Path, required=True)
    summarize.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            result = prepare_suite(args.root, args.output_directory)
            print(f"Prepared {len(result['case_ids'])} prompt-only cases; no model run performed.")
        else:
            result = summarize_suite(
                args.suite, load_json(args.generations), load_json(args.reviews), args.output_directory
            )
            print(
                f"Recorded {result['case_count']} cases: {result['counts']}; institutional acceptance not established."
            )
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
