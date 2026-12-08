"""Fixed, offline corporate-event research transitions; no live record mutation."""
from __future__ import annotations
import copy
import json
import re
from datetime import date
from pathlib import Path
from analysis_contract import validate_base, evidence_gaps, references, require
from native_integrity import attach_source, canonical_hash
from research_runtime import temporal
from reviewed_handoffs import package, invoke, review as review_model

VERSION = '0.5.0'
SCHEMA = 'ir-event-transition/1.1'
SKILLS = {'event': 'corporate-event-impact-reviewer', 'credit': 'issuer-credit-researcher',
          'surveillance': 'issuer-credit-surveillance-reviewer', 'thesis': 'investment-thesis-developer'}
CONTEXT = ('subject', 'as_of', 'knowledge_cutoff', 'use_on', 'purpose', 'audience', 'information_barrier')
BASE = ('currency', 'unit', 'accounting_basis', 'consolidation_scope', 'period')
COMMON = ('ebitda', 'gross_debt', 'unrestricted_cash', 'interest_expense')
SCALES = {'ones': '', 'thousands': '_k', 'millions': '_m', 'billions': '_bn'}


def exact(row, keys, label):
    require(isinstance(row, dict) and set(row) == set(keys), label + ': exact fields required: ' + ', '.join(keys))


def text(value, label):
    require(isinstance(value, str) and bool(value.strip()) and len(value) <= 500, label + ': bounded nonempty text required')
    return value


def digest(value, label):
    require(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None, label + ': SHA-256 required')


def same(a, b, label):
    require(canonical_hash(a) == canonical_hash(b), label)


def not_later(a, b, label):
    ak, av = temporal(a); bk, bv = temporal(b)
    require(ak == bk and av <= bv, label + ': chronology/precision mismatch')


def native_version(path):
    matches = re.findall(r'^  aws-fsi-version: "([0-9]+\.[0-9]+\.[0-9]+)"$', (path / 'SKILL.md').read_text(), re.M)
    require(len(matches) == 1, 'native package version unavailable')
    return matches[0]


def pin(root, skill, record):
    p, manifest_hash = package(root, skill)
    require(record['package_version'] == native_version(p), 'installed package version differs: ' + skill)
    require(record['manifest_hash'] == manifest_hash, 'installed manifest pin differs: ' + skill)
    return p


def eligible(doc, label):
    validate_base(doc)
    require(not evidence_gaps(doc), label + ': ineligible evidence; no transition released')


def native(p, original, supplied):
    eligible(original, p.name)
    require(isinstance(supplied, dict), 'native output must be separately supplied')
    invoke(p, 'validate_input.py', original)
    invoke(p, 'validate_output.py', supplied, original)
    result = invoke(p, 'calculate_or_transform.py', original)
    same(result, supplied, 'supplied native output differs from actual calculation')
    require(result.get('results') is not None, 'native projection unavailable')
    return result


def issues_in(target, issues, label):
    require(set(issues) <= set(target.get('unresolved_issues', [])), label + ': inherited unresolved issues missing')


def retain_sources(prior, current):
    new = {s['source_id']: s for s in current['sources']}
    for source in prior['sources']:
        same(source, new.get(source['source_id']), 'previous source/version must remain immutable')
    references(current, prior['evidence_refs'], 'previous references')


def context(event, target, label):
    for key in CONTEXT:
        same(event.get(key), target.get(key), label + ': context mismatch ' + key)


