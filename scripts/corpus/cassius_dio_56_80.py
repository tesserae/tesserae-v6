#!/usr/bin/env python3
"""Cassius Dio, Roman History, books 56 to 80, from the CLLG Freed Corpus.

The corpus held Dio's books 36 to 55 from the Perseus edition of Cary's Loeb
Greek, whose file ends at 55.9.4. The CLLG Freed Corpus (the TLG CD-ROM E
texts released as TEI, CC0 text, CC BY 4.0 citation structure) holds
Boissevain's edition of everything that survives (Cassii Dionis Cocceiani
historiarum Romanarum quae supersunt, Weidmann, 1895 to 1901), books 1 to 29,
30 to 35 and 36 to 80, under the same book, chapter and section numbers that
the Perseus text uses (Cary followed Boissevain), so the new book files join
the old ones without a change of numbering.

    cassius_dio_56_80.py CLLG_XML TEXTS_GRC_DIR OUT_DIR

Reads the .tess made by cllg_tei_to_tess.py from the CLLG file (run here), keeps
the lines of books 56 to 80, and writes one book file per book,
`cassius_dio.roman_history.part.<N>.tess`, plus a new whole-work file that is
the live whole file (books 36 to 55) with the new lines appended, so that the
whole file and the parts agree (check_whole_vs_parts.py).

Boissevain's double book numbers. Where the manuscripts' book divisions and
Boissevain's differ (his books 68 to 70 and 74 to 75), the TLG file carries a
second division with a letter, 68b, 69b, 70b, 74b, 75b and 75c, whose sections
are cited with the letter (75b.1.1). Those lines are kept with their own
citations and filed in the book file of the number (75b and 75c in part.75),
in the order of the edition, so that every book file carries a plain number.

Sigla. Boissevain marks the source of each excerpt in the margin (Xiph. for
Xiphilinus with the page and lines of Dindorf's edition, Zon. for Zonaras,
Exc. for the Excerpta Constantiniana, Petr. Patr., Suid., Joann. Antioch.),
and the TLG text carries those marks inline as Latin tokens. The converter's
rule drops runs of Latin tokens, and this script removes the few that remain
glued to Greek punctuation, so that no Latin letter is left in the lines.
"""
import os
import re
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = 'cass. dio'
FIRST, LAST = 56, 80
SIGLA = re.compile(
    r'\(?\s*(?:Xiph|χiph|Zon|Exc|Petr\.?\s*Patr|Suid|Joann\.?\s*Antioch|Dind|Mai)\.?'
    r'(?:\s*\d+(?:\s*,\s*\d+)?(?:\s*[—–-]\s*\d+(?:\s*,\s*\d+)?)?)*\s*[:.)]*\s*')
LATIN = re.compile(r'[A-Za-z]')
GREEK = re.compile(r'[\u0370-\u03FF\u1F00-\u1FFF]')
# Marks the first rule leaves: a gloss mark ("gl. 2."), a source mark typed with
# Greek look-alike letters ("εxc. ϝal. 227.", "ρ. ςt."), a cross-reference in
# parentheses ("c. 7, 3"), and any short token that mixes a Latin letter in.
MARKS = re.compile(
    r'(?:\bgl\.\s*\d+\.?)'
    r'|(?:[εΕ]xc\.\s*(?:[ϝFV]al\.|Vat\.|Val\.)?\s*\d*\.?)'
    r'|(?:\bρ\.\s*ςt\.)'
    r'|(?:,?\s*c\.\s*\d+(?:\s*,\s*\d+)*\s*(?=\)))'
    r'|(?:(?<!\S)[^\s]*[A-Za-z][^\s]*(?!\S))')


def book_of(ref):
    """'cass. dio 75b.1.1' -> (75, '75b'); None outside 56 to 80."""
    m = re.match(re.escape(TAG) + r' (\d+)([a-z]?)\.', ref)
    if not m:
        return None
    n = int(m.group(1))
    if not FIRST <= n <= LAST:
        return None
    return n, m.group(1) + m.group(2)


def clean(text):
    text = SIGLA.sub(' ', text)
    text = MARKS.sub(' ', text)
    text = text.replace('( ', '(').replace(' )', ')').replace('()', '')
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'\s+([,.:;·])', r'\1', text)
    return unicodedata.normalize('NFC', text)


def main():
    src, texts_dir, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    all_tess = os.path.join(out, 'cllg_all.tess')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'cllg_tei_to_tess.py'), src, all_tess, '--tag', TAG],
                       capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1])
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    books = {}
    order = []
    latin_left = []
    dropped = []
    for line in open(all_tess, encoding='utf-8'):
        line = line.rstrip('\n')
        ref, text = line[1:line.index('>')], line[line.index('>') + 1:].strip()
        b = book_of(ref)
        if not b:
            continue
        n, label = b
        text = clean(text)
        if LATIN.search(text):
            latin_left.append((ref, text))
        # A section that was only a source mark ("Exc. Val. 227.") is empty now.
        if not GREEK.search(text):
            dropped.append(ref)
            continue
        books.setdefault(n, []).append(f'<{ref}>\t{text}')
        if n not in order:
            order.append(n)
    stem = 'cassius_dio.roman_history'
    total = 0
    for n in sorted(books):
        path = os.path.join(out, f'{stem}.part.{n}.tess')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(books[n]) + '\n')
        total += len(books[n])
        print(f'part.{n}: {len(books[n])} lines')
    whole_src = os.path.join(texts_dir, stem + '.tess')
    old = open(whole_src, encoding='utf-8').read().rstrip('\n').split('\n')
    with open(os.path.join(out, stem + '.tess'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(old) + '\n')
        for n in sorted(books):
            fh.write('\n'.join(books[n]) + '\n')
    print(f'whole file: {len(old)} old lines + {total} new = {len(old) + total}')
    print(f'lines with Latin letters left: {len(latin_left)}')
    print(f'sections dropped as empty after cleaning: {len(dropped)} {dropped}')
    for ref, text in latin_left[:20]:
        print('  ', ref, '|', text[:160])


if __name__ == '__main__':
    main()
