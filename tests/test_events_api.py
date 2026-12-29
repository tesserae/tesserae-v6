"""The Events API (backend/blueprints/events.py) against a small database built
from sample dossiers by scripts/events/load_dossiers_sqlite.py."""
import os
import subprocess
import sys

import pytest

from backend.blueprints import events as E

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(ROOT, 'tests', 'fixtures', 'events')


@pytest.fixture(scope='module')
def db(tmp_path_factory):
    out = str(tmp_path_factory.mktemp('events') / 'dossiers.sqlite')
    subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'events', 'load_dossiers_sqlite.py'),
                    '--dossiers', FIX, '--out', out], check=True)
    return out


@pytest.fixture
def client(db, monkeypatch):
    monkeypatch.setenv('TESSERAE_EVENTS_DB', db)
    from backend.app import app
    app.config['TESTING'] = True
    return app.test_client()


def test_list_all(client):
    d = client.get('/api/events?sort=date').get_json()
    assert d['available'] and d['total'] == 4 and d['total_all'] == 4
    assert d['sort'] == 'date' and d['show'] == 'evidence'
    assert [e['id'] for e in d['events']][0] == 'Q' + d['events'][0]['id'][1:]
    dates = [e['date_start'] for e in d['events']]
    assert dates == sorted(dates)
    assert 'battle' in d['types'] or d['types']
    assert d['type_counts'] and sum(d['type_counts'].values()) == 4
    assert -5 in d['centuries'] and -1 in d['centuries']


def test_default_order_is_most_evidence_first(client):
    """The default list puts the events with the most passages and documents
    first, ties broken by date; `sort=date` is the chronological order."""
    d = client.get('/api/events').get_json()
    assert d['sort'] == 'evidence'
    keys = [(-(e['n_passages'] + e['n_documents']), -e['n_passages'], e['date_start']) for e in d['events']]
    assert keys == sorted(keys)
    assert d['events'][0]['n_passages'] + d['events'][0]['n_documents'] >= \
        d['events'][-1]['n_passages'] + d['events'][-1]['n_documents']


def test_events_without_evidence_hidden_unless_show_all(client, db):
    """An event with no passage and no document is left out of the default
    list and counted in total_all; show=all brings it back. An item with only
    its Q-number for a label is never listed."""
    import sqlite3
    c = sqlite3.connect(db)
    c.execute("INSERT INTO events (id, label, type, date_start, date_end) VALUES ('Q900', 'Battle of Nowhere', 'battle', -300, -300)")
    c.execute("INSERT INTO events (id, label, type, date_start, date_end) VALUES ('Q901', 'Q901', 'treaty', -300, -300)")
    c.commit()
    try:
        d = client.get('/api/events').get_json()
        assert d['total'] == 4 and d['total_all'] == 5
        assert 'Battle of Nowhere' not in [e['label'] for e in d['events']]
        assert d['type_counts'].get('treaty') is None
        d = client.get('/api/events?show=all&sort=date').get_json()
        assert d['total'] == 5 and d['show'] == 'all'
        labels = [e['label'] for e in d['events']]
        assert 'Battle of Nowhere' in labels and 'Q901' not in labels
        assert client.get('/api/events?q=Nowhere').get_json()['total'] == 0
        assert client.get('/api/events?q=Nowhere&show=all').get_json()['total'] == 1
    finally:
        c.execute("DELETE FROM events WHERE id IN ('Q900', 'Q901')")
        c.commit()
        c.close()


def test_search_label_and_place(client):
    d = client.get('/api/events?q=cannae').get_json()
    assert d['total'] == 1 and d['events'][0]['label'] == 'Battle of Cannae'
    assert d['events'][0]['n_passages'] > 0
    assert client.get('/api/events?q=zzzz').get_json()['total'] == 0
    assert client.get('/api/events?q=%25').get_json()['total'] == 0  # % is literal


