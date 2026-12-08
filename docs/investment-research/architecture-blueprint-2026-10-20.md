**Part 11 is complete.** This blueprint consolidates the review into a proposed architecture and implementation plan.

**Review date:** October 20, 2026.  
**Implementation status:** Not started. No repository files were created, changed, moved, renamed, or deleted during this consolidation.

## 1. Executive assessment

The library contains useful, bounded research utilities, but it does **not yet constitute a complete, consistently composable investment-research system**.

Its strongest existing coverage is company-profile assembly, simplified corporate forecasting and valuation, earnings packets, disclosure comparison, and supplied corporate-credit surveillance. Important gaps remain in financial interpretation, earnings quality, issuer-credit initiation, liquidity/refinancing, thesis development, valuation reconciliation, model review, and controlled updates.

Recommend a target portfolio of **42 IR skills: 16 evolved existing lineages and 26 new workflows**, including one router. Separately:

- Move the generic document comparator to shared ownership.
- Preserve the continuity auditor’s method in shared support and a model-review mode before retiring its standalone package.
- Reuse adjacent normalization, architecture, data, pricing, governance, and operational capabilities.
- Implement specialization through supported methods and maintained overlays, without duplicating the library by sector or country.

The highest priorities are:

1. Correct consequential calculation and evidence defects.
2. Establish consistent identities, financial bases, timestamps, source lineage, and support boundaries.
3. Build missing foundational analysis.
4. Validate actual producer-to-receiver mappings.
5. Introduce controlled integration and specialist methods.

**Keep these claims separate:** package presence, numerical correctness, source authenticity, professional acceptance, institutional acceptance, deployment readiness, and authority to act.

## 2. Current-state inventory

All 18 supplied names are present under the [Investment Research folder](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research).

The reconciled inventory is:

- **18 packages**
- **262 source/package files:** 116 Markdown, 90 JSON, 56 Python
- **267 files on disk**, including `.DS_Store` and four compiled Python cache files

The source-file fingerprint remains unchanged. The incidental files were neither created nor removed during this review.

All packages retain US-default jurisdiction metadata. That metadata does not establish implemented accounting or legal applicability. Their portable manifests describe supplied-input operation; enterprise connectors, source authentication, and professional acceptance are separate dependencies.

| Existing skill | Current job and users | Scope, dependencies, and principal gap | Disposition |
|---|---|---|---|
| [company-profile-builder](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/company-profile-builder/SKILL.md) | Assemble factual issuer profiles; banking/research analysts | Consumes classified facts and citations. Extraction is external; unresolved identity and freshness require stronger gates. | Keep with revisions |
| [coverage-initiation-researcher](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/coverage-initiation-researcher/SKILL.md) | Assemble initiating equity coverage | Consumes supplied claims, forecasts, and valuations. Completeness checks do not constitute research orchestration. | Keep with revisions as orchestrator |
| [market-landscape-researcher](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/market-landscape-researcher/SKILL.md) | Industry, competition, and positioning; analysts/strategists | Supplied findings and competitor shares. Mandatory dimensions and numerical shares exclude legitimate narrower research. | Keep with revisions |
| [market-sizing-builder](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/market-sizing-builder/SKILL.md) | TAM/SAM/SOM estimates; research/strategy analysts | Fixed top-down and bottom-up methods. Requires stronger dimensional, coverage, and assumption checks. | Keep with revisions |
| [filing-disclosure-change-detector](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/filing-disclosure-change-detector/SKILL.md) | Locate factual filing changes; associates | Structured prior/current sections and exhibits. Does not establish thesis relevance or investment materiality. | Keep with revisions |
| [financial-document-version-comparator](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/financial-document-version-comparator/SKILL.md) | Locate structured document differences | No raw-document parsing, comprehensive formatting comparison, or materiality opinion. | Move/rename to shared `document-version-comparator` |
| [kpi-segment-bridge-builder](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/kpi-segment-bridge-builder/SKILL.md) | Historical KPI/segment reconciliation; associates | Requires comparable definitions and authoritative controls. Historical bridges are not forecast drivers. | Keep with revisions |
| [three-statement-model-builder](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/three-statement-model-builder/SKILL.md) | Integrated corporate forecast; modeling analysts | Simplified annual corporate drivers and financing. Does not establish banking, insurance, or universal sector methods. | Keep with revisions |
| [dcf-modeler](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/dcf-modeler/SKILL.md) | Corporate FCFF valuation and equity bridge | Independently forecasts from drivers; upstream model equivalence is unproven. | Keep with revisions |
| [comps-analysis-builder](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/comps-analysis-builder/SKILL.md) | Trading comparables and implied values | Requires eligible prices, estimates, shares, and financial bases. Enterprise/equity treatment needs correction. | Keep with revisions |
| [scenario-sensitivity-generator](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/scenario-sensitivity-generator/SKILL.md) | Arithmetic scenarios and sensitivities | Evaluates a supplied formula graph; does not automatically rerun arbitrary financial models. | Keep with revisions |
| [earnings-preview-packet-builder](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/earnings-preview-packet-builder/SKILL.md) | Pre-event expectations packet; associates | Calendar, guidance, consensus, KPI history, and configuration. Intraday eligibility and attribution need explicit contracts. | Keep with revisions |
| [earnings-results-analyzer](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/earnings-results-analyzer/SKILL.md) | Results versus estimates, guidance revisions, transcript changes | One estimate per metric; not a complete earnings-quality or multi-benchmark workflow. | Keep with revisions |
| [capital-structure-maturity-mapper](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/capital-structure-maturity-mapper/SKILL.md) | Debt-stack and maturity description; credit/DCM analysts | Aggregation loses instrument detail needed downstream. Maturity concentration does not establish refinancing feasibility. | Rename/expand to `issuer-capital-structure-mapper` |
| [credit-document-terms-reviewer](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/credit-document-terms-reviewer/SKILL.md) | Normalize cited term candidates; credit analysts | Does not ingest/consolidate complete operative agreements or issue legal opinions. | Keep with revisions |
| [issuer-credit-surveillance-reviewer](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/issuer-credit-surveillance-reviewer/SKILL.md) | Refresh supplied corporate-credit observations | EBITDA-based corporate ratios and reported changes; not full initiation or specialist-credit methodology. | Keep with revisions |
| [model-roll-forward-auditor](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/model-roll-forward-auditor/SKILL.md) | Compare prior-ending/current-opening balances | No formula inspection, full model update, or professional audit. | Preserve method in shared support; retire standalone only after parity |
| [research-publication-preparation-assistant](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/research-publication-preparation-assistant/SKILL.md) | Disclosure/rating/checklist packet; associates/reviewers | Current rating-bearing note assumptions do not cover every research audience or publication type. | Keep with revisions |

