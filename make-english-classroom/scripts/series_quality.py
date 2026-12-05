"""Check series planning/evidence completeness, never visual originality or quality."""
from pathlib import Path
import re
from common import read

COPYRIGHT_FOOTER = '© Teacher Teddy · For educational use only. Not for sale.'
REFERENCE_FILES = {'issue02': ('assets/issue02-final-reference.pdf', 24),
                   'issue01': ('assets/issue01-final-reference.pdf', 24),
                   'demo': ('assets/demo-reference.pdf', 26)}
PLAN_KEYS = ('reading_rhythm', 'visual_direction', 'teaching_representation', 'art_direction')


def text(value):
    return (isinstance(value, str) and bool(value.strip()) and
            not re.search(r'\b(TODO|TBD|placeholder)\b|待填写|待补充', value, re.I))


def page_refs(value, maximum):
    return isinstance(value, list) and bool(value) and all(
        type(p) is int and 1 <= p <= maximum for p in value)


def recent_issues(data, project):
    history = data.get('history_check', {})
    path = Path(project) / history.get('ledger_path', 'ledger.json')
    if not path.is_file():
        return []  # preflight separately blocks missing history
    return [item for item in read(path).get('issues', [])
            if item.get('status') == 'completed'
            and item.get('issue_id') != data.get('issue_id')][-3:]


def check_series_plan(data, project):
    errors = []
    plan = data.get('design', {}).get('series_plan')
    if not isinstance(plan, dict) or not all(text(plan.get(k)) for k in PLAN_KEYS):
        errors.append('Write design.series_plan: reading rhythm, visual direction, teaching representation and art direction')
    cases = data.get('history_check', {}).get('visual_comparison')
    if not isinstance(cases, list):
        return errors + ['Record history_check.visual_comparison from actual recent PDFs/contact sheets']
    recent = {item.get('issue_id'): item for item in recent_issues(data, project)}
    seen = set()
    for case in cases:
        if not isinstance(case, dict):
            errors.append('Visual comparison must be an object')
            continue
        issue_id = case.get('issue_id')
        if not text(issue_id):
            errors.append('Visual comparison needs an issue_id')
            continue
        if issue_id in seen:
            errors.append('Duplicate visual comparison: ' + issue_id)
        seen.add(issue_id)
        for key in ('reference', 'finding', 'decision'):
            if not text(case.get(key)):
                errors.append(f'{issue_id}: visual comparison needs concrete {key}')
        maximum = recent.get(issue_id, {}).get('page_count')
        if type(maximum) is not int or maximum < 1:
            maximum = 10000
        if not page_refs(case.get('pages'), maximum):
            errors.append(f'{issue_id}: identify the actual reference pages inspected')
    if not set(recent) <= seen:
        errors.append('Compare actual layouts of the latest completed issues: ' + ', '.join(sorted(set(recent) - seen)))
    return errors


def check_series_review(report, data, project):
    case = report.get('series_review')
    if not isinstance(case, dict):
        return ['Missing series_review: inspect the actual current and recent issue layouts']
    errors = []
    refs = case.get('compared_issue_ids')
    if not isinstance(refs, list) or not all(text(ref) for ref in refs):
        errors.append('series_review.compared_issue_ids must list the actual compared issues')
    else:
        required = {item.get('issue_id') for item in recent_issues(data, project)}
        if not required <= set(refs):
            errors.append('Series review omits recent completed issues')
    if not page_refs(case.get('pages'), len(data.get('pages', []))):
        errors.append('Series review needs actual current PDF pages')
    for key in ('finding', 'action'):
        if not text(case.get(key)):
            errors.append('Series review needs concrete ' + key)
    if case.get('status') != 'pass':
        errors.append('Unresolved series reader-review finding')
    return errors
