"""Verify reader-review evidence and its PDF version; never score teaching quality."""
import hashlib
import re
from collections import defaultdict
from pathlib import Path

from common import ROOT, read
from series_quality import REFERENCE_FILES, check_series_review, page_refs, text
from instructional_scope import check_scope_audit

FOCUSES = (
    'reading_flow', 'visual_teaching', 'teacher_voice',
    'language_load', 'knowledge_and_redundancy', 'daily_use_and_practice',
)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_transitions(case, data):
    """Validate adjacent-page evidence coverage; a model must judge the links."""
    pages = data.get('pages', [])
    def stage(page):
        return page.get('category') if page.get('kind') == 'learning' else page.get('kind')
    expected = {(i, i+1) for i in range(1, len(pages))
                if pages[i-1].get('kind') != 'cover' and stage(pages[i-1]) != stage(pages[i])}
    transitions = case.get('transitions')
    if not isinstance(transitions, list):
        return ['reading_flow: record actual adjacent functional transitions and their content bridges']
    errors, seen = [], set()
    for row in transitions:
        if not isinstance(row, dict):
            errors.append('reading_flow: each transition must name two adjacent pages and their bridge')
            continue
        a, b = row.get('from_page'), row.get('to_page')
        if type(a) is not int or type(b) is not int or not (1 <= a < b <= len(pages)) or b != a+1:
            errors.append('reading_flow: transition pages must be adjacent actual page numbers')
            continue
        pair = (a, b)
        if pair in seen:
            errors.append('reading_flow: repeated transition evidence')
        seen.add(pair)
        if not text(row.get('bridge')) or row['bridge'].strip().lower() in ('自然衔接', 'natural transition', 'same as above'):
            errors.append(f'reading_flow {a}–{b}: explain the actual character/event/meaning link')
    missing = expected - seen
    if missing:
        errors.append('reading_flow: inspect missing functional transitions: '+', '.join(f'{a}–{b}' for a,b in sorted(missing)))
    return errors


def check_reader_review(data, project, pdf=None):
    """Check evidence structure, references and unresolved findings, not their truth."""
    errors = check_scope_audit(data, project, pdf)
    value = data.get('review', {}).get('quality_report')
    if not isinstance(value, str) or not value.strip():
        return ['Missing review.quality_report: compare the actual PDF with the approved quality references and record six reader-review findings']
    project = Path(project).resolve()
    path = (project / value).resolve()
    if not path.is_relative_to(project):
        return ['Reader-review evidence must be stored in this issue project']
    if not path.is_file():
        return ['Reader-review evidence file is missing: ' + value]
    try:
        report = read(path)
    except (ValueError, OSError) as exc:
        return ['Cannot read reader-review evidence: ' + str(exc)]
    if not isinstance(report, dict):
        return ['Reader-review evidence must be a JSON object']
    if report.get('issue_id') != data.get('issue_id'):
        errors.append('Reader-review evidence belongs to another issue')
    digest = report.get('pdf_sha256')
    if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
        errors.append('Reader-review evidence needs the actually reviewed PDF SHA-256')
    elif pdf is not None and digest != sha256(pdf):
        errors.append('Reader-review evidence is stale: inspect the revised PDF before updating its digest')
    if report.get('schema_version') != 2:
        errors.append('Reader review needs schema_version 2: inspect the formal issue01 baseline and record actual reference choices')
    digests = report.get('reference_digests', {})
    if not isinstance(digests, dict):
        digests = {}
    used = {case.get('reference_id') for case in report.get('checks', []) if isinstance(case, dict) and isinstance(case.get('reference_id'), str)} if isinstance(report.get('checks'), list) else set()
    if 'issue01' not in used:
        errors.append('Compare at least one actual function with the formal issue01 quality baseline')
    for reference_id in used | {'issue01'}:
        spec = REFERENCE_FILES.get(reference_id)
        if spec is None:
            errors.append('Unknown quality reference: ' + str(reference_id))
            continue
        reference = ROOT / spec[0]
        if not reference.is_file() or digests.get(reference_id) != sha256(reference):
            errors.append('Reader review must identify the actual quality reference: ' + reference_id)
    errors.extend(check_series_review(report, data, project))
    checks = report.get('checks')
    if not isinstance(checks, list):
        return errors + ['Reader-review checks must be a list of six concrete findings']
    seen = set()
    for case in checks:
        if not isinstance(case, dict):
            errors.append('Reader-review finding must be an object')
            continue
        focus = case.get('focus')
        if not isinstance(focus, str) or focus not in FOCUSES:
            errors.append('Unknown reader-review focus')
            continue
        if focus in seen:
            errors.append('Duplicate reader-review focus: ' + focus)
        seen.add(focus)
        if not page_refs(case.get('pages'), len(data.get('pages', []))):
            errors.append(f'{focus}: pages must identify actual current PDF pages')
        ref_id = case.get('reference_id')
        if focus == 'reading_flow':
            if ref_id != 'issue02':
                errors.append('reading_flow: compare the approved Issue02 continuity reference')
            errors.extend(check_transitions(case, data))
        spec = REFERENCE_FILES.get(ref_id) if isinstance(ref_id, str) else None
        if spec is None or not page_refs(case.get('reference_pages'), spec[1]):
            errors.append(f'{focus}: reference_id and reference_pages must identify actual quality-reference pages')
        for key in ('finding', 'action'):
            text = case.get(key)
            if not isinstance(text, str) or not text.strip() or re.search(
                    r'\b(TODO|TBD|placeholder)\b|待填写|待补充', text, re.I):
                errors.append(f'{focus}: write the concrete {key}, not a placeholder')
        if case.get('status') != 'pass':
            errors.append(f'{focus}: unresolved reader-review finding; revise and inspect before delivery')
    missing = set(FOCUSES) - seen
    if missing:
        errors.append('Missing reader-review findings: ' + ', '.join(sorted(missing)))
    return errors


def reading_hints(data):
    """Expose patterns for visual review without imposing illustration/layout quotas."""
    assets = {a.get('id'): a for a in data.get('assets', [])}
    hints = {'teacher_pages': [], 'learning_without_teaching_art': [],
             'learning_with_sentence_blocks': [], 'repeated_story_frames': []}
    frames = defaultdict(list)
    for number, page in enumerate(data.get('pages', []), 1):
        nodes = page.get('elements', [])
        if any(n.get('type') == 'teacher' for n in nodes):
            hints['teacher_pages'].append(number)
        if page.get('kind') == 'learning':
            teaching_art = any(n.get('type') in ('image', 'svg') and
                               assets.get(n.get('asset_id'), {}).get('kind') == 'teaching'
                               for n in nodes)
            if not teaching_art:
                hints['learning_without_teaching_art'].append(number)
            if sum(n.get('type') == 'shape' and n.get('role') == 'diagram' for n in nodes) >= 2:
                hints['learning_with_sentence_blocks'].append(number)
        if page.get('kind') == 'story':
            for n in nodes:
                if n.get('type') == 'image' and assets.get(n.get('asset_id'), {}).get('kind') == 'story':
                    frames[tuple(n.get('bbox', []))].append(number)
    hints['repeated_story_frames'] = [pages for pages in frames.values() if len(pages) > 1]
    return hints
