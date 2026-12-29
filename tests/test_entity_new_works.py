"""backend/entity_new_works.py: rows for works added after the People & Places store was built are filed
against a copy of the store, and nothing already in the store changes. A synthetic store, no live index."""
import collections
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend import entity_index as ei  # noqa: E402
from backend import entity_new_works as nw  # noqa: E402


def test_stem_and_unit():
    assert nw.stem_of('plotinus.enneades.part.3') == 'plotinus.enneades'
    assert nw.stem_of('milton.in_quintum_novembris') == 'milton.in_quintum_novembris'
    assert nw.stem_of('dio_chrysostom.orationes.part.77_78') == 'dio_chrysostom.orationes'
    ids = ['a.b.part.1:fine:0', 'a.b.part.1:prosem:0', 'a.b.part.1:coarse:0', 'c.d:fine:0', 'c.d:coarse:0']
    assert nw.new_unit(ids, ['a.b']) == {'a.b.part.1:prosem:0'}
    assert nw.new_unit(ids, ['c.d']) == {'c.d:fine:0'}


def test_list_candidates_follow_the_stores_decisions():
    attested = {'roma': {1: 5}, 'sinon': {2: 3, 3: 1}, 'alexandra': {4: 2}}
    cands = [(1, 'w:fine:0', 'Roma'), (9, 'w:fine:0', 'Roma'),       # entity 9 never carried the spelling: dropped
             (2, 'w:fine:1', 'Sinon'), (3, 'w:fine:1', 'Sinon'),     # two entities kept: homonym
             (7, 'w:fine:2', 'Novum')]                               # a spelling nobody has seen: the matcher stands
    rows, counts = nw.attribute_list(cands, attested)
    got = {(e, w, f): (h, how) for e, w, f, h, how in rows}
    assert (9, 'w:fine:0', 'Roma') not in got
    assert got[(1, 'w:fine:0', 'Roma')] == (0, 'attested')
    assert got[(2, 'w:fine:1', 'Sinon')][0] == 1 and got[(3, 'w:fine:1', 'Sinon')][0] == 1
    assert got[(7, 'w:fine:2', 'Novum')] == (0, 'unseen')
    assert counts['dropped_spelling_filed_elsewhere'] == 1


def _case_form_of(form, heads):
    f = ei.fold(form)
    return any(f.startswith(ei.fold(h)[:5]) for h in heads) or None


def test_names_go_where_the_store_files_the_spelling():
    rows = [('khild', 'w:fine:0', 'Childeberthi'),     # filed by the store
            ('khild', 'w:fine:1', 'Childeberthum'),    # same key, never seen: the key's only entity
            ('hekat', 'w:fine:2', 'Hecataeus'),        # spelling a hand pass dropped
            ('zzzzz', 'w:fine:3', 'Zzyzx'),            # a key nobody has: new entity
            ('zzzzz', 'w:fine:4', 'Zzyzxum')]
    learned = {ei.fold('Childeberthi'): 10}
    dropped = {ei.fold('Hecataeus')}
    by_key = {'khild': [(10, 40)]}
    placed, new_rows, new_names, counts = nw.attribute_names(
        rows, learned, dropped, by_key, lambda eid: ['Childeberthus'], _case_form_of, lambda s: s)
    assert [(p[0], p[1]) for p in placed] == [(10, 'w:fine:0'), (10, 'w:fine:1')]
    assert counts['left_out_dropped_by_hand_pass'] == 1
    assert {r[0] for r in new_rows} == {'zzzzz'} and set(new_names) == {'zzzzz'}
    assert counts['new_key'] == 2 and counts['learned'] == 1 and counts['by_key'] == 1


def test_spellings_of_one_key_split_into_names():
    forms = collections.Counter({'Abellino': 3, 'Abellinum': 2, 'Abelardus': 4})
    clusters = nw.cluster_forms(forms, lambda form, heads: any(
        ei.fold(form)[:6] == ei.fold(h)[:6] and ei.fold(form) != ei.fold(h) for h in heads) or None, lambda s: s)
    names = [sorted(c) for c in clusters]
    assert ['Abelardus'] in names and ['Abellino', 'Abellinum'] in names


def test_write_rows_adds_and_leaves_old_rows():
    db = sqlite3.connect(':memory:')
    db.executescript(ei.SCHEMA)
    db.execute('alter table mention_rows add column line_ref TEXT')
    db.execute('alter table mention_rows add column form_key TEXT')
    db.execute("insert into entities values (1,'pl:1','place','Roma','list','1','[\"1\"]',NULL,NULL,'roma',1,1)")
    db.execute("insert into windows values (1,'old:fine:0','old','o 1','o 2','la')")
    db.execute("insert into mention_rows values (1,1,'Roma',1,0,0,'lemma','lemma',0,'o 1','roma')")
    before = nw.entities_digest(db)
    old_rows = db.execute('select * from mention_rows').fetchall()
    wmeta = {'new:fine:0': ('la', 'new', 'n 1', 'n 2')}
    stats = nw.write_rows(db, [(1, 'new:fine:0', 'Romae', 0, 'attested')], [], [('zz', 'new:fine:0', 'Zzyzx', 'zzyzx', 'new_key')],
                          {'zz': collections.Counter({'Zzyzx': 1})}, wmeta, lambda tag: tag.split(':')[0],
                          lambda forms: ('Zzyzx', 'Zzyzx', None))
    assert db.execute('select count(*) from windows').fetchone()[0] == 2
    assert db.execute('select count(*) from mention_rows').fetchone()[0] == 3
    assert db.execute('select * from mention_rows where rowid = 1').fetchall() == old_rows
    assert nw.entities_digest(db, max_eid=1) == before
    assert stats['new_entities'][0][1] == 'nm:zz' and db.execute('select max(eid) from entities').fetchone()[0] == 2


