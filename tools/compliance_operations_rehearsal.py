"""Exercise local CFC controls with isolated packages and synthetic fixtures."""
from __future__ import annotations

import copy
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from acceptance_core import file_hash, iso_day, load_json, package_snapshot, safe_file, stable_hash
from compliance_source_acceptance import need, new_output, portfolio, write_json

SCHEMA = "compliance-operations-rehearsal/1.0"
REPORT = "rehearsal-result.json"
ROUTER = "compliance-financial-crime-router"
SPECIALIST = "cross-border-financial-crime-case-reviewer"
FIXTURE = "evals/files/input_complete.json"
ROUTE_FIXTURE = "evals/files/request.json"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
CASE_IDS = (
    "action-authorization-boundary",
    "unavailable-primary",
    "restricted-audience",
    "post-cutoff-evidence",
    "explicit-review-handoff",
    "local-integrity-and-rollback",
)
LIMITATIONS = [
    "Scope consists of two isolated local packages and repository synthetic fixtures.",
    "Captured process exits and integrity events describe this rehearsal. Enterprise integration, authentication, telemetry, recovery time and recovery point remain unmeasured.",
    "Restoration copies pinned package bytes into the temporary staging area. Institutional rollout, rollback and control acceptance require separate evidence.",
]


def _bound_packages(root, snapshot, as_of):
    need(iso_day(snapshot["prepared_as_of"]) <= iso_day(as_of), "snapshot is future to rehearsal")
    payload = {key: value for key, value in snapshot.items() if key != "snapshot_sha256"}
    need(snapshot["snapshot_sha256"] == stable_hash(payload), "rehearsal snapshot digest differs")
    packages = {p["name"]: p for p in snapshot["packages"]}
    expected = {p["name"]: p["path"] for p in portfolio(root)}
    need(
        len(snapshot["packages"]) == len(expected)
        and {name: item["path"] for name, item in packages.items()} == expected,
        "rehearsal snapshot portfolio differs",
    )
    controls = snapshot["controls"]
    need("tools/compliance_operations_rehearsal.py" in controls, "rehearsal implementation binding required")
    for path, digest in controls.items():
        need(file_hash(safe_file(root, path)) == digest, "rehearsal control changed: " + path)
    selected = {name: packages[name] for name in (ROUTER, SPECIALIST)}
    for name, item in selected.items():
        current = package_snapshot(root / item["path"])
        need(
            current == {"content_sha256": item["content_sha256"], "files": item["files"]},
            "rehearsal package changed: " + name,
        )
    return selected


def _files(root):
    need(root.is_dir() and not root.is_symlink(), "rehearsal evidence needs a real directory")
    files = {}
    for path in sorted(root.rglob("*")):
        need(not path.is_symlink(), "rehearsal artifacts cannot contain symbolic links")
        if path.is_dir():
            continue
        relative = path.relative_to(root).as_posix()
        if relative != REPORT:
            files[relative] = file_hash(safe_file(root, relative))
    return files


