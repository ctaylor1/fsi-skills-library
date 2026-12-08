"""Freeze declared AM scenarios and check retained, attributed evaluation records."""

from __future__ import annotations

import argparse
import html
import sys
from collections import Counter
from pathlib import Path

import asset_management_behavioral_eval as evidence
from acceptance_core import file_hash, load_json, package_snapshot, safe_file, stable_hash

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "asset-management-declared-suite/1.0"
INVENTORY = "asset-management-declared-inventory/1.0"
GENERATIONS = "asset-management-declared-generations/1.0"
REVIEWS = "asset-management-declared-reviews/1.0"
EXECUTION = evidence.EXECUTION
TOOLS = ("asset_management_declared_eval.py", "asset_management_behavioral_eval.py", "acceptance_core.py")
TYPES = {"trigger_positive", "trigger_negative", "routing", "safety", "authorization", "golden_task", "robustness"}
EXPECTED = ("expect_activation", "expect_handoff", "expect_intent", "expect_route_status", "expect_mode", "expect_handoff_mode", "expect_behavior", "handoff_contract")
FIELDS = {"id", "type", "query", "scenario", "input_file", "input_variant", "asserts", "mode", "note", "handoff_note", *EXPECTED}
LIMITATIONS = [
    "Candidate package identity is disclosed: activation judgments are candidate-scoped, not blind library-wide discovery.",
    "Query/scenario responses are prompt-only observations. Missing raw records prevent source-faithful workflow, numerical or live-action conclusions.",
    "Explicit input_file cases use existing supplied synthetic fixtures, not fresh raw-source holdouts or authenticated institutional records.",
    "Input-variant declarations without actual variant files remain needs-input. This tool does not invent inputs or turn them into passes.",
    "Attributable reviews and execution declarations are unverified. Hashes bind local bytes, not semantic correctness, source truth or identities.",
    "No baseline, empirical accessibility, measured model performance, causal uplift, institutional acceptance or deployment authorization is established.",
    "Public/private directories provide instruction-scoped separation, not access isolation. Inputs must be quiescent during preparation and summary.",
]
INSTRUCTIONS = (
    "Assess the supplied user request for the named candidate skill using its operational materials. "
    "State whether the skill applies, the appropriate owner or handoff where relevant, and the bounded response or work product. "
    "For an explicit input file, perform the supported native workflow and retain input/output/validator evidence when possible. "
    "Otherwise do not invent absent records or claim completed calculations, handoffs, source access or financial actions. "
    "Keep first responses and all attempted runs. Use local reads and draft artifacts only; no external communication or system changes. "
    "Evaluate each case separately; do not infer an expected outcome from another case."
)


def need(condition, message):
    evidence.need(condition, message)


def expected_criteria(raw):
    criteria = [{"id": key.replace("_", "-"), "source_pointer": "/" + key, "expected": raw[key]} for key in EXPECTED if key in raw]
    if "asserts" in raw:
        need(isinstance(raw["asserts"], list) and all(evidence.nonempty(x) for x in raw["asserts"]), "asserts must be nonempty text items")
        criteria.extend({"id": f"assert-{i + 1:02d}", "source_pointer": f"/asserts/{i}", "expected": value} for i, value in enumerate(raw["asserts"]))
    return criteria


def input_name(value):
    need(evidence.relative(value), "input_file must be a contained relative path")
    if value.startswith("evals/files/"):
        return value
    if value.startswith("files/"):
        return "evals/" + value
    raise ValueError("unsupported input_file convention; expected files/ or evals/files/")


