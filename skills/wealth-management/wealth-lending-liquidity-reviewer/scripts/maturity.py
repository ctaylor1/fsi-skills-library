"""Separate term-end principal diagnostics from sourced, dated repayment resources."""
from wealth_contract import iso_date, nonempty, source_errors
from wealth_workflow import add, cited, dec, enum, money, number, rows, texts


def validate_maturity(loan, doc, errors):
    review = loan.get('maturity_review')
    if review is None:
        return
    if not isinstance(review, dict):
        errors.append('maturity_review must be an object or null')
        return
    if review.get('household_id', doc['household_id']) != doc['household_id']:
        errors.append('maturity_review household_id must match the request')
    if review.get('currency') not in (None, 'USD'):
        errors.append('maturity_review currency must be USD or null; no inferred FX')
    if not enum(review.get('resource_coverage'), {'complete', 'partial', 'unknown'}):
        errors.append('maturity_review resource_coverage must be complete, partial or unknown')
    for field in ('principal_due', 'other_amount_due'):
        value = review.get(field)
        if value is not None and (not number(value) or dec(value).as_tuple().exponent < -2):
            errors.append('maturity_review.' + field + ' must be nonnegative money or null')
    due = review.get('due_date')
    if due is not None and (iso_date(due) is None or due < doc['as_of']):
        errors.append('maturity_review.due_date must be current/future ISO date or null')
    if iso_date(due) and iso_date(loan.get('funding_date')) and due < loan['funding_date']:
        errors.append('maturity date cannot precede proposed funding')
    economic_ids = set()
    for resource in rows(review, 'resources', errors, 'resource_id'):
        eid = resource.get('economic_resource_id')
        if not nonempty(eid) or (isinstance(eid, str) and eid in economic_ids):
            errors.append('maturity resource economic_resource_id must be nonempty and unique; no duplicate asset aliases')
        if isinstance(eid, str):
            economic_ids.add(eid)
        if resource.get('household_id', doc['household_id']) != doc['household_id']:
            errors.append('maturity resource household_id must match the request')
        if not nonempty(resource.get('description')):
            errors.append('maturity resource description is required')
        if resource.get('currency') not in (None, 'USD'):
            errors.append('maturity resource currency must be USD or null; no inferred FX')
        for field in ('amount', 'reserved_elsewhere'):
            value = resource.get(field)
            if value is not None and (not number(value) or dec(value).as_tuple().exponent < -2):
                errors.append('maturity resource ' + field + ' must be nonnegative money or null')
        if not enum(resource.get('kind'), {'cash', 'contractual-receipt', 'realized-proceeds', 'refinancing', 'projected-surplus'}):
            errors.append('unsupported maturity resource kind')
        if not enum(resource.get('availability'), {'documented', 'conditional', 'unknown'}):
            errors.append('maturity resource availability must be documented, conditional or unknown')
        if resource.get('unencumbered') is not None and type(resource['unencumbered']) is not bool:
            errors.append('maturity resource unencumbered must be boolean or null')
        links = resource.get('overlap_links')
        if links is not None and not texts(links, allow_empty=True):
            errors.append('maturity resource overlap_links must be a unique string list or null')
        for field in ('available_date', 'available_through'):
            if resource.get(field) is not None and iso_date(resource[field]) is None:
                errors.append('maturity resource ' + field + ' must be ISO date or null')
        if iso_date(resource.get('available_date')) and iso_date(resource.get('available_through')) and resource['available_date'] > resource['available_through']:
            errors.append('maturity resource availability interval is reversed')