The existing [category ownership statement](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/README.md:3) appropriately separates reusable issuer/security research from portfolio and transaction applications. The future architecture should strengthen that boundary.

## 3. Future-state capability map

The research lifecycle should be:

**Scope → evidence → company/industry and historical analysis → forecasts → valuation or credit assessment → thesis → event monitoring and updates → review/publication preparation**

| Logical family | Responsibility and principal users |
|---|---|
| **IR.01 — Scope and coverage** | Mandates, universes, research plans; analysts/directors |
| **IR.02 — Evidence and disclosures** | Sources, claims, contradictions, filing changes; associates/analysts |
| **IR.03 — Company and business** | Facts, business economics, operating mechanisms; coverage analysts |
| **IR.04 — Industry and markets** | Competition, positioning, market estimates; sector analysts |
| **IR.05 — Statements and accounting** | Financial interpretation, adjustments, earnings quality |
| **IR.06 — Operating drivers** | KPI/segment definitions and reconciliations |
| **IR.07 — Models and maintenance** | Forecasts, candidate updates, model review |
| **IR.08 — Equity valuation** | Focused valuation methods and reconciliation |
| **IR.09 — Issuer and instrument credit** | Claims, terms, liquidity, covenants, repayment and recovery |
| **IR.10 — Scenarios and challenge** | Sensitivities, linked scenarios, explicit alternatives |
| **IR.11 — Earnings and events** | Expectations, results, corporate-event consequences |
| **IR.12 — Research synthesis** | Initiation, theses, counterarguments, invalidation |
| **IR.13 — Macro and cross-asset** | Economic evidence and transmission analysis |
| **IR.14 — Publication and governance** | Research quality and publication preparation |
| **IR.15 — Data and operating interfaces** | Shared services, access, technology, and domain handoffs |

These are logical views, not nested skill directories.

The library serves buy-side, sell-side, independent, advisory, and committee-support research. Its issuers should span industries; placement in a financial-services repository does not restrict coverage to financial-services companies.

## 4. Gap and overlap analysis

The following are verified implementation findings and their architectural implications.

| Finding | Consequence and recommendation |
|---|---|
| Initiation counts supplied claims and combines supplied valuations. | Build real orchestration and preserve analytical artifacts; do not equate section completeness with research validity. [Current assembly](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/coverage-initiation-researcher/scripts/calculate_or_transform.py:63) |
| Three-statement and DCF methods independently forecast using different depreciation/working-capital mechanics. | Integrated valuation needs an accepted forecast contract. Standalone DCF must remain explicitly separate. [Forecast](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/three-statement-model-builder/scripts/calculate_or_transform.py:79), [DCF](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/dcf-modeler/scripts/calculate_or_transform.py:112) |
| Comps applies a common EV bridge to implied valuations. | Correct enterprise-versus-equity claim treatment before relying on affected results. [Calculation](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/comps-analysis-builder/scripts/calculate_or_transform.py:234) |
| The comparator processes aligned structured sections and explicit values. | Extraction completeness and broader structural coverage remain dependencies; “all material differences” requires domain review. [Method](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/financial-document-version-comparator/scripts/calculate_or_transform.py:18) |
| Earnings results accepts one estimate source and one estimate per metric. | Add separately identified guidance, house-forecast, and consensus benchmarks. [Schema](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/earnings-results-analyzer/scripts/validate_input.py:24) |
| Maturity mapping aggregates away detail. | Preserve instrument rows, exact dates, currencies, and source references for liquidity/credit use. [Output](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/capital-structure-maturity-mapper/scripts/calculate_or_transform.py:73) |
| Continuity checks compare scalar balances. | Keep continuity reusable, while adding distinct update preparation and model review. [Method](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/model-roll-forward-auditor/scripts/calculate_or_transform.py:30) |
| Publication checks compare supplied metadata and lists. | Validate actual research evidence and applicable policy separately; checklist results cannot confer clearance. [Checks](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/investment-research/research-publication-preparation-assistant/scripts/calculate_or_transform.py:34) |
| Generic normalization already exists in Finance. | Reuse it; keep research interpretation and earnings quality in IR. [Ownership](/Users/taylor/DevRepo/Skills/fsi-skills-library/skills/finance-operations/financials-normalizer/references/handoffs.md:40) |
| Common investment adapters cover only selected native schemas. | Every additional handoff needs reviewed mappings and actual native validation. Batch/job identity cannot substitute for an investment subject. [Adapter registry](/Users/taylor/DevRepo/Skills/fsi-skills-library/shared/asset-management/investment_contract.py:29) |

Preserve the distinctions between profile and initiation, landscape and sizing, comparison and interpretation, historical bridges and forecasts, preview and results, terms and credit judgment, and preparation and approval.