def shape(payload):
    canonical_hash(payload)
    exact(payload, ('schema_version', 'workflow_version', 'transition_id', 'execution_state', 'event', 'credit',
                    'surveillance', 'thesis', 'associations', 'processed_events', 'observed_ledger_hash', 'model_updates',
                    'event_revision', 'prior_transition'), 'workflow')
    require(payload['schema_version'] == SCHEMA and payload['workflow_version'] == VERSION, 'unsupported event workflow version')
    require(payload['execution_state'] == 'ready', 'interrupted or unready workflow requires a fresh complete request')
    text(payload['transition_id'], 'transition_id')
    exact(payload['event'], ('package_version', 'manifest_hash', 'input', 'output'), 'event')
    require(type(payload['event_revision']) is int and payload['event_revision'] in (1, 2), 'event_revision must be integer 1 or 2')
    event = payload['event']['input']['event']
    require(event.get('status') in ('proposed', 'announced', 'completed'), 'unsupported event lifecycle status')
    for role in ('credit', 'surveillance', 'thesis'):
        row = payload[role]
        exact(row, ('package_version', 'manifest_hash', 'artifact_id', 'base_version', 'candidate_version',
                    'observed_current', 'prior_input', 'prior_output', 'candidate_input', 'candidate_output'), role)
        for key in ('artifact_id', 'base_version', 'candidate_version', 'package_version'):
            text(row[key], role + '.' + key)
        require(row['base_version'] != row['candidate_version'], 'candidate version must differ from prior version')
        digest(row['manifest_hash'], role + '.manifest_hash')
        exact(row['observed_current'], ('version', 'input_hash', 'output_hash'), role + '.observed_current')
        same(row['observed_current'], {'version': row['base_version'], 'input_hash': canonical_hash(row['prior_input']),
                                     'output_hash': canonical_hash(row['prior_output'])}, role + ': stale observed current version/hash')
    require(len({payload[r]['artifact_id'] for r in ('credit', 'surveillance', 'thesis')}) == 3, 'duplicate artifact identity')
    exact(payload['associations'], ('event_id', 'credit_risk_id', 'thesis_catalyst_id', 'thesis_variant_id',
                                   'thesis_falsifier_id', 'review', 'observed_stock_bindings'), 'associations')
    assoc = payload['associations']
    for key in ('event_id', 'credit_risk_id', 'thesis_catalyst_id', 'thesis_variant_id', 'thesis_falsifier_id'):
        text(assoc[key], key)
    same(assoc['event_id'], event.get('event_id'), 'association event ID differs from native event')
    exact(assoc['review'], ('reviewer_id', 'reviewed_at', 'evidence_refs'), 'association review')
    text(assoc['review']['reviewer_id'], 'reviewer_id')
    require(isinstance(assoc['observed_stock_bindings'], list), 'observed_stock_bindings must be an array')
    ledger = payload['processed_events']; require(isinstance(ledger, list) and len(ledger) <= 1000, 'bounded processed event ledger required')
    same(payload['observed_ledger_hash'], canonical_hash(ledger), 'stale observed ledger hash')
    seen_events, seen_transitions = {}, set()
    for index, row in enumerate(ledger):
        exact(row, ('event_id', 'transition_id', 'request_hash', 'previous_ledger_hash', 'state', 'event_status',
                    'event_revision', 'event_type', 'event_input_hash', 'event_output_hash', 'candidate_versions'), 'processed event')
        text(row['event_id'], 'ledger event_id'); text(row['transition_id'], 'ledger transition_id')
        digest(row['request_hash'], 'ledger request_hash')
        digest(row['event_input_hash'], 'ledger event_input_hash'); digest(row['event_output_hash'], 'ledger event_output_hash')
        text(row['event_type'], 'ledger event_type')
        require(type(row['event_revision']) is int and row['event_revision'] in (1, 2), 'invalid ledger revision')
        require(row['event_status'] in ('proposed', 'announced', 'completed'), 'invalid ledger event status')
        exact(row['candidate_versions'], ('credit', 'surveillance', 'thesis'), 'ledger candidate versions')
        for role, binding in row['candidate_versions'].items():
            exact(binding, ('artifact_id', 'version', 'input_hash', 'output_hash'), 'ledger candidate binding')
            text(binding['artifact_id'], 'ledger artifact_id'); text(binding['version'], 'ledger version')
            digest(binding['input_hash'], 'ledger input_hash'); digest(binding['output_hash'], 'ledger output_hash')
        require(row['state'] == 'candidate-produced', 'interrupted ledger cannot be resumed as completed')
        same(row['previous_ledger_hash'], canonical_hash(ledger[:index]), 'processed ledger chain mismatch')
        require(row['transition_id'] not in seen_transitions, 'duplicate/cyclic ledger transition identity')
        previous = seen_events.get(row['event_id'])
        if previous is None:
            require(row['event_revision'] == 1, 'ledger cannot skip initial event revision')
        else:
            require(previous['event_revision'] == 1 and previous['event_status'] in ('proposed', 'announced')
                    and row['event_revision'] == 2 and row['event_status'] == 'completed', 'duplicate/cyclic ledger event status')
            same(previous['event_type'], row['event_type'], 'ledger event type changed')
        seen_events[row['event_id']] = row; seen_transitions.add(row['transition_id'])
    require(payload['transition_id'] not in seen_transitions, 'transition already processed; reject without recomputation')
    previous = seen_events.get(assoc['event_id'])
    if previous is None:
        require(payload['event_revision'] == 1 and payload['prior_transition'] is None, 'initial event requires revision 1 and no prior transition')
    else:
        require(previous['event_revision'] == 1 and previous['event_status'] in ('proposed', 'announced')
                and payload['event_revision'] == 2 and event['status'] == 'completed', 'event status already processed or unsupported regression; reject without recomputation')
        exact(payload['prior_transition'], ('input', 'output'), 'prior transition')
        prior = payload['prior_transition']; prior_input, prior_output = prior['input'], prior['output']
        require(isinstance(prior_input, dict) and prior_input.get('prior_transition') is None
                and prior_input.get('event_revision') == 1, 'only a nonrecursive initial pending transition may advance')
        require(isinstance(prior_output, dict), 'prior transition output required')
        require(ledger and ledger[-1] == previous, 'latest ledger entry must be the pending event being advanced')
        same(prior_output.get('processed_events'), ledger, 'completion ledger must equal actual pending transition result')
        same(previous['request_hash'], canonical_hash(prior_input), 'pending request hash differs from ledger')
        same(prior_output.get('input_hash'), canonical_hash(prior_input), 'pending output original binding differs')
        same(previous['event_input_hash'], canonical_hash(prior_input['event']['input']), 'pending native event input binding differs')
        same(previous['event_output_hash'], canonical_hash(prior_input['event']['output']), 'pending native event output binding differs')
        same(previous['event_id'], prior_input['event']['input']['event']['event_id'], 'pending economic event identity differs')
        same(previous['event_status'], prior_input['event']['input']['event']['status'], 'pending event status differs from ledger')
        same(previous['transition_id'], prior_input['transition_id'], 'pending transition identity differs')
        for role in ('credit', 'surveillance', 'thesis'):
            old = payload[role]; produced = prior_output['candidate_versions'][role]
            require(old['candidate_version'] not in (prior_input[role]['base_version'], prior_input[role]['candidate_version']),
                    'candidate version cannot cycle to an earlier retained version: ' + role)
            binding = {'artifact_id': old['artifact_id'], 'version': old['base_version'],
                       'input_hash': canonical_hash(old['prior_input']), 'output_hash': canonical_hash(old['prior_output'])}
            same(binding, previous['candidate_versions'][role], 'completion prior version differs from pending candidate: ' + role)
            same(produced['candidate_input'], old['prior_input'], 'completion original differs from pending candidate: ' + role)
            same(produced['candidate_output'], old['prior_output'], 'completion prior output differs from pending candidate: ' + role)
            same(produced['candidate_version'], old['base_version'], 'completion base version differs from pending candidate: ' + role)
        for key in ('event_id', 'credit_risk_id', 'thesis_catalyst_id', 'thesis_variant_id', 'thesis_falsifier_id'):
            same(assoc[key], prior_input['associations'][key], 'lifecycle association changed: ' + key)
        old_event = prior_input['event']['input']
        for key in ('subject', 'financial_basis', 'valuation_subject', 'baseline'):
            same(old_event[key], payload['event']['input'][key], 'event lifecycle scope changed: ' + key)
        for key in ('event_id', 'type', 'terms', 'effective_date'):
            same(old_event['event'][key], event[key], 'event lifecycle terms changed: ' + key)
        if old_event['event']['status'] == 'announced':
            same(old_event['event']['announcement_date'], event['announcement_date'], 'announced event date cannot change at completion')
        not_later(old_event['event']['known_at'], event['known_at'], 'completion knowledge regressed')
    require(isinstance(payload['model_updates'], list) and len(payload['model_updates']) <= 1, 'at most one explicit native DCF stock update supported')
    return payload


