"""Exact scoped evidence primitives; no source authentication (MIT)."""
from datetime import datetime, timezone, time
from decimal import Decimal
from fractions import Fraction
import re
from foundation_contract import claim_value, text, strings, day


def stamp(value):
    if not isinstance(value,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})",value):return None
    try:return datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(timezone.utc)
    except ValueError:return None


def plain(value):
    return isinstance(value,str) and bool(re.fullmatch(r"(?:0|[1-9]\d*)(?:\.\d+)?",value))


def shape(row,schema,label,native=None):
    errors=[]
    expected=set(schema)|({native} if native else set())
    if not isinstance(row,dict) or set(row)!=expected:return [label+': exact documented fields required']
    if native and not text(row[native]):errors.append(label+': native record ID required')
    for key,kind in schema.items():
        c=row[key]
        if not isinstance(c,dict) or set(c)!={'value','source_refs','fact_ids'}:
            errors.append(label+'.'+key+': exact source-bound claim required');continue
        if not strings(c['source_refs']) or not strings(c['fact_ids']):errors.append(label+'.'+key+': references must be lists')
        v=c['value']
        if v is None:continue
        ok=((kind=='text' and text(v)) or (kind=='date' and day(v)) or (kind=='stamp' and stamp(v)) or (kind=='decimal' and plain(v)) or (kind=='bool' and isinstance(v,bool)) or (kind=='int' and isinstance(v,int) and not isinstance(v,bool) and v>=0) or (kind=='list' and strings(v) and len(set(v))==len(v)))
        if not ok:errors.append(label+'.'+key+': malformed '+kind+' value')
    return errors


def resolve(doc,row,schema,label):
    result={};issues=[]
    for key in schema:
        result[key],gaps=claim_value(doc,row[key],label+'.'+key);issues+=gaps
    return result,issues


def time_issues(doc,claim,value,label):
    moment=stamp(value);issues=[]
    if not moment:return [label+': time unknown']
    for key in ['as_of','knowledge_cutoff']:
        boundary=datetime.combine(day(doc[key]),time.max,tzinfo=timezone.utc)
        if moment>boundary:issues.append(label+': observed event beyond '+key)
    index={s['source_ref']:s for s in doc['sources']}
    for ref in claim['source_refs']:
        source=index.get(ref)
        if source and moment>datetime.combine(day(source['received_at']),time.max,tzinfo=timezone.utc):issues.append(label+': observation after source receipt')
    return issues


def exact_sum(values):
    total=sum((Fraction(Decimal(v)) for v in values),Fraction())
    # Every accepted amount has a terminating plain-decimal representation.
    den=total.denominator;twos=fives=0
    while den%2==0:den//=2;twos+=1
    while den%5==0:den//=5;fives+=1
    if den!=1:raise ValueError('non-terminating monetary sum')
    places=max(twos,fives);scaled=total.numerator*(10**places//total.denominator)
    if not places:return str(scaled)
    sign='-' if scaled<0 else '';digits=str(abs(scaled)).zfill(places+1)
    return sign+digits[:-places]+'.'+digits[-places:]


def ratio(n,d):
    return None if d==0 else {'numerator':n,'denominator':d,'unit':'proportion','comparison_basis':'exact integer fraction'}
