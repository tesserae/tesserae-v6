"""Two rules adopted on 3 December 2026 after the test of Theme Search within one
work (Valerius Maximus): the duplicate filter keys prose windows on the reference
as written, so 4.7.1 and 4.7(ext).1 never collide; and the 30-section (coarse)
windows of a work that has prose windows leave the ranking, as its fine windows
already did."""
from passage_records_helper import install_records  # noqa: E402
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend import passage_index as pi  # noqa: E402
from backend import reader_gateway  # noqa: E402

VM = 'valerius_maximus.facta_et_dicta_memorabilia.part.4'
OTH = 'livy.ab_urbe_condita.part.1'


def _rec(i, work, scale, ref_start, ref_end=None, sub=None):
    r = {'id': i, 'work': work, 'scale': scale, 'language': 'la',
         'ref_start': ref_start, 'ref_end': ref_end or ref_start,
         'desc': {'gist': f'gist of {i}', 'themes': []}}
    if sub is not None:
        r['sub'] = sub
    return r


RECS = [
    _rec('vm:coarse:0', VM, 'coarse', 'v. max. 4.7.pr.1', 'v. max. 4.7(ext).2'),
    _rec('vm:fine:0', VM, 'fine', 'v. max. 4.7.1', 'v. max. 4.7.2'),
    _rec('vm:prose:0', VM, 'prose', 'v. max. 4.7.1'),
    _rec('vm:prose:1', VM, 'prose', 'v. max. 4.7(ext).1'),
    _rec('vm:prose:2', VM, 'prose', 'v. max. 4.7.2'),
    _rec('vm:prose:3', VM, 'prose', 'v. max. 4.7(ext).2'),
    _rec('liv:fine:0', OTH, 'fine', 'Liv. 1.1', 'Liv. 1.9'),
    _rec('liv:coarse:0', OTH, 'coarse', 'Liv. 1.1', 'Liv. 1.30'),
]


def _install(monkeypatch, scores):
    install_records(monkeypatch, pi, RECS)
    works, shadowed = pi._compute_prose_sets()
    by = {}
    for i, r in enumerate(RECS):
        by.setdefault(pi._norm_work(r['work']), []).append(i)
    monkeypatch.setattr(pi, '_ids', [r['id'] for r in RECS])
    monkeypatch.setattr(pi, '_emb', np.eye(len(RECS), dtype=np.float32))
    monkeypatch.setattr(pi, '_by_work', by)
    monkeypatch.setattr(pi, '_by_language', {'la': np.arange(len(RECS))})
    monkeypatch.setattr(pi, '_undescribed', set())
    monkeypatch.setattr(pi, '_prose_works', works)
    monkeypatch.setattr(pi, '_shadowed', shadowed)
    monkeypatch.setattr(pi, '_ensure_loaded', lambda: None)
    monkeypatch.setitem(pi._state, 'ok', True)
    monkeypatch.setattr(pi, 'embed_query', lambda text: np.zeros(len(RECS), dtype=np.float32))
    monkeypatch.setattr(pi, '_score_all', lambda q: np.array(scores, dtype=np.float64))
    monkeypatch.setattr(pi, '_lexical_boost', lambda q, s: 0)
    monkeypatch.setattr(pi, 'held_languages', lambda: set())
    monkeypatch.setattr(pi, '_dating', lambda w, lang: {})
    monkeypatch.setattr(pi, '_naming', lambda w: {})


def test_coarse_windows_of_a_prose_work_are_shadowed_and_other_works_keep_theirs(monkeypatch):
    install_records(monkeypatch, pi, RECS)
    works, shadowed = pi._compute_prose_sets()
    assert works == {VM}
    assert shadowed == {0, 1}          # the coarse and the fine window of Valerius, nothing of Livy


def test_roman_and_foreign_examples_with_the_same_numbers_are_both_returned(monkeypatch):
    # The four prose pieces score highest; the coarse window scores highest of
    # all and must still not appear.
    _install(monkeypatch, [0.99, 0.10, 0.90, 0.89, 0.88, 0.87, 0.10, 0.10])
    out = pi.find_by_text('examples of moderation', limit=10, only_works={VM})
    ids = [r['id'] for r in out['results']]
    assert ids == ['vm:prose:0', 'vm:prose:1', 'vm:prose:2', 'vm:prose:3']


def test_the_same_piece_twice_is_still_one_result(monkeypatch):
    recs = RECS + [_rec('vm:prose:dup', VM, 'prose', 'v. max. 4.7.1')]
    monkeypatch.setattr(sys.modules[__name__], 'RECS', recs)
    _install(monkeypatch, [0.10, 0.10, 0.90, 0.10, 0.10, 0.10, 0.10, 0.10, 0.89])
    out = pi.find_by_text('x', limit=10, only_works={VM})
    assert [r['id'] for r in out['results']] == ['vm:prose:0']


class _FakeGateway:
    model = 'fake'

    def __init__(self, answers):
        self.answers = answers
        self.asked = []

    def ask(self, system, user, max_tokens=8):
        self.asked.append(user)
        for key, ans in self.answers.items():
            if key in user:
                return ans
        return None


def test_gateway_reader_reorders_by_score_with_similarity_as_tiebreak_and_unscored_last():
    reader_gateway.clear_cache()
    results = [{'id': 'a', 'score': 0.9, 'ref_start': 'r1', 'ref_end': 'r1', 'strong': True},
               {'id': 'b', 'score': 0.8, 'ref_start': 'r2', 'ref_end': 'r2', 'strong': False},
               {'id': 'c', 'score': 0.7, 'ref_start': 'r3', 'ref_end': 'r3', 'strong': False},
               {'id': 'd', 'score': 0.6, 'ref_start': 'r4', 'ref_end': 'r4', 'strong': False}]
    texts = {'a': 'text a', 'b': 'text b', 'c': 'text c', 'd': 'text d'}
    g = _FakeGateway({'text a': '2', 'text b': '9', 'text c': '9', 'text d': 'no number here'})
    out, meta = reader_gateway.apply('q', results, texts=texts, gateway=g)
    assert [r['id'] for r in out] == ['b', 'c', 'a', 'd']
    assert meta['applied'] is True and meta['unscored'] == 1
    # The strong mark stays with 'a', the passage that earned it from the index
    # score, after the reader puts it third (owner's decision of 2026-12-29).
    assert [r.get('strong') for r in out] == [False, False, True, False]
    # the second call for the same query comes from the cache
    g.asked.clear()
    reader_gateway.apply('q', [dict(r) for r in results], texts=texts, gateway=g)
    assert g.asked == [t for t in g.asked if 'text d' in t]


def test_gateway_reader_leaves_the_list_alone_when_nothing_is_scored():
    reader_gateway.clear_cache()
    results = [{'id': 'a', 'score': 0.9}, {'id': 'b', 'score': 0.8}]
    out, meta = reader_gateway.apply('q', results, texts={'a': 'x', 'b': 'y'}, gateway=_FakeGateway({}))
    assert [r['id'] for r in out] == ['a', 'b'] and meta['applied'] is False
