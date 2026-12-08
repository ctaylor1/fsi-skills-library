# Settlement handoffs and mode ownership

The package owns both payout report normalization (explain-payout) and scoped settlement
comparison (reconcile-settlement). Reuse an existing report snapshot with the same content
hash and scope; do not create an additional summarizer execution.

Transaction/order matching goes to payment-transaction-reconciler. Settlement breaks
produce `owner_review_requests` for settlement operations with source references,
partition, checks and unresolved issues. They do not produce automatic bank-exception
handoffs: that package requires normalized ISO bank-payment evidence and excludes
merchant funding. Obtain missing source records and rerun reconciliation. A separate
bank-payment investigation may be requested only when its actual native evidence and
scope are present. Interpretation of camt/pacs fields goes to iso-20022-message-interpreter. Fee advice
goes to merchant-payment-cost-analyzer; a chargeback shown in a report routes to the merchant dispute
evidence workflow. General ledger analysis goes to gl-reconciler and requires independent
booking evidence; no discrepancy in this package is itself a proposed journal.

The legacy `investigation_handoffs` array is empty. Human review requests carry a
stable review ID, case ID, lead owner, scope, checks, source refs and unresolved issues;
they are not executable skill inputs. Their action_mode is read-only and
authority_granted is false. Any separately assembled skill handoff must map and
validate the target's own native input independently.
A handoff cannot authorize posting, payment repair, communication or a system state change.

Phase 1 handoff: retain case/participant/rail/jurisdiction, original source references and unresolved issues using payment-contract.md. Validate the target native input independently; renamed skills are not assumed input-compatible. Local IDs and hashes grant no authority and do not persist or accept a case. Only invoke installed capabilities within the requested scope.
