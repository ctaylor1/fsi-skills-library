"""Offline Insurance evidence inventory; never an approval or deployment engine."""

from __future__ import annotations

from pathlib import Path

from acceptance_core import (
    DIGEST,
    GATES,
    file_hash,
    iso_day,
    known,
    load_json,
    package_snapshot,
    safe_file,
    stable_hash,
)
from acceptance_core import (
    assess_portable as _assess_portable,
)
from acceptance_core import (
    assess_records as _assess_records,
)

__all__ = [
    "DIGEST",
    "GATES",
    "assess_portable",
    "assess_records",
    "file_hash",
    "iso_day",
    "known",
    "load_json",
    "package_snapshot",
    "portfolio_snapshot",
    "safe_file",
    "stable_hash",
]

SCHEMA = "insurance-readiness/1.0"
SCOPE_FIELDS = ("institution", "environment", "market", "program", "product", "jurisdiction", "method")

def portfolio_snapshot(root):
    root = Path(root).resolve()
    catalog = load_json(root / "catalog/skills-catalog.json")["skills"]
    by_name = {}
    for row in catalog:
        if row["name"] in by_name:
            raise ValueError("duplicate catalog skill: " + row["name"])
        by_name[row["name"]] = row
    migration = load_json(root / "catalog/insurance-phase1-migrations.json")
    expected = (
        {v["target"] for v in migration["aliases"].values()}
        | set(migration["retained_with_revisions"])
        | {"insurance-router"}
    )
    controls = [
        "catalog/insurance-phase1-migrations.json",
        "docs/BUILD-STANDARDS.md",
        "docs/insurance/SOURCE-GOVERNANCE.md",
        "docs/insurance/acceptance/requirements.json",
        "tools/insurance_readiness_lib.py",
        "tools/acceptance_core.py",
        "tools/portable_eval_core.py",
        "tools/check_insurance_readiness.py",
        "tools/run_insurance_portable.py",
    ]
    for phase in (2, 3, 4, 5):
        path = f"catalog/insurance-phase{phase}-capabilities.json"
        expected.update(load_json(root / path)["packages"])
        controls.append(path)
    actual = {p.parent.name for p in (root / "skills/insurance").glob("*/SKILL.md")}
    if actual != expected:
        raise ValueError("Insurance package inventory differs from approved phases")
    shared = load_json(root / "catalog/insurance-phase4-capabilities.json")["shared_packages"]
    paths = {name: "skills/insurance/" + name for name in sorted(expected)} | shared
    packages = []
    for name, relative in sorted(paths.items()):
        if name not in by_name:
            raise ValueError("package absent from catalog: " + name)
        safe_file(root, relative + "/SKILL.md")
        if Path(relative).name != name:
            raise ValueError("manifest package name/path mismatch")
        row = by_name[name]
        evaluations = load_json(safe_file(root, relative + "/evals/evals.json"))
        if not isinstance(evaluations, dict) or not isinstance(evaluations.get("evals"), list):
            raise ValueError("evaluation manifest requires an evals array")  # noqa: TRY004 - preserve the public validation error contract.
        expected_checks = []
        seen_ids = set()
        for collection in ("evals", "planned_natural_language_evals"):
            cases = evaluations.get(collection, [])
            if not isinstance(cases, list):
                raise ValueError("evaluation collection must be an array")  # noqa: TRY004 - preserve the public validation error contract.
            for case in cases:
                if not isinstance(case, dict) or not known(case.get("id")) or case["id"] in seen_ids:
                    raise ValueError("evaluations require unique known IDs and object records")
                seen_ids.add(case["id"])
                if "command" in case:
                    if collection != "evals" or not known(case["command"]) or type(case.get("expect_exit")) is not int:
                        raise ValueError("executable evaluation requires command and integer expected exit")
                    contains = case.get("expect_contains", [])
                    if not isinstance(contains, list) or any(not isinstance(x, str) for x in contains):
                        raise ValueError("expect_contains requires a string array")
                    expected_checks.append(
                        {
                            "id": case["id"],
                            "command": case["command"],
                            "expect_exit": case["expect_exit"],
                            "expect_contains": contains,
                        }
                    )
        if not expected_checks:
            raise ValueError("package requires at least one executable evaluation")
        packages.append(
            {
                "name": name,
                "path": relative,
                "category": row["category"],
                "version": row.get("version"),
                "risk_tier": row.get("risk_tier"),
                "primary_user": row.get("primary_user"),
                "catalog_row": row,
                "checks_manifest_sha256": stable_hash(evaluations),
                "expected_checks": expected_checks,
                **package_snapshot(root / relative),
            }
        )
    result = {
        "schema_version": SCHEMA,
        "insurance_packages": len(expected),
        "shared_packages": len(shared),
        "packages": packages,
        "control_files": {p: file_hash(safe_file(root, p)) for p in controls},
        "scope": "Current Insurance packages plus the four installed Phase 4 shared owners; no transitive installation or external source access",
    }
    result["snapshot_sha256"] = stable_hash(result)
    return result



def assess_records(snapshot, packet, evidence_root, scope, as_of):
    """Preserve the Insurance receipt contract over shared evidence mechanics."""
    return _assess_records(
        snapshot, packet, evidence_root, scope, as_of,
        scope_fields=SCOPE_FIELDS, record_schema="insurance-review-records/1.0",
    )


def assess_portable(snapshot, report):
    """Preserve the Insurance portable report contract and result semantics."""
    return _assess_portable(snapshot, report, report_schema="portable-insurance/1.0")