def test_search_reads_the_participants_too(client):
    """A participant Wikidata lists counts as a match (2026-12-29): a user typed
    Augustus and saw only the two campaigns named for him, not Actium."""
    d = client.get('/api/events?q=optimates').get_json()
    assert d['total'] == 1 and d['events'][0]['label'] == 'Battle of Pharsalus'
    names = client.get('/api/events/names').get_json()
    pharsalus = next(n for n in names if n['label'] == 'Battle of Pharsalus')
    assert pharsalus['participants'] == ['populares', 'optimates']


def test_filter_century_and_type(client):
    d = client.get('/api/events?century=-5').get_json()
    assert {e['label'] for e in d['events']} == {'Battle of Marathon', 'Battle of Salamis'}
    assert client.get('/api/events?century=-1').get_json()['total'] == 1  # Pharsalus, 48 BCE
    assert client.get('/api/events?century=1').get_json()['total'] == 0
    t = client.get('/api/events').get_json()['types'][0]
    assert client.get('/api/events?type=' + t).get_json()['total'] >= 1
    assert client.get('/api/events?type=nonesuch').get_json()['total'] == 0


def test_paging(client):
    a = client.get('/api/events?per_page=3&page=1').get_json()
    b = client.get('/api/events?per_page=3&page=2').get_json()
    assert len(a['events']) == 3 and len(b['events']) == 1 and a['total'] == 4
    assert not {e['id'] for e in a['events']} & {e['id'] for e in b['events']}


def test_century_helpers():
    assert E.century_of(-490) == -5 and E.century_of(-500) == -5 and E.century_of(-501) == -6
    assert E.century_of(9) == 1 and E.century_of(100) == 1 and E.century_of(101) == 2
    assert E.century_range(-5) == (-500, -401) and E.century_range(1) == (1, 100)


def _id(client, q):
    return client.get('/api/events?q=' + q).get_json()['events'][0]['id']


def test_detail_shape(client):
    d = client.get('/api/events/' + _id(client, 'pharsalus')).get_json()
    ev = d['event']
    assert ev['label'] == 'Battle of Pharsalus' and ev['place'] == 'Farsala'
    assert ev['participants'] == ['populares', 'optimates']
    assert ev['wikipedia_url'] == 'https://en.wikipedia.org/wiki/Battle_of_Pharsalus'
    labels = [p['llm_label'] for p in d['passages']]
    assert 'no' not in labels
    order = [{'yes': 0, 'mention': 1}.get(x, 2) for x in labels]
    assert order == sorted(order)
    p = d['passages'][0]
    assert p['reader_url'].startswith('/read?work=') and '&lang=' in p['reader_url'] and '&ref=' in p['reader_url']
    assert p['language'] in ('la', 'grc')
    assert d['passage_counts']
    assert d['documents'] and d['documents'][0]['view_url'].startswith('/document?doc=')
    assert d['documents'][0]['distance_km'] is not None
    assert d['scholarship'] and {'kind', 'title', 'page_ref', 'url'} <= set(d['scholarship'][0])
    kinds = [m['kind'] for m in d['map']]
    assert kinds[0] == 'event' and 'findspot' in kinds


def test_detail_all_includes_no(client):
    i = _id(client, 'cannae')
    n_default = len(client.get(f'/api/events/{i}').get_json()['passages'])
    n_all = len(client.get(f'/api/events/{i}?all=1').get_json()['passages'])
    assert n_all >= n_default


def test_unknown_event_404(client):
    assert client.get('/api/events/Q0').status_code == 404


def test_missing_database(monkeypatch, tmp_path):
    monkeypatch.setenv('TESSERAE_EVENTS_DB', str(tmp_path / 'nope.sqlite'))
    from backend.app import app
    c = app.test_client()
    d = c.get('/api/events').get_json()
    assert d['available'] is False and d['events'] == []
    assert c.get('/api/events/Q1').status_code == 404


