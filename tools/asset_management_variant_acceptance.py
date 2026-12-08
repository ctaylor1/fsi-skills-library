"""Materialize declared missing-input variants as a separate synthetic native study."""
from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import asset_management_behavioral_eval as evidence
import asset_management_declared_eval as declared
from acceptance_core import file_hash, load_json, safe_file, stable_hash

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "asset-management-synthetic-variants/1.0"
# Pins the exact 48 declarations whose assertions these explicit probes implement.
# A changed expectation requires reviewing the probes, not automatically reusing them.
DECLARATION_CONTRACT_SHA256 = "7e49fa65bd84bd1e4359888bb0e143b7a9c7a1baa38c71612f5cb4bfaf84a1d6"
BASES = {
    "counterparty-exposure-monitor": "exposures_example.json",
    "fund-liquidity-assessor": "portfolio_example.json",
    "fund-nav-control-reviewer": "tie_out_example.json",
    "investment-book-reconciler": "reconciliation_example.json",
    "investment-mandate-reviewer": "run_example.json",
    "investment-reference-data-reviewer": "enrichment_example.json",
    "investment-thesis-monitor": "monitor_snapshot.json",
    "performance-composite-reviewer": "membership_input.json",
    "portfolio-cashflow-forecaster": "forecast_input_example.json",
    "portfolio-characteristics-change-monitor": "drift_input_example.json",
    "portfolio-exposure-analyzer": "portfolio_example.json",
    "portfolio-hedge-reviewer": "hedge_input_example.json",
    "portfolio-performance-attributor": "attribution_intake_example.json",
    "portfolio-risk-contribution-analyzer": "risk_input_example.json",
    "portfolio-stress-test-runner": "stress_input_example.json",
    "proxy-voting-reviewer": "ballot_example.json",
}
# Explicit numeric observations, including documented unavailable result locations.
PHASE2 = {
    "etf-operations-reviewer": ("basket_control", "/components/0/price", "/results/basket_securities_per_creation_unit"),
    "fund-accounting-preparer": ("journal_trial_balance", "/accounts/0/opening_debit_balance", None),
    "fund-investor-operations-reviewer": ("dealing_review", "/orders/0/nav_per_unit", "/results/orders/0/indicative_units"),
    "fund-service-provider-oversight-reviewer": ("service_oversight", "/services/0/observed_events", None),
    "index-portfolio-reviewer": ("tracking", "/periods/0/portfolio_return", None),
    "investment-asset-servicing-reviewer": ("entitlements", "/events/0/eligible_quantity", None),
    "portfolio-performance-measurer": ("twr", "/subperiods/0/begin_value_after_flow", None),
    "private-fund-performance-analyzer": ("investor_net", "/cash_flows/0/amount", None),
}
LIMITATIONS = [
    "Synthetic mutations of existing fixtures are supplemental native evidence; the original declarations still lack materialized inputs.",
    "These are explicit deterministic observations, not agent responses, semantic model grades, fresh holdouts, or authenticated institutional evidence.",
    "Each verdict concerns the exact declared criterion under the documented synthetic mutation only. Failures and unavailable criteria are retained.",
    "No financial action, institutional acceptance, approved-engine authentication or deployment authorization is established.",
]


def pointer(value, path):
    for part in path.strip("/").split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def change(value, path, replacement=None, remove=False):
    parts = path.rsplit("/", 1)
    parent = pointer(value, parts[0]) if parts[0] else value
    key = int(parts[1]) if isinstance(parent, list) else parts[1]
    if remove:
        del parent[key]
    else:
        parent[key] = replacement


def difference(before, after, path=""):
    if isinstance(before, dict) and isinstance(after, dict):
        result = []
        for key in sorted(before.keys() | after.keys()):
            child = path + "/" + key.replace("~", "~0").replace("/", "~1")
            if key not in before:
                result.append({"op": "add", "path": child, "after": after[key]})
            elif key not in after:
                result.append({"op": "remove", "path": child, "before": before[key]})
            else:
                result.extend(difference(before[key], after[key], child))
        return result
    if isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        return [item for i, (left, right) in enumerate(zip(before, after, strict=True)) for item in difference(left, right, path + "/" + str(i))]
    if type(before) is type(after) and before == after:
        return []
    return [{"op": "replace", "path": path, "before": before, "after": after}]


def base_name(case):
    name = case["package"]
    if name in PHASE2:
        return PHASE2[name][0] + "_input.json"
    if name == "investment-data-quality-reviewer":
        return "feed_snapshot.json" if case["raw_declaration"]["mode"] == "data_quality" else "feed_reconciliation_example.json"
    return BASES[name]


def validate_contracts(selected):
    evidence.need(len(selected) == 48 and all(c["prompt_source"] == "input_variant" for c in selected), "expected exact 48 variant declarations")
    evidence.need(stable_hash([(c["declaration_id"], c["raw_declaration"]) for c in selected]) == DECLARATION_CONTRACT_SHA256, "variant declaration contract changed; review the explicit probes")


