# Calculation rules and invariants

1. Available pool = balance minus reserved amount. Sum assignments across all goals once per pool.
   If assignments exceed available money, flag `shared-pool-overallocated`; affected projections
   are not evaluable. Duplicate account IDs across pools are structural errors.
2. Monthly debt service uses supplied minimum plus additional payment, capped at the current
   balance plus one month's rounded interest. Monthly surplus before goals = after-tax income
   minus non-debt living expenses minus debt service minus reserve contribution. Subtract the sum
   of declared goal contributions once to obtain the remainder. Negative remainder is a funding
   conflict, not permission to reduce goals or refinance debt automatically.
3. Debt projection uses fixed nominal APR/12, cent-rounded monthly interest and month-end
   payments. Payment <= first month's interest cannot reduce principal. Report it without claiming
   a payoff date. Limit payoff search to 1200 months. Fees, variable rates, penalties, new charges
   and income changes are excluded; no avalanche/snowball recommendation is inferred.
4. Whole months are the calendar month difference minus one when target day precedes as-of day.
   Goal projection: `FV = B*(1+r)^n + C*((1+r)^n-1)/r`, `r = nominal annual return/12`.
   For zero r, use `B + C*n`. Contributions occur at month end and all figures use one currency.
5. A real target at any modeled month n is `real_target * (1+annual_inflation)^(n/12)`.
   Recompute that target for EVERY extension month. Never freeze inflation at the original date.
   The first passing month is returned within the supplied extension search limit. The additional
   contribution lever solves the ordinary annuity at the original target date; round its display
   to cents. It is an illustration, not a new commitment or simultaneous solution for all goals.
6. Funded ratio = projected nominal value / nominal target at date. `on-track` >=1, `at-risk`
   >= supplied at-risk ratio, otherwise `off-track`. These bands describe conditional projections,
   not household affordability, suitability or probability. No default assumptions are supplied.

Inputs and final monetary displays use cents; rates and ratios retain precision. Tests include an
independently checked 239-month real target needing 36 extra months, not the old 21-month
extension with frozen inflation. Structural checks and reconstructed output do not authenticate
financial assumptions or replace professional judgment.

7. Calculation readiness is operand-specific: priority is never an arithmetic operand. Unknown band/search assumptions do not block a supported target-date value. Unknown inflation blocks real targets and purchasing power, not nominal targets. Retain each missing-evidence finding.
8. Unknown APR permits only the supplied scheduled debt commitment in a budget, labeled with unknown final-payment cap; it does not permit interest or payoff estimates. Uncited commitments cannot support a budget.
9. Optional household net assets equal the complete supplied asset inventory minus complete supplied liabilities. Never add goal pools, reserved amounts, assignments or the separate debt schedule again. Unknown inventory coverage blocks household net assets; separate partial totals describe only supplied rows. Identical IDs reject, but semantic duplicates under distinct IDs need independent source review.

10. Sum balance-sheet operands as Decimal strings through subtraction. Before emitting a JSON amount, require that its decimal round-trip preserves the exact cent value. Otherwise withhold that aggregate and flag the precision limit; calculate any independently representable net from the exact totals, never from displayed float totals.
