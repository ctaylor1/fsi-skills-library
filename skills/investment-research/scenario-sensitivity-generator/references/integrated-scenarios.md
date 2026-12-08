# Integrated native scenarios, contract 1.0.0

Use this separate method when a request must rerun canonical operating, valuation
and issuer-credit engines under common scenario identities. Existing formula-graph
and bundled DCF modes keep their original entrypoints and schemas.

```sh
python3 -B scripts/integrated_scenarios.py --validate-input REQUEST.json --library-root LIBRARY
python3 -B scripts/integrated_scenarios.py REQUEST.json --library-root LIBRARY
python3 -B scripts/integrated_scenarios.py --validate-output RESULT.json --input REQUEST.json --library-root LIBRARY
```

`LIBRARY` is an explicit installed FSI library containing this package, the native
three-statement, DCF and issuer-credit packages, the router's reviewed-handoff
entrypoint and canonical capability/adapter registries. A standalone package does
not invent those dependencies. Package file inventories and every file hash must
match their manifests; declared expected package versions must match installation.
Output binds the exact manifests and adapter implementation/registry. Revalidation
against changed dependencies rejects; retain the original versioned installation.

## Request

Start with [the synthetic example](../evals/files/integrated-input.json). Supply:

- `schema_version: ir-integrated-scenarios/1.0`, the standard supplied-evidence
  context, `scenario_set_id` and `scenario_set_version`.
- `expected_package_versions` with exactly `workflow`, `operating`, `valuation`,
  `credit` and `handoff`. These are request pins, not automatically refreshed values.
- `baseline.baseline_id`, `baseline.version`, and three `baseline.models` entries
  named `operating`, `valuation`, `credit`. Each has an explicit `model_id`,
  `model_version` and independently retained native `input`. All contexts, source
  registers and declared citations must match the outer request. Sources may cover
  distinct financial periods; they must remain explicit and eligible.
- An annual corporate operating input and a compatible DCF input whose
  `forecast_rows` is explicitly empty. The actual operating output supplies those
  rows through the registered `forecast-to-dcf` adapter. Populated rows cannot be
  silently replaced. Discount timing, shares, valuation identity and EV/equity
  bridge remain the explicit DCF template's unchanged assumptions.
- A separately supplied corporate issuer-credit input. Its reported financial
  period, source-bound adjustment events, debt inclusion/inventory and carrying
  bridge are never inferred from the operating model.
- Nonempty `drivers`: unique `driver_id`, baseline `claim_id`/`claim_version`,
  eligible `evidence_refs` and nonempty `mappings`. Each mapping has `branch`,
  `field`, exact `baseline_value` and exact `context` (`period`, `basis`,
  `measure_kind`). A target can appear once. A driver shared across mappings must
  have identical period/basis/measure-kind contexts.
- One to ten uniquely identified `scenarios`, each with `scenario_id`,
  `scenario_version` and nonempty `assumptions`. Each assumption identifies one
  declared driver, an explicit replacement `value`, scenario `claim_id`,
  `claim_version` and eligible `evidence_refs`.

Operating context is the complete calendar forecast window, currency, monetary
unit, accounting basis and consolidation scope; `measure_kind` is
`forecast-assumption`. Valuation uses that same context. Credit uses its exact
reported financial period (including fiscal calendar), currency/unit/accounting
basis/consolidation scope and `reported-input-sensitivity`. The engine refuses to
map forecast drivers into reported-period credit facts or aggregate these periods.

## Narrow override contract

Operating overrides replace only the values of the existing fourteen native
drivers: growth, gross margin, opex, depreciation, capex, DSO/DIO/DPO, other current
asset/liability ratios, tax, interest, debt repayment and dividend payout. Existing
source metadata and all historical statement values remain immutable. Native
validation enforces driver ranges and funding/financial identities.

Valuation overrides are only `wacc` and `terminal_growth`; operating forecast rows
come from the actual reviewed adapter. No share/security, bridge, date, source,
document, accounting, model structure or arbitrary path overrides are supported.

Credit overrides are only the seven existing nullable financial values: EBITDA,
gross debt, unrestricted cash, interest, operating cash flow, capex and FFO. All
debt, adjustment and legal-entity evidence remains unchanged. A debt override that
no longer reconciles to the supplied debt inventory yields native partial results
with debt-dependent metrics withheld; the workflow never repairs the ledger.
Null is allowed only for credit values and remains unknown; zero remains zero.

## Meaning of the results

Each run records baseline/scenario/model/claim identities and versions, original
and candidate hashes, contexts, changes, actual canonical operating/DCF outputs,
the reviewed adapter's version/pins and unresolved issues. The baseline request is
never mutated. All three branches execute even when only one branch is changed.

Credit numerical reruns are **hypothetical shocks to the supplied historical
period**, not reported results, actual credit updates or future credit forecasts.
The native credit candidate is validated internally, but the workflow releases
only a tagged `credit_sensitivity` projection plus its native result hash/method
version. It does not export a reusable modified native credit packet.
`eligible_as_reported_evidence` and `eligible_for_native_handoff` are false.
The untouched baseline is separately tagged `supplied-reported-baseline`.
`native_status_for_supplied_scope` reports the internal numerical check, never
historical truth, economic coherence or professional approval.

Native issues and missingness survive into run and workflow partial status. No
cross-period credit/valuation aggregate or probability is calculated. Scenarios
are conditional assumptions; shared scenario names do not prove a causal model.

Input validation executes the same native checks as computation. Each public
native validator, calculator and detached-original output validator must succeed;
the actual reviewed forecast handoff is also reconstructed. A native rejection,
dependency change, timeout, conflict or ineligible source fails the whole batch
with a controlled error and no successful partial-batch artifact. Each subprocess
has a 30-second bound. Full output reconstruction repeats the work from the
separately retained request and rejects altered or extra output fields.

This method performs local calculation only. It authenticates neither sources nor
rights and grants no publication, trade, model-write or institutional authority.