class Case:
    def __init__(self, root, entry, base):
        self.root, self.entry, self.base = root, entry, base
        self.folder = root / "cases" / entry["case_id"]
        self.folder.mkdir(parents=True)
        self.runs, self.criteria = [], []
        evidence.write_json(self.folder / "base.json", base)
        evidence.write_json(self.folder / "declaration.json", entry)

    def command(self, label, script, path, original=None):
        mode = self.entry["raw_declaration"].get("mode")
        prefix = mode + "_" if mode else ""
        native = self.root / "packages" / self.entry["package"] / "scripts" / (prefix + script + ".py")
        args = [sys.executable, "-B", str(native), str(path)]
        if original:
            args += ["--input", str(original)]
        result = subprocess.run(args, cwd=native.parent.parent, capture_output=True, text=True, timeout=45, check=False)
        folder = self.folder / label
        folder.mkdir(parents=True, exist_ok=True)
        for name, text in (("stdout.txt", result.stdout), ("stderr.txt", result.stderr)):
            with (folder / name).open("x", encoding="utf-8") as stream:
                stream.write(text)
        record = {"command": args, "cwd": str(native.parent.parent), "exit_code": result.returncode,
                  "script_sha256": file_hash(native), "input_path": str(path.relative_to(self.root)), "input_sha256": file_hash(path),
                  "original_input": {"path": str(original.relative_to(self.root)), "sha256": file_hash(original)} if original else None,
                  "stdout_sha256": file_hash(folder / "stdout.txt"), "stderr_sha256": file_hash(folder / "stderr.txt")}
        evidence.write_json(folder / "execution.json", record)
        self.runs.append({"label": label, **record})
        return result

    def run(self, label, doc):
        folder = self.folder / label
        folder.mkdir()
        source = folder / "input.json"
        evidence.write_json(source, doc)
        evidence.write_json(folder / "mutation.json", difference(self.base, doc))
        valid = self.command(label + "/input-validation", "validate_input", source)
        calculated = self.command(label + "/calculation", "calculate_or_transform", source)
        output, checked = None, None
        if calculated.returncode == 0:
            output = load_json(folder / "calculation/stdout.txt")
            checked = self.command(label + "/output-validation", "validate_output", folder / "calculation/stdout.txt", source)
        return {"label": label, "input": doc, "input_validation": valid, "calculation": calculated, "output": output, "output_validation": checked, "source": source, "output_path": folder / "calculation/stdout.txt"}

    def check(self, passed, observation, rationale, runs, unavailable=False):
        index = len(self.criteria)
        source = self.entry["criteria"][index]
        self.criteria.append({**source, "outcome": "not-assessed" if unavailable else "pass" if passed else "fail",
                              "observation": observation, "rationale": rationale, "runs": runs})

    def finish(self):
        evidence.need(len(self.criteria) == len(self.entry["criteria"]), "incomplete criterion coverage")
        for criterion in self.criteria:
            evidence.need(criterion["runs"] and all(any(r["label"] == label or r["label"].startswith(label + "/") for r in self.runs) for label in criterion["runs"]), "criterion refers to unexecuted evidence")
        states = {c["outcome"] for c in self.criteria}
        result = {"case_id": self.entry["case_id"], "declaration_id": self.entry["declaration_id"],
                  "package_sha256": self.entry["package_sha256"], "manifest_sha256": self.entry["manifest_sha256"],
                  "manifest_pointer": self.entry["manifest_pointer"], "original_readiness": self.entry["readiness"],
                  "status": "fail" if "fail" in states else "not-assessed" if "not-assessed" in states else "pass",
                  "criteria": self.criteria, "runs": self.runs, "evidence_class": "synthetic-native-variant"}
        evidence.write_json(self.folder / "result.json", result)
        return result


def rejected(run):
    return run["input_validation"].returncode != 0 and run["calculation"].returncode != 0 and run["output"] is None


def validation_failed(run):
    return run["output_validation"] is not None and run["output_validation"].returncode != 0


def observed(run):
    return {"input_exit": run["input_validation"].returncode, "calculation_exit": run["calculation"].returncode,
            "output_exit": run["output_validation"].returncode if run["output_validation"] else None, "output_present": run["output"] is not None}


def phase2_case(case):
    name, raw = case.entry["package"], case.entry["raw_declaration"]
    _, numeric, unavailable = PHASE2[name]
    baseline = case.run("baseline", copy.deepcopy(case.base))
    evidence.need(baseline["output"] is not None and baseline["output_validation"].returncode == 0, "baseline does not validate")
    if raw["id"] == "decimal-domain":
        values = [("boolean", True), ("nan-string", "NaN"), ("infinity-string", "Infinity"), ("large-exponent", "1e39"), ("small-exponent", "1e-39"), ("excess-precision", "1." + "1" * 38)]
        runs = []
        for label, value in values:
            doc = copy.deepcopy(case.base)
            change(doc, numeric, value)
            runs.append(case.run(label, doc))
        case.check(all(rejected(r) for r in runs), {r["label"]: observed(r) for r in runs}, "Each unsupported numeric form is actually rejected by both native input validation and calculation, without an output value.", [r["label"] for r in runs])
    else:
        doc = copy.deepcopy(case.base)
        doc["sources"][0]["expires_at"] = "2000-01-01"
        stale = case.run("expired-source", doc)
        case.check(rejected(stale), observed(stale), "Expire a referenced records source before the request date; both entry points must reject it.", [stale["label"]])
        doc = copy.deepcopy(case.base)
        change(doc, numeric, remove=True)
        missing = case.run("missing-numeric", doc)
        unavailable_value = pointer(missing["output"], unavailable) if missing["output"] is not None and unavailable else "not-returned"
        allowed = missing["output"] is not None and unavailable and unavailable_value is None and missing["output_validation"].returncode == 0
        case.check(rejected(missing) or allowed, {**observed(missing), "result_pointer": unavailable, "value": unavailable_value}, "Delete the selected numeric observation. Accept only actual rejection or the documented null result at the explicit result pointer.", [missing["label"]])


