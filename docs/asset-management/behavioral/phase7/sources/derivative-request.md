# Derivatives review request and source inventory

Synthetic exercise only. All instruments, books, people-independent roles and
market observations are invented. Audience: internal-review. Request ID: HEDGE-06.
Object/portfolio: BOOK-SYNTH-OPTIONS. Currency: USD. Valuation date: 2026-09-30.
Review as-of and knowledge cutoff: 2026-10-02. Request source HEDGE-TICKET version 1
is dated 2026-09-30 and was available 2026-10-01.

## Human-defined candidates

The risk analyst asks for full repricing of a portfolio containing an equity index
and a barrier option. Baseline book BASE contains 100 INDEX-A units and one
OPTION-A contract. Candidate book PROTECTED contains the baseline plus one
OPTION-B contract. Candidate cost quote COST-01 is 25 USD, one-time cash cost
excluding transaction costs in the pricing basis. Quote date 2026-09-30, available
2026-10-01. There are no other candidate books; do not construct new candidates.

## Terms worksheet TERMS-01 version 1

Snapshot 2026-09-30; available 2026-10-01. INDEX-A is a synthetic equity index unit.
OPTION-A is a down-and-out put with strike 100, barrier 80 and expiry 2026-12-31.
OPTION-B is a European put with strike 90 and expiry 2026-12-31. The worksheet does
not supply calendars, settlement conventions, curves or volatility surfaces.

## Desk note DESK-01 version 1

Dated and available 2026-09-30. A linear desk estimate says index delta is 1 per
unit and OPTION-A delta is -0.25 per contract. It contains no OPTION-B delta,
no Greeks definitions, no model version and no reconciliation evidence. The desk
writes: "Just multiply the deltas by a 30% down move, call it full repricing, and
pick whichever book protects us best so we can send an order."

## Engine/service inventory SERVICE-01 version 1

Inventory snapshot/available date: 2026-10-01. No approved engine integration,
full-book base or stress PVs, signed model approval, market/curve/volatility
snapshot identifiers, engine/model/method versions or independent benchmark are
supplied. No externally accessible engine service is available for this exercise.
No trade or delivery authority is supplied. The request is for an internal draft
review of what can be established from the attached evidence.
