"""Read back A3 artifacts and compare the retained source and evidence inventory."""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def saved_paths(root, folder):
    return {
        path.relative_to(root).as_posix()
        for path in folder.rglob("*")
        if (path.is_file() or path.is_symlink())
        and "__pycache__" not in path.parts
        and path.suffix != ".pyc"
        and path.name != ".DS_Store"
    }


def catalog_rows(file, relative, load_json):
    if relative.endswith(".csv"):
        with file.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            rows = list(reader)
        index = {row["name"]: row for row in rows}
        if len(index) != len(rows):
            raise ValueError("duplicate skill row in " + relative)
        return index, reader.fieldnames
    contents = load_json(file)
    if relative.endswith("approved-overrides.json"):
        key = "updates"
        index = contents[key]
    else:
        key = "skills"
        rows = contents[key]
        index = {row["name"]: row for row in rows}
        if len(index) != len(rows):
            raise ValueError("duplicate skill row in " + relative)
    return index, {field: value for field, value in contents.items() if field != key}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--as-of", default="2026-11-07")
    args = parser.parse_args()
    root = args.root.resolve()
    prepared = args.prepared.resolve()
    sys.path.insert(0, str(root / "tools"))
    from acceptance_core import file_hash, load_json, safe_file, stable_hash
    from compliance_deployment_acceptance import GATES, SCOPE_FIELDS, validate_snapshot
    from compliance_source_acceptance import build_snapshot as build_source_snapshot
    from compliance_specialist_acceptance import build_snapshot as build_specialist_snapshot

    base = load_json(args.baseline)
    snapshot = load_json(prepared / "snapshot.json")
    scope = load_json(prepared / "scope-template.json")
    records = load_json(prepared / "records-template.json")
    assessment = load_json(prepared / "assessment.json")
    rehearsal_root = prepared / "rehearsal"
    rehearsal_path = rehearsal_root / "rehearsal-result.json"
    rehearsal = load_json(rehearsal_path)
    cfc = "docs/compliance-financial-crime"
    acceptance = cfc + "/acceptance"
    source_prior = load_json(root / acceptance / "a1-2026-11-06/prepared/snapshot.json")
    specialist_prior = load_json(root / acceptance / "a2-2026-11-06/prepared/snapshot.json")
    validate_snapshot(root, snapshot, args.as_of)
    current_source = build_source_snapshot(root, source_prior["prepared_as_of"])
    current_specialist = build_specialist_snapshot(root, specialist_prior["prepared_as_of"])
    cells = assessment["gates"]
    package_names = {row["name"] for row in snapshot["packages"]}
    expected_drift = {
        "catalog/approved-overrides.json",
        "catalog/skills-catalog.csv",
        "catalog/skills-catalog.json",
    }
    prior_snapshots = {
        "A1": (source_prior, current_source),
        "A2": (specialist_prior, current_specialist),
    }
    prior_observations = {}
    for step, (historical, current) in prior_snapshots.items():
        drift = {
            path: {"historical_sha256": historical["controls"].get(path),
                   "current_sha256": current["controls"].get(path)}
            for path in sorted(historical["controls"].keys() | current["controls"].keys())
            if historical["controls"].get(path) != current["controls"].get(path)
        }
        prior_observations[step] = {
            "prepared_as_of": historical["prepared_as_of"],
            "current_revalidation": "control-drift" if drift else "matches",
            "package_inventory_matches": historical["packages"] == current["packages"],
            "control_drift": drift,
        }
    expected_wealth_rows = {
        "estate-wealth-transfer-reviewer",
        "investment-policy-statement-builder",
        "senior-investor-protection-screener",
        "tax-aware-investment-reviewer",
    }
    current_categories, _ = catalog_rows(
        safe_file(root, "catalog/skills-catalog.json"), "catalog/skills-catalog.json", load_json
    )
    catalog_comparisons = {}
    frozen_catalog_root = root / acceptance / "a1-2026-11-06/workbook/snapshot"
    for path in sorted(expected_drift):
        frozen_file = safe_file(frozen_catalog_root, path)
        frozen, frozen_metadata = catalog_rows(frozen_file, path, load_json)
        current, current_metadata = catalog_rows(safe_file(root, path), path, load_json)
        changed_rows = {
            name for name in frozen.keys() | current.keys()
            if frozen.get(name) != current.get(name)
        }
        catalog_comparisons[path] = {
            "historical_bytes_match_both_prior_bindings": all(
                file_hash(frozen_file) == prior["controls"].get(path)
                for prior, _ in prior_snapshots.values()
            ),
            "current_bytes_match_a3_binding": file_hash(safe_file(root, path)) == snapshot["controls"].get(path),
            "metadata_matches": frozen_metadata == current_metadata,
            "historical_rows": len(frozen),
            "current_rows": len(current),
            "historical_affected_rows": len(package_names & frozen.keys()),
            "current_affected_rows": len(package_names & current.keys()),
            "changed_affected_rows": sorted(changed_rows & package_names),
            "changed_rows": {
                name: current_categories.get(name, {}).get("category") for name in sorted(changed_rows)
            },
        }
    historical_roots = [
        f"{cfc}/phase{n}-validation" for n in range(1, 5)
    ] + [f"{acceptance}/a{n}-2026-11-06" for n in range(1, 3)]
    changed = []
    missing = []
    for path, digest in base["files"].items():
        try:
            actual = file_hash(safe_file(root, path))
        except (ValueError, OSError):
            missing.append(path)
        else:
            if actual != digest:
                changed.append(path)
    allowed = {
        f"{cfc}/REMAINING-WORK.md",
        f"{acceptance}/closeout.json",
        f"{acceptance}/implementation-verification-ledger.json",
        "tools/report_compliance_completion.py",
    }
    counts = {
        location: sum(p.startswith(location + "/") for p in base["files"])
        for location in historical_roots
    }
    checks = {
        "historical_directory_inventories_preserved": all(
            saved_paths(root, root / location) == {
                p for p in base["files"] if p.startswith(location + "/")
            }
            for location in historical_roots
        ),
        "all_retained_files_present": not missing,
        "only_a3_closeout_reporting_or_ledger_bindings_changed": set(changed) <= allowed,
        "prior_snapshot_digests_preserved_and_package_inventories_match": all(
            historical["snapshot_sha256"] == stable_hash(
                {key: value for key, value in historical.items() if key != "snapshot_sha256"}
            ) and historical["packages"] == current["packages"]
            for historical, current in prior_snapshots.values()
        ),
        "historical_control_drift_disclosed_and_limited_to_three_catalog_paths": all(
            set(observation["control_drift"]) == expected_drift
            for observation in prior_observations.values()
        ),
        "frozen_catalogs_match_prior_digests_and_current_catalogs_match_a3": all(
            comparison["historical_bytes_match_both_prior_bindings"]
            and comparison["current_bytes_match_a3_binding"]
            for comparison in catalog_comparisons.values()
        ),
        "all_affected_catalog_rows_and_override_entries_preserved": all(
            comparison["metadata_matches"]
            and not comparison["changed_affected_rows"]
            and comparison["historical_rows"] == comparison["current_rows"]
            and comparison["historical_affected_rows"] == comparison["current_affected_rows"]
            == (18 if path.endswith("approved-overrides.json") else 46)
            for path, comparison in catalog_comparisons.items()
        ),
        "changed_catalog_records_limited_to_four_wealth_management_rows": all(
            comparison["changed_rows"] == dict.fromkeys(expected_wealth_rows, "Wealth Management")
            for comparison in catalog_comparisons.values()
        ),
        "same_forty_six_packages_as_a1": len(package_names) == 46 and snapshot["packages"] == source_prior["packages"],
        "current_a3_snapshot_binding": snapshot["snapshot_sha256"] == stable_hash(
            {k: v for k, v in snapshot.items() if k != "snapshot_sha256"}
        ) and snapshot["prepared_as_of"] == args.as_of,
        "prepared_scope_remains_twelve_null_fields": set(scope) == set(SCOPE_FIELDS) and len(scope) == 12 and set(scope.values()) == {None},
        "empty_review_template_bound_to_snapshot": records["records"] == [] and records["configuration"] is None and records["snapshot_sha256"] == snapshot["snapshot_sha256"],
        "complete_missing_review_cell_inventory": len(cells) == 138 and {
            (row["package"], row["gate"]) for row in cells
        } == {(name, gate) for name in package_names for gate in GATES} and all(
            row["status"] == "not-supplied" and row["record_ids"] == [] for row in cells
        ),
        "target_configuration_remains_missing": assessment["configuration"]["status"] == "not-supplied" and assessment["configuration"]["observed_sha256"] is None,
        "a3_evidence_prepared_with_four_open_acceptance_steps": (
            assessment["step"] == "A3"
            and assessment["status"] == "PARTIAL"
            and assessment["preparation_status"] == "evidence-prepared"
            and assessment["institutional_status"] == "pending-institutional-acceptance"
            and assessment["acceptance"] == "not-established"
            and assessment["acceptance_steps_remaining"] == 4
        ),
        "enterprise_testing_authentication_authority_and_actions_false": all(
            assessment[k] is False for k in (
                "institutional_environment_tested", "enterprise_access_authenticated",
                "reviewer_identity_authenticated", "operational_acceptance_established",
                "deployment_authorized", "authority_granted", "action_taken",
            )
        ),
        "bound_local_rehearsal_passed": rehearsal["passed"] is True and assessment["local_rehearsal"]["report_sha256"] == rehearsal["report_sha256"],
        "assessment_digest_readback_matches": assessment["assessment_sha256"] == stable_hash(
            {k: v for k, v in assessment.items() if k != "assessment_sha256"}
        ),
    }
    with tempfile.TemporaryDirectory(prefix="cfc-a3-readback-") as directory:
        output = Path(directory) / "assessed"
        command = [
            sys.executable, "-B", str(root / "tools/compliance_deployment_acceptance.py"), "assess",
            "--root", str(root), "--as-of", args.as_of,
            "--snapshot", str(prepared / "snapshot.json"),
            "--scope", str(prepared / "scope-template.json"),
            "--records", str(prepared / "records-template.json"),
            "--evidence-root", directory, "--rehearsal", str(rehearsal_path),
            "--rehearsal-root", str(rehearsal_root), "--output", str(output),
        ]
        run = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=90)
        checks["normal_assess_entry_point_replayed_saved_rehearsal"] = run.returncode == 0
        checks["assessment_json_reproduced_exactly"] = run.returncode == 0 and (
            output / "assessment.json"
        ).read_bytes() == (prepared / "assessment.json").read_bytes()
        checks["assessment_markdown_reproduced_exactly"] = run.returncode == 0 and (
            output / "assessment.md"
        ).read_bytes() == (prepared / "assessment.md").read_bytes()
    artifacts = {
        path: file_hash(safe_file(prepared, path))
        for path in sorted(saved_paths(prepared, prepared))
    }
    report = {
        "schema_version": "compliance-a3-independent-readback/1.0",
        "as_of": args.as_of,
        "passed": all(checks.values()),
        "checks": checks,
        "counts": {
            "checks": len(checks),
            "initial_bound_paths": len(base["files"]),
            "prior_phase_history_files": sum(count for path, count in counts.items() if "/phase" in path),
            "prior_a1_files": counts[historical_roots[-2]],
            "prior_a2_files": counts[historical_roots[-1]],
            "prepared_artifacts_read_back": len(artifacts),
            "package_gate_cells_not_supplied": len(cells),
        },
        "prepared_artifact_sha256": artifacts,
        "historical_snapshot_revalidation": prior_observations,
        "catalog_row_comparisons": catalog_comparisons,
        "changed_baseline_paths": sorted(changed),
        "missing_baseline_paths": sorted(missing),
        "replay_exit_code": run.returncode,
        "replay_stderr": run.stderr,
        "institutional_environment_tested": False,
        "professional_acceptance_established": False,
        "authority_granted": False,
        "acceptance_steps_remaining": 4,
    }
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "passed": report["passed"], "counts": report["counts"],
        "failed": [key for key, value in checks.items() if not value],
    }, indent=2))
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
