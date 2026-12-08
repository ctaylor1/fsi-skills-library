"""Independently read back the A4 packet and preserve historical evidence bindings."""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

CFC = "docs/compliance-financial-crime"
ACCEPTANCE = f"{CFC}/acceptance"
PRIOR = {
    "A1": f"{ACCEPTANCE}/a1-2026-11-06",
    "A2": f"{ACCEPTANCE}/a2-2026-11-06",
    "A3": f"{ACCEPTANCE}/a3-2026-11-07",
}
CATALOG_CONTROLS = {
    "catalog/approved-overrides.json",
    "catalog/skills-catalog.csv",
    "catalog/skills-catalog.json",
}
EXPECTED_BASELINE_CHANGES = {
    f"{CFC}/REMAINING-WORK.md",
    f"{ACCEPTANCE}/closeout.json",
    f"{ACCEPTANCE}/implementation-verification-ledger.json",
    "tools/report_compliance_completion.py",
}


def files(root, folder):
    return {
        path.relative_to(root).as_posix()
        for path in folder.rglob("*")
        if (path.is_file() or path.is_symlink())
        and "__pycache__" not in path.parts
        and path.suffix != ".pyc"
        and path.name != ".DS_Store"
    }


def check_history(root, baseline, file_hash, safe_file):
    original = baseline["files"]
    history = [f"{CFC}/phase{phase}-validation" for phase in range(1, 5)] + list(PRIOR.values())
    current = {}
    missing = []
    for path in original:
        try:
            current[path] = file_hash(safe_file(root, path))
        except (ValueError, OSError):
            missing.append(path)
    changed = sorted(path for path, digest in current.items() if digest != original[path])
    checks = {
        "all_retained_source_paths_present": not missing,
        "only_a4_tracker_reporting_or_ledger_bindings_changed": set(changed) <= EXPECTED_BASELINE_CHANGES,
        "all_prior_validation_and_acceptance_inventories_preserved": all(
            files(root, root / folder) == {path for path in original if path.startswith(folder + "/")}
            for folder in history
        ),
        "all_prior_validation_and_acceptance_bytes_preserved": all(
            current.get(path) == digest
            for path, digest in original.items()
            if any(path.startswith(folder + "/") for folder in history)
        ),
    }
    inventory = {
        folder: sum(path.startswith(folder + "/") for path in original)
        for folder in history
    }
    return checks, {
        "historical_file_counts": inventory,
        "changed_baseline_paths": changed,
        "missing_baseline_paths": missing,
    }


def keyed(rows, key):
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"duplicate catalog {key}")
    return result