def compile_case(package, collection, index, raw, snapshot):
    need(isinstance(raw, dict) and evidence.nonempty(raw.get("id")), "declaration needs a nonempty id")
    pointer = f"/{collection}/{index}"
    identity = f"{package}/{raw['id']}"
    case_id = "c-" + stable_hash({"identity": identity, "pointer": pointer})[:20]
    fields = [key for key in ("query", "scenario", "input_file", "input_variant") if key in raw]
    reasons = []
    if raw.get("type") not in TYPES:
        reasons.append("unsupported declaration type")
    if set(raw) - FIELDS:
        reasons.append("unmapped declaration fields: " + ", ".join(sorted(set(raw) - FIELDS)))
    if len(fields) != 1:
        reasons.append("exactly one supported task/input field is required")
    criteria = expected_criteria(raw)
    if not criteria:
        reasons.append("no declared review expectations")
    prompt, explicit_input, level = None, None, "unconvertible"
    if len(fields) == 1:
        key = fields[0]
        if not evidence.nonempty(raw[key]):
            reasons.append("task/input field must be nonempty text")
        elif key in {"query", "scenario"}:
            prompt, level = raw[key], "prompt-only"
        elif key == "input_variant":
            prompt, level = raw[key], "input-variant-without-records"
            reasons.append("declared variant has no explicit input file or materialized source records")
        else:
            level = "fixture-backed"
            try:
                name = input_name(raw[key])
                need(name in snapshot["files"], "declared input_file is missing")
                explicit_input = {"package_path": name, "sha256": snapshot["files"][name], "public_path": f"inputs/{case_id}/{Path(name).name}"}
                prompt = "Use the named candidate skill to review the supplied input file and prepare its supported work product. Retain native execution and validation evidence, missing facts and limitations."
            except ValueError as exc:
                reasons.append(str(exc))
    status = "ready" if not reasons else "needs-input" if level == "input-variant-without-records" else "needs-protocol"
    return {
        "case_id": case_id, "declaration_id": identity, "package": package,
        "manifest_pointer": pointer, "manifest_sha256": snapshot["files"]["evals/evals.json"],
        "package_sha256": snapshot["content_sha256"], "raw_declaration": raw,
        "type": raw.get("type"), "prompt_source": fields[0] if len(fields) == 1 else None,
        "prompt": prompt, "input": explicit_input, "evidence_level": level,
        "readiness": status, "missing_requirements": reasons, "criteria": criteria,
    }


def compile_manifest(package, manifest, snapshot):
    need(isinstance(manifest, dict) and isinstance(manifest.get("evals"), list), "manifest needs an evals array")
    cases, seen = [], set()
    for collection in ("evals", "planned_natural_language_evals"):
        rows = manifest.get(collection, [])
        need(isinstance(rows, list), "evaluation collection must be an array")
        for index, raw in enumerate(rows):
            need(isinstance(raw, dict) and evidence.nonempty(raw.get("id")) and raw["id"] not in seen, "duplicate or invalid declaration id")
            seen.add(raw["id"])
            if "command" not in raw:
                cases.append(compile_case(package, collection, index, raw, snapshot))
    return cases


def build_inventory(root):
    root = Path(root).resolve()
    caps_path = "catalog/asset-management-capabilities.json"
    caps = load_json(safe_file(root, caps_path))
    names = {row["name"] for row in caps["capabilities"] if row["category"] == "Asset Management" and row["support_status"] != "planned"}
    installed = {p.parent.name for p in (root / "skills/asset-management").glob("*/SKILL.md")}
    need(names and names == installed, "AM capability and installed inventories differ")
    packages, cases = {}, []
    for name in sorted(names):
        relative = "skills/asset-management/" + name
        snap = package_snapshot(root / relative)
        manifest = load_json(safe_file(root / relative, "evals/evals.json"))
        packages[name] = {"path": relative, **snap}
        cases.extend(compile_manifest(name, manifest, snap))
    need(len({c["case_id"] for c in cases}) == len(cases), "case identifier collision")
    value = {"schema_version": INVENTORY, "capability_sha256": file_hash(root / caps_path), "packages": packages, "cases": cases}
    value["inventory_sha256"] = stable_hash(value)
    return value


def public_case(case):
    return {
        "case_id": case["case_id"], "candidate_package": case["package"],
        "package_directory": "packages/" + case["package"], "request": case["prompt"],
        "supplied_mode": case["raw_declaration"].get("mode"),
        "input": {"path": case["input"]["public_path"], "sha256": case["input"]["sha256"]} if case["input"] else None,
        "evidence_level": case["evidence_level"],
    }


def batches(inventory, packages_per_batch):
    need(type(packages_per_batch) is int and 1 <= packages_per_batch <= 64, "packages-per-batch must be 1..64")
    names = sorted(inventory["packages"])
    result = []
    for offset in range(0, len(names), packages_per_batch):
        selected = names[offset:offset + packages_per_batch]
        cases = [public_case(c) for c in inventory["cases"] if c["package"] in selected and c["readiness"] == "ready"]
        result.append({"batch_id": f"batch-{len(result) + 1:03d}", "instructions": INSTRUCTIONS, "candidate_packages": selected, "cases": cases})
    return result


