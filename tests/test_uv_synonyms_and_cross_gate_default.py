"""The two repairs of 29 December 2026 (coordination issue 42, the owner's word).

1. A Latin synonym spelled with v in the table (vasto) meets a lemma spelled
   with u in the lemma cache (uasto), in the pairing function and in the
   dictionary channel.
2. The cross-language two-lemma gate defaults to 'penalty', and to 'off' when
   the request asks for Min Matches 1 ("Any (include semantic-only)"); an
   explicit setting still wins.
"""
import os

os.environ.setdefault('DEPLOYMENT_ENV', 'test')
os.environ.setdefault('SESSION_SECRET', 'test')

from backend import synonym_dict as sd
from backend.blueprints import search as sm


def test_latin_canonical_spells_v_as_u():
    assert sd.latin_canonical('vasto') == 'uasto'
    assert sd.latin_canonical('uia') == 'uia'
    assert sd.latin_canonical('ciuis') == 'ciuis'


def test_pairing_meets_a_v_spelled_synonym_with_a_u_spelled_lemma():
    # Georgics 3.481 against De rerum natura 6.1140 as the lemma cache spells them.
    source = ['conrumpo', 'lacus', 'inficio', 'pabulum', 'tabum']
    target = ['uasto', 'uia', 'exhaurio', 'ciuis', 'urbs']
    pairs = sd.find_synonym_pairs_in_passages(source, target, 'la')
    found = {(p['source_lemma'], p['target_lemma']) for p in pairs}
    assert ('conrumpo', 'uasto') in found
    # The target index points at the lemma as the caller spelled it.
    pair = next(p for p in pairs if p['target_lemma'] == 'uasto')
    assert pair['target_indices'] == [0]
    assert pair['source_indices'] == [0]


def test_pairing_still_finds_a_u_spelled_pair_and_no_self_pair():
    pairs = sd.find_synonym_pairs_in_passages(['uasto'], ['uasto', 'depopulor'], 'la')
    found = {(p['source_lemma'], p['target_lemma']) for p in pairs}
    assert ('uasto', 'depopulor') in found
    assert ('uasto', 'uasto') not in found


def test_dictionary_channel_meets_the_v_spelled_synonym():
    from backend.semantic_similarity import find_dictionary_matches
    source_units = [{'lemmas': ['conrumpo', 'lacus', 'inficio', 'pabulum', 'tabum'], 'text': 's'}]
    target_units = [{'lemmas': ['uasto', 'uia', 'exhaurio', 'ciuis', 'urbs'], 'text': 't'}]
    result = find_dictionary_matches(source_units, target_units,
                                     {'language': 'la', 'min_matches': 1, 'max_results': 10})
    rows = result[0] if isinstance(result, tuple) else result
    assert len(rows) == 1
    assert ('conrumpo', 'vasto') in {tuple(p) for p in rows[0]['synonym_pairs']}


def _params(src_lang, tgt_lang):
    return {'source_id': 's', 'target_id': 't', 'language': 'cross',
            'source_language': src_lang, 'target_language': tgt_lang}


def test_gate_defaults_to_penalty_for_greek_latin():
    cs = sm._cross_settings(_params('grc', 'la'), {})
    assert cs.crosslingual_lemma_gate == 'penalty'
    assert cs.crosslingual_min_lemma_matches == 2


def test_gate_defaults_to_off_when_min_matches_is_one():
    cs = sm._cross_settings(_params('grc', 'la'), {'min_matches': 1})
    assert cs.crosslingual_lemma_gate == 'off'


def test_explicit_gate_setting_still_wins():
    cs = sm._cross_settings(_params('grc', 'la'), {'min_matches': 1, 'crosslingual_lemma_gate': 'exclude'})
    assert cs.crosslingual_lemma_gate == 'exclude'
    cs = sm._cross_settings(_params('la', 'grc'), {'crosslingual_lemma_gate': 'off'})
    assert cs.crosslingual_lemma_gate == 'off'


def test_english_pairs_keep_their_own_gate_default():
    cs = sm._cross_settings(_params('en', 'la'), {})
    assert cs.crosslingual_lemma_gate == sm.ENGLISH_CROSS_SETTINGS['lemma_gate']