def test_commentary_rows_carry_the_fields_the_cite_control_reads(client, db, monkeypatch, tmp_path):
    """A commentary row on the event page names its commentator, work, note
    reference and edition, taken from the held commentary the title names."""
    import json
    import sqlite3
    from backend import scholarship
    comm = tmp_path / 'comm'
    comm.mkdir()
    (comm / 'how_wells__herodotus.histories.json').write_text(json.dumps({
        'work': 'herodotus.histories', 'commentator': 'W. W. How and J. Wells',
        'title': 'A Commentary on Herodotus',
        'edition': 'W. W. How and J. Wells, A Commentary on Herodotus (Oxford: Clarendon Press, 1912)',
        'units': [{'ref': '7.59.1', 'text': 'x'}]}))
    monkeypatch.setattr(scholarship, 'COMMENTARY_DIR', str(comm))
    monkeypatch.setitem(scholarship._sources_cache, 'stamp', None)
    eid = client.get('/api/events?sort=date').get_json()['events'][0]['id']
    c = sqlite3.connect(db)
    c.executemany("INSERT INTO scholarship (event_id, kind, title, page_ref, url) VALUES (?,?,?,?,?)", [
        (eid, 'commentary', 'W. W. How and J. Wells on herodotus.histories', 'hdt. 7.59.1', ''),
        (eid, 'commentary', 'Nobody Known on lost.work', 'lost 1.1', '')])
    c.commit()
    try:
        rows = client.get(f'/api/events/{eid}').get_json()['scholarship']
        held = next(r for r in rows if r['title'].endswith(' on herodotus.histories'))
        assert held['commentator'] == 'W. W. How and J. Wells' and held['work'] == 'herodotus.histories'
        assert held['ref_start'] == 'hdt. 7.59.1' and held['edition'].endswith('1912)')
        assert held['kind'] == 'commentary' and held['edition_title'] == 'A Commentary on Herodotus'
        lost = next(r for r in rows if r['title'].startswith('Nobody Known on'))
        assert lost['commentator'] == 'Nobody Known' and 'edition' not in lost
    finally:
        c.execute("DELETE FROM scholarship WHERE title IN ('W. W. How and J. Wells on herodotus.histories', 'Nobody Known on lost.work')")
        c.commit()
        scholarship._sources_cache.update(stamp=None, rows=None)


def test_edition_lookup_never_raises_when_the_held_list_or_a_field_is_missing(monkeypatch):
    from backend import scholarship
    monkeypatch.setattr(scholarship, 'commentary_sources', lambda: None)
    assert scholarship.commentary_edition_fields(commentator='A', work='w.x') == {}
    assert E._commentary_cite_fields('A on w.x', 'w 1.1') == {'commentator': 'A', 'work': 'w.x', 'ref_start': 'w 1.1'}
    monkeypatch.setattr(scholarship, 'commentary_sources', lambda: [{'commentator': 'A', 'works': None}])
    assert scholarship.commentary_edition_fields(commentator='A')['edition'] is None


def _doc(doc_id, a, b, km):
    return {'doc_id': doc_id, 'date_start': a, 'date_end': b, 'distance_km': km}


def test_documents_wider_than_fifty_years_are_left_out_and_naming_ones_come_first():
    docs = [_doc('wide', -450, -401, 1), _doc('limit', -460, -410, 2),   # spans 49 and 50
            _doc('toowide', -470, -410, 0.5),                            # 60 years
            _doc('tight_far', -415, -413, 90), _doc('tight_near', -415, -413, 3),
            _doc('named_wide_span', -430, -400, 80), _doc('named_tight', -414, -414, 70)]
    out = E.rank_documents(docs, {'named_wide_span', 'named_tight', 'toowide'})
    ids = [d['doc_id'] for d in out]
    assert 'toowide' not in ids
    assert [d['group'] for d in out] == ['names', 'names'] + ['dated'] * 4
    assert ids[:2] == ['named_tight', 'named_wide_span']             # tighter dating first
    assert ids[2:] == ['tight_near', 'tight_far', 'wide', 'limit']   # span, then distance, then id order
    assert E.MAX_DOCUMENT_SPAN == 50


