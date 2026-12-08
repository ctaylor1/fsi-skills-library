"""Offline event/asset/attribution review; no chain execution or legal disposition (MIT)."""
from __future__ import annotations
from collections import defaultdict
import re
from foundation_contract import validate_common, require_valid, result, day
from specialist_contract import validate_profile, review_profile, jurisdiction_issues
from native_integrity import canonical_hash
from evidence import T, B, L, D, E, I, claims, collection, resolve, observation_issues

SKILL = 'digital-asset-financial-crime-reviewer'
OBJECT = 'digital_asset_financial_crime_review'
SCOPE = {'case_id': T, 'affected_jurisdictions': L, 'snapshot_id': T, 'snapshot_on': D,
         'source_dataset_id': T, 'expected_event_ids': L, 'extract_complete': B,
         'required_stablecoin_obligation_ids': L, 'stablecoin_actor_ids': L}
TRANSFER = {'event_id': T, 'economic_event_id': T, 'network': T, 'chain_id': T,
    'token_contract': T, 'transaction_hash': T, 'event_index': T,
    'token_decimals': lambda v: I(v) and v <= 36,
    'atomic_units': lambda v: isinstance(v, str) and len(v) <= 1024 and re.fullmatch(r'0|[1-9][0-9]*', v) is not None,
    'from_wallet': T, 'to_wallet': T, 'finality_status': E('final', 'pending', 'reorged'),
    'block_reference': T, 'observed_on': D, 'exposure_tags': L,
    'economic_role': E('transfer', 'bridge-source', 'bridge-destination', 'mint', 'burn', 'fee'),
    'asset_kind': E('token', 'stablecoin'), 'source_dataset_id': T, 'snapshot_id': T}
ATTRIBUTION = {'network': T, 'chain_id': T, 'wallet': T, 'actor_id': T,
    'actor_kind': E('person', 'entity', 'vasp', 'unhosted-controller'),
    'method_ref': T, 'method_version': T, 'confidence': E('tentative', 'corroborated'),
    'observed_on': D, 'limitations': T, 'jurisdictions': L}
OBLIGATION = {'actor_id': T, 'actor_role': E('issuer', 'redeemer', 'intermediary', 'reserve-custodian'),
    'network': T, 'chain_id': T, 'token_contract': T, 'method_ref': T, 'method_version': T,
    'obligation_kind': E('redemption-control', 'reserve-evidence', 'transfer-information'),
    'applies': B, 'observed_control': E('met', 'failed', 'unknown'), 'observed_on': D,
    'artifact_ref': T, 'jurisdictions': L}
COLLECTIONS = {'transfers': ('record_id', TRANSFER), 'attributions': ('attribution_id', ATTRIBUTION),
               'stablecoin_obligations': ('obligation_id', OBLIGATION)}


def validate(doc):
    errors = validate_common(doc, {OBJECT})
    if not isinstance(doc, dict) or not isinstance(doc.get('data'), dict): return errors, []
    if set(doc) != {'request_id', 'object_id', 'object_type', 'as_of', 'knowledge_cutoff', 'workflow', 'sources', 'data'}:
        errors.append('exact documented native top-level fields required')
    errors += validate_profile(doc)
    if doc.get('workflow', {}).get('context', {}).get('activity') != 'digital-asset-review':
        errors.append('native activity must be digital-asset-review')
    data = doc['data']
    if set(data) != {'profile', 'scope'} | set(COLLECTIONS): errors.append('exact profile/scope/domain collections required')
    errors += claims(data.get('scope'), SCOPE, 'scope')
    for name, (identity, schema) in COLLECTIONS.items(): errors += collection(data.get(name), identity, schema, name)
    if isinstance(data.get('scope'), dict) and isinstance(data['scope'].get('case_id'), dict):
        if data['scope']['case_id'].get('value') != doc['object_id']: errors.append('scope.case_id must match native object_id')
    return errors, []


def units_string(atomic, decimals):
    digits = str(atomic)
    if not decimals: return digits
    digits = digits.zfill(decimals + 1)
    return digits[:-decimals] + '.' + digits[-decimals:]