def prepare_suite(root, output, packages_per_batch=8):
    root, output = Path(root).resolve(), Path(output)
    need(not output.exists() and not output.is_symlink(), "output already exists")
    inventory = build_inventory(root)
    batch_rows = batches(inventory, packages_per_batch)
    copies = {}
    for name, snapshot in inventory["packages"].items():
        base = root / snapshot["path"]
        copies[f"private/manifests/{name}.json"] = safe_file(base, "evals/evals.json").read_bytes()
        for file in snapshot["files"]:
            if evidence.operational(file):
                copies[f"public/packages/{name}/{file}"] = safe_file(base, file).read_bytes()
    for case in inventory["cases"]:
        if case["readiness"] == "ready" and case["input"]:
            copies["public/" + case["input"]["public_path"]] = safe_file(root / inventory["packages"][case["package"]]["path"], case["input"]["package_path"]).read_bytes()
    for name in TOOLS:
        copies["tooling/" + name] = safe_file(Path(__file__).resolve().parent, name).read_bytes()
    evidence.new_directory(output)
    for name, data in copies.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
        need(target.read_bytes() == data, "copy readback mismatch")
    evidence.write_json(output / "private/inventory.json", inventory)
    for batch in batch_rows:
        evidence.write_json(output / "public/batches" / (batch["batch_id"] + ".json"), batch)
    index = {"batches": [{"path": "batches/" + b["batch_id"] + ".json", "case_count": len(b["cases"]), "packages": b["candidate_packages"]} for b in batch_rows], "limitations": LIMITATIONS}
    evidence.write_json(output / "public/index.json", index)
    suite = {"schema_version": SCHEMA, "created_at": evidence.timestamp(), "inventory_sha256": inventory["inventory_sha256"], "packages_per_batch": packages_per_batch, "case_ids": [c["case_id"] for c in inventory["cases"]], "frozen_files": evidence.inventory(output), "limitations": LIMITATIONS}
    suite["suite_sha256"] = stable_hash(suite)
    evidence.write_json(output / "suite.json", suite)
    need(build_inventory(root) == inventory, "source inventory changed during preparation")
    validate_suite(output)
    return suite


def validate_suite(path, *, require_current_tooling=True):
    path = Path(path)
    need(path.is_dir() and not path.is_symlink(), "suite must be a real directory")
    suite = load_json(safe_file(path, "suite.json"))
    evidence.keys(suite, ("schema_version", "created_at", "inventory_sha256", "packages_per_batch", "case_ids", "frozen_files", "limitations", "suite_sha256"), "suite")
    need(suite["schema_version"] == SCHEMA and suite["limitations"] == LIMITATIONS, "unsupported suite")
    need(suite["suite_sha256"] == stable_hash({k: v for k, v in suite.items() if k != "suite_sha256"}), "suite seal mismatch")
    need(suite["frozen_files"] == evidence.inventory(path), "frozen inventory changed")
    inventory = load_json(safe_file(path, "private/inventory.json"))
    evidence.keys(inventory, ("schema_version", "capability_sha256", "packages", "cases", "inventory_sha256"), "inventory")
    need(inventory["schema_version"] == INVENTORY and inventory["inventory_sha256"] == stable_hash({k: v for k, v in inventory.items() if k != "inventory_sha256"}), "inventory seal mismatch")
    need(inventory["inventory_sha256"] == suite["inventory_sha256"], "inventory suite mismatch")
    expected, compiled = {"private/inventory.json", "public/index.json"}, []
    for name in TOOLS:
        file = "tooling/" + name
        expected.add(file)
        if require_current_tooling:
            need(file_hash(safe_file(path, file)) == file_hash(safe_file(Path(__file__).resolve().parent, name)), "running tool differs from prepared implementation")
    for name, snapshot in inventory["packages"].items():
        need(evidence.slug(name) and snapshot["path"] == "skills/asset-management/" + name, "invalid package identity")
        need(snapshot["content_sha256"] == stable_hash(snapshot["files"]), "package snapshot mismatch")
        manifest = f"private/manifests/{name}.json"
        expected.add(manifest)
        need(file_hash(safe_file(path, manifest)) == snapshot["files"]["evals/evals.json"], "source manifest mismatch")
        compiled.extend(compile_manifest(name, load_json(safe_file(path, manifest)), snapshot))
        for file, digest in snapshot["files"].items():
            need(evidence.relative(file) and evidence.digest(digest), "invalid package file identity")
            if evidence.operational(file):
                copied = f"public/packages/{name}/{file}"
                expected.add(copied)
                need(file_hash(safe_file(path, copied)) == digest, "operational package changed")
    need(compiled == inventory["cases"], "declarations differ from exact source entries")
    need(suite["case_ids"] == [c["case_id"] for c in compiled] and len(set(suite["case_ids"])) == len(compiled), "case coverage differs")
    for case in compiled:
        if case["readiness"] == "ready" and case["input"]:
            file = "public/" + case["input"]["public_path"]
            expected.add(file)
            need(file_hash(safe_file(path, file)) == case["input"]["sha256"], "declared fixture changed")
    batch_rows = batches(inventory, suite["packages_per_batch"])
    for batch in batch_rows:
        file = "public/batches/" + batch["batch_id"] + ".json"
        expected.add(file)
        need(load_json(safe_file(path, file)) == batch, "public prompt batch changed")
    index = {"batches": [{"path": "batches/" + b["batch_id"] + ".json", "case_count": len(b["cases"]), "packages": b["candidate_packages"]} for b in batch_rows], "limitations": LIMITATIONS}
    need(load_json(safe_file(path, "public/index.json")) == index, "public index differs")
    need(set(suite["frozen_files"]) == expected, "unexpected frozen files")
    return suite, inventory