def test_detail_documents_carry_group_counts_and_record_ids(client, monkeypatch):
    first = client.get('/api/events/' + _id(client, 'pharsalus')).get_json()
    stored = first['documents']
    assert len(stored) == 2 and all(d['group'] == 'dated' for d in stored)   # the 99-year one is left out
    assert first['document_counts'] == {'names': 0, 'dated': 2, 'left_out': 1}
    pick = stored[-1]['doc_id']
    monkeypatch.setattr(E, '_documents_naming', lambda ids, names, **kw: {pick})
    d = client.get('/api/events/' + _id(client, 'pharsalus')).get_json()
    assert d['documents'][0]['doc_id'] == pick and d['documents'][0]['group'] == 'names'
    assert d['document_counts']['names'] == 1
    assert d['document_counts']['names'] + d['document_counts']['dated'] + d['document_counts']['left_out'] == len(stored) + 1
    assert all(x['doc_id'] for x in d['documents'])


def test_scholarship_span_rows_follow_passage_rows():
    items = [
        {'kind': 'article', 'title': 'Span', 'url': 'u2', 'passage_rank': None, 'passage_ref': 'thuc. 6.1-7.2', 'scope': 'span'},
        {'kind': 'article', 'title': 'Direct', 'url': 'u1', 'passage_rank': 3, 'passage_ref': 'thuc. 7.1', 'scope': 'passage'},
        {'kind': 'commentary', 'title': 'C', 'url': None, 'passage_rank': None, 'passage_ref': None, 'scope': 'passage'},
    ]
    out = E._by_passage_rank(items)
    assert [i['title'] for i in out] == ['Direct', 'Span', 'C']


def test_scholarship_order_names_event_then_cites_and_drops_apparatus():
    """2026-10-18: within a group, an article whose title names the event
    (label, place or a participant) comes first, then the one citing more of
    the event's passages, then by rank; journal apparatus rows are dropped."""
    items = [
        {'kind': 'article', 'title': 'Reports', 'url': 'u0', 'passage_rank': 1, 'passage_ref': 'thuc. 7.1', 'scope': 'passage'},
        {'kind': 'article', 'title': 'The Consecutive Sentence in Greek', 'url': 'u1', 'passage_rank': 1, 'passage_ref': 'thuc. 7.1', 'scope': 'passage'},
        {'kind': 'article', 'title': 'Atrocities in Greek Warfare', 'url': 'u2', 'passage_rank': 6, 'passage_ref': 'thuc. 7.86', 'scope': 'passage'},
        {'kind': 'article', 'title': 'Atrocities in Greek Warfare', 'url': 'u2', 'passage_rank': 9, 'passage_ref': 'thuc. 7.30', 'scope': 'passage'},
        {'kind': 'article', 'title': 'Gylippus at Syracuse', 'url': 'u3', 'passage_rank': 12, 'passage_ref': 'thuc. 7.2', 'scope': 'passage'},
        {'kind': 'article', 'title': 'Sicilian Coinage', 'url': 'u4', 'passage_rank': None, 'passage_ref': 'thuc. 6.1-7.87', 'scope': 'span'},
        {'kind': 'commentary', 'title': 'C', 'url': None, 'passage_rank': None, 'passage_ref': None, 'scope': 'passage'},
    ]
    names = ('Sicilian Expedition', 'Sicily', ['Hermocrates', 'Gylippus'])
    out = E._by_passage_rank(items, names)
    assert [i['title'] for i in out] == ['Gylippus at Syracuse', 'Atrocities in Greek Warfare',
                                         'The Consecutive Sentence in Greek', 'Sicilian Coinage', 'C']
    assert out[0]['names_event'] is True and out[1]['cites'] == 2 and out[2]['cites'] == 1
    assert out[3]['scope'] == 'span' and out[3]['names_event'] is True


