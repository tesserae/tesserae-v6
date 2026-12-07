"""The files a text request becomes, built for the pull request that adds the text.

A text that arrives through the site's request form is reviewed in the admin
panel. Approving it used to write the .tess file into the live texts folder and
run four of the twenty-eight steps of docs/DATA_OPERATIONS.md ("Adding a text:
the standard procedure"), so the live site held texts the repository did not,
four records changed outside any commit, and most stores were never filled
(3 December 2026, Vida's Christias). Approval now produces the files the
procedure's Stage B asks for and writes nothing to the server:

- the .tess file, with one tag per line of text,
- the credit row for backend/text_sources.json,
- the author's date and era for backend/author_dates.json,
- the provenance entry for backend/text_provenance.json,
- an empty description entry for data/text_descriptions.json.

The admin downloads them, opens the pull request, and the procedure runs on the
server after the merge. This module is pure: it reads nothing and writes
nothing, so it can be tested on its own.
"""
from datetime import date

from backend.utils import normalize_author_date_key

PROCEDURE = 'docs/DATA_OPERATIONS.md, "Adding a text: the standard procedure", Stage B (steps 4 to 10)'


def safe_name(value):
    """Lower-case file-name form of an author or title: letters, digits, dot, dash and underscore."""
    return ''.join(c if c.isalnum() or c in '._-' else '_' for c in (value or '').lower())


def tess_lines(content, author_key, work_key):
    """The lines of the .tess file.

    A line that already carries a tag (it starts with '<' and contains '>') is
    kept as it is. Every other line of text gets the next number in sequence.
    Blank lines are dropped before numbering, so a text pasted with a blank line
    between verses is numbered 1, 2, 3 and not 1, 3, 5, which is what the old
    route produced (it numbered the blanks too and then dropped them).
    """
    out = []
    n = 0
    for raw in (content or '').split('\n'):
        line = raw.strip()
        if not line:
            continue
        if line.startswith('<') and '>' in line:
            out.append(line)
            continue
        n += 1
        out.append(f'<{author_key}.{work_key}.{n}> {line}')
    return out


def build(fields, content):
    """Build the bundle from a request's fields (a dict of the text_requests columns) and its text.

    `fields` carries author, work, language, official_author, official_work,
    approved_filename, author_era, author_year, e_source, e_source_url,
    print_source, added_by, text_date and notes; any may be missing or None.
    Returns a dict ready to be sent as JSON. Raises ValueError when the text is
    empty or the author or title is missing.
    """
    author = (fields.get('official_author') or fields.get('author') or '').strip()
    work = (fields.get('official_work') or fields.get('work') or '').strip()
    language = fields.get('language') or ''
    if not author or not work:
        raise ValueError('The request needs an author and a title before its files can be prepared')
    if not (content or '').strip():
        raise ValueError('No text content provided')

    author_key = safe_name(author)
    work_key = safe_name(work)
    approved = (fields.get('approved_filename') or '').strip()
    if approved.endswith('.tess') and len(approved) > 5:
        filename = approved
    else:
        filename = f'{author_key}.{work_key}.tess'
    text_id = filename[:-5]

    lines = tess_lines(content, author_key, work_key)
    if not lines:
        raise ValueError('No text content provided')

    credit_row = {
        'author': author,
        'work': work,
        'e_source': fields.get('e_source') or '',
        'e_source_url': fields.get('e_source_url') or '',
        'print_source': fields.get('print_source') or '',
        'added_by': fields.get('added_by') or '',
        'license': '',
    }

    era = fields.get('author_era') or ''
    year = fields.get('author_year')
    date_key = normalize_author_date_key(author_key)
    author_dates = None
    if era or year is not None:
        author_dates = {language: {date_key: {
            'year': int(year) if year is not None else None,
            'era': era or 'Unknown',
            'note': '',
        }}}

    provenance = {text_id: {
        'source': 'user_submission',
        'original_id': None,
        'author': author,
        'title': work,
        'date_added': date.today().isoformat(),
        'language': language,
    }}

    return {
        'filename': filename,
        'text_id': text_id,
        'language': language,
        'author': author,
        'work': work,
        'lines': len(lines),
        'tess': '\n'.join(lines) + '\n',
        'records': {
            'text_sources': credit_row,
            'author_dates': author_dates,
            'text_provenance': provenance,
            'text_descriptions': {language: {text_id: ''}},
        },
        'procedure': PROCEDURE,
        'next_steps': [
            f'Save the .tess file as texts/{language}/{filename} on a branch of the repository '
            'and validate it with scripts/corpus/validate_tess.py.',
            'Add the credit row to backend/text_sources.json, with the license of the source filled in.',
            'Add the author date and era to backend/author_dates.json unless the author already has an entry.',
            'Add the provenance entry to backend/text_provenance.json under "texts".',
            'Write two or three plain sentences on the text for data/text_descriptions.json '
            'under the language and the text id.',
            'Open the pull request. After it merges, the standard procedure runs on the server '
            'and the text is live when scripts/corpus/verify_text_coverage.py exits 0 for it. '
            'Then mark the request completed.',
        ],
    }