## 5. Recommended target portfolio

**Portfolio accounting:** 16 existing lineages evolve; 26 workflows are created. The comparator moves outside IR; continuity remains available through shared support and a compatible mode.

The tables below inherit this common charter:

- **Accountability:** Investment Research owns research semantics and conclusions; the named analyst/reviewer is the primary user.
- **Scope:** only explicitly supported issuer, instrument, sector, accounting, geographic, and institutional profiles. Public/private evidence modes are permitted where the method fits.
- **Placement:** flat packages beneath the existing IR category; current locations are identified in Section 2.
- **Evidence:** retain issuer/security identity, periods, consolidation, currency/units, source/model versions, knowledge cutoff, and material assumptions.
- **Access:** authorized supplied inputs are a supported starting point. Connectors, subscriptions, pricing engines, and enterprise systems are separately verified dependencies.
- **Fallback:** preserve useful evidence; mark incomplete coverage; withhold dependent calculations or conclusions. Never invent missing inputs.
- **Controls:** source authenticity, confidentiality, permitted use, numerical validation, professional review, and action authority remain distinct.
- **Overlays:** select purpose, sector, instrument, accounting, geography/jurisdiction, institution, and audience independently.
- **Acceptance:** structural checks plus independently established financial/evidence expectations and appropriate practitioner review. A passing template or hash is insufficient.
- **Exclusions:** no autonomous portfolio implementation, personalized advice, lending approval, legal/audit opinion, publication approval, or external distribution.

**Priority:** P0 foundational/required; P1 high value; P2 expansion; P3 specialist/optional.  
**Phase:** primary feature-delivery phase; critical repairs occur earlier regardless of package priority.

### Scope, evidence, company, and fundamentals

| Skill | Action · priority · phase | User/job and inputs → output | Acceptance and boundary |
|---|---|---|---|
| `investment-research-router` | Create · P0 · 1 | Research users/operators: declared purpose, subject, action, inventory → owner, dependencies, gaps, stage plan | Correct positive/negative routes; planned or uninstalled methods never become available by inference |
| `research-coverage-planner` | Create · P1 · 2 | Analysts/directors: mandate, universe, horizon, resources → coverage/evidence plan | Tasks, sources, owners, and gaps explicit; no portfolio allocation |
| `research-universe-screener` | Create · P1 · 2 | Analysts: eligible universe, dated metrics, criteria → matches, exclusions, coverage | Reproducible criteria; missing observations differ from nonmatches; no invented universe completeness |
| `research-evidence-dossier-builder` | Create · P0 · 1 | Associates/analysts: authorized documents/observations → classified claims, locators, contradictions, coverage | Trace consequential claims to eligible evidence; indexing and extraction remain explicit dependencies |
| `company-profile-builder` | Revise · P1 · 2 | Analysts: eligible factual records → issuer profile and gaps | Correct entity and source basis; distinguish facts from management claims and interpretation |
| `company-business-model-analyzer` | Create · P1 · 2 | Coverage analysts: company/segment economics → value-creation mechanisms, drivers, hypotheses | Supported sector calculations and falsifiable reasoning; reuse specialist owners |
| `market-landscape-researcher` | Revise · P1 · 2 | Sector analysts: defined market and evidence → competition/positioning assessment | Comparable boundaries; qualitative work allowed without fabricated shares |
| `market-sizing-builder` | Revise · P2 · 2 | Research/strategy analysts: population, price/adoption/capacity assumptions → market estimates/ranges | Units and populations reconcile; independence reviewed; single-method results remain partial |
| `filing-disclosure-change-detector` | Revise · P0 · 2 | Associates: aligned filing versions → factual changes and review lanes | Coverage and omitted inventories explicit; thesis materiality requires downstream analysis |
| `financial-statement-analyzer` | Create · P0 · 2 | Equity/credit analysts: statements, notes, normalized records → financial interpretation and bridges | Reported/adjusted bases reconcile; excludes preparation, audit, tax, and lending spreading |
| `earnings-quality-analyzer` | Create · P1 · 2 | Analysts: multi-period statements/notes → accrual, recognition, cash-conversion, sustainability findings | Explain timing and alternative causes; no opaque quality score or misconduct inference |
| `kpi-segment-bridge-builder` | Revise · P1 · 2 | Associates/analysts: definitions, recasts, controls → historical bridges/residuals | Authoritative totals and effective mappings; forecast translation requires new assumptions |

### Modeling and valuation

| Skill | Action · priority · phase | User/job and inputs → output | Acceptance and boundary |
|---|---|---|---|
| `three-statement-model-builder` | Revise · P0 · 2 | Modeling analysts: reconciled history and assumptions → integrated forecast/schedules | Statement, cash, debt, PP&E, and equity checks; financing feasibility and supported sector schedules explicit |
| `financial-model-update-preparer` | Create · P1 · 3 | Analysts/model owners: frozen model and new evidence → candidate plus change ledger | Preserve prior version; attribute cell/formula/assumption changes; no silent live-model replacement |
| `research-financial-model-reviewer` | Create · P0 · 2 | Designated reviewers: model, originals, benchmarks → implementation/economic findings | Independent cases and declared coverage; does not itself establish formal independent assurance |
| `dcf-modeler` | Revise · P0 · 2 | Valuation analysts: accepted forecast or explicit standalone assumptions → FCFF/PV, EV, equity bridge | Consistent cash-flow/discount basis; terminal and bridge checks; incomplete bridge limits equity conclusion |
| `comps-analysis-builder` | Revise · P0 · 2 | Equity analysts: peers, dated prices/estimates, financials → peer statistics/cross-checks | Inclusion rationale, comparable bases, correct EV/equity treatment; no automatic peer suitability |
| `dividend-residual-income-modeler` | Create · P1 · 2 | Equity analysts: distributions or book-value/earnings/capital paths → equity valuation | Supported distribution constraints and rollforwards; distinct method modes and cost-of-equity basis |
| `asset-based-valuation-modeler` | Create · P1 · 2 | Asset/sector analysts: asset values, ownership, liabilities → NAV/equity bridge | Coverage, dates, ownership, realization basis; no appraisal opinion or assumed book-value equivalence |
| `sum-of-the-parts-valuation-builder` | Create · P1 · 2 | Coverage analysts: component valuations and group adjustments → group valuation | Reconcile ownership, intercompany items, corporate costs/tax; avoid double counting |
| `valuation-reconciliation-analyzer` | Create · P1 · 2 | Analysts/reviewers: appropriate method outputs → explained differences and reasoned range | Align claim/date/currency/share basis; preserve disagreements; no forced averaging |
| `scenario-sensitivity-generator` | Revise · P0 · 2 | Analysts: baseline, overrides, supported methods → sensitivities/scenarios | Reproduce baseline and constraints; integrated scenarios reuse canonical runners; no implied probabilities |