def test_new_name_id_already_in_the_store_gets_a_run_suffix():
    """A run after 2026-10-25 meets the 'nm:KEY:n1' ids that run filed; the new cluster numbered 1 again
    for the same key must not collide (the Greek group one build of 2026-11-10 failed on this)."""
    db = sqlite3.connect(':memory:')
    db.executescript(ei.SCHEMA)
    db.execute('alter table mention_rows add column line_ref TEXT')
    db.execute('alter table mention_rows add column form_key TEXT')
    db.execute("insert into entities values (1,'nm:abraa:n1','name','Abraam','names',NULL,NULL,NULL,NULL,'abraa',0,3)")
    db.execute("insert into entities values (2,'nm:abraa:n1:b2','name','Abraamius','names',NULL,NULL,NULL,NULL,'abraa',0,1)")
    wmeta = {'new:fine:0': ('grc', 'new', 'n 1', 'n 2')}
    stats = nw.write_rows(db, [], [], [('abraa:n1', 'new:fine:0', 'Ἀβραάμιος', 'abraamios', 'new_carve')],
                          {'abraa:n1': collections.Counter({'Ἀβραάμιος': 1})}, wmeta, lambda tag: tag.split(':')[0],
                          lambda forms: ('Abraamios', None, 'Ἀβραάμιος'))
    assert stats['new_entities'][0][1] == 'nm:abraa:n1:b3'
    assert db.execute('select count(*) from entities').fetchone()[0] == 3
    assert db.execute("select count(distinct entity_id) from entities").fetchone()[0] == 3


def test_abbreviation_forms_are_found_by_the_data():
    texts = {
        'w1': 'Et Matth. XII dicitur, et iterum Matth. 5 legitur.',
        'w2': 'ut philosophus dicit in II Polit., quod legislatores bonos faciunt.',
        'w3': 'Sed Matth. dicit, et Cato venit ad Cato. 7 cum militibus.',   # one of three Matth rows is not a citation
        'w4': 'Cato venit et Cato abiit.',
        'w5': 'Tum Cato. Deinde Roma.',
    }
    rows = [('w1', 'Matth'), ('w1', 'Matth'), ('w2', 'Polit'), ('w3', 'Matth'), ('w4', 'Cato'), ('w5', 'Cato')]
    got = nw.abbreviation_forms(rows, texts.get)
    assert set(got) == {'polit'}                     # Matth: 2 of 3 rows (67 percent), Cato: no citation shape
    got = nw.abbreviation_forms(rows[:2] + [('w3', 'Matth')], {**texts, 'w3': 'Matth. XIV.'}.get)
    assert 'matth' in got
    assert nw.abbreviation_hit('de Offic., iure ea fortitudo', 'Offic')
    assert not nw.abbreviation_hit('Roma vicit. Itaque', 'Roma')


def test_que_rows_are_filed_under_the_base_entity_or_dropped():
    attested = {'martem': {5: 9}, 'martemque': {7: 1}}
    rows, counts = nw.attribute_list([(7, 'w1', 'Martemque'), (8, 'w1', 'Troiamque')], attested)
    assert [(r[0], r[2]) for r in rows] == [(5, 'Martemque')]           # a spelling the store filed wrongly is refiled
    assert counts['enclitic_dropped_no_base_entity'] == 1                  # no entity for the base: dropped
    placed, new_rows, new_names, c = nw.attribute_names(
        [('marte', 'w1', 'Martemque'), ('troia', 'w2', 'Troiamque')], {'martem': 5}, set(), {},
        lambda e: [], lambda f, h: None, lambda s: s)
    assert [(p[0], p[2]) for p in placed] == [(5, 'Martemque')] and not new_rows
    assert c['enclitic_dropped_no_base_entity'] == 1


def test_a_built_work_that_gained_windows_has_only_the_new_windows_filed():
    """Cassius Dio had books 36 to 55 in the store when books 56 to 80 came (2026-12-29): the old
    windows stay out of the candidates, the new ones go in, and the work is not reported as skipped."""
    have = {'cassius_dio.roman_history.part.40:prosem:3', 'other.work:fine:0'}
    wmeta = {'cassius_dio.roman_history.part.40:prosem:3': ('grc', 'cassius_dio.roman_history.part.40', 'a', 'b'),
             'cassius_dio.roman_history.part.56:prosem:0': ('grc', 'cassius_dio.roman_history.part.56', 'c', 'd'),
             'other.work:fine:0': ('la', 'other.work', 'e', 'f')}
    gone, built = nw.windows_already_built(have, wmeta, ['cassius_dio.roman_history', 'other.work'])
    assert gone == {'cassius_dio.roman_history.part.40:prosem:3', 'other.work:fine:0'}
    assert built == {'other.work'}

