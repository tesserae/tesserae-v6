"""Reader-at-top: re-rank Theme Search's top results with the trained free
reader model, over HTTP to services/reader_server.py.

Disabled unless THEME_READER_URL is set (see backend/reader_client.py).
When disabled, or when the reader call fails for any reason, this hands
results back exactly as it received them: Theme Search's response shape
never changes on failure, only on a successful re-rank.

Ordering (R1, chosen in evaluation/theme_benchmark/reader_at_top/rerank.py):
sort the top K by reader score descending, index score as the tiebreak.
Results past K keep the order find_by_text already gave them.
"""
import os
import threading
import time
from collections import OrderedDict

from backend import reader_client
from backend import translations
from backend import window_texts
from backend.logging_config import get_logger

logger = get_logger('reader_rerank')

# Rows the reader re-scores: the whole composed list (about 100 works x 3
# windows) since 2026-09-20, not its first hundred rows. Measured on the
# 16-query benchmark: precision neutral (0.444 against 0.453 at 100), and a
# work whose rows sit past the first hundred can now reach the page: the
# Odyssey's recognitions on "a wife or child recognizes someone long
# thought dead or lost" were at rows 146 to 148 and landed at row 15 once
# the reader saw them. About 9 s a query instead of 4 s, trading latency to
# give the reader all 300 composed rows. The reader service accepts up to 400.
DEFAULT_K = int(os.environ.get('THEME_READER_K', '300'))
# Named in the reproducible citation so a re-ranked search can be re-run
# the same way; change it when the checkpoint changes.
MODEL_ID = os.environ.get('THEME_READER_MODEL', 'minilm-distill-2026-09-17')


def build_passage_text(gist, translation, text):
    """[gist] + [translation if present] + [original text], in that order.

    Copied from evaluation/theme_benchmark/distill_train/common.py
    (build_passage_text): the reader was trained on inputs joined in exactly
    this order, so truncation to 512 tokens at score time trims the
    original-language text last and leaves the gist and translation intact.
    """
    parts = []
    gist = (gist or '').strip()
    if gist:
        parts.append(gist)
    translation = (translation or '').strip()
    if translation:
        parts.append(translation)
    text = (text or '').strip()
    if text:
        parts.append(text)
    return '\n\n'.join(parts)


def _translation_for(result):
    """The aligned public-domain translation for a result, or ''.

    Training used a one-time machine translation of every passage
    (evaluation/theme_benchmark/distill/translate.py); that is a paid call
    and cannot run in the live request path (CLAUDE.md: no recurring paid
    API calls). At serving time this uses the same aligned-translation
    lookup the Reader's Translation tab already uses, which covers about
    30 percent of Greek and 18 percent of Latin -- most passages simply
    have no translation part, the same as at training time for the texts
    the teacher had to read cold.
    """
    try:
        info = translations.for_passage(
            result.get('work'), [result.get('ref_start'), result.get('ref_end')])
    except Exception:  # noqa: BLE001 - a missing/malformed translation must not break the rerank
        return ''
    if not info or not info.get('available'):
        return ''
    return info.get('text') or ''


def _reader_texts(results):
    """{id: reader text} for a list of Theme Search result dicts."""
    ids = [r.get('id') for r in results if r.get('id')]
    texts_by_id = window_texts.texts_for(ids)
    out = {}
    for r in results:
        wid = r.get('id')
        out[wid] = build_passage_text(
            r.get('gist'), _translation_for(r), texts_by_id.get(wid, ''))
    return out


# Scores the reader has already given, by (query, window id). The reader is a
# fixed model reading fixed text, so asking again returns the same number; a
# second page, a refresh or a repeated search then sends it only the windows it
# has not seen for that query (usually none). The entries are kept per worker,
# for six hours at most, and the whole cache is dropped when the passage texts
# file, the reader address or the model name changes.
_SCORE_CACHE = OrderedDict()   # (query, id) -> (time, score)
_SCORE_CACHE_MAX = 60000       # about 200 searches of 300 rows
_SCORE_CACHE_TTL = 6 * 3600.0
_score_cache_stamp = None
_score_cache_lock = threading.Lock()


