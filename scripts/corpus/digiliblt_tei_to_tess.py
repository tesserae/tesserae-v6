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

Other editions have other layouts, so --mode picks a walker that reads the
whole body instead of the book and paragraph types above (added 5 December 2026
for the late prose authors; the default keeps the Martianus rule byte for byte):

    --mode cap   the units are the divs that hold paragraphs; citation is the
                 path of the n attributes (a div of type lib read as roman),
                 a div of type pr is "pr"; prose joined, verse as above
    --mode p     each <p> or verse line of a unit is one line, cited path.k
    --mode par   lines run from one <milestone unit="par" n="N"/> to the next,
                 cited N (verse lines N.v); --par-path puts the path before N
    --mode lb    each <lb/> ends a line, cited path.k (verse set in a <p>)
    --unit-labels A,B,..  labels for the unlabeled units, in order (else 1, 2 ..)
    --skip-type T         leave out divs of type T (the index) from lines and check
    --number-wrappers     a div with no n that only holds divs takes an ordinal too
    --drop-identical-divs leave out a div whose text repeats an earlier sibling's
A number the edition gives twice in a row (cap 5, cap 5) is read as the next
number, and the converter prints a note for it, as for every div left out.

In every --mode a unit longer than 2,000 characters is cut at sentence ends (a period, question mark or
exclamation mark followed by a space) into pieces of about 1,500 characters at most, never inside a
sentence, each cited <unit citation>.<k> with k from 1 (the verse lines of such a unit are numbered on from
the last piece). A unit of 2,000 characters or fewer stays whole. The default path, which only the
Martianus files use, does not cut, so its output is unchanged.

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


PARAGRAPH = TEI + 'milestone'


def tokens_of(el, out):
    """Flatten an element into text strings, ('PAR', n) and ('LB',) markers, dropped elements left out."""
    if el.text:
        out.append(el.text)
    for child in el:
        if child.tag in DROP:
            pass
        elif child.tag == TEI + 'lb':
            out.append(('LB',))
        elif child.tag == PARAGRAPH:
            if child.get('unit') == 'par':
                out.append(('PAR', child.get('n')))
        elif child.tag == TEI + 'gap':
            pass
        else:
            tokens_of(child, out)
        if child.tail:
            out.append(child.tail)


def clean(parts):
    return re.sub(r'\s+', ' ', ''.join(x for x in parts if isinstance(x, str))).strip()


BLOCKS = (TEI + 'p', TEI + 'salute', TEI + 'lg', TEI + 'l')


