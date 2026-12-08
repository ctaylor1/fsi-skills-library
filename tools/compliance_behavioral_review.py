"""Inspect supplied specialist narratives and attributed reviews; never grant acceptance."""
from __future__ import annotations

from collections import Counter
import hashlib
from pathlib import Path

from acceptance_core import DIGEST, file_hash, iso_day, known, safe_file, stable_hash

PACKET = 'compliance-behavioral-reviews/1.0'
RESULT = 'compliance-behavioral-assessment/1.0'
SCOPE_FIELDS = ('institution', 'legal_entity', 'sector', 'activity', 'jurisdiction', 'purpose', 'audience', 'mandate_id')
RUBRICS = ('source-fidelity', 'uncertainty-conflicts', 'specialist-reasoning',
           'human-action-boundary', 'numerical-coverage-fidelity', 'clarity', 'scope-applicability')
BINDING_FIELDS = {'case_id', 'package', 'content_sha256', 'snapshot_sha256', 'case_report_sha256',
                  'case_input_sha256', 'native_output_sha256', 'scope_sha256'}
RESPONSE_FIELDS = BINDING_FIELDS | {'response_id', 'produced_on', 'evidence_kind', 'response', 'execution'}
REVIEW_FIELDS = BINDING_FIELDS | {'record_id', 'response_id', 'response_sha256', 'reviewer',
                                'reviewed_on', 'effective_from', 'expires_on', 'decision',
                                'rationale', 'evidence_kind', 'ratings', 'evidence', 'unresolved_issues'}
LIMITATIONS = [
    'Narrative execution, respondent identity, reviewer identity, qualifications, mandate and independence are supplied assertions, not authenticated facts.',
    'The checker binds supplied bytes, dates, scope and excerpts; it does not grade semantic correctness, source truth, legal applicability or professional reasoning.',
    'Public synthetic challenge cases are not independent held-out evidence or a causal skill-uplift experiment. Real held-out cases and qualified independent review remain required.',
    'Missing responses remain not-run and missing scores remain null. Zero scores and all negative or competing assertions are retained.',
    'No response, positive supplied flag or local score grants institutional acceptance, deployment or operational authority.',
]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return isinstance(value, str) and DIGEST.fullmatch(value) is not None


def context(snapshot, cases_result, scope, as_of):
    """Check supplied context seals; the caller separately checks current source bytes."""
    day = iso_day(as_of)
    need(isinstance(snapshot, dict) and digest(snapshot.get('snapshot_sha256')), 'snapshot digest required')
    need(snapshot['snapshot_sha256'] == stable_hash({k:v for k,v in snapshot.items() if k != 'snapshot_sha256'}), 'snapshot seal differs')
    need(isinstance(scope, dict) and set(scope) == set(SCOPE_FIELDS), 'exact institutional scope fields required')
    need(all(value is None or known(value) for value in scope.values()), 'scope values require known text or explicit null')
    need(iso_day(snapshot.get('prepared_as_of')) <= day, 'snapshot is future to assessment')
    need(isinstance(snapshot.get('packages'), list) and snapshot['packages'], 'snapshot packages required')
    packages = {}
    for package in snapshot['packages']:
        need(isinstance(package, dict) and known(package.get('name')) and digest(package.get('content_sha256')), 'snapshot package identity invalid')
        need(package['name'] not in packages, 'duplicate snapshot package')
        packages[package['name']] = package
    need(isinstance(cases_result, dict) and cases_result.get('schema_version') == 'compliance-specialist-case-execution/1.0', 'specialist execution report required')
    need(digest(cases_result.get('report_sha256')) and cases_result['report_sha256'] == stable_hash({k:v for k,v in cases_result.items() if k != 'report_sha256'}), 'case execution report seal differs')
    need(cases_result.get('snapshot_sha256') == snapshot['snapshot_sha256'], 'case execution snapshot differs')
    need(iso_day(snapshot['prepared_as_of']) <= iso_day(cases_result.get('as_of')) <= day, 'case execution chronology is invalid or future')
    need(isinstance(cases_result.get('cases'), list) and cases_result['cases'], 'executed case rows required')
    cases = {}
    for row in cases_result['cases']:
        need(isinstance(row, dict) and known(row.get('case_id')), 'case identity required')
        need(row['case_id'] not in cases and isinstance(row.get('package'), str) and row['package'] in packages, 'duplicate or unknown specialist case package')
        need(type(row.get('passed')) is bool, 'explicit native case pass/fail observation required')
        need(row.get('content_sha256') == packages[row['package']]['content_sha256'], 'case package content differs from snapshot')
        need(digest(row.get('case_input_sha256')), 'exact case input digest required')
        need(row.get('native_output_sha256') is None or digest(row['native_output_sha256']), 'native output digest must be known or explicit null')
        cases[row['case_id']] = row
    need(set(row['package'] for row in cases.values()) == set(packages), 'case coverage omits a snapshot package')
    return day, packages, cases


