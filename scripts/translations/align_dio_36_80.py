#!/usr/bin/env python3
"""Cassius Dio, Roman History 36 to 80: Earnest Cary's Loeb translation
(1914 to 1927) aligned to texts/grc/cassius_dio.roman_history.tess.

The successor of align_dio.py (books 36 to 55) for the whole held text after
books 56 to 80 came in from Boissevain's edition (2026-12-29). Source: Bill
Thayer's LacusCurtius transcription of the nine Loeb volumes
(penelope.uchicago.edu/Thayer/E/Roman/Texts/Cassius_Dio/<book>*.html), one
page per Loeb book. The pages mark every chapter and section with an anchor
(`<A CLASS="chapter" NAME="18">`, `<A CLASS="sec" NAME="18.2">`). For books 61
to 80 Cary's Loeb keeps the traditional book numbers of the epitome on its
pages while the text follows Boissevain's redivision, so Thayer's anchors give
Boissevain's reference wherever it differs from the page's book:
`NAME="60-29"` and `NAME="60-29.2"` on the page of Book 61 are Boissevain
60.29 and 60.29.2, and `NAME="75.9.6"` on the page of Book 68 is his 75.9.6. A
plain `NAME="7"` or `NAME="7.3"` belongs to the page's own book. Every anchor
is therefore read as a Boissevain reference, and the pages are pooled before
the Greek is aligned by exact citation, whatever page the English stands on.

The Greek file carries the TLG's lettered book labels for the places where
Boissevain's book divisions double (68b, 69b, 70b, 74b, 75b, 75c); their
chapters are Boissevain's under the plain number (75b.1.1 is his 75.1.1), so
the letter is dropped for the lookup. Sections Thayer does not mark share the
English of the nearest earlier marked section of the same chapter, as before.
A book's table of contents (the `Pin.` lines) has no English.

    align_dio_36_80.py HTML_DIR TESS OUT_DIR [--dry]

HTML_DIR holds 36.html to 80.html. Rights: Thayer's page states the Loeb
volumes are now in the public domain (the earlier volumes lapsed, the later
ones were not renewed); volumes 3 to 9 appeared 1914 to 1927.
"""
import json
import os
import re
import sys
from collections import OrderedDict

from lxml import html as LH

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proper_names as V                       # noqa: E402
from align_perseus import length_correlation   # noqa: E402
from write_aligned import tess_refs, write_aligned   # noqa: E402

html_dir, tess_path, out_dir = sys.argv[1:4]
DRY = '--dry' in sys.argv[4:]
FIRST, LAST = 36, 80


def parse_name(name):
    """An anchor name -> (book or None, chapter, section or None). A trailing
    "\u20111" (a non-breaking hyphen and a digit, Thayer's second anchor for a
    repeated section) is dropped."""
    name = re.sub(r'\u2011\d+$', '', name.strip())
    m = re.fullmatch(r'(\d+)-(\d+[a-z]?)(?:\.(\d+[a-z]?))?', name)
    if m:
        return m.group(1), m.group(2), m.group(3)
    m = re.fullmatch(r'(\d+)\.(\d+[a-z]?)\.(\d+[a-z]?)', name)
    if m:
        return m.group(1), m.group(2), m.group(3)
    m = re.fullmatch(r'(\d+[a-z]?)(?:\.(\d+[a-z]?))?', name)
    if m:
        return None, m.group(1), m.group(2)
    return 'junk', None, None


