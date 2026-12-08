"""Supplied specialist-profile consistency, not legal or institutional acceptance (MIT)."""
from __future__ import annotations
from foundation_contract import claim_value, day, text, strings, known, source_index

VERSION = 'compliance-specialist-profile/1.0'
PROFILE_FIELDS = {
    'profile_id': 'text', 'version': 'text', 'sector': 'text', 'activity': 'text',
    'jurisdictions': 'strings', 'legal_entity_id': 'text', 'effective_from': 'date',
    'effective_to': 'date', 'reviewed_on': 'date', 'review_owner': 'text',
    'authority_scope': 'text', 'method_ref': 'text', 'method_version': 'text',
    'adopted': 'bool', 'applicability_reviewed': 'bool', 'conflicts_resolved': 'bool',
}


def validate_profile(doc):
    """Malformed scope rejects; explicit unknown evidence remains valid partial input."""
    errors = []
    if not day(doc.get('as_of')) or not day(doc.get('knowledge_cutoff')):
        errors.append('specialist profile requires valid assessment and cutoff dates')
    context = doc.get('workflow', {}).get('context', {})
    for key in ('sector', 'activity'):
        if not text(context.get(key)) or not known(context.get(key)):
            errors.append('explicit workflow.context.' + key + ' required')
    profile = doc.get('data', {}).get('profile')
    if not isinstance(profile, dict) or set(profile) != set(PROFILE_FIELDS):
        return errors + ['data.profile must declare exactly the documented specialist-profile fields']
    for key, kind in PROFILE_FIELDS.items():
        claim = profile[key]
        if not isinstance(claim, dict) or set(claim) != {'value', 'source_refs', 'fact_ids'}:
            errors.append('profile.' + key + ' requires an exact value/source_refs/fact_ids claim')
            continue
        if not strings(claim['source_refs']) or not strings(claim['fact_ids']):
            errors.append('profile.' + key + ' source_refs/fact_ids must be string lists')
        value = claim['value']
        if value is None:
            continue
        valid = ((kind == 'text' and text(value)) or
                 (kind == 'date' and day(value) is not None) or
                 (kind == 'bool' and isinstance(value, bool)) or
                 (kind == 'strings' and strings(value) and len(set(value)) == len(value)))
        if not valid:
            errors.append('profile.' + key + ' has an invalid ' + kind + ' value')
    return errors


def review_profile(doc):
    errors = validate_profile(doc)
    if errors:
        raise ValueError('; '.join(errors))
    values, gaps = {}, []
    for key, claim in doc['data']['profile'].items():
        values[key], issues = claim_value(doc, claim, 'profile.' + key)
        gaps.extend(issues)
    context = doc['workflow']['context']
    for key in ('sector', 'activity', 'legal_entity_id'):
        if values[key] != context[key]:
            gaps.append('profile.' + key + ' does not establish the declared context')
    if not values['jurisdictions'] or context['jurisdiction'] not in values['jurisdictions']:
        gaps.append('profile jurisdiction coverage does not establish the declared home scope')
    for key in ('adopted', 'applicability_reviewed', 'conflicts_resolved'):
        if values[key] is not True:
            gaps.append('profile.' + key + ' is not established')
    start, end, reviewed = (day(values[k]) for k in ('effective_from', 'effective_to', 'reviewed_on'))
    if not start or not end or not start <= day(doc['as_of']) <= end:
        gaps.append('profile effective period does not cover the assessment')
    if not reviewed or reviewed > day(doc['knowledge_cutoff']):
        gaps.append('profile review is unknown or beyond the knowledge cutoff')
    registry = source_index(doc)
    for ref in doc['data']['profile']['reviewed_on']['source_refs']:
        received = day(registry.get(ref, {}).get('received_at'))
        if reviewed and received and reviewed > received:
            gaps.append('actual profile review postdates its cited source receipt: ' + ref)
    return {'contract_version': VERSION, 'eligible': not gaps,
            'status': 'supplied-profile-consistent' if not gaps else 'profile-review-incomplete',
            'values': values, 'gaps': list(dict.fromkeys(gaps)),
            'assurance': 'supplied-not-authenticated; no current-law, professional or institutional acceptance'}


def jurisdiction_issues(profile_review, required_jurisdictions):
    """Each job supplies actual affected jurisdictions; home scope alone is insufficient."""
    covered = profile_review['values']['jurisdictions'] or []
    if not strings(required_jurisdictions, True):
        return ['affected jurisdictions are unknown']
    return ['profile does not establish affected jurisdiction: ' + value
            for value in dict.fromkeys(required_jurisdictions) if value not in covered]