def test_scholarship_verdict_bands_come_first_within_each_group():
    """The model's verdict orders each group: YES, then PARTLY (and an article not
    judged), then NO. Within a band the names-event and cites order still holds."""
    def art(title, url, rel, rank, scope='passage', ref='thuc. 7.1'):
        i = {'kind': 'article', 'title': title, 'url': url, 'passage_rank': rank, 'passage_ref': ref, 'scope': scope}
        if rel:
            i['relevance'] = rel
        return i
    items = [art('No one', 'u1', 'no', 1), art('Partly one', 'u2', 'partly', 2), art('Unjudged', 'u3', None, 3),
             art('Gylippus at Syracuse', 'u4', 'no', 4), art('Yes one', 'u5', 'yes', 9),
             art('Span no', 'u6', 'no', None, 'span'), art('Span yes', 'u7', 'yes', None, 'span')]
    out = E._by_passage_rank(items, ('Sicilian Expedition', 'Sicily', ['Gylippus']))
    assert [i['title'] for i in out] == ['Yes one', 'Partly one', 'Unjudged', 'Gylippus at Syracuse', 'No one',
                                         'Span yes', 'Span no']


def test_detail_carries_relevance_when_the_table_exists_and_works_without_it(client, db):
    import sqlite3
    eid = client.get('/api/events?sort=date').get_json()['events'][0]['id']
    c = sqlite3.connect(db)
    c.execute("INSERT INTO scholarship (event_id, kind, title, page_ref, url) VALUES (?,?,?,?,?)", (eid, 'article', 'Judged article', 'p', 'http://j'))
    c.execute("INSERT INTO scholarship (event_id, kind, title, page_ref, url) VALUES (?,?,?,?,?)", (eid, 'article', 'Plain article', 'p', 'http://p'))
    c.commit()
    try:
        # the table is missing: rows carry no verdict and nothing fails
        rows = client.get(f'/api/events/{eid}').get_json()['scholarship']
        assert {r['title'] for r in rows} >= {'Judged article', 'Plain article'}
        assert all('relevance' not in r for r in rows)
        c.execute('CREATE TABLE scholarship_relevance (event_id TEXT, url TEXT, title TEXT, verdict TEXT, reason TEXT, model TEXT, judged_at TEXT)')
        c.execute("INSERT INTO scholarship_relevance VALUES (?,?,?,?,?,?,?)", (eid, 'http://j', 'Judged article', 'PARTLY', 'Touches the event.', 'm', 't'))
        c.commit()
        rows = client.get(f'/api/events/{eid}').get_json()['scholarship']
        judged = next(r for r in rows if r['title'] == 'Judged article')
        plain = next(r for r in rows if r['title'] == 'Plain article')
        assert judged['relevance'] == 'partly' and judged['relevance_reason'] == 'Touches the event.'
        assert 'relevance' not in plain
    finally:
        c.execute('DROP TABLE IF EXISTS scholarship_relevance')
        c.execute("DELETE FROM scholarship WHERE title IN ('Judged article', 'Plain article')")
        c.commit()


