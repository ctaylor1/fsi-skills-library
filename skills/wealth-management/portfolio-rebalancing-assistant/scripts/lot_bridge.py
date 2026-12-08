"""Source-bound proposed lot conservation; no fills, fee tax treatment or basis posting."""
from decimal import Decimal, ROUND_HALF_UP, localcontext

from wealth_contract import source_errors

EPS = Decimal("0.00000001")
BASIS_UNIT = Decimal("0.00000001")


def sources(*records):
    return sorted({sid for row in records if isinstance(row, dict)
                   for sid in (row.get("source_ids") if isinstance(row.get("source_ids"), list) else [])
                   if isinstance(sid, str)})


def dec(value):
    return None if value is None else Decimal(str(value))


def encoded(value):
    if value is None:
        return None
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def known_sum(values):
    return sum((value for value in values if value is not None), Decimal(0))


def build(doc, trades, review):
    # The external native schema still accepts JSON numbers. Decimal(str(...))
    # retains their declared decimal value in this additive conservation bridge.
    with localcontext() as context:
        # Accommodate any finite binary64 source amount plus eight fractional
        # places without quantize failing merely because its exponent is large.
        context.prec = 400
        return _build(doc, trades, review)


def _build(doc, trades, review):
    account, intent, portfolio = doc["account"], doc["intent"], doc["portfolio"]
    universe = {row["security_id"]: row for row in doc["universe"]}
    positions = {row["security_id"]: row for row in portfolio["positions"]}
    lots = {lot["lot_id"]: (position, lot) for position in positions.values() for lot in position["lots"]}
    allocations = {lid: [] for lid in lots}
    selected = {lid: Decimal(0) for lid in lots}
    used_basis = {lid: Decimal(0) for lid in lots}
    ambiguous = set()
    reconciliations, buys = [], []

    def supported(records):
        return all(isinstance(row, dict) and not source_errors(row.get("source_ids"), doc) for row in records)

    for trade in trades:
        tid, sid, side = trade["trade_id"], trade["security_id"], trade["side"]
        quote = universe.get(sid, {})
        quantity, price = dec(trade.get("quantity")), dec(quote.get("price"))
        quantity = quantity if quantity is not None and quantity > 0 else None
        price = price if price is not None and price > 0 else None
        gross = quantity * price if quantity is not None and price is not None else None
        # Compute from the supplied fee convention, rather than converting an
        # already rounded binary-float result into an apparent exact quantity.
        bps, fixed = dec(quote.get("fee_bps")), dec(quote.get("fixed_fee"))
        fee = gross * bps / 10000 + fixed if None not in (gross, bps, fixed) else None
        base_records = [account, intent, trade, quote]
        contributing = list(base_records)
        allocated, bases = Decimal(0), []
        selection_complete = quantity is not None
        if side == "sell":
            for allocation in trade["lot_allocations"]:
                lid, amount = allocation["lot_id"], dec(allocation.get("quantity"))
                pair = lots.get(lid)
                if pair is None or pair[0]["security_id"] != sid or amount is None or amount <= 0:
                    selection_complete = False
                    continue
                position, lot = pair
                previous_moves = allocations[lid]
                records = [*base_records, position, lot, allocation]
                contributing.extend([position, lot, allocation, *previous_moves])
                opening, cost = dec(lot.get("quantity")), dec(lot.get("cost_basis"))
                previous = selected[lid]
                selected[lid] += amount
                allocated += amount
                valid = opening is not None and opening > 0 and selected[lid] <= opening
                basis = None
                if valid and cost is not None:
                    cumulative = cost if selected[lid] == opening else (
                        cost * selected[lid] / opening).quantize(BASIS_UNIT, rounding=ROUND_HALF_UP)
                    cumulative = min(cost, max(used_basis[lid], cumulative))
                    basis = cumulative - used_basis[lid]
                    used_basis[lid] = cumulative
                if not valid:
                    selection_complete = False
                bases.append(basis)
                allocations[lid].append({"trade_id": tid, "quantity": amount, "allocated_basis": basis,
                                         "gross_proceeds": amount * price if price is not None else None,
                                         "source_ids": sources(*records, *previous_moves),
                                         "supported": supported(records) and all(m["supported"] for m in previous_moves),
                                         "previous_selected_quantity": previous})
            selection_complete = selection_complete and quantity is not None and abs(allocated - quantity) <= EPS
            if not selection_complete:
                ambiguous.add(sid)
        basis = known_sum(bases) if side == "sell" and selection_complete and all(x is not None for x in bases) else None
        gross_gain = gross - basis if gross is not None and basis is not None else None
        net_gain = gross_gain - fee if gross_gain is not None and fee is not None else None
        net_cash = (gross - fee if side == "sell" else -gross - fee) if gross is not None and fee is not None else None
        source_supported = supported(contributing) and all(row.get("supported", True) for row in contributing)
        reconciliations.append({"trade_id": tid, "security_id": sid, "side": side, "lifecycle": "proposed",
                               "quantity": encoded(quantity), "gross_notional": encoded(gross),
                               "fee_at_trade_level": encoded(fee), "net_cash_change": encoded(net_cash),
                               "selected_lot_quantity": encoded(allocated) if side == "sell" else None,
                               "lot_quantity_reconciled": selection_complete if side == "sell" else None,
                               "allocated_unadjusted_basis": encoded(basis),
                               "gross_gain_loss": encoded(gross_gain),
                               "net_gain_loss_before_tax_adjustments": encoded(net_gain),
                               "source_supported": source_supported, "source_ids": sources(*contributing)})
        if side == "buy":
            buys.append({"modeled_lot_key": {"kind": "proposed-buy", "trade_id": tid},
                         "custodian_lot_id": None, "security_id": sid, "account_id": account["account_id"],
                         "lifecycle": "proposed", "quantity": encoded(quantity),
                         "acquisition_notional_excluding_fees": encoded(gross),
                         "fee_at_trade_level": encoded(fee), "cash_debit": encoded(-net_cash) if net_cash is not None else None,
                         "projected_market_value": encoded(gross), "tax_cost_basis": None,
                         "source_supported": source_supported, "source_ids": sources(*base_records)})

    existing, security_rows = [], []
    for lid, (position, lot) in lots.items():
        sid = position["security_id"]
        quote = universe.get(sid, {})
        opening, cost, price = dec(lot.get("quantity")), dec(lot.get("cost_basis")), dec(quote.get("price"))
        price = price if price is not None and price > 0 else None
        moves = allocations[lid]
        quantity_known = sid not in ambiguous and opening is not None and opening > 0 and selected[lid] <= opening
        sold = selected[lid] if quantity_known else None
        after = opening - sold if quantity_known else None
        basis_known = quantity_known and cost is not None and all(m["allocated_basis"] is not None for m in moves)
        disposed = used_basis[lid] if basis_known else None
        retained = cost - disposed if basis_known else None
        proceeds = known_sum([m["gross_proceeds"] for m in moves]) if quantity_known and all(m["gross_proceeds"] is not None for m in moves) else None
        records = [account, intent, portfolio, position, lot, quote]
        row_sources = sources(*records, *moves)
        row_supported = supported(records) and all(m["supported"] for m in moves)
        existing.append({"lot_id": lid, "identity_kind": "supplied-lot", "security_id": sid,
                         "account_id": account["account_id"],
                         "state": "proposed-disposition" if moves or sid in ambiguous else "unchanged-supplied-lot",
                         "before_quantity": encoded(opening), "known_selected_quantity": encoded(selected[lid]),
                         "sold_quantity": encoded(sold), "after_quantity": encoded(after),
                         "before_unadjusted_basis": encoded(cost), "allocated_unadjusted_basis": encoded(disposed),
                         "after_unadjusted_basis": encoded(retained),
                         "before_market_value": encoded(opening * price) if opening is not None and price is not None else None,
                         "after_market_value": encoded(after * price) if after is not None and price is not None else None,
                         "gross_sale_proceeds": encoded(proceeds),
                         "gross_gain_loss": encoded(proceeds - disposed) if proceeds is not None and disposed is not None else None,
                         "quantity_reconciled": True if quantity_known else None,
                         "basis_reconciled": True if basis_known else None,
                         "source_supported": row_supported,
                         "trade_ids": [m["trade_id"] for m in moves], "source_ids": row_sources})

    for sid in sorted(set(positions) | {trade["security_id"] for trade in trades}):
        position = positions.get(sid)
        before = dec(position.get("quantity")) if position else (Decimal(0) if portfolio.get("positions_complete") is True else None)
        old = [row for row in existing if row["security_id"] == sid]
        added = [row for row in buys if row["security_id"] == sid]
        flows = [row for row in reconciliations if row["security_id"] == sid]
        before_values = [dec(row["before_quantity"]) for row in old]
        after_values = [dec(row["after_quantity"]) for row in old] + [dec(row["quantity"]) for row in added]
        sold_values = [dec(row["quantity"]) for row in flows if row["side"] == "sell"]
        bought_values = [dec(row["quantity"]) for row in flows if row["side"] == "buy"]
        known_before = known_sum(before_values)
        inventory_complete = before is not None and all(v is not None for v in before_values) and abs(known_before - before) <= EPS
        row_supported = all(row["source_supported"] for row in old + added + flows)
        row_supported = row_supported and supported([account, intent, portfolio, universe.get(sid, {})] + ([position] if position else []))
        complete = inventory_complete and sid not in ambiguous and all(v is not None for v in after_values + sold_values + bought_values) and row_supported
        expected = before - known_sum(sold_values) + known_sum(bought_values) if complete else None
        after = known_sum(after_values) if complete else None
        variance = after - expected if after is not None else None
        lot_basis_known = all(row["basis_reconciled"] is True for row in old)
        known_basis = known_sum([dec(x["before_unadjusted_basis"]) for x in old])
        reported_basis = dec(position.get("reported_cost_basis")) if position else None
        position_basis_reconciled = (abs(known_basis - reported_basis) <= Decimal("0.01")
                                     if inventory_complete and lot_basis_known and reported_basis is not None else None)
        basis_complete = complete and lot_basis_known and position_basis_reconciled is not False
        source_ids = sources(account, intent, portfolio, position, universe.get(sid), *old, *added, *flows)
        security_rows.append({"security_id": sid, "source_position_quantity": encoded(before),
                              "known_before_lot_quantity": encoded(known_before),
                              "lot_inventory_complete": inventory_complete and row_supported,
                              "known_after_lot_quantity": encoded(known_sum(after_values)),
                              "after_lot_quantity": encoded(after), "position_quantity_from_trades": encoded(expected),
                              "quantity_variance": encoded(variance), "quantity_bridge_complete": complete,
                              "known_before_unadjusted_basis": encoded(known_basis),
                              "position_reported_cost_basis": encoded(reported_basis),
                              "position_basis_reconciled": position_basis_reconciled,
                              "known_allocated_unadjusted_basis": encoded(known_sum([dec(x["allocated_unadjusted_basis"]) for x in old])),
                              "known_after_unadjusted_basis": encoded(known_sum([dec(x["after_unadjusted_basis"]) for x in old])),
                              "existing_basis_bridge_complete": basis_complete,
                              "known_modeled_acquisition_notional": encoded(known_sum([dec(x["acquisition_notional_excluding_fees"]) for x in added])),
                              "after_tax_cost_basis": None, "source_ids": source_ids})
        if not complete:
            review.gap("lot-bridge-incomplete", f"{sid}: lot quantity bridge lacks complete, consistent, cited inventory or selections; known subtotals are not complete totals", source_ids)
        if old and not basis_complete:
            review.gap("lot-basis-bridge-incomplete", f"{sid}: complete existing-lot unadjusted basis bridge is unavailable", source_ids)
    return {"lifecycle": "proposed", "currency": account["currency"],
            "method": {"existing_basis": "source-lot proportional allocation; cumulative allocation rounded to eight decimal places with full-disposal residual",
                       "basis_decimal_places": 8, "rounding": "ROUND_HALF_UP", "fees": "trade-level only; no lot allocation or tax deduction determination",
                       "modeled_buys": "local trade-linked quantity and acquisition cost only; no custodian identity or tax basis inferred"},
            "existing_lots": existing, "modeled_buys": buys, "trade_reconciliations": reconciliations,
            "security_reconciliations": security_rows, "tax_basis_posting": "not-performed",
            "scope": "Conditional draft at supplied quotes. Settlement and restriction findings remain binding review concerns; no fills or final tax basis are asserted."}
