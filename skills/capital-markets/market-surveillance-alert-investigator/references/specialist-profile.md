# Specialist profile contract 1.0

Apply this contract with the unchanged compliance-foundation/2.0 envelope. The six
Phase4 specialist methods require explicit workflow.context.sector and activity in
addition to the original institutional/subject/jurisdiction context. No country,
sector, legal duty, licensing status or quantitative threshold is assumed.

data.profile has exactly these fields, each an exact claim with value, source_refs
and fact_ids: profile_id, version, sector, activity, jurisdictions, legal_entity_id,
effective_from, effective_to, reviewed_on, review_owner, authority_scope, method_ref,
method_version, adopted, applicability_reviewed, conflicts_resolved. Jurisdictions is
a distinct string list; dates use YYYY-MM-DD; the last three fields are booleans.
Explicit nulls and missing source facts are unknown evidence. Malformed claim types
or omitted profile shape reject; supported independent observations can survive an
unknown or inconsistent profile, while dependent positive comparisons are withheld.

The supplied profile must match sector/activity/legal entity and cover the home and
every affected jurisdiction identified by the specific job. Its effective period
covers assessment and its actual reviewed_on cannot exceed the knowledge cutoff or
the receipt date of any cited review evidence. Future planned effective_to is a separate
concept and is not treated as a completed review event. Publication,
receipt, expiry and exact fact mappings retain Foundation2.0 constraints. A home-country
match cannot establish a foreign entity/corridor/arrangement/venue's applicability.

review_profile returns eligible only for internal supplied-evidence consistency.
It is not a legal opinion, verified appointment, current-law completeness, approval,
institutional adoption authentication, professional acceptance or execution permission.
All native results remain drafts, human-reviewed, action_taken=false and source truth
unverified. The profile's stated authority_scope never overrides these boundaries.

Do not send a profile or native payload to another audience, jurisdiction, subject or
schema through a catalog alias. The existing strict common handoff and two Phase3
review projections remain unchanged; no Phase4 cross-object or disclosure adapter is
registered. Phase4 output can inform its professional owner without implying an
automatic investigation, customer status, transaction restriction, filing or market
abuse decision.
