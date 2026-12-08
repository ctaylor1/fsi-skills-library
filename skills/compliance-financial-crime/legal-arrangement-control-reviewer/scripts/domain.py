"""Offline arrangement role/power evidence; no UBO determination or invented equity (MIT)."""
from __future__ import annotations
from collections import defaultdict
from foundation_contract import validate_common, require_valid, result, day
from specialist_contract import validate_profile, review_profile, jurisdiction_issues
from native_integrity import canonical_hash
from evidence import T, B, L, D, E, claims, collection, resolve

SKILL = 'legal-arrangement-control-reviewer'
OBJECT = 'legal_arrangement_control_review'
SCOPE = {'arrangement_id': T, 'arrangement_type': E('express-trust', 'similar-arrangement', 'foundation', 'partnership'),
    'legal_characterization': E('arrangement-under-supplied-method', 'legal-person-under-supplied-method', 'not-established'),
    'characterization_method_ref': T, 'characterization_method_version': T,
    'governing_jurisdictions': L, 'administered_jurisdictions': L, 'required_role_types': L,
    'roles_population_complete': B, 'powers_population_complete': B, 'conflict_search_complete': B, 'document_precedence_reviewed': B,
    'authoritative_document_refs': L, 'qualifying_power_types': L, 'period_from': D, 'period_to': D}
ROLE = {'role_id': T, 'holder_id': T, 'holder_kind': E('person', 'entity', 'beneficiary-class'),
    'role_type': E('settlor', 'trustee', 'protector', 'beneficiary', 'beneficiary-class', 'foundation-council', 'partner', 'general-partner', 'other-controller'),
    'arrangement_id': T, 'document_ref': T, 'document_version': T, 'valid_from': D, 'valid_to': D,
    'member_person_ids': L, 'identity_reviewed': B, 'scope_reviewed': B, 'jurisdictions': L}
POWER = {'power_id': T, 'role_id': T, 'arrangement_id': T,
    'power_type': E('appoint-remove', 'distribution-veto', 'investment-direction', 'amend-revoke', 'reserved', 'other-control'),
    'direct': B, 'exercisable': B, 'subject_role_ids': L, 'through_role_ids': L,
    'document_ref': T, 'document_version': T, 'valid_from': D, 'valid_to': D,
    'human_control_assessment': E('control-candidate', 'not-control', 'not-established'), 'reviewer_id': T}
INSTRUMENT = {'document_ref': T, 'version': T, 'arrangement_id': T, 'effective_from': D,
    'effective_to': D, 'revokes_document_refs': L, 'execution_reviewed': B, 'completeness_reviewed': B}
CONFLICT = {'record_ids': L, 'resolved': B, 'disposition': T, 'reviewed_by': T}
COLLECTIONS = {'roles': ('role_record_id', ROLE), 'powers': ('power_record_id', POWER),
    'instruments': ('instrument_record_id', INSTRUMENT), 'conflicts': ('conflict_id', CONFLICT)}


def validate(doc):
    errors = validate_common(doc, {OBJECT})
    if not isinstance(doc, dict) or not isinstance(doc.get('data'), dict): return errors, []
    if set(doc) != {'request_id', 'object_id', 'object_type', 'as_of', 'knowledge_cutoff', 'workflow', 'sources', 'data'}:
        errors.append('exact documented native top-level fields required')
    errors += validate_profile(doc)
    if doc.get('workflow', {}).get('context', {}).get('activity') != 'legal-arrangement-control':
        errors.append('native activity must be legal-arrangement-control')
    data = doc['data']
    if set(data) != {'profile', 'scope'} | set(COLLECTIONS): errors.append('exact profile/scope/domain collections required')
    errors += claims(data.get('scope'), SCOPE, 'scope')
    for name, (identity, schema) in COLLECTIONS.items(): errors += collection(data.get(name), identity, schema, name)
    if isinstance(data.get('scope'), dict) and isinstance(data['scope'].get('arrangement_id'), dict):
        if data['scope']['arrangement_id'].get('value') != doc['object_id']: errors.append('scope.arrangement_id must match native object_id')
    return errors, []


def covers(start, end, as_of):
    return bool(day(start) and day(end) and day(start) <= day(as_of) <= day(end))


