"""P10 lot conservation, partial evidence and draft-only transition regressions.

Uses the released P4 omission and separate synthetic arithmetic variations. No
held-out P10 writer case, generated answer or semantic review is imported.
"""
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "skills/wealth-management/portfolio-rebalancing-assistant"


def request():
    source_ids = ["account", "position", "lot", "quote-x", "quote-y", "target", "intent", "policy", "sale", "buy", "allocation", "issue", "unused"]
    cites = lambda name: {"source_ids": [name]}
    return {
        "schema_version": "wealth-p0-v1", "request_id": "P10-LOT-REPLAY", "household_id": "HH-ELM",
        "as_of": "2026-09-17", "engagement": {"capacity": "advisory", "jurisdiction": "US"},
        "sources": [{"source_id": name, "reference": "synthetic:P4-arithmetic:" + name,
                     "owner": "synthetic-record-owner", "as_of": "2026-09-17", "valid_until": "2026-09-30"} for name in source_ids],
        "account": {"account_id": "TAX-ELM", "currency": "USD", "taxable": True, **cites("account")},
        "portfolio": {"cash": 1000, "reported_total_value": 6000, "positions_complete": True,
                      "positions": [{"security_id": "LOSS-X", "quantity": 100, "reported_market_value": 5000,
                                     "reported_cost_basis": 7000, "lots": [{"lot_id": "LX1", "quantity": 100,
                                     "cost_basis": 7000, "acquired_on": "2024-01-02", **cites("lot")}], **cites("position")}], **cites("position")},
        "universe": [{"security_id": "LOSS-X", "currency": "USD", "price": 50, "quote_on": "2026-09-17",
                      "quantity_increment": 1, "fee_bps": 0, "fixed_fee": 10, "settles_on": "2026-09-21", "tax_identity_group": "GX", **cites("quote-x")},
                     {"security_id": "NEW-Y", "currency": "USD", "price": 20, "quote_on": "2026-09-17",
                      "quantity_increment": 1, "fee_bps": 0, "fixed_fee": 10, "settles_on": "2026-09-18", "tax_identity_group": None, **cites("quote-y")}],
        "target": {"target_id": "TARGET-E2", "version": "2", "selection_reference": "synthetic:selected-target",
                   "cash_weight": .1, "allocations": [{"security_id": "LOSS-X", "weight": .4, **cites("target")},
                                                       {"security_id": "NEW-Y", "weight": .5, **cites("target")}], **cites("target")},
        "policy": {"policy_id": "TR-ELM", "version": "3", "owner": "synthetic-policy-owner", "max_order_notional": 10000,
                   "max_sell_turnover": .6, "minimum_cash": 0, "max_position_weight": .8, "drift_tolerance_weight": .2,
                   "restrictions": [{"security_id": name, "buy_allowed": True, "sell_allowed": True, **cites("policy")} for name in ("LOSS-X", "NEW-Y")], **cites("policy")},
        "intent": {"mode": "validate", "reason": "Synthetic replay of the released P4 lot omission", "trade_date": "2026-09-17",
                   "lot_selection": "specified", "settlement_policy": "same-day-netting", "transaction_cost_budget": 20, **cites("intent")},
        "trades": [{"trade_id": "SELL-X", "security_id": "LOSS-X", "side": "sell", "quantity": 60, "fee_amount": 10,
                    "settles_on": "2026-09-21", "lot_allocations": [{"lot_id": "LX1", "quantity": 60, **cites("allocation")}], **cites("sale")},
                   {"trade_id": "BUY-Y", "security_id": "NEW-Y", "side": "buy", "quantity": 150, "fee_amount": 10,
                    "settles_on": "2026-09-18", "lot_allocations": [], **cites("buy")}],
        "upstream_issues": [{"artifact_id": "TRANSITION-ELM-2", "code": "settlement-sequence",
                             "message": "Buy settles before the proposed sale; no bridge funding evidence supplied.",
                             "status": "unresolved", **cites("issue")}],
    }


def cli(name, doc):
    return subprocess.run([sys.executable, "-B", str(PACKAGE / "scripts" / name)],
                          input=json.dumps(doc), text=True, capture_output=True)


def compute(doc):
    result = cli("calculate_or_transform.py", doc)
    if result.returncode:
        raise AssertionError(result.stdout + result.stderr)
    return json.loads(result.stdout)