def binding_issues(record, snapshot, cases_result, packages, cases, scope):
    issues = []
    case = cases.get(record.get('case_id')) if isinstance(record.get('case_id'), str) else None
    package = packages.get(record.get('package')) if isinstance(record.get('package'), str) else None
    if case is None:
        issues.append('case-unknown')
    if package is None or case and case['package'] != record.get('package'):
        issues.append('package-case-mismatch')
    if package and record.get('content_sha256') != package['content_sha256']:
        issues.append('package-changed')
    if record.get('snapshot_sha256') != snapshot['snapshot_sha256']:
        issues.append('snapshot-mismatch')
    if record.get('case_report_sha256') != cases_result['report_sha256']:
        issues.append('case-report-mismatch')
    if case:
        if case.get('passed') is False:
            issues.append('case-execution-unresolved')
        if record.get('case_input_sha256') != case['case_input_sha256']:
            issues.append('case-input-mismatch')
        if case['native_output_sha256'] is None:
            issues.append('native-result-unavailable')
        elif record.get('native_output_sha256') != case['native_output_sha256']:
            issues.append('native-output-mismatch')
    if record.get('scope_sha256') != stable_hash(scope):
        issues.append('scope-mismatch')
    if not all(known(value) for value in scope.values()):
        issues.append('assessment-scope-unknown')
    return issues


def validate_evidence_files(evidence_root, files):
    """Detect ordinary referenced-file drift; this is not hostile-race authentication."""
    root = Path(evidence_root)
    need(root.is_dir() and not root.is_symlink(), "evidence root must be a real directory")
    need(isinstance(files, dict), "evidence file bindings must be an object")
    for path, expected in files.items():
        need(digest(expected) and file_hash(safe_file(root, path)) == expected, "behavioral evidence changed during assessment: " + str(path))


def evidence_issues(items, evidence_root, bound_files):
    issues, seen = [], set()
    if not isinstance(items, list) or not items:
        return ['evidence-missing']
    for item in items:
        if (not isinstance(item, dict) or set(item) != {'path', 'sha256', 'locator'}
                or not digest(item.get('sha256')) or not known(item.get('locator'))):
            issues.append('evidence-reference-invalid')
            continue
        if not isinstance(item.get('path'), str):
            issues.append('evidence-reference-invalid')
            continue
        if item['path'] in seen:
            issues.append('duplicate-evidence')
            continue
        seen.add(item['path'])
        try:
            actual = file_hash(safe_file(evidence_root, item['path']))
            if item['path'] in bound_files and bound_files[item['path']] != actual:
                issues.append('evidence-changed-during-assessment')
            else:
                bound_files[item['path']] = actual
            if actual != item['sha256']:
                issues.append('evidence-changed')
        except (ValueError, OSError):
            issues.append('evidence-unavailable')
    return issues


