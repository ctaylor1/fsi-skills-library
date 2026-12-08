#!/usr/bin/env python3
"""Validate a fixed event-to-credit/surveillance/thesis candidate transition offline."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from analysis_contract import load_json
from native_integrity import validate_reconstruction
from event_transitions import transition, shape


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('--library-root', type=Path, help='Installed full library; never inferred from an output artifact')
    parser.add_argument('--input', type=Path, help='Separately retained original request for full output reconstruction')
    parser.add_argument('--check-request', action='store_true', help='Check envelope/version/ledger structure only; no native acceptance')
    args = parser.parse_args()
    try:
        document = load_json(args.path.read_text())
        if args.check_request:
            if args.input: raise ValueError('request-only check cannot validate an output')
            shape(document)
            print('request structure valid; native execution not performed')
            return 0
        if args.library_root is None: raise ValueError('installed full library required: supply --library-root')
        if args.input:
            errors = []
            validate_reconstruction(document, lambda p: transition(p, args.library_root), errors,
                                    original_input=load_json(args.input.read_text()))
            for error in errors: print('ERROR:', error)
            print(f'event transition validation: {len(errors)} error(s)')
            return int(bool(errors))
        print(json.dumps(transition(document, args.library_root), indent=2, allow_nan=False))
        return 0
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError, OSError, subprocess.TimeoutExpired) as exc:
        print('ERROR:', str(exc), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('ERROR: interrupted; no candidate or ledger released', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