def page_sections(path, page_book):
    """-> OrderedDict 'book.chapter.section' -> English, by Boissevain's numbers.

    Thayer writes the Boissevain book into an anchor only where it differs
    from the page's book, and not always on every anchor of a run: on the page
    of Book 63 the chapters of Boissevain's 64 are `64-1`, then `2`, `3` ...
    with section anchors `64-2.2`. So a plain chapter anchor takes the book of
    its first section anchor when that one names a book, otherwise the current
    book, which a hyphenated anchor to a HIGHER book than the page's sets (the
    page runs on into the next Boissevain book) and a hyphenated anchor to a
    LOWER book does not (that is an excerpt Boissevain placed earlier, inserted
    here, after which the page's own book resumes)."""
    raw = open(path, encoding='utf-8', errors='replace').read()
    doc = LH.fromstring(raw)
    first = doc.xpath('//a[@class="chapter"]')
    assert first, f'{path}: no chapter markers'
    para = first[0]
    while para.tag != 'p':
        para = para.getparent()
    events = []     # ('anchor', cls, name) or ('text', s)

    def go(node):
        cls = node.get('class')
        if node.tag == 'a' and cls in ('chapter', 'sec'):
            events.append(('anchor', cls, node.get('name', '')))
            return
        if node.tag == 'a' and cls in ('ref', 'note'):
            return
        if node.tag == 'span' and cls == 'pagenum':
            return
        if node.text:
            events.append(('text', node.text))
        for c in node:
            go(c)
            if c.tail:
                events.append(('text', c.tail))

    for el in [para] + list(para.itersiblings()):
        if el.tag in ('hr', 'h2', 'table'):
            break
        if el.tag != 'p' or (el.get('class') or '') == 'ivy':
            continue
        if el.xpath('./a[@class="note"]'):
            break
        go(el)
        events.append(('text', ' '))

    anchors = [(i, ev[1], parse_name(ev[2])) for i, ev in enumerate(events) if ev[0] == 'anchor']
    # Runs. A hyphenated chapter anchor opens a run of its own book. A plain
    # chapter anchor opens a new run when its number falls below the previous
    # plain chapter (the page has passed into the next Boissevain book, as the
    # page of Book 63 does at `64-1, 2, 3 ...`). A plain run's book is unknown
    # here and is settled against the Greek by its proper names (resolve_runs).
    runs = []           # [book or None, [event indices]]
    refs = {}           # event index -> (run index, chapter, section)
    last_plain = None
    for k, (i, cls, (bk, ch, sc)) in enumerate(anchors):
        if bk == 'junk':
            refs[i] = None
            continue
        if cls == 'chapter':
            if bk is not None:
                runs.append([bk, []])
                last_plain = None
            else:
                num = int(re.sub(r'\D', '', ch) or 0)
                if not runs or runs[-1][0] is not None or (last_plain is not None and num < last_plain):
                    runs.append([None, []])
                last_plain = num
        elif bk is not None and (not runs or runs[-1][0] != bk):
            # a hyphenated section anchor names its book; when it differs from
            # the run's, the plain chapter before it belongs to that book
            if runs and runs[-1][0] is None and refs.get(anchors[k - 1][0]) and anchors[k - 1][2][1] == ch:
                runs[-1][0] = bk
            else:
                runs.append([bk, []])
        elif not runs:
            runs.append([None, []])
        runs[-1][1].append(i)
        refs[i] = (len(runs) - 1, ch, sc or '1')
    out = []            # (run index, chapter, section, text)
    cur = None
    buf = []

    def flush():
        if cur and buf:
            t = re.sub(r'\s+', ' ', ''.join(buf).replace('\xad', '')).strip()
            if t:
                out.append((cur[0], cur[1], cur[2], t))
        buf.clear()

    for i, ev in enumerate(events):
        if ev[0] == 'anchor':
            flush()
            cur = refs.get(i)
        else:
            buf.append(ev[1])
    flush()
    return runs, out


def resolve_runs(runs, rows, page_book, greek):
    """Give each plain run a Boissevain book by the proper names its English
    shares with the Greek of the candidate books (the page's own book and its
    neighbours), the page's own book when names decide nothing."""
    chosen = {}
    for ri, (bk, _) in enumerate(runs):
        if bk is not None:
            chosen[ri] = bk
            continue
        best, best_hit, best_n = str(page_book), -1.0, 0
        for cand in (page_book - 2, page_book - 1, page_book, page_book + 1):
            pairs = []
            for r_ri, ch, sc, text in rows:
                if r_ri != ri:
                    continue
                g = greek.get(f'{cand}.{ch}.{sc}')
                if g:
                    pairs.append((g, text))
            if len(pairs) < 2:
                continue
            hit, n = V.score(pairs, 'grc')
            hit = hit or 0.0
            if n >= 3 and (hit > best_hit + 0.05 or (abs(hit - best_hit) <= 0.05 and cand == page_book)):
                best, best_hit, best_n = str(cand), hit, n
        chosen[ri] = best
        runs[ri][0] = best
    secs = OrderedDict()
    for ri, ch, sc, text in rows:
        key = f'{chosen[ri]}.{ch}.{sc}'
        secs[key] = (secs[key] + ' ' + text) if key in secs else text
    return secs


refs = tess_refs(tess_path)
greek = {}      # 'book.chapter.section' (book letter dropped) -> Greek text
for line in open(tess_path, encoding='utf-8'):
    ref, text = line.rstrip('\n').split('\t', 1)
    tail = ref[1:-1].split()[-1]
    parts = tail.split('.')
    if len(parts) >= 3:
        greek['.'.join([re.sub(r'[a-z]$', '', parts[0]), parts[1], '.'.join(parts[2:])])] = text

by_ref = OrderedDict()
for b in range(FIRST, LAST + 1):
    path = os.path.join(html_dir, f'{b}.html')
    if not os.path.exists(path):
        print(f'book {b}: no page')
        continue
    runs, rows = page_sections(path, b)
    secs = resolve_runs(runs, rows, b, greek)
    print(f'page {b}: {len(secs)} English sections; runs ' + ' '.join(
        f'{bk}:{len(ix)}' for bk, ix in runs))
    for k, v in secs.items():
        by_ref[k] = (by_ref[k] + ' ' + v) if k in by_ref else v


def lookup_key(ref):
    """'cass. dio 75b.1.1' -> '75.1.1'; a ref with no section -> None."""
    tail = ref.split()[-1]
    parts = tail.split('.')
    if len(parts) < 3:
        return None
    bk = re.sub(r'[a-z]$', '', parts[0])
    return '.'.join([bk, parts[1], '.'.join(parts[2:])])


