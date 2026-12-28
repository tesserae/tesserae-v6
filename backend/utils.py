"""
Tesserae V6 - Utility Functions
"""
import os
import re
import json
import logging
import unicodedata
from functools import lru_cache

from backend import fspaths

logger = logging.getLogger(__name__)


def strip_hebrew_pointing(text):
    """Strip Hebrew niqqud (vowel points) and cantillation marks (te'amim) so an
    unpointed query can be matched against pointed corpus text.

    Keeps the consonantal skeleton, drops maqaf (Hebrew hyphen -> space). NFC
    normalized. This mirrors the diacritic stripping in the Hebrew processor but
    is kept here, free of the optional Hebrew plugin, so the exact-match layer
    can normalize both sides even when the plugin is not loaded.
    """
    if not text:
        return text
    text = unicodedata.normalize('NFC', text)
    # niqqud + cantillation: U+0591-U+05BD, U+05BF-U+05C7
    text = re.sub('[֑-ֽֿ-ׇ]', '', text)
    # maqaf (U+05BE) -> space so hyphen-joined words compare as separate words
    text = text.replace('־', ' ')
    return text


def infer_coptic_dialect(filename, author=None):
    """Infer the Coptic dialect (sahidic / bohairic) for a text.

    The corpus labels dialect two ways: an override display_author of "Bohairic
    Coptic" / "Sahidic Coptic" (authoritative for the biblical translations), and
    a filename prefix (bohairic.*, sahidic.*/sahidica.*). Shenoute and Besa, and
    the wider literary corpus (saints' lives, martyrdoms, apophthegmata, pseudo-
    homilies) are Sahidic. Bohairic texts are always explicitly prefixed, so the
    safe default for a Coptic text with no Bohairic signal is Sahidic.

    Returns 'sahidic', 'bohairic', or None (not a recognizable Coptic id).
    """
    name = (filename or '').lower()
    auth = (author or '').lower()
    if 'bohairic' in auth or name.startswith('bohairic.') or name.startswith('bohairic_'):
        return 'bohairic'
    return 'sahidic'


def _fold_latin_letters(escaped_word):
    """u and v, i and j made interchangeable in an escaped regex word.

    Latin texts in the corpus spell the same word "virum", "uirum" and, in
    capitals, "VIRVMQVE" (Martial 8.55.19), and a reader types any of them.
    re.escape leaves letters alone, so each letter can be widened here."""
    out = []
    for ch in escaped_word:
        low = ch.lower()
        if low in ('u', 'v'):
            out.append('[uv]')
        elif low in ('i', 'j'):
            out.append('[ij]')
        else:
            out.append(ch)
    return ''.join(out)


def exact_query_words(query, language=None):
    """The escaped regex pieces of an exact phrase, one per query word, with
    u/v and i/j folded for Latin. Shared by the phrase pattern and the
    line-search prefilter so the two match at the same places."""
    query = unicodedata.normalize('NFC', query or '')
    words = [re.escape(w) for w in query.split()]
    if language == 'la':
        words = [_fold_latin_letters(w) for w in words]
    return words


def exact_phrase_pattern(query, language=None):
    """Compile the regex for an *exact* line-search phrase.

    Each query word must START at a word boundary, so a query word is not matched
    inside a longer word: "quot annis" no longer matches "ali-quot annis". Words
    are joined by whitespace. There is deliberately NO trailing boundary, so a
    final word may carry a Latin enclitic — "arma virum" still matches "arma
    virum-que cano" (the canonical arma-virum reference match). Unicode-aware
    (\\b/\\w cover Greek and Coptic). For Latin (`language` 'la') u and v,
    i and j are interchangeable, so "arma virum" also matches "ARMA VIRVMQVE".
    Returns a compiled case-insensitive pattern, or None for an empty query.
    """
    words = exact_query_words(query, language)
    if not words:
        return None
    return re.compile(r'\s+'.join(r'\b' + w for w in words), re.IGNORECASE)


# ---------------------------------------------------------------------------
# Literal prefilter for exact phrases (Line Search speed job, 2026-10-24).
#
# exact_phrase_pattern is case-insensitive, and the regex engine's idea of
# "the same letter" is: equal after simple lower-casing, or listed in the
# engine's own table of extra equivalents (long s and s, final sigma and
# sigma, and so on). exact_prefold puts a text in a form where two characters
# the engine treats as equal are the same character, so a plain str.find on
# the folded text can say, before any regex runs, that a file cannot hold a
# word. The test only ever rejects a file the regex would also reject.
# ---------------------------------------------------------------------------

# str.lower() gives more than one character for these, which would shift the
# folded text against the original, so a text holding one skips the prefilter.
_PREFOLD_UNSAFE = ('İ',)


def _build_prefold_table():
    try:
        from re import _casefix
        extra = dict(_casefix._EXTRA_CASES)
    except Exception:
        return None
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for code, others in extra.items():
        for o in others:
            parent[find(o)] = find(code)
    classes = {}
    for code in list(parent):
        classes.setdefault(find(code), []).append(code)
    table = {}
    for members in classes.values():
        canon = chr(min(members))
        for m in members:
            if chr(m) != canon:
                table[chr(m)] = canon
    return table


_PREFOLD_TABLE = _build_prefold_table()


def exact_prefold(text):
    """Lower-cased text with the regex engine's case equivalents merged, or None
    when the text cannot be folded safely (see _PREFOLD_UNSAFE) or the engine's
    table is unavailable. The result has one character for each character of
    `text`, in the same order."""
    if _PREFOLD_TABLE is None:
        return None
    for ch in _PREFOLD_UNSAFE:
        if ch in text:
            return None
    key = text.lower()
    if not key.isascii():
        for member, canon in _PREFOLD_TABLE.items():
            if member in key:
                key = key.replace(member, canon)
    return key


def exact_prefold_latin(text):
    """exact_prefold with the Latin u/v and i/j fold applied (u becomes v, j becomes i), or None.

    exact_phrase_pattern treats u and v, i and j as one letter for Latin, so a
    Latin file is kept in this form and a Latin query word is put in it too.
    One spelling per word then stands for all of its u/v and i/j spellings."""
    key = exact_prefold(text)
    if key is None:
        return None
    return key.replace('u', 'v').replace('j', 'i')