def csv_index(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return keyed(list(csv.DictReader(stream)), "name")


def differences(old, current):
    return sorted(key for key in old.keys() | current.keys() if old.get(key) != current.get(key))


def compare_catalog(root, names, saved, frozen_base, load_json, file_hash, safe_file):
    frozen = {name: safe_file(frozen_base, name) for name in CATALOG_CONTROLS}
    live = {name: safe_file(root, name) for name in CATALOG_CONTROLS}
    overrides = "catalog/approved-overrides.json"
    json_catalog = "catalog/skills-catalog.json"
    csv_catalog = "catalog/skills-catalog.csv"
    old_overrides = load_json(frozen[overrides])
    new_overrides = load_json(live[overrides])
    indexes = {
        json_catalog: (
            keyed(load_json(frozen[json_catalog])["skills"], "name"),
            keyed(load_json(live[json_catalog])["skills"], "name"),
        ),
        csv_catalog: (csv_index(frozen[csv_catalog]), csv_index(live[csv_catalog])),
        overrides: (old_overrides["updates"], new_overrides["updates"]),
    }
    changes = {name: differences(*values) for name, values in indexes.items()}
    renamed = differences(old_overrides["renames"], new_overrides["renames"])
    affected_renames = [
        name for name in renamed
        if name in names or old_overrides["renames"].get(name) in names or new_overrides["renames"].get(name) in names
    ]
    old_rows, current_rows = indexes[json_catalog]
    changed_categories = {
        name: (current_rows.get(name) or old_rows[name])["category"]
        for name in set().union(*changes.values())
    }
    checks = {
        "frozen_catalog_copies_match_snapshot": all(
            file_hash(file) == saved["controls"][name] for name, file in frozen.items()
        ),
        "all_46_affected_catalog_rows_match": all(
            names <= indexes[path][0].keys() and names <= indexes[path][1].keys()
            and not names.intersection(changes[path])
            for path in (json_catalog, csv_catalog)
        ),
        "all_applicable_overrides_and_renames_match": not names.intersection(changes[overrides]) and not affected_renames,
        "catalog_row_changes_are_outside_compliance_scope": all(
            category == "Wealth Management" for category in changed_categories.values()
        ),
    }
    return checks, {
        "catalog_rows_changed": changes,
        "frozen_catalog_files": {
            name: {"path": file.relative_to(root).as_posix(), "sha256": file_hash(file)}
            for name, file in sorted(frozen.items())
        },
        "changed_catalog_categories": dict(sorted(changed_categories.items())),
        "applicable_override_count": len(names.intersection(indexes[overrides][1])),
        "applicable_rename_changes": affected_renames,
    }


def check_prior(root, as_of, load_json, stable_hash, a1, a2, a3):
    builds = {"A1": a1, "A2": a2, "A3": a3}
    snapshots = {}
    differences = {}
    checks = {}
    for step, path in PRIOR.items():
        source = root / path / "prepared/snapshot.json"
        saved = load_json(source)
        snapshots[step] = saved
        current = builds[step](root, saved["prepared_as_of"])
        diff = {
            name: {"saved_sha256": saved["controls"].get(name), "current_sha256": current["controls"].get(name)}
            for name in sorted(saved["controls"].keys() | current["controls"].keys())
            if saved["controls"].get(name) != current["controls"].get(name)
        }
        assessment = load_json(source.parent / "assessment.json")
        differences[step] = {
            "snapshot_path": source.relative_to(root).as_posix(),
            "revalidation": "control-drift" if diff else "exact-match",
            "changed_controls": diff,
            "formal_acceptance": assessment["institutional_status"],
        }
        checks[f"{step.lower()}_snapshot_internal_digest_and_package_roster_match"] = (
            saved["snapshot_sha256"] == stable_hash({key: value for key, value in saved.items() if key != "snapshot_sha256"})
            and saved["packages"] == current["packages"]
            and saved["prepared_as_of"] <= as_of
        )
        checks[f"{step.lower()}_current_control_drift_limited_to_catalog_paths"] = set(diff) <= CATALOG_CONTROLS
        checks[f"{step.lower()}_remains_pending_institutional_acceptance"] = (
            assessment["institutional_status"] == "pending-institutional-acceptance"
            and assessment["deployment_authorized"] is False
        )
    return checks, snapshots, differences


def verify_prepared(root, prepared, as_of, prior_snapshots, load_json, file_hash, safe_file, stable_hash):
    from compliance_release_acceptance import (
        SCOPE_FIELDS, build_snapshot, candidate_inventory,
    )

    paths = (
        "snapshot.json", "scope-template.json", "records-template.json",
        "candidate-inventory.json", "assessment.json", "assessment.md",
    )
    snapshot, scope, packet, inventory, assessment = (
        load_json(safe_file(prepared, path)) for path in paths[:-1]
    )
    packages = snapshot["packages"]
    ownership = assessment["ownership"]
    dispositions = assessment["dispositions"]
    counts = assessment["counts"]
    checks = {
        "prepared_inventory_is_exactly_six_artifacts": files(prepared, prepared) == set(paths),
        "current_a4_snapshot_matches_live_packages_and_controls": (
            snapshot == build_snapshot(root, as_of) and snapshot["prepared_as_of"] == as_of
        ),
        "a4_retains_the_a3_46_package_roster": len(packages) == 46 and packages == prior_snapshots["A3"]["packages"],
        "candidate_inventory_matches_snapshot": (
            inventory == candidate_inventory(snapshot)
            and assessment["candidate_inventory_sha256"] == stable_hash(inventory)
            and inventory["authority_granted"] is False
        ),
        "candidate_inventory_pins_all_nine_historical_artifacts": (
            len(inventory["historical_evidence"]) == 3
            and {item["step"] for item in inventory["historical_evidence"]} == set(PRIOR)
            and all(
                item["kind"] == "technical-preparation"
                and item["artifacts"] == {
                    f"{PRIOR[item['step']]}/{artifact}": file_hash(
                        safe_file(root, f"{PRIOR[item['step']]}/{artifact}")
                    )
                    for artifact in ("prepared/snapshot.json", "prepared/assessment.json", "verification/result.json")
                }
                for item in inventory["historical_evidence"]
            )
        ),
        "unknown_scope_retained_as_twelve_nulls": (
            len(SCOPE_FIELDS) == 12 and set(scope) == set(SCOPE_FIELDS) and set(scope.values()) == {None}
        ),
        "empty_review_packet_is_bound_to_snapshot": packet == {
            "schema_version": "compliance-release-ownership-records/1.0",
            "snapshot_sha256": snapshot["snapshot_sha256"],
            "configuration": None, "dispositions": [], "ownership": [],
        },
        "four_disposition_slots_are_awaiting_evidence": (
            len(dispositions) == 4 and {row["step"] for row in dispositions} == {*PRIOR, "A4"}
            and all(row["status"] == "not-supplied" for row in dispositions)
        ),
        "46_ownership_slots_are_awaiting_evidence": (
            len(ownership["packages"]) == 46
            and {row["package"] for row in ownership["packages"]} == {row["name"] for row in packages}
            and all(row["status"] == "not-supplied" and row["record_ids"] == [] for row in ownership["packages"])
            and ownership["counts"]["package_statuses"] == {"not-supplied": 46}
        ),
        "configuration_and_all_institutional_inputs_are_due": (
            assessment["configuration"]["status"] == "not-supplied"
            and assessment["configuration"]["observed_sha256"] is None
            and set(assessment["evidence_due"]["scope_fields"]) == set(SCOPE_FIELDS)
            and assessment["evidence_due"]["configuration"] is True
            and set(assessment["evidence_due"]["dispositions"]) == {*PRIOR, "A4"}
            and set(assessment["evidence_due"]["continuing_owners"]) == {row["name"] for row in packages}
            and assessment["evidence_due"]["institutional_authentication_and_decision"] is True
        ),
        "release_and_authority_flags_false": all(
            assessment[key] is False for key in (
                "institutional_approval_authenticated", "reviewer_identity_authenticated", "deployment_authorized",
                "release_performed", "authority_granted",
            )
        ),
        "a4_assessment_retains_all_four_formal_acceptance_steps": (
            assessment["step"] == "A4" and assessment["status"] == "PARTIAL"
            and assessment["preparation_status"] == "evidence-prepared"
            and assessment["institutional_status"] == "pending-institutional-acceptance"
            and assessment["acceptance_steps_remaining"] == 4
            and counts["packages"] == 46 and counts["disposition_slots"] == 4 and counts["ownership_slots"] == 46
        ),
    }
    checks["assessment_digest_readback_matches"] = (
        assessment["assessment_sha256"] == stable_hash(
            {key: value for key, value in assessment.items() if key != "assessment_sha256"}
        )
        and assessment["supplied_review_packet"] == packet
        and assessment["supplied_packet_sha256"] == stable_hash(packet)
        and assessment["snapshot_sha256"] == snapshot["snapshot_sha256"]
        and assessment["scope"] == scope
        and assessment["scope_sha256"] == stable_hash(scope)
    )
    with tempfile.TemporaryDirectory(prefix="cfc-a4-independent-readback-") as temporary:
        evidence = Path(temporary)
        output = evidence / "assessed"
        command = [
            sys.executable, "-B", str(root / "tools/compliance_release_acceptance.py"), "assess",
            "--root", str(root), "--as-of", as_of, "--evidence-root", str(evidence),
            "--snapshot", str(prepared / "snapshot.json"), "--scope", str(prepared / "scope-template.json"),
            "--records", str(prepared / "records-template.json"), "--output", str(output),
        ]
        run = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=90)
        checks["normal_assess_entry_point_succeeds"] = run.returncode == 0
        for name in ("assessment.json", "assessment.md"):
            replay = output / name
            checks[f"{name}_reproduced_byte_for_byte"] = (
                run.returncode == 0 and replay.is_file() and replay.read_bytes() == (prepared / name).read_bytes()
            )
    return checks, {
        "prepared_artifact_sha256": {name: file_hash(safe_file(prepared, name)) for name in paths},
        "replay_exit_code": run.returncode,
        "replay_stderr": run.stderr,
        "package_count": len(packages),
        "disposition_slots_not_supplied": sum(row["status"] == "not-supplied" for row in dispositions),
        "ownership_slots_not_supplied": ownership["counts"]["package_statuses"].get("not-supplied", 0),
        "formal_acceptance_steps_remaining": assessment["acceptance_steps_remaining"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--as-of", default="2026-11-08")
    args = parser.parse_args()
    root = args.root.resolve()
    sys.path.insert(0, str(root / "tools"))
    from acceptance_core import file_hash, load_json, safe_file, stable_hash
    from compliance_source_acceptance import build_snapshot as a1
    from compliance_specialist_acceptance import build_snapshot as a2
    from compliance_deployment_acceptance import build_snapshot as a3

    baseline = load_json(args.baseline)
    checks, history = check_history(root, baseline, file_hash, safe_file)
    prior_checks, snapshots, drift = check_prior(root, args.as_of, load_json, stable_hash, a1, a2, a3)
    checks.update(prior_checks)
    catalog = {}
    roster = {row["name"] for row in snapshots["A3"]["packages"]}
    for step, frozen in {
        "A1": root / PRIOR["A1"] / "workbook/snapshot",
        "A3": root / "docs/wealth-management/p9/results/portable-sync-before",
    }.items():
        catalog_checks, comparison = compare_catalog(
            root, roster, snapshots[step], frozen, load_json, file_hash, safe_file,
        )
        checks.update({f"{step.lower()}_{name}": value for name, value in catalog_checks.items()})
        catalog[step] = comparison
    a4_checks, prepared = verify_prepared(
        root, args.prepared.resolve(), args.as_of, snapshots, load_json, file_hash, safe_file, stable_hash,
    )
    checks.update(a4_checks)
    result = {
        "schema_version": "compliance-a4-independent-readback/1.0",
        "as_of": args.as_of,
        "passed": all(checks.values()),
        "checks": checks,
        "counts": {
            "checks": len(checks),
            "initial_bound_paths": len(baseline["files"]),
            "initial_a3_bound_sources": baseline["prior_bound_source_files"],
        },
        "history": history,
        "prior_snapshot_revalidation": drift,
        "catalog_comparison": catalog,
        "prepared_readback": prepared,
        "institutional_approval_authenticated": False,
        "authority_granted": False,
        "release_performed": False,
    }
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"passed": result["passed"], "counts": result["counts"],
                      "failed": [name for name, passed in checks.items() if not passed]}, indent=2))
    return int(not result["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