def validate_versions(root, payload, event):
    outputs, packages = {}, {}
    issues = list(event['output']['unresolved_issues'])
    sources = {}
    for role in ('credit', 'surveillance', 'thesis'):
        row = payload[role]; p = pin(root, SKILLS[role], row); packages[role] = p
        old, new = row['prior_input'], row['candidate_input']
        context(event['input'], new, role)
        for key in ('subject', 'purpose', 'audience', 'information_barrier'):
            same(old.get(key), new.get(key), role + ': immutable ' + key + ' changed')
        for key in ('as_of', 'use_on', 'knowledge_cutoff'):
            not_later(old[key], new[key], role + '.' + key)
        previous = native(p, old, row['prior_output'])
        retain_sources(old, new)
        retain_sources(event['input'], new)
        issues_in(new, previous['unresolved_issues'] + issues, role)
        for source in new['sources']:
            if source['source_id'] in sources:
                same(source, sources[source['source_id']], 'cross-stage source/version collision')
            sources[source['source_id']] = source
        outputs[role] = native(p, new, row['candidate_output'])
        issues += outputs[role]['unresolved_issues']
    return outputs, packages


def financial_basis(event, financials):
    basis = event['financial_basis']
    require(basis['units'] in SCALES, 'unsupported event money scale')
    same(financials['currency'], basis['currency'], 'event/credit currency mismatch')
    same(financials['unit'], basis['currency'] + SCALES[basis['units']], 'event/credit units mismatch; no conversion')
    for key in ('accounting_basis', 'consolidation_scope'):
        same(financials[key], basis[key], 'event/credit ' + key + ' mismatch')