def maturity_assessment(loan, doc, findings):
    """Never roll the monthly budget or current assets forward to a future date."""
    lid = loan['loan_id']
    cited_terms = not source_errors(loan.get('source_ids'), doc)
    opening = (dec(loan['draw_amount']) + dec(loan['existing_balance'])
               if all(loan.get(k) is not None for k in ('draw_amount', 'existing_balance')) else None)
    io_principal = opening if loan['repayment'] == 'interest-only' and cited_terms else None
    legacy = loan.get('maturity_funding')
    legacy_gap = max(io_principal - dec(legacy), 0) if io_principal is not None and legacy is not None else None
    result = {
        'term_months': loan['term_months'], 'projection_horizon_months': doc['horizon_months'],
        'term_beyond_projection': loan['term_months'] > doc['horizon_months'],
        'due_date': None, 'date_basis': 'not-supplied; period indices are not calendar dates',
        'contractual_interest_only_principal': None if io_principal is None else money(io_principal),
        'principal_due': None if io_principal is None else money(io_principal),
        'other_amount_due': None, 'total_amount_due': None,
        'legacy_maturity_funding': legacy,
        'legacy_principal_gap': None if legacy_gap is None else money(legacy_gap),
        'resource_basis': 'legacy-scalar-only; no dated availability or completeness established',
        'resource_coverage': 'unknown', 'resources': [], 'identified_eligible_resources': None,
        'gap_to_identified_resources': None, 'principal_resource_gap': None, 'total_payment_gap': None,
        'source_ids': loan.get('source_ids'),
        'limits': ['Principal assessment does not include final interest, fees or other liabilities unless explicitly supplied.',
                   'No current cash, monthly surplus, collateral value, sale alternative or refinancing is rolled forward.',
                   'A scheduled maturity assessment does not remove on-demand repayment risk or establish approval.']}
    review = loan.get('maturity_review')
    if review is None:
        if loan['repayment'] == 'interest-only':
            if io_principal is None:
                add(findings, 'maturity-principal-unknown', 'Cited existing and new principal are required even when rate or service is unknown', lid)
            if legacy is None:
                add(findings, 'maturity-resources-unknown', 'Separate principal repayment funding is unknown; no zero or refinancing assumption', lid)
            if legacy_gap is not None and legacy_gap > 0:
                add(findings, 'maturity-funding-gap', 'Principal at the stated term exceeds the legacy supplied funding scalar; this is not dated resource verification', lid,
                    source_ids=loan.get('source_ids'))
        return result

    path = lid + '/maturity_review'
    review_cited = cited(review, doc, findings, path)
    due = review.get('due_date')
    ready = cited_terms and review_cited and due is not None and review.get('currency') == 'USD'
    if due is None or review.get('currency') is None:
        add(findings, 'maturity-date-unit-unknown', 'Exact supplied repayment date and currency are required for a dated assessment', path)
    principal = dec(review['principal_due']) if review.get('principal_due') is not None and review_cited else io_principal
    if loan['repayment'] == 'interest-only' and principal is not None and opening is not None and principal != opening:
        add(findings, 'maturity-principal-conflict', 'Supplied maturity principal conflicts with interest-only existing plus new principal; resolve terms, do not choose one', path)
        principal = None
    if loan['repayment'] == 'amortizing' and principal is not None and opening is not None and principal > opening:
        add(findings, 'maturity-principal-conflict', 'Supplied amortizing maturity principal exceeds opening principal; capitalized charges are outside this model', path)
        principal = None
    if not cited_terms:
        principal = None
    if principal is None:
        add(findings, 'maturity-principal-unknown', 'Principal due is unresolved; no amortization or cash-flow extrapolation beyond the projection', path)
    other = dec(review['other_amount_due']) if review.get('other_amount_due') is not None and review_cited else None
    if other is None:
        add(findings, 'maturity-other-due-unknown', 'Final interest, fees and other maturity charges are not established; total-payment gap is unknown', path)
    known = dec(0)
    assessed = True
    # Match known economic identities in addition to the explicit source overlap review.
    existing = {'household-current-cash': doc['liquid_resources'], 'cash': doc['liquid_resources']}
    if nonempty(doc['liquid_resources'].get('resource_id')):
        existing[doc['liquid_resources']['resource_id']] = doc['liquid_resources']
    existing.update({o['option_id']: o for o in doc['liquidation_options']})
    existing.update({a['asset_id']: a for a in loan['collateral']})
    existing[lid] = loan
    overlap_evidence = []
    resource_rows = []
    for resource in review['resources']:
        rpath = path + '/' + resource['resource_id']
        supported = cited(resource, doc, findings, rpath)
        missing = [k for k in ('amount', 'reserved_elsewhere', 'available_date', 'available_through', 'unencumbered', 'overlap_links', 'currency') if resource.get(k) is None]
        reasons = []
        unknown = not supported or bool(missing) or resource['availability'] == 'unknown' or due is None
        matched = existing.get(resource['economic_resource_id'])
        overlap_sources = []
        if matched is not None:
            overlap_evidence.append(matched)
            overlap_sources = matched.get('source_ids')
            if not cited(matched, doc, findings, rpath + '/existing-resource'):
                unknown = True
                reasons.append('unresolved-existing-resource-lineage')
        if not supported:
            reasons.append('missing-source-lineage')
        if missing:
            reasons.append('unknown:' + ','.join(missing))
        if resource['availability'] == 'unknown':
            reasons.append('unknown-availability')
        if due is None:
            reasons.append('unknown-maturity-date')
        if resource['kind'] in {'refinancing', 'projected-surplus'}:
            reasons.append('unmodeled-future-funding')
        if resource['availability'] == 'conditional':
            reasons.append('conditional-availability')
        if resource.get('unencumbered') is False:
            reasons.append('encumbered')
        if resource.get('overlap_links') or resource['economic_resource_id'] in existing:
            reasons.append('overlaps-current-resource-or-alternative')
        if due and resource.get('available_date') and resource['available_date'] > due:
            reasons.append('arrives-after-maturity')
        if due and resource.get('available_through') and resource['available_through'] < due:
            reasons.append('unavailable-at-maturity')
        net = None
        if resource.get('amount') is not None and resource.get('reserved_elsewhere') is not None:
            net = dec(resource['amount']) - dec(resource['reserved_elsewhere'])
            if net < 0:
                unknown = True
                reasons.append('reserved-amount-exceeds-resource')
        if not ready:
            unknown = True
            reasons.append('unresolved-review-date-unit-or-lineage')
        qualification = 'unknown' if unknown else 'excluded' if reasons else 'eligible'
        contribution = net if qualification == 'eligible' else None if qualification == 'unknown' else dec(0)
        if qualification == 'eligible':
            known += contribution
        elif qualification == 'unknown':
            assessed = False
            add(findings, 'maturity-resource-unknown', 'Resource cannot qualify: ' + '; '.join(reasons), rpath, source_ids=resource.get('source_ids'))
        else:
            add(findings, 'maturity-resource-excluded', 'Resource excluded from repayment funding: ' + '; '.join(reasons), rpath, source_ids=resource.get('source_ids'))
        resource_rows.append({'resource_id': resource['resource_id'], 'economic_resource_id': resource['economic_resource_id'],
                              'evidence': resource, 'qualification': qualification, 'reasons': reasons,
                              'overlap_source_ids': overlap_sources,
                              'net_if_available': None if net is None else money(net),
                              'counted_amount': None if contribution is None else money(contribution)})
    complete = ready and assessed and review['resource_coverage'] == 'complete'
    if review['resource_coverage'] != 'complete':
        add(findings, 'maturity-coverage-unknown', 'Resource inventory is partial or unknown; gap to all repayment resources is withheld', path)
    diagnostic = max(principal - known, 0) if principal is not None and ready else None
    gap = diagnostic if complete else None
    total = principal + other if principal is not None and other is not None and ready else None
    total_gap = max(total - known, 0) if total is not None and complete else None
    if gap is not None and gap > 0:
        add(findings, 'maturity-funding-gap', 'Dated eligible resources do not cover principal at maturity; no refinance or asset reuse assumed', path,
            source_ids=review.get('source_ids'))
    if total_gap is not None and total_gap > 0 and gap == 0:
        add(findings, 'maturity-total-payment-gap', 'Principal is covered but supplied additional maturity charges are not', path, source_ids=review.get('source_ids'))
    result.update(due_date=due, date_basis='supplied-exact-date' if due else 'not-supplied',
                  principal_due=None if principal is None else money(principal),
                  other_amount_due=None if other is None else money(other), total_amount_due=None if total is None else money(total),
                  resource_basis='dated-inventory-replaces-legacy-scalar; never added to it', resource_coverage=review['resource_coverage'],
                  resources=resource_rows, identified_eligible_resources=money(known) if ready else None,
                  gap_to_identified_resources=None if diagnostic is None else money(diagnostic),
                  principal_resource_gap=None if gap is None else money(gap), total_payment_gap=None if total_gap is None else money(total_gap),
                  source_ids=sorted({sid for row in [loan, review] + review['resources'] + overlap_evidence
                                     for sid in (row.get('source_ids') if isinstance(row.get('source_ids'), list) else [])
                                     if isinstance(sid, str)}))
    return result
