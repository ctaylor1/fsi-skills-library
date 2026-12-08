#!/usr/bin/env python3
"""Run version-bound AM and migrated-package checks in isolated installations.

Successful software checks are not source authentication, model/practitioner
acceptance or deployment authority. Existing reports are never overwritten.
"""
from pathlib import Path

import portable_eval_core as core
from acceptance_core import package_snapshot
from asset_management_readiness_lib import portfolio_snapshot

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = core.MANIFEST
OUTPUT_LIMIT = core.OUTPUT_LIMIT


def command_argv(command, install):
    return core.command_argv(command, install, script_roots=("scripts", "evals/files"),
                             allow_bytecode_flag=True)


def run_package(root: Path, pinned: dict, timeout: float = 60) -> dict:
    return core.run_package(root, pinned, timeout, parser=command_argv, reject_runtime_errors=True)


def check_package(relative):
    """Compatibility entrypoint, with current pinned content and richer evidence."""
    path = core._relative_path(relative)
    pinned = {"name": path.name, "path": path.as_posix(), **package_snapshot(ROOT / path)}
    result = run_package(ROOT, pinned)
    # Earlier callers inspect these names; authoritative schema fields stay explicit.
    return {**result, "package": relative, "passed": result["software_checks_passed"]}


def run_portfolio(root: Path, snapshot: dict, workers: int = 4, timeout: float = 60) -> dict:
    return core.run_portfolio(root, snapshot, workers, timeout,
                              snapshot_builder=portfolio_snapshot, package_runner=run_package,
                              report_schema="portable-asset-management/1.0")


def main(argv=None):
    return core.run_cli(argv, root_default=ROOT, snapshot_builder=portfolio_snapshot,
                        portfolio_runner=run_portfolio, description=__doc__)


if __name__ == "__main__":
    raise SystemExit(main())