### Corporate issuer and instrument credit

| Skill | Action · priority · phase | User/job and inputs → output | Acceptance and boundary |
|---|---|---|---|
| `issuer-capital-structure-mapper` | Rename/expand · P0 · 2 | Credit analysts: entity/claim records and obligations → capital structure/service schedules | Instrument/currency/date/source detail survives; concentration alone is not refinancing feasibility |
| `credit-document-terms-reviewer` | Revise · P0 · 2 | Credit analysts: operative documents or reviewed term register → definitions/uncertainties | Amendment lineage and instrument identity; counsel resolves disputed interpretation/enforceability |
| `issuer-credit-researcher` | Create · P0 · 2 | Credit analysts: business, financial, terms, liquidity/downside findings → issuer assessment | Trace repayment conclusions and contrary evidence; excludes agency-rating assignment and lending approval |
| `issuer-liquidity-refinancing-analyzer` | Create · P0 · 2 | Credit analysts: accessible cash, facilities, operating uses, service schedules → funding gaps/scenarios | Availability and coverage reconcile; incomplete evidence prevents an unqualified sufficiency conclusion |
| `covenant-headroom-analyzer` | Create · P1 · 2 | Credit analysts: applicable definitions/tests and financials → headroom/exceptions | Definition-matched arithmetic and test dates; no legal default/waiver decision |
| `credit-relative-value-analyzer` | Create · P1 · 2 | Credit analysts: issuer/issue evidence, prices/curves/options → compensation-for-risk analysis | Eligible marks and supported calculations; unavailable pricing permits unpriced analysis only |
| `credit-recovery-scenario-analyzer` | Create · P1 · 2 | Credit analysts: claims, collateral, values, costs/timing → conditional waterfalls | Conserve value and avoid duplicate collateral; unresolved legal priority remains explicit |
| `issuer-credit-surveillance-reviewer` | Revise · P0 · 2 | Credit analysts: prior baseline and new observations → changes/watch items/reassessment tasks | Comparable perimeter and instrument context; full re-underwriting remains a separate job |

### Earnings, synthesis, macro, and specialist research

| Skill | Action · priority · phase | User/job and inputs → output | Acceptance and boundary |
|---|---|---|---|
| `earnings-preview-packet-builder` | Revise · P1 · 2 | Associates: frozen guidance, estimates, history, event → expectations/questions | Pre-release eligibility and fiscal comparability; attributed house forecasts consumed, not silently originated |
| `earnings-results-analyzer` | Revise · P1 · 2 | Analysts: released actuals and frozen benchmarks → separate comparisons/drivers | Guidance, house, consensus distinct; missing one benchmark limits only its comparison |
| `coverage-initiation-researcher` | Revise · P1 · 2 | Coverage analysts: accepted component research → integrated initiation draft | Preserve producer artifacts and gaps; method-appropriate completeness, no compulsory blended value |
| `investment-thesis-developer` | Create · P0 · 2 | Equity/credit analysts: evidence and analysis → proposition, catalysts, downside, invalidation | Supporting/contrary evidence and observable triggers; portfolio monitoring/implementation stays adjacent |
| `corporate-event-impact-reviewer` | Create · P2 · 3 | Analysts: event terms/state and baseline → financial/claim/thesis impacts | Announced/completed and actual/pro-forma distinct; no transaction execution |
| `macroeconomic-researcher` | Create · P2 · 4 | Economists/analysts: official releases/vintages and assumptions → assessment/scenarios | Definitions and historical eligibility preserved; no unsupported causal or allocation conclusions |
| `cross-asset-theme-researcher` | Create · P2 · 4 | Strategists: macro/industry/issuer/market evidence → transmission map | Trace channels and competing explanations; no portfolio weights or uncomputed backtests |
| `sovereign-credit-researcher` | Create · P3 · 4 | Sovereign analysts: fiscal/external/debt perimeter → financing/debt-capacity assessment | Supported sovereign framework and reconciliations; no corporate EBITDA fallback |
| `public-finance-credit-researcher` | Create · P3 · 4 | Specialists: obligor, pledges, budgets, revenues/debt → public-credit assessment | Actual obligor/revenue structure and jurisdiction; no assumed sovereign support or legal pledge opinion |
| `structured-credit-researcher` | Create · P3 · 4 | Specialists: collateral, servicing, transaction terms/waterfall → pool/tranche analysis | Validated mechanics and benchmarks; absent engine/documents produce a capability gap |

### Publication and research quality

