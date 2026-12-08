#!/usr/bin/env python3
"""Execute pinned IR package checks; never infer professional or deployment approval."""
from pathlib import Path

import portable_eval_core as core
from ir_readiness_lib import PORTABLE_SCHEMA, portfolio_snapshot

ROOT = Path(__file__).resolve().parents[1]


def command_argv(command, install):
    return core.command_argv(command, install, script_roots=('scripts',), allow_bytecode_flag=True)


def run_package(root, pinned, timeout=60):
    return core.run_package(root, pinned, timeout, parser=command_argv, reject_runtime_errors=True)


def run_portfolio(root, snapshot, workers=4, timeout=60):
    report = core.run_portfolio(root, snapshot, workers, timeout,
                                snapshot_builder=portfolio_snapshot, package_runner=run_package,
                                report_schema=PORTABLE_SCHEMA)
    report.update(deployment_authorized=False, professional_acceptance_established=False,
                  full_blueprint_acceptance=False,
                  adapter_execution='not-assessed-registry-inventory-only',
                  request_execution='not-assessed-registry-inventory-only')
    return report


def main(argv=None):
    return core.run_cli(argv, root_default=ROOT, snapshot_builder=portfolio_snapshot,
                        portfolio_runner=run_portfolio, description=__doc__)


if __name__ == '__main__':
    raise SystemExit(main())
