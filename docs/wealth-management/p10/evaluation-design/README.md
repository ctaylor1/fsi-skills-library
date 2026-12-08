# P10 independent specialist-gap evaluation design

These four synthetic source packets were designed against the frozen pre-P10 contracts. They address the two specialist-depth omissions retained in P4 and still named after P9: complete lot bridges, and maturity resources beyond the displayed lending horizon. None is a reused P4 example.

Only `public/<case-id>/` is writer input. `private/` contains predeclared expected values, acceptance criteria, adverse tests and baseline observations; it must not be included in a writer or implementation context. This separation is an evaluation convention, not enforced filesystem isolation or a claim of blind review. The evaluator authored these cases and has prior control-implementation experience; specialist implementers have not been given the expected values.

| Case | Requested work | Supplied original inputs | Intended report recipients |
| --- | --- | --- | --- |
| P10-LOT-01 | Repeated specified-lot sales, earlier purchase settlement, explicit tax fee split | Rebalancing and tax native inputs plus raw/typed packet | Amara, Theo |
| P10-LOT-02 | Fractional sale, fully depleted lot/position, separate proposed repurchase and qualified household tax screen | Rebalancing and tax native inputs plus raw/typed packet | Nora, Elias |
| P10-MAT-01 | Short service horizon, longer securities-backed maturity, rate/collateral stress and separate amortizing comparison | Lending native input plus raw/typed packet | Luca, Sana |
| P10-MAT-02 | Zero-rate short horizon; earlier scalar control and later dated resource inventory | Unchanged legacy lending input, later original dated supplement and raw/typed packet | Freya, Dev |

All source records are supplied as of November 8, 2026, with explicit person grants and dates. The recognized client in each packet has no grant. Source `data` records are synthetic supplied facts and assumptions, not package-calculated results or independently approved facts. The structured native inputs serialize these originals. No field, draft or folder review is prefilled; source claims, declared permissions and model identities remain unauthenticated.

MAT-02's later MD7 record explicitly supersedes the earlier undated resource assertion for the primary dated review. The old native input remains byte-identical as a historical control. A writer maps the supplied dated original into the compatible optional schema and retains both requests and outputs. A contractual calendar date is supplied; it must not be inferred from modeled monthly periods. No expected net-resource total appears in the public supplement.

The package contains four ten-item rubrics (40 substantive evaluation cells), four independently computed expectation files, and 32 adverse/invalid/control variants. Six existing-schema input files validate against the frozen pre-P10 packages. A seventh dated-mode request is intentionally left for source-grounded preparation from MD7. Native execution and complete reviewed-folder completion are separate observations; a numerically useful artifact does not imply either was performed.

The intended final exercise is four useful internal reports, with actual rebalancer-to-tax execution for both lot cases and actual lending calculations for both maturity cases. Full native diagnostics remain evaluation evidence. A lean separately reviewed candidate can carry the material facts, calculations and prose into the shared evidence/audience/complete-folder gates. It must not classify generated diagnostics as raw source evidence or fabricate an independent review. Unknowns, unresolved origin/owner/date records, prior failures and original files remain visible.

Run the private expectation and integrity checks only in the evaluator context, with `PYTHONDONTWRITEBYTECODE=1` and `python -B`. Do not rerun case-authoring scripts after freeze: they can overwrite case construction files. Frozen SHA inventories, not case names alone, define the evaluated inputs. Later discovered design errors require a new version and explicit preserved history.
