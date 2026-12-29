"""The "Without" field of Theme Search: terms a user names drop the passages
whose descriptions carry them, after ranking, with the word index's stemming."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend import theme_without as tw  # noqa: E402


def _r(i, gist, themes=()):
    return {'id': f'w{i}', 'gist': gist, 'themes': list(themes), 'score': 0.9 - i / 100}


def test_parse_terms_splits_on_commas_and_trims():
    assert tw.parse_terms(' Trajan ,wife,, Mark  Antony ,trajan') == ['Trajan', 'wife', 'Mark Antony']
    assert tw.parse_terms('') == []
    assert tw.parse_terms(None) == []
    assert len(tw.parse_terms(','.join(str(i) for i in range(30)))) == tw.MAX_TERMS


def test_variants_cover_the_plurals_the_stemmer_keeps_apart():
    assert tw.variants('wife') == ['wife', 'wives']
    assert tw.variants('wolf') == ['wolf', 'wolves']
    assert tw.variants('wives') == ['wives', 'wif', 'wife']
    assert tw.variants('Trajan') == ['Trajan']


def test_a_term_drops_passages_by_stem_as_the_word_index_does():
    results = [_r(1, "Pliny writes to his wife Calpurnia."),
               _r(2, "A letter on the wives of the senators."),
               _r(3, "Pliny asks Trajan about the canal.", themes=['engineering']),
               _r(4, "A storm at sea.")]
    kept, dropped = tw.apply(results, ['wife'], text_of=lambda r: ' '.join([r['gist'], ' '.join(r['themes'])]))
    assert [r['id'] for r in kept] == ['w3', 'w4'] and dropped == 2
    kept, dropped = tw.apply(results, ['Trajan', 'storm'], text_of=lambda r: r['gist'])
    assert [r['id'] for r in kept] == ['w1', 'w2'] and dropped == 2
    # the stemmer's own work: teach drops teaching, emperor drops emperors
    more = [_r(5, 'A teacher teaching the pupil.'), _r(6, 'The emperors die.'), _r(7, 'A storm.')]
    kept, dropped = tw.apply(more, ['teach', 'emperor'], text_of=lambda r: r['gist'])
    assert [r['id'] for r in kept] == ['w7'] and dropped == 2


def test_theme_labels_count_and_a_phrase_matches_as_a_phrase():
    results = [_r(1, "A speech.", themes=['canal building']),
               _r(2, "A canal is dug.", themes=[])]
    text = lambda r: ' '.join([r['gist'], ' '.join(r['themes'])])  # noqa: E731
    kept, dropped = tw.apply(results, ['canal building'], text_of=text)
    assert [r['id'] for r in kept] == ['w2'] and dropped == 1


def test_an_empty_field_changes_nothing():
    results = [_r(1, 'a'), _r(2, 'b')]
    assert tw.apply(results, []) == (results, 0)
    assert tw.apply([], ['x']) == ([], 0)


def test_pairs_drop_when_either_side_carries_the_term():
    pairs = [{'a': {'gist': 'Aeneas lands.'}, 'b': {'gist': 'Caesar lands.'}},
             {'a': {'gist': 'A storm.'}, 'b': {'gist': 'Another storm.'}}]
    kept, dropped = tw.apply_pairs(pairs, ['Caesar'], text_of=lambda r: r.get('gist', ''))
    assert len(kept) == 1 and dropped == 1 and kept[0]['a']['gist'] == 'A storm.'


def test_plain_matching_stands_in_without_fts(monkeypatch):
    def boom(texts, terms):
        raise tw.sqlite3.OperationalError('no such module: fts5')
    monkeypatch.setattr(tw, '_fts_matches', boom)
    assert tw.matching_indices(['the wife of Pliny', 'wives', 'husband'], ['wife']) == {0, 1}


def test_window_text_reads_the_fields_the_result_carries():
    t = tw.window_text({'id': None, 'gist': 'A letter.', 'themes': ['friendship', 'advice']})
    assert t == 'A letter. friendship advice'


def test_theme_search_route_applies_the_field_after_ranking(monkeypatch):
    """The route drops the matching passages from the page it returns and
    reports the count; the rest of the response is the search's own."""
    from backend.app import app
    from backend import passage_index as pi
    results = [_r(1, 'Pliny writes to his wife Calpurnia.'),
               _r(2, 'Pliny asks Trajan about the canal at Nicomedia.'),
               _r(3, 'A letter to Trajan on the Christians.'),
               _r(4, 'A storm at sea.')]
    for r in results:
        r['strong'] = r['id'] == 'w1'

    def fake_find(q, limit=25, offset=0, languages=None, scale=None, **kw):
        return {'query': q, 'results': [dict(x) for x in results], 'strong_matches': 1,
                'confidence': {'level': 'moderate'}, 'note': 'n'}
    monkeypatch.setattr(pi, 'find_by_text', fake_find)
    monkeypatch.setattr(pi, 'index_version', lambda: 'test')
    monkeypatch.setattr(tw, 'window_text', lambda r: r.get('gist', ''))
    monkeypatch.delenv('THEME_READER_URL', raising=False)
    with app.test_client() as c:
        d = c.get('/api/passages/theme-search?q=wife&without=Trajan,storm').get_json()
        assert [r['id'] for r in d['results']] == ['w1']
        assert d['without'] == {'terms': ['Trajan', 'storm'], 'dropped': 3}
        assert d['strong_matches'] == 1 and d['confidence']['level'] == 'moderate'
        plain = c.get('/api/passages/theme-search?q=wife').get_json()
        assert len(plain['results']) == 4 and 'without' not in plain