| Skill | Action · priority · phase | User/job and inputs → output | Acceptance and boundary |
|---|---|---|---|
| `research-publication-preparation-assistant` | Revise · P0 · 2 | Associates/editors: frozen draft and applicable configuration → review packet | Actual evidence, rights, disclosures, and audience checks; unrated profiles supported; no approval/distribution |
| `research-quality-reviewer` | Create · P2 · 3 | Research leads/reviewers: mandate, claims, methods, review artifacts → quality findings | Check consistency and consequential claims; retain coverage limits; consume specialist reviews rather than duplicate engines |

These priorities preserve the Part 6 portfolio. Critical defects and minimum human review remain urgent even where the corresponding automated expansion is P1 or P2.

## 6. Folder, taxonomy, contracts, and ownership

Keep packages at the repository’s established depth. Some checks assume `skills/<category>/<name>/SKILL.md`; recursive validation alone does not establish nested-folder compatibility. [Discovery constraint](/Users/taylor/DevRepo/Skills/fsi-skills-library/tools/check_asset_management.py:15)

The proposed structure is:

```text
/Users/taylor/DevRepo/Skills/fsi-skills-library/
├── skills/
│   ├── investment-research/
│   │   ├── README.md
│   │   ├── investment-research-router/
│   │   └── <each other approved canonical skill name>/
│   │       ├── SKILL.md
│   │       ├── references/
│   │       ├── scripts/
│   │       ├── assets/
│   │       ├── evals/
│   │       └── CHANGELOG.md
│   └── data-ai-model-governance/
│       └── document-version-comparator/
├── catalog/
│   ├── investment-research-capabilities.json
│   ├── investment-research-routes.json
│   ├── investment-research-migrations.json
│   └── investment-resource-lock.json
├── shared/
│   ├── workflow-review/
│   ├── investment-data/
│   ├── investment-analytics/
│   └── investment-research/
│       ├── schemas/
│       ├── references/
│       ├── glossaries/
│       ├── overlays/
│       └── templates/
└── docs/
    └── investment-research/
        ├── SUPPORT-MATRIX.md
        ├── DISPOSITION.md
        ├── CONTRACTS-AND-PACKAGING.md
        ├── SOURCE-GOVERNANCE.md
        └── MIGRATION.md
```

This is a proposal, not a created tree.

**Naming and indexes**

- Globally unique lowercase names with hyphens; frontmatter name matches directory.
- Stable capability IDs independent of mutable names/paths.
- One primary taxonomy family; secondary facets permitted.
- One canonical route registry and migration registry.
- README, support matrix, disposition report, and portable router copies are generated views.
- Planned entries remain in the capability roadmap until real packages are delivered.
- Preserve workbook/additions/overrides as catalog authority.

The current [resolver](/Users/taylor/DevRepo/Skills/fsi-skills-library/tools/resolve_skill.py:9) needs explicit IR registry support and safe terminal-target resolution. The [resource synchronizer](/Users/taylor/DevRepo/Skills/fsi-skills-library/tools/sync_investment_resources.py:47) likewise needs IR package selection. Retirement must survive catalog regeneration, not merely remove a folder.

**Shared data models**

| Record | Required content |
|---|---|
| Issuer/entity | Namespaced identity, aliases, legal/consolidated scope, relationships, borrower/issuer/guarantor roles |
| Security/instrument | Claim identity, class/tranche, issuer/obligor, currency, priority, collateral/guarantees, corporate actions |
| Financial period | Instant/duration, fiscal calendar, start/end, framework, consolidation, restatement vintage |
| Financial observation | Value, currency/unit/scale, metric/denominator, reported/adjusted/forecast classification |
| Estimate/guidance | Benchmark kind, provider/statistic, metric/period, capture/availability time, snapshot/version |
| Market observation | Quote/curve type, venue, timestamp, bid/ask/close convention, settlement/adjustment basis |
| Assumption | Driver, affected periods, source or judgment, rationale, scenario, override/dependencies |
| Source/citation | Authority for the field, document/version, locator, publication/effective/retrieval times, digest provenance |
| Model/calculation | Inputs, method/engine versions, formulas/transformations, tolerances, results, residuals |
| Review/publication | Artifact binding, purpose/audience, policy/profile versions, findings, review coverage, separate authorization references |

Missing, unavailable, inapplicable, and zero must remain distinguishable.

Reuse the existing workflow/investment evidence stack rather than introduce another generic envelope. Keep the canonical investment adapter despite its historical AM directory until a separately controlled relocation is justified.

Retain originals in protected storage. Publication projections should minimize content and enforce audience rights. Hashes do not establish source authenticity, licenses, or approval.

**Templates and maintenance**

Maintain company-profile, initiation, earnings-preview/results, issuer-credit, valuation/reconciliation, thesis, model-review, quality-review, and publication templates. Reuse scope, evidence, assumptions, counterarguments, limitations, and review sections.

Assign source ownership and update triggers:

| Resource | Owner and trigger |
|---|---|
| Filings/statements/KPIs | Data/Finance/IR stewards; release, amendment, restatement, extraction correction |
| Credit terms/claims | Document and credit owners; agreement, amendment, waiver, financing event |
| Prices/estimates | Data owner; requested observation/cutoff and permitted snapshot |
| Macro series | Economics/data owner; release and revision vintage |
| Methods/overlays | Method owner and relevant specialist; source changes, scope changes, recertification |
| Rights/access | Data-rights/IAM owners; current use and contract/entitlement changes |

**Cross-domain boundaries**