def convert_generic(source, mode, skip_type, par_path, unit_labels, number_wrappers=False, drop_identical=False,
                    notes=None):
    notes = notes if notes is not None else []
    dropped = set()

    def is_copy(div, ordinals):
        """True for a div whose text equals an earlier sibling's (a section the file holds twice)."""
        if not drop_identical:
            return False
        key = text_of(div)
        seen = ordinals.setdefault('seen', set())
        if key and key in seen:
            dropped.add(div)
            notes.append(f'div {div.get("type")} {div.get("n")} repeats the text of an earlier div and is left out')
            return True
        seen.add(key)
        return False
    root = ET.parse(source).getroot()
    body = root.find('.//' + TEI + 'body')
    lines = []
    labels = list(unit_labels)
    state = {'par': None}

    def label_of(div, ordinals):
        t, n = div.get('type'), div.get('n')
        if t == 'pr':
            ordinals['pr'] = ordinals.get('pr', 0) + 1
            return 'pr' if ordinals['pr'] == 1 else f"pr{ordinals['pr']}"
        if n:
            lab = arabic(n) if t == 'lib' else n
            # a number the edition gives twice in a row is a slip: the second takes the next number
            if lab.isdigit() and lab == ordinals.get('last'):
                lab = str(int(lab) + 1)
                notes.append(f'{t} number {n} given twice in a row, second read as {lab}')
            if lab.isdigit():
                ordinals['last'] = lab
            return lab
        return None

    def emit_unit(div, path):
        blocks = [c for c in div if c.tag in BLOCKS]
        if mode == 'cap':
            prose, verse = [], 0
            for b in blocks:
                if b.tag == TEI + 'lg' or b.tag == TEI + 'l':
                    for ln in ([b] if b.tag == TEI + 'l' else b.iter(TEI + 'l')):
                        t = text_of(ln)
                        if t:
                            verse += 1
                            lines.append((path[0], '.'.join(path + [str(verse)]), t))
                else:
                    t = text_of(b)
                    if t:
                        prose.append(t)
            if prose:
                idx = len(lines)
                while idx > 0 and lines[idx - 1][1].startswith('.'.join(path) + '.') and lines[idx - 1][1].count('.') == len(path):
                    idx -= 1
                lines.insert(idx, (path[0], '.'.join(path), ' '.join(prose)))
        elif mode == 'p':
            k = 0
            for b in blocks:
                for el in ([b] if b.tag != TEI + 'lg' else list(b.iter(TEI + 'l'))):
                    t = text_of(el)
                    if t:
                        k += 1
                        lines.append((path[0], '.'.join(path + [str(k)]), t))
        elif mode == 'lb':
            k = 0
            toks = []
            for b in blocks:
                tokens_of(b, toks)
            seg = []
            for tk in toks + [('LB',)]:
                if isinstance(tk, tuple):
                    if tk[0] == 'LB':
                        t = clean(seg)
                        seg = []
                        if t:
                            k += 1
                            lines.append((path[0], '.'.join(path + [str(k)]), t))
                else:
                    seg.append(tk)

    def walk(div, path, ordinals):
        if is_copy(div, ordinals):
            return
        subdivs = [c for c in div if c.tag == TEI + 'div' and not (skip_type and c.get('type') == skip_type)]
        has_blocks = any(c.tag in BLOCKS for c in div)
        lab = label_of(div, ordinals)
        if lab is None and (has_blocks or number_wrappers):
            ordinals['unit'] = ordinals.get('unit', 0) + 1
            lab = labels.pop(0) if labels else str(ordinals['unit'])
        here = path + [lab] if lab is not None else path
        if has_blocks and mode != 'par':
            emit_unit(div, here or ['1'])
        sub_ord = {}
        for sd in subdivs:
            walk(sd, here, sub_ord)

    def par_walk():
        # lines run from one paragraph milestone to the next; verse lines follow their paragraph's prose
        cur = {'n': None, 'prose': [], 'verse': [], 'path': []}
        used = set()
        last = {}

        def flush():
            if cur['n'] is None and not cur['prose'] and not cur['verse']:
                return
            num = str(cur['n'] if cur['n'] is not None else 0)
            if (tuple(cur['path']), num) in used:
                # a number the edition gives again: the paragraph is cited as a sub-number of the one before it
                prev = last.get(tuple(cur['path']), num)
                i = 1
                while (tuple(cur['path']), f'{prev}.{i}') in used:
                    i += 1
                notes.append(f'paragraph number {".".join(cur["path"] + [num])} given twice, second cited {prev}.{i}')
                num = f'{prev}.{i}'
            else:
                last[tuple(cur['path'])] = num
            used.add((tuple(cur['path']), num))
            base = '.'.join(cur['path'] + [num])
            if cur['prose']:
                lines.append((base.split('.')[0], base, clean(cur['prose'])))
            for i, v in enumerate(cur['verse'], 1):
                lines.append((base.split('.')[0], f'{base}.{i}', v))
            cur.update(prose=[], verse=[])

        def feed(el, path):
            if el.tag in DROP or el.tag == TEI + 'gap':
                return
            if el.tag == TEI + 'div':
                if skip_type and el.get('type') == skip_type:
                    return
                if is_copy(el, state.setdefault('ord', {})):
                    return
                lab = label_of(el, state['ord'])
                np = path + [lab] if (par_path and lab is not None) else path
                flush()
                cur['n'] = None
                for c in el:
                    feed(c, np)
                flush()
                cur['n'] = None
                return
            if el.tag == TEI + 'l':
                t = text_of(el)
                if t:
                    cur['verse'].append(t)
                return
            cur['path'] = path
            toks = []
            if el.tag in BLOCKS or el.tag == TEI + 'lg':
                if el.tag == TEI + 'lg':
                    for c in el:
                        feed(c, path)
                    return
                tokens_of(el, toks)
                for tk in toks:
                    if isinstance(tk, tuple):
                        if tk[0] == 'PAR':
                            flush()
                            cur['n'] = tk[1]
                            cur['path'] = path
                    else:
                        cur['prose'].append(tk)
                cur['prose'].append(' ')
        for c in body:
            feed(c, [])
        flush()

    if mode == 'par':
        par_walk()
    else:
        sub_ord = {}
        for d in body:
            if d.tag == TEI + 'div' and not (skip_type and d.get('type') == skip_type):
                walk(d, [], sub_ord)

    def count(el):
        if el in dropped or (el.tag == TEI + 'div' and skip_type and el.get('type') == skip_type):
            return 0
        if el.tag in DROP:
            return 0
        n = len(LETTERS.findall(el.text or ''))
        for c in el:
            n += count(c) + len(LETTERS.findall(c.tail or ''))
        return n
    empty = [c for _, c, t in lines if not LETTERS.search(t)]
    if empty:
        notes.append(f'{len(empty)} line(s) without a letter left out: {", ".join(empty[:5])}')
        lines[:] = [x for x in lines if LETTERS.search(x[2])]
    return lines, count(body), sum(len(LETTERS.findall(t)) for _, _, t in lines)