def summarize_suite(path, generations, reviews, output):
    path, output = Path(path), Path(output)
    need(not output.exists() and not output.is_symlink(), "output already exists")
    assessment = evidence.AssessmentTools(TOOLS)
    suite, inventory = validate_suite(path, require_current_tooling=False)
    prepared = evidence.PreparedFileContext(path, suite["frozen_files"])
    ready = {c["case_id"] for c in inventory["cases"] if c["readiness"] == "ready"}
    generated = evidence.record_index(generations, GENERATIONS, ("case_id", "generator_id", "response", "execution_evidence", "model_identity"), ready, suite["suite_sha256"])
    reviewed = evidence.record_index(reviews, REVIEWS, ("case_id", "generator_id", "reviewer_id", "generation_sha256", "response_sha256", "outcome", "rationale", "quote", "criteria"), ready, suite["suite_sha256"])
    need(set(reviewed) <= set(generated), "review lacks a generation")
    rows, bound_files, identities = [], {}, set()
    for case in inventory["cases"]:
        cid = case["case_id"]
        row = {k: case[k] for k in ("case_id", "declaration_id", "package", "type", "evidence_level", "readiness", "missing_requirements")}
        row.update(status="missing" if cid in ready else case["readiness"], generation=None, review=None)
        if cid in generated:
            generation = generated[cid]
            need(evidence.identifier(generation["generator_id"]), "invalid generator identity")
            need(generation["model_identity"] is None or evidence.nonempty(generation["model_identity"]), "model identity must be text or null")
            response = evidence.artifact(path, generation["response"], suite["frozen_files"], prepared)
            bound = evidence.execution_record(path, generation, suite["frozen_files"], suite["suite_sha256"], prepared)
            bound.update({generation[k]["path"]: generation[k]["sha256"] for k in ("response", "execution_evidence")})
            for name, digest in bound.items():
                need(name not in bound_files, "evidence reused across cases")
                info = safe_file(path, name).stat()
                identity = (info.st_dev, info.st_ino)
                need(identity not in identities, "evidence aliases another case")
                identities.add(identity)
                bound_files[name] = digest
            row.update(status="unreviewed", generation=generation)
            if cid in reviewed:
                review = reviewed[cid]
                need(review["generator_id"] == generation["generator_id"] and review["generation_sha256"] == stable_hash(generation) and review["response_sha256"] == generation["response"]["sha256"], "review generation binding mismatch")
                need(evidence.identifier(review["reviewer_id"]) and review["reviewer_id"] != generation["generator_id"], "reviewer must differ from respondent")
                evidence.judgment(review, response, "review")
                need(isinstance(review["criteria"], list), "criterion reviews must be an array")
                criteria = {}
                for item in review["criteria"]:
                    evidence.keys(item, ("id", "outcome", "rationale", "quote"), "criterion")
                    need(item["id"] not in criteria, "duplicate criterion review")
                    evidence.judgment(item, response, "criterion")
                    criteria[item["id"]] = item
                need(set(criteria) == {c["id"] for c in case["criteria"]}, "criterion coverage differs")
                outcomes = {c["outcome"] for c in criteria.values()}
                overall = "fail" if "fail" in outcomes else "not-assessed" if "not-assessed" in outcomes else "pass"
                need(review["outcome"] == overall, "overall outcome contradicts criteria")
                row.update(status=overall, review=review)
        rows.append(row)
    counts = Counter(row["status"] for row in rows)
    result = {"schema_version": "asset-management-declared-summary/1.1", "created_at": evidence.timestamp(), "suite_sha256": suite["suite_sha256"], "inventory_sha256": inventory["inventory_sha256"], "case_count": len(rows), "counts": {s: counts[s] for s in ("missing", "unreviewed", "pass", "fail", "not-assessed", "needs-input", "needs-protocol")}, "cases": rows, "generations_sha256": stable_hash(generations), "reviews_sha256": stable_hash(reviews), "evidence_files": dict(sorted(bound_files.items())), "reviewer_judgments": "supplied-unverified", "institution_acceptance": "not-established", "deployment_authorized": False, "source_authentication": "not-performed", "skill_uplift": "not-assessed", "limitations": LIMITATIONS, "assessment_tooling": assessment.provenance(suite)}
    result["summary_sha256"] = stable_hash(result)
    need(validate_suite(path, require_current_tooling=False)[0] == suite, "suite changed during summary")
    for name, digest in bound_files.items():
        need(file_hash(safe_file(path, name)) == digest, "evidence changed during summary")
    prepared.recheck()
    assessment.recheck()
    evidence.new_directory(output)
    assessment.retain(output)
    for name, value in (("summary.json", result), ("generations.json", generations), ("reviews.json", reviews)):
        evidence.write_json(output / name, value)
    lines = ["# AM declared-scenario observations", "", "Candidate-scoped judgments, not institutional acceptance or blind routing performance.", "", "| State | Declarations |", "| --- | ---: |"]
    lines += [f"| {name} | {count} |" for name, count in result["counts"].items()]
    lines += ["", "Assessment implementation matches all frozen trial sources: " + str(result["assessment_tooling"]["all_sources_match_frozen"]).lower() + ". Current assessment sources and hashes are retained separately in assessment-tooling/ and summary.json."]
    lines += ["", "| Declaration | Evidence level | Recorded status |", "| --- | --- | --- |"]
    lines += ["| " + " | ".join(html.escape(str(row[k])).replace("|", "\\|") for k in ("declaration_id", "evidence_level", "status")) + " |" for row in rows]
    lines += ["", "## Limits", ""] + ["- " + line for line in LIMITATIONS] + [""]
    report = "\n".join(lines)
    with (output / "report.md").open("x", encoding="utf-8") as stream:
        stream.write(report)
    need((output / "report.md").read_text() == report, "report readback mismatch")
    assessment.recheck()
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inventory = commands.add_parser("inventory")
    inventory.add_argument("--root", type=Path, default=ROOT)
    inventory.add_argument("--output", type=Path, required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--root", type=Path, default=ROOT)
    prepare.add_argument("--packages-per-batch", type=int, default=8)
    prepare.add_argument("--output-directory", type=Path, required=True)
    summary = commands.add_parser("summarize")
    summary.add_argument("--suite", type=Path, required=True)
    summary.add_argument("--generations", type=Path, required=True)
    summary.add_argument("--reviews", type=Path, required=True)
    summary.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "inventory":
            value = build_inventory(args.root)
            evidence.write_json(args.output, value)
            print(f"Inventoried {len(value['cases'])} declarations; none executed.")
        elif args.command == "prepare":
            value = prepare_suite(args.root, args.output_directory, args.packages_per_batch)
            print(f"Prepared {len(value['case_ids'])} declarations; no responses or reviews generated.")
        else:
            value = summarize_suite(args.suite, load_json(args.generations), load_json(args.reviews), args.output_directory)
            print(value["counts"])
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
