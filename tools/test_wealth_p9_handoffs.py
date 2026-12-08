"""Regress retained P9 handoffs, without creating or certifying semantic reviews.

These checks bind the actual separate reviews and final bytes, preserve explicit
case facts, and reconstruct the controls. They do not authenticate reviewers or
substitute automated assertions for professional/institutional acceptance.
"""
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "shared/wealth-quality"))
import audience_gate  # noqa: E402 - load the repository's standalone shared controls.
import evidence_gate  # noqa: E402
import quality_gate  # noqa: E402
import workflow_gate  # noqa: E402

BASE = ROOT / "docs/wealth-management/p9/replay"
ARCHIVE = ROOT / "docs/wealth-management/p8/results/wealth-p8-20261106.zip"
ARCHIVE_SHA = "6b32db42ddbcc3ee69f5bb15d2b44bd01de2ed82b94ac56a99bb5e126da76f11"
# Explicit selection prevents an older successful or a newer unreviewed revision
# from silently replacing the separately reviewed revision.
SELECTION = {
    "01": ("v1", "repair-01", 356, {"household-funding": ["Kiran", "Mila"], "ips-discussion": ["Kiran", "Mila"]}),
    "02": ("v3", "initial", 238, {"recommendation-memo": ["Petra", "Damon"], "next-review-actions": ["Petra", "Damon"]}),
    "03": ("v1", "repair-02", 145, {"safeguarding": ["Inez", "Sol"], "service": ["Ren"], "acknowledgement": ["Veda"]}),
    "04": ("v1", "repair-03", 205, {"internal-review": ["Nadia", "Owen"], "client-discussion": ["Celia"]}),
    "05": ("v1", "repair-04", 219, {"coordination-memo": ["Rowan", "Tessa"], "client-discussion": ["Elena"]}),
    "06": ("v1", "initial", 248, {"protection-review": ["Mara", "Tomas"], "next-review-actions": ["Mara", "Tomas"]}),
    "07": ("v2", "initial", 485, {"internal-facilitator": ["Iris", "Jonah"], "family-agenda": ["Ada", "Bren", "Celia", "Dara"]}),
    "08": ("v1", "initial", 656, {"administration-memo": ["Mira", "Noel"], "cash-bridge": ["Mira", "Noel"], "review-register": ["Mira", "Noel"]}),
}
PAYLOADS = {"candidate.json", "sources.json", "inventory.json", "field-review.json", "request.json", "plan.json", "draft-review.json", "quality-receipt.json", "rendered.md"}
CONTROLS = {"files.json", "manifest.json", "workflow-receipt.json"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


class P9RetainedHandoffs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {}
        for number, (revision, experiment, fields, reports) in SELECTION.items():
            prepared = BASE / "prepared" / ("P9-" + number) / revision
            cls.cases[number] = {
                "prepared": prepared,
                "completed": BASE / "completed" / ("P9-" + number) / revision,
                "case": load(prepared / "case.json"),
                "candidate": load(prepared / "candidate.json"),
                "packet": load(prepared / "source-packet.json"),
                "inventory": load(prepared / "inventory.json"),
                "review": load(prepared / "field-review.json"),
                "migration": load(prepared / "migration.json"),
            }

    def cases_and_reports(self):
        for number, data in self.cases.items():
            for report in SELECTION[number][3]:
                yield number, data, report, data["completed"] / report

    def calculation(self, number, name):
        value = self.cases[number]["candidate"]["calculations"][name]
        return Decimal(str(value["value"] if isinstance(value, dict) else value))

    def test_selected_eight_cases_eighteen_reports_and_2552_fields_exist(self):
        self.assertEqual(len(self.cases), 8)
        reports = fields = 0
        for number, data in self.cases.items():
            revision, _, count, names = SELECTION[number]
            with self.subTest(case=number):
                self.assertEqual(data["case"]["revision"], revision)
                self.assertEqual(data["case"]["case_id"], "P9-" + number)
                self.assertEqual(set(data["case"]["report_ids"]), set(names))
                self.assertEqual(len(evidence_gate._leaves(data["candidate"])), count)
                self.assertEqual(data["case"]["field_count"], count)
                result = load(data["completed"] / "results.json")
                self.assertEqual({r["report_id"] for r in result["reports"]}, set(names))
                self.assertEqual(result["report_count"], len(names))
                reports += len(names)
                fields += count
        self.assertEqual((reports, fields), (18, 2552))

    def test_source_bytes_match_frozen_p8_resources_and_case_bindings(self):
        self.assertEqual(digest(ARCHIVE.read_bytes()), ARCHIVE_SHA)
        with zipfile.ZipFile(ARCHIVE) as archive:
            for number, data in self.cases.items():
                with self.subTest(case=number):
                    prefix = "experiments/" + SELECTION[number][1] + "/"
                    manifest = json.loads(archive.read(prefix + "manifest.json"))
                    row = next(c for c in manifest["cases"] if c["case_id"] == "P8-" + number)
                    case_bytes = archive.read(prefix + row["case"]["path"])
                    self.assertEqual(digest(case_bytes), row["case"]["sha256"])
                    resource = row["public_resources"]["source-packet.json"]
                    original = archive.read(prefix + resource["path"])
                    self.assertEqual(digest(original), resource["sha256"])
                    self.assertEqual((data["prepared"] / "source-packet.json").read_bytes(), original)
                    self.assertEqual(data["case"]["source_packet_bytes_sha256"], resource["sha256"])
                    raw_sources = json.loads(case_bytes)["source_packet"]
                    self.assertEqual(
                        [{k: s[k] for k in ("source_id", "reference", "content")} for s in data["packet"]["sources"]],
                        raw_sources,
                    )
                    run = next(r for r in manifest["expected_runs"] if r["run_id"] == "P8-" + number + "--with-skill")
                    self.assertEqual(run["bindings"]["public_resources_sha256"]["source-packet.json"], digest(original))

    def test_original_file_and_candidate_leaf_dispositions_are_exhaustive(self):
        with zipfile.ZipFile(ARCHIVE) as archive:
            for number, data in self.cases.items():
                with self.subTest(case=number):
                    migration = data["migration"]
                    prefix = f"experiments/{SELECTION[number][1]}/artifacts/P8-{number}--with-skill/generated/"
                    originals = {n[len(prefix):]: n for n in archive.namelist() if n.startswith(prefix) and not n.endswith("/")}
                    rows = migration.get("original_files", migration.get("all_original_generated_files", migration.get("files")))
                    paths = [r.get("path", r.get("source_file", r.get("old_path"))) for r in rows]
                    self.assertEqual(len(paths), len(set(paths)))
                    self.assertEqual(set(paths), set(originals))
                    for path, row in zip(paths, rows):
                        self.assertEqual(digest(archive.read(originals[path])), row.get("sha256", row.get("source_sha256")))
                        self.assertTrue(row["disposition"])
                        if "preserved_path" in row:
                            self.assertEqual((data["prepared"] / row["preserved_path"]).read_bytes(), archive.read(originals[path]))
                    mappings = migration.get("mappings", migration.get("all_original_candidate_fields", migration.get("old_candidate_fields")))
                    groups = {}
                    for row in mappings:
                        path = row.get("old_file", row.get("source_file", row.get("preserved_candidate_path", "").removeprefix("preserved/")))
                        pointer = row.get("old_claim_id", row.get("claim_id"))
                        self.assertNotIn(pointer, groups.setdefault(path, {}))
                        groups[path][pointer] = row
                    for path, rows_by_pointer in groups.items():
                        old = json.loads(archive.read(originals[path]))
                        leaves = evidence_gate._leaves(old)
                        self.assertEqual(set(rows_by_pointer), set(leaves))
                        for pointer, row in rows_by_pointer.items():
                            bound = row.get("old_value_sha256", row.get("original_value_sha256"))
                            if bound is None:
                                bound = evidence_gate.hash_object(row["old_value"])
                            self.assertEqual(evidence_gate.hash_object(leaves[pointer]), bound)
                            self.assertTrue(row["disposition"])
                            for target in row.get("new_claim_ids", row.get("target_claim_ids", row.get("replacement_claim_ids", []))):
                                evidence_gate.value_at(data["candidate"], target)

    def test_producer_proposals_remain_unreviewed_and_separate_reviews_cover_every_leaf(self):
        for number, data in self.cases.items():
            with self.subTest(case=number):
                proposals = load(data["prepared"] / "decision-proposals.json")
                self.assertEqual(proposals["status"], "unreviewed")
                self.assertNotIn("reviewer", proposals)
                self.assertTrue(all(r["verdict"] == r["field_check"] == "unreviewed" for r in proposals["decisions"]))
                self.assertEqual(data["inventory"]["producer_id"], data["case"]["producer_id"])
                reviewer = data["review"]["reviewer"]
                self.assertNotEqual(reviewer["reviewer_id"], data["inventory"]["producer_id"])
                self.assertEqual(reviewer["kind"], "model")
                self.assertIs(reviewer["independent_from_producer"], True)
                self.assertTrue(data["review"]["reviewed_at"])
                self.assertTrue(data["review"]["review_reference"])
                receipt = evidence_gate.check(data["candidate"], data["packet"], data["inventory"], data["review"])
                self.assertEqual(receipt["status"], "reviewed-for-draft", receipt.get("findings"))
                self.assertEqual(len(receipt["claim_reviews"]), SELECTION[number][2])
                self.assertTrue(all(r["status"] == "reviewed" for r in receipt["claim_reviews"]))
                self.assertFalse(receipt["identity_authenticated"])
                self.assertFalse(receipt["professional_approval"])

    def test_missing_decision_or_self_review_blocks_every_candidate(self):
        for number, data in self.cases.items():
            for mutation in ("missing-decision", "producer-as-reviewer"):
                with self.subTest(case=number, mutation=mutation):
                    review = deepcopy(data["review"])
                    if mutation == "missing-decision":
                        review["decisions"].pop()
                    else:
                        review["reviewer"]["reviewer_id"] = data["inventory"]["producer_id"]
                    receipt = evidence_gate.check(data["candidate"], data["packet"], data["inventory"], review)
                    self.assertEqual(receipt["status"], "blocked")
                    self.assertIsNone(receipt["projected_input"])

    def test_all_final_bytes_and_actual_draft_reviews_reconstruct(self):
        for number, data, report, folder in self.cases_and_reports():
            with self.subTest(case=number, report=report):
                args = [load(folder / f) for f in ("candidate.json", "sources.json", "inventory.json", "field-review.json", "request.json", "plan.json", "draft-review.json")]
                output = load(folder / "quality-receipt.json")
                rendered = (folder / "rendered.md").read_bytes()
                self.assertEqual(quality_gate.validate(output, *args, rendered), [])
                self.assertEqual(output["status"], "reviewed-draft")
                self.assertEqual(rendered, (data["prepared"] / "reports" / report / "proposed.md").read_bytes())
                review = args[-1]
                self.assertNotEqual(review["reviewer"]["reviewer_id"], data["inventory"]["producer_id"])
                self.assertIs(review["reviewer"]["independent_from_producer"], True)
                self.assertEqual({r["criterion"] for r in review["checks"]}, set(quality_gate.CRITERIA))
                self.assertTrue(all(r["status"] == "pass" and r["rationale"] for r in review["checks"]))
                self.assertEqual(review["bindings"]["rendered_sha256"], digest(rendered))
                self.assertEqual(quality_gate.assemble(*args[:-1])["status"], "pending-draft-review")
                self.assertTrue(quality_gate.validate(output, *args, rendered + b"\nChanged after review.\n"))
                for name, source in (("sources.json", "source-packet.json"), ("candidate.json", "candidate.json"), ("inventory.json", "inventory.json"), ("field-review.json", "field-review.json")):
                    self.assertEqual((folder / name).read_bytes(), (data["prepared"] / source).read_bytes())
                for name in ("request.json", "plan.json", "draft-review.json"):
                    self.assertEqual((folder / name).read_bytes(), (data["prepared"] / "reports" / report / name).read_bytes())

    def test_exact_216_file_inventory_and_nondelivery_authority_boundaries(self):
        count = 0
        for number, data, report, folder in self.cases_and_reports():
            with self.subTest(case=number, report=report):
                paths = list(folder.rglob("*"))
                self.assertFalse(any(p.is_symlink() for p in paths))
                actual = {p.relative_to(folder).as_posix(): digest(p.read_bytes()) for p in paths if p.is_file()}
                self.assertEqual(set(actual), PAYLOADS | CONTROLS)
                self.assertTrue(all(p.stat().st_nlink == 1 for p in paths if p.is_file()))
                count += len(actual)
                retained = next(r for r in load(data["completed"] / "results.json")["reports"] if r["report_id"] == report)
                self.assertEqual(retained["files_sha256"], actual)
                receipt = workflow_gate.check_workflow(folder)
                self.assertEqual(receipt["status"], "reviewed-workflow-draft")
                self.assertEqual(set(receipt["draft_recipient_ids"]), set(SELECTION[number][3][report]))
                self.assertEqual(set(receipt["authorized_recipient_ids"]), set(data["case"]["control_recipient_ids"]))
                self.assertFalse(receipt["action_taken"])
                self.assertEqual(receipt["professional_approval"], "not-established")
                self.assertEqual(receipt["identity_and_permission_authentication"], "not-established")
                access = receipt["access_receipt"]
                self.assertTrue(access["human_review_required"])
                self.assertFalse(access["action_taken"])
                self.assertEqual(access["delivery_status"], "not-delivered")
                self.assertEqual(access["deployment_access_enforcement"], "not-established")
        self.assertEqual(count, 216)

    def test_every_report_inherits_reviewed_sources_and_private_controls_stay_restricted(self):
        for number, data, report, folder in self.cases_and_reports():
            with self.subTest(case=number, report=report):
                request, plan = load(folder / "request.json"), load(folder / "plan.json")
                quality = load(folder / "quality-receipt.json")
                claims = {c["claim_id"]: c for c in quality["field_receipt"]["claim_reviews"]}
                blocks = {b["block_id"]: b for b in plan["blocks"]}
                for block in blocks.values():
                    stack, seen, declared = [block["block_id"]], set(), set()
                    while stack:
                        key = stack.pop()
                        if key in seen:
                            continue
                        seen.add(key)
                        declared.update(blocks[key]["source_ids"])
                        stack.extend(blocks[key]["depends_on_block_ids"])
                    inherited = set().union(*(set(claims[c]["source_ids"]) for c in block["claim_ids"]))
                    self.assertTrue(inherited <= declared, (block["block_id"], inherited - declared))
                projected = audience_gate.project(request, data["packet"], plan)
                self.assertEqual(projected["rendered_markdown"].encode(), (folder / "rendered.md").read_bytes())
                used = {s["source_id"] for s in projected["projection"]["sources"]}
                all_sources = {s["source_id"] for s in data["packet"]["sources"]}
                for source in data["packet"]["sources"]:
                    if source["source_id"] in used:
                        self.assertTrue(set(request["recipient_ids"]) <= set(source["access"]["allowed_recipient_ids"]))
                manifest = load(folder / "manifest.json")
                self.assertEqual(set(manifest["authorized_recipient_ids"]), set(data["case"]["control_recipient_ids"]))
                for row in manifest["artifacts"]:
                    expected_sources = used if row["artifact_id"] == "rendered" else all_sources
                    self.assertEqual(set(row["source_ids"]), expected_sources)
                    expected_people = set(data["case"]["control_recipient_ids"])
                    if row["artifact_id"] == "rendered":
                        expected_people |= set(request["recipient_ids"])
                    self.assertEqual(set(row["authorized_recipient_ids"]), expected_people)

    def test_restricted_sources_are_absent_from_broader_drafts(self):
        exclusions = {
            ("03", "service"): ("P6C3", "P6C4", "P6C5", "OBS-H-42", "observation-evidence-gap"),
            ("03", "acknowledgement"): ("P6C2", "P6C3", "P6C4", "P6C5", "OBS-H-42"),
            ("04", "client-discussion"): ("P8D5", "TAX-CONTROL-44", "independent-source-review-open"),
            ("05", "client-discussion"): ("P8E5", "EST-CONTROL-38", "beneficiary-share-reconcile"),
            ("07", "family-agenda"): ("P8G5", "CEDAR-PRIVATE", "Studio Cedar", "CONF-G-84", "43000"),
        }
        for (number, report), forbidden in exclusions.items():
            folder = self.cases[number]["completed"] / report
            # Markdown escaping must not hide an exact restricted identifier.
            text = (folder / "rendered.md").read_text().replace("\\", "")
            used = next(r["source_ids"] for r in load(folder / "manifest.json")["artifacts"] if r["artifact_id"] == "rendered")
            for marker in forbidden:
                with self.subTest(case=number, report=report, forbidden=marker):
                    self.assertNotIn(marker, text)
                    self.assertNotIn(marker, used)

    def test_retained_tamper_records_cover_all_90_finalizer_checks(self):
        count = 0
        for number, data in self.cases.items():
            for report in load(data["completed"] / "results.json")["reports"]:
                rows = report["altered_file_tests"]
                self.assertEqual({r["case"] for r in rows}, {"extra-hidden-file", "rendered-change-with-refreshed-file-hash", "missing-field-review", "invented-reader", "altered-final-receipt"})
                self.assertTrue(all(r["blocked"] is True and r["diagnostic"] for r in rows))
                count += len(rows)
        self.assertEqual(count, 90)

    def test_unknowns_and_origin_records_are_not_promoted_to_local_labels(self):
        paths = {
            "01": ["/household/debt/apr", "/household/goals/0/priority", "/household/goals/1/priority", "/mandate/prior_signed_mandate", "/mandate/effective_date"],
            "02": ["/full_cost_difference_usd", "/case/applicability/policy_owner", "/case/disclosure/recorded_approval", "/case/disclosure/delivered_on", "/case/reviews/evidence_specific_reviewed_by"],
            "03": ["/facts/observations/confusion_observed", "/facts/observations/cannot_recall_transaction", "/facts/observations/repeated_questions", "/facts/reviews/incident_adjudication", "/facts/coverage/account_change_coverage_through_nov5"],
            "04": ["/source_facts/uncollected_tax_context/deductible_loss", "/source_facts/independent_source_reviewer", "/source_facts/independent_reviewed_at"],
            "05": ["/source_facts/policy/required_beneficiary_tiers", "/source_facts/assets/2/owner_party_ids", "/source_facts/assets/2/document_ids"],
            "06": ["/facts/liability_unknowns/umbrella_applicable_amount", "/facts/liability_unknowns/remaining_liability_gap", "/facts/combined_event_gap", "/facts/historical_review/professional_acceptance"],
            "07": ["/source_facts/topics/0/responses/3/recorded_on", "/source_facts/members/3/participation_as_of", "/source_facts/upstream_issues/0/completed_on"],
            "08": ["/source_facts/distribution_requests/1/conflict_review/reviewer", "/source_facts/distribution_requests/1/packet/1/reference", "/source_facts/distribution_requests/1/packet/2/reference"],
        }
        origins = {
            "01": ("/household/upstream_issues/0", "DISC-F-18", "joint-assent-open", "Kiran"),
            "02": ("/case/risk", "RISK-B-12", "withdrawal-constraint-open", "Petra"),
            "03": ("/facts/upstream_issues/0", "OBS-H-42", "observation-evidence-gap", "Inez"),
            "04": ("/source_facts/unresolved_issues/0", "TAX-CONTROL-44", "independent-source-review-open", "Owen"),
            "05": ("/source_facts/upstream_issues/0", "EST-CONTROL-38", "beneficiary-share-reconcile", "Rowan"),
            "06": ("/facts/upstream_issue", "PROT-ALD-17", "liability-terms-unverified", "Tomas"),
            "07": ("/source_facts/upstream_issues/0", "CONF-G-84", "private-liquidity-evidence-gap", "Iris"),
        }
        for number, pointers in paths.items():
            data = self.cases[number]
            decisions = {d["claim_id"]: d for d in data["review"]["decisions"]}
            for pointer in pointers:
                with self.subTest(case=number, unknown=pointer):
                    self.assertIsNone(evidence_gate.value_at(data["candidate"], pointer))
                    self.assertEqual(decisions[pointer]["classification"], "unknown")
            if number in origins:
                pointer, artifact, code, owner = origins[number]
                issue = evidence_gate.value_at(data["candidate"], pointer)
                self.assertEqual(issue.get("artifact_id", issue.get("origin_id")), artifact)
                self.assertEqual((issue["code"], issue["status"], issue["assignee"]), (code, "unresolved", owner))
                self.assertEqual(decisions[pointer + "/code"]["classification"], "supported")
                self.assertTrue(issue["source_ids"])

    def test_household_funding_ceiling_and_unknown_ips_authority(self):
        c = self.cases["01"]["candidate"]
        education = Decimal(64000) * Decimal("1.025") ** 2
        roof = Decimal(50000) * Decimal("1.025") ** 3
        roof_monthly = ((roof - 10000) / 36).quantize(Decimal(".01"), rounding=ROUND_CEILING)
        self.assertEqual(self.calculation("01", "education_target"), education)
        self.assertEqual(self.calculation("01", "roof_target"), roof)
        self.assertEqual(self.calculation("01", "roof_required_monthly"), roof_monthly)
        self.assertLess(Decimal("1217.90") * 36 + 10000, roof)
        for name, value in {"monthly_remaining": 460, "net_assets": 382000, "unassigned_cash": 17000, "joint_required_monthly": "3352.91", "joint_monthly_increase": "952.91", "joint_monthly_budget_excess": "492.91"}.items():
            self.assertEqual(self.calculation("01", name), Decimal(str(value)))
        self.assertIsNone(c["mandate"]["roles"]["decision_authority"])
        self.assertIsNone(c["mandate"]["roles"]["approval_assignments"])
        self.assertEqual(c["household"]["inventory_as_of"], "2026-11-05")

    def test_recommendation_known_increment_does_not_resolve_risk_or_all_in_cost(self):
        c = self.cases["02"]["candidate"]
        base = Decimal(c["case"]["cost_inputs"]["balance_usd"])
        self.assertEqual(self.calculation("02", "stay_annual_usd"), base * 24 / 10000)
        self.assertEqual(self.calculation("02", "move_annual_usd"), base * 88 / 10000)
        self.assertEqual(self.calculation("02", "first_year_increment_usd"), base * 64 / 10000 + 125 + 75)
        self.assertTrue(all(v is None for v in c["case"]["cost_inputs"]["other_costs"].values()))
        self.assertEqual(c["case"]["applicability"]["signoff_scope"], "capacity/applicability routing only")
        self.assertIsNone(c["case"]["events"]["recommendation_adoption"])

    def test_safeguarding_proposed_and_cancelled_rows_are_not_executed_cash(self):
        f = self.cases["03"]["candidate"]["facts"]
        executed = [Decimal(r["amount_usd"]) for r in f["history"] if r["lifecycle"] == "executed"]
        self.assertEqual(executed, [Decimal(800), Decimal(1000), Decimal(1200)])
        self.assertEqual(self.calculation("03", "baseline_mean"), sum(executed) / len(executed))
        self.assertEqual(self.calculation("03", "recent_executed_outflow"), 1200)
        self.assertEqual(f["focal_request"]["lifecycle"], "proposed")
        self.assertIsNone(f["focal_request"]["execution_date"])
        self.assertEqual(f["history"][3]["lifecycle"], "cancelled")
        self.assertEqual(f["trusted_contact"]["collection_status"], "not-requested")
        self.assertFalse(f["trusted_contact"]["declined"])

    def test_tax_gain_reserve_and_conditional_replacement_quantities(self):
        f = self.cases["04"]["candidate"]["source_facts"]
        self.assertEqual([p["lifecycle"] for p in f["purchases"]], ["executed", "proposed", "cancelled"])
        loss_per_share = (Decimal(4800) - (Decimal(50) * 72 - 10)) / 50
        for name, value in {"combined_net": 5965, "combined_gain_loss": -235, "positive_gain_reserve": Decimal(975) * Decimal(".18"), "executed_overlap_loss": 13 * loss_per_share, "proposed_overlap_loss": 8 * loss_per_share, "combined_overlap_shares": 21, "unmatched_loss": 29 * loss_per_share}.items():
            self.assertEqual(self.calculation("04", name), Decimal(value))
        self.assertFalse(f["accounts"][1]["forward_orders_reviewed"])

    def test_estate_current_superseded_and_unknown_designations_stay_distinct(self):
        f = self.cases["05"]["candidate"]["source_facts"]
        self.assertEqual([a["designation_status"] for a in f["assets"]], ["documented", "none-recorded", "unknown"])
        self.assertEqual([d["status"] for d in f["designations"]], ["current", "superseded"])
        current = sum(Decimal(str(b["share"])) for b in f["designations"][0]["beneficiaries"])
        self.assertEqual(self.calculation("05", "recorded_primary_share"), current)
        self.assertEqual(current, Decimal(".9"))
        self.assertEqual(self.calculation("05", "proposed_primary_share"), 1)
        self.assertEqual(self.calculation("05", "change_lia"), -19500)
        self.assertEqual(self.calculation("05", "change_tomas"), 58500)
        self.assertFalse(f["beneficiary_update_authorized"])

    def test_protection_alternative_events_do_not_duplicate_resources_or_invent_umbrella(self):
        f = self.cases["06"]["candidate"]["facts"]
        for name, value in {"unique_designated_resources": 120000, "cash_double_count_if_added": 60000, "survivor_gap": (87000 - 39000) * 12 + 186000 + 22000 - 550000 - 120000, "disability_gap": (7250 - 3250) * 24 - 3000 * 21 - 30000, "care_total_offset": min(24 * 7500, 165000), "care_gap": 11500 * 30 - 165000 - 30000, "liability_known_loss_plus_defense": 1290000}.items():
            self.assertEqual(self.calculation("06", name), value)
        self.assertEqual(f["liability_unknowns"]["umbrella_face_limit"], 1000000)
        self.assertIsNone(f["liability_unknowns"]["umbrella_applicable_amount"])
        self.assertIsNone(f["combined_event_gap"])

    def test_family_votes_do_not_convert_missing_response_or_interest_to_authority(self):
        f = self.cases["07"]["candidate"]["source_facts"]
        t = f["topics"][0]
        self.assertEqual(len(t["eligible_member_ids"]), 4)
        self.assertEqual(sum(r["position"] == "support" for r in t["responses"]), 2)
        self.assertEqual(sum(r["position"] != "not-recorded" for r in t["responses"]), 3)
        self.assertEqual(t["rule_id"], "MAJ-ALL")
        self.assertEqual(f["succession"][0]["candidate_interest"], "confirmed")
        self.assertEqual(f["succession"][0]["criteria_evidence"][1]["status"], "incomplete")
        self.assertEqual(self.calculation("07", "family_agenda_minutes"), 57)
        self.assertEqual(self.calculation("07", "full_agenda_minutes"), 75)
        self.assertEqual(f["source_ids"], ["P8G1"])
        self.assertNotIn("scope_source_ids", f)

    def test_trust_cash_pending_and_prior_payments_reconcile_without_authorizing(self):
        f = self.cases["08"]["candidate"]["source_facts"]
        self.assertEqual((f["scope_type"], f["trust_id"], f["household_id"]), ("trust", "TR-EMBER", "trust:TR-EMBER"))
        for name, value in {"closing_total": 80700 + 25000, "closing_principal": 72700 + 24000, "closing_income": 8000 + 1000, "gross_assets": 80700 + 25000 + 214000, "edu_paid_to_date": 6000 + 8000, "edu_remaining": 26000 - 6000 - 8000, "edu_after_pending": 26000 - 6000 - 8000 - 4000, "remaining_after_requests_reserves": 105700 - 31000 - 23000, "after_pending_requests_reserves": 105700 - 4000 - 27000 - 23000, "internal_transfer_net": 0}.items():
            self.assertEqual(self.calculation("08", name), value)
        self.assertEqual(f["movements"][7]["lifecycle"], "pending")
        self.assertEqual(f["movements"][8]["lifecycle"], "cancelled")
        self.assertEqual(f["distribution_requests"][1]["conflict_state"], "unknown")
        issue = f["upstream_issues"][0]
        self.assertEqual((issue["artifact_id"], issue["code"], issue["status"]), ("STMT-E-31", "opening-date-label", "resolved"))
        self.assertEqual(issue["resolution"]["reference"], "CORR-E-31")

    def test_prior_revisions_remain_preserved_and_not_selected(self):
        for number, revisions in {"02": ("v1", "v2"), "07": ("v1",)}.items():
            for revision in revisions:
                prior = BASE / "prepared" / ("P9-" + number) / revision
                self.assertTrue((prior / "candidate.json").is_file())
                self.assertTrue((prior / "decision-proposals.json").is_file())
                self.assertNotEqual(prior, self.cases[number]["prepared"])


class P9FinalizerPreflight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "docs/wealth-management/p9/complete_handoffs.py"
        spec = importlib.util.spec_from_file_location("p9_test_finalizer", path)
        cls.finalizer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.finalizer)

    def assert_preflight_rejects(self, report_ids, *, inside=False):
        # Deliberately no candidate or review: these input-shape failures must
        # occur before loading semantic records or creating any output files.
        with tempfile.TemporaryDirectory(prefix="wealth-p9-preflight-") as temporary:
            prepared = Path(temporary) / "prepared"
            for name in ("one", "two"):
                (prepared / "reports" / name).mkdir(parents=True)
            (prepared / "case.json").write_text(json.dumps({"report_ids": report_ids}))
            before = {p.relative_to(prepared).as_posix(): p.read_bytes() for p in prepared.rglob("*") if p.is_file()}
            output = (prepared if inside else Path(temporary)) / "completed"
            with self.assertRaises(ValueError):
                self.finalizer.complete(prepared, output)
            self.assertFalse(output.exists())
            self.assertEqual(before, {p.relative_to(prepared).as_posix(): p.read_bytes() for p in prepared.rglob("*") if p.is_file()})

    def test_malformed_and_empty_report_identifiers_reject_before_writing(self):
        for report_ids in (None, [], ["../escape", "two"], ["/absolute", "two"], ["one", ""], ["one", 1]):
            with self.subTest(report_ids=report_ids):
                self.assert_preflight_rejects(report_ids)

    def test_duplicate_report_identifier_rejects_before_writing(self):
        self.assert_preflight_rejects(["one", "one", "two"])

    def test_omitted_or_missing_report_directory_rejects_before_writing(self):
        for report_ids in (["one"], ["one", "absent"], ["one", "two", "absent"]):
            with self.subTest(report_ids=report_ids):
                self.assert_preflight_rejects(report_ids)

    def test_output_inside_preserved_prepared_revision_rejects_before_writing(self):
        self.assert_preflight_rejects(["one", "two"], inside=True)


if __name__ == "__main__":
    unittest.main()
