#!/usr/bin/env python3
"""Inventory public-profile freshness; a current date is not professional acceptance."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shared/payments"))
from payment_foundation import canonical_date, select_profile

REGISTRIES = ("rail-profiles.json", "consumer-error-profiles.json",
              "scheme-stage-profiles.json", "regional-profiles.json")


def inspect(as_of, root=ROOT):
    canonical_date(as_of)
    rows, errors = [], []
    for filename in REGISTRIES:
        registry = json.loads((root / "shared/payments" / filename).read_text())
        for key, profile in registry["profiles"].items():
            if not isinstance(profile, dict) or not isinstance(profile.get("history", []), list):
                errors.append(f"{filename}/{key}: profile must be an object with a history list")
                continue
            revisions = [profile] + profile.get("history", [])
            seen = set()
            valid = True
            for revision in revisions:
                try:
                    reviewed = canonical_date(revision["reviewed_on"])
                    due = canonical_date(revision["review_due"])
                    if reviewed > due or revision["profile_id"] != key:
                        raise ValueError("invalid interval or profile identity")
                    identity = (revision["version"], revision["reviewed_on"])
                    if identity in seen or any(r[1] == identity[1] for r in seen):
                        raise ValueError("ambiguous revision")
                    refs = []
                    if "source_ref" in revision:
                        refs.append(revision["source_ref"])
                    for field in ("source_refs", "source_basis"):
                        values = revision.get(field, [])
                        if not isinstance(values, list):
                            raise ValueError("source references must be lists")
                        refs.extend(v.get("url") if isinstance(v, dict) and field == "source_basis" else v for v in values)
                    if not refs or not all(isinstance(ref, str) and ref.strip() for ref in refs):
                        raise ValueError("missing source references")
                    seen.add(identity)
                except (KeyError, TypeError, ValueError) as exc:
                    valid = False
                    errors.append(f"{filename}/{key}: {exc}")
            if not valid:
                continue
            selected = select_profile(profile, as_of)
            state = ("not-yet-reviewed" if as_of < selected["reviewed_on"] else
                     "overdue" if as_of > selected["review_due"] else "within-review-window")
            rows.append({"registry": filename, "profile_id": key, "version": selected["version"],
                         "reviewed_on": selected["reviewed_on"], "review_due": selected["review_due"],
                         "freshness": state})
    return {"as_of": as_of, "profiles": rows, "errors": errors,
            "current": sum(r["freshness"] == "within-review-window" for r in rows),
            "not_current": sum(r["freshness"] != "within-review-window" for r in rows),
            "professional_acceptance": False, "deployment_acceptance": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", required=True, help="ISO date of the assessment")
    parser.add_argument("--require-current", action="store_true",
                        help="Fail when any reference profile is not current; otherwise report gaps explicitly")
    args = parser.parse_args()
    try:
        result = inspect(args.as_of)
    except (TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return bool(result["errors"] or (args.require_current and result["not_current"]))


if __name__ == "__main__":
    raise SystemExit(main())
