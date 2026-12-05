"""Check scope records and placement, never infer a learner's grammar knowledge."""
import hashlib
import re
from pathlib import Path

from common import read
from series_quality import text


EDITORIAL_NOTE = re.compile(
    r'\byou can skip (?:this|the) page\b|\bthis page is optional\b|'
    r'\bno writing (?:on this page|today)\b|选读例子|'
    r'这[一]?页.{0,8}(?:可以跳过|不用写|以后再学)|今天.{0,5}(?:可以跳过|不用写)',
    re.I,
)


def check_scope_plan(data):
    errors, optional = [], set()
    scope = data.get('instructional_scope')
    if not isinstance(scope, dict) or not text(scope.get('basic_definition')):
        errors.append('Define instructional_scope.basic_definition against this topic and its prerequisites')
    if not isinstance(scope, dict):
        return errors, optional
    for key in ('in_topic_more_uses', 'not_tested'):
        values = scope.get(key)
        if not isinstance(values, list) or not all(text(v) for v in values):
            errors.append('instructional_scope.' + key + ' must list concrete scope decisions (empty is allowed)')
    previews = scope.get('optional_previews')
    if not isinstance(previews, list):
        errors.append('instructional_scope.optional_previews must be a list (empty is allowed)')
        previews = []
    pages = data.get('pages', [])
    for preview in previews:
        if not isinstance(preview, dict):
            errors.append('Each optional preview needs pages, related topic IDs and content')
            continue
        refs = preview.get('pages')
        topics = preview.get('topic_ids', [preview.get('topic_id')])
        if not isinstance(topics, list) or not topics or not all(isinstance(t, str) and re.fullmatch(r'0[1-9]|[1-5][0-9]|6[0-3]', t) for t in topics):
            errors.append('Optional previews need actual two-digit related topic IDs')
        if not text(preview.get('content')):
            errors.append('State the optional preview meaning instead of only its grammar label')
        if not isinstance(refs, list) or not refs:
            errors.append('Optional preview pages must identify actual pages')
            continue
        for n in refs:
            if type(n) is not int or not 1 <= n <= len(pages):
                errors.append('Optional preview page is outside the current issue')
                continue
            if n in optional:
                errors.append(f'Page {n}: register its optional preview only once')
            optional.add(n)
            page = pages[n-1]
            if page.get('kind') != 'learning' or page.get('category') != 'more':
                errors.append(f'Page {n}: later-topic previews belong only in More uses')
            if page.get('learning_role') != 'optional_preview' or page.get('assessment_required') is not False:
                errors.append(f'Page {n}: mark optional_preview and assessment_required:false internally')
            if any(node.get('task_id') for node in page.get('elements', [])):
                errors.append(f'Page {n}: core tasks cannot depend on an optional preview page')
    for n, page in enumerate(pages, 1):
        if page.get('learning_role') == 'optional_preview' and n not in optional:
            errors.append(f'Page {n}: optional preview is missing from instructional_scope')
        for node in page.get('elements', []):
            visible = '\n'.join(str(node.get(k, '')) for k in ('en', 'cn'))
            if EDITORIAL_NOTE.search(visible):
                errors.append(f'Page {n}: remove student-facing skip/later/no-writing editorial notes')
    for answer in data.get('answers', []):
        if EDITORIAL_NOTE.search('\n'.join(str(answer.get(k, '')) for k in ('en', 'cn'))):
            errors.append('Remove editorial skip/later/no-writing notes from student answers')
    return errors, optional


def check_scope_audit(data, project, pdf=None):
    path = Path(project) / 'scope-audit.json'
    if not path.is_file():
        return ['Missing scope-audit.json: review prerequisites on every actual page and core task']
    try:
        report = read(path)
    except (ValueError, OSError):
        return ['Cannot read scope-audit.json']
    if not isinstance(report, dict):
        return ['scope-audit.json must be an object']
    errors = []
    if report.get('issue_id') != data.get('issue_id'):
        errors.append('Scope audit belongs to another issue')
    digest = report.get('pdf_sha256')
    if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
        errors.append('Scope audit needs the actually reviewed PDF SHA-256')
    elif pdf is not None and digest != hashlib.sha256(Path(pdf).read_bytes()).hexdigest():
        errors.append('Scope audit is stale: review the changed pages before updating its PDF digest')
    _, optional = check_scope_plan(data)
    rows = report.get('pages')
    seen = set()
    if not isinstance(rows, list):
        return errors + ['Scope audit needs one concrete decision for every page']
    for row in rows:
        if not isinstance(row, dict):
            errors.append('Scope audit page decision must be an object')
            continue
        n = row.get('page')
        if type(n) is not int or not 1 <= n <= len(data.get('pages', [])) or n in seen:
            errors.append('Scope audit has an invalid or repeated page')
            continue
        seen.add(n)
        if not text(row.get('role')) or not text(row.get('decision')):
            errors.append(f'Page {n}: record its actual prerequisite decision')
        if type(row.get('optional')) is not bool or row['optional'] != (n in optional):
            errors.append(f'Page {n}: scope audit optional status disagrees with the plan')
    if seen != set(range(1, len(data.get('pages', [])) + 1)):
        errors.append('Scope audit must cover every actual page')
    return errors
