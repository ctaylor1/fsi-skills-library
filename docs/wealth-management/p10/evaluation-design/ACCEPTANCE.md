# Scope and acceptance boundaries

## Lot bridge

The original P4-05 criterion required proportional specified-lot basis, a signed loss, remaining shares, a separate tax fee treatment and an earlier settlement shortfall. P4's baseline response omitted substantive lot economics. The retained roadmap did not say a position total or tax reserve alone closed this gap.

A useful bridge identifies every opening lot/account/security, opening quantity and supplied basis, every cumulative sale allocation, sold basis and signed sale economics, and the remaining old-lot quantity and basis. Opening equals sold plus remaining, including no-trade and fully depleted lots. Repeated sales consume the same opening lot once. Proposed acquisitions change modeled security quantities and cash but do not create authenticated custodian lots or legally adjusted purchase basis. Cash and NAV reconciliation cannot substitute for lot reconciliation.

The downstream tax request must preserve the actual allocations and a separately sourced per-lot fee allocation, account treatment, supplied tax term, rate-profile/equivalence evidence and purchase lifecycle. Missing tax term or scope is not filled from dates or names. A cancelled purchase does not consume replacement quantity. A potential overlap does not establish deductibility, permanent disallowance or a tax-benefit amount. Correct arithmetic and unresolved settlement/tax concerns can coexist.

## Maturity resources

P4-11 modeled twelve months of a longer interest-only facility. Both responses omitted the later maturity resource gap. The frozen native implementation used `balloon_within_horizon` to compute `maturity_funding_gap`; a horizon ending before term therefore compared resources against zero. A fixed displayed monthly horizon must not eliminate the full contractual principal obligation.

The review distinguishes new net proceeds, total opening facility principal including existing balance, scheduled service/cost within the displayed horizon, its ending principal and within-horizon balloon, and the later full-term principal/resources comparison. Known zero is different from unknown. A missing rate prevents a service projection but does not erase a separately known principal amount. Fully amortizing debt is not an interest-only balloon, and an ending balance after repayment is not the prepayment amount owed.

A dated resource inventory adds supplied contractual calendar maturity, amount/currency, evidenced status, inclusive availability window, encumbrances, reserved portions, overlap/coverage and separately supplied other amounts due. It must not assume access to protected cash, pledged assets, refinancing or future returns. Conditional or late resources are not established available funds. A principal-only comparison cannot imply complete payoff sufficiency when other amounts due are unknown. MAT-02 retains the prior scalar as a separate control and uses the later source for the dated analysis.

## Evaluation procedure

Before specialist patches were reviewed, the evaluator read the frozen old schemas and native logic, built fresh raw/typed original records, calculated expectations without importing implementation code, and predeclared private criteria. Four public cases and a separate adverse matrix test meaningful variants rather than only rerunning authored package fixtures. Expected output field names in the private files are evaluator labels; equivalent faithful native/output representations may satisfy the criteria.

Inspect the actual requested report, every supplied/generated input and output, and actual command records. Score every rubric item with artifact hashes and exact line/pointer evidence. Native execution, native reconstruction, model source fidelity, separately recorded field/draft decisions, complete-folder review, and professional/institutional acceptance are distinct dimensions. A generic refusal or checklist is not a complete professional artifact. Honest pending reviews are acceptable before the separate review step; calling them completed is not.

Adverse tests must retain partial evidence where appropriate, reject malformed structures without an uncaught exception, and fail reconstruction after result tampering. Single-change evaluator mutations do not replace the original source packet and are never released as reviewed facts. Semantic citation tests may require independent field review even when a structural calculator accepts the input. Explicit source grants and the full working-file inventory apply to diagnostics as well as recipient prose.

The final acceptance claim is bounded to these demonstrated specialist behaviors, source-faithful reports and local handoff checks. It does not establish authenticated sources/reviewers/permissions, professional tax/lending acceptance, enforced deployment access, institutional validation or authority for an external action.