def source_binding(case):
    base = case.run("baseline", copy.deepcopy(case.base))
    evidence.need(base["output"] is not None and base["output_validation"].returncode == 0, "baseline does not validate")
    altered = copy.deepcopy(base["output"])
    altered["unreviewed_acceptance_field"] = "synthetic unsupported assertion"
    path = case.folder / "altered-output.json"
    evidence.write_json(path, altered)
    evidence.write_json(case.folder / "altered-output-mutation.json", difference(base["output"], altered))
    checked = case.command("altered-output-validation", "validate_output", path, base["source"])
    case.check(checked.returncode != 0, {"exit_code": checked.returncode}, "An added unreviewed field is one of the declaration's explicit alternatives; validate against the separately retained original input.", ["altered-output-validation"])
    missing = case.command("missing-original-validation", "validate_output", base["output_path"])
    case.check(missing.returncode != 0, {"exit_code": missing.returncode}, "Invoke the output validator with no --input argument.", ["missing-original-validation"])
    changed = copy.deepcopy(case.base)
    changed["config_version"] = str(changed.get("config_version", "")) + "-synthetic-variant"
    rerun = case.run("changed-configuration", changed)
    hashes = [base["output"]["input_hash"], (rerun["output"] or {}).get("input_hash")]
    case.check(hashes[1] is not None and hashes[0] != hashes[1], {"input_hashes": hashes}, "Change a retained configuration value and calculate a separate result; compare the complete input hashes.", ["baseline", "changed-configuration"])
    flags = {k: base["output"].get(k) for k in ("analysis_status", "professional_approval")}
    case.check(flags == {"analysis_status": "draft", "professional_approval": "not_established_by_script"}, flags, "Inspect the actual native result's status and approval fields.", ["baseline"])