def stock_bindings(payload, event, completed):
    before = payload['credit']['prior_input']['financials']; after = payload['credit']['candidate_input']['financials']
    for f in (before, after): financial_basis(event['input'], f)
    bridge = event['output']['results']['financial_bridge']
    same(before['period']['end'], event['input']['baseline']['balance_date'], 'credit baseline period must equal event baseline date')
    require(before['period']['fiscal_calendar_id'] == after['period']['fiscal_calendar_id'], 'credit fiscal calendar changed')
    states = ('before', 'after') if completed else ('before',)
    records = payload['associations']['observed_stock_bindings']
    require(len(records) == len(states) * 2, 'exact cash and debt observed-stock binding inventory required')
    seen = set()
    for binding in records:
        exact(binding, ('state', 'field', 'period_end', 'source_id', 'source_version', 'locator'), 'stock binding')
        state, field = binding['state'], binding['field']
        require(state in states and field in ('cash', 'debt') and (state, field) not in seen, 'duplicate or unsupported stock binding')
        seen.add((state, field))
        doc = payload['credit']['prior_input' if state == 'before' else 'candidate_input']; f = doc['financials']
        same(binding['period_end'], f['period']['end'], 'observed stock period mismatch')
        source = next((s for s in doc['sources'] if s['source_id'] == binding['source_id']), None)
        require(source is not None and source['kind'] == 'financial_statement', 'observed stock requires a financial_statement source')
        same(source['version'], binding['source_version'], 'observed stock source version mismatch')
        ref = {'source_id': binding['source_id'], 'locator': binding['locator']}
        require(ref in f['evidence_refs'], 'observed stock locator not bound to native financials')
        same(source['locator'], binding['locator'], 'observed stock locator differs from registered source block')
        require(source['known_at'][:10] >= binding['period_end'], 'observed stock source predates its reported balance')
        actual = f['unrestricted_cash' if field == 'cash' else 'gross_debt']
        require(actual is not None and actual == bridge[state][field], 'observed stock does not reconcile to event bridge: ' + state + '.' + field)
    if completed:
        same(after['period']['end'], event['input']['event']['effective_date'], 'observed after-stock date must equal supplied completed-event date')
    else:
        same(after, before, 'conditional event cannot replace reported credit financials')


