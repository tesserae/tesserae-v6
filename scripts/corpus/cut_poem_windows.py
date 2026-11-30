"""Cut poem-sized windows (scale "poem") for poetry collections, 29 November 2026.

Rule (research/plans/2026-11-29_poem_windows_proposal.md, approved by the owner the
same day with five works left out): for every poetry work whose references
carry a poem or fragment number above the line, one window per poem or
fragment of 4 to 30 lines, from its first line to its last. No existing window
is touched. A poem whose lines coincide exactly with an existing fine or
coarse window gets no poem window. Reads the production texts and the
production ids.json; writes only into --out.

Record fields follow scripts/corpus/build_batch_windows.py (id, language,
work, scale, ref_start, ref_end, text, names_present), with id
"<work>:poem:<offset of the first line in the file's tagged lines>".

Usage: /var/www/tesseraev6_flask/venv/bin/python scripts/corpus/cut_poem_windows.py --out DIR
Then describe (scripts/corpus/describe_prose_windows.py over DIR/windows.jsonl), encode
(research/threads/GPU_JOB_RECIPE.md), append (scripts/corpus/apply_passage_rows.py --mode
append), insert the wording (scripts/corpus/insert_window_rows.py) and rebuild the word
index, vocabulary and window names, as docs/DATA_OPERATIONS.md records for 29 November 2026.
"""
import argparse
import collections
import json
import os
import re
import sys

PROD = '/var/www/tesseraev6_flask'
sys.path.insert(0, PROD)
sys.path.insert(0, PROD + '/scripts/corpus')
from build_batch_windows import tess_lines, names_in, load_rarity   # noqa: E402

EXCLUDE = {'chanson_de_roland.chanson_de_roland', 'seneca.phoenissae', 'attar.mantiq_al_tayr',
           'ferdowsi.shahnameh', 'dante.divina_comedia.part.1', 'dante.divina_comedia.part.2'}
MIN_LINES, MAX_LINES = 4, 30
INDEX_DB = {'la': PROD + '/data/inverted_index/la_index.db', 'grc': PROD + '/data/inverted_index/grc_index.db'}
LEMMA_TABLE = {'la': PROD + '/data/lemma_tables/latin_lemmas.json', 'grc': PROD + '/data/lemma_tables/greek_lemmas.json'}


def coords(ref):
    return tuple(int(n) for n in re.findall(r'\d+', ref or ''))


def unit_key(ref, pos, depth):
    """The poem's key: the first pos+1 numbers of a full reference, or, for a
    named unit such as 'sappho. frag. brothers.3', the tag without its last
    number."""
    c = coords(ref)
    if len(c) == depth:
        return ('n',) + c[:pos + 1]
    m = re.match(r'^(.*?)[.\s]*\d+\s*$', ref)
    return ('s', (m.group(1) if m else ref).strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    tt = json.load(open(PROD + '/data/text_types.json'))
    ids = set(json.load(open(PROD + '/data/passage_index/ids.json')))
    indexed_works = {w.rsplit(':', 2)[0] for w in ids}
    rarity = {}
    out, summary = [], []
    skipped_exact = 0
    for lang, table in tt.items():
        if not isinstance(table, dict):
            continue
        for fname, rec in table.items():
            if not isinstance(rec, dict) or rec.get('text_type') != 'poetry':
                continue
            work = fname[:-5]
            if work in EXCLUDE or work not in indexed_works:
                continue
            path = os.path.join(PROD, 'texts', lang, fname)
            if not os.path.exists(path):
                continue
            lines = tess_lines(path)
            if len(lines) < MIN_LINES:
                continue
            cs = [coords(r) for r, _ in lines]
            lens = collections.Counter(len(c) for c in cs if c)
            if not lens:
                continue
            depth = lens.most_common(1)[0][0]
            if depth < 2:
                continue
            pos = None
            for p in range(depth - 1):
                if len({c[p] for c in cs if len(c) == depth}) > 1:
                    pos = p
                    break
            if pos is None:
                continue
            if lang not in rarity:
                rarity[lang] = load_rarity(INDEX_DB.get(lang), LEMMA_TABLE.get(lang)) if lang in INDEX_DB else ({}, {}, 0)
            lemmas, df, n_texts = rarity[lang]
            units = []
            cur = None
            for i, (ref, text) in enumerate(lines):
                k = unit_key(ref, pos, depth)
                if cur and cur[0] == k:
                    cur[2] = i
                else:
                    cur = [k, i, i]
                    units.append(cur)
            n_work = 0
            block_labelled = 0
            for k, a, b in units:
                n = b - a + 1
                if not (MIN_LINES <= n <= MAX_LINES):
                    continue
                # A file whose lines are not numbered one by one (Seneca's
                # plays carry one label per five-line block, 'sen. oed. 520-4')
                # has no poems to find: every line of the "unit" bears the same tag.
                if len({r for r, _ in lines[a:b + 1]}) == 1:
                    block_labelled += 1
                    continue
                if (n == 12 and f'{work}:fine:{a}' in ids) or (n == 30 and f'{work}:coarse:{a}' in ids):
                    skipped_exact += 1
                    continue
                chunk = lines[a:b + 1]
                joined = '\n'.join(t for _r, t in chunk)
                out.append({
                    'id': f'{work}:poem:{a}', 'language': lang, 'work': work, 'scale': 'poem',
                    'ref_start': chunk[0][0], 'ref_end': chunk[-1][0], 'lines': n, 'text': joined,
                    'names_present': names_in(' '.join(t for _r, t in chunk), lemmas, df, n_texts),
                })
                n_work += 1
            if n_work:
                summary.append({'language': lang, 'work': work, 'poem_windows': n_work, 'units': len(units)})
            if block_labelled:
                print(f'  block-labelled, skipped: {lang} {work} ({block_labelled} units)', flush=True)
    json.dump(out, open(os.path.join(args.out, 'poem_windows.json'), 'w'), ensure_ascii=False)
    json.dump(summary, open(os.path.join(args.out, 'poem_windows_by_work.json'), 'w'), indent=1)
    by_lang = collections.Counter(w['language'] for w in out)
    sizes = collections.Counter('4-12' if w['lines'] <= 12 else '13-30' for w in out)
    print('poem windows', len(out), 'in', len(summary), 'works; skipped exact duplicates', skipped_exact)
    print('by language', dict(by_lang), '| sizes', dict(sizes))
    chars = sorted(len(w['text']) for w in out)
    print('text chars: median', chars[len(chars) // 2], 'max', chars[-1], 'over 1400 (describer cap):', sum(1 for c in chars if c > 1400))
    for s in sorted(summary, key=lambda s: -s['poem_windows'])[:12]:
        print('  ', s)


if __name__ == '__main__':
    main()