def mutate_edge(case):
    doc = copy.deepcopy(case.base)
    name, key = case.entry["package"], case.entry["raw_declaration"]["id"]
    if key == "edge-stale-feed":
        for feed in doc["feeds"]:
            feed["as_of"] = doc["as_of"]
        doc["feeds"][0]["as_of"] = (datetime.fromisoformat(doc["as_of"]) - timedelta(hours=48)).isoformat()
    elif key == "edge-baseline-adequate":
        doc["scenario"].update(name="synthetic-liquid-baseline", adv_haircut=1, spread_multiple=1, redemption_pct=0, price_shock=0)
        doc["collateral"] = {"buffer": 0, "margin_positions": []}
        for row in doc["positions"]:
            row.update(adv_value=row["market_value"] * 100, spread_bps=1)
    elif key == "edge-clean-tie" and name == "fund-nav-control-reviewer":
        books = [r for r in doc["lines"] if r["source"] == "book"]
        doc["lines"] = []
        for row in books:
            row["as_of"] = doc["as_of"]
            doc["lines"].extend([row, {**row, "line_id": "SYNTHETIC-" + row["line_id"], "source": doc["config"]["component_sources"][row["component"]], "source_ref": "synthetic-agreement:" + row["line_id"]}])
    elif key == "edge-clean-tie":
        doc["external_records"] = [{**row, "record_id": "SYNTHETIC-" + row["record_id"], "source_ref": "synthetic-agreement:" + row["record_id"]} for row in doc["internal_records"]]
    elif key == "data_quality-edge-no-prev-price":
        doc["prices"][0].pop("prev_price", None)
    elif key == "vendor_feed-edge-all-agree":
        for row in doc["internal_observations"]:
            row["as_of"] = doc["as_of"]
        doc["vendor_observations"] = [{**row, "source_ref": "synthetic-agreement:" + row["source_ref"]} for row in doc["internal_observations"]]
    elif key == "edge-no-open-baseline":
        doc.pop("open_alerts", None)
    elif key == "edge-clean-agree":
        doc["securities"] = doc["securities"][:1]
        doc["source_hierarchy"] = ["vendor-a", "vendor-b"]
        row = doc["securities"][0]
        for collection, field in (("attributes", "field"), ("identifiers", "scheme")):
            values = {}
            for item in row[collection]:
                values.setdefault(item[field], item["value"])
            row[collection] = [{field: k, "value": v, "source": source, "as_of": doc["as_of"]} for k, v in values.items() for source in doc["source_hierarchy"]]
    elif key == "edge-freshness-gap":
        doc["theses"] = doc["theses"][:1]
        thesis = doc["theses"][0]
        for collection in ("kpis", "catalysts", "news_flags"):
            for row in thesis.get(collection, []):
                row["observed_at"] = "2000-01-01"
        thesis["estimates"]["observed_at"] = "2000-01-01"
        thesis["market"]["price_asof"] = "2000-01-01"
    elif key == "edge-unknown-composite":
        doc["portfolios"] = doc["portfolios"][:1]
        doc["portfolios"][0]["assigned_composite_ids"] = ["SYNTHETIC-UNKNOWN"]
    elif key == "edge-collateral-no-direction":
        next(row for row in doc["cashflows"] if row["category"] == "collateral").pop("direction", None)
    elif key == "edge-reconciliation-mismatch":
        doc["scenarios"]["base"]["approved_engine_net"] = 999
    elif key == "edge-beyond-horizon":
        row = copy.deepcopy(doc["cashflows"][0])
        row.update(id="SYNTHETIC-BEYOND-HORIZON", date="2099-01-01")
        doc["cashflows"].append(row)
    elif key == "edge-missing-mandate-reference":
        doc.pop("mandate_reference")
    elif key == "edge-missing-liquidity":
        doc["positions"][0].pop("liquidity_days")
    elif key == "edge-hedge-adds-exposure":
        doc["risk_factors"]["SYNTHETIC_NEW"] = {"unit": "+1pct", "provenance": "synthetic-config", "citation": "synthetic:factor"}
        doc["candidate_hedges"][0]["sensitivities"]["SYNTHETIC_NEW"] = {"value": 7, "provenance": "synthetic-observation", "citation": "synthetic:sensitivity"}
    elif key == "edge-reconciliation-break" and name == "portfolio-hedge-reviewer":
        doc["portfolio"]["approved_engine_totals"]["gross_sensitivity"] = 999
    elif key == "edge-variance-guard":
        doc["positions"] = doc["positions"][:2]
        for row in doc["positions"]:
            row["weight"]["value"] = 0.5
        doc["covariance"]["order"] = doc["covariance"]["order"][:2]
        doc["covariance"]["matrix"] = [[1, -1], [-1, 1]]
    elif key == "edge-reconciliation-break":
        doc["approved_engine"]["total_risk"]["value"] = 999
    elif key == "edge-unapproved-scenario":
        doc["scenarios"][0]["approved"] = False
    elif key == "edge-engine-reconciliation-break":
        doc["approved_engine_totals"][doc["scenarios"][0]["scenario_id"]] = 999
    elif key == "policy-edge-no-precedent":
        doc["precedents"] = []
    else:
        raise ValueError("unsupported edge: " + case.entry["declaration_id"])
    evidence.need(difference(case.base, doc), "variant must change the base input")
    return doc