def compute(doc):
    require_valid(doc, validate)
    profile = review_profile(doc)
    scope, issues = resolve(doc, doc['data']['scope'], SCOPE, 'scope')
    issues += profile['gaps']
    issues += jurisdiction_issues(profile, scope['governing_jurisdictions'])
    issues += jurisdiction_issues(profile, scope['administered_jurisdictions'])
    if scope['legal_characterization'] not in {'arrangement-under-supplied-method', 'legal-person-under-supplied-method'}:
        issues.append('legal characterization is not established by supplied specialist evidence')
    if scope['characterization_method_ref'] != profile['values']['method_ref'] or scope['characterization_method_version'] != profile['values']['method_version']:
        issues.append('legal characterization does not bind the supplied institutional method/version')
    for key in ('roles_population_complete', 'conflict_search_complete', 'document_precedence_reviewed'):
        if scope[key] is not True: issues.append('scope.' + key + ' is not established')
    if not covers(scope['period_from'], scope['period_to'], doc['as_of']): issues.append('arrangement review period does not cover assessment')
    if not scope['required_role_types']: issues.append('required role coverage is empty or unknown')
    if not scope['authoritative_document_refs']: issues.append('authoritative document population is empty or unknown')
    instruments, instrument_index, revoked = [], defaultdict(list), set()
    all_record_ids = {raw[id_key] for name, (id_key, _) in COLLECTIONS.items() for raw in doc['data'][name]}
    conflict_rows, blocked_records = [], set()
    for raw in doc['data']['conflicts']:
        row, gaps = resolve(doc, raw, CONFLICT, 'conflicts/' + raw['conflict_id'])
        if not row['record_ids'] or not set(row['record_ids']).issubset(all_record_ids): gaps.append('conflict does not bind actual native records')
        if row['resolved'] is not True: gaps.append('documented conflict is unresolved or resolution is unknown')
        if gaps: blocked_records.update(row['record_ids'] or [])
        conflict_rows.append({'conflict_id': raw['conflict_id'], **row, 'issues': gaps})
        issues += [raw['conflict_id'] + ': ' + gap for gap in gaps]
    for raw in doc['data']['instruments']:
        row, gaps = resolve(doc, raw, INSTRUMENT, 'instruments/' + raw['instrument_record_id'])
        if row['arrangement_id'] != doc['object_id']: gaps.append('instrument belongs to another arrangement')
        if not covers(row['effective_from'], row['effective_to'], doc['as_of']): gaps.append('instrument is not evidenced as effective at assessment')
        if row['execution_reviewed'] is not True or row['completeness_reviewed'] is not True:
            gaps.append('instrument execution/completeness review is not established')
        if raw['instrument_record_id'] in blocked_records: gaps.append('instrument is in an unresolved conflict')
        if not gaps: revoked.update(row['revokes_document_refs'] or [])
        instrument_index[(row['document_ref'], row['version'])].append((raw['instrument_record_id'], row, gaps))
        instruments.append({'instrument_record_id': raw['instrument_record_id'], **row, 'issues': gaps})
        issues += [raw['instrument_record_id'] + ': ' + gap for gap in gaps]
    # A literal document name/version is not sufficient when duplicate workpapers conflict.
    conflicted_instruments = set()
    for key, entries in instrument_index.items():
        if len({canonical_hash(row) for _, row, _ in entries}) > 1:
            conflicted_instruments.add(key); issues.append('conflicting instrument evidence for one document/version: ' + str(key))
    authoritative = scope['authoritative_document_refs'] or []
    for ref in authoritative:
        matches = [(key, rows) for key, rows in instrument_index.items() if key[0] == ref]
        active = [key for key, rows in matches if not any(g for _, _, g in rows) and key not in conflicted_instruments]
        if len(active) != 1: issues.append('authoritative document lacks exactly one evidenced current version: ' + ref)
        if ref in revoked: issues.append('declared authoritative document is explicitly revoked: ' + ref)
    document_scope_issues = [issue for issue in issues if not issue.startswith('scope.powers_population_complete:')]
    if scope['powers_population_complete'] is not True:
        issues.append('power population completeness is not established')
    def document_gaps(row):
        key = (row['document_ref'], row['document_version'])
        entries = instrument_index.get(key, [])
        gaps = []
        if not entries or any(g for _, _, g in entries) or key in conflicted_instruments:
            gaps.append('role/power does not bind a consistent effective instrument/version')
        if row['document_ref'] not in authoritative or row['document_ref'] in revoked:
            gaps.append('role/power document is not an unrevoked declared authoritative instrument')
        if row['arrangement_id'] != doc['object_id']: gaps.append('record belongs to another arrangement')
        if not covers(row['valid_from'], row['valid_to'], doc['as_of']): gaps.append('record validity does not cover the assessment')
        return gaps
    role_rows, roles = [], defaultdict(list)
    for raw in doc['data']['roles']:
        row, gaps = resolve(doc, raw, ROLE, 'roles/' + raw['role_record_id'])
        gaps += document_gaps(row) + jurisdiction_issues(profile, row['jurisdictions'])
        if row['identity_reviewed'] is not True or row['scope_reviewed'] is not True: gaps.append('role-holder identity/scope review not established')
        if raw['role_record_id'] in blocked_records: gaps.append('role record is in an unresolved conflict')
        if row['holder_kind'] == 'beneficiary-class' and row['role_type'] != 'beneficiary-class': gaps.append('beneficiary class must retain class role semantics')
        if row['role_type'] == 'beneficiary-class' and row['holder_kind'] != 'beneficiary-class': gaps.append('beneficiary class cannot silently become a person or entity')
        if row['holder_kind'] != 'beneficiary-class' and row['member_person_ids']:
            gaps.append('member enumeration applies only to a separately described beneficiary class')
        role_rows.append({'role_record_id': raw['role_record_id'], **row, 'supported_role_evidence': not gaps,
            'member_enumeration': 'supplied-class-members-only; no inferred people' if row['holder_kind'] == 'beneficiary-class' else 'not-a-class', 'issues': gaps})
        roles[row['role_id']].append((raw['role_record_id'], row, gaps))
        issues += [raw['role_record_id'] + ': ' + gap for gap in gaps]
    conflicted_roles = set()
    unique_roles = []
    for role_id, entries in roles.items():
        signatures = {canonical_hash({key: row[key] for key in ('holder_id', 'holder_kind', 'role_type', 'arrangement_id', 'member_person_ids')}) for _, row, _ in entries}
        if len(signatures) != 1:
            conflicted_roles.add(role_id); issues.append('conflicting holders/role semantics for one role ID: ' + str(role_id))
            for row in role_rows:
                if row['role_id'] == role_id: row['supported_role_evidence'] = False; row['issues'].append('conflicting holder/role semantics')
        if len(signatures) == 1 and not any(g for _, _, g in entries):
            row = entries[0][1]
            unique_roles.append({'role_id': role_id, 'holder_id': row['holder_id'], 'holder_kind': row['holder_kind'],
                'role_type': row['role_type'], 'evidence_record_ids': [entry[0] for entry in entries],
                'supplied_member_person_ids': row['member_person_ids'], 'ownership_percentage': None})
    observed_types = {row['role_type'] for row in unique_roles}
    missing_types = [kind for kind in scope['required_role_types'] or [] if kind not in observed_types]
    if missing_types: issues.append('required role types lack consistent evidence: ' + ', '.join(missing_types))
    if not doc['data']['roles']: issues.append('no role-holder evidence supplied')
    power_rows, powers_by_id, role_edges = [], defaultdict(list), defaultdict(set)
    for raw in doc['data']['powers']:
        row, gaps = resolve(doc, raw, POWER, 'powers/' + raw['power_record_id'])
        gaps += document_gaps(row)
        referenced = [row['role_id']] + (row['subject_role_ids'] or []) + (row['through_role_ids'] or [])
        for ref in referenced:
            if ref not in roles or ref in conflicted_roles or any(g for _, _, g in roles.get(ref, [])):
                gaps.append('power references an unsupported or conflicting role: ' + str(ref))
        if row['direct'] is True and row['through_role_ids']: gaps.append('direct power contradicts an indirect role path')
        if row['direct'] is False and not row['through_role_ids']: gaps.append('indirect power lacks a source-bound role path')
        if raw['power_record_id'] in blocked_records: gaps.append('power record is in an unresolved conflict')
        if row['human_control_assessment'] == 'not-established': gaps.append('human control assessment remains unestablished')
        if row['role_id'] is not None: role_edges[row['role_id']].update(row['through_role_ids'] or [])
        entry = {'power_record_id': raw['power_record_id'], **row, 'issues': gaps,
            'documented_exercisable_power': row['exercisable'], 'control_candidate_under_supplied_method': None}
        power_rows.append(entry); powers_by_id[row['power_id']].append(entry)
    def cyclic(start, current, seen):
        for nxt in role_edges[current]:
            if nxt == start: return True
            if nxt not in seen and cyclic(start, nxt, seen | {nxt}): return True
        return False
    cycle_roles = {role for role in list(role_edges) if cyclic(role, role, {role})}
    if cycle_roles: issues.append('indirect control evidence contains a role cycle: ' + ', '.join(sorted(cycle_roles)))
    candidate_records = []
    for power_id, entries in powers_by_id.items():
        semantic_keys = [key for key in POWER if key not in {'reviewer_id'}]
        conflict = len({canonical_hash({key: e[key] for key in semantic_keys}) for e in entries}) != 1
        if conflict: issues.append('conflicting power evidence for one power ID: ' + str(power_id))
        for entry in entries:
            if conflict: entry['issues'].append('conflicting power evidence')
            if entry['role_id'] in cycle_roles or any(role in cycle_roles for role in entry['through_role_ids'] or []): entry['issues'].append('cyclic indirect control path')
            if not profile['eligible']: entry['issues'].append('supplied method profile is not established')
            if document_scope_issues: entry['issues'].append('arrangement/profile/document scope remains incomplete')
            if scope['powers_population_complete'] is not True: entry['issues'].append('power population completeness is not established')
            if scope['document_precedence_reviewed'] is not True or scope['conflict_search_complete'] is not True:
                entry['issues'].append('document precedence/conflict search review is incomplete')
            if scope['qualifying_power_types'] is None: entry['issues'].append('qualifying power types unknown')
            if not entry['issues']:
                entry['control_candidate_under_supplied_method'] = bool(entry['exercisable'] and entry['power_type'] in scope['qualifying_power_types'] and entry['human_control_assessment'] == 'control-candidate')
            if entry['control_candidate_under_supplied_method'] is True: candidate_records.append(entry['power_record_id'])
            issues += [entry['power_record_id'] + ': ' + gap for gap in entry['issues']]
    role_map_complete = (not document_scope_issues and profile['eligible'] and scope['roles_population_complete'] is True and bool(scope['required_role_types'])
        and not missing_types and bool(unique_roles) and all(row['supported_role_evidence'] for row in role_rows)
        and scope['conflict_search_complete'] is True and scope['document_precedence_reviewed'] is True
        and not any(row['issues'] for row in instruments) and not any(row['issues'] for row in conflict_rows)
        and not any(ref in revoked for ref in authoritative) and not conflicted_instruments)
    return result(doc, SKILL, 'arrangement-role-power-and-instrument-review/1.0',
        {'profile_review': profile, 'legal_characterization_supplied': scope['legal_characterization'],
         'documented_role_map_complete': role_map_complete,
         'instrument_reviews': instruments, 'role_reviews': role_rows, 'unique_supported_roles': unique_roles,
         'missing_required_role_types': missing_types, 'power_reviews': power_rows, 'control_candidate_record_ids': candidate_records,
         'conflict_reviews': conflict_rows, 'cyclic_role_ids': sorted(cycle_roles),
         'ownership_percentage_calculation': 'not-performed', 'ultimate_beneficial_owner_determination': 'not-performed'}, issues,
        limitations=['Classes are retained as classes; an empty supplied member list does not enumerate unnamed beneficiaries.',
            'Role maps and source-bound discretionary/reserved powers are not a legal beneficial-ownership determination.',
            'No ownership threshold, legal regime, distribution entitlement or equity percentage is inferred.',
            'Foundations and partnerships require an explicitly scoped institutional method; no classification as an R25 trust is inferred.'],
        handoffs=['beneficial-ownership-analyzer', 'customer-due-diligence-reviewer', 'enhanced-due-diligence-assessor'])