| Domain | Primary ownership |
|---|---|
| Asset Management | Portfolio allocation/construction/sizing/hedging, fund/manager diligence, book monitoring |
| Wealth Management | Personalized suitability, planning, client advice |
| Investment Banking | Transactions, fundraising, deal models/process, negotiation/execution |
| Capital Markets | Issuance, trading/settlement operations, elections, designated pricing workflows |
| Banking | Underwriting/approval, facility operations, collections/workouts |
| Insurance | Actuarial/reserving/statutory/ALM operating conclusions |
| Finance, audit, tax, legal | Preparation, normalization policy, audit/tax/legal opinions |
| Compliance/publication owners | Applicable conduct, communications, approval and distribution |
| Enterprise Risk/quant specialists | Enterprise aggregation/stress; strategy/backtest methods |
| DataAI/data analytics | Generic extraction, normalization, lineage, data quality, technical/model governance |
| Cybersecurity/architecture | Security, access, platform/interface design |
| External Public Equity Investing provider | Separate provider identity and contracts; no automatic aliasing to repository IR |

Funds, derivatives, and digital assets route by actual economic object. Underlying issuer research may be IR; fund operations, portfolio use, pricing engines, and native-token methods retain their owners or explicit gaps.

## 7. Routing and composability assessment

All 27 representative requests have a proposed owner. These are **conceptual evaluations**, not evidence of executed integrated workflows.

Inputs, method profiles, outputs, and tool dependencies inherit the charters above.

| Request | Primary and supporting sequence | Decisive check or bounded outcome |
|---|---|---|
| 1. Factual issuer profile | Profile ← dossier/extraction | Resolve identity and verify passages; incomplete extraction means partial coverage |
| 2. Equity initiation | Initiation ← company/history/model/valuation/thesis | Same forecast, scenario, claim, and share basis; missing analysis remains visible |
| 3. Credit initiation | Issuer credit ← claims/terms/liquidity/downside | Material missing claims/funding prevents a full conclusion |
| 4. Document differences | Shared comparator → domain interpretation | “All” depends on extraction coverage; materiality needs explicit criteria |
| 5. Filing relevance to thesis | Thesis reassessment ← filing changes/affected analyses | No prior thesis → factual-change partial and baseline request |
| 6. Industry positioning | Landscape ← company/business evidence | Comparable market definition; qualitative work without invented shares |
| 7. Market estimate | Sizing ← landscape/assumptions | Units, overlap, time, and method independence |
| 8. Normalize/reconcile | Finance normalizer → statement analysis | Reconstruct every affected period and adjustment basis |
| 9. Earnings quality | Quality ← statements/KPIs/notes | Explain earnings-to-cash and alternatives; no fraud/audit inference |
| 10. Three-statement forecast | Model ← history/assumptions → review | Identities and financing feasibility; no unexplained plug |
| 11. KPI/segments | KPI bridge ← disclosures/normalization | Missing control totals cannot become “reconciled” |
| 12. Comparables | Comps ← market/estimate/financial evidence | Peer rationale, metric bases, vintages, correct claim treatment |
| 13. DCF | DCF ← accepted forecast/claims → review | Consistent cash flows/discounting and complete equity bridge |
| 14. Valuation differences | Reconciliation ← appropriate methods | Explain incompatible assumptions; no forced averaging |
| 15. Coherent scenarios | Scenario workflow → canonical methods | Reproduce one baseline; preserve shared constraints |
| 16. Earnings preview | Preview ← frozen expectations/history | No post-release knowledge; absent consensus limits that comparison |
| 17. Results comparisons | Results ← released actuals/frozen benchmarks | Separate guidance/house/consensus; compatible definitions |
| 18. Model roll-forward | Update → comparison/recalculation → model review | Preserve original; formula access determines review completeness |
| 19. Debt/refinancing | Mapper → liquidity/refinancing | Instrument detail survives; histogram alone cannot establish funding ability |
| 20. Credit terms | Terms ← operative document lineage | Missing amendments/interpretations remain unresolved |
| 21. Incomplete liquidity | Liquidity ← known sources/uses/scenarios | Restricted/conditional funding is not assumed available |
| 22. Event surveillance | Surveillance ← event/updated analyses | Comparable perimeter; deduplicate events; new baseline without recursion |
| 23. Thesis development | Thesis ← relevant analytical evidence | Counterarguments and observable invalidation conditions |
| 24. Specialist issuer | Requested workflow + accepted sector method | Overlay alone cannot create a bank/insurer/property engine |
| 25. Publication package | Preparation ← quality/specialist findings | Applicable audience rights and controls; no clearance inferred |
| 26. Analyst copilot design | Existing architecture planner ← IR/DataAI/security | Actual interface/access contracts; design is not deployment |
| 27. Automation suitability | Existing automation assessor ← IR/permission/evaluation | Measured quality/control evidence; no activation or entitlement grant |

**Required response behavior**

- Ambiguous identity, claim, or purpose: request context before dependent work.
- Missing market/consensus access: preserve supported fundamentals; withhold dependent comparisons.
- Conflicting periods, currencies, definitions, or accounting: require explicit reconciliation.
- Missing amendments or material obligations: preserve inventory; withhold affected credit conclusions.
- Missing assumptions: return historical analysis and evidence requests.
- Stale/ineligible evidence: do not present mixed-vintage results as contemporaneous.
- Confidential/MNPI uncertainty: stop affected processing/sharing pending the designated owner.
- Portfolio, legal, personalized-advice, publication, or execution requests: delegate with bounded artifacts.

A useful partial must remain partial downstream.

Handoffs must validate the actual producer result against retained input, then validate mappings and the receiver-native request. A shared envelope, artifact ID, or prose handoff is insufficient.

## 8. Reuse and specialization model

Keep six dimensions independent: **workflow, research purpose, sector/business model, instrument, accounting/geographic/legal context, and institutional responsibility**.

