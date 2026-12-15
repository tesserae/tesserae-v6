"""Coptic phrase units are divided by the Coptic Scriptorium sub-word
annotation, line by line, as the line units are (2026-12-15). Until then the
phrase branch of TextProcessor.process_file sent the joined text through the
bound-group tokenizer, so every Coptic phrase unit held one token per written
word while its line units were divided."""
import json

import pytest

import backend.coptic
import backend.coptic.processor as cp
from backend.text_processor import TextProcessor


@pytest.fixture(scope='module')
def tp():
    backend.coptic.register()
    return TextProcessor()


def make_text(tmp_path, basename, lines):
    p = tmp_path / f'{basename}.tess'
    p.write_text('\n'.join(f'<{basename} 1.{i + 1}>\t{text}' for i, text in enumerate(lines)) + '\n', encoding='utf-8')
    return str(p)


def test_phrase_units_join_the_lines_subword_units(tp, tmp_path, monkeypatch):
    basename = 'coptic_phrase_test'
    # two lines in one sentence (the first does not end it), a third line alone
    path = make_text(tmp_path, basename, ['ⲁⲛⲟⲕ ⲡⲉ ⲡⲛⲟⲩⲧⲉ', 'ϩⲛ ⲧⲉϩⲟⲩⲉⲓⲧⲉ.', 'ⲁϥⲥⲱⲧⲙ.'])
    annotation = {
        f'{basename} 1.1': {'tokens': ['ⲁⲛⲟⲕ', 'ⲡⲉ', 'ⲡ', 'ⲛⲟⲩⲧⲉ'], 'lemmas': ['ⲁⲛⲟⲕ', 'ⲡⲉ', 'ⲡ', 'ⲛⲟⲩⲧⲉ']},
        f'{basename} 1.2': {'tokens': ['ϩⲛ', 'ⲧ', 'ϩⲟⲩⲉⲓⲧⲉ'], 'lemmas': ['ϩⲛ', 'ⲡ', 'ϩⲟⲩⲉⲓⲧⲉ']},
        # line 1.3 has no entry and falls back to runtime tokenization
    }
    cache_dir = tmp_path / 'cop'
    cache_dir.mkdir()
    (cache_dir / f'{basename}.json').write_text(json.dumps(annotation, ensure_ascii=False), encoding='utf-8')
    monkeypatch.setattr(cp, '_TESS_LEMMA_CACHE_DIR', str(cache_dir))
    cp._tess_lemma_cache.clear()

    lines = tp.process_file(path, 'cop', 'line')
    phrases = tp.process_file(path, 'cop', 'phrase')
    assert [u['tokens'] for u in lines[:2]] == [annotation[f'{basename} 1.1']['tokens'], annotation[f'{basename} 1.2']['tokens']]
    assert len(phrases) == 2
    first = phrases[0]
    assert first['line_refs'] == [f'{basename} 1.1', f'{basename} 1.2']
    assert first['tokens'] == lines[0]['tokens'] + lines[1]['tokens']
    assert first['lemmas'] == lines[0]['lemmas'] + lines[1]['lemmas']
    assert first['original_tokens'] == 'ⲁⲛⲟⲕ ⲡⲉ ⲡⲛⲟⲩⲧⲉ ϩⲛ ⲧⲉϩⲟⲩⲉⲓⲧⲉ.'.split()
    assert len(first['pos_tags']) == len(first['tokens']) == len(first['variant_lemmas'])
    # the unannotated line is tokenized at run time, the same as its line unit
    assert phrases[1]['tokens'] == lines[2]['tokens'] and phrases[1]['tokens']


def test_other_languages_phrase_units_unchanged(tp, tmp_path):
    p = tmp_path / 'latin_phrase_test.tess'
    p.write_text('<latin_phrase_test 1.1>\tArma virumque cano\n<latin_phrase_test 1.2>\tTroiae qui primus ab oris.\n', encoding='utf-8')
    phrases = tp.process_file(str(p), 'la', 'phrase')
    assert len(phrases) == 1
    o, tk, lm, pt, vl, hb = tp._tokenize_and_lemmatize('Arma virumque cano Troiae qui primus ab oris.', 'la')
    assert phrases[0]['tokens'] == tk and phrases[0]['lemmas'] == lm