def decimal(row, key):
    return Decimal(row[key])


class P10LotBridgeTests(unittest.TestCase):
    def setUp(self):
        self.doc = request()

    def bridge(self):
        return compute(self.doc)["result"]["lot_bridge"]

    def test_released_p4_lot_conservation_and_signed_loss(self):
        out = compute(self.doc)
        bridge = out["result"]["lot_bridge"]
        lot = bridge["existing_lots"][0]
        expected = {"before_quantity": "100", "sold_quantity": "60", "after_quantity": "40",
                    "before_unadjusted_basis": "7000", "allocated_unadjusted_basis": "4200", "after_unadjusted_basis": "2800",
                    "before_market_value": "5000", "after_market_value": "2000", "gross_sale_proceeds": "3000", "gross_gain_loss": "-1200"}
        self.assertEqual({key: lot[key] for key in expected}, expected)
        trade = bridge["trade_reconciliations"][0]
        self.assertEqual(trade["net_gain_loss_before_tax_adjustments"], "-1210")
        self.assertEqual(trade["fee_at_trade_level"], "10")
        self.assertEqual(trade["net_cash_change"], "2990")
        self.assertTrue(lot["basis_reconciled"])
        self.assertEqual(cli("validate_output.py", out).returncode, 0)

    def test_new_buy_has_local_identity_and_no_inferred_tax_basis(self):
        buy = self.bridge()["modeled_buys"][0]
        self.assertEqual(buy["modeled_lot_key"], {"kind": "proposed-buy", "trade_id": "BUY-Y"})
        self.assertIsNone(buy["custodian_lot_id"])
        self.assertIsNone(buy["tax_cost_basis"])
        self.assertEqual((buy["quantity"], buy["acquisition_notional_excluding_fees"], buy["cash_debit"]), ("150", "3000", "3010"))
        self.assertEqual(buy["lifecycle"], "proposed")

    def test_cash_settlement_and_origin_are_not_cleared_by_lot_reconciliation(self):
        out = compute(self.doc)
        self.assertEqual(out["result"]["post_cash"], 980)
        self.assertEqual(out["result"]["post_nav"], 5980)
        self.assertEqual(out["result"]["settlement_ledger"][0]["closing_cash"], -2010)
        self.assertTrue({"settlement-funding", "upstream-unresolved"} <= {f["code"] for f in out["findings"]})
        self.assertEqual(out["result"]["handoff_context"]["upstream_issues"], self.doc["upstream_issues"])
        self.assertEqual(out["status"], "needs-data")
        self.assertFalse(out["action_taken"])

    def test_complete_security_quantities_match_remaining_and_modeled_lots(self):
        rows = {r["security_id"]: r for r in self.bridge()["security_reconciliations"]}
        self.assertEqual(rows["LOSS-X"]["after_lot_quantity"], "40")
        self.assertEqual(rows["NEW-Y"]["after_lot_quantity"], "150")
        for row in rows.values():
            self.assertTrue(row["quantity_bridge_complete"])
            self.assertEqual(row["quantity_variance"], "0")
            self.assertIsNone(row["after_tax_cost_basis"])

    def test_full_sale_keeps_depleted_source_lot(self):
        sale = self.doc["trades"][0]
        sale["quantity"] = sale["lot_allocations"][0]["quantity"] = 100
        row = self.bridge()["existing_lots"][0]
        self.assertEqual((row["after_quantity"], row["after_unadjusted_basis"]), ("0", "0"))
        self.assertEqual(row["allocated_unadjusted_basis"], "7000")

    def test_untouched_lot_is_retained_with_zero_disposition(self):
        self.doc["trades"] = [self.doc["trades"][1]]
        row = self.bridge()["existing_lots"][0]
        self.assertEqual(row["state"], "unchanged-supplied-lot")
        self.assertEqual((row["sold_quantity"], row["after_quantity"], row["after_unadjusted_basis"]), ("0", "100", "7000"))
        self.assertEqual(row["trade_ids"], [])

    def test_cumulative_rounded_basis_keeps_full_disposal_residual(self):
        position = self.doc["portfolio"]["positions"][0]
        position.update(quantity=3, reported_market_value=150, reported_cost_basis=10)
        position["lots"][0].update(quantity=3, cost_basis=10)
        self.doc["portfolio"]["reported_total_value"] = 1150
        sale = self.doc["trades"][0]
        sale["quantity"] = sale["lot_allocations"][0]["quantity"] = 1
        self.doc["trades"] = [{**deepcopy(sale), "trade_id": "SALE-" + str(i)} for i in range(3)]
        bridge = self.bridge()
        self.assertEqual([r["allocated_unadjusted_basis"] for r in bridge["trade_reconciliations"]], ["3.33333333", "3.33333334", "3.33333333"])
        self.assertEqual(sum(decimal(r, "allocated_unadjusted_basis") for r in bridge["trade_reconciliations"]), 10)
        self.assertEqual(bridge["existing_lots"][0]["after_unadjusted_basis"], "0")
        self.assertEqual(bridge["method"]["rounding"], "ROUND_HALF_UP")

    def test_fractional_sale_conserves_quantity_and_basis(self):
        position = self.doc["portfolio"]["positions"][0]
        position.update(quantity=1.5, reported_market_value=75, reported_cost_basis=120)
        position["lots"][0].update(quantity=1.5, cost_basis=120)
        self.doc["portfolio"]["reported_total_value"] = 1075
        self.doc["universe"][0]["quantity_increment"] = .25
        sale = self.doc["trades"][0]
        sale["quantity"] = sale["lot_allocations"][0]["quantity"] = .25
        row = self.bridge()["existing_lots"][0]
        self.assertEqual((row["after_quantity"], row["allocated_unadjusted_basis"], row["after_unadjusted_basis"]), ("1.25", "20", "100"))

    def test_large_finite_source_basis_does_not_crash_decimal_quantization(self):
        position = self.doc["portfolio"]["positions"][0]
        position["reported_cost_basis"] = position["lots"][0]["cost_basis"] = 1e100
        row = self.bridge()["existing_lots"][0]
        self.assertEqual(decimal(row, "allocated_unadjusted_basis"), Decimal("6e99"))
        self.assertEqual(decimal(row, "after_unadjusted_basis"), Decimal("4e99"))

    def test_separate_source_lots_are_never_position_averaged(self):
        position = self.doc["portfolio"]["positions"][0]
        position["lots"] = [{**position["lots"][0], "quantity": 50, "cost_basis": 2000},
                            {**position["lots"][0], "lot_id": "LX2", "quantity": 50, "cost_basis": 5000}]
        sale = self.doc["trades"][0]
        sale["quantity"] = 30
        sale["lot_allocations"] = [{"lot_id": "LX2", "quantity": 30, "source_ids": ["allocation"]}]
        rows = {r["lot_id"]: r for r in self.bridge()["existing_lots"]}
        self.assertEqual(rows["LX1"]["after_unadjusted_basis"], "2000")
        self.assertEqual(rows["LX2"]["allocated_unadjusted_basis"], "3000")
        self.assertEqual(rows["LX2"]["gross_gain_loss"], "-1500")

    def test_unknown_basis_keeps_quantity_and_value_without_complete_basis(self):
        self.doc["portfolio"]["positions"][0]["lots"][0]["cost_basis"] = None
        bridge = self.bridge()
        row = bridge["existing_lots"][0]
        self.assertEqual((row["after_quantity"], row["after_market_value"]), ("40", "2000"))
        for key in ("before_unadjusted_basis", "allocated_unadjusted_basis", "after_unadjusted_basis", "gross_gain_loss", "basis_reconciled"):
            self.assertIsNone(row[key])
        self.assertFalse(bridge["security_reconciliations"][0]["existing_basis_bridge_complete"])
        self.assertIsNone(bridge["trade_reconciliations"][0]["net_gain_loss_before_tax_adjustments"])

    def test_unknown_quote_keeps_basis_and_quantity_without_proceeds(self):
        self.doc["universe"][0]["price"] = None
        bridge = self.bridge()
        row = bridge["existing_lots"][0]
        self.assertEqual((row["after_quantity"], row["after_unadjusted_basis"]), ("40", "2800"))
        for key in ("before_market_value", "after_market_value", "gross_sale_proceeds", "gross_gain_loss"):
            self.assertIsNone(row[key])

    def test_unknown_fee_does_not_become_zero_net_gain(self):
        self.doc["universe"][0]["fee_bps"] = None
        row = self.bridge()["trade_reconciliations"][0]
        self.assertEqual(row["gross_gain_loss"], "-1200")
        self.assertIsNone(row["fee_at_trade_level"])
        self.assertIsNone(row["net_cash_change"])
        self.assertIsNone(row["net_gain_loss_before_tax_adjustments"])

    def test_missing_allocation_quantity_withholds_remaining_state(self):
        self.doc["trades"][0]["lot_allocations"][0]["quantity"] = None
        bridge = self.bridge()
        row = bridge["existing_lots"][0]
        self.assertIsNone(row["sold_quantity"])
        self.assertIsNone(row["after_quantity"])
        self.assertIsNone(row["after_unadjusted_basis"])
        self.assertFalse(bridge["security_reconciliations"][0]["quantity_bridge_complete"])

    def test_absent_lots_leave_incomplete_subtotals_without_inventing_lots(self):
        self.doc["portfolio"]["positions"][0]["lots"] = []
        bridge = self.bridge()
        self.assertEqual(bridge["existing_lots"], [])
        row = bridge["security_reconciliations"][0]
        self.assertEqual(row["known_before_lot_quantity"], "0")
        self.assertIsNone(row["after_lot_quantity"])
        self.assertFalse(row["lot_inventory_complete"])

    def test_inconsistent_position_lot_quantity_is_not_complete(self):
        self.doc["portfolio"]["positions"][0]["quantity"] = 101
        row = self.bridge()["security_reconciliations"][0]
        self.assertEqual(row["known_before_lot_quantity"], "100")
        self.assertFalse(row["lot_inventory_complete"])
        self.assertIsNone(row["after_lot_quantity"])

    def test_position_basis_conflict_preserves_lot_math_but_not_complete_basis(self):
        self.doc["portfolio"]["positions"][0]["reported_cost_basis"] = 7001
        out = compute(self.doc)
        bridge = out["result"]["lot_bridge"]
        row = bridge["security_reconciliations"][0]
        self.assertEqual(row["known_before_unadjusted_basis"], "7000")
        self.assertEqual(row["position_reported_cost_basis"], "7001")
        self.assertFalse(row["position_basis_reconciled"])
        self.assertFalse(row["existing_basis_bridge_complete"])
        self.assertEqual(bridge["existing_lots"][0]["after_unadjusted_basis"], "2800")
        self.assertEqual(out["status"], "needs-data")

    def test_missing_optional_position_basis_does_not_invent_external_confirmation(self):
        self.doc["portfolio"]["positions"][0].pop("reported_cost_basis")
        row = self.bridge()["security_reconciliations"][0]
        self.assertTrue(row["existing_basis_bridge_complete"])
        self.assertIsNone(row["position_reported_cost_basis"])
        self.assertIsNone(row["position_basis_reconciled"])

    def test_uncited_lot_preserves_observation_but_blocks_complete_bridge(self):
        self.doc["portfolio"]["positions"][0]["lots"][0]["source_ids"] = []
        bridge = self.bridge()
        row = bridge["existing_lots"][0]
        self.assertEqual(row["after_quantity"], "40")
        self.assertFalse(row["source_supported"])
        self.assertFalse(bridge["security_reconciliations"][0]["quantity_bridge_complete"])
        self.assertIsNone(bridge["security_reconciliations"][0]["after_lot_quantity"])

    def test_uncited_trade_or_quote_cannot_have_supported_trade_rows(self):
        for area in ("trades", "universe"):
            with self.subTest(area=area):
                doc = deepcopy(self.doc)
                doc[area][0]["source_ids"] = []
                row = compute(doc)["result"]["lot_bridge"]["trade_reconciliations"][0]
                self.assertFalse(row["source_supported"])

    def test_cumulative_oversell_never_yields_negative_remaining_lot(self):
        sale2 = deepcopy(self.doc["trades"][0])
        sale2["trade_id"] = "SECOND-SELL"
        self.doc["trades"].append(sale2)
        bridge = self.bridge()
        self.assertIsNone(bridge["existing_lots"][0]["after_quantity"])
        self.assertIsNone(bridge["existing_lots"][0]["after_unadjusted_basis"])
        self.assertFalse(bridge["trade_reconciliations"][2]["lot_quantity_reconciled"])

    def test_wrong_security_allocation_cannot_relabel_a_lot(self):
        self.doc["trades"][0]["security_id"] = "NEW-Y"
        out = compute(self.doc)
        self.assertTrue(any(f["code"] == "lot-selection" for f in out["findings"]))
        self.assertIsNone(out["result"]["lot_bridge"]["trade_reconciliations"][0]["allocated_unadjusted_basis"])

    def test_duplicate_buy_trade_lot_identities_are_separate_local_keys(self):
        buy = deepcopy(self.doc["trades"][1])
        buy["trade_id"] = "LX1"  # Same text as a custody lot is not the same identity namespace.
        self.doc["trades"].append(buy)
        buys = self.bridge()["modeled_buys"]
        self.assertEqual([r["modeled_lot_key"]["trade_id"] for r in buys], ["BUY-Y", "LX1"])
        self.assertTrue(all(r["custodian_lot_id"] is None for r in buys))

    def test_gain_dependencies_include_actual_contributors_not_whole_registry(self):
        out = compute(self.doc)
        expected = {"account", "position", "lot", "quote-x", "intent", "sale", "allocation"}
        self.assertEqual(set(out["result"]["lot_gain_loss"][0]["source_ids"]), expected)
        self.assertEqual(set(out["result"]["lot_bridge"]["trade_reconciliations"][0]["source_ids"]), expected)
        self.assertNotIn("unused", out["result"]["lot_bridge"]["existing_lots"][0]["source_ids"])
        self.assertNotIn("quote-y", out["result"]["lot_bridge"]["existing_lots"][0]["source_ids"])

    def test_later_cumulative_basis_inherits_prior_sale_sources(self):
        sale = self.doc["trades"][0]
        sale["quantity"] = sale["lot_allocations"][0]["quantity"] = 20
        later = deepcopy(sale)
        later.update(trade_id="LATER", source_ids=["buy"])
        self.doc["trades"] = [sale, later]
        rows = self.bridge()["trade_reconciliations"]
        self.assertNotIn("buy", rows[0]["source_ids"])
        self.assertTrue({"sale", "buy"} <= set(rows[1]["source_ids"]))

    def test_nonproposed_trade_and_intent_lifecycle_reject(self):
        for value in ("executed", "cancelled", "pending", None, True, []):
            for target in ("trade", "intent"):
                with self.subTest(value=value, target=target):
                    doc = deepcopy(self.doc)
                    row = doc["trades"][0] if target == "trade" else doc["intent"]
                    row["lifecycle"] = value
                    self.assertNotEqual(cli("calculate_or_transform.py", doc).returncode, 0)

    def test_explicit_proposed_lifecycle_and_legacy_omission_both_work(self):
        self.doc["intent"]["lifecycle"] = "proposed"
        for trade in self.doc["trades"]:
            trade["lifecycle"] = "proposed"
        self.assertEqual(self.bridge()["existing_lots"][0]["after_quantity"], "40")
        self.assertEqual(compute(request())["result"]["lot_bridge"]["existing_lots"][0]["after_quantity"], "40")

    def test_altered_bridge_economics_identity_source_or_completion_reject(self):
        original = compute(self.doc)
        for field, value in (("after_quantity", "41"), ("after_unadjusted_basis", "2801"), ("source_ids", ["unused"]), ("source_supported", False)):
            with self.subTest(field=field):
                changed = deepcopy(original)
                changed["result"]["lot_bridge"]["existing_lots"][0][field] = value
                self.assertNotEqual(cli("validate_output.py", changed).returncode, 0)
        changed = deepcopy(original)
        changed["result"]["lot_bridge"]["modeled_buys"][0]["custodian_lot_id"] = "invented-custody-lot"
        self.assertNotEqual(cli("validate_output.py", changed).returncode, 0)
        changed = deepcopy(original)
        del changed["result"]["lot_bridge"]
        self.assertNotEqual(cli("validate_output.py", changed).returncode, 0)

    def test_original_native_fixture_remains_compatible_with_bridge(self):
        doc = json.loads((PACKAGE / "evals/files/request_example.json").read_text())
        out = compute(doc)
        self.assertEqual(out["status"], "review-ready")
        self.assertEqual(out["result"]["pre_nav"], 160000)
        self.assertEqual(out["result"]["post_cash"], 10000)
        bridge = out["result"]["lot_bridge"]
        self.assertEqual(len(bridge["existing_lots"]), 3)
        self.assertEqual(len(bridge["modeled_buys"]), 1)
        self.assertTrue(all(r["quantity_bridge_complete"] for r in bridge["security_reconciliations"]))


if __name__ == "__main__":
    unittest.main()