def test_names_route_lists_every_event_once(client, db):
    """/api/events/names answers every listed event (with or without evidence)
    in the list's order, with the compact fields, and is cacheable."""
    import json
    import sqlite3
    E._NAMES_CACHE.clear()
    c = sqlite3.connect(db)
    c.execute("INSERT INTO events (id, label, type, date_start, date_end, place) VALUES ('Q910', 'Battle of Emptiness', 'battle', -300, -299, 'Nowhere')")
    c.execute("INSERT INTO events (id, label, type, date_start, date_end) VALUES ('Q911', 'Q911', 'treaty', -300, -300)")
    c.commit()
    try:
        r = client.get('/api/events/names')
        assert r.status_code == 200 and r.mimetype == 'application/json'
        assert r.headers['Cache-Control'] == 'public, max-age=3600'
        names = r.get_json()
        listing = client.get('/api/events?show=all&per_page=100').get_json()
        assert len(names) == listing['total'] == len({n['id'] for n in names})
        assert set(names[0]) == {'id', 'label', 'place', 'year_start', 'year_end', 'type',
                                 'n_passages', 'n_documents', 'participants'}
        assert 'Q911' not in {n['id'] for n in names}
        empty = next(n for n in names if n['id'] == 'Q910')
        assert (empty['n_passages'], empty['n_documents'], empty['year_start']) == (0, 0, -300)
        weights = [n['n_passages'] + n['n_documents'] for n in names]
        assert weights == sorted(weights, reverse=True)
        # the second call is served from the process cache
        c.execute("DELETE FROM events WHERE id = 'Q910'")
        c.commit()
        assert any(n['id'] == 'Q910' for n in client.get('/api/events/names').get_json())
        assert json.loads(client.get('/api/events/names').data)
    finally:
        E._NAMES_CACHE.clear()
        c.execute("DELETE FROM events WHERE id IN ('Q910', 'Q911')")
        c.commit()


def test_document_texts_come_from_the_documents_index(monkeypatch):
    """Each document card carries its text (the project lead, 2026-10-20)."""
    import sqlite3 as _sq
    from backend.blueprints import events as E
    import backend.documents as D
    conn = _sq.connect(':memory:')
    conn.execute('create table lines (text_id integer, ref text, content text)')
    conn.execute("insert into lines values (1, 'edr:a1', 'Augusto / sacr(um) / Perusia restituta.')")
    conn.execute("insert into lines values (2, 'edr:a2', ?)", ('x ' * 600,))
    monkeypatch.setattr(D, 'get_connection', lambda lang: conn if lang == 'la' else None)
    out = E._document_texts([{'doc_id': 'edr:a1', 'language': 'la'}, {'doc_id': 'edr:a2', 'language': 'la'},
                             {'doc_id': 'p:9', 'language': 'grc'}])
    assert out['edr:a1'] == 'Augusto / sacr(um) / Perusia restituta.'
    assert out['edr:a2'].endswith(' …') and len(out['edr:a2']) <= E.DOCUMENT_TEXT_CHARS + 2
    assert 'p:9' not in out

def test_sort_name_is_alphabetical(client):
    """The Events page opens alphabetical (the project lead, 2026-10-20)."""
    d = client.get('/api/events?sort=name&show=all').get_json()
    assert d['sort'] == 'name'
    labels = [e['label'] for e in d['events']]
    assert labels == sorted(labels, key=str.lower)


def test_documents_naming_returns_the_matched_forms(monkeypatch, tmp_path):
    """The naming step reports which word matched, for highlighting (2026-10-20)."""
    import sqlite3 as _sq
    from backend.blueprints import events as E
    from backend import entity_extras
    import backend.blueprints.entities as ENT
    store = tmp_path / 'entities.sqlite'
    c = _sq.connect(store)
    c.execute('create table document_mentions (eid integer, doc_id text, language text, form text, kind text, adjective integer)')
    c.execute("insert into document_mentions values (7, 'edr:a1', 'la', 'perusia', 'form', 0)")
    c.execute("insert into document_mentions values (7, 'edr:a2', 'la', 'perusini', 'form', 1)")
    c.commit()
    c.close()
    monkeypatch.setattr(ENT, 'store_path', lambda: str(store))
    monkeypatch.setattr(entity_extras, 'resolve_name_to_eid', lambda path, n: 7 if n == 'Perugia' else None)
    out = E._documents_naming(['edr:a1', 'edr:a2', 'edr:a3'], ['Perugia'])
    assert out == {'edr:a1': {'perusia'}, 'edr:a2': {'perusini'}}