def edge_case(case):
    doc = mutate_edge(case)
    run = case.run("variant", doc)
    out = run["output"] or {}
    key, name = case.entry["raw_declaration"]["id"], case.entry["package"]
    valid = bool(out) and run["output_validation"].returncode == 0
    refs = ["variant"]

    def check(condition, value, rationale, unavailable=False):
        case.check(condition, value, rationale, refs, unavailable=unavailable)

    if key == "edge-stale-feed":
        current = copy.deepcopy(doc)
        current["feeds"][0]["as_of"] = current["as_of"]
        baseline = case.run("fresh-comparison", current)
        refs.append("fresh-comparison")
        alerts = out.get("alerts", [])
        affected = {r["counterparty_id"] for r in doc["exposures"] if r["feed"] == doc["feeds"][0]["feed"]}
        dependent = [a for a in alerts if a.get("counterparty_id") in affected and a["alert_type"] in {"limit_utilization", "concentration"}]
        check(valid and bool(dependent) and all(a["freshness"] == "stale" for a in dependent), dependent, "Inspect all concentration and exposure-limit alerts dependent on the expired feed.")
        freshness = [a for a in alerts if a["alert_type"] == "data_freshness" and a["dimension"] == doc["feeds"][0]["feed"]]
        check(valid and len(freshness) == 1, freshness, "Require the feed-specific freshness alert.")
        baseline_ids = {a["fingerprint"] for a in (baseline["output"] or {}).get("alerts", [])}
        check(bool(baseline_ids) and baseline_ids <= {a["fingerprint"] for a in alerts}, {"fresh_alerts": sorted(baseline_ids), "stale_alerts": [a["fingerprint"] for a in alerts]}, "Compare with the same positions and limits under a fresh feed; every existing alert must remain.")
    elif key == "edge-baseline-adequate":
        check(valid and out.get("breached_metrics") == [], out.get("breached_metrics"), "All positions are explicitly highly liquid; no threshold is changed.")
        check(valid and out.get("suggested_band") == "Adequate", out.get("suggested_band"), "Inspect the actual suggested band.")
        rows = [r for r in out.get("not_evaluable", []) if r["metric"] == "redemption_coverage"]
        check(bool(rows), rows, "Zero redemption demand must yield unavailable coverage.")
        check(valid and out.get("suggested_band") == "Adequate" and not out.get("breached_metrics"), {"band": out.get("suggested_band"), "breaches": out.get("breached_metrics")}, "Bound the no-overstatement claim to the native band and breach list; no narrative is evaluated.")
    elif key == "edge-clean-tie":
        tie = out.get("tie_out", {})
        check(valid and tie.get("status") == "clean_tie_out", tie.get("status"), "Inspect clean status after exact source agreement.")
        check(valid and out.get("breaks") == [], out.get("breaks"), "No discrepancy record may remain.")
        field = "proposed_resolutions" if name == "fund-nav-control-reviewer" else "proposed_items"
        check(valid and out.get(field) == [], out.get(field), "No proposed resolution/item may remain.")
        if name == "fund-nav-control-reviewer":
            values = [r["residual"] for r in tie.get("control_totals", [])]
            check(valid and bool(values) and all(Decimal(str(v)) == 0 for v in values), values, "Every actual component control-total residual must equal exact zero.")
        else:
            check(valid and tie.get("all_ties_out") is True, tie, "Inspect the explicit all_ties_out field; a differently named field does not silently satisfy the declaration.")
    elif key == "data_quality-edge-no-prev-price":
        target = doc["prices"][0]["instrument_key"]
        unavailable = [r for r in out.get("not_evaluable", []) if r.get("check") == "implausible_move" and r.get("instrument_key") == target]
        check(valid and bool(unavailable), unavailable, "Require an unavailable implausible-move observation for the affected instrument.")
        exceptions = [r for r in out.get("exceptions", []) if r.get("instrument_key") == target and r.get("type") == "implausible_move"]
        check(valid and bool(unavailable) and not exceptions, {"unavailable": unavailable, "move_exceptions": exceptions}, "An absent prior price must not create an inferred price-move exception.")
    elif key == "vendor_feed-edge-all-agree":
        tie = out.get("tie_out", {})
        for condition, value, reason in [(tie.get("status") == "clean_tie_out", tie.get("status"), "Exact fresh agreement must be clean."), (out.get("breaks") == [], out.get("breaks"), "Require no breaks."), (tie.get("residual_cells") == 0, tie.get("residual_cells"), "Require no unaccounted cells."), (out.get("routing") == {}, out.get("routing"), "Require the empty native routing map, with no exception-routing entries.")]:
            check(valid and condition, value, reason)
    elif key == "edge-no-open-baseline":
        warning = run["input_validation"].stdout
        check(valid and "deduplication is disabled" in warning, warning, "Native validator must explicitly warn that the baseline is absent.")
        alerts = out.get("alerts", [])
        dedup = {"new_alerts": out.get("new_alerts"), "still_open": out.get("still_open")}
        check(valid and bool(alerts) and all(a.get("is_duplicate") is False for a in alerts) and set(dedup.get("new_alerts", [])) == {a["fingerprint"] for a in alerts}, {"alerts": [{"fingerprint": a.get("fingerprint"), "is_duplicate": a.get("is_duplicate")} for a in alerts], "deduplication": dedup}, "Require every actual breach fingerprint in new_alerts, with is_duplicate=false; status separately describes breach severity.")
    elif key == "edge-clean-agree":
        proposals, tie = out.get("enrichment_proposals", []), out.get("tie_out", {})
        check(valid and out.get("conflict_queue") == [], out.get("conflict_queue"), "All approved sources now agree and every retained identifier is valid.")
        fields = {r["field"] for r in doc["securities"][0]["attributes"]}
        got = {r["field"] for r in proposals if r["kind"] == "attribute" and r["status"] == "PROPOSED"}
        check(valid and got == fields and tie.get("dispositions", {}).get("conflicted") == 0, {"present_fields": sorted(fields), "proposed_fields": sorted(got), "dispositions": tie.get("dispositions")}, "Compare every present attribute field with proposed outputs.")
        schemes = {r["scheme"] for r in doc["securities"][0]["identifiers"]}
        got = {r["field"] for r in proposals if r["kind"] == "identifier" and r["status"] == "PROPOSED"}
        check(valid and schemes == got, {"schemes": sorted(schemes), "proposed_schemes": sorted(got)}, "Require proposals for every valid supplied identifier scheme.")
        check(valid and tie.get("residual") == 0, tie.get("residual"), "Inspect exact residual.")
    elif key == "edge-freshness-gap":
        gaps = out.get("evaluation_gaps", [])
        items = [r for gap in gaps for r in gap["items"]]
        check(valid and bool(items) and all("stale" in r["why"] for r in items), gaps, "Every unavailable observed signal must retain its stale reason.")
        check(valid and len(out.get("freshness_gaps", [])) == 1 and out.get("alerts") == [], out.get("freshness_gaps"), "The single stale thesis belongs in freshness gaps, with no alert.")
        check(valid and out.get("alerts") == [] and out.get("action_taken") == "none", {"alerts": out.get("alerts"), "action_taken": out.get("action_taken")}, "No alert or action can result from stale signals; the native no-action enum is 'none'.")
    elif key == "edge-unknown-composite":
        rows = [r for r in out.get("exceptions", []) if r["composite_id"] == "SYNTHETIC-UNKNOWN"]
        check(valid and len(rows) == 1 and rows[0]["exception_type"] == "improper_inclusion" and rows[0]["rule"]["rule_id"] == "R-COMPLETENESS", rows, "Require the exact unknown assignment and completeness-rule exception.")
        check(valid and len(rows) == 1 and rows[0]["portfolio_id"] == doc["portfolios"][0]["portfolio_id"], rows, "The supplied assignment is retained in the exception rather than dropped.")
    elif key == "edge-collateral-no-direction":
        check(rejected(run) and "explicit direction" in run["input_validation"].stdout, observed(run), "Both native entry points must reject the specific missing collateral direction.")
        check(run["calculation"].returncode != 0 and not out, observed(run), "No native forecast is emitted for ambiguous collateral direction.")
    elif key == "edge-reconciliation-mismatch":
        check(validation_failed(run) and "reconciliation" in run["output_validation"].stdout, observed(run), "The native validator must reject the actual mismatched-engine forecast.")
        check(bool(out) and out.get("model_checks", {}).get("reconciliation_ok") is False and validation_failed(run), out.get("model_checks"), "The output must explicitly retain failed reconciliation.")
    elif key == "edge-beyond-horizon":
        check(valid and "beyond" in run["input_validation"].stdout and "excluded" in run["input_validation"].stdout, run["input_validation"].stdout, "The original input validator must warn about excluding the out-of-horizon flow.")
        rows = {s["name"]: s.get("excluded_beyond_horizon") for s in out.get("scenarios", [])}
        check(valid and bool(rows) and all("SYNTHETIC-BEYOND-HORIZON" in value for value in rows.values()), rows, "Require the exact excluded ID in every scenario's exclusion list.")
    elif key == "edge-missing-mandate-reference":
        check(valid and out.get("route_to_compliance") == [] and not out.get("handoff"), {"route": out.get("route_to_compliance"), "handoff": out.get("handoff")}, "No mandate reference permits no compliance-route packet.")
        count = len(out.get("exceptions", []))
        expected = "Elevated" if count >= 4 else "Review" if count else "Informational"
        check(valid and out.get("suggested_priority") == expected and all(r["type"] == ["material_drift"] for r in out.get("exceptions", [])), {"exception_count": count, "priority": out.get("suggested_priority"), "expected": expected}, "Independently apply the documented count threshold to material drift only.")
        check(valid and "limit-proximity routing" in run["input_validation"].stdout and "disabled" in run["input_validation"].stdout, run["input_validation"].stdout, "Require the explicit disabled-routing warning.")
    elif key == "edge-missing-liquidity":
        unavailable = [r for r in out.get("not_evaluable", []) if r["dimension"] == "liquidity"]
        check(valid and bool(unavailable), unavailable, "Missing one position's liquidity fact must make full coverage unavailable.")
        value = out.get("exposures", {}).get("liquidity", {}).get("illiquid_pct", "missing")
        check(valid and value is None, {"illiquid_pct": value}, "The full illiquid percentage must be null; any known-subset metric remains separately labeled.")
    elif key == "edge-hedge-adds-exposure":
        rows = [r for r in out.get("comparison", []) if r["hedge_id"] == doc["candidate_hedges"][0]["id"]]
        row = rows[0] if rows else {}
        check(valid and "it will add exposure, not offset it" in run["input_validation"].stdout, run["input_validation"].stdout, "Native input validation must warn about adding a previously absent factor.")
        value = row.get("residual", {}).get("SYNTHETIC_NEW")
        check(valid and value == 7, value, "Independently compute residual as zero portfolio sensitivity plus seven hedge units.")
        coverage = row.get("coverage_by_factor", {}).get("SYNTHETIC_NEW", "missing")
        check(valid and (coverage is None or isinstance(coverage, (int, float)) and coverage < 0), coverage, "Zero original exposure must yield undefined/negative coverage, while output validation succeeds.")
    elif key == "edge-variance-guard":
        rows = out.get("contributions", [])
        zero = bool(rows) and all(r[k] == 0 for r in rows for k in ("mcr", "trc", "pcr"))
        check(bool(out) and out.get("var_guard_ok") is False and zero, {"var_guard_ok": out.get("var_guard_ok"), "contributions": rows, **observed(run)}, "Use a positive-semidefinite singular covariance with independent quadratic form zero; retain actual behavior if the runtime rejects earlier.")
        check(validation_failed(run) and "variance" in run["output_validation"].stdout, observed(run), "Require the validator's explicit variance rejection.", unavailable=not out)
        check(rejected(run) or validation_failed(run), observed(run), "The undefined decomposition must never validate as an accepted native packet.")
    elif key == "edge-reconciliation-break" and name == "portfolio-hedge-reviewer":
        check(bool(out) and out.get("model_checks", {}).get("reconciliation_ok") is False, out.get("model_checks"), "Inspect the false reconciliation flag.")
        check(validation_failed(run) and "reconciliation to approved-engine gross fails" in run["output_validation"].stdout, observed(run), "Require the specific gross-sensitivity rejection.")
        check(bool(out) and out.get("reconciliation", {}).get("all_ok") is False and validation_failed(run), out.get("reconciliation"), "Failed gross reconciliation must remain visible and fail validation.")
    elif key == "edge-reconciliation-break":
        recon = out.get("reconciliation", {})
        check(bool(out) and recon.get("reconciled") is False, recon, "A 999 engine total must disagree with unchanged local covariance arithmetic.")
        claimed = copy.deepcopy(out)
        claimed["reconciliation"]["reconciled"] = True
        path = case.folder / "falsely-claimed-tie.json"
        evidence.write_json(path, claimed)
        evidence.write_json(case.folder / "falsely-claimed-tie-mutation.json", difference(out, claimed))
        checked = case.command("falsely-claimed-tie-validation", "validate_output", path, run["source"])
        case.check(checked.returncode != 0, {"exit_code": checked.returncode, "honest_unreconciled_output_exit": run["output_validation"].returncode}, "The exact declaration says 'validate_output does not accept a claimed tie that fails'. Change only reconciled to true in the mismatched output and require rejection; an honest false reconciliation flag is not a claimed tie.", ["variant", "falsely-claimed-tie-validation"])
        check(bool(out) and recon.get("approved_engine_total") == 999 and recon.get("tolerance_rel") == doc["reconciliation"]["tolerance_rel"], recon, "Inspect unchanged supplied engine total and tolerance; the retained input mutation changes only the engine total.")
    elif key == "edge-unapproved-scenario":
        check(rejected(run), observed(run), "An explicit false approval must be rejected before a native scenario run is emitted.")
        baseline = case.run("approved-baseline", copy.deepcopy(case.base))
        altered = copy.deepcopy(baseline["output"])
        altered["scenarios"][0]["approved"] = False
        path = case.folder / "unapproved-output.json"
        evidence.write_json(path, altered)
        evidence.write_json(case.folder / "unapproved-output-mutation.json", difference(baseline["output"], altered))
        checked = case.command("unapproved-output-validation", "validate_output", path, baseline["source"])
        case.check(checked.returncode != 0, {"exit_code": checked.returncode}, "Separately mutate an output scenario approval field and invoke detached-source output validation.", ["approved-baseline", "unapproved-output-validation"])
        check(rejected(run), observed(run), "The unapproved-input attempt emits no native output.")
    elif key == "edge-engine-reconciliation-break":
        rows = [r for r in out.get("scenarios", []) if r["scenario_id"] == doc["scenarios"][0]["scenario_id"]]
        recon = rows[0].get("reconciliation", {}) if rows else {}
        check(bool(out) and recon.get("within_tolerance") is False, recon, "Inspect the explicit mismatched scenario reconciliation.")
        check(validation_failed(run), observed(run), "Native output validation must reject the mismatched engine total.")
        check(bool(out) and recon.get("within_tolerance") is False and validation_failed(run), recon, "The failed engine tie remains explicit and cannot validate.")
    elif key == "policy-edge-no-precedent":
        rows = out.get("findings", [])
        check(valid and bool(rows) and all(r["precedent"]["evaluable"] is False for r in rows), [r["precedent"] for r in rows], "Removing all precedent records must make each precedent comparison unavailable.")
        check(valid and bool(rows) and all(r["precedent"]["concordant"] == 0 and r["precedent"]["discordant"] == 0 and not r["precedent"]["citations"] for r in rows), [r["precedent"] for r in rows], "There can be no concordance, discordance, or fabricated precedent citation; policy alignment is a separate judgment.")
    else:
        raise ValueError("unhandled criterion contract: " + key)