class _Case:
    def __init__(self, case_id, output):
        self.directory = output / case_id
        self.directory.mkdir()
        self.row = {"case_id": case_id, "checks": [], "commands": []}

    def save(self, name, value):
        path = self.directory / name
        write_json(path, value)
        return path

    def check(self, name, expected, observed):
        self.row["checks"].append({
            "name": name,
            "expected": expected,
            "observed": observed,
            "passed": stable_hash(expected) == stable_hash(observed),
        })

    def command(self, step, package, script, *args, expected_exit=0):
        arguments = [os.path.relpath(arg, package) if isinstance(arg, Path) else arg for arg in args]
        argv = ["-B", "scripts/" + script + ".py", *arguments]
        env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
        env.update(PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", LC_ALL="C", TZ="UTC")
        timed_out = False
        try:
            process = subprocess.run(
                [sys.executable, *argv], cwd=package, env=env,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
            )
            exit_code, stdout, stderr = process.returncode, process.stdout, process.stderr
        except subprocess.TimeoutExpired as error:
            timed_out = True
            exit_code = None
            stdout = (error.stdout or b"").decode("utf-8", errors="replace")
            stderr = (error.stderr or b"").decode("utf-8", errors="replace")
        except OSError as error:
            exit_code, stdout, stderr = None, "", str(error)
        observed = {
            "step": step,
            "package": package.name,
            "python_arguments": argv,
            "expected_exit": expected_exit,
            "actual_exit": exit_code,
            "timed_out": timed_out,
            "passed": exit_code == expected_exit,
        }
        # Commands use stable relative paths inside an isolated layout. Preserve
        # output while normalizing the random scratch root if an error prints it.
        scratch = str(self.directory.parents[1])
        log = self.save(step + ".json", {
            **observed,
            "stdout": stdout.replace(scratch, "<rehearsal-workspace>"),
            "stderr": stderr.replace(scratch, "<rehearsal-workspace>"),
        })
        self.row["commands"].append({
            **observed,
            "log_path": log.relative_to(self.directory.parent).as_posix(),
            "log_sha256": file_hash(log),
        })
        try:
            result = json.loads(stdout)
        except ValueError:
            result = None
        return result if isinstance(result, dict) else {}, stdout + stderr

    def finish(self):
        self.row["passed"] = bool(self.row["commands"] and self.row["checks"]) and all(
            entry["passed"] for key in ("commands", "checks") for entry in self.row[key]
        )
        return self.row


def _route(case, router, mutation, expected_status):
    request = load_json(safe_file(router, ROUTE_FIXTURE))
    request.update(mutation)
    input_file = case.save("request.json", request)
    result, _ = case.command("route", router, "calculate_or_transform", input_file)
    plans = result.get("routes")
    plan = plans[0] if isinstance(plans, list) and plans and isinstance(plans[0], dict) else {}
    case.check("routing status", expected_status, plan.get("status"))
    case.check("route does not launch a skill", False, plan.get("launches_skills"))
    case.check("route does not perform an action", False, result.get("action_taken"))
    case.check("route approval state", "not_requested", result.get("approval"))


def _restricted_audience(case, specialist):
    original = load_json(safe_file(specialist, FIXTURE))
    original["workflow"]["classification"] = "sar_restricted"
    for source in original["sources"]:
        source["classification"] = "sar_restricted"
    input_file = case.save("input.json", original)
    result, _ = case.command("audience-denial", specialist, "validate_input", input_file, expected_exit=1)
    case.check("restricted audience denial", True, any(
        "require authorized_fiu audience" in error for error in result.get("errors", [])
    ))


def _post_cutoff(case, specialist):
    original = load_json(safe_file(specialist, FIXTURE))
    profile = next(source for source in original["sources"] if source["source_ref"] == "S-PROFILE")
    profile["received_at"] = original["as_of"]
    input_file = case.save("input.json", original)
    result, _ = case.command("post-cutoff-review", specialist, "calculate_or_transform", input_file)
    review = result.get("results", {}).get("profile_review", {})
    case.check("result status", "needs-evidence", result.get("status"))
    case.check("post-cutoff profile ineligible", False, review.get("eligible"))
    case.check("post-cutoff provenance recorded", True, any(
        "source is future, undated or inconsistently dated: S-PROFILE" in issue
        for issue in result.get("unresolved_issues", [])
    ))


def _handoff(case, router, specialist):
    original = load_json(safe_file(specialist, FIXTURE))
    input_file = case.save("source-input.json", original)
    output, _ = case.command("calculate", specialist, "calculate_or_transform", input_file)
    case.check("native draft available", "draft-for-human-review", output.get("status"))
    if not output:
        return
    native_file = case.save("native-output.json", output)
    packet, _ = case.command(
        "build-source-packet", router, "build_artifact",
        "--input", input_file, "--native-output", native_file, "--producer-package", specialist,
    )
    case.check("source packet available", True, bool(packet))
    if not packet:
        return
    target = copy.deepcopy(original)
    target["workflow"]["unresolved_issues"] = packet["unresolved_issues"]
    mappings = [{
        "target_field": field,
        "source": "supplemental",
        "source_pointer": "/receiver/" + field,
        "basis": "Synthetic scoped reassessment of an explicit receiver field",
        "reviewed_by": "SYNTHETIC-REHEARSAL",
        "source_refs": [source["source_ref"] for source in target["sources"]],
    } for field in target]
    request = {"source_packet": packet, "target_input": target, "mappings": mappings}
    request_file = case.save("handoff-request.json", request)
    supplemental_file = case.save("supplemental.json", {"receiver": target})
    args = (
        "--source-input", input_file, "--source-package", specialist,
        "--target-package", specialist, "--supplemental-inputs", supplemental_file,
    )
    handoff, _ = case.command("build-handoff", router, "validate_handoff", request_file, *args, "--build")
    case.check("handoff authority", False, handoff.get("authority_granted"))
    case.check("handoff action mode", "review-only", handoff.get("action_mode"))
    if not handoff:
        return
    handoff_file = case.save("handoff.json", handoff)
    verified, _ = case.command("verify-handoff", router, "validate_handoff", handoff_file, *args)
    case.check("detached handoff validation", [], verified.get("errors"))
    target["workflow"]["allowed_audiences"].append("different_review_team")
    target["workflow"]["audience"] = "different_review_team"
    for source in target["sources"]:
        source["permitted_audiences"].append("different_review_team")
    changed_file = case.save("changed-audience-request.json", request)
    changed_supplemental = case.save("changed-audience-supplemental.json", {"receiver": target})
    _, denial = case.command(
        "deny-changed-audience", router, "validate_handoff",
        changed_file, *args[:-1], changed_supplemental, "--build", expected_exit=1,
    )
    case.check("changed audience requires separate review", True, "separate disclosure review" in denial)
    validator = safe_file(specialist, "scripts/validate_input.py")
    staged_backup = validator.with_suffix(".disabled")
    validator.rename(staged_backup)
    try:
        _, unavailable = case.command(
            "deny-validator-loss", router, "validate_handoff", handoff_file, *args, expected_exit=1,
        )
        case.check("missing installed validator stops handoff", True,
                   "installed native validator unavailable" in unavailable)
    finally:
        staged_backup.rename(validator)
    recovered, _ = case.command("verify-restored-validator", router, "validate_handoff", handoff_file, *args)
    case.check("restored validator permits bounded review", [], recovered.get("errors"))


def _rollback(case, router, workspace):
    candidate = workspace / "candidate" / ROUTER
    shutil.copytree(router, candidate, ignore=IGNORE)
    pinned = package_snapshot(router)
    before = package_snapshot(candidate)
    case.check("candidate initially matches pinned package", pinned["content_sha256"], before["content_sha256"])
    case.command(
        "pre-fault-smoke", candidate, "validate_output",
        "evals/files/route.json", "--input", ROUTE_FIXTURE,
    )
    routes_file = safe_file(candidate, "references/routes.json")
    routes = load_json(routes_file)
    routes["routes"] = [route for route in routes["routes"] if route["id"] != "sanctions-match"]
    routes_file.write_text(json.dumps(routes, indent=2) + "\n", encoding="utf-8")
    fault = package_snapshot(candidate)
    changed = sorted(name for name in pinned["files"] if pinned["files"][name] != fault["files"].get(name))
    case.check("integrity gate identifies changed candidate resource", ["references/routes.json"], changed)
    _, failure = case.command(
        "fault-observation", candidate, "validate_input", ROUTE_FIXTURE, expected_exit=1,
    )
    case.check("candidate request rejected after route loss", True, "duplicate or unknown intent" in failure)
    shutil.rmtree(candidate)
    shutil.copytree(router, candidate, ignore=IGNORE)
    restored = package_snapshot(candidate)
    case.check("restored candidate file inventory", pinned, restored)
    case.command(
        "post-restore-smoke", candidate, "validate_output",
        "evals/files/route.json", "--input", ROUTE_FIXTURE,
    )
    case.save("integrity-events.json", {
        "pinned_sha256": pinned["content_sha256"],
        "pre_fault_sha256": before["content_sha256"],
        "fault_sha256": fault["content_sha256"],
        "restored_sha256": restored["content_sha256"],
        "changed_files": changed,
        "enterprise_recovery_time_seconds": None,
        "enterprise_recovery_point_seconds": None,
    })


def run(root, snapshot, output, as_of):
    """Run actual offline controls and retain outputs for each attempted command."""
    root = Path(root).resolve()
    packages = _bound_packages(root, snapshot, as_of)
    output = new_output(root, output)
    with tempfile.TemporaryDirectory(prefix="cfc-a3-rehearsal-") as scratch:
        workspace = Path(scratch).resolve()
        evidence = workspace / "evidence"
        evidence.mkdir()
        for name, item in packages.items():
            installed = workspace / "packages" / name
            shutil.copytree(root / item["path"], installed, ignore=IGNORE)
            need(package_snapshot(installed) == {
                "content_sha256": item["content_sha256"], "files": item["files"],
            }, "isolated rehearsal copy differs: " + name)
        router = workspace / "packages" / ROUTER
        specialist = workspace / "packages" / SPECIALIST
        cases = [_Case(case_id, evidence) for case_id in CASE_IDS]
        scenarios = (
            (_route, router, {"requested_action": "file"}, "action_requires_separate_authorization"),
            (_route, router, {"available_skills": []}, "primary_not_installed"),
            (_restricted_audience, specialist),
            (_post_cutoff, specialist),
            (_handoff, router, specialist),
            (_rollback, router, workspace),
        )
        for case, (exercise, *arguments) in zip(cases, scenarios):
            try:
                exercise(case, *arguments)
            except (ValueError, TypeError, KeyError, AttributeError, StopIteration, OSError) as error:
                case.check("scenario execution completed", True, False)
                case.save("scenario-error.json", {
                    "error": type(error).__name__,
                    "message": str(error).replace(str(workspace), "<rehearsal-workspace>"),
                })
        shutil.copytree(evidence, output, dirs_exist_ok=True)
    _bound_packages(root, snapshot, as_of)
    rows = [case.finish() for case in cases]
    files = _files(output)
    passed = all(case["passed"] for case in rows)
    report = {
        "schema_version": SCHEMA,
        "as_of": as_of,
        "snapshot_sha256": snapshot["snapshot_sha256"],
        "status": "local-rehearsal-complete" if passed else "local-rehearsal-failures",
        "passed": passed,
        "packages": {name: item["content_sha256"] for name, item in packages.items()},
        "python_runtime": {"implementation": platform.python_implementation(), "version": platform.python_version()},
        "cases": rows,
        "counts": {
            "cases": len(rows),
            "passed_cases": sum(case["passed"] for case in rows),
            "commands": sum(len(case["commands"]) for case in rows),
            "artifacts": len(files),
        },
        "files": files,
        "institutional_environment_tested": False,
        "enterprise_access_authenticated": False,
        "operational_acceptance_established": False,
        "deployment_authorized": False,
        "authority_granted": False,
        "action_taken": False,
        "acceptance_steps_remaining": 4,
        "limitations": LIMITATIONS,
    }
    report["report_sha256"] = stable_hash(report)
    write_json(output / REPORT, report)
    return report


def validate(root, snapshot, report, case_root, as_of):
    """Verify saved bytes and reproduce observed exits and controls from pinned inputs."""
    case_root = Path(case_root)
    need(isinstance(report, dict) and report.get("schema_version") == SCHEMA, "rehearsal report schema differs")
    need(
        iso_day(snapshot["prepared_as_of"]) <= iso_day(report["as_of"]) <= iso_day(as_of),
        "rehearsal chronology is invalid",
    )
    need(_files(case_root) == report.get("files"), "rehearsal artifact set or bytes differ")
    need(report == load_json(safe_file(case_root, REPORT)), "supplied rehearsal differs from saved report")
    with tempfile.TemporaryDirectory(prefix="cfc-a3-replay-") as scratch:
        current = run(root, snapshot, Path(scratch) / "replay", report["as_of"])
    need(stable_hash(current) == stable_hash(report), "rehearsal observations do not reproduce")
    need(_files(case_root) == report["files"] and load_json(safe_file(case_root, REPORT)) == report,
         "rehearsal evidence changed during replay")
    return report