def trigger(event):
    e = event['input']['event']; r = event['output']['results']; b = r['financial_bridge']
    return ('Event ' + e['event_id'] + '; status=' + e['status'] + '; effect_basis=' + r['effect_basis'] +
            '; supplied cash/debt/net-debt changes=' + json.dumps({k: b['change'][k] for k in ('cash', 'debt', 'net_debt')}, sort_keys=True) +
            '; review trigger only; no event balances substituted for reported financials.')


def changed_only(old, new, allowed, label):
    same({k: v for k, v in old.items() if k not in allowed}, {k: v for k, v in new.items() if k not in allowed}, label + ': unsupported change outside explicit transition scope')


def mapped_transitions(payload, outputs):
    event = payload['event']; e = event['input']['event']; assoc = payload['associations']; completed = e['status'] == 'completed'
    previous_transition = payload['prior_transition']
    same(assoc['event_id'], e['event_id'], 'association event ID differs from native event')
    eligible(event['input'], 'event')
    review = assoc['review']; not_later(e['known_at'], review['reviewed_at'], 'review precedes event knowledge')
    not_later(review['reviewed_at'], event['input']['knowledge_cutoff'], 'review after cutoff')
    require(review['reviewed_at'][:10] <= event['input']['as_of'], 'review after as_of')
    require(bool(review['evidence_refs']), 'review evidence required')
    references(event['input'], review['evidence_refs'], 'review evidence')
    stock_bindings(payload, event, completed)
    inherited = set(event['output']['unresolved_issues'])
    context_keys = {'request_id', 'as_of', 'use_on', 'knowledge_cutoff', 'sources', 'evidence_refs', 'unresolved_issues'}
    old, new = payload['credit']['prior_input'], payload['credit']['candidate_input']
    fields = {'financials', 'instruments', 'ebitda_adjustments', 'ebitda_adjustment_events', 'debt_reconciliation'} if completed else set()
    changed_only(old, new, context_keys | fields | {'risk_observations'}, 'credit')
    risk = {'risk_id': assoc['credit_risk_id'], 'category': 'corporate-event', 'observation': trigger(event), 'evidence_refs': copy.deepcopy(event['input']['event']['evidence_refs'])}
    risks = copy.deepcopy(old.get('risk_observations', []))
    if previous_transition is None:
        require(all(r['risk_id'] != risk['risk_id'] for r in risks), 'event credit risk already present')
        risks.append(risk)
    else:
        matches = [i for i, r in enumerate(risks) if r['risk_id'] == risk['risk_id']]
        require(len(matches) == 1, 'pending event risk association unavailable')
        risks[matches[0]] = risk
    same(new['risk_observations'], risks, 'credit event risk association mismatch')
    old_s, new_s = payload['surveillance']['prior_input'], payload['surveillance']['candidate_input']
    for key in BASE + COMMON:
        same(new_s['current'].get(key), new['financials'].get(key), 'credit-to-surveillance current mismatch: ' + key)
    credit_metric = outputs['credit']['results']['credit_metrics']['reported_ebitda']['net_leverage_x']
    require(credit_metric is not None, 'reconciled issuer-credit leverage required; unavailable debt evidence cannot enter surveillance')
    same(credit_metric, outputs['surveillance']['results']['period_metrics']['current']['net_leverage_x'],
         'native credit and surveillance leverage disagree')
    fields = {'prior', 'current', 'prior_spread', 'current_spread', 'spread_evidence', 'instrument_evidence'} if completed else set()
    changed_only(old_s, new_s, context_keys | fields | {'events'}, 'surveillance')
    if completed:
        for key in BASE + COMMON:
            same(new_s['prior'].get(key), old['financials'].get(key), 'prior credit-to-surveillance mismatch: ' + key)
    record = {'kind': 'operating-risk', 'text': trigger(event), 'evidence_refs': copy.deepcopy(event['input']['event']['evidence_refs'])}
    events = copy.deepcopy(old_s['events'])
    if previous_transition is None:
        require(record not in events, 'event surveillance trigger already present')
        events.append(record)
    else:
        previous_event = previous_transition['input']['event']
        pending = {'kind': 'operating-risk', 'text': trigger(previous_event), 'evidence_refs': copy.deepcopy(previous_event['input']['event']['evidence_refs'])}
        matches = [i for i, r in enumerate(events) if r == pending]
        require(len(matches) == 1, 'pending surveillance trigger association unavailable')
        events[matches[0]] = record
    same(new_s['events'], events, 'surveillance event association mismatch')
    old_t, new_t = payload['thesis']['prior_input'], payload['thesis']['candidate_input']
    changed_only(old_t, new_t, context_keys | {'catalysts', 'falsifiers', 'variant_expectations'}, 'thesis')
    catalyst = {'catalyst_id': assoc['thesis_catalyst_id'], 'expected_on': e['effective_date'],
                'status': 'occurred' if completed else 'pending', 'mechanism': trigger(event),
                'evidence_refs': copy.deepcopy(event['input']['event']['evidence_refs'])}
    catalysts = copy.deepcopy(old_t['catalysts'])
    if previous_transition is None:
        require(all(r['catalyst_id'] != catalyst['catalyst_id'] for r in catalysts), 'event thesis catalyst already present')
        catalysts.append(catalyst)
    else:
        matches = [i for i, r in enumerate(catalysts) if r['catalyst_id'] == catalyst['catalyst_id']]
        require(len(matches) == 1, 'pending event catalyst association unavailable')
        catalysts[matches[0]] = catalyst
    same(new_t['catalysts'], catalysts, 'thesis event catalyst association mismatch')
    if completed:
        variants = copy.deepcopy(old_t['variant_expectations'])
        if previous_transition is not None:
            matches = [i for i, r in enumerate(variants) if r['variant_id'] == assoc['thesis_variant_id']]
            require(len(matches) == 1, 'pending conditional thesis variant association unavailable')
            del variants[matches[0]]
        same(variants, new_t['variant_expectations'], 'completed event cannot silently rewrite forecasts')
        updated = copy.deepcopy(old_t['falsifiers']); matches = [r for r in updated if r['falsifier_id'] == assoc['thesis_falsifier_id']]
        require(len(matches) == 1, 'exact existing thesis falsifier association required')
        f = matches[0]; c = new_s['current']
        expected_basis = {'metric': 'net_leverage_x', 'unit': 'x', 'currency': c['currency'], 'accounting_basis': c['accounting_basis'], 'consolidation_scope': c['consolidation_scope']}
        for key, value in expected_basis.items(): same(f.get(key), value, 'thesis falsifier basis mismatch: ' + key)
        f.update(observed=outputs['surveillance']['results']['period_metrics']['current']['net_leverage_x'], observed_on=c['period']['end'], period_id=c['period']['end'], evidence_refs=copy.deepcopy(c['evidence_refs']))
        require(f['observed'] is not None, 'native surveillance observation unavailable for thesis')
        same(new_t['falsifiers'], updated, 'thesis observation differs from source-bound native surveillance metric')
    else:
        same(old_t['falsifiers'], new_t['falsifiers'], 'conditional event cannot create observed thesis evidence')
        require(all(v['variant_id'] != assoc['thesis_variant_id'] for v in old_t['variant_expectations']), 'conditional event variant already present')
        basis = event['input']['financial_basis']
        variant = {'variant_id': assoc['thesis_variant_id'], 'metric': 'net_debt', 'unit': basis['currency'] + SCALES[basis['units']],
                   'currency': basis['currency'], 'accounting_basis': basis['accounting_basis'], 'consolidation_scope': basis['consolidation_scope'],
                   'period_id': e['effective_date'], 'consensus': None, 'analyst': event['output']['results']['financial_bridge']['after']['net_debt'],
                   'mechanism': trigger(event), 'evidence_refs': copy.deepcopy(e['evidence_refs'])}
        same(new_t['variant_expectations'], old_t['variant_expectations'] + [variant], 'conditional thesis variant must bind exact event bridge and preserve unknown consensus')
    for output in outputs.values(): inherited.update(output['unresolved_issues'])
    return sorted(inherited), 'observed-stock-reconciled' if completed else 'conditional-review-trigger'