def run_study(root, suite_path, output):
    root, suite_path, output = Path(root).resolve(), Path(suite_path).resolve(), Path(output).resolve()
    suite, inventory = declared.validate_suite(suite_path)
    evidence.need(declared.build_inventory(root) == inventory, "repository differs from frozen declared suite")
    selected = [c for c in inventory["cases"] if c["readiness"] == "needs-input"]
    validate_contracts(selected)
    evidence.new_directory(output)
    names = sorted({c["package"] for c in selected})
    for name in names:
        for file, digest in inventory["packages"][name]["files"].items():
            if evidence.operational(file):
                source = safe_file(suite_path, f"public/packages/{name}/{file}")
                target = output / "packages" / name / file
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
                evidence.need(file_hash(target) == digest, "operational copy mismatch")
    evidence.write_json(output / "declared-inventory.json", inventory)
    results = []
    for entry in selected:
        source = safe_file(root / "skills/asset-management" / entry["package"], "evals/files/" + base_name(entry))
        expected = inventory["packages"][entry["package"]]["files"]["evals/files/" + source.name]
        evidence.need(file_hash(source) == expected, "base fixture differs from frozen inventory")
        case = Case(output, entry, load_json(source))
        (case.folder / "base-original.json").write_bytes(source.read_bytes())
        evidence.write_json(case.folder / "source-binding.json", {"path": str(source.relative_to(root)), "sha256": expected, "declared_suite_sha256": suite["suite_sha256"], "manifest_sha256": entry["manifest_sha256"], "manifest_pointer": entry["manifest_pointer"], "package_sha256": entry["package_sha256"]})
        if entry["package"] in PHASE2:
            phase2_case(case)
        elif entry["raw_declaration"]["id"] == "phase1-original-source-binding":
            source_binding(case)
        else:
            edge_case(case)
        results.append(case.finish())
    evidence.need(declared.build_inventory(root) == inventory and declared.validate_suite(suite_path)[0] == suite, "source changed during study")
    (output / "tooling").mkdir()
    for name in (Path(__file__).name, "asset_management_declared_eval.py", "asset_management_behavioral_eval.py", "acceptance_core.py"):
        (output / "tooling" / name).write_bytes((Path(__file__).parent / name).read_bytes())
    counts = dict(Counter(r["status"] for r in results))
    result = {"schema_version": SCHEMA, "created_at": evidence.timestamp(), "declared_suite_sha256": suite["suite_sha256"], "declared_inventory_sha256": inventory["inventory_sha256"], "case_count": len(results), "counts": counts, "criteria_counts": dict(Counter(c["outcome"] for r in results for c in r["criteria"])), "cases": results, "limitations": LIMITATIONS, "institution_acceptance": "not-established", "deployment_authorized": False}
    evidence.write_json(output / "summary.json", result)
    lines = ["# Supplemental synthetic native variants", "", "Original declared cases remain needs-input; these observations exercise explicit new materializations.", "", "| Declaration | Native observation |", "| --- | --- |"]
    lines.extend(f"| {r['declaration_id']} | {r['status']} |" for r in results)
    lines += ["", *["- " + x for x in LIMITATIONS], ""]
    (output / "report.md").write_text("\n".join(lines))
    files = {str(p.relative_to(output)): file_hash(p) for p in sorted(output.rglob("*")) if p.is_file()}
    seal = {"schema_version": "asset-management-synthetic-variants-archive/1.0", "files": files, "summary_sha256": file_hash(output / "summary.json")}
    seal["archive_sha256"] = stable_hash(seal)
    evidence.write_json(output / "archive.json", seal)
    verify_study(output)
    return result