def compute(doc):
    require_valid(doc, validate)
    profile = review_profile(doc)
    scope, issues = resolve(doc, doc['data']['scope'], SCOPE, 'scope')
    issues += profile['gaps'] + jurisdiction_issues(profile, scope['affected_jurisdictions'])
    snapshot_day = day(scope['snapshot_on'])
    if not snapshot_day or snapshot_day > day(doc['knowledge_cutoff']): issues.append('snapshot date unknown or beyond cutoff')
    if scope['extract_complete'] is not True: issues.append('chain extract completeness is not established')
    event_rows, event_keys, groups, uncertain_groups = [], defaultdict(list), defaultdict(list), set()
    affected_events = set()
    for raw in doc['data']['transfers']:
        row, gaps = resolve(doc, raw, TRANSFER, 'transfers/' + raw['record_id'])
        gaps += observation_issues(doc, raw, row['observed_on'], 'observed_on', raw['record_id'])
        if snapshot_day and day(row['observed_on']) and day(row['observed_on']) > snapshot_day:
            gaps.append('event observation is later than the declared snapshot')
        for field in ('snapshot_id', 'source_dataset_id'):
            if row[field] != scope[field]: gaps.append('event ' + field + ' differs from native extract scope')
        if row['finality_status'] != 'final': gaps.append('event finality is unresolved or reorged')
        native = tuple(row[k] for k in ('network', 'chain_id', 'token_contract', 'transaction_hash', 'event_index'))
        asset = tuple(row[k] for k in ('network', 'chain_id', 'token_contract', 'token_decimals'))
        identity_known = all(v is not None for v in native) and row['event_id'] is not None and row['economic_event_id'] is not None
        if identity_known: event_keys[native].append((raw['record_id'], row, gaps))
        else: gaps.append('complete source-bound native and economic event identity required')
        if gaps: uncertain_groups.add(asset)
        event_rows.append({'record_id': raw['record_id'], **row,
            'eligible_for_observed_asset_sum': not gaps, 'issues': list(dict.fromkeys(gaps)),
            'interpretation': 'supplied observation; exposure tags are not guilt, ownership or a restrictions decision'})
        issues += [raw['record_id'] + ': ' + gap for gap in gaps]
        if row['event_id'] is not None: affected_events.add(row['event_id'])
    expected = scope['expected_event_ids']
    population_complete = (scope['extract_complete'] is True and expected is not None and bool(expected)
        and set(expected) == affected_events and scope['case_id'] == doc['object_id']
        and scope['snapshot_id'] is not None and scope['source_dataset_id'] is not None
        and snapshot_day is not None and snapshot_day <= day(doc['knowledge_cutoff']))
    if not population_complete: issues.append('expected/observed native event population is empty, unknown or unreconciled')
    unique_events, conflicts = [], []
    economic_keys = defaultdict(set)
    economic_roles = defaultdict(set)
    for native, records in event_keys.items():
        for _, row, _ in records:
            economic_keys[row['economic_event_id']].add(native)
            economic_roles[row['economic_event_id']].add(row['economic_role'])
    for native, records in event_keys.items():
        signatures = {canonical_hash({k: row[k] for k in TRANSFER if k not in {'observed_on'}}) for _, row, _ in records}
        duplicate_ids = [r[0] for r in records]
        if len(signatures) != 1:
            conflicts.append({'native_event': list(native), 'record_ids': duplicate_ids, 'reason': 'conflicting documents for one native event'})
            for _, row, _ in records: uncertain_groups.add(tuple(row[k] for k in ('network', 'chain_id', 'token_contract', 'token_decimals')))
            issues.append('conflicting documents for native event ' + str(native))
            continue
        _, row, gaps = records[0]
        if len(economic_keys[row['economic_event_id']]) > 1 and economic_roles[row['economic_event_id']] != {'bridge-source', 'bridge-destination'}:
            uncertain_groups.add(tuple(row[k] for k in ('network', 'chain_id', 'token_contract', 'token_decimals')))
            issues.append('one economic event identity ambiguously spans multiple non-bridge native events: ' + row['economic_event_id'])
            continue
        # Different event keys may not silently reuse one event ID.
        aliases = [key for key, rs in event_keys.items() if any(r['event_id'] == row['event_id'] for _, r, _ in rs)]
        if len(aliases) != 1:
            uncertain_groups.add(tuple(row[k] for k in ('network', 'chain_id', 'token_contract', 'token_decimals')))
            issues.append('one event_id refers to multiple native chain events: ' + row['event_id'])
            continue
        if any(g for _, _, g in records): continue
        unique_events.append({'native_event': list(native), 'event_id': row['event_id'], 'economic_event_id': row['economic_event_id'],
            'record_ids': duplicate_ids, 'atomic_units': row['atomic_units'], 'economic_role': row['economic_role']})
        groups[tuple(row[k] for k in ('network', 'chain_id', 'token_contract', 'token_decimals'))].append(row)
    # Conflicting decimals for one token identity withhold every affected representation.
    decimals_by_asset = defaultdict(set)
    for record in event_rows:
        decimals_by_asset[tuple(record[k] for k in ('network', 'chain_id', 'token_contract'))].add(record['token_decimals'])
    totals = []
    assets = set(groups) | uncertain_groups
    for asset in sorted(assets, key=str):
        rows = groups.get(asset, [])
        eligible = population_complete and asset not in uncertain_groups and len(decimals_by_asset[asset[:3]]) == 1 and all(x is not None for x in asset)
        if len(decimals_by_asset[asset[:3]]) != 1: issues.append('conflicting token decimals for one network/chain/contract')
        total = sum(int(row['atomic_units']) for row in rows) if eligible else None
        totals.append({'network': asset[0], 'chain_id': asset[1], 'token_contract': asset[2], 'token_decimals': asset[3],
            'counted_native_events': len(rows) if eligible else None, 'atomic_units': str(total) if total is not None else None,
            'token_units': units_string(total, asset[3]) if total is not None else None,
            'basis': 'observed gross native-event volume only; not net flow, trace, wealth, reserve value or fiat amount'})
    attributions, attribution_groups = [], defaultdict(list)
    for raw in doc['data']['attributions']:
        row, gaps = resolve(doc, raw, ATTRIBUTION, 'attributions/' + raw['attribution_id'])
        gaps += observation_issues(doc, raw, row['observed_on'], 'observed_on', raw['attribution_id'])
        gaps += jurisdiction_issues(profile, row['jurisdictions'])
        if snapshot_day and day(row['observed_on']) and day(row['observed_on']) > snapshot_day: gaps.append('attribution postdates snapshot')
        if row['confidence'] != 'corroborated': gaps.append('tentative attribution is not a corroborated actor link')
        key = tuple(row[k] for k in ('network', 'chain_id', 'wallet'))
        attribution_groups[key].append((row, gaps))
        attributions.append({'attribution_id': raw['attribution_id'], **row, 'supported_supplied_attribution': not gaps,
            'ownership_verified': False, 'issues': gaps})
        issues += [raw['attribution_id'] + ': ' + gap for gap in gaps]
    for key, values in attribution_groups.items():
        if len({row['actor_id'] for row, _ in values}) > 1:
            issues.append('conflicting actor attributions for network/chain/wallet ' + str(key))
            for row in attributions:
                if tuple(row[k] for k in ('network', 'chain_id', 'wallet')) == key:
                    row['supported_supplied_attribution'] = False; row['issues'].append('conflicting actor attributions')
    for row in event_rows:
        for field in ('from_wallet', 'to_wallet'):
            key = tuple(row[k] for k in ('network', 'chain_id')) + (row[field],)
            values = attribution_groups.get(key, [])
            if not values or any(g for _, g in values) or len({v['actor_id'] for v, _ in values}) != 1:
                issues.append(row['record_id'] + ': unresolved actor attribution for ' + field)
    obligation_rows, tested_obligations = [], set()
    stablecoin_assets = {tuple(row[k] for k in ('network', 'chain_id', 'token_contract')) for row in event_rows if row['asset_kind'] == 'stablecoin'}
    required = scope['required_stablecoin_obligation_ids']
    if stablecoin_assets and (not required or not scope['stablecoin_actor_ids']): issues.append('stablecoin role/required-obligation scope is unknown or empty')
    for raw in doc['data']['stablecoin_obligations']:
        row, gaps = resolve(doc, raw, OBLIGATION, 'stablecoin_obligations/' + raw['obligation_id'])
        gaps += observation_issues(doc, raw, row['observed_on'], 'observed_on', raw['obligation_id'])
        gaps += jurisdiction_issues(profile, row['jurisdictions'])
        if tuple(row[k] for k in ('network', 'chain_id', 'token_contract')) not in stablecoin_assets: gaps.append('obligation concerns another network/chain/token')
        if row['actor_id'] not in (scope['stablecoin_actor_ids'] or []): gaps.append('obligation actor outside supplied stablecoin scope')
        if row['method_ref'] != profile['values']['method_ref'] or row['method_version'] != profile['values']['method_version']:
            gaps.append('obligation method does not bind the supplied institutional profile')
        if row['observed_control'] == 'unknown': gaps.append('stablecoin control outcome unknown')
        if raw['obligation_id'] not in (required or []): gaps.append('obligation is outside the declared required-obligation population')
        state = 'not-evaluable' if gaps else 'not-applicable-supplied' if row['applies'] is False else 'observed-failure' if row['observed_control'] == 'failed' else 'observed-met-supplied'
        if not gaps: tested_obligations.add(raw['obligation_id'])
        obligation_rows.append({'obligation_id': raw['obligation_id'], **row, 'evaluation': state, 'issues': gaps})
        issues += [raw['obligation_id'] + ': ' + gap for gap in gaps]
    if required is None or set(required) != tested_obligations:
        issues.append('required stablecoin obligation population is not fully evidenced')
    return result(doc, SKILL, 'chain-event-and-actor-scope-review/1.0',
        {'profile_review': profile, 'population_reconciled': population_complete,
         'event_reviews': event_rows, 'unique_event_evidence': unique_events, 'event_conflicts': conflicts,
         'observed_asset_totals': totals, 'attribution_reviews': attributions, 'stablecoin_obligation_reviews': obligation_rows,
         'actor_flow_trace_performed': False, 'fiat_or_cross_asset_total': None,
         'legal_or_restriction_determination': 'not-performed'}, issues,
        limitations=['Separate token/network/chain contracts and bridge legs are never collapsed into a fiat or economic grand total.',
            'Blockchain tags and supplied attributions do not authenticate wallet ownership, wrongdoing or a legal actor.',
            'Stablecoin source assertions are not reserve/redemption assurance. No explorer, wallet or chain is accessed.'],
        handoffs=['financial-crime-case-investigator', 'sanctions-exposure-reviewer', 'financial-crime-reporting-reviewer'])