| Reuse form | Appropriate use |
|---|---|
| Shared component | Provenance, identifiers, dates, units, comparison, arithmetic, reconciliation, change tracking |
| Common workflow with overlays | Same professional job with different terminology, evidence, context, or review conditions |
| Explicit mode | Supported alternative path within the same job/output contract |
| Method module | Different formulas, schedules, assumptions, or claim mechanics |
| Separate skill | Materially different job, evidence, output, lifecycle, or accountable review |
| Adjacent handoff | Another function owns the method or decision |

Substantive boundaries include:

- **Equity versus credit:** share issuer evidence; preserve residual-equity, repayment, issue-protection, and priced-compensation questions.
- **Issuer versus instrument:** parent strength does not establish every subsidiary claim’s support or recovery.
- **Corporate versus financial institutions:** banks/insurers require supported funding, losses/reserves, capital, and distributability methods.
- **Public versus private:** vary evidence/access profiles; complex private rights may require additional claim-allocation methods.
- **Accounting bases:** preserve reported, management-adjusted, analyst-adjusted, and conversion views separately.
- **Monitoring:** share mechanics while retaining IR issuer review and AM portfolio ownership.
- **Publication:** vary institution/audience regimes without multiplying entire workflows.

A common discounting primitive does not make different cash flows interchangeable. [Valuation principles](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/background/valintro.htm)

**Overlay resolution**

1. Establish actual context and requested job.
2. Select a supported method and required profiles.
3. Check evidence and relevant effective/knowledge dates.
4. Combine compatible requirements by owned fields.
5. Preserve conflicting values/definitions rather than overwrite them.
6. Resolve material conflicts through the accountable owner.
7. Pin the resolved versions and reassess after material changes.

Each profile needs an owner, sources, version, applicability predicates, effective/review dates, method/schema compatibility, exclusions, and validation evidence.

Changing a threshold or label cannot convert the current fixed-charge proxy into contractual DSCR. Likewise, a date-only record cannot establish intraday eligibility, and an institutional preference cannot overwrite a governing contract or reported figure.

## 9. Prioritized implementation roadmap

| Phase | Work, sequence, and benefit | Dependencies, risks, and completion gate |
|---|---|---|
| **1 — Structure/evidence/controls** | Freeze scope; repair critical outputs; establish contracts, registry/routing/migration support; deliver bounded router and dossier. | Retained originals, independent cases, catalog inputs, owners. Gate: no unresolved critical defect in advertised paths; truthful support/rights states; legacy compatibility and portability verified. |
| **2 — Foundations** | Company/context and normalized history → forecasts/valuation and claims/credit → earnings/thesis/initiation/publication inputs. | Statements/notes, terms/amendments, assumptions, suitable market snapshots, reviewers. Gate: each method has independent expected results, practitioner review, and a minimal validated handoff path. |
| **3 — Integration/quality** | Controlled updates, event analysis, canonical scenario execution, surveillance/thesis transitions, research-quality review, copilot/automation evaluation. | Frozen models, formula/recalculation access, actual adapters/connectors. Gate: all 27 request families and adverse variants exercise correct identities, calculations, timing, permissions, issues, and failure behavior. |
| **4 — Specialist expansion** | Macro/themes, sovereign/public finance/structured credit, sector schedules, complex structures, advanced scenarios and interfaces. | Specialist data, methods, engines, benchmarks, qualified review. Gate: named supported combinations demonstrate numerical, economic, institutional, and integration acceptance. |

Primary feature allocation remains **2 + 32 + 3 + 5 = 42**. Earlier skills receive later integration work.

Pull immediately needed specialist methods into foundational delivery once prerequisites are ready. Do not substitute generic corporate calculations while calling the specialist request supported.

Keep five acceptance gates separate:

1. Software correctness.
2. Practitioner acceptance.
3. Institutional acceptance.
4. Deployment readiness.
5. Authority for the specific action.

Track source fidelity, unsupported assertions, reconciliation failures, independent benchmark agreement, lost issues, formula-change attribution, routing, reviewer rework, and recovery. Define tolerances by method and consequence.

A correct unsupported route is a successful routing outcome, not proof of analytical implementation.

The repository’s [release standards](/Users/taylor/DevRepo/Skills/fsi-skills-library/docs/BUILD-STANDARDS.md:82) already require more than structural validation. Dates and budgets should follow confirmed scope, data/tool availability, and review capacity.

## 10. Remaining design decisions

These are genuine implementation choices; they do not reopen the agreed ownership model.

| Decision | Recommended default | Evidence that would change it |
|---|---|---|
| Initial users and acceptance profiles | A small, explicitly named institution/audience, accounting basis, issuer/instrument set | Actual demand, representative artifacts, reviewers, and material specialist needs |
| Canonical forecast versus standalone DCF | Integrated DCF consumes one accepted forecast; standalone mode remains separately identified | Strong standalone-user demand and independently validated compatibility |
| Early sector scope | Bring necessary bank/insurer/property methods forward; otherwise declare gaps | Immediate user need plus available data, schedules, and qualified acceptance |
| Operative terms source | Reviewed consolidated register with original/amendment lineage | Accepted extraction/consolidation method and document-owner benchmarks |
| Pricing/waterfall engines | Vendor-neutral interfaces to accepted supplied outputs or provisioned engines | Installed access, licensing, reproducible inputs, independent benchmarks |
| Internal credit scale | Qualitative draft assessment; agency opinions remain attributed | Institution-owned methodology, calibration, governance, and authority |
| Evidence access | Supplied evidence first; separately provisioned read-only adapters | Verified principal, entitlement, purpose, retention, and operating controls |
| Native schema evolution | Preserve compatible schemas; add reviewed mappings and version essential changes | Inability to represent identity, timing, meaning, or restrictions faithfully |
| Formal independent assurance | Research reviewers supply bounded findings; institution determines formal validation | Model classification, applicable framework, independence, and institutional policy |
| Publication regime | Internal review artifacts initially | Adopted audience/regime profile and authentic approval/distribution process |
| Workbook reconciliation | Preserve approved catalog inputs; retain workbook reproduction as a distinct gate | Actual authoritative workbook snapshot and reproducible generation |