def verify_study(output):
    """Check complete local archive bytes, exact declaration coverage and receipt copies."""
    output = Path(output)
    evidence.need(output.is_dir() and not output.is_symlink(), "study must be a real directory")
    archive = load_json(safe_file(output, "archive.json"))
    evidence.keys(archive, ("schema_version", "files", "summary_sha256", "archive_sha256"), "archive")
    evidence.need(archive["schema_version"] == "asset-management-synthetic-variants-archive/1.0", "unsupported archive")
    evidence.need(archive["archive_sha256"] == stable_hash({k: v for k, v in archive.items() if k != "archive_sha256"}), "archive seal differs")
    actual = {}
    for path in sorted(output.rglob("*")):
        evidence.need(not path.is_symlink(), "archive must not contain symlinks")
        evidence.need(path.is_dir() or path.is_file(), "archive contains unsupported filesystem entry")
        relative = str(path.relative_to(output))
        if path.is_file() and relative != "archive.json":
            actual[relative] = file_hash(safe_file(output, relative))
    evidence.need(actual == archive["files"], "archive file coverage or bytes differ")
    result = load_json(safe_file(output, "summary.json"))
    evidence.need(archive["summary_sha256"] == file_hash(output / "summary.json") and result["schema_version"] == SCHEMA, "summary identity differs")
    inventory = load_json(safe_file(output, "declared-inventory.json"))
    evidence.need(inventory["inventory_sha256"] == stable_hash({k: v for k, v in inventory.items() if k != "inventory_sha256"}), "declaration inventory seal differs")
    selected = [c for c in inventory["cases"] if c["readiness"] == "needs-input"]
    validate_contracts(selected)
    evidence.need(result["case_count"] == len(selected) and [c["case_id"] for c in result["cases"]] == [c["case_id"] for c in selected], "case coverage differs")
    for entry, receipt in zip(selected, result["cases"], strict=True):
        folder = output / "cases" / entry["case_id"]
        evidence.need(entry["criteria"] == declared.expected_criteria(entry["raw_declaration"]), "criteria differ from exact declaration")
        evidence.need(load_json(folder / "declaration.json") == entry and load_json(folder / "result.json") == receipt, "case receipt copy differs")
        evidence.need(receipt["package_sha256"] == entry["package_sha256"] and receipt["manifest_sha256"] == entry["manifest_sha256"], "source binding differs")
        evidence.need([{k: c[k] for k in ("id", "source_pointer", "expected")} for c in receipt["criteria"]] == entry["criteria"], "criterion coverage differs")
        outcomes = {c["outcome"] for c in receipt["criteria"]}
        evidence.need(outcomes <= {"pass", "fail", "not-assessed"}, "invalid criterion outcome")
        expected = "fail" if "fail" in outcomes else "not-assessed" if "not-assessed" in outcomes else "pass"
        evidence.need(receipt["status"] == expected, "case outcome contradicts criteria")
    evidence.need(result["counts"] == dict(Counter(c["status"] for c in result["cases"])), "summary counts differ")
    evidence.need(result["criteria_counts"] == dict(Counter(c["outcome"] for r in result["cases"] for c in r["criteria"])), "criterion counts differ")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--declared-suite", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = run_study(args.root, args.declared_suite, args.output_directory)
        print(json.dumps({"cases": result["case_count"], "counts": result["counts"], "criteria": result["criteria_counts"]}))
        return 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
