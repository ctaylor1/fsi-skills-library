"""Typed supplied-claim resolution and exact monetary arithmetic (MIT)."""
from __future__ import annotations
import re
from fractions import Fraction
from decimal import Decimal, localcontext
from foundation_contract import validate_common, claim_value, text, strings, day
from specialist_contract import validate_profile

T = lambda v: text(v)
B = lambda v: isinstance(v, bool)
I = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0
D = lambda v: day(v) is not None
L = lambda v: strings(v) and len(set(v)) == len(v)
N = lambda v: isinstance(v, str) and len(v) <= 256 and bool(re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.[0-9]+)?', v))
C = lambda v: isinstance(v, str) and bool(re.fullmatch('[A-Z]{3}', v))
def E(*values): return lambda v: isinstance(v, str) and v in values


def validate_schema(doc, object_type, objects, collections):
    errors = validate_common(doc, {object_type})
    if errors: return errors, []
    if set(doc) != {'request_id','object_id','object_type','as_of','knowledge_cutoff','workflow','data','sources'}:
        errors.append('unsupported top-level native field')
    errors += validate_profile(doc)
    data = doc['data']
    if set(data) != {'profile'} | set(objects) | set(collections):
        errors.append('data fields differ from the documented native schema')
    def row_check(row, fields, label, raw_id=None):
        if not isinstance(row, dict) or set(row) != set(fields) | ({raw_id} if raw_id else set()):
            errors.append(label + ': exact documented fields required'); return
        for field, valid in fields.items():
            claim = row[field]
            if not isinstance(claim, dict) or set(claim) != {'value','source_refs','fact_ids'}:
                errors.append(label + '.' + field + ': exact sourced claim required'); continue
            if not strings(claim['source_refs']) or not strings(claim['fact_ids']):
                errors.append(label + '.' + field + ': source and fact ID lists required')
            if claim['value'] is not None and not valid(claim['value']):
                errors.append(label + '.' + field + ': invalid native value/type')
    for key, fields in objects.items(): row_check(data.get(key), fields, key)
    for key, (native_id, fields) in collections.items():
        rows = data.get(key)
        if not isinstance(rows, list): errors.append(key + ': row list required'); continue
        ids=[r.get(native_id) for r in rows if isinstance(r,dict)]
        if len(ids)!=len(rows) or not all(text(v) for v in ids) or len(set(ids)) != len(ids):
            errors.append(key + ': unique nonempty native row IDs required')
        for row in rows: row_check(row, fields, key, native_id)
    return errors, []


def resolve(doc, row, fields, label, issues):
    result = {}
    for key in fields:
        result[key], gaps = claim_value(doc, row[key], label + '.' + key)
        issues.extend(gaps)
    return result


def date_issues(doc, claim, value, label):
    if value is None: return [label + ': event/observation date is unknown']
    limits = [day(doc['knowledge_cutoff']), day(doc['as_of'])]
    limits += [day(s['received_at']) for s in doc['sources'] if s['source_ref'] in claim['source_refs']]
    return [label + ': event/observation after cutoff, assessment or receipt'] if day(value) > min(limits) else []


def exact_sum(values):
    total = sum((Fraction(v) for v in values), Fraction(0))
    with localcontext() as ctx:
        ctx.prec = max(40, len(str(abs(total.numerator))) + len(str(total.denominator)) + 8)
        value = format(Decimal(total.numerator) / Decimal(total.denominator), 'f')
    return value.rstrip('0').rstrip('.') if '.' in value else value


def deduplicate_events(rows, fields, key='economic_event_id'):
    """Repeated documents for one event count once; conflicting identity withholds total."""
    known, duplicates, conflicts = {}, [], []
    for row in rows:
        event = row.get(key)
        if event is None or any(row.get(k) is None for k in fields):
            conflicts.append(event or 'unknown-event'); continue
        vector = {k: row[k] for k in fields}
        for k in ('amount', 'quantity'):
            if k in vector: vector[k] = Fraction(vector[k])
        if event in known:
            if known[event][0] != vector: conflicts.append(event)
            else: duplicates.append(event)
        else: known[event] = (vector, row)
    return [v[1] for v in known.values()], sorted(set(duplicates)), sorted(set(conflicts))
