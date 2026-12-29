"""The "Without" field of Theme Search: passages a user does not want.

A user who knows the material can name what to leave out ("Trajan", "wife"),
and the page drops every passage whose description, theme labels, named
participants, setting or indexed names carry one of the terms. The exclusion
runs AFTER ranking, on the page of results about to be returned, so the
confidence rating, the scores and the strong marks are the ones the search
would have had without the field, and the page says how many it dropped. An
empty field changes nothing.

Matching is the word index's: SQLite FTS5 with the porter tokenizer, the same
tokenizer scripts/build_desc_fts.py uses, so "teach" also drops "teaching" and
"emperor" drops "emperors". The porter stemmer keeps "wife" and "wives" apart
(wife, wive), so a term ending in f or fe is also tried with -ves and one
ending in -ves with -f and -fe. A term of several words is matched as a phrase.
Should FTS5 be missing from the SQLite build, a whole-word match without
stemming stands in, so the field still works.

Added 29 December 2026 from a user's remark that Theme Search serves one who
knows how to exclude irrelevant material (remedy (e) of the assessment of 28
December).
"""
import logging
import re
import sqlite3

logger = logging.getLogger(__name__)

MAX_TERMS = 10
MAX_TERM_LENGTH = 60


def parse_terms(raw):
    """The typed field as a list of terms: split on commas, trimmed, emptied of
    duplicates, at most MAX_TERMS of at most MAX_TERM_LENGTH characters."""
    out = []
    for piece in (raw or '').split(','):
        t = ' '.join(piece.split())[:MAX_TERM_LENGTH]
        if t and t.lower() not in {x.lower() for x in out}:
            out.append(t)
        if len(out) >= MAX_TERMS:
            break
    return out


def variants(term):
    """The term and its f/fe to ves forms, for the plurals the stemmer misses."""
    out = [term]
    low = term.lower()
    if low.endswith('fe'):
        out.append(term[:-2] + 'ves')
    elif low.endswith('f'):
        out.append(term[:-1] + 'ves')
    elif low.endswith('ves') and len(term) > 4:
        out += [term[:-3] + 'f', term[:-3] + 'fe']
    return out


def _flat(v):
    if v is None:
        return ''
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        return ' '.join(_flat(x) for x in v.values())
    if isinstance(v, (list, tuple, set)):
        return ' '.join(_flat(x) for x in v)
    return str(v)


def window_text(result):
    """Everything of a result the field reads: the gist and theme labels the
    result carries, the description's participants, setting and action steps
    from the index record, and the names the name index holds for the window."""
    parts = [_flat(result.get('gist')), _flat(result.get('themes'))]
    wid = result.get('id')
    if wid:
        try:
            from backend import passage_index as pi
            row = pi._row_of(wid)
            if row is not None:
                d = (pi._record(row) or {}).get('desc') or {}
                parts += [_flat(d.get('participants')), _flat(d.get('setting')),
                          _flat(d.get('action_steps'))]
            conn = pi._ensure_names_loaded()
            if conn is not None:
                parts.append(' '.join(
                    r[0] for r in conn.execute(
                        'SELECT form FROM window_names WHERE id=?', (wid,)).fetchall() if r[0]))
        except Exception as e:  # noqa: BLE001  the field never breaks a search
            logger.debug('[WITHOUT] record lookup failed for %s: %s', wid, e)
    return ' '.join(p for p in parts if p)


def _fts_matches(texts, terms):
    """Indices of texts that carry any term, by the word index's tokenizer."""
    conn = sqlite3.connect(':memory:')
    try:
        conn.execute("CREATE VIRTUAL TABLE t USING fts5(x, tokenize='porter unicode61')")
        conn.executemany('INSERT INTO t(rowid, x) VALUES (?, ?)',
                         [(i, texts[i] or '') for i in range(len(texts))])
        hit = set()
        for term in terms:
            for v in variants(term):
                phrase = '"' + v.replace('"', '""') + '"'
                try:
                    rows = conn.execute('SELECT rowid FROM t WHERE t MATCH ?', (phrase,)).fetchall()
                except sqlite3.OperationalError:
                    continue
                hit.update(r[0] for r in rows)
        return hit
    finally:
        conn.close()


def _plain_matches(texts, terms):
    hit = set()
    for term in (v for t in terms for v in variants(t)):
        pat = re.compile(r'(?<!\w)' + re.escape(term) + r'(?!\w)', re.IGNORECASE)
        for i, text in enumerate(texts):
            if pat.search(text or ''):
                hit.add(i)
    return hit


def matching_indices(texts, terms):
    if not terms or not texts:
        return set()
    try:
        return _fts_matches(texts, terms)
    except sqlite3.OperationalError as e:
        logger.warning('[WITHOUT] FTS5 unavailable (%s); whole-word matching used', e)
        return _plain_matches(texts, terms)


def apply(results, terms, text_of=window_text):
    """(kept results, number dropped). Order is kept."""
    results = list(results or [])
    if not terms or not results:
        return results, 0
    drop = matching_indices([text_of(r) for r in results], terms)
    kept = [r for i, r in enumerate(results) if i not in drop]
    return kept, len(results) - len(kept)


def apply_pairs(pairs, terms, text_of=window_text):
    """A pair is dropped when either of its two passages carries a term."""
    pairs = list(pairs or [])
    if not terms or not pairs:
        return pairs, 0
    texts = [' '.join((text_of(p.get('a') or {}), text_of(p.get('b') or {}))) for p in pairs]
    drop = matching_indices(texts, terms)
    kept = [p for i, p in enumerate(pairs) if i not in drop]
    return kept, len(pairs) - len(kept)
