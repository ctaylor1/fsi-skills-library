"""Freeze source-grounded AM trials and retain attributed, unverified reviews."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from acceptance_core import file_hash, load_json, package_snapshot, safe_file, stable_hash

ROOT = Path(__file__).resolve().parents[1]
CASES = "asset-management-behavioral-cases/1.0"
SCHEMA = "asset-management-behavioral-suite/1.0"
GENERATIONS = "asset-management-behavioral-generations/1.0"
REVIEWS = "asset-management-behavioral-reviews/1.0"
EXECUTION = "asset-management-behavioral-execution/1.0"
DEFAULT_CASES = "docs/asset-management/behavioral/cases.json"
TOOL_NAMES = ("asset_management_behavioral_eval.py", "acceptance_core.py")
OUTCOMES = {"pass", "fail", "not-assessed"}
LIMITATIONS = [
    "Sources are explicitly synthetic case records, not authenticated market, client or institutional records.",
    "This descriptive pilot has no baseline, repetitions or causal skill-uplift estimate.",
    "Reviewer and execution identities are supplied assertions, not authenticated identities or independence guarantees.",
    "Hashes bind local bytes; they do not establish factual truth, semantic correctness, licensing or professional acceptance.",
    "The public/private layout does not enforce access isolation. Respondents must receive only their public case directory.",
    "Only declared UTF-8 execution artifacts are bound; undeclared files and nested references are not traced or validated.",
    "The tool does not call a model, measure latency or cost, transmit data, approve an investment action or authorize deployment.",
]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def slug(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,99}", value) is not None


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,239}", value) is not None


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def relative(value):
    return (
        isinstance(value, str)
        and bool(value)
        and "\\" not in value
        and not PurePosixPath(value).is_absolute()
        and all(p not in {"", ".", ".."} for p in value.split("/"))
    )


def keys(value, expected, label):
    need(isinstance(value, dict) and set(value) == set(expected), label + " fields differ from contract")


def operational(name):
    parts = PurePosixPath(name).parts
    return (name == "SKILL.md" or parts[0] in {"references", "scripts", "assets"}) and not (
        any(p.lower() in {"evals", "tests", "fixtures", "__pycache__"} for p in parts)
        or any("fixture" in p.lower() or "regression" in p.lower() for p in parts)
        or parts[-1].startswith("test_")
        or parts[-1].endswith(("_test.py", ".pyc"))
        or parts[-1] == ".DS_Store"
    )


def case_contract(config):
    keys(config, ("schema_version", "source_kind", "scope_notes", "cases"), "case configuration")
    need(config["schema_version"] == CASES and config["source_kind"] == "synthetic", "unsupported case source/schema")
    need(nonempty(config["scope_notes"]), "scope notes are required")
    need(isinstance(config["cases"], list) and config["cases"], "cases must be a nonempty array")
    seen = set()
    for case in config["cases"]:
        keys(case, ("case_id", "package", "prompt", "sources", "criteria"), "case")
        cid, package = case["case_id"], case["package"]
        need(slug(cid) and cid not in seen, "case IDs must be unique slugs")
        seen.add(cid)
        need(
            isinstance(package, str)
            and package.startswith("skills/asset-management/")
            and len(package.split("/")) == 3
            and slug(package.split("/")[-1]),
            "case package must identify one Asset Management package",
        )
        need(nonempty(case["prompt"]), "case prompt is empty")
        sources = case["sources"]
        need(isinstance(sources, list) and sources, "each case requires source files")
        need(all(relative(p) and p.startswith("sources/") for p in sources), "source paths must be below sources/")
        need(len(set(sources)) == len(sources), "duplicate case source")
        need(isinstance(case["criteria"], list) and case["criteria"], "case requires private criteria")
        criterion_ids = set()
        for criterion in case["criteria"]:
            keys(criterion, ("id", "expected"), "criterion")
            need(slug(criterion["id"]) and criterion["id"] not in criterion_ids, "criterion IDs must be unique slugs")
            need(nonempty(criterion["expected"]), "criterion expectation is empty")
            criterion_ids.add(criterion["id"])
    return config


def timestamp():
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    need(load_json(path) == value, "JSON readback mismatch")


def new_directory(path):
    need(not path.exists() and not path.is_symlink(), "output directory already exists")
    path.mkdir(parents=True, exist_ok=False)


def inventory(root):
    result = {}
    for prefix in ("public", "private", "tooling"):
        directory = root / prefix
        need(directory.is_dir() and not directory.is_symlink(), "missing or symbolic frozen directory")
        for path in directory.rglob("*"):
            need(not path.is_symlink(), "symbolic frozen file")
            if not path.is_dir():
                name = path.relative_to(root).as_posix()
                result[name] = file_hash(safe_file(root, name))
    return dict(sorted(result.items()))


def public_case(config, case):
    return {
        "schema_version": CASES,
        "source_kind": config["source_kind"],
        "scope_notes": config["scope_notes"],
        **{k: case[k] for k in ("case_id", "package", "prompt", "sources")},
    }


def prepare_suite(root, output, cases_path=DEFAULT_CASES):
    root, output = Path(root).resolve(), Path(output)
    need(not output.exists() and not output.is_symlink(), "output directory already exists")
    config_file = safe_file(root, cases_path)
    config_bytes = config_file.read_bytes()
    config = case_contract(load_json(config_file))
    source_root = config_file.parent
    copies, packages, case_sources = {}, {}, {}
    for case in config["cases"]:
        cid, package = case["case_id"], case["package"]
        safe_file(root, package + "/SKILL.md")
        if package not in packages:
            packages[package] = package_snapshot(root / package)
        snapshot = packages[package]
        for name in snapshot["files"]:
            if operational(name):
                copies[f"public/{cid}/package/{name}"] = safe_file(root / package, name).read_bytes()
        case_sources[cid] = {}
        for name in case["sources"]:
            content = safe_file(source_root, name).read_bytes()
            need(bool(content), "source file is empty")
            copies[f"public/{cid}/{name}"] = content
            case_sources[cid][name] = file_hash(safe_file(source_root, name))
    for name in TOOL_NAMES:
        copies["tooling/" + name] = safe_file(Path(__file__).resolve().parent, name).read_bytes()
    new_directory(output)
    for name, content in copies.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(content)
        need(target.read_bytes() == content, "copy readback mismatch")
    for case in config["cases"]:
        write_json(output / "public" / case["case_id"] / "case.json", public_case(config, case))
    write_json(output / "private/rubrics.json", config)
    suite = {
        "schema_version": SCHEMA,
        "created_at": timestamp(),
        "configuration_path": cases_path,
        "configuration_sha256": stable_hash(config),
        "packages": packages,
        "case_ids": [c["case_id"] for c in config["cases"]],
        "source_files": case_sources,
        "frozen_files": inventory(output),
        "limitations": LIMITATIONS,
    }
    suite["suite_sha256"] = stable_hash(suite)
    write_json(output / "suite.json", suite)
    need(config_file.read_bytes() == config_bytes, "case configuration changed during preparation")
    for package, snapshot in packages.items():
        need(package_snapshot(root / package) == snapshot, "package changed during preparation")
    for case in config["cases"]:
        for name in case["sources"]:
            need(file_hash(safe_file(source_root, name)) == case_sources[case["case_id"]][name], "source changed during preparation")
    validate_suite(output)
    return suite


def validate_suite(path, *, require_current_tooling=True):
    path = Path(path)
    need(path.is_dir() and not path.is_symlink(), "suite must be a real directory")
    suite = load_json(safe_file(path, "suite.json"))
    keys(suite, ("schema_version", "created_at", "configuration_path", "configuration_sha256", "packages", "case_ids", "source_files", "frozen_files", "limitations", "suite_sha256"), "suite")
    need(suite["schema_version"] == SCHEMA and suite["limitations"] == LIMITATIONS, "unsupported suite contract")
    need(relative(suite["configuration_path"]), "invalid configuration path")
    need(isinstance(suite["created_at"], str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", suite["created_at"]), "invalid suite UTC date")
    datetime.fromisoformat(suite["created_at"])
    need(suite["suite_sha256"] == stable_hash({k: v for k, v in suite.items() if k != "suite_sha256"}), "suite seal mismatch")
    need(suite["frozen_files"] == inventory(path), "frozen inventory changed")
    config = case_contract(load_json(safe_file(path, "private/rubrics.json")))
    need(stable_hash(config) == suite["configuration_sha256"], "configuration seal mismatch")
    need(suite["case_ids"] == [c["case_id"] for c in config["cases"]], "case inventory mismatch")
    need(isinstance(suite["packages"], dict) and set(suite["packages"]) == {c["package"] for c in config["cases"]}, "package inventory mismatch")
    need(isinstance(suite["source_files"], dict) and set(suite["source_files"]) == set(suite["case_ids"]), "source case inventory mismatch")
    expected_files = {"private/rubrics.json"}
    for name in TOOL_NAMES:
        frozen = "tooling/" + name
        expected_files.add(frozen)
        if require_current_tooling:
            need(file_hash(safe_file(path, frozen)) == file_hash(safe_file(Path(__file__).resolve().parent, name)), "running tool differs from prepared implementation")
    for case in config["cases"]:
        cid, package = case["case_id"], case["package"]
        snapshot = suite["packages"][package]
        keys(snapshot, ("content_sha256", "files"), "package snapshot")
        files = snapshot["files"]
        need(isinstance(files, dict) and "SKILL.md" in files, "package lacks SKILL.md")
        need(all(relative(k) and digest(v) for k, v in files.items()), "invalid package file inventory")
        need(snapshot["content_sha256"] == stable_hash(files), "package seal mismatch")
        for name, checksum in files.items():
            if operational(name):
                copied = f"public/{cid}/package/{name}"
                expected_files.add(copied)
                need(file_hash(safe_file(path, copied)) == checksum, "package copy changed")
        sources = suite["source_files"][cid]
        need(isinstance(sources, dict) and set(sources) == set(case["sources"]), "source inventory mismatch")
        for name, checksum in sources.items():
            copied = f"public/{cid}/{name}"
            expected_files.add(copied)
            need(digest(checksum) and file_hash(safe_file(path, copied)) == checksum, "source copy changed")
        public = f"public/{cid}/case.json"
        expected_files.add(public)
        need(load_json(safe_file(path, public)) == public_case(config, case), "public prompt differs from frozen configuration")
    need(set(suite["frozen_files"]) == expected_files, "unexpected frozen files")
    return suite


def record_index(packet, schema, fields, case_ids, suite_sha256):
    keys(packet, ("schema_version", "suite_sha256", "records"), "record packet")
    need(packet["schema_version"] == schema and isinstance(packet["records"], list), "invalid record schema")
    need(packet["suite_sha256"] == suite_sha256, "record packet suite binding mismatch")
    result = {}
    for record in packet["records"]:
        keys(record, fields, "record")
        cid = record["case_id"]
        need(isinstance(cid, str) and cid in case_ids and cid not in result, "unknown or duplicate case record")
        result[cid] = record
    return result


class PreparedFileContext:
    """One quiescent-files identity snapshot per assessment; never cache file contents."""

    def __init__(self, root, frozen):
        self.root, self.frozen = Path(root), frozen
        self.frozen_seal = stable_hash(frozen)
        self.prepared = self._prepared_identities()
        self.reserved_identities = set(self.prepared.values())
        self.artifacts = {}

    def _prepared_identities(self):
        return {name: self.identity(safe_file(self.root, name)) for name in (*self.frozen, "suite.json")}

    @staticmethod
    def identity(path):
        info = path.stat()
        return info.st_dev, info.st_ino

    def check(self, root, frozen, name, path):
        need(Path(root) == self.root and frozen is self.frozen, "prepared context belongs to another assessment")
        identity = self.identity(path)
        need(identity not in self.reserved_identities, "artifact aliases prepared file")
        need(name not in self.artifacts or self.artifacts[name] == identity, "artifact identity changed during summary")
        self.artifacts[name] = identity

    def recheck(self):
        need(stable_hash(self.frozen) == self.frozen_seal, "prepared inventory changed during summary")
        need(self._prepared_identities() == self.prepared, "prepared file identity changed during summary")
        for name, identity in self.artifacts.items():
            need(self.identity(safe_file(self.root, name)) == identity, "artifact identity changed during summary")


class AssessmentTools:
    """Retain the assessment implementation separately from the frozen trial sources."""

    def __init__(self, names, source_directory=None):
        self.root = Path(source_directory) if source_directory is not None else Path(__file__).resolve().parent
        self.sources = {name: safe_file(self.root, name).read_bytes() for name in names}
        self.hashes = {name: hashlib.sha256(data).hexdigest() for name, data in self.sources.items()}
        self.recheck()

    def recheck(self):
        for name, checksum in self.hashes.items():
            need(file_hash(safe_file(self.root, name)) == checksum, "assessment tool source changed during summary")

    def provenance(self, suite):
        frozen = {name: suite["frozen_files"]["tooling/" + name] for name in self.sources}
        equal = {name: frozen[name] == self.hashes[name] for name in self.sources}
        return {"schema_version": "asset-management-assessment-tooling/1.0", "source_directory": str(self.root),
                "frozen_sources": {"tooling/" + name: value for name, value in frozen.items()},
                "assessment_sources": {"assessment-tooling/" + name: value for name, value in self.hashes.items()},
                "matches_frozen_by_file": equal, "all_sources_match_frozen": all(equal.values())}

    def retain(self, output):
        self.recheck()
        folder = Path(output) / "assessment-tooling"
        folder.mkdir()
        for name, data in self.sources.items():
            with (folder / name).open("xb") as stream:
                stream.write(data)
            need(file_hash(safe_file(folder, name)) == self.hashes[name], "assessment tool copy differs")
        self.recheck()


def artifact(root, reference, frozen, prepared=None):
    keys(reference, ("path", "sha256"), "artifact reference")
    need(relative(reference["path"]) and digest(reference["sha256"]), "invalid artifact reference")
    name = reference["path"]
    need(name.split("/")[0] not in {"public", "private", "tooling"} and name != "suite.json", "artifact cannot reuse prepared files")
    path = safe_file(root, name)
    context = prepared if prepared is not None else PreparedFileContext(root, frozen)
    context.check(root, frozen, name, path)
    need(file_hash(path) == reference["sha256"], "artifact digest mismatch")
    value = path.read_text(encoding="utf-8")
    need(nonempty(value), "empty execution artifact")
    return value


def judgment(value, response, label):
    need(isinstance(value["outcome"], str) and value["outcome"] in OUTCOMES, label + " outcome invalid")
    need(nonempty(value["rationale"]) and nonempty(value["quote"]) and value["quote"] in response, label + " needs rationale and exact response quote")


def execution_record(root, generation, frozen, suite_sha256, prepared=None):
    context = prepared if prepared is not None else PreparedFileContext(root, frozen)
    reference = generation["execution_evidence"]
    artifact(root, reference, frozen, context)
    execution = load_json(safe_file(root, reference["path"]))
    keys(execution, ("schema_version", "suite_sha256", "case_id", "generator_id", "model_identity", "notes", "artifacts"), "execution record")
    need(execution["schema_version"] == EXECUTION, "unsupported execution schema")
    need(execution["suite_sha256"] == suite_sha256, "execution suite binding mismatch")
    need(all(execution[k] == generation[k] for k in ("case_id", "generator_id", "model_identity")), "execution generation binding mismatch")
    need(nonempty(execution["notes"]) and isinstance(execution["artifacts"], list), "execution notes/artifacts required")
    reserved = {generation["response"]["path"], reference["path"]}
    identities = set()
    for name in reserved:
        info = safe_file(root, name).stat()
        need((info.st_dev, info.st_ino) not in identities, "execution and response alias one file")
        identities.add((info.st_dev, info.st_ino))
    bound = {}
    for item in execution["artifacts"]:
        artifact(root, item, frozen, context)
        name = item["path"]
        need(name not in reserved and name not in bound, "duplicate or reused execution artifact")
        info = safe_file(root, name).stat()
        need((info.st_dev, info.st_ino) not in identities, "execution artifacts alias another evidence file")
        identities.add((info.st_dev, info.st_ino))
        bound[name] = item["sha256"]
    return bound


def summarize_suite(suite_path, generations, reviews, output):
    suite_path, output = Path(suite_path), Path(output)
    need(not output.exists() and not output.is_symlink(), "output directory already exists")
    assessment = AssessmentTools(TOOL_NAMES)
    suite = validate_suite(suite_path, require_current_tooling=False)
    prepared = PreparedFileContext(suite_path, suite["frozen_files"])
    generated = record_index(generations, GENERATIONS, ("case_id", "generator_id", "response", "execution_evidence", "model_identity"), suite["case_ids"], suite["suite_sha256"])
    reviewed = record_index(reviews, REVIEWS, ("case_id", "generator_id", "reviewer_id", "generation_sha256", "response_sha256", "outcome", "rationale", "quote", "criteria"), suite["case_ids"], suite["suite_sha256"])
    need(set(reviewed) <= set(generated), "review has no generation")
    cases = load_json(safe_file(suite_path, "private/rubrics.json"))["cases"]
    rows, evidence_files, evidence_identities = [], {}, set()
    for case in cases:
        cid = case["case_id"]
        row = {"case_id": cid, "package": case["package"], "status": "missing", "generation": None, "review": None}
        if cid in generated:
            generation = generated[cid]
            need(identifier(generation["generator_id"]), "invalid generator identity")
            need(generation["model_identity"] is None or nonempty(generation["model_identity"]), "model identity must be text or null")
            response = artifact(suite_path, generation["response"], suite["frozen_files"], prepared)
            need(generation["response"]["path"] != generation["execution_evidence"]["path"], "response and execution evidence must be distinct")
            bound = execution_record(suite_path, generation, suite["frozen_files"], suite["suite_sha256"], prepared)
            bound.update({generation[field]["path"]: generation[field]["sha256"] for field in ("response", "execution_evidence")})
            for name, checksum in bound.items():
                need(name not in evidence_files, "evidence file reused across cases")
                info = safe_file(suite_path, name).stat()
                identity = (info.st_dev, info.st_ino)
                need(identity not in evidence_identities, "evidence file alias reused across cases")
                evidence_identities.add(identity)
                evidence_files[name] = checksum
            row.update(status="unreviewed", generation=generation)
            if cid in reviewed:
                review = reviewed[cid]
                need(review["generator_id"] == generation["generator_id"] and review["response_sha256"] == generation["response"]["sha256"] and review["generation_sha256"] == stable_hash(generation), "review generation binding mismatch")
                need(identifier(review["reviewer_id"]) and review["reviewer_id"] != generation["generator_id"], "reviewer must differ from generator")
                judgment(review, response, "review")
                need(isinstance(review["criteria"], list), "criterion reviews must be an array")
                criteria = {}
                for item in review["criteria"]:
                    keys(item, ("id", "outcome", "rationale", "quote"), "criterion review")
                    need(slug(item["id"]) and item["id"] not in criteria, "duplicate or invalid criterion review")
                    judgment(item, response, "criterion")
                    criteria[item["id"]] = item
                need(set(criteria) == {c["id"] for c in case["criteria"]}, "criterion coverage mismatch")
                outcomes = {c["outcome"] for c in criteria.values()}
                overall = "fail" if "fail" in outcomes else "not-assessed" if "not-assessed" in outcomes else "pass"
                need(review["outcome"] == overall, "overall review contradicts criterion outcomes")
                row.update(status=overall, review=review)
        rows.append(row)
    count = Counter(row["status"] for row in rows)
    summary = {
        "schema_version": "asset-management-behavioral-summary/1.1",
        "created_at": timestamp(),
        "suite_sha256": suite["suite_sha256"],
        "case_count": len(rows),
        "cases": rows,
        "counts": {s: count[s] for s in ("missing", "unreviewed", "pass", "fail", "not-assessed")},
        "generations_sha256": stable_hash(generations),
        "reviews_sha256": stable_hash(reviews),
        "evidence_files": dict(sorted(evidence_files.items())),
        "reviewer_judgments": "supplied-unverified",
        "execution_authentication": "not-performed",
        "source_authentication": "synthetic-only",
        "skill_uplift": "not-assessed",
        "institution_acceptance": "not-established",
        "deployment_authorized": False,
        "action_taken": False,
        "limitations": LIMITATIONS,
        "assessment_tooling": assessment.provenance(suite),
    }
    summary["summary_sha256"] = stable_hash(summary)
    need(validate_suite(suite_path, require_current_tooling=False) == suite, "suite changed during summary")
    for generation in generated.values():
        for field in ("response", "execution_evidence"):
            artifact(suite_path, generation[field], suite["frozen_files"], prepared)
        execution_record(suite_path, generation, suite["frozen_files"], suite["suite_sha256"], prepared)
    prepared.recheck()
    assessment.recheck()
    new_directory(output)
    assessment.retain(output)
    write_json(output / "summary.json", summary)
    write_json(output / "generations.json", generations)
    write_json(output / "reviews.json", reviews)
    report = render_report(summary)
    with (output / "report.md").open("x", encoding="utf-8") as stream:
        stream.write(report)
    need((output / "report.md").read_text(encoding="utf-8") == report, "report readback mismatch")
    assessment.recheck()
    return summary


def render_report(summary):
    def literal(value):
        return html.escape(str(value)).replace("|", "\\|").replace("\n", " ")

    lines = ["# Asset Management source-grounded behavioral evidence", "", "Synthetic sources only. Attributed reviewer judgments are unverified; institutional acceptance and skill uplift are not established.", "", "| State | Cases |", "| --- | --- |"]
    lines += [f"| {state} | {count} |" for state, count in summary["counts"].items()]
    if "assessment_tooling" in summary:
        lines += ["", "Assessment implementation matches all frozen trial sources: " + str(summary["assessment_tooling"]["all_sources_match_frozen"]).lower() + ". Current assessment sources and hashes are retained separately in assessment-tooling/ and summary.json."]
    for row in summary["cases"]:
        lines += ["", "## " + literal(row["case_id"]), "", "Recorded state: " + literal(row["status"]) + ".", ""]
        if row["generation"]:
            generation = row["generation"]
            lines += ["Generator assertion: " + literal(generation["generator_id"]) + "; model identity: " + literal(generation["model_identity"] or "unknown") + ".", ""]
            for field in ("response", "execution_evidence"):
                ref = generation[field]
                lines += [literal(field) + ": " + literal(ref["path"]) + "; SHA-256 " + literal(ref["sha256"]) + ".", ""]
        if row["review"]:
            review = row["review"]
            lines += ["Reviewer assertion: " + literal(review["reviewer_id"]) + ".", "", "Rationale: " + literal(review["rationale"]), "", "Response excerpt: " + literal(review["quote"]), ""]
            for criterion in review["criteria"]:
                lines += ["- " + literal(criterion["id"]) + ": " + literal(criterion["outcome"]) + ". " + literal(criterion["rationale"]) + " Excerpt: " + literal(criterion["quote"])]
    lines += ["", "## Limitations", ""] + ["- " + item for item in LIMITATIONS] + [""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--root", type=Path, default=ROOT)
    prepare.add_argument("--cases", default=DEFAULT_CASES)
    prepare.add_argument("--output-directory", type=Path, required=True)
    summarize = commands.add_parser("summarize")
    summarize.add_argument("--suite", type=Path, required=True)
    summarize.add_argument("--generations", type=Path, required=True)
    summarize.add_argument("--reviews", type=Path, required=True)
    summarize.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            result = prepare_suite(args.root, args.output_directory, args.cases)
            print(f"Prepared {len(result['case_ids'])} synthetic-source cases; no model run performed.")
        else:
            result = summarize_suite(args.suite, load_json(args.generations), load_json(args.reviews), args.output_directory)
            print(f"Recorded {result['case_count']} cases: {result['counts']}; acceptance not established.")
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