def exact_prefilter_plan(query, language=None):
    """What a file's folded text must hold for an exact phrase to match in it.

    Returns None when the phrase cannot be tested (empty query, or a query
    character exact_prefold cannot fold), else a dict:
      pieces   the regex piece of each query word (exact_query_words)
      widths   the length of each word in characters; every query character
               matches exactly one character of the text
      needles  each word in the folded form of the file keys (Latin: u/v and
               i/j merged), so `needle in key` is a necessary condition
      latin    True when the keys are the Latin form
    A file whose key lacks any needle cannot match the phrase pattern."""
    query = unicodedata.normalize('NFC', query or '')
    words = query.split()
    if not words:
        return None
    latin = language == 'la'
    fold = exact_prefold_latin if latin else exact_prefold
    needles = []
    for word in words:
        needle = fold(word)
        if needle is None:
            return None
        needles.append(needle)
    return {'pieces': exact_query_words(query, language), 'widths': [len(w) for w in words],
            'needles': needles, 'latin': latin}


def exact_search_text(text):
    """NFC-normalize a text line before matching it against an exact_phrase_pattern.

    Keeps the query side and the corpus side in the same Unicode form so Greek
    phrases match regardless of NFC/NFD or oxia/tonos encoding in the source text.
    """
    return unicodedata.normalize('NFC', text or '')


OVERRIDES_PATH = os.path.join(os.path.dirname(__file__), 'text_metadata_overrides.json')
PROVENANCE_PATH = os.path.join(os.path.dirname(__file__), 'text_provenance.json')

_overrides_cache = None
_overrides_mtime = 0
_provenance_cache = None
_provenance_mtime = 0