src = {}
for line in open(tess_path, encoding='utf-8'):
    ref, text = line.rstrip('\n').split('\t', 1)
    src[ref[1:-1]] = text
units, ref_to_unit, pairs = [], {}, []
unit_of = {}
merged, uncovered = [], []
for r in refs:
    key = lookup_key(r)
    if key and key in by_ref:
        unit_of[key] = len(units)
        ref_to_unit[r] = len(units)
        units.append(by_ref[key])
        pairs.append((src[r], by_ref[key]))
        continue
    if not key or key.split('.')[1].lower().startswith('pin'):
        uncovered.append(r)
        continue
    bk, ch, sc = key.split('.', 2)
    sc_num = int(re.sub(r'\D', '', sc) or 0)
    prev = next((f'{bk}.{ch}.{k}' for k in range(sc_num, 0, -1) if f'{bk}.{ch}.{k}' in unit_of), None)
    if prev is None and sc_num <= 1:
        # the chapter opens with an unmarked first section: its English is
        # the tail of the section before the first marked one of the chapter
        keys = list(by_ref)
        first = next((k for k in keys if k.startswith(f'{bk}.{ch}.')), None)
        if first and keys.index(first) > 0 and keys[keys.index(first) - 1] in unit_of:
            prev = keys[keys.index(first) - 1]
    if prev:
        ref_to_unit[r] = unit_of[prev]
        merged.append(r)
    else:
        uncovered.append(r)

hit, n = V.score(pairs, 'grc')
corr = length_correlation(pairs)
by_book = {}
for r in refs:
    bk = re.sub(r'[a-z]$', '', r.split()[-1].split('.')[0])
    d = by_book.setdefault(bk, [0, 0])
    d[0] += 1
    d[1] += 1 if r in ref_to_unit else 0
print(f'{len(merged)} sections share the English of the preceding marked section')
print(f'refs {len(refs)} translated {len(ref_to_unit)} coverage {len(ref_to_unit)/len(refs):.4f}')
print('uncovered', len(uncovered), 'e.g.', [r.split()[-1] for r in uncovered[:20]])
print('coverage by book:', ' '.join(f'{b}:{c}/{t}' for b, (t, c) in sorted(by_book.items(), key=lambda x: int(x[0]))))
print(f'name check {hit} on {n}; length correlation {corr}')
if DRY:
    from collections import defaultdict
    unc = defaultdict(list)
    for r in uncovered:
        unc[r.split()[-1].split('.')[0]].append(r.split()[-1])
    for bk in sorted(unc, key=lambda x: (int(re.sub(r'\D', '', x)), x)):
        print(f'  uncovered in {bk} ({len(unc[bk])}):', ' '.join(unc[bk][:14]))
    # name check per book, on the pairs of that book
    by = defaultdict(list)
    for (g, e), r in zip(pairs, [r for r in refs if lookup_key(r) and lookup_key(r) in by_ref]):
        by[re.sub(r'[a-z]$', '', r.split()[-1].split('.')[0])].append((g, e))
    for bk in sorted(by, key=int):
        h, m = V.score(by[bk], 'grc')
        print(f'  names {bk}: {h} on {m}')
if DRY:
    sys.exit(0)
write_aligned(
    out_dir, 'grc', 'cassius_dio.roman_history', units, ref_to_unit,
    attribution='Earnest Cary (Loeb Classical Library, 1914 to 1927); '
                'transcription by Bill Thayer, LacusCurtius',
    license='Public domain in the United States (Loeb volumes of 1914 to 1927; '
            'copyright lapsed or was not renewed, per LacusCurtius).',
    sources=[{
        'translator': 'Earnest Cary', 'year': 1927,
        'publisher': 'Harvard University Press / William Heinemann',
        'title': "Dio's Roman History (Loeb Classical Library), vols. 3 to 9",
        'mode': 'exact', 'ref_composition': ['book', 'chapter', 'section'],
        'source_url': 'https://penelope.uchicago.edu/Thayer/E/Roman/Texts/'
                      'Cassius_Dio/home.html',
        'pd_reason': 'published 1914 to 1927 (vols. 3 to 9), US public domain',
        'short_attribution': 'E. Cary (1914-1927)'}],
    confidence='high' if (hit or 0) >= 0.70 else 'medium',
    approximate=False, tess_refs=refs,
    notes=f'{len(merged)} sections whose number Thayer does not mark share the English of the preceding marked section of the same chapter; '
          f'the {len(uncovered)} uncovered references are the book tables of contents and sections Thayer\'s pages do not carry. '
          'Books 61 to 80 are cited by Boissevain\'s numbers on both sides.',
    name_check={'name_check_hit_rate': hit, 'name_check_n': n},
    verified_by='exact citation match; proper names; length correlation '
                f'{corr:.3f}' if corr is not None else 'exact citation match')