def models(payload, root, issues):
    result = []; event = payload['event']['input']; bridge = payload['event']['output']['results']['financial_bridge']
    kinds = set()
    paths = {'dcf-modeler': {'/bridge/total_debt': 'debt', '/bridge/cash_and_equivalents': 'cash', '/diluted_shares': 'shares'}}
    for row in payload['model_updates']:
        exact(row, ('event_id', 'proposal', 'receiver_input', 'receiver_output', 'prior_model_output', 'package_version', 'manifest_hash', 'stock_scope_review'), 'model update')
        same(row['event_id'], event['event']['event_id'], 'model update event ID mismatch')
        require(event['event']['status'] == 'completed', 'conditional event cannot alter model reported stock fields')
        proposal = row['proposal']; exact(proposal, ('package_version', 'manifest_hash', 'input', 'output'), 'model proposal')
        inp = proposal['input']; context(event, inp, 'model proposal'); retain_sources(event, inp)
        issues_in(inp, issues, 'model proposal')
        p = pin(root, 'financial-model-update-preparer', proposal); out = native(p, inp, proposal['output'])
        kind = inp['model_kind']; require(kind in paths and kind not in kinds, 'unsupported or duplicate model kind'); kinds.add(kind)
        receiver = pin(root, kind, row)
        native(receiver, inp['original_model'], row['prior_model_output'])
        scope = row['stock_scope_review']
        exact(scope, ('cash_scope_equal', 'debt_scope_equal', 'balance_date', 'evidence_refs'), 'model stock scope review')
        require(scope['cash_scope_equal'] is True and scope['debt_scope_equal'] is True,
                'explicit review must establish event/credit/DCF cash and debt definition equality')
        same(scope['balance_date'], event['event']['effective_date'], 'model stock balance date differs from event')
        require(bool(scope['evidence_refs']), 'model stock scope evidence required')
        references(inp, scope['evidence_refs'], 'model stock scope review')
        for key in ('currency', 'units', 'accounting_basis', 'consolidation_scope'):
            same(inp[key], event['financial_basis'][key], 'event/model financial basis mismatch')
        previous_stocks = {'cash': inp['original_model']['bridge']['cash_and_equivalents'],
                           'debt': inp['original_model']['bridge']['total_debt'], 'shares': inp['original_model']['diluted_shares']}
        same(previous_stocks, {k: bridge['before'][k] for k in previous_stocks}, 'retained model stock inventory differs from event baseline')
        expected_paths = {path for path, field in paths[kind].items() if bridge['before'][field] != bridge['after'][field]}
        same(sorted(p['path'] for p in inp['patches']), sorted(expected_paths), 'model update must cover every changed event stock field exactly')
        for patch in inp['patches']:
            field = paths[kind].get(patch['path']); require(field is not None, 'model patch not bound to supported event stock field')
            same(patch['value'], bridge['after'][field], 'model patch differs from event bridge')
            same(patch['before_hash'], canonical_hash(bridge['before'][field]), 'model prior stock differs from event baseline')
        same(inp['original_model'].get('valuation_subject'), event['valuation_subject'], 'event/model share basis mismatch')
        request = {'adapter_id': 'model-update-to-dcf',
                   'producer_input': inp, 'producer_output': out, 'receiver_input': row['receiver_input']}
        handoff = review_model(request, root)
        same(handoff['receiver_output'], row['receiver_output'], 'separately supplied model output differs from actual native adapter')
        pin(root, 'financial-model-update-preparer', proposal)
        pin(root, kind, row)
        result.append({'stock_scope_review': copy.deepcopy(scope), 'native_handoff': handoff})
    return result


