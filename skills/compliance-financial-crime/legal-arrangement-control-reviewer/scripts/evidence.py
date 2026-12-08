"""Strict local domain shapes and exact source-bound record resolution (MIT)."""
from foundation_contract import (text, strings, day, records, unique_ids, claim_value,
    source_index)

T = text
B = lambda v: isinstance(v, bool)
L = lambda v: strings(v) and len(set(v)) == len(v)
D = lambda v: day(v) is not None
E = lambda *v: lambda x: isinstance(x, str) and x in v
I = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0


def claims(row, schema, label):
    errors = []
    if not isinstance(row, dict) or set(row) != set(schema):
        return [label + ': exact documented claim fields required']
    for key, predicate in schema.items():
        claim = row[key]
        if not isinstance(claim, dict) or set(claim) != {'value', 'source_refs', 'fact_ids'}:
            errors.append(label + '.' + key + ': exact value/source_refs/fact_ids object required')
        elif not strings(claim['source_refs']) or not strings(claim['fact_ids']):
            errors.append(label + '.' + key + ': source and fact lists required')
        elif claim['value'] is not None and not predicate(claim['value']):
            errors.append(label + '.' + key + ': invalid type, enum or exact string representation')
    return errors


def collection(rows, id_key, schema, label):
    if not records(rows) or not unique_ids(rows, id_key):
        return [label + ': unique native record IDs required']
    errors = []
    for row in rows:
        if set(row) != {id_key} | set(schema):
            errors.append(label + ': extra/missing record fields')
        errors += claims({k: row[k] for k in schema if k in row}, schema, label + '/' + row[id_key])
    return errors


def resolve(doc, row, schema, label):
    values, issues = {}, []
    for field in schema:
        values[field], gaps = claim_value(doc, row[field], label + '.' + field)
        issues += gaps
    return values, issues


def observation_issues(doc, row, value, key, label):
    observed = day(value)
    if not observed or observed > day(doc['knowledge_cutoff']):
        return [label + ': observation date unknown or after knowledge cutoff']
    registry = source_index(doc)
    refs = row[key]['source_refs']
    if any(ref not in registry or day(registry[ref]['received_at']) < observed for ref in refs):
        return [label + ': observation after supporting evidence receipt']
    return []