def load_provenance(force_reload=False):
    """Load text provenance data from JSON with caching."""
    global _provenance_cache, _provenance_mtime
    try:
        if not os.path.exists(PROVENANCE_PATH):
            return {"sources": {}, "texts": {}}
            
        mtime = os.path.getmtime(PROVENANCE_PATH)
        if not force_reload and _provenance_cache is not None and mtime == _provenance_mtime:
            return _provenance_cache
            
        with open(PROVENANCE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        # Ensure the structure is correct
        # If it's a flat dict with text keys, or if it has 'sources' but not 'texts'
        if "texts" not in data:
            # We want to keep all top-level keys EXCEPT 'sources' and metadata keys
            texts_dict = {k: v for k, v in data.items() if k not in ("sources", "_description", "_format")}
            data = {"sources": data.get("sources", {}), "texts": texts_dict}

        # Pre-build a normalized (NFC) index for O(1) fallback lookups
        norm_index = {}
        for k, v in data["texts"].items():
            norm_index.setdefault(unicodedata.normalize('NFC', k), v)
        data["_norm_index"] = norm_index

        _provenance_cache = data
        _provenance_mtime = mtime
        return _provenance_cache
    except Exception as e:
        logger.warning(f"Could not load text provenance: {e}")
        return {"sources": {}, "texts": {}}

def resolve_text_path(texts_dir, language, text_id):
    """Resolve a text file path, handling Unicode normalization mismatches.

    Guards against directory traversal by ensuring the resolved path stays
    within texts_dir/language. Returns the real path string or None.
    """
    base_dir = fspaths.realpath(texts_dir)
    lang_dir = fspaths.realpath(os.path.join(base_dir, language))

    # Reject traversal outside texts_dir
    try:
        if os.path.commonpath([base_dir, lang_dir]) != base_dir:
            return None
    except ValueError:
        return None

    if not fspaths.isdir(lang_dir):
        return None

    # 1. Try direct match first. Every file call goes through bytes paths
    # (backend/fspaths.py), so a Greek file name works under any locale.
    try:
        direct_path = fspaths.realpath(os.path.join(lang_dir, text_id))
        try:
            if os.path.commonpath([lang_dir, direct_path]) != lang_dir:
                return None
        except ValueError:
            return None
        if fspaths.exists(direct_path):
            return fspaths.native_path(direct_path)
    except (OSError, UnicodeError):
        direct_path = None

    # 2. Try normalized match (NFC) against the raw directory entries, which
    # recovers a name whose Unicode form differs from the one asked for.
    target_norm = unicodedata.normalize('NFC', text_id)
    try:
        for filename in fspaths.listdir_text(lang_dir):
            if unicodedata.normalize('NFC', filename) == target_norm:
                return fspaths.native_path(os.path.join(lang_dir, filename))
    except OSError:
        pass

    return None

def load_metadata_overrides(force_reload=False):
    global _overrides_cache, _overrides_mtime
    try:
        mtime = os.path.getmtime(OVERRIDES_PATH)
        if not force_reload and _overrides_cache is not None and mtime == _overrides_mtime:
            return _overrides_cache
        with open(OVERRIDES_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        _overrides_cache = {k: v for k, v in data.items() if not k.startswith('_')}
        _overrides_mtime = mtime
        return _overrides_cache
    except Exception as e:
        logger.warning(f"Could not load metadata overrides: {e}")
        return {}

def save_metadata_overrides(overrides):
    global _overrides_cache, _overrides_mtime
    try:
        with open(OVERRIDES_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {}
    except Exception as e:
        logger.warning(f"Could not load existing metadata overrides: {e}")
        data = {}
    meta_keys = {k: v for k, v in data.items() if k.startswith('_')}
    meta_keys['_last_updated'] = __import__('datetime').date.today().isoformat()
    merged = {**meta_keys, **overrides}
    with open(OVERRIDES_PATH, 'w', encoding='utf-8') as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)
    _overrides_cache = overrides
    _overrides_mtime = os.path.getmtime(OVERRIDES_PATH)

def get_override(text_id):
    overrides = load_metadata_overrides()
    return overrides.get(text_id, {})


def normalize_author_date_key(value):
    """Normalize author keys used in author_dates.json lookups."""
    return (value or '').strip().lower().replace(' ', '_').replace('.', '_').replace('-', '_')


def enrich_metadata_with_author_dates(metadata, author_dates):
    """Fill year/era from author_dates when they are not already set on metadata."""
    if metadata is None:
        return metadata

    author_key = metadata.get('author_key', '')
    normalized_author_key = normalize_author_date_key(author_key)
    # A work may carry its own date ("anonymus.carmen_de_pippino"), which wins
    # over its author's: anonymous works share one author key but not one date.
    from backend.work_names import base_work
    work_key = base_work(metadata.get('work_key') or '')
    work_info = author_dates.get(f'{author_key}.{work_key}') if work_key else None
    author_info = work_info or (
        author_dates.get(author_key)
        or author_dates.get(author_key.lower())
        or author_dates.get(normalized_author_key)
        or {}
    )

    if 'year' not in metadata:
        metadata['year'] = author_info.get('year')
    if 'era' not in metadata:
        metadata['era'] = author_info.get('era')

    return metadata

def set_override(text_id, fields):
    overrides = load_metadata_overrides()
    if not fields or all(v == '' or v is None for v in fields.values()):
        overrides.pop(text_id, None)
    else:
        clean = {k: v for k, v in fields.items() if v is not None and v != ''}
        if clean:
            overrides[text_id] = clean
        else:
            overrides.pop(text_id, None)
    save_metadata_overrides(overrides)

def load_corpus(directory):
    """Load all .tess files from a directory"""
    texts = []
    if not fspaths.exists(directory):
        return texts
    
    for filename in fspaths.listdir_text(directory):
        if filename.endswith('.tess'):
            filepath = os.path.join(directory, filename)
            metadata = get_text_metadata(filepath)
            texts.append(metadata)
    
    return texts

def clean_cts_reference(ref):
    """Clean CTS URN references to extract readable locus
    e.g., 'urn:cts:latinLit:stoa0040.stoa001.opp-lat1.1.1' -> '1.1'
    """
    if not ref:
        return ref
    
    if 'urn:cts:' in ref:
        parts = ref.split('.')
        numeric_parts = []
        for p in reversed(parts):
            if p and (p.isdigit() or re.match(r'^\d+[a-z]?$', p)):
                numeric_parts.insert(0, p)
            else:
                break
        if numeric_parts:
            return '.'.join(numeric_parts)

    return ref


def format_short_locus(raw_ref):
    """The short locus of a raw reference tag (see _format_short_locus).

    Remembered per reference string: a large comparison formats the same few
    thousand references once for every result row that carries them, and the
    answer depends on the string alone. An argument that cannot be a cache
    key is formatted directly.
    """
    try:
        return _format_short_locus_cached(raw_ref)
    except TypeError:
        return _format_short_locus(raw_ref)


@lru_cache(maxsize=262144, typed=True)
def _format_short_locus_cached(raw_ref):
    return _format_short_locus(raw_ref)


def _format_short_locus(raw_ref):
    """Canonical short-locus formatter shared across languages.

    Turns the raw content of a .tess ``<...>`` reference tag into the bare locus
    that the rest of the site shows (author/work come from metadata elsewhere).
    Handles the formats that otherwise leak edition/text-id debris:

      - CTS-URN LXX refs:  "septuaginta.tlg001 urn:cts:greekLit:tlg0527.tlg001
        .1st1K-grc1.35.23"  ->  "35.23"
      - Hebrew full-text-id refs:  "hebrew_bible.isaiah.34.11"  ->  "34.11"
      - Already-bare loci ("1.560", "hom. il. 1.1")  ->  unchanged locus token.

    Never raises; returns '' for an empty ref.
    """
    if not raw_ref:
        return ''
    ref = str(raw_ref).strip()
    tail = ref.split()[-1] if ref.split() else ref

    # One corpus text (Aristotle's Divisiones Aristoteleae) cites by section
    # AND column, encoded in the tag as "A.18_col2" -- no other .tess file
    # uses this convention. Render the column marker with a space instead of
    # carrying the underscore into display ("A.18 col. 2").
    tail = re.sub(r'_col(\d+)\b', r' col. \1', tail)

    # The Ennius Annales file labels fragments of uncertain book "sedinc.N" (sedis
    # incertae) and of uncertain work "opinc.N" (operis incerti), N being
    # Skutsch's number. Without this the numeric rule below keeps only "N",
    # which reads as an ordinary line and hides that the book is unknown.
    m = re.match(r'^(sedinc|opinc)\.(\d+[a-z]?)$', tail)
    if m:
        return ('%s (book uncertain)' % m.group(2)) if m.group(1) == 'sedinc' else ('uncertain work %s' % m.group(2))

    # CTS URN anywhere in the tail: reuse the URN-aware cleaner.
    if 'urn:cts:' in tail:
        return clean_cts_reference(tail)

    # Dotted id with a trailing numeric locus and a non-numeric prefix (a text id
    # or author/work): keep only the trailing numeric run ("hebrew_bible.isaiah
    # .34.11" -> "34.11"). If every segment is numeric it is already a bare locus.
    segs = tail.split('.')
    numeric = []
    for i in range(len(segs) - 1, -1, -1):
        s = segs[i]
        if s and re.match(r'^\d+[a-z]?$', s):
            numeric.insert(0, s)
        elif numeric and re.match(r'^[IVXLCDM]{1,5}$', s):
            # A Roman-numeral level ahead of numeric ones is part of the locus
            # (the plays: "hamlet III.1.66" is act, scene and line), not a
            # text-id prefix. It used to be cut, so the card read "1.66"
            # (2026-10-18).
            numeric.insert(0, s)
        elif numeric and re.search(r'\d', s):
            # A level that carries a digit with letters or marks around it is
            # part of the locus too: Valerius Maximus "1.7(ext).10" (the
            # external examples of a chapter), Alcaeus "306(1).2", Porphyry
            # "3.284col1.4". It used to be cut, so the page read "10"
            # (2026-12-27, coordination #23).
            numeric.insert(0, s)
        elif (numeric and i > 0 and re.match(r'^[A-Za-z*]{1,10}$', s)
              and re.match(r'^\d+[a-z]?$', segs[i - 1])):
            # A short word between two numbered levels is a label inside the
            # locus, not a text id: "1.pr.1" (a preface), "1.Def.1" (Euclid's
            # definitions), "1.prologus.1" (Phaedrus), "7.fragments.3"
            # (Strabo). A word with no numbered level before it stays a text
            # id and is cut ("hebrew_bible.isaiah.34.11" -> "34.11").
            numeric.insert(0, s)
        else:
            break
    if numeric and len(numeric) < len(segs):
        return '.'.join(numeric)

    return tail


def cite_display(metadata, display, locus):
    """The display name a citation uses. A book file whose part label is
    "Book N" (or the bare number N) and whose locus already begins with that N
    would name the book twice ("Thucydides, Peloponnesian War, Book 2 2.57.1"):
    the whole work is cited instead. A part with a name (Genesis, vespasian,
    books_21-30) keeps its label. Shared by build_citation and the rare-words
    row builder, so the two can never disagree."""
    try:
        part_num = str(metadata.get('part_num') or '')
        part = str(metadata.get('part') or '')
        if (metadata.get('is_part') and part_num.isdigit()
                and re.fullmatch(r'(?:[A-Za-z]+\s+)?%d' % int(part_num), part)
                and re.match(r'%d(?:\.|$)' % int(part_num), locus or '')):
            return f"{metadata['author']}, {metadata['work']}"
    except Exception:
        pass
    return display


def build_citation(text_id, ref):
    """The server's one citation string for a result row: "<Author>, <Work
    title> <locus>", built from `get_text_metadata(text_id)` and
    `format_short_locus(ref)`.

    This is the single source of truth issue #566 asks for: every endpoint
    that used to hand the browser a raw `.tess` tag and let
    `formatReference`/`expandLocus` guess the author, work and locus from it
    (right for texts in their hand-kept abbreviation tables, debris for
    everything else -- doubled dots, raw file ids, CTS URNs) now calls this
    instead, the way Line Search's citation has always been built.

    `text_id` is the filename (with or without the .tess suffix, with or
    without a directory -- get_text_metadata only reads the basename) and
    `ref` is the raw tag content. Never raises: a metadata or locus failure
    falls back to the bare text_id plus whatever format_short_locus could
    make of ref, so a citation always renders as *something* rather than
    breaking the row that needed it.
    """
    try:
        metadata = get_text_metadata(text_id)
        display = metadata.get('display_name') or metadata.get('author') or text_id
    except Exception:
        metadata = {}
        display = text_id
    try:
        locus = format_short_locus(ref)
    except Exception:
        locus = str(ref or '')
    display = cite_display(metadata, display, locus)
    return f"{display} {locus}".strip() if locus else display


_REF_WS = re.compile(r'\s+')
_REF_DOTS_BEFORE_LOCUS = re.compile(r'\.{2,}(?=\S)')
_REF_DOTS = re.compile(r'\.{2,}')


def normalize_ref(ref):
    """Tidy a raw .tess reference tag for display, keeping its shape.

    Fifty-four corpus files carry malformed tags: a double space in Plautus and
    the Senecan tragedies ("pl. poen.  1"), a doubled period in Sallust and two
    Hippocratic works ("sal.  Cat..58.15", where the second period stands in for
    the space before the locus). The website's short-locus formatter drops the
    prefix and never shows the damage; the connector hands the whole tag to the
    agent, which quoted "sal. Cat..58.15" back to the user.

      "sal.  Cat..58.15"  ->  "sal. Cat. 58.15"
      "pl. poen.  1"      ->  "pl. poen. 1"
      "hom. il. 1.1"      ->  unchanged

    Lookups that take a reference back (passage lines) accept either form, so
    an agent can hand a cleaned reference straight back. Never raises; an
    empty or non-string value comes back unchanged.
    """
    if not ref or not isinstance(ref, str):
        return ref
    s = _REF_WS.sub(' ', ref.strip())
    s = _REF_DOTS_BEFORE_LOCUS.sub('. ', s)
    s = _REF_DOTS.sub('.', s)
    return _REF_WS.sub(' ', s).strip()

# --- Unified text type classification (5-tier cascade) ---
#
# Tier 1: Manual overrides (text_metadata_overrides.json)
# Tier 2: POETRY_WORKS — explicit known-poetry edge cases that the content
#          heuristic would misclassify (e.g., long .tess lines = multi-verse entries)
# Tier 3: PROSE_WORKS — consolidated list from all detection systems
# Tier 4: Content heuristic — median line length >100 chars = prose
# Tier 5: Default to "poetry" (backward compatible)

POETRY_WORKS = [
    # Dante's Divina Comedia — Latin hexameter verse, but .tess lines are long
    # (~120+ chars) because each entry = one terzina (multiple verses)
    'dante', 'divina_comedia', 'divina_commedia', 'divine_comedy', 'commedia',
    # Sedulius's Carmen Paschale — verse, distinct from his prose Opus Paschale
    'carmen_paschale',
    # Augustine's Psalmus contra partem Donati — rare verse work by a prose author
    'psalmus_contra_partem_donati',
]

PROSE_AUTHORS = [
    # Latin prose authors
    # NOTE: Authors who wrote BOTH prose and verse (cyprian, hilary, lactantius,
    # petronius, florus) are intentionally omitted — the content heuristic (Tier 4)
    # correctly handles them. Only unambiguous prose authors belong here.
    'cicero', 'caesar.', 'livy', 'sallust', 'tacitus', 'suetonius',
    'nepos', 'quintilian', 'pliny', 'apuleius',
    'augustine', 'jerome', 'ambrose', 'seneca_prose', 'ammianus',
    'curtius', 'valerius_maximus', 'gellius', 'macrobius', 'boethius',
    'cassiodorus', 'isidore', 'bede', 'hegesippus',
    'cassian', 'tertullian.', 'minucius',
    'arnobius', 'firmicus', 'sulpicius', 'orosius', 'salvian',
    'eutropius', 'justinus', 'frontinus', 'eugippius',
    'salutati', 'petrarch', 'boccaccio', 'poggio',
    'bruni', 'valla', 'ficino', 'poliziano', 'erasmus',
    'vitruvius', 'celsus', 'columella', 'adamnan',
    'scriptores_historiae_augustae',
    # Latin abbreviations (only for unambiguous prose authors)
    'cic.', 'caes.', 'liv.', 'sall.', 'tac.', 'suet.', 'nep.',
    'quint.', 'plin.', 'apul.', 'aug.', 'hier.', 'ambr.',
    'amm.', 'curt.', 'val.max.', 'gell.', 'macr.', 'boeth.', 'cass.',
    'isid.', 'bed.', 'oros.', 'eutr.',
    # Greek prose authors
    # NOTE: 'dio' removed (3-char substring matches inside Latin words like
    # 'herediolo', 'exordio'). 'strabo' removed (matches walafrid_strabo, a poet).
    # Both are correctly handled by the content heuristic.
    'epictetus', 'plato', 'aristotle', 'xenophon', 'thucydides', 'herodotus',
    'plutarch', 'lucian', 'demosthenes', 'isocrates', 'lysias', 'polybius',
    'diodorus', 'pausanias', 'appian', 'arrian',
    'diogenes_laertius', 'athenaeus', 'aelian', 'philostratus', 'plotinus',
    'porphyry', 'iamblichus', 'proclus', 'longinus', 'galen', 'hippocrates',
    'josephus', 'philo_judaeus', 'clement', 'origen', 'eusebius', 'basil', 'gregory',
    'chrysostom', 'theodoret', 'procopius', 'agathias',
    'achilles_tatius', 'dio_chrysostom', 'marcus_aurelius',
    'theophrastus', 'sextus_empiricus', 'archimedes',
    'aelius_aristides', 'aeschines',
    # Greek abbreviations
    'plat.', 'arist.', 'thuc.', 'hdt.', 'xen.', 'dem.',
    'lys.', 'isoc.', 'plut.', 'diod.', 'polyb.', 'strab.',
    # English prose authors
    'defoe', 'richardson', 'fielding', 'austen', 'dickens',
    'bacon', 'locke', 'hume', 'mill',
    'addison', 'steele', 'johnson',
    'gibbon', 'macaulay', 'carlyle', 'burke', 'paine', 'wollstonecraft',
]

PROSE_MARKERS = [
    # Work titles that unambiguously indicate prose
    # NOTE: Generic markers like 'annales', 'historiae', 'panegyricus', 'contra_',
    # 'fabulae', 'de_spectaculis', 'apologeticum' were removed — they match verse
    # works (Ennius Annales, Claudian panegyrics, Prudentius Contra Symmachum,
    # Phaedrus Fabulae, Martial De Spectaculis, Commodian Carmen Apologeticum).
    # The content heuristic correctly handles all prose works with these titles.
    'epistulae', 'letters', 'de_officiis', 'de_oratore',
    'de_finibus', 'de_natura', 'tusculan', 'bellum_gallicum',
    'agricola', 'germania',
    'dialogus', 'satyricon', 'confessiones', 'de_civitate',
    'res_gestae', 'rerum_gestarum', 'orationes', 'in_catilinam',
    'adversus_',
    # Cicero speeches and other specific Latin prose markers
    'epistulae_ad_familiares', 'epistulae_ad_atticum', 'epistulae_morales',
    'letters_to_atticus', 'letters_to_brutus', 'letters_to_quintus', 'letters_to_friends',
    'de_natura_deorum', 'de_republica', 'de_legibus', 'de_amicitia', 'de_senectute',
    'academica', 'pro_milone', 'pro_caelio', 'pro_murena', 'pro_archia', 'pro_sestio',
    'in_verrem', 'philippicae',
    'bellum_civile_caesar', 'bellum_africum', 'bellum_hispaniense',
    'annales_tacitus', 'historiae_tacitus',
    'ab_urbe_condita', 'periochae',
    'naturalis_historia',
    'institutio_oratoria', 'controversiae', 'suasoriae',
    'de_civitate_dei',
    # Greek prose work markers
    'apology', 'symposium', 'phaedo', 'republic', 'laws', 'timaeus',
    'ethics', 'politics', 'rhetoric', 'metaphysics', 'poetics_aristotle',
    'histories_herodotus', 'peloponnesian', 'anabasis', 'hellenica', 'memorabilia',
    'discourses', 'enchiridion',
    'lives', 'moralia', 'leucippe', 'varia_historia', 'epitome',
    'against_ctesiphon', 'against_timarchus', 'on_the_embassy',
    'meditations', 'progymnasmata', 'ars_rhetorica',
    # Bible / religious prose. The Septuagint is a prose translation, so every
    # book is prose, the poetic books included (#1288); the Vulgate likewise
    # (caught by 'jerome').
    'bible', 'vulgate', 'gospel', 'septuaginta',
    # Apuleius prose (distinct from Ovid's Metamorphoses via author check)
    'asinus_aureus', 'golden_ass', 'florida', 'apologia',
    # Late antique / medieval prose markers
    'excidio', 'hierosolymitano', 'tractatus', 'super_psalmos',
    'conlationes', 'institutionum', 'divinarum',
    'adversus_marcionem',
    'opus_paschale', 'de_laboribus',
    'confucius', 'sinarum', 'philosophus',
    # English prose markers
    'robinson', 'crusoe', 'pamela', 'clarissa', 'tom_jones', 'joseph_andrews',
    'pride', 'prejudice', 'sensibility', 'emma', 'mansfield',
    'oliver', 'twist', 'expectations', 'copperfield', 'tale_two',
    'essays', 'liberty', 'spectator', 'rambler',
    # 'fall' removed: it matched Quintus Smyrnaeus's Fall of Troy (epic verse).
    # Gibbon's Decline and Fall is caught by 'gibbon' and 'decline'.
    'decline',
]

# Combined list for backward compatibility
PROSE_WORKS = PROSE_AUTHORS + PROSE_MARKERS


def _resolve_text_filepath(filename, language=None):
    """Find the .tess file path for a text ID by checking text directories."""
    texts_root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'texts')
    if language:
        langs = [language]
    else:
        langs = ['la', 'grc', 'en']
    for lang in langs:
        lang_dir = os.path.join(texts_root, lang)
        if not fspaths.isdir(lang_dir):
            continue
        candidate = os.path.join(lang_dir, filename)
        if fspaths.isfile(candidate):
            return candidate
        # Try with .tess extension
        if not filename.endswith('.tess'):
            candidate = os.path.join(lang_dir, filename + '.tess')
            if fspaths.isfile(candidate):
                return candidate
    return None


_content_type_cache = {}


def _estimate_text_type_from_content(filepath):
    """_estimate_text_type_from_content_uncached, remembered while the file is unchanged.

    The answer is read from the first 200 lines of the file, and a search asks
    it of a thousand texts in one request. It is kept with the file's
    modification time and size, so a text that is replaced is read again.
    """
    try:
        st = os.stat(fspaths.fs_path(filepath))
        stamp = (st.st_mtime_ns, st.st_size)
    except OSError:
        stamp = None
    if stamp is not None:
        hit = _content_type_cache.get(filepath)
        if hit is not None and hit[0] == stamp:
            return hit[1]
    result = _estimate_text_type_from_content_uncached(filepath)
    if stamp is not None and result is not None:
        _content_type_cache[filepath] = (stamp, result)
    return result


def _estimate_text_type_from_content_uncached(filepath):
    """Classify by median line length. >100 chars = prose, ≤100 = poetry.

    Classical poetry lines are 30-55 chars (hexameter, lyric, drama).
    Prose lines are 150-250+ chars. The 100-char threshold cleanly separates
    the two with near-zero overlap.

    Reads up to 200 lines, strips <reference> tags, computes median text length.
    """
    import statistics as _stats

    lengths = []
    try:
        with fspaths.open_text(filepath, 'r', encoding='utf-8', errors='replace') as f:
            for i, line in enumerate(f):
                if i >= 200:
                    break
                line = line.strip()
                if not line:
                    continue
                # Strip <reference> tag at start of line
                text = re.sub(r'^<[^>]+>\s*', '', line).strip()
                if text:
                    lengths.append(len(text))
    except Exception as e:
        logger.warning(f"Could not estimate text type from file '{filepath}': {e}")
        return None

    if not lengths:
        return None

    median = _stats.median(lengths)
    return 'prose' if median > 100 else 'poetry'


TEXT_TYPES_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'text_types.json')
_text_types_cache = None
_text_types_mtime = 0