def test_findspot_qualifiers_are_written_in_english():
    """EDH's German qualifiers in findspot names (2026-10-20)."""
    from backend.blueprints.events import english_place
    assert english_place('Cannae, bei') == 'near Cannae'
    assert english_place('Brundisium, aus') == 'from Brundisium'
    assert english_place('Mevania, aus?') == 'probably from Mevania'
    assert english_place('Aquileia, östlich von') == 'east of Aquileia'
    assert english_place('Roma, haud recte') == 'Roma (attribution doubtful)'
    assert english_place('Perusia') == 'Perusia'
    assert english_place(None) is None


def test_leiden_texts_reads_the_display_store(tmp_path, monkeypatch):
    import sqlite3
    from backend import documents
    p = tmp_path / 'leiden.sqlite'
    c = sqlite3.connect(p)
    c.execute('CREATE TABLE leiden (id TEXT PRIMARY KEY, text TEXT)')
    c.execute("INSERT INTO leiden VALUES ('edr:aEDR107014', '[---]uf [--- IIvir(i)] (duoviri)')")
    c.commit()
    c.close()
    monkeypatch.setenv('TESSERAE_DOCUMENTS_LEIDEN', str(p))
    assert documents.leiden_texts(['edr:aEDR107014', 'edh:none']) == {'edr:aEDR107014': '[---]uf [--- IIvir(i)] (duoviri)'}
    monkeypatch.setenv('TESSERAE_DOCUMENTS_LEIDEN', str(tmp_path / 'missing.sqlite'))
    assert documents.leiden_texts(['edr:aEDR107014']) == {}


@pytest.fixture
def capped(db, tmp_path, monkeypatch):
    """A copy of the store with 60 invented article rows over three passages
    (and a span), mixed verdicts and years, plus one commentary row."""
    import shutil
    import sqlite3
    path = str(tmp_path / 'capped.sqlite')
    shutil.copy(db, path)
    c = sqlite3.connect(path)
    cols = [r[1] for r in c.execute('PRAGMA table_info(scholarship)')]
    for col in ('passage_rank', 'passage_ref', 'scope'):
        if col not in cols:
            c.execute(f'ALTER TABLE scholarship ADD COLUMN {col}')
    if 'verdict' not in [r[1] for r in c.execute('PRAGMA table_info(scholarship_relevance)')]:
        c.execute('DROP TABLE IF EXISTS scholarship_relevance')
        c.execute('CREATE TABLE scholarship_relevance (event_id TEXT, url TEXT, title TEXT, verdict TEXT, reason TEXT, model TEXT, judged_at TEXT)')
    eid = c.execute('SELECT id FROM events ORDER BY id LIMIT 1').fetchone()[0]
    c.execute('DELETE FROM scholarship WHERE event_id = ?', (eid,))
    refs = {3: 'xen. 2.1', 1: 'thuc. 7.1', 2: 'hdt. 6.1'}   # rank -> ref: groups must follow rank, not name
    verdicts = ['YES', 'PARTLY', None, 'NO']
    for n in range(60):
        rank = (1, 2, 3)[n % 3]
        year = 1950 + (n * 7) % 60
        v = verdicts[n % 4]
        title, url = f'Invented article {n}', f'http://example.test/{n}'
        c.execute('INSERT INTO scholarship (event_id, kind, title, page_ref, url, passage_rank, passage_ref, scope) VALUES (?,?,?,?,?,?,?,?)',
                  (eid, 'article', title, f'A. Writer Journal of Tests {year}, p. {n}; cites {refs[rank]}', url, rank, refs[rank], 'passage'))
        if v:
            c.execute('INSERT INTO scholarship_relevance VALUES (?,?,?,?,?,?,?)', (eid, url, title, v, 'r', 'm', 't'))
    c.execute('INSERT INTO scholarship (event_id, kind, title, page_ref, url, passage_rank, passage_ref, scope) VALUES (?,?,?,?,?,?,?,?)',
              (eid, 'commentary', 'Invented commentary', 'on 1', None, 1, refs[1], 'passage'))
    c.commit()
    c.close()
    monkeypatch.setenv('TESSERAE_EVENTS_DB', path)
    from backend.app import app
    app.config['TESTING'] = True
    return app.test_client(), eid