def _cache_stamp():
    try:
        st = os.stat(window_texts.DB)
        file_part = (st.st_mtime_ns, st.st_size)
    except OSError:
        file_part = None
    return (file_part, MODEL_ID, os.environ.get('THEME_READER_URL'))


def clear_score_cache():
    """Forget every cached score (tests, and anything that changes the texts)."""
    with _score_cache_lock:
        _SCORE_CACHE.clear()


def _cache_get(query, ids):
    """{id: score} for the ids already scored for this query."""
    global _score_cache_stamp
    now = time.monotonic()
    out = {}
    with _score_cache_lock:
        stamp = _cache_stamp()
        if stamp != _score_cache_stamp:
            _SCORE_CACHE.clear()
            _score_cache_stamp = stamp
        for wid in ids:
            hit = _SCORE_CACHE.get((query, wid))
            if hit is not None and now - hit[0] < _SCORE_CACHE_TTL:
                out[wid] = hit[1]
    return out


def _cache_put(query, scores):
    now = time.monotonic()
    with _score_cache_lock:
        for wid, sc in scores.items():
            _SCORE_CACHE[(query, wid)] = (now, sc)
            _SCORE_CACHE.move_to_end((query, wid))
        while len(_SCORE_CACHE) > _SCORE_CACHE_MAX:
            _SCORE_CACHE.popitem(last=False)


def apply(query, results, k=None, timeout=None):
    """Re-rank the top `k` of `results` by reader score, index score as the
    tiebreak. `results` is assumed already sorted by index score.

    Returns (results, meta). On any failure (disabled, unreachable, no
    results) returns the ORIGINAL list unchanged and meta {'applied': False}.
    On success returns a new list (re-ordered head + untouched tail) and
    meta {'applied': True, 'k': k, 'ms': elapsed, 'model': MODEL_ID}. Never raises.
    """
    k = DEFAULT_K if k is None else k
    if timeout is None:
        # The reader scores about 50 passages a second on this machine (100
        # rows 2.1 s, 300 rows 6.2 s measured 2026-09-20). A fixed 6 s cut
        # the 300-row call off just before it answered, so every Theme
        # Search ran without the reader for nine minutes after the depth
        # change; the client's timeout now grows with the rows sent.
        timeout = max(6.0, 0.04 * k)
    if not results:
        return results, {'applied': False}

    head = results[:k]
    tail = results[k:]

    t0 = time.time()
    scores = _cache_get(query, [r.get('id') for r in head])
    todo = [r for r in head if r.get('id') not in scores]
    if todo:
        texts = _reader_texts(todo)
        passages = [{'id': r.get('id'), 'text': texts.get(r.get('id'), '')} for r in todo]
        fresh = reader_client.score(query, passages, timeout=timeout)
        if fresh is None:
            return results, {'applied': False}
        _cache_put(query, fresh)
        scores.update(fresh)
    ms = int((time.time() - t0) * 1000)

    missing = [r.get('id') for r in head if r.get('id') not in scores]
    if missing:
        logger.warning('[READER] %d of %d passages came back with no score',
                       len(missing), len(head))

    for r in head:
        s = scores.get(r.get('id'))
        if s is not None:
            r['reader_score'] = float(s)

    def sort_key(r):
        reader_score = r.get('reader_score')
        reader_score = reader_score if reader_score is not None else -1.0
        return (-reader_score, -(r.get('score') or 0.0))

    head_sorted = sorted(head, key=sort_key)
    out = head_sorted + tail
    # The strong marks were set before this re-order, from the index score
    # against the band, and they stay with the passages that earned them, so
    # a marked result can stand below unmarked ones in the list the reader
    # orders. From 2026-10-18 to 2026-12-29 the marks were handed to the head
    # of the reader's order instead (the Hamlet soliloquy marked strong at
    # place six), which put a mark on whatever the reader ranked high: the
    # canal letter in a search for Pliny's wife carried a mark earned by
    # another letter (a user's report of 28 December 2026, owner's decision
    # of 29 December).
    return out, {'applied': True, 'k': k, 'ms': ms, 'model': MODEL_ID}