LONG_LINE = 2000
PIECE = 1500
SENTENCE_END = re.compile(r'(?<=[.?!]) ')


def split_long_lines(lines, notes):
    """Cut a unit over LONG_LINE characters at sentence ends into pieces of about PIECE characters.

    A piece is cited <unit citation>.<k> with k from 1. A sentence is never cut, so a single sentence
    over PIECE stays one piece. Verse lines that follow their unit's prose and are cited <unit>.<v> move up
    by the number of pieces, so the citations of the unit stay unique and run on.
    """
    out = []
    shift = None      # (unit citation, number of pieces) while its verse lines follow
    for book, cit, text in lines:
        if shift is not None:
            unit, n = shift
            head, _, tail = cit.rpartition('.')
            if head == unit and tail.isdigit():
                out.append((book, f'{unit}.{int(tail) + n}', text))
                continue
            shift = None
        if len(text) <= LONG_LINE:
            out.append((book, cit, text))
            continue
        pieces, cur = [], ''
        for sent in SENTENCE_END.split(text):
            if cur and len(cur) + 1 + len(sent) > PIECE:
                pieces.append(cur)
                cur = sent
            else:
                cur = f'{cur} {sent}' if cur else sent
        pieces.append(cur)
        for k, piece in enumerate(pieces, 1):
            out.append((book, f'{cit}.{k}', piece))
        shift = (cit, len(pieces))
        notes.append(f'{cit} ({len(text)} characters) cut into {len(pieces)} pieces')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('source')
    ap.add_argument('out_dir')
    ap.add_argument('--stem', required=True)
    ap.add_argument('--tag', required=True, help='citation prefix inside the angle brackets, e.g. "mart. cap."')
    ap.add_argument('--book-type', default='lib')
    ap.add_argument('--unit-type', default='cap')
    ap.add_argument('--no-parts', action='store_true')
    ap.add_argument('--mode', choices=['cap', 'p', 'par', 'lb'])
    ap.add_argument('--par-path', action='store_true')
    ap.add_argument('--unit-labels', default='')
    ap.add_argument('--skip-type', default=None)
    ap.add_argument('--number-wrappers', action='store_true', help='unlabeled divs that only hold divs take an ordinal')
    ap.add_argument('--drop-identical-divs', action='store_true', help='leave out a div repeating an earlier sibling')
    a = ap.parse_args()

    if a.mode:
        notes = []
        lines, src_letters, out_letters = convert_generic(
            a.source, a.mode, a.skip_type, a.par_path, [x for x in a.unit_labels.split(',') if x],
            a.number_wrappers, a.drop_identical_divs, notes)
        lines = split_long_lines(lines, notes)
        print(f'{sum(1 for n in notes if n.endswith("pieces"))} units over {LONG_LINE} characters cut at sentence ends')
        for n in notes:
            print('note:', n)
    else:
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