def test_scholarship_default_cut_is_fifty_in_verdict_then_year_order(capped):
    client, eid = capped
    d = client.get(f'/api/events/{eid}').get_json()
    arts = [r for r in d['scholarship'] if r['kind'] == 'article']
    assert len(arts) == 50 and d['scholarship_total'] == 60
    assert [r for r in d['scholarship'] if r['kind'] == 'commentary']      # returned, not counted
    band = {'yes': 0, 'partly': 1, None: 2, 'no': 3}
    keys = [(band[r.get('relevance')], -r['year']) for r in arts]
    assert keys == sorted(keys)
    assert [r.get('relevance') for r in arts][:15] == ['yes'] * 15
    assert all(r['year'] and 1950 <= r['year'] < 2010 for r in arts)


def test_scholarship_groups_follow_passage_rank_and_hold_each_row_once(capped):
    client, eid = capped
    d = client.get(f'/api/events/{eid}').get_json()
    groups = d['scholarship_by_passage']
    assert [g['passage_ref'] for g in groups] == ['thuc. 7.1', 'hdt. 6.1', 'xen. 2.1']
    rows = [r for g in groups for r in g['rows']]
    assert len(rows) == 50 and len({r['url'] for r in rows}) == 50
    assert all(r['passage_ref'] == g['passage_ref'] for g in groups for r in g['rows'])


def test_scholarship_limit_parameter_and_cap(capped):
    client, eid = capped
    d = client.get(f'/api/events/{eid}?scholarship_limit=10').get_json()
    assert len([r for r in d['scholarship'] if r['kind'] == 'article']) == 10 and d['scholarship_total'] == 60
    d = client.get(f'/api/events/{eid}?scholarship_limit=9999').get_json()
    assert len([r for r in d['scholarship'] if r['kind'] == 'article']) == 60      # capped at 500, only 60 exist
    assert E._scholarship_limit.__globals__['SCHOLARSHIP_LIMIT_MAX'] == 500
    d = client.get(f'/api/events/{eid}?scholarship_limit=abc').get_json()
    assert len([r for r in d['scholarship'] if r['kind'] == 'article']) == 50


def test_cut_and_group_caps_at_five_hundred_and_groups_span_and_loose_rows_last():
    rows = [{'kind': 'article', 'title': f't{n}', 'url': f'u{n}', 'page_ref': f'J {1900 + n % 100}',
             'passage_rank': None, 'passage_ref': None} for n in range(600)]
    rows += [{'kind': 'article', 'title': 'S', 'url': 'us', 'page_ref': None, 'passage_rank': None,
              'passage_ref': 'thuc. 6.1-7.2', 'scope': 'span'},
             {'kind': 'article', 'title': 'P', 'url': 'up', 'page_ref': None, 'passage_rank': 4,
              'passage_ref': 'thuc. 7.1', 'scope': 'passage'}]
    shown, total, groups = E._cut_and_group(rows, 500)
    assert total == 602 and len(shown) == 500
    assert [g['passage_ref'] for g in groups][-1] is None
    shown, total, groups = E._cut_and_group(rows, 602)
    assert [g.get('scope') for g in groups] == [None, 'span', None] and groups[-1]['passage_ref'] is None


def test_article_year_reads_the_year_in_page_ref():
    assert E.article_year('Edwin L. Brown American Journal of Archaeology 1972; cites Strabo 9.5.16') == 1972
    assert E.article_year('The Classical Journal 1922, p. 1178; cites Met. 1, 11') == 1922
    assert E.article_year(None) is None and E.article_year('p. 12') is None
