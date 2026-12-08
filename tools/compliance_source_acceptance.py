#!/usr/bin/env python3
"""Prepare and inspect offline CFC source/legal-method evidence; never grant acceptance."""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

from acceptance_core import (
    assess_records, file_hash, iso_day, known, load_json, package_snapshot, safe_file, stable_hash,
)

ROOT = Path(__file__).resolve().parents[1]
BASE = "docs/compliance-financial-crime/acceptance/source-method"
SNAPSHOT = "compliance-source-method-snapshot/1.0"
RECORDS = "compliance-source-method-records/1.0"
ASSESSMENT = "compliance-source-method-assessment/1.0"
SCOPE_FIELDS = ("institution", "legal_entity", "sector", "activity", "jurisdiction", "purpose", "audience", "mandate_id")
GATES = ("sources", "human-acceptance")
CONTROLS = (
    "tools/compliance_source_acceptance.py", "tools/test_compliance_source_acceptance.py",
    "tools/acceptance_core.py", "tools/build_catalog_from_xlsx.py",
    "catalog/compliance-financial-crime-capabilities.json",
    "catalog/compliance-financial-crime-migrations.json",
    "catalog/compliance-financial-crime-phase2-capabilities.json",
    "catalog/compliance-financial-crime-phase3-capabilities.json",
    "catalog/compliance-financial-crime-phase4-capabilities.json",
    "catalog/compliance-resource-lock.json", "catalog/approved-overrides.json",
    "catalog/provisional-additions.json", "catalog/skills-catalog.json", "catalog/skills-catalog.csv",
    "shared/investment-data/native_integrity.py", "docs/SOURCES.md",
    BASE + "/requirements.json", BASE + "/scope-template.json", BASE + "/records-template.json", BASE + "/README.md",
)
LIMITATIONS = [
    "Local hashes and supplied records do not authenticate sources, licenses, labels, reviewers, mandates, qualifications or signoffs.",
    "Public first-party references and source-workbook parity are technical evidence only; they cannot establish institutional legal-method adoption.",
    "Synthetic, technical and replay evidence cannot establish institutional acceptance. Even structurally complete institutional assertions remain supplied-unverified.",
    "All negative and competing reviews are retained. No record authorizes deployment or any operational, filing, disclosure or financial action.",
    "The checker detects ordinary file drift before and after assessment, not hostile concurrent filesystem replacement or cloud currentness.",
]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def scope_contract(scope):
    need(isinstance(scope, dict) and set(scope) == set(SCOPE_FIELDS), "scope requires exactly " + ", ".join(SCOPE_FIELDS))
    need(all(v is None or known(v) for v in scope.values()), "scope values must be known text or explicit null")


