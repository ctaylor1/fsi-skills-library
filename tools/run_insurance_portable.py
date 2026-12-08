#!/usr/bin/env python3
"""Run pinned Insurance checks in isolated copies; never grant institutional acceptance."""
# Preserve the runner's public inspection/mocking surface while sharing execution.
import shutil
import sys
from pathlib import Path

import portable_eval_core as core
from insurance_readiness_lib import package_snapshot, portfolio_snapshot, stable_hash
from portable_eval_core import (
    MANIFEST,
    OUTPUT_LIMIT,
    _base_check,
    _bounded_read,
    _execute,
    _execute_pinned,
    _hash_record,
    _manifest_entries,
    _relative_path,
    _stream_contains,
    command_argv,
)

__all__ = [
    "MANIFEST",
    "OUTPUT_LIMIT",
    "_base_check",
    "_bounded_read",
    "_execute",
    "_execute_pinned",
    "_hash_record",
    "_manifest_entries",
    "_relative_path",
    "_stream_contains",
    "command_argv",
    "main",
    "package_snapshot",
    "portfolio_snapshot",
    "run_package",
    "run_portfolio",
    "shutil",
    "stable_hash",
    "sys",
]

REPO = Path(__file__).resolve().parents[1]


def run_package(root: Path, pinned: dict, timeout: float) -> dict:
    return core.run_package(root, pinned, timeout, parser=command_argv)


def run_portfolio(root: Path, snapshot: dict, workers: int = 4, timeout: float = 60) -> dict:
    return core.run_portfolio(root, snapshot, workers, timeout,
                              snapshot_builder=portfolio_snapshot, package_runner=run_package,
                              report_schema="portable-insurance/1.0")


def main(argv=None):
    return core.run_cli(argv, root_default=REPO, snapshot_builder=portfolio_snapshot,
                        portfolio_runner=run_portfolio, description=__doc__)


if __name__ == "__main__":
    raise SystemExit(main())