def load_text_types(force_reload=False):
    """The reviewed prose/poetry table, {language: {filename: {'text_type': ...}}}.

    Read once per process and re-read only when the file changes, the way the
    overrides file is cached: detect_text_type runs for every file in a Line Search.
    """
    global _text_types_cache, _text_types_mtime
    try:
        mtime = os.path.getmtime(TEXT_TYPES_PATH)
        if not force_reload and _text_types_cache is not None and mtime == _text_types_mtime:
            return _text_types_cache
        with open(TEXT_TYPES_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        _text_types_cache = {k: v for k, v in data.items() if not k.startswith('_') and isinstance(v, dict)}
        _text_types_mtime = mtime
        return _text_types_cache
    except Exception as e:
        logger.warning(f"Could not load text types table: {e}")
        return {}


def _table_text_type(filename, language):
    table = load_text_types()
    if language:
        entry = table.get(language, {}).get(filename)
    else:
        hits = [langs[filename] for langs in table.values() if filename in langs]
        entry = hits[0] if len(hits) == 1 else None
    if entry and entry.get('text_type') in ('poetry', 'prose'):
        return entry['text_type']
    return None


def propose_text_type(filename, filepath=None, language=None):
    """The 5-tier cascade, ignoring the table: returns (label, source).

    source is 'override', 'marker', 'line_length' or 'default'. Used by
    detect_text_type for a file with no table entry yet, and by
    scripts/corpus/text_types.py to propose a value for a new text.
    """
    # Tier 1: Manual overrides
    override = get_override(filename)
    if 'text_type' in override:
        return override['text_type'], 'override'

    name_lower = filename.lower().replace('.tess', '')

    # Tier 2: POETRY_WORKS: known-poetry edge cases (checked before prose)
    for marker in POETRY_WORKS:
        if marker in name_lower:
            return 'poetry', 'marker'

    # Tier 3: PROSE_WORKS: consolidated prose authors + markers
    for marker in PROSE_AUTHORS + PROSE_MARKERS:
        if marker in name_lower:
            return 'prose', 'marker'

    # Tier 4: Content heuristic, median line length.
    # For Coptic the content heuristic misfires: Bible verses and
    # Shenoute paragraph divisions are short (<100 chars) even though
    # the underlying texts are unambiguously prose. Coptic has no
    # poetry corpus in V6, so skip the content heuristic for cop and
    # fall through to the language default below.
    if language != 'cop':
        resolved = filepath
        if not resolved:
            resolved = _resolve_text_filepath(filename, language)
        if resolved and fspaths.isfile(resolved):
            result = _estimate_text_type_from_content(resolved)
            if result:
                return result, 'line_length'

    # Tier 5: Language default. Coptic literary corpus (NT, OT,
    # Shenoute, hagiographies, Apophthegmata Patrum) is universally
    # prose. Other languages keep the legacy poetry default.
    if language == 'cop':
        return 'prose', 'default'
    return 'poetry', 'default'


def detect_text_type(filename, content=None, filepath=None, language=None):
    """Return 'poetry' or 'prose' for a file.

    1. text_type in text_metadata_overrides.json (the admin panel edits that file)
    2. the reviewed table, data/text_types.json
    3. the cascade (markers, median line length, language default), for a new
       text that has no table entry yet.
    """
    override = get_override(filename)
    if 'text_type' in override:
        return override['text_type']
    table_value = _table_text_type(filename, language)
    if table_value:
        return table_value
    return propose_text_type(filename, filepath=filepath, language=language)[0]

DISPLAY_NAMES = {
    # Iqbal's titles: the Persian/Urdu connective -e (izafa) is joined to the
    # word before it and not capitalized ("Zabur-e Ajam", not "Zabur E Ajam").
    'armaghan_e_hijaz_persian': 'Armaghan-e Hijaz (Persian)',
    'armaghan_e_hijaz_urdu': 'Armaghan-e Hijaz (Urdu)',
    'asrar_e_khudi': 'Asrar-e Khudi',
    'bal_e_jibril': 'Bal-e Jibril',
    'bang_e_dra': 'Bang-e Dra',
    'payam_e_mashriq': 'Payam-e Mashriq',
    'rumuz_e_bekhudi': 'Rumuz-e Bekhudi',
    'zabur_e_ajam': 'Zabur-e Ajam',
    'zarb_e_kaleem': 'Zarb-e Kaleem',
    'vergil': 'Vergil',
    'vergil_pseudo': 'Pseudo-Vergil',
    'cicero': 'Cicero',
    'ovid': 'Ovid',
    'horace': 'Horace',
    'lucan': 'Lucan',
    'statius': 'Statius',
    'juvenal': 'Juvenal',
    'martial': 'Martial',
    'catullus': 'Catullus',
    'propertius': 'Propertius',
    'tibullus': 'Tibullus',
    'lucretius': 'Lucretius',
    'seneca': 'Seneca',
    'seneca_younger': 'Seneca the Younger',
    'plautus': 'Plautus',
    'terence': 'Terence',
    'livy': 'Livy',
    'tacitus': 'Tacitus',
    'sallust': 'Sallust',
    'caesar': 'Caesar',
    'valerius_flaccus': 'Valerius Flaccus',
    'silius_italicus': 'Silius Italicus',
    'claudian': 'Claudian',
    'apuleius': 'Apuleius',
    'augustine': 'Augustine',
    'ammianus': 'Ammianus Marcellinus',
    'homer': 'Homer',
    'hesiod': 'Hesiod',
    'aeschylus': 'Aeschylus',
    'sophocles': 'Sophocles',
    'euripides': 'Euripides',
    'aristophanes': 'Aristophanes',
    'plato': 'Plato',
    'aristotle': 'Aristotle',
    'thucydides': 'Thucydides',
    'herodotus': 'Herodotus',
    'plutarch': 'Plutarch',
    'aeneid': 'Aeneid',
    'eclogues': 'Eclogues',
    'georgics': 'Georgics',
    'metamorphoses': 'Metamorphoses',
    'iliad': 'Iliad',
    'odyssey': 'Odyssey',
    'bellum_civile': 'Bellum Civile (Pharsalia)',
    'thebaid': 'Thebaid',
    'achilleid': 'Achilleid',
    'argonautica': 'Argonautica',
    'punica': 'Punica',
    'de_rerum_natura': 'De Rerum Natura',
    'ars_amatoria': 'Ars Amatoria',
    'amores': 'Amores',
    'fasti': 'Fasti',
    'tristia': 'Tristia',
    'heroides': 'Heroides',
    'odes': 'Carmina',
    'carmina': 'Carmina',
    'satires': 'Satires',
    'epistles': 'Epistles',
    'ars_poetica': 'Ars Poetica',
    'rerum_gestarum': 'Res Gestae',
    'confessiones': 'Confessions',
    'de_civitate_dei': 'City of God',
    'cowper': 'Cowper',
    'task': 'The Task',
    'shakespeare': 'Shakespeare',
    'hamlet': 'Hamlet',
    'milton': 'Milton',
    'paradise_lost': 'Paradise Lost',
    'world_english_bible': 'King James Bible',
    'pentateuch': 'Pentateuch',
    'prophets': 'Prophets',
    'revelation': 'Revelation',
    'writings': 'Writings',
    # eugippius.exerpta_ex_operibus_augustini.tess keeps its misspelled id
    # (renaming would touch every index and the passage windows; see
    # docs/DATA_OPERATIONS.md, 2026-09-19 batch 3), but the displayed title
    # should read correctly.
    'exerpta_ex_operibus_augustini': 'Excerpta ex Operibus Augustini',
}

# Words that stay lowercase inside a title, English and Latin. Not applied to
# the first or last word, so "De Bello Judaico" and "Ex Ponto" keep their
# capital and a title never ends on a stranded lowercase preposition.
_TITLE_MINOR = {
    'a', 'an', 'and', 'as', 'at', 'but', 'by', 'for', 'from', 'in', 'into',
    'nor', 'of', 'on', 'or', 'the', 'to', 'with', 'upon', 'over',
    'de', 'ex', 'ab', 'ad', 'cum', 'per', 'pro', 'sub', 'et', 'ac', 'sive',
    'super', 'inter', 'apud', 'contra', 'circa', 'post', 'ante',
}

# A STRICT Roman numeral. Strictness is the point: a loose character test calls
# "civil" a numeral, since c, i, v, i and l are all numeral letters.
_ROMAN = re.compile(
    r'^m{0,3}(cm|cd|d?c{0,3})(xc|xl|l?x{0,3})(ix|iv|v?i{0,3})$', re.IGNORECASE)

# Two-letter numerals that are not also plausible Latin words. "di", "mi", "vi",
# "ci" and "li" are valid numerals AND real words, so they are only uppercased
# when something numbers them ("libri vi").
_SAFE_SHORT_ROMAN = {'ii', 'iv', 'ix', 'xi', 'xv', 'xx', 'xl', 'lx', 'cd', 'cm'}
_NUMBERING = {'liber', 'libri', 'librum', 'book', 'books', 'part', 'parts',
              'vol', 'volume', 'tome', 'carmen', 'carmina', 'epistula',
              'epistulae', 'oratio', 'orationes', 'satura', 'saturae'}


def _roman(token, previous):
    """Should this token be set as a Roman numeral?"""
    t = token.lower()
    if not t or not _ROMAN.match(t):
        return False
    if len(t) >= 3:
        return True
    if t in _SAFE_SHORT_ROMAN:
        return True
    # "vi" is both six and a Latin word; only the numbered use gets the numeral.
    return (previous or '').lower() in _NUMBERING


def title_case(text):
    """Title case that knows about small words and Roman numerals.

    str.title() capitalises every word and every letter run, which produced
    "The Taking Of Ilios" and "De Bello Judaico Libri Vii" on the site.
    """
    words = str(text or '').split()
    out = []
    for i, w in enumerate(words):
        prev = words[i - 1] if i else ''
        if _roman(w, prev):
            out.append(w.upper())
        elif i and i < len(words) - 1 and w.lower() in _TITLE_MINOR:
            out.append(w.lower())
        elif w[:1].isalpha():
            out.append(w[0].upper() + w[1:] if w.isupper() or w.islower() else w)
        else:
            out.append(w)
    return ' '.join(out)


def format_display_name(raw_name):
    """Convert raw filename part to proper display name"""
    key = raw_name.lower().replace(' ', '_')
    if key in DISPLAY_NAMES:
        return DISPLAY_NAMES[key]
    return title_case(raw_name.replace('_', ' '))

# Works where parts are individual poems, not books
PART_LABEL_OVERRIDES = {
    'alcuin.carmina': 'Poem',
    'theodulf_of_orleans.carmina': 'Poem',
    'paulinus_of_aquileia.carmina': 'Poem',
}

def format_part_label(label):
    """The display form of the label a part file carries after its number:
    books_21-30 -> Books 21-30, 1_chronicles -> 1 Chronicles, vespasian ->
    Vespasian, ad_lentulum -> Ad Lentulum, 91-100 -> 91-100."""
    import re as _re
    text = label.replace('_', ' ').strip()
    m = _re.match(r'^books?\s+(\d+\s*-\s*\d+)$', text, _re.I)
    if m:
        return f'Books {m.group(1).replace(" ", "")}'
    small = {'the', 'for', 'of', 'and', 'to', 'in', 'on', 'a', 'an', 'et', 'ad', 'de', 'in'}
    words = []
    for i, w in enumerate(text.split()):
        if _re.match(r'^[\d\-]+$', w) or (i > 0 and w.lower() in small):
            words.append(w if i == 0 or not w.lower() in small else w.lower())
        else:
            words.append(w[:1].upper() + w[1:])
    return ' '.join(words)


def parse_part_number(part_str, label='Book'):
    """Parse part number and return display label"""
    part_str = part_str.lower()
    if part_str == 'fragments':
        return 'Fragments'
    try:
        num = int(part_str)
        return f'{label} {num}'
    except ValueError:
        # Handle alphanumeric identifiers like "2a", "2b" with the label
        import re as _re
        if _re.match(r'^\d+[a-z]$', part_str):
            return f'{label} {part_str}'
        return part_str.replace('_', ' ').title()

def fix_surrogate_escapes(s):
    """Fix Python surrogate escapes from non-UTF-8 locale filesystems.
    When Apache/WSGI runs with a non-UTF-8 locale, Python's os.listdir()
    uses surrogateescape for non-ASCII bytes, producing invalid surrogates
    in strings. This re-encodes and properly decodes them as UTF-8."""
    try:
        return s.encode('utf-8', 'surrogateescape').decode('utf-8')
    except (UnicodeDecodeError, UnicodeEncodeError):
        return s

def safe_listdir(directory):
    """List directory contents with proper UTF-8 filename handling.
    Fixes surrogate escapes from non-UTF-8 locale environments (e.g. Apache/WSGI)."""
    try:
        return fspaths.listdir_text(directory)
    except OSError:
        return []

# Source names that ended up inside work ids ("mir.kulliyat_wikisource",
# "ghalib.diwan_pritchett"). They say where the file came from, which belongs
# in the credits and the text description, and they were showing as part of
# the title ("Kulliyat Wikisource"). Dropped from the display name; the id is
# untouched. Where an author has several editions of one work (Ghalib's three
# diwans) text_metadata_overrides.json gives each a distinguishing label.
_SOURCE_SUFFIXES = ('_wikisource', '_pritchett')


def _strip_source_suffix(work_raw):
    for s in _SOURCE_SUFFIXES:
        if work_raw.endswith(s) and len(work_raw) > len(s):
            return work_raw[:-len(s)]
    return work_raw


def get_text_metadata(filepath):
    """Extract metadata from a .tess filename with hierarchical structure"""
    filename = fix_surrogate_escapes(os.path.basename(filepath))
    name = filename.replace('.tess', '')
    
    parts = name.split('.')
    author_raw = parts[0] if len(parts) >= 1 else 'unknown'
    author = format_display_name(author_raw)
    
    work_raw = None
    work = None
    part_num = None
    part_display = None
    is_part = False
    
    if len(parts) >= 2:
        if 'part' in parts:
            part_idx = parts.index('part')
            work_raw = '.'.join(parts[1:part_idx])
            if part_idx + 1 < len(parts):
                part_num = parts[part_idx + 1]
                work_part_key = f"{author_raw}.{'.'.join(parts[1:part_idx])}"
                part_label = PART_LABEL_OVERRIDES.get(work_part_key, 'Book')
                # A label after the number names the part (books_21-30,
                # vespasian, 1_chronicles, preface) and is what readers
                # know; the bare number was a file-ordering convenience
                # and mislabelled 11 works and two Bibles (#565, #564).
                part_tail = '.'.join(parts[part_idx + 2:])
                if part_tail:
                    part_display = format_part_label(part_tail)
                else:
                    part_display = parse_part_number(part_num, label=part_label)
                is_part = True
        else:
            work_raw = '.'.join(parts[1:])

        work = format_display_name(_strip_source_suffix(work_raw)) if work_raw else 'Unknown'
    else:
        work = format_display_name(name)
    
    if is_part and part_display:
        title = f"{work}, {part_display}"
    else:
        title = work
    
    text_type = detect_text_type(filename, filepath=filepath)
    
    # Get provenance info using the pre-built NFC index for O(1) lookup
    provenance_data = load_provenance()
    texts_prov = provenance_data.get('texts', {})
    norm_index = provenance_data.get('_norm_index', {})
    filename_norm = unicodedata.normalize('NFC', filename)
    provenance = texts_prov.get(filename) or norm_index.get(filename_norm, {})
    
    if provenance:
        if 'author' in provenance:
            author = provenance['author']
        if 'title' in provenance:
            title = provenance['title'] or title
            work = title # For display consistency
    
    override = get_override(filename)
    if 'display_author' in override:
        author = override['display_author']
        # Also unify the grouping key so files with different filename
        # prefixes but the same display_author group under one author in
        # the hierarchy (e.g. sahidic.* and sahidica.* both under "Sahidic
        # Coptic" rather than two separate authors with the same label).
        author_raw = author.lower().replace(' ', '_')
    if 'display_work' in override:
        work = override['display_work']
        if is_part and part_display:
            title = f"{work}, {part_display}"
        else:
            title = work

    result = {
        'id': filename,
        'author': author,
        'author_key': author_raw,
        'work': work,
        'work_key': work_raw or name,
        'part': part_display,
        'part_num': part_num,
        'is_part': is_part,
        'title': title,
        # An anonymous work filed under its own name (chanson_de_roland.chanson_de_roland,
        # nibelungenlied.nibelungenlied) read "Chanson de Roland, Chanson de Roland" on
        # every card (the lead, 2026-10-18): the title alone, then.
        'display_name': title if author_raw == work_raw else f"{author}, {title}",
        # NOTE: the absolute server 'filepath' is intentionally NOT serialized —
        # it leaked the server's filesystem layout (/var/www/...) into public
        # /api/texts responses. Internal callers pass the path in; none read it
        # back out of this dict.
        'text_type': text_type
    }
    
    if 'year' in override:
        result['year'] = override['year']
    if 'era' in override:
        result['era'] = override['era']
    if override:
        result['has_override'] = True
    
    return result


_TEXT_COMPACT_FIELDS = ('id', 'author', 'work', 'title', 'part', 'language')


def apply_text_list_filters(texts, args):
    """Optional server-side filtering / pagination / compaction for the /texts
    list, keeping the bare-array response shape.

    All params are optional, so callers that pass none (e.g. the web app, which
    needs the full corpus list) get the unchanged full list — no regression.
    Used mainly by AI-agent clients (ChatGPT Actions) whose response size is
    capped: filtering by author, or a limit, keeps the payload small.

    Params (from request.args): author (alias contains) case-insensitive
    substring over author/work/title/id; offset/limit ints for pagination;
    compact truthy → only id/author/work/title/part/language per text.
    """
    author = (args.get('author') or args.get('contains') or '').strip().lower()
    if author:
        def _hay(t):
            return ' '.join(str(t.get(k, '') or '')
                            for k in ('author', 'work', 'title', 'display_name', 'id')).lower()
        texts = [t for t in texts if author in _hay(t)]

    try:
        offset = max(0, int(args.get('offset', 0)))
    except (TypeError, ValueError):
        offset = 0
    if offset:
        texts = texts[offset:]

    limit_raw = args.get('limit')
    if limit_raw not in (None, ''):
        try:
            n = int(limit_raw)
            if n >= 0:
                texts = texts[:n]
        except (TypeError, ValueError):
            pass

    if str(args.get('compact', '')).strip().lower() in ('1', 'true', 'yes', 'on'):
        texts = [{k: t.get(k) for k in _TEXT_COMPACT_FIELDS} for t in texts]

    return texts


def build_text_hierarchy(texts):
    """Build hierarchical structure: Author -> Work -> Parts"""
    hierarchy = {}
    
    for text in texts:
        author_key = text.get('author_key', text['author'].lower())
        work_key = text.get('work_key', text.get('work', '').lower())
        
        if author_key not in hierarchy:
            hierarchy[author_key] = {
                'author': text['author'],
                'works': {}
            }
        
        if work_key not in hierarchy[author_key]['works']:
            hierarchy[author_key]['works'][work_key] = {
                'work': text.get('work', text['title']),
                'whole_text': None,
                'parts': []
            }
        
        if text.get('is_part'):
            hierarchy[author_key]['works'][work_key]['parts'].append({
                'id': text['id'],
                'part': text.get('part'),
                'part_num': text.get('part_num'),
                'display': text.get('part', 'Part')
            })
        else:
            hierarchy[author_key]['works'][work_key]['whole_text'] = text['id']
    
    for author_key in hierarchy:
        for work_key in hierarchy[author_key]['works']:
            work = hierarchy[author_key]['works'][work_key]
            work['parts'].sort(key=lambda x: (
                int(x['part_num']) if x['part_num'] and x['part_num'].isdigit() else 999,
                x['part_num'] or ''
            ))
    
    return hierarchy

def load_text(filepath):
    """Load text content from a file"""
    with fspaths.open_text(filepath, 'r', encoding='utf-8') as f:
        return f.read()

def save_results(results, filepath):
    """Save results to a file"""
    import json
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