No default grants access, publication rights, or action authority.

## 11. Research sources and coverage limits

Repository findings above are supported by actual definitions, schemas, scripts, contracts, manifests, and build tools. Architectural recommendations are proposals, not claims of implemented functionality.

The external refresh was verified against primary sources on October 20, 2026.

| Source | Status, scope, and architectural consequence |
|---|---|
| [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) | Official technical documentation for submissions/XBRL access. Its aggregation limits and fiscal-period cautions reinforce the need to retain filing/context identity rather than treat API records as a complete normalized research dataset. |
| [SEC non-GAAP C&DIs](https://www.sec.gov/rules-regulations/staff-guidance/corporation-finance-interpretations/non-gaap-financial-measures) | US staff interpretive guidance. Supports careful definitions and reconciliations; do not encode every adjusted metric as economically comparable or apply issuer rules universally to all research outputs. |
| [IFRS 18](https://www.ifrs.org/issued-standards/list-of-standards/ifrs-18-presentation-and-disclosure-in-financial-statements/) | Issued accounting standard, effective for annual periods beginning on/after **January 1, 2027**, with early application permitted. New presentation and management-defined performance-measure requirements justify versioned accounting mappings and transition handling. |
| [FASB ASU 2023-07](https://fasb.org/page/PageContent?pageId=%2Fprojects%2Frecently-completed-projects%2Fsegment-reporting.html) | US GAAP segment-disclosure update for applicable public entities. Annual effective dates begin after **December 15, 2023**; interim dates after **December 15, 2024**. Supports richer segment expense evidence and version-aware comparisons. |
| [FASB ASU 2025-01 clarification](https://fasb.org/page/PageContent?pageId=%2Fprojects%2Frecently-completed-projects%2Fdisaggregation-income-statement-expenses-clarifying-the-effective-date.html) | Clarifies ASU 2024-03 adoption for public business entities: annual periods beginning after **December 15, 2026**, interim periods within annual periods beginning after **December 15, 2027**. Mapping/source maintenance must follow actual adoption. |
| [IFRS 17](https://www.ifrs.org/issued-standards/list-of-standards/ifrs-17-insurance-contracts/) | Insurance-specific accounting measurement/presentation. Supports substantive insurer methods and reviewed accounting inputs, without transferring actuarial ownership to IR. |
| [FINRA 2241](https://www.finra.org/rules-guidance/rulebooks/finra-rules/2241), [FINRA 2242](https://www.finra.org/rules-guidance/rulebooks/finra-rules/2242) | Current US FINRA-member research rules with defined scope and exclusions. Equity and debt provisions differ; 2242 is not a universal regime for municipal securities, Treasuries, or every credit communication. Publication profiles require actual applicability review. |
| [FCA PS24/9](https://www.fca.org.uk/publications/policy-statements/ps24-9-payment-for-optionality-investment-research), [PS25/4](https://www.fca.org.uk/publications/policy-statements/ps25-4-investment-research-payment-optionality-fund-managers) | Final UK research-payment changes: the earlier option became available **August 1, 2024**; PS25/4 was published **May 9, 2025** for specified fund-manager populations. Research access/payment policy must be institution-specific; this is not permission to purchase or redistribute data. |
| [Federal Reserve SR 26-2](https://www.federalreserve.gov/supervisionreg/srletters/sr2602.htm), [revised guidance](https://www.federalreserve.gov/frrs/guidance/supervisory-guidance-on-model-risk-management.htm) | **April 17, 2026** guidance superseding SR 11-7 and SR 21-8. It is scoped banking guidance, not enforceable standards or a universal library requirement. It expressly excludes generative and agentic AI; traditional model assurance and agent evaluation therefore need separately determined governance. |
| [FSB private-credit report](https://www.fsb.org/uploads/P060526.pdf) | Dated **May 6, 2026** analytical report, not binding requirements. Data limitations, borrower/fund distinctions, valuation, and interconnectedness support separate issuer-credit, fund, and risk ownership. |
| [IMF sovereign framework](https://www.imf.org/en/publications/dsa/sovereign-risk-and-debt-sustainability-analysis-for-market-access-countries) | Sovereign-specific methodology for its stated population. Supports a distinct specialist workflow rather than corporate-ratio substitution; not a universal sovereign/public-finance implementation. |
| [ALFRED vintage documentation](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html) | Official documentation distinguishes observation periods from information vintages. Supports historical replay; date-based vintages do not themselves establish intraday earnings eligibility. |
| [CFA Standard V(A)](https://www.cfainstitute.org/standards/professionals/code-ethics-standards/standards-of-practice-v-a) | Professional diligence/reasonable-basis standard for members/candidates, not general legislation. Useful for evidence and challenge design. |
| [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) | Voluntary framework supporting documented evaluation, limitations, governance, and monitoring. It does not establish institutional acceptance or action authority. |
| [Damodaran valuation principles](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/background/valintro.htm), [financial-services discussion](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/littlebook/financialsvccompanies.htm) | Primary methodological explanations of claim/cash-flow consistency and financial-firm valuation difficulties. These inform method selection; they are not binding standards. |

**Coverage limits:** this blueprint does not certify global legal applicability, commercial-data licenses, complete agency methodologies, enterprise source authenticity, live connectors, pricing engines, practitioner acceptance, or deployment readiness. Those require the actual institution, datasets, methods, and operating environment. No executable workflow tests were newly run during consolidation.

The complete eleven-part review is now consolidated. **Implementation remains unstarted.**

