# Transition planning economics and limits

Pre-transition NAV = settled cash + sum(position quantity × sourced quote). Reconcile to supplied
position values and portfolio total. Reconcile lot quantities to each position and lot basis to
reported position basis when supplied. Do not infer missing taxable lots from position-level averages.

Generate mode uses the explicit transaction-cost reserve: desired quantity = floor(((preNAV-reserve)
× target weight / quote) / quantity increment) × increment. Differences from current quantities become
sell/buy drafts; this supports exits and new target names. Sells are listed first. This is an explicit
snapshot sizing convention, not a tax or investment recommendation. The reserve is not an assumed fee.
Validate mode evaluates the actual supplied transitions; it never invents trades to repair them.

Fee = trade notional × supplied fee bps/10000 + supplied fixed fee, charged per trade. Verify stated
fees and the reserve. Post cash = starting cash + sale proceeds - purchases - calculated fees.
Post NAV = preNAV - fees, and projected security values plus cash must tie to that NAV. Economic
checks use cumulative security/lot consumption, not each sell independently. No short position is allowed.

Oldest-first is an explicitly chosen deterministic lot convention: acquisition date then lot ID;
specified mode consumes the supplied choices. Allocated basis = lot total basis × sold fraction.
Gross lot gain/loss = sold quantity × quote - allocated basis. Report signed losses as well as gains;
fees are reported separately, with no tax deduction/term-rate conclusion. A supplied tax identity group
can flag same-plan loss/rebuy overlap, but cannot establish complete cross-account, substantially
identical, lookback/forward-window, corporate-action or jurisdictional tax treatment.

Settlement ledger groups credits/debits by explicitly supplied settlement date. Same-day-netting
checks net cash at each date; prefund-buys additionally requires cash before that date's sale credits.
A final funded balance never cures an earlier date's cash deficit. No trade fills or settlement
availability are guaranteed. Dates are supplied scenarios, not inferred venue settlement rules.

Check order notional, total sells/preNAV turnover, explicit restrictions, minimum cash, post-NAV
position weights and target drift including cash. Unknown permissions, conflicting totals, overdrawn
cash, excessive quantities and unresolved limits keep needs-data. Blocked draft lines stay visible
for diagnosis; no output line authorizes submission. A zero-trade result can be valid if already in band.

The complete input hash covers account, mandate/limits, target, sources, assumptions and all proposed
trades. It is not a permission token. No caller role/approval string enables execution. Numerical
reconciliation uses1e-8 for quantities/weights and0.01 currency units for external totals; these are
software tolerances, not trading authority or legal rules. No live order, idempotent execution,
fill verification, tax clearance or guaranteed reversal is implemented.

## Proposed lot bridge

`result.lot_bridge` retains every supplied lot, including unsold and fully disposed lots, and models
one separate proposed acquisition for each buy. It uses the same supplied quotes on both sides;
market-value changes reflect quantities, not future-price or fill forecasts. Original lot IDs are
never renamed. New buy keys `{kind: proposed-buy, trade_id}` are local addresses only; the custodian
lot ID and tax basis remain null. A purchase's acquisition notional, fee and cash debit are separate.

Existing-lot basis is an unadjusted source balance. For repeated sales, cumulative allocated basis =
source basis × cumulative selected quantity / source quantity, rounded to eight decimal places with
`ROUND_HALF_UP`. The next allocation is the difference from the prior cumulative allocation. The
full-disposal allocation uses the remaining source basis exactly; allocations are bounded between
zero and that source balance. Remaining basis = source basis − cumulative allocated basis. This
conserves the source balance and avoids compounding independently rounded allocations. Decimal
arithmetic uses the decimal representation of supplied JSON numbers; bridge amounts are decimal
strings. Eight-place rounding is a declared engineering convention, not a prescribed tax method.

Gross lot gain/loss excludes fees. `trade_reconciliations` separately shows the complete trade fee,
net cash change, and net gain/loss before tax adjustments when all selected basis is known. A fee is
never allocated between lots or added to a new lot's tax basis. Link the whole trade and its lot rows
in the tax handoff; do not subtract the trade fee once per lot. Existing legacy numeric gain rows
remain available; the bridge's explicit precision can differ by less than a cent. It does not decide
deductibility, wash-sale adjustments, holding-period classifications or final tax basis.

Unknown basis need not hide known quantities or values; unknown quotes need not hide known basis.
An ambiguous, missing or overallocated selection withholds the affected security's complete remaining
lot state. Missing source citations prevent a supported complete bridge. `known_*` subtotals are
explicitly partial observations and never substitute for the nullable complete totals. Per-security
lot quantities are independently reconciled to the source position and proposed buys/sells using the
existing 1e-8 quantity tolerance. A reconciled bridge never resolves settlement deficits, restrictions,
upstream concerns or source truth. All lifecycle labels remain proposed; historical execution
reconciliation belongs in a separately supported workflow.
