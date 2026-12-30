"""Named-person step of Theme Search (backend/passage_index._named_person_boost)."""
import numpy as np

from backend import passage_index as pi


def test_query_names():
    assert pi._query_names("Pliny's wife Calpurnia") == ['Pliny', 'wife', 'Calpurnia']
    assert pi._query_names('a long letter written by Cicero to his friend in the country') == ['Cicero']
    assert pi._query_names('the grief of a man. Then Livia speaks to the senate again and again') == ['Livia']


def test_boost_and_field(monkeypatch):
    monkeypatch.delenv('THEME_NAMED_BOOST', raising=False)
    ents = {'Augustus': (1, 'pn:augustus', 'person', 'Augustus', 5)}
    monkeypatch.setattr(pi, '_named_lookup', lambda n, conn=None: ents.get(n))
    monkeypatch.setattr(pi, '_named_windows', lambda eid: ['w1', 'w3', 'missing'])
    row_by_id = {'w0': 0, 'w1': 1, 'w2': 2, 'w3': 3}
    scores = np.array([0.5, 0.5, 0.5, -2.0])        # row 3 is masked (undescribed)
    out = pi._named_person_boost('death of Augustus', scores, row_by_id=row_by_id, beta=0.05)
    assert out == {'names': ['Augustus'], 'entities': ['pn:augustus'], 'boosted': 1}
    assert scores.tolist() == [0.5, 0.55, 0.5, -2.0]


def test_no_heading_no_field(monkeypatch):
    monkeypatch.delenv('THEME_NAMED_BOOST', raising=False)
    monkeypatch.setattr(pi, '_named_lookup', lambda n, conn=None: None)
    scores = np.array([0.5, 0.5])
    assert pi._named_person_boost('Calpurnia', scores, row_by_id={}) is None
    assert scores.tolist() == [0.5, 0.5]


def test_switch_off(monkeypatch):
    monkeypatch.setenv('THEME_NAMED_BOOST', '0')
    monkeypatch.setattr(pi, '_named_lookup', lambda n, conn=None: (1, 'x', 'person', 'X', 1))
    scores = np.array([0.5])
    assert pi._named_person_boost('Augustus', scores, row_by_id={}) is None