def portfolio(root):
    """Select the 45 installed master capabilities and the retained communications owner."""
    caps = load_json(safe_file(root, "catalog/compliance-financial-crime-capabilities.json"))["capabilities"]
    migrations = load_json(safe_file(root, "catalog/compliance-financial-crime-migrations.json"))
    need(isinstance(caps, list) and all(isinstance(c, dict) for c in caps), "capability list is invalid")
    need(len(caps) == 45 and len({c.get("name") for c in caps}) == 45, "A1 requires exactly 45 unique master capabilities")
    categories = Counter(c.get("category") for c in caps)
    need(categories == {"Compliance & Financial Crime": 43, "Data, AI & Model Governance": 1, "Capital Markets": 1}, "master capability category coverage changed")
    adjacent = {c["name"] for c in caps if c["category"] != "Compliance & Financial Crime"}
    need(adjacent == {"privacy-impact-assessment-assistant", "market-surveillance-alert-investigator"}, "adjacent capability coverage changed")
    need(any(m.get("name") == "communications-compliance-reviewer" and m.get("new_primary") == "financial-promotion-reviewer" for m in migrations.get("phase2_scope_migrations", [])), "retained communications ownership split is missing")
    selected = [{"name": c["name"], "path": c["path"], "scope_reason": "master-capability"} for c in caps]
    selected.append({"name": "communications-compliance-reviewer", "path": "skills/capital-markets/communications-compliance-reviewer", "scope_reason": "retained-communications-owner"})
    need(len({p["name"] for p in selected}) == 46, "A1 requires 46 distinct affected packages")
    for p in selected:
        need(isinstance(p["name"], str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", p["name"]), "invalid package name")
        need(isinstance(p["path"], str) and p["path"].startswith("skills/") and p["path"].endswith("/" + p["name"]), "invalid package path")
        safe_file(root, p["path"] + "/SKILL.md")
    return sorted(selected, key=lambda p: p["name"])


def control_paths(root):
    shared = Path(root) / "shared/compliance-financial-crime"
    need(shared.is_dir() and not shared.is_symlink(), "shared CFC controls must be a real directory")
    paths = set(CONTROLS)
    for p in shared.rglob("*"):
        need(not p.is_symlink(), "shared CFC controls contain a symbolic link")
        if p.is_dir() or "__pycache__" in p.parts or p.suffix == ".pyc" or p.name == ".DS_Store":
            continue
        paths.add(p.relative_to(root).as_posix())
    return sorted(paths)


def package_version(skill_file):
    text = skill_file.read_text(encoding="utf-8")
    front = text.split("---", 2)
    need(len(front) == 3 and not front[0].strip(), "package has no YAML frontmatter")
    values = re.findall(r'^\s+aws-fsi-version:\s*[\"\']?([^\"\'\n]+?)[\"\']?\s*$', front[1], re.MULTILINE)
    need(len(values) == 1 and known(values[0].strip()), "package version must be explicit and unique")
    return values[0].strip()


def build_snapshot(root, as_of):
    root = Path(root).resolve()
    iso_day(as_of)
    packages = []
    for selected in portfolio(root):
        package = root / selected["path"]
        packages.append({**selected, "version": package_version(safe_file(root, selected["path"] + "/SKILL.md")), **package_snapshot(package)})
    controls = {p: file_hash(safe_file(root, p)) for p in control_paths(root)}
    snapshot = {"schema_version": SNAPSHOT, "prepared_as_of": as_of, "packages": packages, "controls": controls}
    snapshot["snapshot_sha256"] = stable_hash(snapshot)
    return snapshot


def validate_snapshot(root, snapshot, as_of):
    need(isinstance(snapshot, dict) and set(snapshot) == {"schema_version", "prepared_as_of", "packages", "controls", "snapshot_sha256"}, "snapshot fields differ from contract")
    need(snapshot["schema_version"] == SNAPSHOT, "snapshot schema differs")
    need(iso_day(snapshot["prepared_as_of"]) <= iso_day(as_of), "snapshot is dated after assessment")
    body = {k: v for k, v in snapshot.items() if k != "snapshot_sha256"}
    need(snapshot["snapshot_sha256"] == stable_hash(body), "snapshot digest differs")
    need(snapshot == build_snapshot(root, snapshot["prepared_as_of"]), "current package, version, coverage or control resources differ from snapshot")


def assess(root, snapshot, scope, packet, evidence_root, as_of):
    """Assess supplied two-gate evidence without authenticating or approving it."""
    scope_contract(scope)
    validate_snapshot(root, snapshot, as_of)
    evidence_root = Path(evidence_root)
    need(evidence_root.is_dir() and not evidence_root.is_symlink(), "evidence root must be a real directory")
    if isinstance(packet, dict) and isinstance(packet.get("records"), list):
        need(all(isinstance(r, dict) and r.get("gate") in GATES for r in packet["records"]), "A1 supports only sources and human-acceptance records")
    result = assess_records(snapshot, packet, evidence_root, scope, as_of, scope_fields=SCOPE_FIELDS, record_schema=RECORDS)
    result["gates"] = [r for r in result["gates"] if r["gate"] in GATES]
    validate_snapshot(root, snapshot, as_of)
    result.update({
        "schema_version": ASSESSMENT, "step": "A1", "status": "PARTIAL",
        "preparation_status": "evidence-prepared", "institutional_status": "pending-institutional-acceptance",
        "snapshot_sha256": snapshot["snapshot_sha256"], "scope_sha256": stable_hash(scope),
        "acceptance_steps_remaining": 4, "reviewer_identity_authenticated": False,
        "source_authenticated": False, "license_authenticated": False, "label_provenance_authenticated": False,
        "legal_method_adoption_established": False, "professional_acceptance_established": False,
        "scope_complete": all(known(v) for v in scope.values()),
        "missing_scope_fields": [key for key in SCOPE_FIELDS if not known(scope[key])],
        "counts": {"packages": len(snapshot["packages"]), "required_gate_cells": len(snapshot["packages"]) * len(GATES), "supplied_records": len(result["records"]), "gate_statuses": dict(Counter(r["status"] for r in result["gates"]))},
        "limitations": LIMITATIONS,
    })
    result["assessment_sha256"] = stable_hash(result)
    return result


def display_cell(value):
    """Keep supplied text inside one inert Markdown table cell."""
    text = "Not supplied" if value is None else " ".join(str(value).split())
    escaped = re.sub(r"([\\`*_{}\[\]()#+.!|~-])", r"\\\1", text)
    return html.escape(escaped, quote=True)


def markdown(result):
    counts = result["counts"]
    rows = ["# A1 source and legal-method evidence", "", "Status: PARTIAL. Evidence preparation is complete; institutional acceptance is not established.", "", f"Affected packages: {counts['packages']}. Required source/reviewer cells: {counts['required_gate_cells']}. Supplied review records: {counts['supplied_records']}.", "", "Acceptance steps remaining: 4.", "", "| Scope field | Supplied value |", "|---|---|"]
    rows.extend(f"| {key} | {display_cell(value)} |" for key, value in result["scope"].items())
    rows.extend(["", "| Review gate status | Cells |", "|---|---|"])
    rows.extend(f"| {key} | {value} |" for key, value in sorted(counts["gate_statuses"].items()))
    rows.extend(["", "Institutional source licensing, label provenance, legal applicability/method adoption and qualified reviewer mandate/signoff require independent review. Supplied positive flags, public sources, workbook parity and passing software checks do not close A1.", "", f"Snapshot SHA-256: `{result['snapshot_sha256']}`. Assessment SHA-256: `{result['assessment_sha256']}`.", "", *["- " + value for value in LIMITATIONS], ""])
    return "\n".join(rows)


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    need(load_json(path) == value, "saved JSON readback differs")


def new_output(root, output):
    output = Path(output)
    need(not output.exists() and not output.is_symlink(), "output directory already exists")
    resolved = output.resolve()
    need(not any(resolved.is_relative_to(Path(root).resolve() / p) for p in ("skills", "shared", "catalog", "tools")), "output cannot modify package or control directories")
    output.mkdir(parents=True, exist_ok=False)
    return output


def save_assessment(output, result):
    write_json(output / "assessment.json", result)
    text = markdown(result)
    with (output / "assessment.md").open("x", encoding="utf-8") as stream:
        stream.write(text)
    need((output / "assessment.md").read_text(encoding="utf-8") == text, "saved Markdown readback differs")


def prepare(root, output, as_of):
    snapshot = build_snapshot(root, as_of)
    scope = {key: None for key in SCOPE_FIELDS}
    packet = {"schema_version": RECORDS, "records": []}
    # Existing root is a read-only empty-packet evidence root; no evidence is inferred.
    result = assess(root, snapshot, scope, packet, root, as_of)
    output = new_output(root, output)
    write_json(output / "snapshot.json", snapshot)
    write_json(output / "scope-template.json", scope)
    write_json(output / "records-template.json", packet)
    save_assessment(output, result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for mode in ("prepare", "assess"):
        command = sub.add_parser(mode)
        command.add_argument("--root", type=Path, default=ROOT)
        command.add_argument("--output", type=Path, required=True)
        command.add_argument("--as-of", required=True)
        if mode == "assess":
            command.add_argument("--snapshot", type=Path, required=True)
            command.add_argument("--scope", type=Path, required=True)
            command.add_argument("--records", type=Path, required=True)
            command.add_argument("--evidence-root", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.mode == "prepare":
            result = prepare(args.root, args.output, args.as_of)
        else:
            result = assess(args.root, load_json(args.snapshot), load_json(args.scope), load_json(args.records), args.evidence_root, args.as_of)
            save_assessment(new_output(args.root, args.output), result)
    except (ValueError, KeyError, TypeError, OSError) as error:
        print("ERROR: " + str(error), file=sys.stderr)
        return 1
    print(json.dumps({key: result[key] for key in ("step", "status", "preparation_status", "institutional_status", "acceptance_steps_remaining", "counts")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
