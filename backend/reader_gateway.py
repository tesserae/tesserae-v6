"""The reading step for a Theme Search restricted to ONE work: the university
gateway's language model scores each passage the ranking hands over, 0 to 10,
against the question, and the list is re-ordered by that score with the
similarity score as the tiebreak.

Why a second reading model. The shipped reader (reader_rerank, a small model
trained on a judge's scores) tells a passage about a subject from one that is
not, which is the work it has across the corpus. Within one work every window is
about the work's subject, and the question is which chapter: there the small
model could not tell a scene from its reverse (arming from stripping, restraint
from severity), and the gateway model could. Measured on the 56 development
chapters of Valerius Maximus on 2 December 2026 (research notes of that date):
first-ten results from the chapter named 120 to 180 of 560. Adopted by N.C. on
3 December 2026 for searches restricted to one work only.

Behavior on failure is the shipped reader's: when the gateway is not configured
or does not answer, the list is returned unchanged and the response says the
reader was not applied, so the user sees the similarity order and no error.
Never raises.
"""
import logging
import os
import re
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

MODEL_ID = os.environ.get('THEME_GATEWAY_READER_MODEL', 'Qwen/Qwen3.8-27B-FP8')
THREADS = int(os.environ.get('THEME_GATEWAY_READER_THREADS', '6'))
TIMEOUT = float(os.environ.get('THEME_GATEWAY_READER_TIMEOUT', '60'))
TEXT_CHARS = 3000          # of the passage's source text, as in the measurement
SYSTEM = ("You are the reading step of a search over ancient and later literature. Given a question a scholar typed and one passage "
          "in its original language, answer with one integer from 0 to 10: 10 means the passage is exactly what the question asks for, "
          "5 means it touches the subject without being an instance of it, 0 means it is unrelated or is the reverse of what was asked "
          "(for example armor taken off when the question asks for armor put on, or severity when it asks for restraint). Answer with the integer only.")

_CACHE = OrderedDict()     # (query, window id) -> score
_CACHE_MAX = 20000
_CACHE_LOCK = threading.Lock()
_GATEWAY = None
_GATEWAY_LOCK = threading.Lock()


def configured():
    """True when the gateway address and key are set (the production .env sets both)."""
    return bool(os.environ.get('TESSERAE_LLM_URL') and os.environ.get('TESSERAE_LLM_API_KEY'))


def _gateway():
    global _GATEWAY
    with _GATEWAY_LOCK:
        if _GATEWAY is None:
            from backend import entity_gateway
            url, key = entity_gateway.load_config()
            # One try per passage: a search is waiting. The gateway's own client
            # retries on a rate limit with long sleeps, which a web request
            # cannot afford, so retries are off and a failed passage is simply
            # unscored (it sorts after every scored one).
            _GATEWAY = entity_gateway.Gateway(url, key, model=MODEL_ID, timeout=TIMEOUT, retries=0,
                                              sleep_fn=lambda s: None)
        return _GATEWAY


def _cache_get(query, ids):
    with _CACHE_LOCK:
        return {i: _CACHE[(query, i)] for i in ids if (query, i) in _CACHE}


def _cache_put(query, scores):
    with _CACHE_LOCK:
        for i, s in scores.items():
            _CACHE[(query, i)] = s
        while len(_CACHE) > _CACHE_MAX:
            _CACHE.popitem(last=False)


def clear_cache():
    with _CACHE_LOCK:
        _CACHE.clear()


def score_passages(query, passages, gateway=None, threads=None):
    """{window id: integer score or None} for passages [{id, text, ref_start, ref_end}],
    asked of the gateway `threads` at a time."""
    g = gateway or _gateway()

    def one(p):
        user = f"Question: {query}\n\nPassage ({p.get('ref_start')} to {p.get('ref_end')}):\n{(p.get('text') or '')[:TEXT_CHARS]}"
        ans = g.ask(SYSTEM, user, max_tokens=8)
        m = re.search(r'\d+', ans or '')
        return p['id'], (int(m.group(0)) if m else None)

    out = {}
    with ThreadPoolExecutor(threads or THREADS) as ex:
        for wid, s in ex.map(one, passages):
            out[wid] = s
    return out


def apply(query, results, texts=None, gateway=None):
    """Re-order `results` (already in similarity order, all of them) by the
    gateway model's score. Returns (results, meta) like reader_rerank.apply:
    unchanged list and {'applied': False} on any failure."""
    if not results:
        return results, {'applied': False}
    if gateway is None and not configured():
        return results, {'applied': False, 'reason': 'gateway not configured'}
    t0 = time.time()
    try:
        ids = [r.get('id') for r in results]
        scores = _cache_get(query, ids)
        todo = [r for r in results if r.get('id') not in scores]
        if todo:
            if texts is None:
                from backend import window_texts
                texts = window_texts.texts_for([r.get('id') for r in todo])
            passages = [{'id': r.get('id'), 'text': texts.get(r.get('id'), ''),
                         'ref_start': r.get('ref_start'), 'ref_end': r.get('ref_end')} for r in todo]
            fresh = score_passages(query, passages, gateway=gateway)
            got = {k: v for k, v in fresh.items() if v is not None}
            if not got:
                return results, {'applied': False, 'reason': 'gateway gave no score'}
            _cache_put(query, got)
            scores.update(got)
    except Exception as e:  # noqa: BLE001  a search is waiting; never raise
        logger.warning('[GATEWAY READER] not applied: %s: %s', type(e).__name__, e)
        return results, {'applied': False, 'reason': f'{type(e).__name__}: {e}'}
    ms = int((time.time() - t0) * 1000)
    unscored = 0
    for r in results:
        s = scores.get(r.get('id'))
        if s is None:
            unscored += 1
        else:
            r['reader_score'] = float(s)

    def sort_key(r):
        s = r.get('reader_score')
        return (-(s if s is not None else -1.0), -(r.get('score') or 0.0))

    out = sorted(results, key=sort_key)
    # As in reader_rerank.apply: keep the band's count of strong results and
    # give the marks to the head of the new order.
    if any('strong' in r for r in out):
        n_strong = sum(1 for r in out if r.get('strong') is True)
        for i, r in enumerate(out):
            if 'strong' in r:
                r['strong'] = i < n_strong
    meta = {'applied': True, 'k': len(out), 'ms': ms, 'model': MODEL_ID, 'kind': 'gateway', 'unscored': unscored}
    return out, meta