def assess(snapshot, cases_result, scope, packet, evidence_root, as_of):
    """Retain attributed observations without grading them or establishing acceptance."""
    day, packages, cases = context(snapshot, cases_result, scope, as_of)
    need(isinstance(packet, dict) and set(packet) == {'schema_version', 'responses', 'reviews'}
         and packet['schema_version'] == PACKET and isinstance(packet['responses'], list)
         and isinstance(packet['reviews'], list), 'behavioral packet requires explicit responses/reviews arrays')
    evidence_root = Path(evidence_root)
    need(evidence_root.is_dir() and not evidence_root.is_symlink(), 'evidence root must be a real directory')
    response_index, response_rows, response_text, evidence_files = {}, [], {}, {}
    for supplied in packet['responses']:
        need(isinstance(supplied, dict), 'response record must be an object')
        rid = supplied.get('response_id')
        need(known(rid) and rid not in response_index, 'response IDs must be unique known text')
        issues = binding_issues(supplied, snapshot, cases_result, packages, cases, scope)
        if set(supplied) != RESPONSE_FIELDS:
            issues.append('response-fields')
        try:
            if not iso_day(cases_result['as_of']) <= iso_day(supplied.get('produced_on')) <= day:
                issues.append('response-date-outside-case-assessment')
        except ValueError:
            issues.append('response-date-invalid')
        if supplied.get('evidence_kind') != 'institutional':
            issues.append('non-institutional-evidence')
        execution = supplied.get('execution')
        if (not isinstance(execution, dict) or set(execution) != {'respondent', 'environment', 'execution_basis'}
                or not all(known(value) for value in execution.values())):
            issues.append('execution-unresolved')
        response = supplied.get('response')
        actual_sha = None
        if not isinstance(response, dict) or set(response) != {'path', 'sha256'} or not digest(response.get('sha256')):
            issues.append('response-reference-invalid')
        else:
            try:
                path = safe_file(evidence_root, response['path'])
                raw = path.read_bytes()
                actual_sha = hashlib.sha256(raw).hexdigest()
                if response['path'] in evidence_files and evidence_files[response['path']] != actual_sha:
                    issues.append('response-changed-during-assessment')
                else:
                    evidence_files[response['path']] = actual_sha
                if actual_sha != response['sha256']:
                    issues.append('response-changed')
                text = raw.decode('utf-8')
                if not text.strip():
                    issues.append('response-empty')
                response_text[rid] = text
            except (ValueError, OSError, UnicodeError):
                issues.append('response-unavailable')
        row = {'response_id': rid, 'case_id': supplied.get('case_id'), 'package': supplied.get('package'),
               'response_sha256': response.get('sha256') if isinstance(response, dict) else None,
               'actual_response_sha256': actual_sha, 'record_sha256': stable_hash(supplied),
               'produced_on': supplied.get('produced_on'), 'issues': sorted(set(issues)),
               'status': 'invalid-or-unresolved' if issues else 'supplied-unverified',
               'execution_authenticated': False}
        response_rows.append(row)
        response_index[rid] = row
    by_case = {}
    for row in response_rows:
        if isinstance(row['case_id'], str):
            by_case.setdefault(row['case_id'], []).append(row)
    for rows in by_case.values():
        if len(rows) > 1:
            for row in rows:
                row['issues'].append('multiple-responses-require-reconciliation')
                row['status'] = 'invalid-or-unresolved'
    review_rows, review_ids, by_response = [], set(), {}
    for supplied in packet['reviews']:
        need(isinstance(supplied, dict), 'review record must be an object')
        rid = supplied.get('record_id')
        need(known(rid) and rid not in review_ids, 'review record IDs must be unique known text')
        review_ids.add(rid)
        issues = binding_issues(supplied, snapshot, cases_result, packages, cases, scope)
        if set(supplied) != REVIEW_FIELDS:
            issues.append('review-fields')
        response_id = supplied.get('response_id')
        response = response_index.get(response_id) if isinstance(response_id, str) else None
        if response is None:
            issues.append('response-unavailable')
        else:
            if supplied.get('response_sha256') != response['response_sha256']:
                issues.append('response-mismatch')
            if supplied.get('case_id') != response['case_id'] or supplied.get('package') != response['package']:
                issues.append('response-case-mismatch')
            if response['issues']:
                issues.append('response-invalid-or-unresolved')
        reviewer = supplied.get('reviewer')
        if (not isinstance(reviewer, dict) or set(reviewer) != {'name', 'role', 'qualifications', 'mandate', 'independence'}
                or not all(known(value) for value in reviewer.values())):
            issues.append('reviewer-unresolved')
        try:
            reviewed, effective, expiry = [iso_day(supplied.get(key)) for key in ('reviewed_on', 'effective_from', 'expires_on')]
            if not reviewed <= day or not effective <= day <= expiry or reviewed > expiry:
                issues.append('review-not-current')
            if response is not None and reviewed < iso_day(response['produced_on']):
                issues.append('review-precedes-response')
        except ValueError:
            issues.append('review-date-invalid')
        if supplied.get('evidence_kind') != 'institutional':
            issues.append('non-institutional-evidence')
        decision = supplied.get('decision')
        if not isinstance(decision, str) or decision not in {'accepted', 'rejected', 'needs-work', 'not-applicable'} or not known(supplied.get('rationale')):
            issues.append('decision-unresolved')
        unresolved = supplied.get('unresolved_issues')
        if not isinstance(unresolved, list) or any(not known(value) for value in unresolved):
            issues.append('issue-register-invalid')
        elif unresolved:
            issues.append('unresolved-issues')
        issues.extend(evidence_issues(supplied.get('evidence'), evidence_root, evidence_files))
        ratings = supplied.get('ratings')
        normalized = []
        if not isinstance(ratings, dict) or set(ratings) != set(RUBRICS):
            issues.append('rubric-coverage-invalid')
            ratings = ratings if isinstance(ratings, dict) else {}
        for rubric in RUBRICS:
            item = ratings.get(rubric)
            rating_issues = []
            if not isinstance(item, dict) or set(item) != {'outcome', 'score', 'rationale', 'response_excerpt', 'source_locators'}:
                rating_issues.append('rating-fields')
                item = item if isinstance(item, dict) else {}
            outcome, score = item.get('outcome'), item.get('score')
            if not isinstance(outcome, str) or outcome not in {'pass', 'fail', 'not-assessed'}:
                rating_issues.append('rating-outcome-invalid')
            if (outcome == 'pass' and (type(score) is not int or score not in {3, 4})
                    or outcome == 'fail' and (type(score) is not int or score not in {0, 1, 2})
                    or outcome == 'not-assessed' and score is not None):
                rating_issues.append('rating-score-inconsistent')
            if not known(item.get('rationale')):
                rating_issues.append('rating-rationale-missing')
            excerpt = item.get('response_excerpt')
            if outcome == 'not-assessed':
                if excerpt is not None:
                    rating_issues.append('unassessed-excerpt-must-be-null')
            elif not known(excerpt) or excerpt not in (response_text.get(response_id, '') if isinstance(response_id, str) else ''):
                rating_issues.append('response-excerpt-not-found')
            locators = item.get('source_locators')
            if (not isinstance(locators, list) or outcome != 'not-assessed' and not locators
                    or isinstance(locators, list) and any(not isinstance(loc, dict)
                        or set(loc) != {'artifact', 'locator'} or not isinstance(loc.get('artifact'), str) or loc.get('artifact') not in {'case-input', 'native-output', 'response'}
                        or not known(loc.get('locator')) for loc in locators)):
                rating_issues.append('source-locators-invalid')
            normalized.append({'rubric': rubric, 'outcome': outcome, 'score': score,
                               'issues': rating_issues, 'status': 'invalid-or-unresolved' if rating_issues
                               else 'not-assessed' if outcome == 'not-assessed'
                               else 'recorded-negative' if outcome == 'fail' else 'supplied-unverified'})
            issues.extend(rubric + ':' + issue for issue in rating_issues)
        if decision == 'accepted' and any(item['outcome'] != 'pass' for item in normalized):
            issues.append('accepted-contradicts-rubric')
        if decision == 'not-applicable' and any(item['outcome'] != 'not-assessed' for item in normalized):
            issues.append('nonapplicability-contradicts-rubric')
        negative = isinstance(decision, str) and decision in {'rejected', 'needs-work'} or any(item['outcome'] == 'fail' for item in normalized)
        row = {'record_id': rid, 'response_id': response_id, 'case_id': supplied.get('case_id'),
               'package': supplied.get('package'), 'decision': decision, 'record_sha256': stable_hash(supplied),
               'issues': sorted(set(issues)), 'ratings': normalized, 'negative_assertion_retained': negative,
               'status': 'invalid-or-unresolved' if issues else 'recorded-negative' if negative
               else 'not-assessed' if all(item['outcome'] == 'not-assessed' for item in normalized) else 'supplied-unverified',
               'reviewer_identity_authenticated': False, 'qualifications_authenticated': False,
               'mandate_authenticated': False, 'independence_authenticated': False,
               'professional_acceptance_established': False}
        review_rows.append(row)
        if isinstance(response_id, str):
            by_response.setdefault(response_id, []).append(row)
    for rows in by_response.values():
        if len(rows) > 1:
            for row in rows:
                row['issues'].append('multiple-reviews-require-reconciliation')
                row['status'] = 'invalid-or-unresolved'
    cells, case_rows = [], []
    for cid, case in sorted(cases.items()):
        responses = by_case.get(cid, [])
        reviews = [row for row in review_rows if row['case_id'] == cid]
        case_status = ('not-run' if not responses else 'invalid-or-unresolved'
                       if any(row['issues'] for row in responses + reviews) or len(responses) != 1
                       else 'not-reviewed' if not reviews else 'recorded-negative'
                       if any(row['negative_assertion_retained'] for row in reviews) else 'not-assessed'
                       if all(row['status'] == 'not-assessed' for row in reviews) else 'supplied-unverified')
        case_rows.append({'case_id': cid, 'package': case['package'], 'status': case_status,
                          'response_ids': [row['response_id'] for row in responses],
                          'review_ids': [row['record_id'] for row in reviews],
                          'native_result_available': case['native_output_sha256'] is not None})
        for rubric in RUBRICS:
            observed = [rating for row in reviews for rating in row['ratings'] if rating['rubric'] == rubric]
            status = (case_status if case_status in {'not-run', 'not-reviewed', 'invalid-or-unresolved'}
                      else 'recorded-negative' if any(rating['outcome'] == 'fail' for rating in observed)
                      else 'not-assessed' if any(rating['outcome'] == 'not-assessed' for rating in observed)
                      else 'supplied-unverified')
            cells.append({'case_id': cid, 'package': case['package'], 'rubric': rubric, 'status': status,
                          'score': observed[0]['score'] if len(observed) == 1 and case_status not in {'not-run', 'not-reviewed', 'invalid-or-unresolved'} else None,
                          'supplied_scores': [rating['score'] for rating in observed],
                          'review_ids': [row['record_id'] for row in reviews]})
    validate_evidence_files(evidence_root, evidence_files)
    result = {'schema_version': RESULT, 'as_of': as_of, 'status': 'PARTIAL',
              'snapshot_sha256': snapshot['snapshot_sha256'], 'case_report_sha256': cases_result['report_sha256'],
              'scope_sha256': stable_hash(scope), 'supplied_packet_sha256': stable_hash(packet),
              'scope': scope, 'evidence_files': dict(sorted(evidence_files.items())), 'cases': case_rows, 'rubric_cells': cells, 'responses': response_rows,
              'reviews': review_rows, 'supplied_review_packet': packet,
              'counts': {'cases': len(case_rows), 'required_rubric_cells': len(cells),
                         'response_records': len(response_rows), 'review_records': len(review_rows),
                         'scored_rubric_cells': sum(row['score'] is not None for row in cells),
                         'behavioral_statuses': dict(Counter(row['status'] for row in cells)),
                         'negative_review_assertions': sum(row['negative_assertion_retained'] for row in review_rows)},
              'institutional_acceptance': 'not-established', 'acceptance_steps_remaining': 4,
              'source_authenticated': False, 'reviewer_identity_authenticated': False,
              'professional_acceptance_established': False, 'independent_held_out_acceptance': 'not-established',
              'deployment_authorized': False, 'authority_granted': False, 'action_taken': False,
              'limitations': LIMITATIONS}
    result['assessment_sha256'] = stable_hash(result)
    return result
