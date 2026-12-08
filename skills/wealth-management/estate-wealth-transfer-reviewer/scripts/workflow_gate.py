#!/usr/bin/env python3
"""Verify an entire local work folder and its exact named access assignments.

Semantic reviews and permissions are supplied declarations, not authenticated
authority. No delivery, account action or filesystem access grant is performed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

import audience_gate
import evidence_gate
import quality_gate

ROLES = {
    "candidate": "working-input", "sources": "working-input",
    "inventory": "diagnostic-receipt", "field_review": "diagnostic-receipt",
    "request": "working-input", "plan": "working-input",
    "draft_review": "diagnostic-receipt", "quality_receipt": "diagnostic-receipt",
    "rendered": "recipient-draft",
}


def _path(root, relative):
    if (not isinstance(relative, str) or not relative or "\\" in relative
            or Path(relative).is_absolute() or any(p in (".", "..") for p in relative.split("/"))):
        raise ValueError("File paths must be distinct normalized relative paths.")
    path = root / relative
    if path.relative_to(root).as_posix() != relative:
        raise ValueError("File path is not normalized.")
    if any(p.is_symlink() for p in [path, *path.parents] if p != root.parent):
        raise ValueError("Symlinks cannot establish a retained work-folder boundary.")
    if not path.resolve().is_relative_to(root):
        raise ValueError("File path leaves the work folder.")
    return path


def _decode(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError("duplicate JSON object key")
            out[key] = value
        return out
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
        parse_constant=lambda v: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))


def _snapshot(root):
    """Capture every regular file; hidden files and diagnostics are not exempt."""
    paths = set()
    identities = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Unretained symlink in work folder.")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError("Unsupported filesystem entry in work folder.")
        info = path.stat()
        identity = (info.st_dev, info.st_ino)
        if identity in identities:
            raise ValueError("Hard links cannot alias distinct workflow files.")
        if info.st_size > 8_000_000:
            raise ValueError("A working artifact exceeds the 8 MB review bound.")
        identities.add(identity)
        paths.add(path)
    return {path: path.read_bytes() for path in sorted(paths)}


def prepare_workflow(directory, declaration, files="files.json", manifest="manifest.json",
                     receipt="workflow-receipt.json"):
    """Prepare exact-byte controls without writing files or clearing semantics.

    The declaration is an explicit recipe, not source evidence or a review. Every
    existing file must be declared. All three output control paths must be absent.
    """
    root = Path(directory).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("A dedicated work directory is required.")
    controls = [_path(root, value) for value in (files, manifest, receipt)]
    if len(set(controls)) != 3 or any(path.exists() for path in controls):
        raise ValueError("Finalization requires three distinct new control files.")
    if any(not path.parent.is_dir() for path in controls):
        raise ValueError("Control parent directories must already exist.")
    if (not isinstance(declaration, dict)
            or set(declaration) != {"schema_version", "manifest_id", "as_of",
                                   "authorized_recipient_ids", "roles", "artifacts"}
            or declaration["schema_version"] != "wealth-workflow-declarations-v1"):
        raise ValueError("Complete workflow declarations are required.")
    roles, declarations = declaration["roles"], declaration["artifacts"]
    if (not isinstance(roles, dict) or set(roles) != set(ROLES)
            or not all(isinstance(v, str) and v for v in roles.values())
            or len(set(roles.values())) != len(ROLES)
            or not isinstance(declarations, list) or not declarations):
        raise ValueError("Every workflow role needs its own declared artifact.")
    rows, paths = {}, {}
    for row in declarations:
        if (not isinstance(row, dict)
                or set(row) != {"artifact_id", "path", "classification",
                               "authorized_recipient_ids", "source_ids", "depends_on_artifact_ids"}
                or not isinstance(row["artifact_id"], str) or not row["artifact_id"]
                or row["artifact_id"] in rows):
            raise ValueError("Artifact declarations require unique exact IDs and complete fields.")
        aid = row["artifact_id"]
        rows[aid] = row
        paths[aid] = _path(root, row["path"])
    if (not set(roles.values()) <= set(rows) or len(set(paths.values())) != len(paths)
            or set(paths.values()) & set(controls)):
        raise ValueError("Artifact declarations cannot omit roles or alias files and controls.")
    snapshot = _snapshot(root)
    if set(snapshot) != set(paths.values()):
        raise ValueError("Working-folder files and declared artifacts differ.")
    raw = {aid: snapshot[path] for aid, path in paths.items()}
    packet = _decode(raw[roles["sources"]])
    request = _decode(raw[roles["request"]])
    if not isinstance(request, dict) or request.get("as_of") != declaration["as_of"]:
        raise ValueError("Declarations and audience request must use the same review day.")
    file_map = {"schema_version": "wealth-workflow-files-v1", "roles": dict(roles),
                "files": {aid: rows[aid]["path"] for aid in sorted(rows)}}
    access_manifest = {"schema_version": "wealth-artifact-access-manifest-v1",
        "classification": "artifact-access-manifest", "manifest_id": declaration["manifest_id"],
        "as_of": declaration["as_of"], "source_packet_sha256": audience_gate.digest(packet),
        "authorized_recipient_ids": declaration["authorized_recipient_ids"],
        "artifacts": [{key: value for key, value in rows[aid].items() if key != "path"}
                      | {"content_sha256": hashlib.sha256(raw[aid]).hexdigest()} for aid in sorted(rows)]}
    # Compute access diagnostics for validation, but do not create an orphan
    # receipt. The successful final workflow receipt embeds these diagnostics.
    audience_gate.check_artifact_access(access_manifest, packet, raw)
    all_sources = {row["source_id"] for row in packet["sources"]}
    for role, classification in ROLES.items():
        row = rows[roles[role]]
        if row["classification"] != classification:
            raise ValueError("Workflow artifact has an incompatible classification.")
        if role != "rendered" and set(row["source_ids"]) != all_sources:
            raise ValueError("Workflow evidence requires every packet source dependency.")
    if (not isinstance(request.get("recipient_ids"), list)
            or not request["recipient_ids"]
            or not all(isinstance(v, str) for v in request["recipient_ids"])
            or not set(request["recipient_ids"]) <= set(rows[roles["rendered"]]["authorized_recipient_ids"])):
        raise ValueError("Recipient file access excludes its reviewed draft audience.")
    if _snapshot(root) != snapshot:
        raise ValueError("Workflow files changed during preparation.")
    return {"schema_version": "wealth-workflow-preparation-v1", "status": "prepared-unreviewed",
        "authorized_recipient_ids": sorted(declaration["authorized_recipient_ids"]),
        "control_files": dict(zip(("files", "manifest", "receipt"), (files, manifest, receipt))),
        "file_map": file_map, "access_manifest": access_manifest,
        "semantic_review_status": "not-assessed", "action_taken": False,
        "identity_and_permission_authentication": "not-established"}


def _write_new_json(path, value):
    raw = (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags, 0o600), "wb") as stream:
        stream.write(raw)


def finalize_workflow(directory, declaration, files="files.json", manifest="manifest.json",
                      receipt="workflow-receipt.json"):
    """Create two inventory controls, check, create one receipt, and read it back.

    Failure never removes or replaces partial controls. A newly written receipt
    is not a success unless the final reconstruction succeeds. This is a checked
    local snapshot, not an atomic lock, delivery, or authenticated permission.
    """
    prepared = prepare_workflow(directory, declaration, files, manifest, receipt)
    root = Path(directory).resolve(strict=True)
    _write_new_json(_path(root, files), prepared["file_map"])
    _write_new_json(_path(root, manifest), prepared["access_manifest"])
    result = check_workflow(root, files, manifest, receipt)
    _write_new_json(_path(root, receipt), result)
    return check_workflow(root, files, manifest, receipt)


def check_workflow(directory, files="files.json", manifest="manifest.json",
                   receipt="workflow-receipt.json"):
    """Return a bound diagnostic or raise; every non-control file is inventoried.

    The three control filenames are themselves covered by the resulting receipt's
    exact authorized set. An existing final receipt must match reconstruction.
    """
    root = Path(directory).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("A dedicated work directory is required.")
    controls = [_path(root, p) for p in (files, manifest, receipt)]
    if len(set(controls)) != 3:
        raise ValueError("Control file paths must differ.")
    if any(path.stat().st_size > 8_000_000 for path in controls if path.exists()):
        raise ValueError("Control file exceeds the 8 MB review bound.")
    control_raw = [p.read_bytes() for p in controls[:2]]
    file_map, access_manifest = [_decode(raw) for raw in control_raw]
    if (not isinstance(file_map, dict)
            or set(file_map) != {"schema_version", "roles", "files"}
            or file_map["schema_version"] != "wealth-workflow-files-v1"):
        raise ValueError("File map requires schema, roles and complete files mapping.")
    roles, paths = file_map["roles"], file_map["files"]
    if (not isinstance(roles, dict) or set(roles) != set(ROLES)
            or not all(isinstance(v, str) for v in roles.values())
            or len(set(roles.values())) != len(ROLES)
            or not isinstance(paths, dict) or not paths
            or not all(isinstance(k, str) and k for k in paths)
            or not set(roles.values()) <= set(paths)):
        raise ValueError("Every workflow role needs its own declared artifact.")
    resolved = {key: _path(root, value) for key, value in paths.items()}
    if len(set(resolved.values())) != len(resolved) or set(resolved.values()) & set(controls):
        raise ValueError("Artifacts cannot alias one another or control files.")
    # Scan all files, including hidden notes and binaries. There is no extension
    # allowlist that could conceal an unassigned supporting artifact.
    observed = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Unretained symlink in work folder.")
        if path.is_file():
            observed.add(path)
        elif not path.is_dir():
            raise ValueError("Unsupported filesystem entry in work folder.")
    if observed - set(controls) != set(resolved.values()):
        raise ValueError("Working-folder files and declared artifacts differ.")
    identities = [(p.stat().st_dev, p.stat().st_ino) for p in observed]
    if len(set(identities)) != len(identities):
        raise ValueError("Hard links cannot alias distinct workflow files.")
    if any(path.stat().st_size > 8_000_000 for path in resolved.values()):
        raise ValueError("A working artifact exceeds the 8 MB review bound.")
    raw = {key: path.read_bytes() for key, path in resolved.items()}
    values = {role: _decode(raw[aid]) for role, aid in roles.items() if role != "rendered"}
    packet, request = values["sources"], values["request"]
    if access_manifest.get("as_of") != request.get("as_of"):
        raise ValueError("Manifest and audience request must use the same review day.")
    access = audience_gate.check_artifact_access(access_manifest, packet, raw)
    rows = {row["artifact_id"]: row for row in access_manifest["artifacts"]}
    all_sources = {row["source_id"] for row in packet["sources"]}
    for role, classification in ROLES.items():
        row = rows[roles[role]]
        if row["classification"] != classification:
            raise ValueError("Workflow artifact has an incompatible classification.")
        # The non-recipient workflow files bind or can contain the full candidate,
        # packet or content plan. Never infer that a clean memo narrows their scope.
        if role != "rendered" and set(row["source_ids"]) != all_sources:
            raise ValueError("Workflow evidence requires every packet source dependency.")
    rendered = rows[roles["rendered"]]
    if not set(request["recipient_ids"]) <= set(rendered["authorized_recipient_ids"]):
        raise ValueError("Recipient file access excludes its reviewed draft audience.")
    errors = quality_gate.validate(values["quality_receipt"], values["candidate"],
        packet, values["inventory"], values["field_review"], request, values["plan"],
        values["draft_review"], raw[roles["rendered"]])
    if errors:
        raise ValueError("Combined source and actual draft review remains incomplete or changed.")
    projection = audience_gate.project(request, packet, values["plan"])["projection"]
    included_sources = {row["source_id"] for row in projection["sources"]}
    if not included_sources <= set(rendered["source_ids"]):
        raise ValueError("Recipient file manifest omits reviewed source dependencies.")
    reviewed = values["quality_receipt"]["field_receipt"]["claim_reviews"]
    closure = {r["artifact_id"]: set(r["source_ids"]) for r in access["artifacts"]}
    for aid in set(paths) - set(roles.values()):
        if rows[aid]["classification"] == "recipient-draft":
            raise ValueError("Every additional recipient draft requires its own reviewed workflow.")
        candidate_artifacts = values["candidate"].get("artifacts", {})
        if aid not in candidate_artifacts:
            raise ValueError("Additional working artifacts must be included in the reviewed candidate.")
        try:
            actual = _decode(raw[aid])
        except (ValueError, UnicodeError):
            actual = {"text": raw[aid].decode("utf-8")}
        if evidence_gate.hash_object(actual) != evidence_gate.hash_object(candidate_artifacts[aid]):
            raise ValueError("Additional artifact differs from its reviewed candidate value.")
        prefix = "/artifacts/" + evidence_gate._escape(aid)
        dependencies = set().union(*(set(r["source_ids"]) for r in reviewed
            if r["claim_id"] == prefix or r["claim_id"].startswith(prefix + "/")))
        if not dependencies <= closure[aid]:
            raise ValueError("Additional artifact access omits reviewed source dependencies.")
    result = {
        "schema_version": "wealth-workflow-receipt-v1", "status": "reviewed-workflow-draft",
        "authorized_recipient_ids": sorted(access_manifest["authorized_recipient_ids"]),
        "recipient_draft_ids": [roles["rendered"]], "access_receipt": access,
        "draft_recipient_ids": sorted(request["recipient_ids"]),
        "file_map_sha256": evidence_gate.hash_object(file_map),
        "manifest_sha256": evidence_gate.hash_object(access_manifest),
        "files_bytes_sha256": hashlib.sha256(control_raw[0]).hexdigest(),
        "manifest_bytes_sha256": hashlib.sha256(control_raw[1]).hexdigest(),
        "control_files": dict(zip(("files", "manifest", "receipt"), (files, manifest, receipt))),
        "file_sha256": {key: hashlib.sha256(value).hexdigest() for key, value in sorted(raw.items())},
        "action_taken": False, "professional_approval": "not-established",
        "identity_and_permission_authentication": "not-established",
    }
    if any(path.read_bytes() != raw[aid] for aid, path in resolved.items()) or any(
            path.read_bytes() != content for path, content in zip(controls[:2], control_raw)):
        raise ValueError("Workflow files changed during inspection.")
    final_observed = set()
    for path in root.rglob("*"):
        if path.is_symlink() or (not path.is_file() and not path.is_dir()):
            raise ValueError("Workflow directory entries changed during inspection.")
        if path.is_file():
            final_observed.add(path)
    final_identities = [(p.stat().st_dev, p.stat().st_ino) for p in final_observed]
    if final_observed != observed or len(set(final_identities)) != len(final_identities):
        raise ValueError("Workflow file inventory changed during inspection.")
    if controls[2].exists() and evidence_gate.hash_object(_decode(controls[2].read_bytes())) != evidence_gate.hash_object(result):
        raise ValueError("Existing workflow receipt differs from actual files and checks.")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True)
    parser.add_argument("--files", default="files.json")
    parser.add_argument("--manifest", default="manifest.json")
    parser.add_argument("--receipt", default="workflow-receipt.json")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--declaration", help="Explicit preparation recipe outside the dedicated work folder")
    args = parser.parse_args(argv)
    try:
        if args.declaration:
            root = Path(args.directory).resolve(strict=True)
            recipe = Path(args.declaration).resolve(strict=True)
            if args.verify or recipe.is_relative_to(root) or recipe.stat().st_size > 8_000_000:
                raise ValueError("Preparation needs an external recipe and a new control set.")
            finalize_workflow(root, _decode(recipe.read_bytes()), args.files, args.manifest, args.receipt)
            print("Verified named access and actual reviewed draft bytes; no delivery or professional approval.")
            return 0
        result = check_workflow(args.directory, args.files, args.manifest, args.receipt)
        output = _path(Path(args.directory).resolve(), args.receipt)
        if args.verify:
            if not output.is_file():
                raise ValueError("Final workflow receipt is missing.")
        else:
            with open(output, "x", encoding="utf-8", opener=lambda p, f: os.open(p, f, 0o600)) as stream:
                stream.write(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
        print("Verified named access and actual reviewed draft bytes; no delivery or professional approval.")
        return 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        print(audience_gate.PUBLIC_FAILURE)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