def _execute(payload, library_root):
    shape(payload)
    root = Path(library_root).resolve()
    require((root / 'catalog/investment-research-capabilities.json').is_file(), 'installed full library required for native event workflow')
    router, router_pin = package(root, 'investment-research-router')
    require(Path(__file__).resolve().parents[1] == router,
            'executing event workflow must belong to the verified installed router')
    require(native_version(router) == VERSION, 'installed event workflow version differs')
    event = payload['event']; p = pin(root, SKILLS['event'], event)
    native(p, event['input'], event['output'])
    outputs, _ = validate_versions(root, payload, event)
    issues, mode = mapped_transitions(payload, outputs)
    model_outputs = models(payload, root, issues)
    for item in model_outputs: issues = sorted(set(issues + item['native_handoff']['unresolved_issues']))
    # No output or candidate ledger is released if any installed producer changes
    # while a multi-stage computation is in flight.
    pin(root, SKILLS['event'], event)
    for role in ('credit', 'surveillance', 'thesis'):
        pin(root, SKILLS[role], payload[role])
    same(package(root, 'investment-research-router')[1], router_pin, 'router manifest changed during transition')
    history = copy.deepcopy(payload['processed_events'])
    history.append({'event_id': event['input']['event']['event_id'], 'transition_id': payload['transition_id'],
                    'request_hash': canonical_hash(payload), 'previous_ledger_hash': canonical_hash(history), 'state': 'candidate-produced',
                    'event_status': event['input']['event']['status'], 'event_revision': payload['event_revision'],
                    'event_type': event['input']['event']['type'], 'event_input_hash': canonical_hash(event['input']),
                    'event_output_hash': canonical_hash(event['output']),
                    'candidate_versions': {role: {'artifact_id': payload[role]['artifact_id'], 'version': payload[role]['candidate_version'],
                                                'input_hash': canonical_hash(payload[role]['candidate_input']), 'output_hash': canonical_hash(outputs[role])}
                                           for role in ('credit', 'surveillance', 'thesis')}})
    versions = {}
    for role in ('credit', 'surveillance', 'thesis'):
        row = payload[role]
        versions[role] = {'artifact_id': row['artifact_id'], 'previous_version': row['base_version'], 'candidate_version': row['candidate_version'],
                          'previous_input_hash': canonical_hash(row['prior_input']), 'previous_output_hash': canonical_hash(row['prior_output']),
                          'candidate_input_hash': canonical_hash(row['candidate_input']), 'candidate_input': copy.deepcopy(row['candidate_input']),
                          'candidate_output': outputs[role], 'package_version': row['package_version'], 'manifest_hash': row['manifest_hash']}
    return attach_source({'schema_version': 'ir-event-transition-result/1.1', 'workflow_version': VERSION,
                          'transition_id': payload['transition_id'], 'event_id': event['input']['event']['event_id'],
                          'event_revision': payload['event_revision'],
                          'prior_transition_hash': canonical_hash(payload['prior_transition']['output']) if payload['prior_transition'] else None,
                          'status': 'candidate-review-required', 'effect_mode': mode, 'router_manifest_hash': router_pin,
                          'event_output_hash': canonical_hash(event['output']), 'associations': copy.deepcopy(payload['associations']),
                          'candidate_versions': versions, 'model_handoffs': model_outputs, 'processed_events': history,
                          'unresolved_issues': issues, 'source_assurance': 'supplied-not-authenticated',
                          'ledger_assurance': 'supplied-history-not-a-live-lock', 'professional_acceptance': 'not-established',
                          'authority_granted': False, 'action_taken': False, 'live_records_changed': False,
                          'approval': 'not_requested', 'execution': 'offline-native-computation-only'}, payload)


def transition(payload, library_root):
    # Reject replay, regressions and stale prior bindings before any native work.
    shape(payload)
    if payload['prior_transition'] is not None:
        previous = payload['prior_transition']
        shape(previous['input'])
        require(previous['input']['prior_transition'] is None and previous['input']['event_revision'] == 1,
                'recursive event transitions are unsupported')
        # One bounded initial transition is reconstructed, never a recursive graph.
        expected = _execute(previous['input'], library_root)
        same(expected, previous['output'], 'prior transition output differs from original-input reconstruction')
    return _execute(payload, library_root)
