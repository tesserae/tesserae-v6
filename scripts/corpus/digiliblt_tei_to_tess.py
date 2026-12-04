#!/usr/bin/env python3
"""A digilibLT TEI edition (Università del Piemonte Orientale) into .tess files.

    digiliblt_tei_to_tess.py SOURCE.xml OUT_DIR --stem author.work --tag "abbr."
                             [--book-type lib] [--unit-type cap] [--no-parts]

Written 4 December 2026 for Martianus Capella, De nuptiis (DLT000355), whose
body is <div type="lib" n="B"> (a book) holding <div type="cap" n="C"> (the
numbered paragraph of the reference edition), each paragraph made of <p>
prose and <lg><l> verse. The line rule:

- a prose paragraph is one .tess line, cited B.C; several <p> in one
  paragraph are joined with a space;
- a verse line is one .tess line, cited B.C.n with n counted from 1 within
  the paragraph (digilibLT gives <l> no number);
- <del> (text the editor deletes) is left out; <supplied>, <unclear>,
  <foreign>, <num> and <hi> keep their text; <gap> gives nothing; <lb/>
  is a space; <head> (book titles) is dropped; <milestone> is ignored.

Writes OUT_DIR/<stem>.tess and, unless --no-parts, OUT_DIR/<stem>.part.B.tess
per book, the whole file kept beside the parts as Herodotus is filed. Prints
the letter check (letters of the body outside <del> against letters of the
lines), the line counts and any duplicate citation, and exits 1 when the
letters differ or a citation repeats.
"""
import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

TEI = '{http://www.tei-c.org/ns/1.0}'
DROP = {TEI + 'del', TEI + 'note', TEI + 'head'}
LETTERS = re.compile(r'[A-Za-zÀ-ɏͰ-Ͽἀ-῿]')


def text_of(el):
    """The text of an element with the dropped elements left out and <lb/> as a space."""
    parts = []

    def walk(e):
        if e.tag in DROP:
            return
        if e.tag == TEI + 'lb':
            parts.append(' ')
        elif e.tag == TEI + 'gap':
            pass
        if e.text and e.tag not in (TEI + 'gap',):
            parts.append(e.text)
        for child in e:
            walk(child)
            if child.tail:
                parts.append(child.tail)
    if el.text:
        parts.append(el.text)
    for child in el:
        walk(child)
        if child.tail:
            parts.append(child.tail)
    return re.sub(r'\s+', ' ', ''.join(parts)).strip()


def letters_outside_del(el):
    n = 0
    if el.tag in DROP:
        return 0
    if el.text:
        n += len(LETTERS.findall(el.text))
    for child in el:
        n += letters_outside_del(child)
        if child.tail:
            n += len(LETTERS.findall(child.tail))
    return n


ROMAN = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100}


def arabic(n):
    """A division number as digits: digilibLT numbers the books of Martianus 1, 2, 3, IV ... IX."""
    n = (n or '').strip()
    if n.isdigit() or not n or any(ch not in ROMAN for ch in n.upper()):
        return n
    total = 0
    values = [ROMAN[ch] for ch in n.upper()]
    for i, v in enumerate(values):
        total += -v if i + 1 < len(values) and values[i + 1] > v else v
    return str(total)


def convert(source, book_type, unit_type, tag):
    root = ET.parse(source).getroot()
    body = root.find('.//' + TEI + 'body')
    lines = []  # (book, citation, text)
    for book in body.iter(TEI + 'div'):
        if book.get('type') != book_type:
            continue
        b = arabic(book.get('n'))
        for unit in book.iter(TEI + 'div'):
            if unit.get('type') != unit_type:
                continue
            c = unit.get('n')
            prose = []
            verse = 0
            for child in unit:
                if child.tag == TEI + 'p':
                    t = text_of(child)
                    if t:
                        prose.append(t)
                elif child.tag == TEI + 'lg':
                    for line in child.iter(TEI + 'l'):
                        t = text_of(line)
                        if t:
                            verse += 1
                            lines.append((b, f'{b}.{c}.{verse}', t))
                elif child.tag == TEI + 'l':
                    t = text_of(child)
                    if t:
                        verse += 1
                        lines.append((b, f'{b}.{c}.{verse}', t))
            if prose:
                # the prose of a paragraph stands first in its citation order, before its verse
                idx = len(lines)
                while idx > 0 and lines[idx - 1][1].startswith(f'{b}.{c}.'):
                    idx -= 1
                lines.insert(idx, (b, f'{b}.{c}', ' '.join(prose)))
    src_letters = letters_outside_del(body)
    out_letters = sum(len(LETTERS.findall(t)) for _, _, t in lines)
    return lines, src_letters, out_letters


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('source')
    ap.add_argument('out_dir')
    ap.add_argument('--stem', required=True)
    ap.add_argument('--tag', required=True, help='citation prefix inside the angle brackets, e.g. "mart. cap."')
    ap.add_argument('--book-type', default='lib')
    ap.add_argument('--unit-type', default='cap')
    ap.add_argument('--no-parts', action='store_true')
    a = ap.parse_args()

    lines, src_letters, out_letters = convert(a.source, a.book_type, a.unit_type, a.tag)
    cits = [c for _, c, _ in lines]
    dups = sorted({c for c in cits if cits.count(c) > 1})
    os.makedirs(a.out_dir, exist_ok=True)
    whole = os.path.join(a.out_dir, a.stem + '.tess')
    with open(whole, 'w', encoding='utf-8') as fh:
        for _, c, t in lines:
            fh.write(f'<{a.tag} {c}>\t{t}\n')
    books = []
    if not a.no_parts:
        for b in dict.fromkeys(bk for bk, _, _ in lines):
            books.append(b)
            with open(os.path.join(a.out_dir, f'{a.stem}.part.{b}.tess'), 'w', encoding='utf-8') as fh:
                for bk, c, t in lines:
                    if bk == b:
                        fh.write(f'<{a.tag} {c}>\t{t}\n')
    verse = sum(1 for _, c, _ in lines if c.count('.') == 2)
    ratio = out_letters / src_letters if src_letters else 0
    print(f'{len(lines)} lines ({verse} verse, {len(lines) - verse} prose) in {len(books) or 1} book files; '
          f'letters in source body outside <del> {src_letters}, in lines {out_letters} ({ratio:.4f}); '
          f'duplicate citations {len(dups)}{" " + str(dups[:5]) if dups else ""}')
    sys.exit(1 if dups or abs(ratio - 1.0) > 0.001 else 0)


if __name__ == '__main__':
    main()
