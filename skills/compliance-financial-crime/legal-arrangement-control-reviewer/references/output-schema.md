# Native output contract

The [shape schema](output-schema.json) fixes draft/authority boundaries. Actual
[output validation](../scripts/validate_output.py) reconstructs the entire result
against the detached original and rejects any altered value, field, issue, locator,
input hash or action claim. Hashes establish integrity, not source truth.

Foundation2.0 retains actual context, cutoff, source refs, claim locators and inherited
issues. Status is needs-evidence when unresolved issues remain, otherwise
draft-for-human-review. `human_review_required=true`, `source_truth=unverified`,
`action_taken=false`, `approval=not_requested` and `execution=not_performed` always.

Results contain exactly the native domain method's profile review, retained
observations, supported/unknown dependent values and explicit unperformed decisions.
No detached validation or source consistency check establishes acceptance.
