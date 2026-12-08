#!/usr/bin/env python3
"""Check Phase 1 route availability, migration metadata and package integrity.

This validates registry/catalog/package relationships, not semantic suitability or
runtime authorization. Native target validation remains mandatory at handoff.
"""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_domain_boundary(catalog, packages, registry):
    """Keep insurance workflow ownership out of the Payments portfolio.

    Shared capabilities and legitimate payment terms such as deposit insurance
    remain allowed. This checks package ownership, explicit routes and imports;
    it does not substitute for reviewing a new workflow's actual purpose.
    """
    errors = []
    categories = {row["name"]: row["category"] for row in catalog}
    insurance_names = {name for name, category in categories.items() if category == "Insurance"}
    insurance_names.update(name for name, path in packages.items() if path.parent.name == "insurance")

    def inspect_routes(value, location):
        if isinstance(value, dict):
            for key, child in value.items():
                inspect_routes(child, f"{location}.{key}")
        elif isinstance(value, list):
            for i, child in enumerate(value):
                inspect_routes(child, f"{location}[{i}]")
        elif isinstance(value, str) and value in insurance_names:
            errors.append(f"{location}: insurance-owned workflow is outside Payments: {value}")

    inspect_routes(registry.get("intents", {}), "payments routes")
    for name, package in packages.items():
        if package.parent.name != "payments":
            continue
        if categories.get(name) != "Payments":
            errors.append(f"{name}: Payments directory and catalog category disagree")
        for path in (package / "scripts").rglob("*.py"):
            if path.stem.startswith("insurance_"):
                errors.append(f"{name}: bundled Insurance helper {path.name}")
            try:
                tree = ast.parse(path.read_text(), filename=str(path))
            except SyntaxError:
                errors.append(f"{name}: cannot inspect Python imports in {path.name}")
                continue
            for node in ast.walk(tree):
                modules = ([alias.name for alias in node.names] if isinstance(node, ast.Import)
                           else [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
                if any(part == "insurance" or part.startswith("insurance_")
                       for module in modules for part in module.split(".")):
                    errors.append(f"{name}: Insurance dependency in {path.name}:{node.lineno}")
    return errors


def check_runtime_targets(catalog, packages):
    """Check statically declared runtime destinations, not just router entries.

    Dynamic destinations and native input compatibility still need behavioral
    review. Tests and historical fixtures are not declarations of live routes.
    """
    errors = []
    categories = {row["name"]: row["category"] for row in catalog}
    available = set(categories) & set(packages)
    for name, package in packages.items():
        if package.parent.name != "payments":
            continue
        for path in (package / "scripts").rglob("*.py"):
            if path.name.startswith(("test", "regression")):
                continue
            try:
                tree = ast.parse(path.read_text(), filename=str(path))
            except SyntaxError:
                errors.append(f"{name}: cannot inspect runtime targets in {path.name}")
                continue
            targets = set()
            for node in ast.walk(tree):
                values = []
                if isinstance(node, ast.Dict):
                    values += [v for k, v in zip(node.keys, node.values)
                               if isinstance(k, ast.Constant) and k.value == "target_skill"]
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "handoff" and node.args:
                    values.append(node.args[0])
                elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.startswith("ROUTE_") for t in node.targets):
                    values.append(node.value)
                elif isinstance(node, ast.Return) and isinstance(node.value, ast.Tuple):
                    elts = node.value.elts
                    if len(elts) > 1 and isinstance(elts[0], ast.Constant) and elts[0].value == "route-specialist":
                        values.append(elts[1])
                targets.update((v.value, node.lineno) for v in values if isinstance(v, ast.Constant) and isinstance(v.value, str))
            for target, line in sorted(targets):
                if target not in available:
                    errors.append(f"{name}/{path.name}:{line}: unavailable runtime target {target}")
                elif categories[target] == "Insurance" or packages[target].parent.name == "insurance":
                    errors.append(f"{name}/{path.name}:{line}: Insurance runtime target outside Payments: {target}")
    return errors


def check():
    errors = []
    catalog = json.loads((ROOT / "catalog/skills-catalog.json").read_text())["skills"]
    names = {row["name"] for row in catalog}
    packages = {p.parent.name: p.parent for p in (ROOT / "skills").glob("*/*/SKILL.md")}
    registry = json.loads((ROOT / "skills/payments/payments-router/references/routes.json").read_text())
    errors.extend(check_domain_boundary(catalog, packages, registry))
    errors.extend(check_runtime_targets(catalog, packages))
    migrations = [json.loads(path.read_text()) for path in sorted((ROOT / "catalog").glob("payments-phase*-migrations.json"))]
    for intent, row in registry["intents"].items():
        if row.get("planned"):
            if row.get("target"):
                errors.append(f"{intent}: planned capability also has an executable route")
            continue
        for target in [row["target"]] + row.get("support", []) + list(row.get("role_targets", {}).values()):
            if target not in names or target not in packages:
                errors.append(f"{intent}: unavailable target {target}")
    aliases = {name: value for migration in migrations for name, value in migration["aliases"].items()}
    moves = {name: value for migration in migrations for name, value in migration.get("moves", {}).items()}
    for old, change in aliases.items():
        if old in names or old in packages:
            errors.append(f"retired alias still active: {old}")
        for target in [change["target"]] + list(change.get("participant_routes", {}).values()):
            if target not in names or target not in packages:
                errors.append(f"alias {old}: missing target {target}")
    for name, move in moves.items():
        expected = ROOT / "skills" / move["to"] / name
        if packages.get(name) != expected:
            errors.append(f"{name}: incorrect physical domain")
        if (ROOT / "skills" / move["from"] / name).exists():
            errors.append(f"{name}: old domain path remains")
    if len(names) != len(catalog):
        errors.append("catalog contains duplicate names")
    for name, package in packages.items():
        if package.parent.name == "payments" or name == "pci-dss-evidence-assistant":
            if name not in names:
                errors.append(f"package absent from catalog: {name}")
            if not (package / "references/payment-contract.md").exists():
                errors.append(f"package contract missing: {name}")
    return errors


if __name__ == "__main__":
    findings = check()
    for finding in findings:
        print("ERROR", finding)
    print(f"Payment routes/migrations: {len(findings)} error(s)")
    raise SystemExit(bool(findings))
