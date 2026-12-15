"""
Tesserae V6 — Fusion Search Engine (Config K, Feb 28 2026)

Implements multi-channel weighted score fusion with a two-pass
line/window architecture for intertext detection.

Architecture
------------
The search operates in two passes over each text pair:

  Pass 1 — Line-level: All 9 channels run on individual verse lines.
      This is the primary search, providing full 9-channel coverage.

  Pass 2 — Window-level: A subset of channels (lemma, lemma_min1,
      rare_word, dictionary) run on sliding windows of 2 consecutive
      lines, capturing enjambed allusions split across line breaks.

Channel taxonomy
----------------
Channels are classified by the *level of linguistic representation*
at which they operate, which determines their behavior under windowing:

  LEXICAL channels (lemma, exact, rare_word, lemma_min1) match on the
  identity of word forms or lemmata.

  SUB-LEXICAL channels (edit_distance, sound) match on character-level
  similarity (Levenshtein distance, trigram overlap).

  DISTRIBUTIONAL channels (semantic, dictionary) match on vector
  similarity or curated synonym pairs.

  STRUCTURAL channels (syntax) match on dependency-tree patterns.

Scoring — Three-layer rarity system
------------------------------------
  base = sum(channel_score_i * weight_i)
  fused = base * mult^2 + conv * mult^conv_power

Layer 1 — Base score penalty (mult^2):
  mult = piecewise_linear(geom_mean_idf, idf_floor, idf_threshold)
  Applied as mult^2 to the base score. Common-word pairs get heavily
  penalized (e.g., geom_idf=0.36 → mult=0.33 → mult^2=0.11).

Layer 2 — IDF-weighted convergence:
  Each channel's convergence contribution is weighted by
  min(1.0, geom_mean_idf)^2, preventing common-word pairs from
  accumulating large bonuses despite matching on many channels.

Layer 3 — Rarity boost for rare multi-channel matches:
  When geom_idf exceeds the threshold, mult rises above 1.0 via a
  log curve, scaled by min(channel_factor, word_factor). Requires
  both multiple channels AND multiple distinct words for a boost.

The geometric mean IDF is computed from corpus-wide document frequencies
(1,429 Latin texts), with surface-form deduplication by (source_word,
target_word) to prevent inflected forms from inflating the mean.

Channel weights are from Config K (grid-search optimized, Feb 28 2026).
"""

import gc
import json
import math
import os
import re
import sqlite3
import threading
import time
import unicodedata
from collections import Counter, defaultdict
from functools import lru_cache
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, wait as futures_wait

import numpy as np

from backend import fork_gate
from backend.logging_config import get_logger
from backend.matcher import DEFAULT_LATIN_STOP_WORDS, DEFAULT_GREEK_STOP_WORDS, DEFAULT_ENGLISH_STOP_WORDS
from backend.search_cancellation import cancellable_pool_map
from backend.formula_filter import annotate_formula_counts, apply_formula_filter
try:
    from backend.coptic.stopwords import COPTIC_STOP_WORDS
except ImportError:
    # Coptic is an optional plugin package. If it is absent, degrade gracefully
    # (empty Coptic stoplist) rather than failing the whole backend at import.
    COPTIC_STOP_WORDS = set()

logger = get_logger('fusion')

# Stoplist lookup by language code
_STOPLISTS = {
    'la': DEFAULT_LATIN_STOP_WORDS,
    'grc': DEFAULT_GREEK_STOP_WORDS,
    'en': DEFAULT_ENGLISH_STOP_WORDS,
    'cop': COPTIC_STOP_WORDS,
}

# matched_words carries scorer-internal markup as pseudo-lemmas: quotation-run
# tokens ('[QUOT:...]'), dictionary pairs ('a≈b'), fuzzy/edit pairs ('a~b (66%)'),
# and sound-channel trigrams ('[xyz]'). A real lemma contains none of these
# characters. Used to derive a clean matched-lemma list for corpus-search.
_MATCHED_LEMMA_MARKUP_RE = re.compile(r'[\[\]()~≈%:\s]')
# A quotation-run token ('[QUOT:jan]') carries a real word: the run's own surface
# form. Dropping it with the rest of the markup left quotation-only rows with no
# matched words at all (2026-10-07: Hafez "jan-e man o jan-e shoma" quoted by
# Iqbal showed as sharing one word, with no corpus chart and no works count).
_QUOT_RE = re.compile(r'^\[QUOT:(.+)\]$')


def _quotation_word(lemma):
    m = _QUOT_RE.match(lemma or '')
    return m.group(1) if m else None


def _display_matched_words(mw_dict, language):
    """Filter matched_words for display.

    Two kinds of debris leak into the raw matched_words map, most visibly for
    Greek fusion results:
      1. Scorer-internal markup keys — bracketed sound/edit-distance trigram
         fragments ('[ύς]', '[ηγε]'), quotation markers ('[QUOT:x]'), fuzzy
         markers ('a≈b', 'a~b (66%)'). These are matched by _MATCHED_LEMMA_MARKUP_RE.
      2. The same word carried in two Greek encodings — the accented display form
         ('ζεύς') and the accent-stripped, final-sigma-normalized index form
         ('ζευσ') — which show as duplicate rows.

    Drops (1) and collapses (2) to the single most readable (most accented) entry,
    preferring an entry that carries a source_word. Non-Greek languages only get
    the markup drop and a case-fold de-dup.
    """
    is_greek = (language == 'grc')

    def _norm(lemma):
        if is_greek:
            return ''.join(c for c in unicodedata.normalize('NFD', lemma.lower())
                           if not unicodedata.combining(c)).replace('ς', 'σ')
        return lemma.lower()

    def _accents(lemma):
        return sum(1 for c in unicodedata.normalize('NFD', lemma)
                   if unicodedata.combining(c))

    chosen = {}  # norm -> (lemma, mw)
    quoted = []  # (word, mw) from quotation-run markers, added after real lemmas
    for lemma, mw in mw_dict.items():
        if not lemma or _MATCHED_LEMMA_MARKUP_RE.search(lemma):
            word = _quotation_word(lemma)
            if word:
                quoted.append((word, mw))
            continue
        norm = _norm(lemma)
        prev = chosen.get(norm)
        if prev is None:
            chosen[norm] = (lemma, mw)
            continue
        prev_lemma, prev_mw = prev
        better = (
            (bool(mw.get('source_word')) and not prev_mw.get('source_word'))
            or _accents(lemma) > _accents(prev_lemma)
        )
        if better:
            chosen[norm] = (lemma, mw)
    # A quoted word not already present as a lemma is shown as itself.
    for word, mw in quoted:
        norm = _norm(word)
        if norm not in chosen:
            chosen[norm] = (word, {**mw, 'lemma': word})
    return [mw for _, mw in chosen.values()]


def _clean_matched_lemmas(lemma_keys, stoplist):
    """Return the sorted set of real content lemmas from matched_words keys.

    matched_words keys include scorer markup ('[QUOT:x]', 'a≈b', 'a~b (66%)',
    '[xyz]') alongside genuine lemmas. Drop the markup and any function words so
    the result is the actual words that matched, in index-normalized form —
    what the corpus-search feature and result highlighting should consume.
    """
    return sorted({
        lem for lem in lemma_keys
        if lem and not _MATCHED_LEMMA_MARKUP_RE.search(lem)
        and lem.lower() not in stoplist
    })


# ---------------------------------------------------------------------------
# Config K channel weights (Feb 28 2026)
#
# These weights were determined by grid-search optimization across Configs
# A through K, evaluated on 5 Latin benchmarks (862 gold-standard parallels).
# The optimizer (evaluation/scripts/run_weight_optimization.py v8) swept
# 34,992 weight combinations and 180 IDF curve parameter sets at each stage.
#
# Three-layer rarity scoring system
# ----------------------------------
# The scoring formula applies three independent mechanisms to suppress
# common-word noise while preserving (and boosting) rare-word matches.
# All three layers use the same geometric mean corpus-IDF as input.
#
# Layer 1 — Base score penalty (mult^2):
#   The raw weighted sum is multiplied by mult^2, where mult is a piecewise
#   linear function from idf_floor (0.2) at geom_idf < 0.1 to 1.0 at the
#   threshold (1.5). Common-word pairs are heavily penalized: a pair with
#   geom_idf=0.36 (e.g. "tum vero") gets mult=0.33, so mult^2=0.11 — an
#   89% reduction. Pairs with geom_idf >= threshold are unpenalized (1.0).
#
# Layer 2 — IDF-weighted convergence:
#   Each channel's contribution to the convergence bonus is scaled by
#   min(1.0, geom_mean_idf)^2 instead of counting as a flat 1.0. This
#   prevents common-word pairs that happen to match on many channels from
#   accumulating large bonuses: "tum vero" matching on 6 channels gets
#   weighted_n = 6 * 0.13 = 0.78, yielding zero convergence bonus (needs
#   weighted_n > 1.0). Distinctive pairs like "centum angues" with
#   geom_idf > 1.0 are unaffected (capped at 1.0 per channel).
#
# Layer 3 — Rarity boost for multi-channel rare matches:
#   When geom_idf exceeds the threshold, the multiplier rises above 1.0
#   via a log curve: 1.0 + boost_weight * channel_factor * log(geom_idf /
#   threshold), capped at boost_cap (2.0). The channel_factor is
#   (n_scoring_channels - 1) / 5, so single-channel noise (n=1, factor=0)
#   gets no boost — only multi-channel convergence on rare vocabulary is
#   promoted. This rewards the most distinctive, well-attested allusions.
#
# Combined effect on key test cases (from optimizer evaluation):
#   "tum vero"       (common): geom_idf=0.36, rank went from #37 to #903
#   "centum angues"  (rare):   geom_idf>3.0,  stable at #4
#   "Acheronta movebo" (rare): stable at #10
#   Top 100: 0% common-word matches; function-word noise eliminated.
#   Total recall: 784/862 (91.0%, unchanged by rarity scoring).
# ---------------------------------------------------------------------------
CHANNEL_WEIGHTS = {
    "edit_distance": 2.0,   # sub-lexical: Levenshtein fuzzy match
    "sound": 5.0,           # sub-lexical: character trigram overlap (LLM analysis: 1.74× lift
                            #   for A/B quality — best single-channel predictor after rare_word)
    "exact": 0.5,           # lexical: identical surface forms (LLM: only 1.08× lift, demoted)
    "lemma": 2.0,           # lexical: shared dictionary headwords (core V3-style matching)
    "dictionary": 0.10,     # distributional: curated V3 synonym pairs (LLM: 0.86× lift —
                            #   predicts noise; value is only as convergence evidence)
    "semantic": 1.0,        # distributional: SPhilBERTa cosine similarity (LLM: 1.30× lift)
    "rare_word": 7.0,       # lexical: shared low-frequency lemmata (LLM analysis: 1.94× lift —
                            #   strongest quality predictor; rare_word+sound = 68% A/B precision)
    "syntax": 0.3,          # structural: dependency pattern match (low — supplements other
                            #   channels but unreliable as primary signal)
    "syntax_structural": 0.5,  # structural: identical dependency head pattern with no shared
                            #   lemmas (low alone — too many false positives from common
                            #   syntactic patterns; rises when semantic recovery adds 2nd channel)
    "lemma_min1": 0.3,      # lexical: single shared lemma (low — very high recall, very
                            #   noisy; serves as a catch-all for otherwise missed pairs)
    "quotation": 10.0,      # lexical: runs of 3+ consecutive identical surface tokens.
                            #   Was 0 until 2026-09-19 (kept off to protect the Latin
                            #   poetry benchmarks). Measured that day on 32 prose
                            #   quotations of Vergil (Gellius, Macrobius, Quintilian,
                            #   Servius) against Lucan 1 and the Achilleid vs the Aeneid
                            #   (evaluation/quotation_weight_test/REPORT.md): at 10,
                            #   first-ten recall of the quotations 8 -> 19 of 32 and
                            #   recall at 100 14 -> 28, for one Lucan pair lost at rank
                            #   100 and none in the top ten; 35 (the Coptic value) found
                            #   all 32 but cost three poetry pairs in the top ten. 10 was
                            #   adopted. Greek is unaffected either way (the
                            #   channel finds no runs in the Homer-Apollonius gold).
    "form": 0.0,            # whole-poem: refrain-and-rhyme (radif/qafia) agreement,
                            #   Persian and Urdu ghazals only (backend/poetics.py).
                            #   DEFAULT WEIGHT IS 0 -- meaningless outside fa/ur
                            #   (CHANNEL_LANGUAGE_SUPPORT gates it to those two
                            #   anyway). Enabled via WEIGHT_PROFILES["persian_ghazal"].
}


# ---------------------------------------------------------------------------
# WEIGHT PROFILES — domain-specific scoring configurations (added 2026-05-15)
# ---------------------------------------------------------------------------
# V6's channel weights need different calibration for different text-type
# regimes. The "latin_epic" profile is the historical default (LLM-tuned for
# classical Latin epic poetry, where rare_word convergence is the dominant
# signal). The "biblical_coptic" profile is the result of a 50-iteration
# optimization on Sahidic Hebrews × Sahidic Psalms (Phase 9 of the Coptic
# project, 2026-05-15) — biblical-prose verbatim quotation lives in common
# vocabulary that the rare_word penalty would otherwise suppress, so the
# optimal profile gives high weight to phonetic-trigram (sound), neural-
# semantic, and the quotation channel, with classical-allusion channels
# (rare_word, lemma) reduced.
#
# Selection: get_weight_profile(language, corpus_type=None) chooses the
# profile. Default selection:
#   language=cop  → biblical_coptic
#   otherwise     → latin_epic
# This firewalls the Coptic optimization from affecting Latin/Greek defaults.
WEIGHT_PROFILES = {
    "latin_epic": dict(CHANNEL_WEIGHTS),  # snapshot of the historical Latin-tuned defaults

    # English default. Same as latin_epic EXCEPT sound + edit_distance default
    # to 0: those two channels are language-agnostic and are now available for
    # English (so users can weight them up in the Advanced panel / run a
    # sound-only or spelling-only English search), but they are noisy for
    # English (edit_distance in particular yields many loose fuzzy matches), so
    # the conservative default is 0 — English fusion output is unchanged unless
    # a user opts in. All other weights match latin_epic.
    # English keeps quotation at 0: the 2026-09-19 measurement covered Latin
    # and Greek only. Re-measure before turning it on here.
    "english": {**dict(CHANNEL_WEIGHTS), "sound": 0.0, "edit_distance": 0.0, "quotation": 0.0},

    # Best-composite result from Phase 9 optimization (iter 16, seed 314).
    # 50-iter biblical-bias search over log-uniform [0.1×, 10×]; semantic and
    # quotation channels included as tunables. Objective: R@100 against the
    # broad TSK 124-pair benchmark; verified against the 29-pair verbatim
    # benchmark with 26/29 (90%) recall at top 50, 28/29 (97%) at top 1,000.
    # This profile is the default for Coptic. It is the profile under which
    # the parallels presently being reviewed by Becky Krawiec were generated,
    # so the weights here are frozen until that review is complete.
    "biblical_coptic": {
        "edit_distance":     0.795,
        "sound":            24.277,    # cranked from baseline 5.0, phonetic surface dominates
        "exact":             0.698,
        "lemma":             0.320,    # reduced from baseline 2.0
        "dictionary":        0.123,
        "semantic":         11.216,    # cranked from baseline 1.0, multilingual_e5 carries paraphrase
        "rare_word":         0.550,    # reduced from baseline 7.0
        "syntax":            0.102,
        "syntax_structural": 0.081,
        "lemma_min1":        0.088,
        "quotation":        35.052,    # cranked from baseline 0.0, verbatim runs dominate
        "form":              0.0,      # not meaningful outside fa/ur ghazals
    },

    # Biblical GREEK profile, 2026-08-27. The biblical_coptic values adopted
    # UNCHANGED, on measurement rather than analogy: applied to SBLGNT Romans
    # x Septuagint Isaiah against the 22 formula-marked Isaiah citations, this
    # profile scored 8 of 22 in the top ten and 15 of 22 in the top 100, where
    # the latin_epic default scored 0 and 1. That matches the equivalent
    # Coptic result at every cutoff through 100: the profile encodes the TEXT
    # TYPE (biblical prose quoting scripture verbatim), not the language.
    #
    # NOT the default for grc — classical Greek keeps latin_epic. Selected
    # explicitly by the Septuagint pivot (backend/lxx_pivot.py) or by name via
    # user_settings['weights_profile']. A refinement sweep on the Greek
    # 124-pair TSK benchmark may update these numbers; until then identity
    # with biblical_coptic is a feature, because every figure published for
    # the shape carries over.
    "biblical_greek": {
        "edit_distance":     0.795,
        "sound":            24.277,
        "exact":             0.698,
        "lemma":             0.320,
        "dictionary":        0.123,
        "semantic":         11.216,
        "rare_word":         0.550,
        "syntax":            0.102,
        "syntax_structural": 0.081,
        "lemma_min1":        0.088,
        "quotation":        35.052,
        "form":              0.0,      # not meaningful outside fa/ur ghazals
    },

    # Hebrew default, added 2026-08-30. The biblical_greek values adopted on
    # measurement, continuing the transfer chain: fitted on Sahidic Coptic
    # (Hebrews x Psalms), adopted for Greek scripture (Romans x LXX Isaiah,
    # matched the tuned Coptic system), and now validated on Hebrew with the
    # held-out 2 Samuel 22 / Psalm 18 doublet (51 pairs, whole-book search,
    # 1.76M candidates): 9/10 gold in the top ten and 31/51 by rank 100,
    # against 1/10 and 13/51 under latin_epic. The profile encodes the text
    # type (biblical near-verbatim reuse) rather than the language. A
    # Hebrew-fitted sweep may refine it later; keep the name separate from
    # biblical_greek so the two can diverge.
    "biblical_hebrew": {
        "edit_distance":     0.795,
        "sound":            24.277,
        "exact":             0.698,
        "lemma":             0.320,
        "dictionary":        0.123,
        "semantic":         11.216,
        "rare_word":         0.550,
        "syntax":            0.102,
        "syntax_structural": 0.081,
        "lemma_min1":        0.088,
        "quotation":        35.052,
        "form":              0.0,      # not meaningful outside fa/ur ghazals
    },

    # Persian, Urdu and Arabic, 2026-09-05. These languages ran on the
    # latin_epic defaults until Phase 5 validation showed single-rare-word
    # coincidences (names, rare inflected forms) tying at the score ceiling
    # in ghazal corpora. Most of that flood turned out to be common words the
    # curated stoplists had not been reaching (fixed 52d56fe); with that in
    # place a weight sweep over captured channel results found the landscape
    # nearly flat, and this hand-set profile was chosen among sane candidates
    # by the same metrics: rare_word halved twice, lemma doubled, sound and
    # edit_distance eased, quotation enabled. Kept the Rumi->Iqbal and both
    # Busiri->Qur'an gold pairs at ranks 1-2, all three Urdu radif tests at
    # rank 1, and moved the Hafez->Iqbal pair from rank 10,737 to 3,085.
    # Record: research/languages/PHASE6_PREP_2026-09-05.md, item 4.
    "persian_ghazal": {
        "edit_distance":     1.0,
        "sound":             3.0,
        "exact":             1.0,
        "lemma":             4.0,
        "dictionary":        0.5,      # 2026-09-05: Arabic root equivalence (runs only for ar
                                        # among these three). Re-fused on the Burda-Qur'an
                                        # capture: 0.5 gains near-quotations deep in the list
                                        # (@1000 7->8, @5000 15->17) with no loss on quotations;
                                        # 1.0 and above trade quotations away (ISRI roots are crude).
        "semantic":          3.0,      # 2026-09-05 starting value: multilingual-e5 line
                                        # embeddings (scripts/precompute_e5_multilang.py),
                                        # own similarity floor in semantic_similarity.py.
        "rare_word":         2.0,
        "syntax":            0.3,
        "syntax_structural": 0.5,
        "lemma_min1":        0.2,
        "quotation":         5.0,
        "form":             16.0,      # 2026-09-05, starting value for the new
                                        # refrain-and-rhyme channel (backend/poetics.py).
                                        # To be fit on the javab benchmarks
                                        # (research/languages/persian/urdu javab_recall
                                        # json files) once real-corpus runs are done.
    },

    # Experimental profile, 2026-05-17. Designed to surface paraphrase and
    # thematic intertexts that biblical_coptic suppresses, while keeping
    # verbatim recall above a sanity floor.
    #
    # Weights below are the best of two 30-iteration hill-climbing searches
    # (`evaluation/coptic_recall/run_optimization_thematic.py`), starting
    # from biblical_coptic with thematic-biased perturbations and rejecting
    # any iteration whose verbatim 29-pair R@50 dropped below 70%. The first
    # search used a narrow perturbation range (log_range=1.5), the second
    # used wide perturbation (log_range=2.5) with a different random seed.
    # The wider search found a better Pareto point at its iteration 24.
    #
    # Result vs biblical_coptic on Hebrews x Sahidic Psalms:
    #   broad TSK 124-pair R@100:  15.3% (19/124) vs 14.5% (18/124), +1 pair
    #   broad TSK 124-pair R@500:  17.7% (22/124) vs 16.1% (20/124), +2 pairs
    #   broad TSK 124-pair R@1000: 19.4% (24/124) vs 18.5% (23/124), +1 pair
    #   verbatim 29-pair R@50:     79.3% (23/29) vs 89.7% (26/29), -3 pairs
    #   verbatim 29-pair R@500:    96.6% (28/29) vs 96.6% (28/29), unchanged
    #
    # Interesting finding: the optimizer's winning shape boosts rare_word
    # (4.8 vs biblical_coptic's 0.55) and drops semantic (4.2 vs 11.2). The
    # broad-benchmark gains come from rare-word convergence in the
    # paraphrase tail, not from semantic embedding. The "thematic" label is
    # therefore partially misleading, what we have here is a "rare-word-
    # weighted biblical" profile that recovers a few extra pairs.
    #
    # The improvement is modest. Pure weight optimization plateaus here
    # because most TSK thematic pairs are not detectable by lexical-surface
    # channels at any weighting. Breaking through this ceiling requires
    # additional matching primitives (e.g., a contrastive-fine-tuned Coptic
    # embedding model trained on biblical paraphrase pairs), not just
    # weight changes. See §4.7 of the article for future-work discussion.
    #
    # Not the default for any language. Select with profile_name=
    # "biblical_coptic_thematic".
    "biblical_coptic_thematic": {
        "edit_distance":     0.182,
        "sound":            19.086,   # lower than biblical_coptic 24.3
        "exact":             0.977,
        "lemma":             0.283,
        "dictionary":        0.677,
        "semantic":          4.157,   # lower than biblical_coptic 11.2
        "rare_word":         4.816,   # raised from biblical_coptic 0.55
        "syntax":            0.142,
        "syntax_structural": 0.154,
        "lemma_min1":        0.009,
        "quotation":        13.449,   # lower than biblical_coptic 35.1
        "form":              0.0,     # not meaningful outside fa/ur ghazals
    },
}


def get_weight_profile(language=None, corpus_type=None, profile_name=None):
    """Return the appropriate channel weight dict for a search.

    Selection order:
      1. Explicit profile_name (overrides everything).
      2. (language, corpus_type) tuple lookup — future extension point.
      3. Language default: cop → biblical_coptic; he → biblical_hebrew;
         en → english; else → latin_epic.
    """
    if profile_name and profile_name in WEIGHT_PROFILES:
        return dict(WEIGHT_PROFILES[profile_name])
    if language == "cop":
        return dict(WEIGHT_PROFILES["biblical_coptic"])
    if language == "he":
        # The whole Hebrew corpus is the Hebrew Bible, so the biblical
        # profile is the right default, as it is for Coptic.
        return dict(WEIGHT_PROFILES["biblical_hebrew"])
    if language == "en":
        return dict(WEIGHT_PROFILES["english"])
    if language in ("fa", "ur", "ar"):
        return dict(WEIGHT_PROFILES["persian_ghazal"])
    return dict(WEIGHT_PROFILES["latin_epic"])


# Clamp range for user-supplied channel weights (Advanced UI). Weights are
# non-negative multipliers; the tuned defaults sit well inside this range, so
# 0–20 gives users room to experiment without letting a single channel swamp
# the fused score to a degree that would just be noise.
USER_WEIGHT_MIN = 0.0
USER_WEIGHT_MAX = 20.0


def sanitize_channel_weights(raw):
    """Validate/sanitize a user-supplied channel_weights dict.

    Returns a clean dict containing only known channel keys mapped to finite
    numbers clamped to [USER_WEIGHT_MIN, USER_WEIGHT_MAX]. Unknown keys and
    non-numeric values are dropped. Returns {} for anything unusable, so an
    empty result reliably means "no overrides" (default behavior preserved).
    """
    if not isinstance(raw, dict):
        return {}
    clean = {}
    for key, val in raw.items():
        if key not in CHANNEL_WEIGHTS:
            continue
        # Reject bools (isinstance(True, int) is True) and non-numbers.
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            continue
        num = float(val)
        if num != num or num in (float("inf"), float("-inf")):  # NaN / inf
            continue
        clean[key] = max(USER_WEIGHT_MIN, min(USER_WEIGHT_MAX, num))
    return clean


def merge_channel_weights(channel_weights, language=None, corpus_type=None,
                          profile_name=None):
    """Merge sanitized user weight overrides over the default weight profile.

    Returns None when there are no usable overrides (so callers can pass the
    result straight to fuse_results(weights=...) and get the unchanged
    language-default behavior). Otherwise returns a full weight dict: the
    language/profile default with the user's overrides applied on top.
    """
    overrides = sanitize_channel_weights(channel_weights)
    if not overrides:
        return None
    merged = get_weight_profile(language=language, corpus_type=corpus_type,
                                profile_name=profile_name)
    merged.update(overrides)
    return merged


def sanitize_channel_keys(raw):
    """Validate a user-supplied list of fusion channel keys.

    Returns a set of recognized channel keys, or None when the input is
    unusable, empty, or contains no known channels. Unknown keys are dropped.
    Returning None (never an empty set) lets callers treat "nothing usable"
    the same as "not supplied" — which keeps default behavior byte-identical
    when the user has not touched the on/off switches.

    Used for the Advanced on/off switches: the request carries the list of
    channels the user turned OFF (disabled_channels); channels not in it stay
    on. Unlike a weight of 0 (which still runs and can pull pairs in via the
    convergence bonus), a disabled channel is excluded from running entirely.
    """
    if not raw:
        return None
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, (list, tuple, set, frozenset)):
        return None
    keys = {ch for ch in raw if ch in CHANNEL_WEIGHTS}
    return keys or None


# Bonus added for each additional channel beyond the first that confirms
# a pair, rewarding cross-channel convergence as evidence of a true allusion.
# The raw bonus per extra channel is 0.75 * idf_weight, where idf_weight
# is min(1.0, geom_mean_idf)^2 (Layer 2). With squared IDF weighting,
# 0.75 is safe: even 8 extra channels on a common-word pair contribute
# little (0.75 * 8 * 0.13 = 0.78), while 4 extra channels on a distinctive
# pair contribute 0.75 * 4 * 1.0 = 3.0 — a meaningful boost.
CONVERGENCE_BONUS = 1.0   # LLM analysis: channel count ≥6 = 57-71% A/B precision; raised from 0.75

# Step bonus for high channel convergence (LLM analysis: AB precision jumps
# from 34% at 5 channels to 57% at 6 channels — a dramatic quality cliff).
HIGH_CONVERGENCE_THRESHOLD = 6      # channel count threshold for step bonus
HIGH_CONVERGENCE_BONUS = 1.0        # additive bonus when threshold met

# Interaction bonus when rare_word + sound both fire (LLM analysis: 68% AB
# precision when both present, vs 40% for rare_word alone).
RARE_SOUND_INTERACTION_BONUS = 1.5  # additive bonus for rare_word + sound synergy

# ---------------------------------------------------------------------------
# Rarity scoring parameters: graduated corpus-IDF multiplier
# ---------------------------------------------------------------------------
# The rarity multiplier uses the GEOMETRIC mean of corpus-wide IDF values
# for matched lemmas. Geometric mean penalizes pairs where even ONE word
# is ultra-common: "sum" (idf=0.007) + "locus" (idf=3.0) → geom=0.15
# (penalized) vs arithmetic mean=1.50 (not penalized). This is critical
# because function words like "est", "et", "in" appear in >95% of the
# 1429 Latin texts, making any pair containing them almost certainly noise.
#
# Entries with df=0 (surface forms not in the inverted index, e.g. "auras"
# instead of canonical "aura") are SKIPPED — treating them as ultra-rare
# would inflate the geometric mean and mask penalties for their common
# companions.
#
# Piecewise linear curve mapping geom_mean_idf → multiplier:
#   geom_idf < 0.1           → idf_floor (harshest penalty, near-stopwords)
#   0.1 ≤ geom_idf < thresh  → linear ramp from (idf_floor + 0.1) to 1.0
#   geom_idf ≥ thresh        → ≥ 1.0 (no penalty; rarity boost for Layer 3)
# ---------------------------------------------------------------------------

# Multiplier floor: the minimum rarity multiplier applied to pairs whose
# geometric mean IDF is below 0.1 (i.e., all matched lemmata are extremely
# common — words appearing in >90% of texts). Since mult is squared (Layer 1),
# the effective floor is 0.2^2 = 0.04 (96% score reduction).
RARITY_IDF_FLOOR = 0.05

# IDF threshold: the geometric mean IDF at which the multiplier reaches 1.0
# (no penalty). With 1429 Latin texts, IDF = log(1429/df):
#   df=954 (67% of texts) → idf=0.40 (penalized)
#   df=314 (22% of texts) → idf=1.51 (at threshold, no penalty)
#   df=50  (3.5% of texts) → idf=3.35 (boosted if multi-channel)
# Value of 1.5 means words appearing in more than ~22% of texts get penalized.
RARITY_IDF_THRESHOLD = 1.5

# Exponent for the base score penalty: base_score * multiplier^power.
# Higher values make the penalty steeper for common words without affecting
# rare words (mult=1.0 → 1.0^anything = 1.0). The squaring in Layer 2
# (IDF-weighted convergence) uses a fixed exponent of 2.
RARITY_PENALTY_POWER = 2.0

# Exponent applied to the rarity multiplier when scaling the convergence
# bonus: conv_mult = multiplier^power. With power=1.0, the convergence bonus
# gets the same rarity scaling as the base score (before squaring). Higher
# powers would penalize convergence more aggressively. Optimizer found 1.0
# optimal — further convergence penalty on top of squared IDF weighting
# (Layer 2) provides no benefit.
CONVERGENCE_IDF_POWER = 1.0

# Min-IDF gate: an additional penalty if ANY single matched lemma has corpus
# IDF below the threshold. Catches pairs containing truly ubiquitous words
# (per idf=0.046, cum idf=0.023, qui idf=0.002, hic idf=0.011) that
# inflate scores through multi-channel detection. Threshold 0.15 corresponds
# to words appearing in >86% of texts. Does NOT fire for moderately common
# content words like pectus (0.49), cura (0.35), arma (0.48), nec (0.44)
# which are allusive vocabulary in Latin epic despite being common in the
# corpus. Only stacks with NO_SIGNIFICANT_WORDS_PENALTY (not with normal
# multi-word matches that have at least one significant word).
RARITY_MIN_IDF_THRESHOLD = 0.15
RARITY_MIN_IDF_PENALTY = 0.30

# Rarity boost (Layer 3): for pairs with geom_idf above the threshold,
# the multiplier exceeds 1.0 to actively promote rare multi-channel matches.
# Formula: 1.0 + boost_weight * channel_factor * log(geom_idf / threshold)
# where channel_factor = min(1.0, (n_scoring_channels - 1) / 5).
# The log curve provides diminishing returns for extremely rare words,
# preventing runaway scores. The channel_factor ensures single-channel
# matches (n=1, factor=0) get zero boost — only multi-channel convergence
# on rare vocabulary is promoted. The cap prevents any multiplier from
# exceeding 2.0 regardless of how rare the vocabulary is.
# Rarity multiplier ramp start offset: the multiplier at the bottom of the
# linear ramp (geom_idf == RARITY_NEAR_STOPWORD_CUTOFF) is idf_floor + this
# value, avoiding a discontinuity at the floor/ramp boundary.
RARITY_RAMP_OFFSET = 0.1

# Geometric mean IDF below this value is treated as near-stopword territory
# (flat at idf_floor). Between this value and idf_threshold, the multiplier
# ramps linearly from (idf_floor + RARITY_RAMP_OFFSET) to 1.0.
RARITY_NEAR_STOPWORD_CUTOFF = 0.1

RARITY_BOOST_WEIGHT = 0.5          # Layer 3: scaling factor on the log-curve rarity boost for high-IDF pairs
RARITY_BOOST_CAP = 2.0             # Layer 3: hard ceiling on the rarity boost multiplier (prevents runaway scores)

# Single-word match penalty: applied to multiplier when only one unique
# lexical word is matched (n_unique_words <= 1). Since multiplier is squared
# in Layer 1, the effective penalty is 0.15^2 = 0.0225 (97.75% reduction).
# This ensures unigrams ALWAYS rank below multi-word matches, even
# penalized common-word bigrams (which get ~96% reduction). A single
# shared word is inherently less valuable than two shared words.
# Combined with convergence zeroing (Layer 2), single-word matches
# score: base * (0.15 * mult)^2 = base * 0.0225 * mult^2.
SINGLE_WORD_PENALTY = 0.12

# Relief for a single shared word that is genuinely RARE. The penalty above was
# flat, so a pair whose only shared lemma is `urbs` was demoted exactly as hard
# as a pair whose only shared lemma is `asylum`, and those are not the same
# evidence.
#
# Measured 2026-08-24 on the 213 commentator-attested Lucan-Vergil pairs
# (research/studies/2026-08-24_context_channel_calibration/). Of the gold pairs
# ranked below 10,000, most deserve to be there: their whole lexical evidence is
# `urbs` alone, or `tendo` alone, or `annus, multus`. Three do not:
#
#     rank 11,409   quercus   rarity 2.8
#     rank 12,218   asylum    rarity 3.8
#     rank 13,899   secundo   rarity 4.8
#
# `asylum` occurs in about 2% of the Latin corpus. A pair resting on it is not
# the same claim as a pair resting on `urbs`, and the flat penalty could not tell
# them apart.
#
# CROSS-LANGUAGE. The interpolation runs on rarity NORMALISED by the language's
# own corpus size, not on the raw IDF, because raw IDF is not comparable across
# languages: it is log(N) - log(df), and N is 1,648 Latin texts against 39 Hebrew
# books, so the maximum possible rarity is 7.4 in Latin and 3.7 in Hebrew. A
# threshold tuned on Latin would give Hebrew pairs no relief at all, and would
# hand every Coptic hapax the maximum. Dividing by log(N) puts a hapax at 1.0 in
# every language, which is the property that makes one curve serve all of them.
# This is the same lesson the context channel learned the hard way on the same
# day: no absolute similarity or rarity number survives a change of corpus.
SINGLE_WORD_RARE_RELIEF = 0.50   # penalty applied to a single-word match on a hapax
SINGLE_WORD_RARITY_POWER = 2.0   # >1 keeps the curve flat across common words


def _single_word_penalty(word_idf, log_reference_n):
    """Penalty for a match sharing one distinct word, scaled by that word's rarity.

    log_reference_n must be log of the LANGUAGE CORPUS size, not of whatever
    frequency basis the search is using. IDF here is already rescaled by
    _idf_scale so that a hapax scores log(N_reference) whatever the basis: on a
    hexameter basis of 218 texts the raw span is log(218)=5.4, and the scaling
    stretches it back to log(1648)=7.4. Normalising by the basis instead would
    have made every meter-basis penalty up to 1.38x too generous.

    Returns SINGLE_WORD_PENALTY for an ordinary word and up to
    SINGLE_WORD_RARE_RELIEF for one that appears in a single text. The squared
    term keeps common words near the old flat value, so this changes the ranking
    of rare single-word pairs and leaves the rest where they were:

        urbs     (rarity 1.2 of 7.4)  ->  0.13   was 0.12
        asylum   (rarity 3.8 of 7.4)  ->  0.22
        secundo  (rarity 4.8 of 7.4)  ->  0.28
        a hapax  (rarity 7.4 of 7.4)  ->  0.50
    """
    if not log_reference_n or log_reference_n <= 0 or word_idf is None or word_idf <= 0:
        return SINGLE_WORD_PENALTY
    normalised = min(1.0, max(0.0, word_idf / log_reference_n))
    span = SINGLE_WORD_RARE_RELIEF - SINGLE_WORD_PENALTY
    return SINGLE_WORD_PENALTY + span * (normalised ** SINGLE_WORD_RARITY_POWER)

# No-significant-words penalty: applied when a multi-word match has NO word
# with IDF >= RARITY_IDF_THRESHOLD.  These are bigrams of common vocabulary
# (e.g., "num + campus", "ter + centum") that carry weak allusion signal.
# Milder than SINGLE_WORD_PENALTY because having two common content words
# IS more informative than one word, just not as much as normal scoring
# suggests.  Combined with convergence zeroing, these pairs get:
#   score = base * (NO_SIG_PENALTY * mult)^2  (no convergence)
# The convergence zeroing is the primary mechanism — it removes the
# multi-channel inflation that made common-word pairs score so high.
NO_SIGNIFICANT_WORDS_PENALTY = 0.50

# Channels whose contribution to a pair's score bypasses the rarity
# multiplier entirely (added back unscaled at score-assembly time -- see
# "quotation_score_contrib" in fuse_results). Quotation's long verbatim run
# is distinctive even in common vocabulary; form's radif/qafia agreement is
# whole-poem structural evidence with no per-word rarity to penalize in the
# first place. The accumulator key stays named "quotation_score_contrib"
# (rather than being renamed) so nothing else about fuse_results' internals
# has to change for a second bypass channel to use it.
_RARITY_BYPASS_CHANNELS = ('quotation', 'form')

# ---------------------------------------------------------------------------
# Channel classification for two-pass architecture
# ---------------------------------------------------------------------------

# Lexical channels (require token co-occurrence in unit)
LEXICAL_CHANNELS = ["lemma", "lemma_min1", "exact", "rare_word"]

# Window pass: channels that benefit from 2-line sliding windows.
# Includes lexical channels (minus exact) plus dictionary.
# - Exact is excluded: it duplicates lemma's coverage on windows while being
#   the slowest window channel (character-level comparison on large pairs can
#   take 30+ minutes). Benchmark impact: 1/862 gold pairs lost (VF-Vergil).
# - Dictionary is included: its min_matches>=2 co-occurrence threshold gives
#   it the same sensitivity to unit boundaries as lexical channels.
WINDOW_CHANNELS = ["lemma", "lemma_min1", "rare_word", "dictionary"]

# Channels whose matching is exhaustive at line level (pairwise token similarity)
LINE_ONLY_CHANNELS = ["edit_distance", "sound", "semantic"]

# All channels run in the line pass
ALL_CHANNELS = list(CHANNEL_WEIGHTS.keys())

# Execution order: fast channels first for progressive streaming.
# Users see results within seconds (lemma completes in <1s) rather than
# waiting minutes for edit_distance/sound to finish.
CHANNEL_ORDER = [
    "lemma",         # fast, high quality — gives first results immediately
    "exact",         # fast, high precision
    "quotation",     # fast, very high precision for verbatim runs (biblical-text fix)
    "form",          # fast, whole-poem refrain-and-rhyme match (fa/ur ghazals only)
    "rare_word",     # fast, sparse
    "dictionary",    # fast-medium
    "syntax",        # fast, DB lookup
    "lemma_min1",    # fast, high-recall
    "semantic",      # slow (~2 min), I/O-bound
    "sound",         # slow (~3 min), CPU-bound multiprocessing
    "edit_distance",  # slowest (~3.5 min), CPU-bound multiprocessing
]

# Channels that require language-specific resources. Channels not listed
# here run for all languages (lemma, lemma_min1, exact, semantic, rare_word).
# If a channel's required resource is missing for the search language, it is
# skipped and not counted in the "N channels" progress message.
CHANNEL_LANGUAGE_SUPPORT = {
    "dictionary":    {"la", "grc", "cop", "ar"},  # Latin/Greek synonym pairs; Coptic uses Coptic Wordnet (Slaughter et al. 2019);
                                             # Arabic (2026-09-05): root equivalence, backend/arabic/roots.py. fa/ur: nothing yet
    "sound":         {"la", "grc", "cop", "en", "he", "fa", "ur", "ar"},  # character trigram Jaccard similarity (language-agnostic)
    "edit_distance": {"la", "grc", "cop", "en", "he", "fa", "ur", "ar"},  # Levenshtein fuzzy matching (language-agnostic)
    "syntax":        {"la", "grc", "cop"},  # requires syntax DB (syntax_latin.db / syntax_greek.db / syntax_coptic.db)
                                             # fa/ur/ar excluded: no syntax DB
    "semantic":      {"la", "grc", "en", "cop", "he", "fa", "ur", "ar"},  # SPhilBERTa (la/grc/en) + multilingual-e5-large (cop, fa, ur, ar) + fine-tuned MiqraBERT (he)
                                             # fa/ur/ar excluded: no semantic model wired for these languages (AUDIT_2026-09-03.md)
    "quotation":     {"la", "grc", "cop", "en", "he", "fa", "ur", "ar"},  # runs of identical tokens — language-agnostic
    "form":          {"fa", "ur", "ar"},  # refrain-and-rhyme (radif/qafia) for Persian and
                                           # Urdu ghazals; rhyme-letter (rawi) only for Arabic
                                           # qasidas (one poem per text file). backend/poetics.py
}

# Persian/Urdu/Arabic (fa/ur/ar), added 2026-09-03 (deploy plan Phase 3, gap A2
# code half): registered for exactly the language-agnostic channels the
# 2026-09-03 audit found actually runnable on these three (sound,
# edit_distance, quotation here, plus lemma/lemma_min1/exact/rare_word, which
# are unrestricted and already ran for every language before this change).
# That is 7 of 11 channels, matching every one of the old dev-branch findings
# (tesserae-persian, tesserae-multilang) exactly. dictionary/syntax/semantic
# are deliberately NOT added: no cross-lingual synonym CSV, no syntax DB, and
# no semantic embedding model exists for fa/ur/ar in this codebase yet.
# No WEIGHT_PROFILES entry is added for any of the three: neither source
# workspace had one (Urdu explicitly falls through to latin_epic per its own
# audit note), so none is invented here.


def get_channels_for_language(language):
    """Return the list of channels that are meaningful for a given language."""
    return [ch for ch in CHANNEL_ORDER
            if ch not in CHANNEL_LANGUAGE_SUPPORT
            or language in CHANNEL_LANGUAGE_SUPPORT[ch]]


# Channels expensive enough (quadratic per-line-pair comparison over N*M lines)
# that running them at weight 0 is pure wasted work: fusion multiplies their
# matches by the channel weight, so a zero weight means they contribute nothing
# to the score. The English default profile zeroes sound + edit_distance; on a
# large English pair (e.g. full Paradise Lost x a Bible book, ~16M line pairs)
# those two channels are the slowest and would run for minutes only to be
# discarded. Skip a heavy channel whenever its EFFECTIVE weight is 0. A user who
# weights it up in the Advanced UI raises the effective weight above 0, which
# re-enables it. Only the two heavy sub-lexical channels are eligible, so
# zero-weight-by-default channels that are cheap and feed convergence
# (e.g. quotation for Latin) keep running exactly as before.
_SKIP_IF_ZERO_WEIGHT = frozenset({"sound", "edit_distance"})


def _drop_zero_weight_heavy(channels, effective_weights, language):
    """Drop heavy channels whose effective weight is 0 (they contribute nothing).

    effective_weights may be None (no user overrides), in which case the
    language-default profile is consulted. Returns a new list preserving order.
    """
    weights = effective_weights if effective_weights is not None \
        else get_weight_profile(language=language)
    kept = []
    for ch in channels:
        if ch in _SKIP_IF_ZERO_WEIGHT and not weights.get(ch, 0):
            logger.info("[FUSION] Skipping channel '%s': effective weight is 0 "
                        "(contributes nothing to the fused score)", ch)
            continue
        kept.append(ch)
    return kept

# Channel configurations (match the evaluation study)
CHANNEL_CONFIGS = {
    "lemma": {
        "match_type": "lemma",
        "min_matches": 2,
        "language": "la",
        "stoplist_basis": "source_target",
        "stoplist_size": -1,
        # function words are never matching features (2026-09-20, see
        # backend/matcher.py find_matches and docs/DECISIONS.md)
        "exclude_function_words": True,
        "unbounded_scoring": True,
        # cap added 2026-09-20: the only channel without one. It binds only
        # on very long pairs (Aeneid x Metamorphoses: 394k window pairs
        # share two non-function lemmas; the benchmark pairs have 28k-33k)
        # and keeps the top 200k candidates by quick IDF, like lemma_min1.
        "max_results": 50000,
        "use_edit_distance": False,
        "use_sound": False,
        "use_pos": False,
        "use_syntax": False,
    },
    "lemma_min1": {
        "match_type": "lemma",
        "min_matches": 1,
        "language": "la",
        "stoplist_basis": "source_target",
        "stoplist_size": -1,
        # function words are never matching features (2026-09-20, see
        # backend/matcher.py find_matches and docs/DECISIONS.md)
        "exclude_function_words": True,
        "unbounded_scoring": True,
        "max_results": 50000,  # cap: weight is only 0.3, diminishing returns beyond top 50K
        "use_edit_distance": False,
        "use_sound": False,
        "use_pos": False,
        "use_syntax": False,
    },
    "exact": {
        "match_type": "exact",
        "min_matches": 2,
        "language": "la",
        "stoplist_basis": "source_target",
        "stoplist_size": -1,
        # function words are never matching features (2026-09-20, see
        # backend/matcher.py find_matches and docs/DECISIONS.md)
        "exclude_function_words": True,
        "unbounded_scoring": True,
        "max_results": 50000,  # cap added 2026-09-20, same reason as lemma
        "use_edit_distance": False,
        "use_sound": False,
        "use_pos": False,
        "use_syntax": False,
    },
    "semantic": {
        "match_type": "semantic",
        "min_matches": 2,
        "language": "la",
        "unbounded_scoring": True,
        "min_semantic_matches": 0,
        "semantic_only_threshold": 0.85,
        "min_semantic_score": 0.5,
        "semantic_top_n": 100,
        "max_results": 50000,
        "use_edit_distance": False,
        "use_sound": False,
        "use_pos": False,
        "use_syntax": False,
    },
    "dictionary": {
        "match_type": "dictionary",
        "min_matches": 2,
        "language": "la",
        "include_lemma_matches": True,
        "unbounded_scoring": True,
        # cap added 2026-09-20: with include_lemma_matches the channel
        # re-finds every two-shared-lemma pair plus synonym pairs and had no
        # cap; Seneca's Letters x Aeneid blew 12 GB in its window step
        "max_results": 50000,
        "use_edit_distance": False,
        "use_sound": False,
        "use_pos": False,
        "use_syntax": False,
    },
    "sound": {
        "match_type": "sound",
        "min_matches": 2,
        "language": "la",
        "unbounded_scoring": True,
        "max_results": 50000,
        "use_edit_distance": False,
        "use_sound": False,
        "use_pos": False,
        "use_syntax": False,
    },
    "edit_distance": {
        "match_type": "edit_distance",
        "min_matches": 2,
        "language": "la",
        "unbounded_scoring": True,
        "edit_include_exact": True,
        "edit_min_shared_trigrams": 1,
        "min_edit_similarity": 0.6,
        "edit_top_n": 100,
        "max_results": 50000,
        "use_edit_distance": False,
        "use_sound": False,
        "use_pos": False,
        "use_syntax": False,
    },
    "syntax": {
        "match_type": "syntax",
    },
    "rare_word": {
        "match_type": "rare_word",
        "min_matches": 1,
        "language": "la",
        "unbounded_scoring": True,
        # cap added 2026-09-20: the channel had none; in English every shared
        # lemma was "rare" (df <= 100 of 42 works), 431k window matches for
        # Paradise Lost Book 1 x Hyperion, 12 GB blown for the whole poem.
        # The cap stays, but the cause is fixed below: the threshold is no
        # longer a fixed 100 for every language.
        "max_results": 50000,
        # No rare_word_max_occurrences here any more. A fixed 100 was set
        # against Latin's 744 works and overrode the per-language default,
        # which is why English called every shared word rare. The threshold
        # now comes from hapax.rare_word_threshold, computed from the size of
        # the language's own corpus. A caller may still pass this setting to
        # override it for a single search.
        "use_edit_distance": False,
        "use_sound": False,
        "use_pos": False,
        "use_syntax": False,
    },
    "quotation": {
        "match_type": "quotation",
        "language": "la",
        "quotation_min_run": 3,
        "quotation_max_results": 50000,
    },
    "form": {
        "match_type": "form",
        "language": "la",  # overridden per-search below, like every other channel config
        "form_max_results": 50000,
    },
}


def make_window_units(line_units):
    """Create 2-line sliding window units from line units.

    Each window combines consecutive lines into a single unit with
    combined text, tokens, lemmas, and a range ref like 'luc. 1.1-luc. 1.2'.
    """
    windows = []
    for i in range(len(line_units) - 1):
        u1 = line_units[i]
        u2 = line_units[i + 1]
        window = {
            'ref': f"{u1['ref']}-{u2['ref']}",
            'text': u1['text'] + '\n' + u2['text'],
            'tokens': u1['tokens'] + u2['tokens'],
            'original_tokens': (
                u1.get('original_tokens', u1['tokens'])
                + u2.get('original_tokens', u2['tokens'])
            ),
            'lemmas': u1['lemmas'] + u2['lemmas'],
            'pos_tags': u1.get('pos_tags', []) + u2.get('pos_tags', []),
            'line_refs': [u1['ref'], u2['ref']],
            'line_token_counts': [len(u1['tokens']), len(u2['tokens'])],
        }
        windows.append(window)
    return windows


@lru_cache(maxsize=262144)
def parse_ref(ref):
    """Parse a single-line ref like 'luc. 1.5' → (book, line).

    Cached: the closing merge of a large comparison parses the same few
    thousand references over a million times, and the result is a tuple.
    """
    nums = [int(x) for x in re.findall(r'\d+', ref)]
    if len(nums) >= 2:
        return nums[-2], nums[-1]
    return None, None


@lru_cache(maxsize=262144)
def parse_range_ref(ref):
    """Parse a ref that may be a range like 'luc. 1.1-luc. 1.2'.
    Returns (book, start_line, end_line)."""
    if '-' in ref:
        parts = ref.split('-', 1)
        nums_left = [int(x) for x in re.findall(r'\d+', parts[0])]
        nums_right = [int(x) for x in re.findall(r'\d+', parts[1])]
        if len(nums_left) >= 2 and len(nums_right) >= 2:
            book_start, line_start = nums_left[-2], nums_left[-1]
            book_end, line_end = nums_right[-2], nums_right[-1]
            if book_start == book_end:
                return book_start, line_start, line_end
            else:
                return book_start, line_start, line_start
    book, line = parse_ref(ref)
    if book is not None:
        return book, line, line
    return None, None, None


# ---------------------------------------------------------------------------
# Syntax channel: load pre-parsed data from syntax DBs
# ---------------------------------------------------------------------------

_SYNTAX_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "data", "inverted_index", "syntax_latin.db",
)

_SYNTAX_GREEK_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "data", "inverted_index", "syntax_greek.db",
)

_SYNTAX_COPTIC_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "data", "inverted_index", "syntax_coptic.db",
)


def _syntax_db_for_language(lang):
    if lang == 'grc':
        return _SYNTAX_GREEK_DB_PATH
    if lang == 'cop':
        return _SYNTAX_COPTIC_DB_PATH
    return _SYNTAX_DB_PATH

_SYNTAX_PARSE_CACHE = {}
_SYNTAX_CACHE_MAX = 50  # LRU-style cap: evict oldest when exceeded


def _load_syntax_for_text(db_path, text_filename):
    """Load syntax parses from syntax_latin.db for a text.

    Results are cached at module level so repeated searches on the same
    text avoid re-reading the database.  Cache is bounded to
    _SYNTAX_CACHE_MAX entries to prevent unbounded memory growth.

    Returns dict: ref → {"lemmas": [...], "upos": [...], "heads": [...],
                          "deprels": [...], "feats": [...], "tokens": [...]}
    """
    if text_filename in _SYNTAX_PARSE_CACHE:
        return _SYNTAX_PARSE_CACHE[text_filename]

    if not os.path.exists(db_path):
        return {}

    try:
        conn = sqlite3.connect(db_path, timeout=5)
    except sqlite3.OperationalError:
        # DB may be locked by a build process; try immutable read-only
        uri = f"file:{db_path}?mode=ro&immutable=1"
        conn = sqlite3.connect(uri, uri=True)
    cur = conn.cursor()

    # try/finally, so a row with unreadable JSON cannot leave the connection
    # open. Every early return closed it by hand and the success path closed
    # it at the end, but an exception from fetchall or from json.loads walked
    # straight past all three, and a leaked SQLite handle can hold a file
    # lock that outlives the request (code review, 2026-09-21).
    try:
        try:
            cur.execute("SELECT text_id FROM texts WHERE filename = ?", (text_filename,))
        except sqlite3.OperationalError:
            conn.close()
            # Retry with immutable read-only
            uri = f"file:{db_path}?mode=ro&immutable=1"
            conn = sqlite3.connect(uri, uri=True)
            cur = conn.cursor()
            cur.execute("SELECT text_id FROM texts WHERE filename = ?", (text_filename,))
        row = cur.fetchone()
        if not row:
            return {}

        text_id = row[0]
        cur.execute(
            "SELECT ref, tokens, lemmas, upos, heads, deprels, feats "
            "FROM syntax WHERE text_id = ?",
            (text_id,),
        )

        parses = {}
        for ref, tokens, lemmas, upos, heads, deprels, feats in cur.fetchall():
            parses[ref] = {
                "tokens": json.loads(tokens) if tokens else [],
                "lemmas": json.loads(lemmas) if lemmas else [],
                "upos": json.loads(upos) if upos else [],
                "heads": json.loads(heads) if heads else [],
                "deprels": json.loads(deprels) if deprels else [],
                "feats": json.loads(feats) if feats else [],
            }
    finally:
        conn.close()
    # Evict oldest entries if cache exceeds limit
    if len(_SYNTAX_PARSE_CACHE) >= _SYNTAX_CACHE_MAX:
        oldest = next(iter(_SYNTAX_PARSE_CACHE))
        del _SYNTAX_PARSE_CACHE[oldest]
    _SYNTAX_PARSE_CACHE[text_filename] = parses
    return parses


def _compute_syntax_score(source_parse, target_parse):
    """Compute syntax similarity between two parsed lines.

    Mirrors compute_syntax_similarity() from syntax_parser.py but operates
    directly on the DB parse format (lists) without building SyntaxSentence
    objects, for efficiency in bulk comparison.

    Returns 0.0 if no shared lemmas; otherwise a score in [0, 1].
    """
    s_lemmas = source_parse["lemmas"]
    s_deprels = source_parse["deprels"]
    s_upos = source_parse["upos"]

    t_lemmas = target_parse["lemmas"]
    t_deprels = target_parse["deprels"]
    t_upos = target_parse["upos"]

    # Build lemma → (deprel, upos) maps, excluding punctuation
    s_roles = {}
    for i, lemma in enumerate(s_lemmas):
        if i < len(s_upos) and s_upos[i] not in ("PUNCT", "X") and lemma:
            s_roles[lemma.lower()] = (
                s_deprels[i] if i < len(s_deprels) else "",
                s_upos[i],
            )

    t_roles = {}
    for i, lemma in enumerate(t_lemmas):
        if i < len(t_upos) and t_upos[i] not in ("PUNCT", "X") and lemma:
            t_roles[lemma.lower()] = (
                t_deprels[i] if i < len(t_deprels) else "",
                t_upos[i],
            )

    shared = set(s_roles.keys()) & set(t_roles.keys())
    if not shared:
        return 0.0

    from backend.syntax_parser import get_deprel_category

    score = 0.0
    max_score = len(shared)

    for lemma in shared:
        s_deprel, s_pos = s_roles[lemma]
        t_deprel, t_pos = t_roles[lemma]

        if s_deprel == t_deprel:
            score += 1.0
        elif get_deprel_category(s_deprel) == get_deprel_category(t_deprel):
            score += 0.7
        elif s_pos == t_pos:
            score += 0.4

    # Structure signature bonus (core argument overlap)
    s_core = sorted(
        s_deprels[i]
        for i in range(len(s_deprels))
        if i < len(s_upos)
        and s_upos[i] not in ("PUNCT", "X")
        and get_deprel_category(s_deprels[i]) == "core"
    )
    t_core = sorted(
        t_deprels[i]
        for i in range(len(t_deprels))
        if i < len(t_upos)
        and t_upos[i] not in ("PUNCT", "X")
        and get_deprel_category(t_deprels[i]) == "core"
    )
    if s_core and t_core:
        overlap = len(set(s_core) & set(t_core))
        union = len(set(s_core) | set(t_core))
        if union > 0:
            score += (overlap / union) * 0.5
            max_score += 0.5

    return score / max_score if max_score > 0 else 0.0


def _compute_structural_score(source_parse, target_parse):
    """Score structural similarity based on dependency head patterns.

    For pairs with no shared lemmas — compares head arrays and deprel
    sequences directly to detect syntactic imitation without lexical overlap.

    Returns a score in [0, 1] or 0.0 if structures don't match well enough.
    """
    s_heads = source_parse.get("heads", [])
    t_heads = target_parse.get("heads", [])
    s_deprels = source_parse.get("deprels", [])
    t_deprels = target_parse.get("deprels", [])
    s_upos = source_parse.get("upos", [])
    t_upos = target_parse.get("upos", [])

    if not s_heads or not t_heads:
        return 0.0

    # Filter out punctuation tokens for comparison
    def _filter_non_punct(heads, deprels, upos):
        filtered_h, filtered_d, filtered_u = [], [], []
        for i in range(min(len(heads), len(upos))):
            if upos[i] not in ("PUNCT", "X"):
                filtered_h.append(heads[i])
                filtered_d.append(deprels[i] if i < len(deprels) else "")
                filtered_u.append(upos[i])
        return filtered_h, filtered_d, filtered_u

    s_h, s_d, s_u = _filter_non_punct(s_heads, s_deprels, s_upos)
    t_h, t_d, t_u = _filter_non_punct(t_heads, t_deprels, t_upos)

    if not s_h or not t_h:
        return 0.0

    # Must be same length to have identical structure
    if len(s_h) != len(t_h):
        return 0.0

    # 1. Head pattern match — compare relative head indices
    # Normalize: convert absolute head indices to relative patterns
    head_match = (tuple(s_h) == tuple(t_h))
    if not head_match:
        return 0.0

    # 2. Deprel sequence similarity
    deprel_matches = sum(1 for a, b in zip(s_d, t_d) if a == b)
    deprel_score = deprel_matches / len(s_d) if s_d else 0.0

    # 3. UPOS sequence similarity
    upos_matches = sum(1 for a, b in zip(s_u, t_u) if a == b)
    upos_score = upos_matches / len(s_u) if s_u else 0.0

    # Combined score: head match (0.5) + deprel agreement (0.3) + upos (0.2)
    score = 0.5 + 0.3 * deprel_score + 0.2 * upos_score
    return score


def _score_structural_chunk(args):
    """Worker function for parallel structural fingerprint scoring."""
    pairs, min_score = args
    hits = []
    for source_ref, source_parse, target_ref, target_parse in pairs:
        score = _compute_structural_score(source_parse, target_parse)
        if score >= min_score:
            hits.append((source_ref, target_ref, score))
    return hits


# Pair-size gates removed: dictionary (inverted index), lemma_min1 (IDF
# pre-filter), and syntax (caching + multiprocessing) are now fast enough
# to run on any pair size.  All 9 channels always run.


def _score_syntax_chunk(args):
    """Worker function for parallel syntax scoring."""
    pairs, min_score = args
    hits = []
    for source_ref, source_parse, target_ref, target_parse in pairs:
        score = _compute_syntax_score(source_parse, target_parse)
        if score >= min_score:
            hits.append((source_ref, target_ref, score))
    return hits


def find_syntax_matches(source_units, target_units, source_id, target_id,
                        min_score=0.1, max_results=50000,
                        source_language='la', target_language='la',
                        cancellation=None):
    """Find syntax matches between source and target using syntax DBs.

    Two paths:
      A) Lemma-gated: pairs sharing content lemmas (excluding function words),
         scored by deprel/upos agreement at shared lemma positions
         (_compute_syntax_score). For Greek (large texts), requires 2+ shared
         content lemmas to keep candidates manageable. For Latin, 1+ suffices.
      B) Structural fingerprint: pairs with identical head patterns (no shared
         lemmas required), scored by deprel/upos sequence similarity
         (_compute_structural_score). Catches syntactic imitation without
         lexical overlap (e.g., Thomas's Georg. 3.481 / DRN 6.1140).

    For cross-lingual pairs (e.g., Greek source, Latin target), loads from
    the appropriate DB for each side. UD dependency labels are language-
    independent, so structural fingerprint matching works cross-lingually.

    Returns results in the same format as other channels.
    """
    if cancellation:
        cancellation.check()
    source_db = _syntax_db_for_language(source_language)
    target_db = _syntax_db_for_language(target_language)
    source_parses = _load_syntax_for_text(source_db, source_id)
    target_parses = _load_syntax_for_text(target_db, target_id)

    if not source_parses or not target_parses:
        logger.info(f"[SYNTAX] No syntax data for {source_id} or {target_id}")
        return []

    # Build ref → unit lookup for both texts
    source_by_ref = {u["ref"]: u for u in source_units}
    target_by_ref = {u["ref"]: u for u in target_units}

    # For large Greek text pairs, use function-word stoplists to limit
    # candidate explosion. For Latin, skip stoplist filtering — function-word
    # syntax matches add convergence bonus for multi-channel pairs.
    n_source = len(source_parses)
    n_target = len(target_parses)
    large_pair = n_source * n_target > 20_000_000

    if large_pair:
        source_stoplist = _STOPLISTS.get(source_language, set())
        target_stoplist = _STOPLISTS.get(target_language, set())
        stoplist = source_stoplist | target_stoplist
        MIN_SHARED_CONTENT_LEMMAS = 2
    else:
        stoplist = set()
        MIN_SHARED_CONTENT_LEMMAS = 1

    # Build lemma → [target_ref] inverted index from parsed target data
    target_lemma_index = defaultdict(set)
    for ref, parse in target_parses.items():
        if cancellation:
            cancellation.check()
        for i, lemma in enumerate(parse["lemmas"]):
            if (
                i < len(parse["upos"])
                and parse["upos"][i] not in ("PUNCT", "X")
                and lemma
                and (not stoplist or lemma.lower() not in stoplist)
            ):
                target_lemma_index[lemma.lower()].add(ref)

    # --- Path A: Lemma-gated candidates ---
    candidate_pairs = []
    for source_ref, source_parse in source_parses.items():
        if cancellation:
            cancellation.check()
        if source_ref not in source_by_ref:
            continue

        # Count shared lemmas per target ref
        target_hit_counts = Counter()
        for i, lemma in enumerate(source_parse["lemmas"]):
            if (
                i < len(source_parse["upos"])
                and source_parse["upos"][i] not in ("PUNCT", "X")
                and lemma
                and (not stoplist or lemma.lower() not in stoplist)
            ):
                for target_ref in target_lemma_index.get(lemma.lower(), set()):
                    target_hit_counts[target_ref] += 1

        for target_ref, count in target_hit_counts.items():
            if count < MIN_SHARED_CONTENT_LEMMAS:
                continue
            if target_ref not in target_by_ref:
                continue
            target_parse = target_parses.get(target_ref)
            if target_parse:
                candidate_pairs.append(
                    (source_ref, source_parse, target_ref, target_parse)
                )

    num_candidates = len(candidate_pairs)

    # Score lemma-gated candidates — use multiprocessing for large sets
    if num_candidates > 50000:
        from backend.worker_util import safe_worker_count
        num_workers = safe_worker_count()
        chunk_size = (num_candidates + num_workers - 1) // num_workers
        chunks = [
            candidate_pairs[i:i + chunk_size]
            for i in range(0, num_candidates, chunk_size)
        ]
        logger.info(f"[SYNTAX] Parallel: {num_candidates:,} candidates, "
                    f"{num_workers} workers, {chunk_size:,} per chunk")
        chunk_results = cancellable_pool_map(
            _score_syntax_chunk, [(chunk, min_score) for chunk in chunks],
            num_workers, cancellation)
        scored_pairs = []
        for chunk_hits in chunk_results:
            if cancellation:
                cancellation.check()
            scored_pairs.extend(chunk_hits)
    else:
        scored_pairs = []
        for source_ref, source_parse, target_ref, target_parse in candidate_pairs:
            if cancellation:
                cancellation.check()
            score = _compute_syntax_score(source_parse, target_parse)
            if score >= min_score:
                scored_pairs.append((source_ref, target_ref, score))

    lemma_pair_set = {(s, t) for s, t, _ in scored_pairs}
    # Track fingerprint pairs separately for distinct channel output
    fingerprint_scored = []

    # --- Path B: Structural fingerprint candidates (no shared lemmas needed) ---
    # Build head-pattern → [target_ref] index from target parses
    def _head_fingerprint(parse):
        """Create a hashable fingerprint from non-punct head indices."""
        heads = parse.get("heads", [])
        upos = parse.get("upos", [])
        filtered = tuple(
            heads[i] for i in range(min(len(heads), len(upos)))
            if upos[i] not in ("PUNCT", "X")
        )
        return filtered if len(filtered) >= 3 else None  # skip trivially short

    target_fingerprint_index = defaultdict(list)
    target_fp_counts = Counter()
    for ref, parse in target_parses.items():
        if cancellation:
            cancellation.check()
        if ref not in target_by_ref:
            continue
        fp = _head_fingerprint(parse)
        if fp is not None:
            target_fingerprint_index[fp].append(ref)
            target_fp_counts[fp] += 1

    # Count source fingerprint frequencies for rarity filtering
    source_fp_counts = Counter()
    for source_ref, source_parse in source_parses.items():
        if cancellation:
            cancellation.check()
        if source_ref not in source_by_ref:
            continue
        fp = _head_fingerprint(source_parse)
        if fp is not None:
            source_fp_counts[fp] += 1

    # Fingerprint rarity filter: skip patterns that are too common in
    # the text pair.  Common patterns (e.g., Verb+Object 2-token lines)
    # match hundreds of unrelated line pairs.  Rare patterns are the
    # ones that indicate genuine structural imitation.
    MAX_FINGERPRINT_FREQ = 4  # combined source + target occurrences
    skipped_common = 0

    fingerprint_pairs = []
    for source_ref, source_parse in source_parses.items():
        if cancellation:
            cancellation.check()
        if source_ref not in source_by_ref:
            continue
        fp = _head_fingerprint(source_parse)
        if fp is None:
            continue
        combined_freq = source_fp_counts[fp] + target_fp_counts.get(fp, 0)
        if combined_freq > MAX_FINGERPRINT_FREQ:
            skipped_common += target_fp_counts.get(fp, 0)
            continue
        matching_targets = target_fingerprint_index.get(fp, [])
        for target_ref in matching_targets:
            # Skip pairs already found by lemma gate
            if (source_ref, target_ref) in lemma_pair_set:
                continue
            target_parse = target_parses[target_ref]
            fingerprint_pairs.append(
                (source_ref, source_parse, target_ref, target_parse)
            )

    num_fp_candidates = len(fingerprint_pairs)
    logger.info(f"[SYNTAX] Fingerprint: {len(target_fingerprint_index):,} unique patterns, "
                f"{num_fp_candidates:,} novel candidate pairs "
                f"(skipped {skipped_common:,} from common patterns)")

    # Score fingerprint candidates
    if num_fp_candidates > 50000:
        from backend.worker_util import safe_worker_count
        num_workers = safe_worker_count()
        chunk_size = (num_fp_candidates + num_workers - 1) // num_workers
        chunks = [
            fingerprint_pairs[i:i + chunk_size]
            for i in range(0, num_fp_candidates, chunk_size)
        ]
        chunk_results = cancellable_pool_map(
            _score_structural_chunk, [(chunk, min_score) for chunk in chunks],
            num_workers, cancellation)
        for chunk_hits in chunk_results:
            if cancellation:
                cancellation.check()
            fingerprint_scored.extend(chunk_hits)
    else:
        for source_ref, source_parse, target_ref, target_parse in fingerprint_pairs:
            if cancellation:
                cancellation.check()
            score = _compute_structural_score(source_parse, target_parse)
            if score >= min_score:
                fingerprint_scored.append((source_ref, target_ref, score))

    # Cap scored pairs BEFORE building result dicts (avoids building millions
    # of dicts only to discard most of them)
    if max_results > 0 and len(scored_pairs) > max_results:
        scored_pairs.sort(key=lambda x: x[2], reverse=True)
        scored_pairs = scored_pairs[:max_results]

    logger.info(f"[SYNTAX] {len(source_parses)} source, {len(target_parses)} target parses; "
                f"{num_candidates:,} lemma-gated + {num_fp_candidates:,} fingerprint comparisons; "
                f"{len(scored_pairs)} lemma + {len(fingerprint_scored)} fingerprint matches (score >= {min_score})")

    # Build result dicts — separate lists for lemma-gated and fingerprint
    def _build_results(pair_list):
        out = []
        for source_ref, target_ref, score in pair_list:
            if cancellation:
                cancellation.check()
            source_unit = source_by_ref[source_ref]
            target_unit = target_by_ref[target_ref]
            out.append({
                "source": {
                    "ref": source_ref,
                    "text": source_unit.get("text", ""),
                    "tokens": source_unit.get("tokens", []),
                    "lemmas": source_unit.get("lemmas", []),
                    "highlight_indices": [],
                },
                "target": {
                    "ref": target_ref,
                    "text": target_unit.get("text", ""),
                    "tokens": target_unit.get("tokens", []),
                    "lemmas": target_unit.get("lemmas", []),
                    "highlight_indices": [],
                },
                "score": score,
                "overall_score": score,
                "matched_words": [],
            })
        return out

    lemma_results = _build_results(scored_pairs)
    fp_results = _build_results(fingerprint_scored)

    return {"syntax": lemma_results, "syntax_structural": fp_results}


def run_channel(channel_name, config, source_units, target_units,
                matcher, scorer, source_id, target_id,
                source_path=None, target_path=None,
                source_language='la', target_language='la', cancellation=None,
                freq_units=None):
    """Run a single search channel and return scored results.

    freq_units: (source_units, target_units) of the two whole texts when the
    units passed are one part of a source; the lemma counts of the quick-IDF
    pre-filter and the scorer then come from the whole texts.
    """
    match_type = config.get("match_type", "lemma")
    settings = dict(config)
    if cancellation:
        cancellation.check()

    if match_type == "syntax":
        # Syntax channel uses its own scoring from syntax DBs
        # Returns dict: {"syntax": [...], "syntax_structural": [...]}
        max_results = config.get("max_results", 50000)
        min_score = settings.get("min_score", 0.1)
        return find_syntax_matches(
            source_units, target_units,
            source_id, target_id,
            min_score=min_score,
            max_results=max_results,
            source_language=source_language,
            target_language=target_language,
            cancellation=cancellation,
        )

    if match_type == "semantic":
        from backend.semantic_similarity import find_semantic_matches
        if source_path:
            settings["source_text_path"] = source_path
        if target_path:
            settings["target_text_path"] = target_path
        matches, _ = find_semantic_matches(source_units, target_units, settings, cancellation)
    elif match_type == "dictionary":
        from backend.semantic_similarity import find_dictionary_matches
        cap = config.get("max_results", 0)
        if cap > 0:
            settings["candidate_cap"] = cap * 4  # bounded in the matcher, see the lemma branch
        matches, _ = find_dictionary_matches(source_units, target_units, settings, cancellation)
    elif match_type == "sound":
        matches, _ = matcher.find_sound_matches(source_units, target_units, settings, cancellation)
    elif match_type == "edit_distance":
        matches, _ = matcher.find_edit_distance_matches(
            source_units, target_units, settings, cancellation
        )
    elif match_type == "rare_word":
        try:
            from backend.blueprints.hapax import find_rare_word_matches_direct
            language = settings.get("language", "la")
            # "Rare" is a share of the corpus, not a fixed count. See
            # hapax.rare_word_threshold. Coptic's hand-set 25, for sub-word
            # tokenisation that inflates its document counts, is reproduced by
            # the share itself: 0.12 of its 180 works is 22.
            from backend.blueprints.hapax import rare_word_threshold
            default_max_occ = rare_word_threshold(language)
            max_occ = settings.get("rare_word_max_occurrences", default_max_occ)
            cap = config.get("max_results", 0)
            matches = find_rare_word_matches_direct(
                source_units, target_units,
                language=language,
                max_occurrences=max_occ,
                candidate_cap=cap * 4 if cap > 0 else 0,  # bounded, see the lemma branch
            )
        except (ImportError, AttributeError):
            matches = []
    elif match_type == "quotation":
        matches, _ = matcher.find_quotation_matches(
            source_units, target_units, settings
        )
    elif match_type == "form":
        from backend.poetics import find_form_matches
        matches, _ = find_form_matches(source_units, target_units, settings)
    else:
        # lemma or exact. Bound the candidate list inside the matcher (same
        # quick-IDF ranking and the same 4x buffer as the pre-filter below),
        # so memory does not grow with source units times target units.
        cap = config.get("max_results", 0)
        if cap > 0:
            settings["candidate_cap"] = cap * 4
        matches, _ = matcher.find_matches(source_units, target_units, settings, None, cancellation)

    if not matches:
        return []

    # IDF pre-filter: when a per-channel cap is set and the raw match count
    # far exceeds it, estimate each match's score by summing IDF of matched
    # lemmas and keep only the top candidates.  This avoids scoring hundreds
    # of thousands of low-value matches (the main bottleneck for lemma_min1).
    max_results = config.get("max_results", 0)
    if max_results > 0 and len(matches) > max_results * 2:
        lemma_freq = Counter()
        count_src, count_tgt = freq_units if freq_units is not None else (source_units, target_units)
        for u in count_src:
            for lem in set(u.get('lemmas', [])):
                lemma_freq[lem] += 1
        for u in count_tgt:
            for lem in set(u.get('lemmas', [])):
                lemma_freq[lem] += 1
        total_docs = len(count_src) + len(count_tgt)

        def _quick_idf(match):
            return sum(
                math.log((total_docs + 1) / (lemma_freq.get(l, 1) + 1)) + 1
                for l in match.get('matched_lemmas', [])
            )

        for m in matches:
            m['_quick_score'] = _quick_idf(m)
        matches.sort(key=lambda m: m['_quick_score'], reverse=True)
        kept = max_results * 4  # 4x buffer for distance-factor reranking
        logger.info(f"[{channel_name.upper()}] IDF pre-filter: {len(matches):,} → {kept:,} matches")
        matches = matches[:kept]

    scored = scorer.score_matches(
        matches, source_units, target_units, settings, source_id, target_id,
        freq_units=freq_units,
    )

    # Per-channel result cap: retain only the top-scoring results from each
    # channel before fusion.
    if max_results > 0 and len(scored) > max_results:
        scored.sort(
            key=lambda r: r.get("overall_score") or r.get("score") or 0,
            reverse=True,
        )
        scored = scored[:max_results]

    return scored


# ---------------------------------------------------------------------------
# Corpus-IDF utilities for graduated rarity multiplier
# ---------------------------------------------------------------------------

_corpus_doc_freq_cache = {}   # (language, lemma) -> final document frequency
_corpus_raw_df_cache = {}     # (language, lemma) -> raw document frequency
_total_texts_cache = {}
_headword_map_cache = {}

# Meter-specific IDF caches (keyed by meter name, e.g. "hexameter")
_meter_doc_freq_cache = {}   # meter -> {lemma: doc_freq}
_meter_total_texts_cache = {}  # meter -> int
_text_genre_cache = None     # filename -> row dict from text_genres.csv
_meter_text_ids_cache = {}   # meter -> set of text_ids in the index
_text_pair_doc_freq_cache = {}  # (source_id, target_id) -> {lemma: doc_freq}
_meter_raw_df_cache = {}   # meter -> {lemma: raw doc_freq}
_text_pair_raw_df_cache = {}  # (language, source_id, target_id) -> {lemma: raw count}
_text_pair_total_tokens_cache = {}  # (source_id, target_id) -> int


def _load_text_genres():
    """Load data/text_genres.csv into a dict keyed by filename (cached)."""
    global _text_genre_cache
    if _text_genre_cache is not None:
        return _text_genre_cache
    import csv
    csv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                            'data', 'text_genres.csv')
    _text_genre_cache = {}
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                _text_genre_cache[row['filename']] = row
    except Exception as e:
        logger.warning(f"[METER IDF] Could not load text_genres.csv: {e}")
        _text_genre_cache = {}
    return _text_genre_cache


def _get_text_meter(filename):
    """Return the meter string for a text filename, or None if unknown."""
    genres = _load_text_genres()
    row = genres.get(filename)
    if row:
        meter = row.get('meter', '').strip().lower()
        if meter and meter not in ('unknown', 'mixed', ''):
            return meter
    return None


def _get_meter_text_ids(meter, language='la'):
    """Get set of text_ids from the inverted index that belong to a meter group.

    Joins text_genres.csv filenames against the index's texts table.
    Cached per (meter, language).
    """
    cache_key = (meter, language)
    if cache_key in _meter_text_ids_cache:
        return _meter_text_ids_cache[cache_key]

    genres = _load_text_genres()
    meter_filenames = {fn for fn, row in genres.items()
                       if row.get('meter', '').strip().lower() == meter}
    if not meter_filenames:
        _meter_text_ids_cache[cache_key] = set()
        return set()

    try:
        from backend.inverted_index import get_connection
        conn = get_connection(language)
        if not conn:
            _meter_text_ids_cache[cache_key] = set()
            return set()

        cursor = conn.cursor()
        # Fetch all text_id/filename pairs and filter in Python to avoid
        # huge IN clauses
        cursor.execute('SELECT text_id, filename FROM texts')
        text_ids = set()
        for text_id, filename in cursor.fetchall():
            if filename in meter_filenames:
                text_ids.add(text_id)

        _meter_text_ids_cache[cache_key] = text_ids
        logger.info(f"[METER IDF] Found {len(text_ids)} texts for meter "
                    f"'{meter}' (language={language})")
    except Exception as e:
        logger.error(f"[METER IDF] Failed to load text_ids for meter "
                     f"'{meter}': {e}")
        _meter_text_ids_cache[cache_key] = set()

    return _meter_text_ids_cache[cache_key]


# ---------------------------------------------------------------------------
# Document-frequency lookup that depends on the lemma alone
# ---------------------------------------------------------------------------
# A lemma's value must not depend on which other lemmas were looked up before
# it, in the same call or in an earlier one. Two layers, neither revised once
# written:
#   raw(lemma)   = the index's answer for the lemma. For Latin, the maximum
#                  over the lemma and its i/j partner form; each form is
#                  queried on its own, and get_document_frequencies_batch adds
#                  the u/v partner of the form it is given (it sums both).
#   final(lemma) = max(raw(lemma), raw(headword(lemma))) when a headword
#                  exists, else raw(lemma).
# get_document_frequencies_batch maps every u/v variant of a form back to the
# form, so two forms that are u/v partners in the SAME call overwrite each
# other. _doc_freq_rounds keeps such forms apart (separate calls), which also
# makes the value independent of the batch split.

def _latin_query_forms(lemma):
    """The forms whose counts are combined (max) into a Latin lemma's raw value."""
    return {lemma, lemma.replace('i', 'j'), lemma.replace('j', 'i')}


def _doc_freq_rounds(forms):
    """Split query forms into calls with no two u/v partners in the same call."""
    groups = {}
    for f in sorted(forms):
        groups.setdefault(f.replace('v', 'u'), []).append(f)
    n = max((len(g) for g in groups.values()), default=0)
    return [[g[i] for g in groups.values() if len(g) > i] for i in range(n)]


def _resolve_doc_freqs(lemmas, language, final_cache, raw_cache, fetch, key=lambda l: l):
    """Fill final_cache for lemmas; fetch(set_of_forms) -> {form: count}.

    final_cache and raw_cache map key(lemma) -> value.
    """
    headword_map = _get_headword_map(language)
    uncached = [l for l in lemmas if key(l) not in final_cache]
    if uncached:
        need = set(uncached)
        for l in uncached:
            hw = headword_map.get(l) if headword_map else None
            if hw and hw != l:
                need.add(hw)
        missing = [x for x in need if key(x) not in raw_cache]
        if missing:
            if language == 'la':
                forms_of = {x: _latin_query_forms(x) for x in missing}
                all_forms = set().union(*forms_of.values())
                counts = {}
                for rnd in _doc_freq_rounds(all_forms):
                    counts.update(fetch(set(rnd)))
                for x in missing:
                    raw_cache[key(x)] = max(counts.get(f, 0) for f in forms_of[x])
            else:
                counts = fetch(set(missing))
                for x in missing:
                    raw_cache[key(x)] = counts.get(x, 0)
        for l in uncached:
            hw = headword_map.get(l) if headword_map else None
            v = raw_cache[key(l)]
            if hw and hw != l:
                v = max(v, raw_cache[key(hw)])
            final_cache[key(l)] = v
    return {l: final_cache.get(key(l), 0) for l in lemmas}


def _get_meter_doc_freqs(lemmas, meter, language='la'):
    """Batch-fetch meter-specific document frequencies, with caching.

    Like _get_corpus_doc_freqs but restricted to texts of a given meter.
    Queries the inverted index postings table filtered by text_ids that
    belong to the meter group. The value of a lemma depends on the lemma
    alone (see _resolve_doc_freqs).

    Returns dict: lemma -> document count within the meter group.
    """
    cache_key = meter  # one flat cache per meter
    if cache_key not in _meter_doc_freq_cache:
        _meter_doc_freq_cache[cache_key] = {}
    meter_cache = _meter_doc_freq_cache[cache_key]
    raw_cache = _meter_raw_df_cache.setdefault(cache_key, {})

    uncached = [l for l in lemmas if l not in meter_cache]
    if not uncached:
        return {l: meter_cache.get(l, 0) for l in lemmas}

    text_ids = _get_meter_text_ids(meter, language)
    if not text_ids:
        # No texts for this meter: return zeros
        for l in uncached:
            meter_cache[l] = 0
        return {l: meter_cache.get(l, 0) for l in lemmas}

    try:
        from backend.inverted_index import get_connection
        conn = get_connection(language)
        if not conn:
            for l in uncached:
                meter_cache[l] = 0
            return {l: meter_cache.get(l, 0) for l in lemmas}

        cursor = conn.cursor()
        text_id_list = list(text_ids)

        def fetch(forms):
            # forms holds no two u/v partners, so the variant map is one-to-one
            expanded_map = {}  # expanded_form -> queried form
            for form in forms:
                variants = {form}
                if language == 'la':
                    variants.add(form.replace('u', 'v'))
                    variants.add(form.replace('v', 'u'))
                for v in variants:
                    expanded_map[v] = form
            all_variants = list(expanded_map.keys())
            batch_size = 500
            batch_result = {}
            for i in range(0, len(all_variants), batch_size):
                batch = all_variants[i:i + batch_size]
                lemma_ph = ','.join(['?' for _ in batch])
                tid_ph = ','.join(['?' for _ in text_id_list])
                sql = (f'SELECT lemma, COUNT(DISTINCT text_id) FROM postings '  # nosec B608
                       f'WHERE lemma IN ({lemma_ph}) AND text_id IN ({tid_ph}) '
                       f'GROUP BY lemma')
                cursor.execute(sql, batch + text_id_list)
                for row_lemma, count in cursor.fetchall():
                    original = expanded_map.get(row_lemma, row_lemma)
                    batch_result[original] = batch_result.get(original, 0) + count
            return batch_result

        _resolve_doc_freqs(uncached, language, meter_cache, raw_cache, fetch)

    except Exception as e:
        logger.error(f"[METER IDF] Batch query failed for meter '{meter}': {e}")
        for l in uncached:
            meter_cache[l] = meter_cache.get(l, 0)

    return {l: meter_cache.get(l, 0) for l in lemmas}


def _get_meter_total_texts(meter, language='la'):
    """Get total text count for a meter group (cached)."""
    cache_key = (meter, language)
    if cache_key not in _meter_total_texts_cache:
        text_ids = _get_meter_text_ids(meter, language)
        _meter_total_texts_cache[cache_key] = len(text_ids) if text_ids else 0
    return _meter_total_texts_cache[cache_key]


def _get_text_pair_doc_freqs(lemmas, source_id, target_id, language='la'):
    """Batch-fetch text-pair-specific token frequencies (term frequencies), with caching.

    Like _get_corpus_doc_freqs but restricted to the two compared texts.
    Queries the inverted index postings table filtered by text_ids that
    belong to the source and target texts. The value of a lemma depends on
    the lemma alone (see _resolve_doc_freqs).

    Returns dict: lemma -> total token count across the two texts (0 if not found).
    """
    cache_key = (language, source_id, target_id)
    if cache_key not in _text_pair_doc_freq_cache:
        if len(_text_pair_doc_freq_cache) >= 100:
            # Evict oldest entry (FIFO) to limit memory growth
            oldest_key = next(iter(_text_pair_doc_freq_cache))
            _text_pair_doc_freq_cache.pop(oldest_key, None)
            _text_pair_raw_df_cache.pop(oldest_key, None)
        _text_pair_doc_freq_cache[cache_key] = {}
    pair_cache = _text_pair_doc_freq_cache[cache_key]
    raw_cache = _text_pair_raw_df_cache.setdefault(cache_key, {})

    uncached = [l for l in lemmas if l not in pair_cache]
    if not uncached:
        return {l: pair_cache.get(l, 0) for l in lemmas}

    try:
        from backend.inverted_index import get_connection
        conn = get_connection(language)
        if not conn:
            for l in uncached:
                pair_cache[l] = 0
            return {l: pair_cache.get(l, 0) for l in lemmas}

        cursor = conn.cursor()

        # Resolve text_ids for source_id and target_id
        filenames = [source_id, target_id]
        if source_id.endswith('.tess'):
            filenames.append(source_id[:-5])
        else:
            filenames.append(source_id + '.tess')
        if target_id.endswith('.tess'):
            filenames.append(target_id[:-5])
        else:
            filenames.append(target_id + '.tess')

        ph = ','.join(['?' for _ in filenames])
        cursor.execute(f"SELECT text_id FROM texts WHERE filename IN ({ph})", filenames)  # nosec B608
        text_ids = [row[0] for row in cursor.fetchall()]

        if not text_ids:
            for l in uncached:
                pair_cache[l] = 0
            return {l: pair_cache.get(l, 0) for l in lemmas}

        def fetch(forms):
            # forms holds no two u/v partners, so the variant map is one-to-one
            expanded_map = {}  # expanded_form -> queried form
            for form in forms:
                variants = {form}
                if language == 'la':
                    variants.add(form.replace('u', 'v'))
                    variants.add(form.replace('v', 'u'))
                for v in variants:
                    expanded_map[v] = form
            all_variants = list(expanded_map.keys())
            batch_size = 500
            batch_result = {}
            for i in range(0, len(all_variants), batch_size):
                batch = all_variants[i:i + batch_size]
                lemma_ph = ','.join(['?' for _ in batch])
                tid_ph = ','.join(['?' for _ in text_ids])
                sql = (f'SELECT lemma, SUM(LENGTH(positions) - LENGTH(REPLACE(positions, ",", "")) + 1) FROM postings '  # nosec B608
                       f'WHERE lemma IN ({lemma_ph}) AND text_id IN ({tid_ph}) '
                       f'GROUP BY lemma')
                cursor.execute(sql, batch + text_ids)
                for row_lemma, count in cursor.fetchall():
                    original = expanded_map.get(row_lemma, row_lemma)
                    batch_result[original] = batch_result.get(original, 0) + count
            return batch_result

        _resolve_doc_freqs(uncached, language, pair_cache, raw_cache, fetch)

    except Exception as e:
        logger.error(f"[TEXT PAIR IDF] Batch query failed for {source_id}/{target_id}: {e}")
        for l in uncached:
            pair_cache[l] = pair_cache.get(l, 0)

    return {l: pair_cache.get(l, 0) for l in lemmas}


def _get_text_pair_total_tokens(source_id, target_id, language='la'):
    """Get the total number of tokens across both texts (cached)."""
    cache_key = (language, source_id, target_id)
    if cache_key in _text_pair_total_tokens_cache:
        return _text_pair_total_tokens_cache[cache_key]

    try:
        from backend.inverted_index import get_connection
        conn = get_connection(language)
        if not conn:
            return 2  # fallback

        cursor = conn.cursor()

        filenames = [source_id, target_id]
        if source_id.endswith('.tess'): filenames.append(source_id[:-5])
        else: filenames.append(source_id + '.tess')
        if target_id.endswith('.tess'): filenames.append(target_id[:-5])
        else: filenames.append(target_id + '.tess')

        ph = ','.join(['?' for _ in filenames])
        cursor.execute(f"SELECT text_id FROM texts WHERE filename IN ({ph})", filenames)  # nosec B608
        text_ids = [row[0] for row in cursor.fetchall()]

        if not text_ids:
            return 2

        tid_ph = ','.join(['?' for _ in text_ids])
        sql = f"SELECT SUM(LENGTH(positions) - LENGTH(REPLACE(positions, ',', '')) + 1) FROM postings WHERE text_id IN ({tid_ph}) AND lemma NOT LIKE '[%'"  # nosec B608
        cursor.execute(sql, text_ids)
        row = cursor.fetchone()
        total_tokens = row[0] if row and row[0] else 2

        if len(_text_pair_total_tokens_cache) >= 100:
            oldest_key = next(iter(_text_pair_total_tokens_cache))
            _text_pair_total_tokens_cache.pop(oldest_key, None)

        _text_pair_total_tokens_cache[cache_key] = total_tokens
        return total_tokens
    except Exception as e:
        logger.error(f"[TEXT PAIR TOTAL TOKENS] Query failed: {e}")
        return 2


def _get_headword_map(language='la'):
    """Load headword map from lemma table (cached at module level).

    Returns dict mapping inflected/variant forms to their dictionary
    headword. For Latin, uses data/lemma_tables/latin_lemmas.json (62K+
    entries). This is the same file TextProcessor already uses.

    Used by _get_corpus_doc_freqs() to normalize IDF lookups: "quem" →
    headword "qui" → use max(df("quem"), df("qui")) so that oblique
    forms of ultra-common words aren't treated as rare.
    """
    if language in _headword_map_cache:
        return _headword_map_cache[language]

    import json
    from pathlib import Path

    project_root = Path(__file__).resolve().parent.parent
    table_map = {
        'la': project_root / 'data' / 'lemma_tables' / 'latin_lemmas.json',
        'grc': project_root / 'data' / 'lemma_tables' / 'greek_lemmas.json',
    }
    path = table_map.get(language)
    if path and path.exists() and language == 'la':
        # Table plus the corrections file beside it (backend/lemma_tables.py).
        from backend.lemma_tables import load_latin_lemma_table
        _headword_map_cache[language] = load_latin_lemma_table(str(path))
    elif path and path.exists():
        with open(path, 'r', encoding='utf-8') as f:
            _headword_map_cache[language] = json.load(f)
    else:
        _headword_map_cache[language] = {}
    return _headword_map_cache[language]


def _get_corpus_doc_freqs(lemmas, language='la'):
    """Batch-fetch corpus-wide document frequencies, with caching.

    Reuses get_document_frequencies_batch() from hapax.py, which queries the
    inverted index. The value of a lemma depends on the lemma alone (see
    _resolve_doc_freqs): the order of the lemmas, the way they are split
    across calls and the searches made earlier do not change it.

    The headword rule: "quem" (df=164) with headword "qui" (df=1426) takes
    1426, so oblique forms of ultra-common words do not escape rarity
    penalties.

    Returns dict: lemma -> document count (0 if not found).
    """
    def fetch(forms):
        from backend.blueprints.hapax import get_document_frequencies_batch
        return get_document_frequencies_batch(forms, language)

    return _resolve_doc_freqs(lemmas, language, _corpus_doc_freq_cache,
                              _corpus_raw_df_cache, fetch,
                              key=lambda l: (language, l))


def _get_total_texts(language='la'):
    """Get total text count from inverted index (cached)."""
    if language not in _total_texts_cache:
        try:
            from backend.inverted_index import get_connection
            conn = get_connection(language)
            if conn:
                cursor = conn.cursor()
                cursor.execute('SELECT COUNT(*) FROM texts')
                _total_texts_cache[language] = cursor.fetchone()[0]
            else:
                # Fallback: known corpus sizes
                _total_texts_cache[language] = {'la': 1429, 'grc': 691}.get(
                    language, 1000)
        except Exception as e:
            logger.warning(f"Failed to query total texts for {language}, using fallback: {e}")
            _total_texts_cache[language] = {'la': 1429, 'grc': 691}.get(
                language, 1000)
    return _total_texts_cache[language]


def _recover_semantic_for_structural(line_channel_results, source_units,
                                     target_units, source_path, target_path,
                                     language='la'):
    """Recover semantic similarity for structural fingerprint pairs.

    The semantic channel's top_n cap (default 100 per source line) filters out
    many valid targets in dense similarity regions (e.g., plague narratives
    where hundreds of lines exceed the 0.5 threshold). Structural fingerprint
    pairs that have no shared lemmas may still have meaningful semantic
    similarity that was filtered by this cap.

    This function looks up the actual cosine similarity for each structural
    pair using precomputed embeddings and injects qualifying results into the
    semantic channel results, allowing fusion to naturally combine syntax +
    semantic evidence.
    """
    structural_results = line_channel_results.get("syntax_structural", [])
    if not structural_results:
        return

    # Build ref → unit-index mappings
    src_ref_to_idx = {}
    for i, u in enumerate(source_units):
        src_ref_to_idx[u.get("ref", "")] = i
    tgt_ref_to_idx = {}
    for i, u in enumerate(target_units):
        tgt_ref_to_idx[u.get("ref", "")] = i

    # Collect (source_idx, target_idx) pairs that need semantic lookup.
    # Skip pairs that already have semantic results (they passed the cap).
    existing_semantic = set()
    for r in line_channel_results.get("semantic", []):
        rs = r.get("source", {}).get("ref", "")
        rt = r.get("target", {}).get("ref", "")
        existing_semantic.add((rs, rt))

    pairs_to_check = []
    for r in structural_results:
        src_ref = r.get("source", {}).get("ref", "")
        tgt_ref = r.get("target", {}).get("ref", "")
        if (src_ref, tgt_ref) in existing_semantic:
            continue
        src_idx = src_ref_to_idx.get(src_ref)
        tgt_idx = tgt_ref_to_idx.get(tgt_ref)
        if src_idx is not None and tgt_idx is not None:
            pairs_to_check.append((src_ref, tgt_ref, src_idx, tgt_idx))

    if not pairs_to_check:
        return

    # Load precomputed embeddings
    try:
        from backend.embedding_storage import load_embeddings
        source_emb = load_embeddings(source_path, language)
        target_emb = load_embeddings(target_path, language)
        if source_emb is None or target_emb is None:
            return
    except Exception as e:
        logger.error(f"[SEMANTIC RECOVERY] Failed to load embeddings: {e}")
        return

    # Two-tier semantic threshold for structural pairs:
    #   - With dictionary confirmation (≥1 synonym pair): 0.575
    #   - Without dictionary confirmation: 0.70 (much stricter)
    # Thomas tricolon (Georg 3.481/DRN 6.1140) has cosine 0.5787 and
    # corrumpo↔vasto dictionary match, so it passes tier 1.
    MIN_SCORE_WITH_DICT = 0.575
    MIN_SCORE_NO_DICT = 0.70

    from backend.synonym_dict import find_synonym_pairs_in_passages

    recovered = []
    dict_confirmed = 0
    for src_ref, tgt_ref, src_idx, tgt_idx in pairs_to_check:
        if src_idx >= len(source_emb) or tgt_idx >= len(target_emb):
            continue
        s_vec = source_emb[src_idx]
        t_vec = target_emb[tgt_idx]
        s_norm = np.linalg.norm(s_vec)
        t_norm = np.linalg.norm(t_vec)
        if s_norm == 0 or t_norm == 0:
            continue
        sim = float(np.dot(s_vec, t_vec) / (s_norm * t_norm))

        # Check dictionary synonyms between the two lines
        src_unit = source_units[src_idx]
        tgt_unit = target_units[tgt_idx]
        src_lemmas = src_unit.get("lemmas", [])
        tgt_lemmas = tgt_unit.get("lemmas", [])
        syn_pairs = find_synonym_pairs_in_passages(
            src_lemmas, tgt_lemmas, language, include_lemma_matches=True
        ) if src_lemmas and tgt_lemmas else []

        has_dict = len(syn_pairs) > 0
        threshold = MIN_SCORE_WITH_DICT if has_dict else MIN_SCORE_NO_DICT

        if sim < threshold:
            continue

        if has_dict:
            dict_confirmed += 1

        # Build matched_words from dictionary pairs for display
        mw_list = []
        for sp in syn_pairs:
            mw_list.append({
                "lemma": sp["source_lemma"],
                "source_word": sp["source_lemma"],
                "target_word": sp["target_lemma"],
                "type": "dictionary" if sp["source_lemma"].lower() != sp["target_lemma"].lower() else "lemma",
                "similarity": 1.0,
            })

        recovered.append({
            "source": {
                "ref": src_ref,
                "text": src_unit.get("text", ""),
                "tokens": src_unit.get("tokens", []),
                "lemmas": src_lemmas,
                "highlight_indices": [],
            },
            "target": {
                "ref": tgt_ref,
                "text": tgt_unit.get("text", ""),
                "tokens": tgt_unit.get("tokens", []),
                "lemmas": tgt_lemmas,
                "highlight_indices": [],
            },
            "score": sim,
            "overall_score": sim,
            "matched_words": mw_list,
            "match_basis": "semantic",
        })

    if recovered:
        if "semantic" not in line_channel_results:
            line_channel_results["semantic"] = []
        line_channel_results["semantic"].extend(recovered)
        logger.info(f"[SEMANTIC RECOVERY] Recovered {len(recovered)} semantic scores "
                    f"for {len(pairs_to_check)} structural pairs "
                    f"({dict_confirmed} dictionary-confirmed, "
                    f"skipped {len(pairs_to_check) - len(recovered)} below threshold)")


def _cap_with_formula_filter(results, max_results, user_settings):
    """Apply the formula hide/show-only filter over the FULL result set, then
    cap to max_results.

    Filtering before the cap (rather than after) keeps a hidden or excluded
    row from eating a page slot it would otherwise occupy — the same reason
    other post-filters run before pagination. user_settings carries
    formula_max/formula_only the same way it already carries weights_profile
    and use_meter; a caller that sets neither gets today's behavior
    unchanged (no filtering, same total/cap as before this existed).

    Returns (capped_results, total_after_filter, hidden_count).
    """
    formula_max = (user_settings or {}).get('formula_max')
    formula_only = bool((user_settings or {}).get('formula_only', False))
    filtered, hidden = apply_formula_filter(results, formula_max, formula_only)
    capped = filtered[:max_results] if max_results > 0 else filtered
    return capped, len(filtered), hidden


@dataclass
class FusionConstants:
    """The weight profile and rarity constants one fuse_results call works with."""
    weights: dict
    convergence_bonus: float
    idf_floor: float
    idf_threshold: float
    conv_idf_power: float
    min_idf_threshold: float
    min_idf_penalty: float
    rarity_boost_weight: float
    rarity_boost_cap: float
    penalty_power: float
    stoplist: set


@dataclass
class LoopConstants:
    """The values computed once before the per-pair loop of _score_pairs."""
    log_total: float
    n_reference: int
    idf_scale: float
    cutoff: float
    ramp_start: float
    ramp_range: float
    thresh_range: float


def _fusion_constants(weights, convergence_bonus, idf_floor, idf_threshold,
                      convergence_idf_power, min_idf_threshold, min_idf_penalty, language):
    """Resolve the weight profile and the rarity constants from the arguments and the module defaults."""
    # Weight profile selection: explicit `weights` argument wins; otherwise
    # fall through to the language-default profile via get_weight_profile().
    # This is what firewalls the biblical-Coptic optimization (Phase 9 of the
    # 2026-05-15 Coptic project) from Latin/Greek defaults — Coptic searches
    # pick up the biblical-Coptic profile automatically, and other languages
    # keep the historical latin_epic profile unchanged.
    _weights = weights if weights is not None else get_weight_profile(language=language)
    _convergence_bonus = convergence_bonus if convergence_bonus is not None else CONVERGENCE_BONUS
    _idf_floor = idf_floor if idf_floor is not None else RARITY_IDF_FLOOR
    _idf_threshold = idf_threshold if idf_threshold is not None else RARITY_IDF_THRESHOLD
    _conv_idf_power = convergence_idf_power if convergence_idf_power is not None else CONVERGENCE_IDF_POWER
    _min_idf_threshold = min_idf_threshold if min_idf_threshold is not None else RARITY_MIN_IDF_THRESHOLD
    _min_idf_penalty = min_idf_penalty if min_idf_penalty is not None else RARITY_MIN_IDF_PENALTY
    _rarity_boost_weight = RARITY_BOOST_WEIGHT
    _rarity_boost_cap = RARITY_BOOST_CAP
    _penalty_power = RARITY_PENALTY_POWER
    _stoplist = _STOPLISTS.get(language, set())
    return FusionConstants(_weights, _convergence_bonus, _idf_floor, _idf_threshold,
                           _conv_idf_power, _min_idf_threshold, _min_idf_penalty,
                           _rarity_boost_weight, _rarity_boost_cap, _penalty_power, _stoplist)


def _pair_table(channel_results, consts):
    """Build the (source_ref, target_ref) table of summed channel scores, highlights and matched words."""
    _weights = consts.weights

    pair_scores = defaultdict(lambda: {
        "score": 0.0,
        "quotation_score_contrib": 0.0,  # quotation channel's weighted contribution,
                                         # accumulated separately so it bypasses
                                         # the rarity multiplier at score-assembly time.
        "channels": [],
        "n_scoring_channels": 0,  # channels with raw_score > 0
        "best_result": None,
        "best_score": 0.0,
        "all_source_highlights": set(),
        "all_target_highlights": set(),
        "all_matched_words": {},
        # Per-channel token positions: {ch_name: {"source": set, "target": set}}.
        # Kept alongside the merged highlight sets so consumers can apply distinct
        # rendering (e.g. bold for lemma, italic for sound) without re-running the search.
        "channel_token_attrs": {},
    })

    import time as _time
    _t0 = _time.time()

    for ch_name, results in channel_results.items():
        weight = _weights.get(ch_name, 1.0)
        bypass_rarity = ch_name in _RARITY_BYPASS_CHANNELS
        for r in results:
            src = r.get("source", {})
            tgt = r.get("target", {})
            key = (src.get("ref", ""), tgt.get("ref", ""))
            raw_score = r.get("overall_score") or r.get("score") or 0
            contribution = raw_score * weight
            entry = pair_scores[key]
            entry["score"] += contribution
            # The quotation channel's contribution is also stashed separately
            # so it can be re-added unscaled by the rarity multiplier at score
            # assembly. A long verbatim run is intrinsically distinctive even
            # when its individual tokens are common; bypassing the rarity
            # penalty for that contribution prevents common-vocabulary verbatim
            # quotations from being suppressed.
            if bypass_rarity:
                entry["quotation_score_contrib"] += contribution
            entry["channels"].append(ch_name)
            if raw_score > 0:
                entry["n_scoring_channels"] += 1

            # Accumulate highlight indices from all channels
            src_indices = src.get("highlight_indices", [])
            tgt_indices = tgt.get("highlight_indices", [])
            entry["all_source_highlights"].update(src_indices)
            entry["all_target_highlights"].update(tgt_indices)
            # Also track the same indices per channel so the payload carries
            # per-channel token attribution (which words each channel matched).
            ch_attrs = entry["channel_token_attrs"]
            if ch_name not in ch_attrs:
                ch_attrs[ch_name] = {"source": set(), "target": set()}
            ch_attrs[ch_name]["source"].update(src_indices)
            ch_attrs[ch_name]["target"].update(tgt_indices)

            # Accumulate matched words (dedup by lemma, prefer entries with source_word)
            all_words = entry["all_matched_words"]
            for mw in r.get("matched_words", []):
                lemma = mw.get("lemma", "")
                if not lemma:
                    continue
                existing = all_words.get(lemma)
                if existing is None or (not existing.get("source_word") and mw.get("source_word")):
                    all_words[lemma] = mw

            # Keep the result with the highest individual score for display
            if raw_score > entry["best_score"]:
                entry["best_result"] = r
                entry["best_score"] = raw_score
            # The form channel's refrain/rhyme/meter record survives even when
            # another channel supplies the displayed result.
            if r.get("poetics"):
                entry["poetics"] = r["poetics"]

    _t1 = _time.time()
    logger.info(f"[FUSION] Accumulated {len(pair_scores):,} unique pairs from "
                f"{sum(len(r) for r in channel_results.values()):,} channel results in {_t1-_t0:.1f}s")
    return pair_scores


def _pre_fusion_cap(pair_scores):
    """Keep only the 500,000 highest raw-scoring pairs when the table is larger."""
    # --- Pre-fusion cap: limit pairs entering rarity scoring ---
    # Rarity scoring is O(n) with expensive per-pair IDF lookups. For
    # large Greek text pairs, pair_scores can exceed 500K entries. Since
    # rarity scoring can only reduce scores (mult <= 1 for common words)
    # or boost already-high multi-channel pairs, the final top results
    # are almost always within the top 200K by raw weighted score. Cap
    # here to keep fusion tractable.
    PRE_FUSION_CAP = 500000
    total_pairs = len(pair_scores)
    if total_pairs > PRE_FUSION_CAP:
        # Keep pairs with highest raw weighted score (before rarity adjustment).
        # Rarity Layer 3 can boost rare-word pairs, so we use a generous cap
        # (500K) to avoid dropping gold pairs with low raw scores but rare vocab.
        top_keys = sorted(pair_scores.keys(),
                          key=lambda k: pair_scores[k]["score"],
                          reverse=True)[:PRE_FUSION_CAP]
        pair_scores = {k: pair_scores[k] for k in top_keys}
        logger.info(f"[FUSION] Pre-fusion cap: kept top {PRE_FUSION_CAP:,} of {total_pairs:,} pairs by raw score")
    return pair_scores


def _document_frequencies(pair_scores, freq_basis, source_id, target_id, language):
    """Fetch the document frequencies of every matched lemma in one batch, on the chosen freq_basis."""
    # --- Pre-fetch corpus document frequencies in one batch ---
    # Collect every unique lemma across all pairs (excluding sub-lexical
    # fragments like [que], [nti] from sound/edit_distance channels),
    # then query the inverted index once. This avoids per-pair DB queries
    # (which would mean ~100K separate queries for large text pairs).
    # NOTE: We include entries with idf=0 (from rare_word, semantic, etc.)
    # because they still have valid lemmas whose corpus df is needed for
    # rarity scoring. Only sub-lexical fragments (keys starting with '[')
    # are excluded.
    all_lexical_lemmas = set()
    for key, info in pair_scores.items():
        for lemma, mw in info["all_matched_words"].items():
            if lemma and not lemma.startswith('['):
                all_lexical_lemmas.add(lemma)
    # Select document-frequency baseline based on freq_basis parameter.
    # "corpus" (default): full inverted index.
    # "meter": restricted to texts sharing the same meter as source/target.
    # "text_pair": restricted to the source and target texts.
    _effective_freq_basis = 'corpus'  # fallback
    _shared_meter = None
    if freq_basis == 'meter' and source_id and target_id and language == 'la':
        src_meter = _get_text_meter(source_id)
        tgt_meter = _get_text_meter(target_id)
        if src_meter and tgt_meter and src_meter == tgt_meter:
            meter_n = _get_meter_total_texts(src_meter, language)
            if meter_n >= 5:  # need enough texts for meaningful IDF
                _shared_meter = src_meter
                _effective_freq_basis = 'meter'
                logger.info(f"[FREQ BASIS] Using meter-specific IDF: "
                            f"'{src_meter}' ({meter_n} texts)")
            else:
                logger.info(f"[FREQ BASIS] Meter '{src_meter}' has only "
                            f"{meter_n} texts, falling back to corpus")
        else:
            logger.info(f"[FREQ BASIS] Texts don't share a meter "
                        f"(source={src_meter}, target={tgt_meter}), "
                        f"falling back to corpus")
    elif freq_basis == 'text_pair' and source_id and target_id:
        _effective_freq_basis = 'text_pair'
        logger.info(f"[FREQ BASIS] Using text-pair-specific IDF: "
                    f"source={source_id}, target={target_id}")

    if all_lexical_lemmas:
        if _effective_freq_basis == 'meter' and _shared_meter:
            total_texts = _get_meter_total_texts(_shared_meter, language)
            doc_freq_map = _get_meter_doc_freqs(
                list(all_lexical_lemmas), _shared_meter, language)
        elif _effective_freq_basis == 'text_pair':
            doc_freq_map = _get_text_pair_doc_freqs(
                list(all_lexical_lemmas), source_id, target_id, language)
            # total_texts is the total number of tokens in the pair of texts.
            total_texts = _get_text_pair_total_tokens(source_id, target_id, language)
        else:
            total_texts = _get_total_texts(language)
            doc_freq_map = _get_corpus_doc_freqs(
                list(all_lexical_lemmas), language)
    else:
        if _effective_freq_basis == 'text_pair':
            total_texts = _get_text_pair_total_tokens(source_id, target_id, language)
        else:
            total_texts = 1429
        doc_freq_map = {}
    return doc_freq_map, total_texts, _effective_freq_basis


def _loop_constants(consts, total_texts, _effective_freq_basis, language):
    """Compute the IDF scale and ramp values the per-pair loop reads."""
    _idf_floor = consts.idf_floor
    _idf_threshold = consts.idf_threshold
    # Pre-compute constants used in the inner loop to avoid repeated
    # arithmetic on every iteration.
    _log_total = math.log(total_texts)        # log(N) for IDF = log(N) - log(df)
    # IDF rescaling factor: normalizes the dynamic range so that the rarity
    # curve (calibrated for corpus-sized N) produces consistent multipliers
    # regardless of baseline size.  When freq_basis='corpus', scale=1.0
    # (identity). When hexameter (N=218), scale≈1.35, stretching meter IDF
    # values back into the range the piecewise curve was tuned for.
    _N_reference = _get_total_texts(language)  # full corpus N (the calibration target)
    _idf_scale = math.log(_N_reference) / _log_total if _log_total > 0 else 1.0
    if _effective_freq_basis != 'text_pair':
        _idf_scale = min(_idf_scale, 2.0)  # cap to prevent over-inflation for tiny baselines
    _cutoff = RARITY_NEAR_STOPWORD_CUTOFF     # geom_idf below this → flat at floor
    _ramp_offset = RARITY_RAMP_OFFSET         # offset above floor at ramp start
    _ramp_start = _idf_floor + _ramp_offset   # multiplier at geom_idf = cutoff
    _ramp_range = 1.0 - _ramp_start           # span of the linear ramp
    _thresh_range = _idf_threshold - _cutoff   # IDF span of the linear ramp
    return LoopConstants(_log_total, _N_reference, _idf_scale, _cutoff,
                         _ramp_start, _ramp_range, _thresh_range)


def _score_pairs(pair_scores, consts, loop_consts, doc_freq_map, _t1):
    """Apply the three rarity layers to every pair in one loop, replacing each pair's score in place."""
    import time as _time
    _stoplist = consts.stoplist
    _idf_floor = consts.idf_floor
    _idf_threshold = consts.idf_threshold
    _convergence_bonus = consts.convergence_bonus
    _conv_idf_power = consts.conv_idf_power
    _rarity_boost_weight = consts.rarity_boost_weight
    _rarity_boost_cap = consts.rarity_boost_cap
    _penalty_power = consts.penalty_power
    _log_total = loop_consts.log_total
    _N_reference = loop_consts.n_reference
    _idf_scale = loop_consts.idf_scale
    _cutoff = loop_consts.cutoff
    _ramp_start = loop_consts.ramp_start
    _ramp_range = loop_consts.ramp_range
    _thresh_range = loop_consts.thresh_range

    # ===================================================================
    # RARITY SCORING: Three-layer system applied to every fused pair
    # ===================================================================
    #
    # This section implements all three layers of rarity scoring in a
    # single pass over all pairs, optimized to avoid per-pair function
    # call overhead (~100K pairs typical; inlining reduced runtime from
    # ~400s to ~58s for Aeneid x Met).
    #
    # Final formula for each pair:
    #   fused_score = base_score * mult^2 + conv_score * mult^power
    # where:
    #   base_score  = sum of (channel_score * channel_weight) across channels
    #   mult        = rarity multiplier from Layer 1 (piecewise linear on geom_idf)
    #                 OR rarity boost from Layer 3 (log curve, for rare words)
    #   conv_score  = convergence_bonus * (weighted_n - 1.0)   [Layer 2]
    #   weighted_n  = n_scoring_channels * min(1.0, geom_idf)^2  [Layer 2]
    #   power       = CONVERGENCE_IDF_POWER (currently 1.0)
    #
    # ===================================================================

    for key, info in pair_scores.items():
        # ---------------------------------------------------------------
        # LAYER 1: Compute geometric mean IDF and piecewise multiplier
        # ---------------------------------------------------------------
        # For each matched lemma with nonzero IDF, compute corpus IDF =
        # log(N/df), then take the geometric mean. Map to a multiplier
        # via the same piecewise linear curve defined in the constants.
        mw_dict = info["all_matched_words"]
        # Collect corpus IDFs for all lexical entries (not sub-lexical
        # fragments). Deduplicate by (source_word, target_word) to avoid
        # counting both inflected surface forms (e.g., "pugnas" df=1) and
        # canonical lemmas (e.g., "pugna" df=596) for the same word —
        # keep the canonical form (highest df) for accurate rarity scoring.
        word_pair_best = {}  # (src_word, tgt_word) -> (corpus_idf, df)
        unique_src_words = set()  # distinct source words
        unique_tgt_words = set()  # distinct target words
        for lemma, mw in mw_dict.items():
            if lemma.startswith('['):
                continue  # sub-lexical fragment
            df = doc_freq_map.get(lemma, 0)
            if df <= 0:
                continue  # not in inverted index
            cidf = (_log_total - math.log(df)) * _idf_scale
            sw = mw.get('source_word', '')
            tw = mw.get('target_word', '')
            word_key = (sw, tw) if (sw or tw) else (lemma,)
            existing = word_pair_best.get(word_key)
            if existing is None or df > existing[1]:
                word_pair_best[word_key] = (cidf, df)
            # Track unique words on each side (using lemma as fallback)
            unique_src_words.add(sw.lower() if sw else lemma)
            unique_tgt_words.add(tw.lower() if tw else lemma)
        corpus_idfs = [cidf for cidf, _ in word_pair_best.values()]
        # True unique word count = min of source-side and target-side
        # distinct words. Prevents two source words mapping to one target
        # word (e.g., "agger"+"tumulus" → "tumulus") from counting as 2.
        n_unique_words = min(len(unique_src_words), len(unique_tgt_words)) if corpus_idfs else 0
        # Count "content" words — unique surface words NOT on the curated
        # function-word stoplist.  Must use the same unique word sets as
        # n_unique_words (not the raw lemma dict, which can have duplicate
        # entries like "fata" + "fatum" for the same surface word).
        # IDF can't distinguish "tum" (function word) from "pectore"
        # (content word, also common).  The curated stoplist can.
        n_content_src = sum(1 for w in unique_src_words
                           if w.replace('v', 'u') not in _stoplist)
        n_content_tgt = sum(1 for w in unique_tgt_words
                           if w.replace('v', 'u') not in _stoplist)
        n_content_words = min(n_content_src, n_content_tgt)
        has_structural = "syntax_structural" in info["channels"]

        if corpus_idfs:
            # Geometric mean via exp(mean(log(x))), with floor of 0.001
            # to avoid log(0) for words with corpus IDF very near zero
            log_sum = 0.0
            for cidf in corpus_idfs:
                log_sum += math.log(cidf) if cidf > 0.001 else math.log(0.001)
            geom_mean_idf = math.exp(log_sum / len(corpus_idfs))

            # Piecewise multiplier: maps geom_mean_idf to [idf_floor, 1.0]
            # for common words, or > 1.0 for rare multi-channel matches
            if geom_mean_idf < _cutoff:
                # Zone 1: Near-stopwords. Flat at idf_floor (0.2).
                # Examples: "est" (idf≈0.01), "et" (idf≈0.03)
                multiplier = _idf_floor
            elif geom_mean_idf < _idf_threshold:
                # Zone 2: Graduated penalty. Linear ramp from 0.3 to 1.0.
                # Example: "tum vero" with geom_idf=0.36 → t=0.19 → mult=0.33
                t = (geom_mean_idf - _cutoff) / _thresh_range
                multiplier = _ramp_start + t * _ramp_range
            else:
                # -------------------------------------------------------
                # LAYER 3: Rarity BOOST for rare multi-channel matches
                # -------------------------------------------------------
                # When geom_idf exceeds the threshold, the vocabulary is
                # rare enough to deserve promotion rather than penalty.
                # The boost is a log curve (diminishing returns for
                # extremely rare words) scaled by TWO convergence factors:
                #
                # 1. channel_factor = min(1.0, (n_channels - 1) / 5)
                #    Requires multiple channels to confirm the match.
                # 2. word_factor = min(1.0, (n_unique_words - 1) / 3)
                #    Requires multiple distinct words to be shared.
                #
                # The MINIMUM of these two factors is used, so both
                # conditions must be met for a large boost:
                #   - 1 word on 5 channels → min(0.8, 0) = 0 → no boost
                #   - 2 words on 3 channels → min(0.4, 0.33) = 0.33
                #   - 3 words on 6 channels → min(1.0, 0.67) = 0.67
                # This prevents single rare words (even genuinely rare
                # ones like "Erinys") from outranking multi-word allusions.
                n_for_boost = info["n_scoring_channels"]
                channel_factor = min(1.0, (n_for_boost - 1) / 5.0)
                word_factor = min(1.0, (n_unique_words - 1) / 3.0)
                boost_factor = min(channel_factor, word_factor)
                multiplier = min(_rarity_boost_cap,
                                 1.0 + _rarity_boost_weight * boost_factor * math.log(geom_mean_idf / _idf_threshold))

            # Single-word penalty: demote matches sharing only one
            # distinct word.  Applied before Layer 1 squaring, so
            # effective penalty is SINGLE_WORD_PENALTY^2.
            # Exception: structural fingerprint pairs — the syntactic
            # pattern match counts as additional evidence beyond lexical,
            # so even 1 dictionary synonym is meaningful confirmation.
            min_idf_gate_fired = False
            if n_unique_words <= 1 and not has_structural:
                # Scaled by how rare that one word is, rather than flat.
                # See SINGLE_WORD_RARE_RELIEF for why and for the measurement.
                multiplier *= _single_word_penalty(geom_mean_idf, math.log(_N_reference))
            elif n_content_words == 0:
                # All-function-words penalty: every matched lemma is on the
                # curated stoplist (e.g., "tum + inde", "nec + sic", "ubi").
                # These matches arise from grammatical co-occurrence, not
                # allusion.  Penalized more aggressively than content-word
                # matches since the stoplist gives us certainty that no
                # content word is present.
                multiplier *= NO_SIGNIFICANT_WORDS_PENALTY
                min_idf_gate_fired = True
            elif n_content_words < n_unique_words:
                # Mixed penalty: some words are content, some are function
                # words (e.g., "tum + vires", "nec + priorem", "ubi + fata").
                # The function words add zero allusion signal — "tum" appears
                # in 70%+ of Latin texts.  Treat as effectively a
                # single-content-word match: apply the single-word penalty
                # and zero convergence.  A match on "tum + vires" should
                # rank like a match on just "vires", not like a genuine
                # 2-content-word allusion.
                multiplier *= SINGLE_WORD_PENALTY
                min_idf_gate_fired = True
        else:
            # No corpus IDF data: either all matched words are sub-lexical
            # fragments (sound/edit_distance) or had df=0.
            if "syntax_structural" in info["channels"]:
                # Structural fingerprint match: identical dependency head
                # pattern with no shared lemmas. This is genuine structural
                # evidence, not absence of evidence. Use neutral multiplier.
                multiplier = 1.0
                geom_mean_idf = _idf_threshold
            else:
                # Other channels: treat as common-word match — absence of
                # lexical evidence should not be rewarded.
                multiplier = _idf_floor
                geom_mean_idf = _idf_floor
            min_idf_gate_fired = False

        # ---------------------------------------------------------------
        # LAYER 2: IDF-weighted convergence bonus
        # ---------------------------------------------------------------
        # Convergence IDF weight uses the MINIMUM word IDF (not geometric
        # mean).  This provides continuous Zipf-like scaling: pairs with
        # a very common word (IDF ~0.3) get weight ~0.09, pairs with a
        # moderately common word (IDF ~0.7) get weight ~0.49, and pairs
        # where all words have IDF > 1.0 get full weight (1.0).  Using
        # min instead of geometric mean prevents a rare partner from
        # masking a function word — "nec absistit" is gated by nec's
        # low IDF, not rescued by absisto's high IDF.
        min_word_idf = min(corpus_idfs) if corpus_idfs else 0
        idf_weight = min(1.0, min_word_idf) ** 2
        base_score = info["score"]
        n = info["n_scoring_channels"]
        weighted_n = n * idf_weight
        # Hard zeroing for single-word matches and min-IDF gate hits.
        # Single-word: convergence from one shared word is noise.
        # Gate-fired: a ubiquitous function word (per, cum, qui)
        # drives multi-channel detection but carries no signal.
        # Common content-word pairs (pectus+cura, arma+genus) do NOT
        # get zeroed — their convergence is naturally suppressed by
        # the min-word-IDF^2 weighting in idf_weight above.
        if (n_unique_words <= 1 and not has_structural) or min_idf_gate_fired:
            weighted_n = 0.0
        conv_score = _convergence_bonus * (weighted_n - 1.0) if weighted_n > 1.0 else 0.0

        # Step bonus for high channel convergence (6+ channels)
        if n >= HIGH_CONVERGENCE_THRESHOLD and weighted_n > 1.0:
            conv_score += HIGH_CONVERGENCE_BONUS * idf_weight

        # Interaction bonus: rare_word + sound synergy
        ch_set = set(info["channels"])
        if "rare_word" in ch_set and "sound" in ch_set and weighted_n > 1.0:
            conv_score += RARE_SOUND_INTERACTION_BONUS * idf_weight

        # ---------------------------------------------------------------
        # Final score assembly
        # ---------------------------------------------------------------
        # Layer 1 (penalty): base_score * mult^2
        #   The squaring makes the penalty much steeper: mult=0.5 → 0.25,
        #   mult=0.2 → 0.04. Rare words (mult=1.0) are unaffected.
        # Layer 2 (convergence): conv_score * mult^power
        #   The convergence bonus is also scaled by the rarity multiplier,
        #   but only to the first power (not squared), since the IDF
        #   weighting in weighted_n already provides steep suppression.
        # Quotation bypass: the quotation channel's contribution is removed
        #   from base_score before the rarity penalty and added back after,
        #   so that a long verbatim run made of common biblical vocabulary
        #   isn't suppressed by the same rarity multiplier that suppresses
        #   bag-of-common-words matches. A 9-token verbatim run is
        #   intrinsically distinctive even when each individual token is a
        #   common function word.
        quot_contrib = info.get("quotation_score_contrib", 0.0)
        # quot_contrib is a component of base_score, so this is normally >= 0;
        # clamp defensively so a rounding edge cannot invert the rarity penalty.
        non_quotation_base = max(0.0, base_score - quot_contrib)
        conv_mult = multiplier ** _conv_idf_power
        info["score"] = (
            non_quotation_base * (multiplier ** _penalty_power)
            + quot_contrib
            + conv_score * conv_mult
        )

    _t2 = _time.time()
    logger.info(f"[FUSION] Rarity scoring complete for {len(pair_scores):,} pairs in {_t2-_t1:.1f}s")


def _output_rows(pair_scores, language):
    """Sort the pairs by fused score and build the output rows."""
    # Sort by fused score and build output
    sorted_pairs = sorted(pair_scores.items(), key=lambda x: x[1]["score"], reverse=True)
    merged = []
    for (rs, rt), info in sorted_pairs:
        result = dict(info["best_result"]) if info["best_result"] else {}
        if info.get("poetics"):
            result["poetics"] = info["poetics"]
        # Merge highlights from all channels into the result
        if "source" in result:
            result["source"] = dict(result["source"])
            result["source"]["highlight_indices"] = sorted(
                info["all_source_highlights"]
            )
        if "target" in result:
            result["target"] = dict(result["target"])
            result["target"]["highlight_indices"] = sorted(
                info["all_target_highlights"]
            )
        result["matched_words"] = _display_matched_words(
            info["all_matched_words"], language)
        result["matched_lemmas"] = _clean_matched_lemmas(
            info["all_matched_words"], _STOPLISTS.get(language, set()))
        result["fused_score"] = round(info["score"], 4)
        result["channels"] = info["channels"]
        result["channel_count"] = len(info["channels"])
        result["channel_token_attrs"] = {
            ch: {"source": sorted(v["source"]), "target": sorted(v["target"])}
            for ch, v in info.get("channel_token_attrs", {}).items()
        }
        merged.append(result)
    return merged


def _passage_context(merged, confirm_context, language, source_id, target_id):
    """Re-rank the top pairs by whether their surrounding passages agree (final fusion only)."""
    # The passage-context pass (3,000 candidate pairs looked up in the
    # passage index) costs about a minute; the progressive intermediate
    # fusions skip it and only the final fusion pays it (2026-09-06: a
    # diwan-against-diwan search was paying it after every channel).
    if confirm_context:
        merged = apply_context_confirmation(merged, language=language,
                                            source_id=source_id, target_id=target_id)
    return merged


def _formula_counts(merged, language):
    """Annotate each row with the number of works that share its wording."""
    # formula_count: how many works share this result's shared wording (the
    # two rarest shared lemmas as a bigram, or the one lemma's own work count
    # with a single shared lemma). One table lookup per row against a table
    # loaded once per language; see backend/formula_filter.py. Every fusion
    # consumer (the streaming endpoint, the poll endpoint, the LXX pivot)
    # bottoms out in this function, so annotating here covers all of them.
    annotate_formula_counts(merged, language)


def fuse_results(channel_results, weights=None, convergence_bonus=None,
                  idf_floor=None, idf_threshold=None,
                  convergence_idf_power=None, min_idf_threshold=None,
                  min_idf_penalty=None, language='la',
                  freq_basis='corpus', source_id=None, target_id=None,
                  confirm_context=True):
    """Combine results from multiple channels using weighted score fusion.

    Three-layer rarity scoring for each (source_ref, target_ref) pair:

      base = sum(channel_score * channel_weight)
      mult = piecewise_linear(geom_mean_idf, idf_floor, threshold)
      idf_weight = min(1.0, min_word_idf)^2                     [Layer 2]
      weighted_n = n_scoring_channels * idf_weight              [Layer 2]
      conv = convergence_bonus * max(0, weighted_n - 1)         [Layer 2]
      fused = base * mult^penalty_power + conv * mult^conv_power

    Layer 3 boost: when geom_idf >= threshold, mult rises above 1.0 via
    log curve scaled by min(channel_factor, word_factor), requiring both
    multiple channels and multiple distinct words.

    Optional overrides allow testing different parameter configurations
    without modifying module globals (used by weight optimization).

    freq_basis controls which document-frequency baseline is used for IDF:
      "corpus" (default) — full corpus (all texts in the inverted index)
      "meter" — only texts sharing the same meter as source/target
                (falls back to corpus if texts don't share a meter,
                or if text_genres.csv lacks meter info)
      "text_pair" — token-frequency baseline over the source and target texts
                    (N = total tokens across the pair). Bypasses IDF scaling cap
                    so rare local terms can reach corpus-calibrated IDF values.
    source_id/target_id: filenames needed for meter and text_pair lookup.
    """
    consts = _fusion_constants(weights, convergence_bonus, idf_floor, idf_threshold,
                              convergence_idf_power, min_idf_threshold, min_idf_penalty,
                              language)
    pair_scores = _pair_table(channel_results, consts)
    _t1 = time.time()
    pair_scores = _pre_fusion_cap(pair_scores)
    doc_freq_map, total_texts, _effective_freq_basis = _document_frequencies(
        pair_scores, freq_basis, source_id, target_id, language)
    loop_consts = _loop_constants(consts, total_texts, _effective_freq_basis, language)
    _score_pairs(pair_scores, consts, loop_consts, doc_freq_map, _t1)
    merged = _output_rows(pair_scores, language)
    merged = _passage_context(merged, confirm_context, language, source_id, target_id)
    _formula_counts(merged, language)
    return merged


# ---------------------------------------------------------------------------
# Context channel: passage agreement as a confirmation signal
# ---------------------------------------------------------------------------
# Weight of the confirmation boost, as a fraction of a pair's own fused score.
# Deliberately small: this channel corrects the ORDER of pairs the lexical
# channels already found, and must never promote a pair on thematic agreement
# alone (the 2026-08 evaluation showed passage similarity is a strong recall
# signal and a weak precision one, so it confirms rather than proposes).
CONTEXT_CONFIRMATION_WEIGHT = 0.15
# Confirming every pair of a large comparison costs more than it returns, and
# the ordering that matters to a reader is at the top.
CONTEXT_CONFIRM_TOP_N = 3000


def apply_context_confirmation(merged, language='la', source_id=None, target_id=None):
    """Re-rank fused results by whether their surrounding passages agree in content.

    A pair whose two lines sit in passages about the same kind of thing is
    better evidence than one whose lines share words across unrelated contexts.
    The boost is bounded and additive, so a confirmed pair rises among its
    neighbours while an unconfirmed one keeps the score it earned lexically.
    """
    if not merged or not source_id or not target_id:
        return merged
    try:
        from backend import context_channel
        if not context_channel.context_available():
            return merged
        # The web workers load the passage index at start, so this is a no-op
        # on the live site. A direct run (an evaluation script, a check in the
        # development checkout) reaches here with the index files present but
        # not loaded, and until 2026-12-15 then confirmed nothing, so its
        # lists differed from the live site's by this step.
        context_channel.ensure_loaded()
    except Exception:
        return merged

    head = merged[:CONTEXT_CONFIRM_TOP_N]
    pairs = []
    for r in head:
        srf = (r.get('source') or {}).get('ref')
        trf = (r.get('target') or {}).get('ref')
        if srf and trf:
            pairs.append((srf, trf))
    if not pairs:
        return merged
    try:
        confirmations = context_channel.find_context_confirmations(
            pairs, source_id, target_id)
    except Exception as e:
        logger.error('[CONTEXT] confirmation pass failed: %s', e)
        return merged
    if not confirmations:
        return merged

    for r in head:
        srf = (r.get('source') or {}).get('ref')
        trf = (r.get('target') or {}).get('ref')
        score = confirmations.get((srf, trf))
        if not score:
            continue
        base = r.get('fused_score') or 0.0
        r['fused_score'] = round(base * (1.0 + CONTEXT_CONFIRMATION_WEIGHT * score), 4)
        r['context_agreement'] = score
        chans = list(r.get('channels') or [])
        if 'context' not in chans:
            chans.append('context')
            r['channels'] = chans
            r['channel_count'] = len(chans)
    head.sort(key=lambda x: x.get('fused_score', 0.0), reverse=True)
    logger.info('[CONTEXT] confirmed %d of the top %d fused pairs',
                len(confirmations), len(head))
    return head + merged[CONTEXT_CONFIRM_TOP_N:]


# Exponential distance decay for window results based on cross-break gap:
# the number of tokens between the last matched word on line 1 and the
# first matched word on line 2.  Tight enjambments (gap 0–1) get no/minimal
# penalty; wide gaps (8+) are heavily penalized.
WINDOW_DISTANCE_ALPHA = 0.25


def _matched_word_indices(tokens, word):
    """Find indices of a matched word in a token array (case-insensitive)."""
    if not word or not tokens:
        return []
    w = word.lower()
    return [i for i, t in enumerate(tokens) if t.lower() == w]


def _lowered_word_indices(lowered_tokens, word):
    """_matched_word_indices over tokens already lowercased."""
    if not word or not lowered_tokens:
        return []
    w = word.lower()
    return [i for i, t in enumerate(lowered_tokens) if t == w]


def _check_line_span(positions, boundary):
    """Check if any positions fall on both sides of a line boundary."""
    if not positions:
        return False
    return any(i < boundary for i in positions) and any(i >= boundary for i in positions)


def _which_line_has_matches(positions, boundary):
    """Return which line (0 or 1) has the most matched-word positions.
    Falls back to line 0 on tie."""
    if not positions:
        return 0
    on_line0 = sum(1 for i in positions if i < boundary)
    on_line1 = sum(1 for i in positions if i >= boundary)
    return 1 if on_line1 > on_line0 else 0


def _trim_to_line(side, line_num):
    """Trim a window unit dict to show only one line of text.

    Keeps the original range ref for contextual display and for window-only
    matches. Trims text, tokens, and highlights to the relevant line. Removes
    line_token_counts so frontend renders as single line.
    """
    counts = side.get('line_token_counts', [])
    if not counts or len(counts) < 2:
        return side
    boundary = counts[0]
    tokens = side.get('tokens', [])
    text_lines = side.get('text', '').split('\n')
    highlights = side.get('highlight_indices', [])

    if line_num == 0:
        new_tokens = tokens[:boundary]
        new_text = text_lines[0] if text_lines else ''
        new_highlights = [i for i in highlights if i < boundary]
    else:
        new_tokens = tokens[boundary:]
        new_text = text_lines[1] if len(text_lines) > 1 else ''
        new_highlights = [i - boundary for i in highlights if i >= boundary]

    side['tokens'] = new_tokens
    side['text'] = new_text
    side['highlight_indices'] = sorted(new_highlights)
    # Keep the original range ref for contextual display; merge uses a private
    # matched-line key when it needs exact single-line deduplication.
    # Remove window metadata so frontend renders this as a single line.
    side.pop('line_token_counts', None)
    side.pop('line_refs', None)
    return side


def _single_line_match_key(src, tgt, src_positions, tgt_positions,
                           src_boundary, tgt_boundary):
    """Return the actual line-pair for a non-enjambed window match.

    The display ref of a trimmed window remains its two-line range so that a
    window-only result retains its surrounding context.  This helper records
    the one source×target line pair on which its matched words actually fall,
    allowing the merge step to distinguish a duplicate line result from a
    genuinely novel window result.

    Return ``None`` when the positions or original per-line refs are not
    available.  In that case the merge keeps its existing conservative
    range-based behavior rather than risking a recall loss.
    """
    if not src_positions or not tgt_positions:
        return None

    src_refs = src.get('line_refs', [])
    tgt_refs = tgt.get('line_refs', [])
    if len(src_refs) < 2 or len(tgt_refs) < 2:
        return None

    src_line_ref = src_refs[_which_line_has_matches(src_positions, src_boundary)]
    tgt_line_ref = tgt_refs[_which_line_has_matches(tgt_positions, tgt_boundary)]
    src_book, src_line = parse_ref(src_line_ref)
    tgt_book, tgt_line = parse_ref(tgt_line_ref)
    if src_book is None or tgt_book is None:
        return None
    return src_book, src_line, tgt_book, tgt_line


def penalize_single_line_windows(window_results, annotate_for_merge=False):
    """Filter and penalize window results based on enjambment quality.

    Three outcomes per result:
    1. Matched words span lines → genuine enjambment.  Apply exponential
       distance decay; keep as 2-line display.
    2. Matched words all on one line → not a genuine enjambment.  Trim to
       show only the line with matched words (single-line display).
       Preserves recall without visual clutter.
    3. No positions determinable → fall back to highlight_indices for the
       span check (handles scorer fallback to lemma forms).

    When ``annotate_for_merge`` is true, non-enjambed windows with determinable
    matched-word positions receive a private line-pair key.  The merged-search
    path consumes that key before returning results; window-only mode leaves no
    internal metadata on its public results.
    """
    out = []
    for r in window_results:
        src = r.get('source', {})
        tgt = r.get('target', {})
        src_counts = src.get('line_token_counts')
        tgt_counts = tgt.get('line_token_counts')
        if not src_counts or not tgt_counts:
            out.append(r)  # not a window result, keep as-is
            continue

        matched_words = r.get('matched_words', [])
        if not matched_words:
            continue  # no matched words at all, drop

        src_tokens = src.get('tokens', [])
        tgt_tokens = tgt.get('tokens', [])
        src_boundary = src_counts[0]
        tgt_boundary = tgt_counts[0]

        # Find positions of actual matched words (each token lowercased once
        # for the row, not once per matched word).
        src_lower = [t.lower() for t in src_tokens] if src_tokens else src_tokens
        tgt_lower = [t.lower() for t in tgt_tokens] if tgt_tokens else tgt_tokens
        src_positions = []
        tgt_positions = []
        for mw in matched_words:
            src_positions.extend(_lowered_word_indices(src_lower, mw.get('source_word', '')))
            tgt_positions.extend(_lowered_word_indices(tgt_lower, mw.get('target_word', '')))

        # Fall back to highlight_indices if matched-word lookup failed
        # (happens when scorer falls back to lemma form for source_word)
        if not src_positions:
            src_positions = list(src.get('highlight_indices', []))
        if not tgt_positions:
            tgt_positions = list(tgt.get('highlight_indices', []))

        src_spans = _check_line_span(src_positions, src_boundary)
        tgt_spans = _check_line_span(tgt_positions, tgt_boundary)

        if src_spans or tgt_spans:
            # Genuine enjambment — penalize by cross-break gap (tokens between
            # last matched word on line 1 and first matched word on line 2).
            # Tight enjambments (gap=0) get no penalty; wide gaps get heavy decay.
            gaps = []
            if src_spans:
                last_on_l1 = max(i for i in src_positions if i < src_boundary)
                first_on_l2 = min(i for i in src_positions if i >= src_boundary)
                gaps.append(first_on_l2 - last_on_l1 - 1)
            if tgt_spans:
                last_on_l1 = max(i for i in tgt_positions if i < tgt_boundary)
                first_on_l2 = min(i for i in tgt_positions if i >= tgt_boundary)
                gaps.append(first_on_l2 - last_on_l1 - 1)
            max_gap = max(gaps) if gaps else 0
            distance_factor = math.exp(-WINDOW_DISTANCE_ALPHA * max_gap)
            r['fused_score'] = round(r.get('fused_score', 0) * distance_factor, 4)
            out.append(r)
        else:
            # Not a genuine enjambment — trim to single-line display
            if annotate_for_merge:
                match_key = _single_line_match_key(
                    src, tgt, src_positions, tgt_positions,
                    src_boundary, tgt_boundary)
                if match_key is not None:
                    r['_single_line_match_key'] = match_key
            r['source'] = _trim_to_line(
                dict(src), _which_line_has_matches(src_positions, src_boundary))
            r['target'] = _trim_to_line(
                dict(tgt), _which_line_has_matches(tgt_positions, tgt_boundary))
            out.append(r)

    return out


# Most cells a window may cover and still be entered in the dedup's cell table.
_DEDUP_MAX_CELLS = 16


def _dedup_overlapping_windows(window_results):
    """Remove overlapping window results that are duplicates of the same match.

    Sliding windows produce overlapping 2-line pairs: (140-141) and (141-142)
    on one side combined with (293-294) and (294-295) on the other yield up to
    4 copies of the same match.  Keep only the highest-scoring window when both
    the source and target ranges overlap with an already-kept window AND the
    lower-scored window's matched words are a subset of the kept window's.
    This preserves windows with genuinely different matches on adjacent lines.
    """
    if not window_results:
        return window_results

    parsed = []
    for r in window_results:
        rs = r.get("source", {}).get("ref", "")
        rt = r.get("target", {}).get("ref", "")
        sb, ss, se = parse_range_ref(rs)
        tb, ts, te = parse_range_ref(rt)
        parsed.append((sb, ss, se, tb, ts, te))

    # Extract matched-word lemma sets for each result
    word_sets = []
    for r in window_results:
        lemmas = frozenset(
            mw.get("lemma", "") for mw in r.get("matched_words", [])
            if mw.get("lemma")
        )
        word_sets.append(lemmas)

    # Sort by score descending so we greedily keep the best
    scored = sorted(range(len(window_results)),
                    key=lambda i: window_results[i].get('fused_score', 0),
                    reverse=True)

    kept = []
    # The lemma sets of the kept windows, by the single (target book, target
    # line, source book, source line) cell each one covers. A window is a
    # duplicate when a kept window shares a cell with it and its lemmas are a
    # subset of that window's, so only the windows on the same cells are
    # compared. (Comparing against every kept window that covers one of its
    # target lines took 100 million comparisons on a large pair.)
    kept_cells = defaultdict(list)
    # A window with a reversed or very wide range is not entered in the cells.
    # Such windows (none occur in the corpus) are compared the long way, and
    # so is any candidate whose own range is irregular.
    irregular = []      # (sb, ss, se, tb, ts, te, lemmas) of kept irregular windows
    every_kept = []     # all kept windows in the same form, for an irregular candidate

    def _overlap_match(entry, sb, ss, se, tb, ts, te, cand_lemmas):
        ksb, kss, kse, ktb, kts, kte, k_lemmas = entry
        if ktb != tb or ksb != sb:
            return False
        if max(ts, kts) > min(te, kte):
            return False
        if not (ss <= kse and kss <= se):
            return False
        return (not cand_lemmas) or cand_lemmas <= k_lemmas

    for i in scored:
        sb, ss, se, tb, ts, te = parsed[i]
        if sb is None or tb is None:
            kept.append(window_results[i])
            continue

        cand_lemmas = word_sets[i]
        regular = ss <= se and ts <= te and (se - ss + 1) * (te - ts + 1) <= _DEDUP_MAX_CELLS
        is_dup = False
        if regular:
            for tl in range(ts, te + 1):
                for sl in range(ss, se + 1):
                    for k_lemmas in kept_cells.get((tb, tl, sb, sl), ()):
                        if not cand_lemmas or cand_lemmas <= k_lemmas:
                            is_dup = True
                            break
                    if is_dup:
                        break
                if is_dup:
                    break
            if not is_dup:
                for entry in irregular:
                    if _overlap_match(entry, sb, ss, se, tb, ts, te, cand_lemmas):
                        is_dup = True
                        break
        else:
            for entry in every_kept:
                if _overlap_match(entry, sb, ss, se, tb, ts, te, cand_lemmas):
                    is_dup = True
                    break

        if not is_dup:
            kept.append(window_results[i])
            entry = (sb, ss, se, tb, ts, te, cand_lemmas)
            every_kept.append(entry)
            if regular:
                for tl in range(ts, te + 1):
                    for sl in range(ss, se + 1):
                        kept_cells[(tb, tl, sb, sl)].append(cand_lemmas)
            else:
                irregular.append(entry)

    return kept


def merge_line_and_window(line_results, window_results):
    """Merge line and window results, with windows superseding overlapping lines.

    When a window result overlaps any line result (shares at least one
    source×target line pair), the window replaces those line results,
    providing richer two-line context without duplicates.  Window results
    that are fully subsumed by line results (all their line pairs already
    covered) are dropped.  The merged list is sorted by fused_score.
    """
    window_results = _dedup_overlapping_windows(window_results)
    # Index line results by their (book, line, book, line) tuple
    line_by_ref = {}
    for i, r in enumerate(line_results):
        rs = r.get("source", {}).get("ref", "")
        rt = r.get("target", {}).get("ref", "")
        sb, sl = parse_ref(rs)
        tb, tl = parse_ref(rt)
        if sb is not None and tb is not None:
            line_by_ref[(sb, sl, tb, tl)] = i

    # Track which line results get superseded by windows
    superseded = set()

    kept_windows = []
    for r in window_results:
        # A trimmed single-line window can have the same visible text as a
        # line result while retaining a two-line display ref.  Compare the
        # actual matched line-pair captured before trimming, not the whole
        # window span, so empty neighboring line-pairs cannot make a duplicate
        # look novel.  Always consume this private merge-only annotation.
        single_line_match_key = r.pop('_single_line_match_key', None)
        if single_line_match_key in line_by_ref:
            continue

        rs = r.get("source", {}).get("ref", "")
        rt = r.get("target", {}).get("ref", "")
        rs_b, rs_start, rs_end = parse_range_ref(rs)
        rt_b, rt_start, rt_end = parse_range_ref(rt)

        if rs_b is None or rt_b is None:
            kept_windows.append(r)
            continue

        # Find all line results this window overlaps
        overlapping = []
        novel = False
        for sl in range(rs_start, rs_end + 1):
            for tl in range(rt_start, rt_end + 1):
                key = (rs_b, sl, rt_b, tl)
                if key in line_by_ref:
                    overlapping.append(line_by_ref[key])
                else:
                    novel = True

        if novel:
            # Window covers at least one line pair not in any line result —
            # always keep it (dropping would lose those novel pairs).
            window_score = r.get("fused_score", 0)
            kept_windows.append(r)
            for line_idx in overlapping:
                line_score = line_results[line_idx].get("fused_score", 0)
                if window_score >= line_score:
                    superseded.add(line_idx)
        # If fully subsumed (no novel pairs), drop the window

    merged = [r for i, r in enumerate(line_results) if i not in superseded]
    merged.extend(kept_windows)
    merged.sort(key=lambda r: r.get('fused_score', 0), reverse=True)
    return merged


def _run_channels_sequential(channels, configs, source_units, target_units,
                             matcher, scorer, source_id, target_id,
                             source_path, target_path, phase_label,
                             progress_callback,
                             source_language='la', target_language='la'):
    """Run channels sequentially in the main process.

    The heavy channels (edit_distance, sound) use internal multiprocessing
    to parallelize their own work across cores, so running channels
    sequentially here avoids nested parallelism overhead.
    """
    channel_results = {}
    total = len(channels)

    for i, ch_name in enumerate(channels):
        if progress_callback:
            progress_callback(i + 1, total, ch_name, phase_label)

        config = configs[ch_name]
        results = run_channel(
            ch_name, config, source_units, target_units,
            matcher, scorer, source_id, target_id,
            source_path=source_path, target_path=target_path,
            source_language=source_language, target_language=target_language,
        )
        if results:
            # Syntax returns dict with "syntax" and "syntax_structural" keys
            if isinstance(results, dict):
                for sub_ch, sub_results in results.items():
                    if sub_results:
                        channel_results[sub_ch] = sub_results
            else:
                channel_results[ch_name] = results

    return channel_results


# ---------------------------------------------------------------------------
# SSE heartbeat helper — keeps the connection alive during slow channels
# ---------------------------------------------------------------------------

# Heartbeat interval in seconds.  Slow channels (edit_distance, sound,
# semantic) can block for 2-5+ minutes.  Without periodic data on the wire,
# browsers, reverse proxies (Nginx proxy_read_timeout), CDNs, and network
# firewalls will kill the idle TCP connection — typically after 60-120 s.
# One-second polling also lets cancellation unblock the slot promptly.
HEARTBEAT_INTERVAL = 1


def _run_channel_with_heartbeat(ch_name, config, source_units, target_units,
                                matcher, scorer, source_id, target_id,
                                source_path, target_path,
                                source_language, target_language, cancellation,
                                freq_units=None):
    """Run a channel in a background thread, yielding heartbeats while it executes.

    This is a generator that yields:
        ("heartbeat", {"channel": ch_name})  — every HEARTBEAT_INTERVAL seconds
        ("result", <channel_results>)         — once, when the channel finishes

    The thread does no CPU work itself — run_channel() internally uses
    cancellable child-process pools for heavy computation. The thread merely lets us
    regain control of the generator so we can yield keep-alive signals.
    """
    with ThreadPoolExecutor(max_workers=1) as pool:
        try:
            future = pool.submit(
                run_channel, ch_name, config, source_units, target_units,
                matcher, scorer, source_id, target_id,
                source_path=source_path, target_path=target_path,
                source_language=source_language, target_language=target_language,
                cancellation=cancellation, freq_units=freq_units,
            )
            # Wait on the finished work, not on a timer: a channel that ends
            # in 0.1 s is collected in 0.1 s. The heartbeat and the
            # cancellation check still come once per HEARTBEAT_INTERVAL.
            while True:
                finished, _pending = futures_wait([future], timeout=HEARTBEAT_INTERVAL)
                if cancellation:
                    cancellation.check()
                if finished:
                    break
                yield ("heartbeat", {"channel": ch_name})
            # Re-raise any exception from the channel
            yield ("result", future.result())
        except GeneratorExit:
            if cancellation:
                cancellation.cancel()
            raise


def _fusion_plan(language, user_settings, channel_weights, enabled_channels):
    """Return (effective_weights, configs, available_channels, line_channels) for one search."""
    # Merge any user weight overrides over the language-default profile. When
    # no overrides are given, effective_weights stays None so fuse_results()
    # uses get_weight_profile() exactly as before (byte-identical default).
    # A caller may name a base profile via user_settings['weights_profile']
    # (the Septuagint pivot asks for biblical_greek this way); user overrides
    # still apply on top of the named profile.
    _wp = user_settings.get('weights_profile')
    if _wp and _wp in WEIGHT_PROFILES:
        effective_weights = (merge_channel_weights(channel_weights, language, profile_name=_wp)
                             or get_weight_profile(profile_name=_wp))
    elif _wp:
        logger.warning(f"[FUSION] unknown weights_profile {_wp!r}; using language default")
        effective_weights = merge_channel_weights(channel_weights, language)
    else:
        effective_weights = merge_channel_weights(channel_weights, language)

    # Build per-channel configs with language override and user settings
    configs = {}
    for name, cfg in CHANNEL_CONFIGS.items():
        c = dict(cfg)
        if "language" in c:
            c["language"] = language
        # Merge user settings (e.g., use_meter) into each channel config
        for k in ('use_meter',):
            if user_settings.get(k):
                c[k] = user_settings[k]
        configs[name] = c

    available_channels = get_channels_for_language(language)
    # Apply the optional user on/off filter. enabled_channels is the set of
    # channels to KEEP; unchecked channels are dropped so they never run (and
    # thus can't contribute convergence). Guard rail: if the filter would leave
    # no channels (user turned everything off, or only unsupported ones on), we
    # fall back to the full available set rather than running an empty search.
    if enabled_channels:
        enabled_set = set(enabled_channels)
        restricted = [ch for ch in available_channels if ch in enabled_set]
        if restricted:
            available_channels = restricted
        else:
            logger.warning(
                "[FUSION] enabled_channels %s excluded every available channel "
                "for language '%s'; falling back to full channel set",
                enabled_set, language)
    line_channels = [ch for ch in available_channels if ch in configs]
    # Skip heavy channels weighted 0 by the effective profile — they would run
    # for minutes on a large pair and contribute nothing to the fused score.
    line_channels = _drop_zero_weight_heavy(line_channels, effective_weights, language)
    return effective_weights, configs, available_channels, line_channels


def _run_line_channels(line_channels, configs, line_channel_results, effective_weights,
                       source_units, target_units, matcher, scorer,
                       source_id, target_id, source_path, target_path,
                       source_language, target_language, language,
                       freq_basis, max_results, user_settings, cancellation,
                       emit_intermediate=True, freq_units=None):
    """Generator: run the line-level channels in order, yielding their events and filling line_channel_results.

    emit_intermediate=False skips the per-channel preview fusion (a run in
    parts previews the merged best across the parts instead).
    """
    total_line = len(line_channels)

    for i, ch_name in enumerate(line_channels):
        if cancellation:
            cancellation.check()
        yield ("channel_start", {
            "channel": ch_name,
            "step": i + 1,
            "total": total_line,
            "phase": "line",
        })

        results = None
        for hb_type, hb_data in _run_channel_with_heartbeat(
            ch_name, configs[ch_name], source_units, target_units,
            matcher, scorer, source_id, target_id,
            source_path, target_path,
            source_language, target_language,
            cancellation, freq_units=freq_units,
        ):
            if hb_type == "heartbeat":
                yield ("heartbeat", hb_data)
            elif hb_type == "result":
                results = hb_data
        # Syntax returns dict with "syntax" and "syntax_structural" keys
        if isinstance(results, dict):
            count = sum(len(v) for v in results.values() if v)
            for sub_ch, sub_results in results.items():
                if sub_results:
                    line_channel_results[sub_ch] = sub_results
        else:
            count = len(results) if results else 0
            if results:
                line_channel_results[ch_name] = results

        yield ("channel_done", {
            "channel": ch_name,
            "count": count,
            "step": i + 1,
            "total": total_line,
            "phase": "line",
            "skipped": False,
        })

        # Send intermediate fused results after each channel that found matches.
        # Skip when count==0 (no new data to fuse, saves bandwidth).
        # Cap intermediates at 500 (preview only) to avoid huge JSON payloads;
        # the full max_results set is sent in the final "complete" event.
        if emit_intermediate and count > 0 and line_channel_results:
            fused = fuse_results(line_channel_results, weights=effective_weights,
                                 language=language,
                                 freq_basis=freq_basis,
                                 source_id=source_id, target_id=target_id,
                                 confirm_context=False)
            preview_cap = min(max_results, 500) if max_results > 0 else 500
            top, preview_total, _preview_hidden = _cap_with_formula_filter(
                fused, preview_cap, user_settings)
            yield ("intermediate", {
                "results": top,
                "total_results": preview_total,
                "channels_done": list(line_channel_results.keys()),
                "channels_total": total_line,
                "phase": "line",
            })


def _gate_structural(line_channel_results, source_units, target_units,
                     source_path, target_path, language):
    """Recover semantic scores for structural pairs and gate them (changes line_channel_results in place)."""
    # Recover semantic scores for structural fingerprint pairs filtered
    # by the semantic_top_n cap.
    if "syntax_structural" in line_channel_results and source_path and target_path:
        _recover_semantic_for_structural(
            line_channel_results, source_units, target_units,
            source_path, target_path, language)

        # Gate: keep structural pairs that have semantic confirmation AND
        # either (a) dictionary synonym confirmation or (b) high cosine.
        # Semantic + structural alone is too noisy — many unrelated Latin
        # lines share dependency patterns and have moderate cosine (0.5-0.6).
        from backend.synonym_dict import find_synonym_pairs_in_passages as _find_syn
        semantic_scores = {}
        for r in line_channel_results.get("semantic", []):
            rs = r.get("source", {}).get("ref", "")
            rt = r.get("target", {}).get("ref", "")
            score = r.get("score", r.get("overall_score", 0))
            # Keep highest score if multiple semantic results for same pair
            if score > semantic_scores.get((rs, rt), 0):
                semantic_scores[(rs, rt)] = score

        # Build ref→unit index for dictionary lookup
        src_ref_to_idx = {u.get("ref", ""): i for i, u in enumerate(source_units)}
        tgt_ref_to_idx = {u.get("ref", ""): i for i, u in enumerate(target_units)}

        MIN_COSINE_NO_DICT = 0.70
        before = len(line_channel_results["syntax_structural"])
        kept = []
        for r in line_channel_results["syntax_structural"]:
            src_ref = r.get("source", {}).get("ref", "")
            tgt_ref = r.get("target", {}).get("ref", "")
            pair_key = (src_ref, tgt_ref)

            # Must have semantic confirmation
            if pair_key not in semantic_scores:
                continue

            cosine = semantic_scores[pair_key]

            # Check dictionary synonyms
            si = src_ref_to_idx.get(src_ref)
            ti = tgt_ref_to_idx.get(tgt_ref)
            has_dict = False
            if si is not None and ti is not None:
                sl = source_units[si].get("lemmas", [])
                tl = target_units[ti].get("lemmas", [])
                if sl and tl:
                    has_dict = len(_find_syn(sl, tl, language, include_lemma_matches=True)) > 0

            if has_dict or cosine >= MIN_COSINE_NO_DICT:
                kept.append(r)

        line_channel_results["syntax_structural"] = kept
        after = len(kept)
        if before != after:
            logger.info(f"[STRUCTURAL GATE] Kept {after}/{before} structural pairs "
                        f"(dictionary or cosine >= {MIN_COSINE_NO_DICT})")


def _both_prose(source_id, target_id, language):
    """True when the window pass is skipped because both texts are prose (Coptic only)."""
    # The window pass was designed for poetry, where allusions span line
    # breaks (enjambment) routinely. For prose-vs-prose searches, line
    # divisions in our .tess files are usually editorial (Bible verse
    # numbers, paragraph breaks in homilies) and the 2-line window pass
    # mostly inflates noise — every cross-verse co-occurrence of common
    # function/idiom words gets a second shot at matching. Skip it when
    # both source and target are prose. (Mixed prose-vs-poetry still runs
    # the window pass: an allusion from prose to a poetry source may
    # span a verse line of the poetry side.)
    try:
        from backend.distance_filter import is_prose_text
        # Gated to Coptic: the prose-vs-prose window skip is a biblical-Coptic
        # optimization. Latin/Greek prose-vs-prose keeps the window pass so
        # existing search behavior is unchanged.
        both_prose = (language == 'cop' and
                      is_prose_text(source_id, language) and
                      is_prose_text(target_id, language))
    except Exception:
        both_prose = False
    return both_prose


def _run_window_channels(configs, available_channels,
                         source_units, target_units, matcher, scorer,
                         source_id, target_id, source_path, target_path,
                         source_language, target_language, cancellation,
                         freq_units=None):
    """Generator: run the window-level channels, yielding their events; returns window_channel_results."""
    source_windows = make_window_units(source_units)
    target_windows = make_window_units(target_units)
    window_channel_results = {}
    window_channels = [ch for ch in WINDOW_CHANNELS if ch in configs
                       and ch in available_channels]
    total_window = len(window_channels)

    for i, ch_name in enumerate(window_channels):
        if cancellation:
            cancellation.check()
        yield ("channel_start", {
            "channel": ch_name,
            "step": i + 1,
            "total": total_window,
            "phase": "window",
        })

        results = None
        for hb_type, hb_data in _run_channel_with_heartbeat(
            ch_name, configs[ch_name], source_windows, target_windows,
            matcher, scorer, source_id, target_id,
            source_path, target_path,
            source_language, target_language,
            cancellation, freq_units=freq_units,
        ):
            if hb_type == "heartbeat":
                yield ("heartbeat", hb_data)
            elif hb_type == "result":
                results = hb_data
        count = len(results) if results else 0
        if results:
            window_channel_results[ch_name] = results

        yield ("channel_done", {
            "channel": ch_name,
            "count": count,
            "step": i + 1,
            "total": total_window,
            "phase": "window",
        })
    return window_channel_results


def _fuse_windows(window_channel_results, effective_weights, language, freq_basis,
                  source_id, target_id, confirm_context=True):
    """Fuse the window-level channel results (the single-line penalty comes later, in _finish_levels)."""
    return fuse_results(window_channel_results, weights=effective_weights,
                        language=language,
                        freq_basis=freq_basis,
                        source_id=source_id, target_id=target_id,
                        confirm_context=confirm_context)


def _merge_levels(line_fused, window_fused):
    """Line results first, then novel window results."""
    return merge_line_and_window(line_fused, window_fused)


def _finish_levels(mode, line_fused, window_fused, ordered=False):
    """Penalize the window rows and combine the two levels as the mode asks.

    window_fused is None when the window pass did not run (mode 'line', or
    two prose texts in 'merged' mode): the line rows are the answer.
    """
    if window_fused is None:
        return line_fused
    window_fused = penalize_single_line_windows(
        window_fused, annotate_for_merge=(mode != 'window'))
    if ordered:
        # The parts path: equal scores in a fixed order before the overlap
        # removal and after the merge.
        window_fused = _by_score(window_fused)
    if mode == 'window':
        return window_fused
    merged = _merge_levels(line_fused, window_fused)
    return _by_score(merged) if ordered else merged


def _final_event(results, max_results, user_settings):
    """The closing ("complete", ...) event for a fused result list."""
    final, total, hidden = _cap_with_formula_filter(results, max_results, user_settings)
    return ("complete", {"results": final, "total_results": total, "formula_hidden": hidden})


def _fusion_block(source_units, target_units, plan, matcher, scorer,
                  source_id, target_id, language, mode, max_results,
                  source_path, target_path, user_settings,
                  source_language, target_language, freq_basis, cancellation,
                  emit_intermediate=True, confirm_context=True,
                  freq_line=None, freq_window=None):
    """Generator: run both passes of one fusion search over the given units.

    Yields the channel events; returns (line_fused, window_fused). The window
    list is None when the window pass is skipped. Nothing is capped here, and
    the window rows are not yet penalized.
    """
    effective_weights, configs, available_channels, line_channels = plan

    # --- Pass 1: Line-level (language-appropriate channels, fast-first order) ---
    line_channel_results = {}
    yield from _run_line_channels(
        line_channels, configs, line_channel_results, effective_weights,
        source_units, target_units, matcher, scorer,
        source_id, target_id, source_path, target_path,
        source_language, target_language, language,
        freq_basis, max_results, user_settings, cancellation,
        emit_intermediate=emit_intermediate, freq_units=freq_line)

    _gate_structural(line_channel_results, source_units, target_units,
                     source_path, target_path, language)

    line_fused = fuse_results(line_channel_results, weights=effective_weights,
                              language=language,
                              freq_basis=freq_basis,
                              source_id=source_id, target_id=target_id,
                              confirm_context=confirm_context)

    if mode == 'line':
        return line_fused, None

    both_prose = _both_prose(source_id, target_id, language)
    if both_prose and mode == 'merged':
        logger.info(f"[FUSION] Skipping window pass: both {source_id} and "
                    f"{target_id} are prose")
        return line_fused, None

    # --- Pass 2: Window-level (co-occurrence channels only) ---
    window_channel_results = yield from _run_window_channels(
        configs, available_channels,
        source_units, target_units, matcher, scorer,
        source_id, target_id, source_path, target_path,
        source_language, target_language, cancellation, freq_units=freq_window)

    window_fused = _fuse_windows(window_channel_results, effective_weights, language,
                                 freq_basis, source_id, target_id,
                                 confirm_context=confirm_context)
    return line_fused, window_fused


# ---------------------------------------------------------------------------
# Large pairwise comparisons run in parts
# ---------------------------------------------------------------------------
# A comparison of two whole works (the Thebaid against the Aeneid, about
# 9,700 lines each) held 38 GB in one Apache worker on 2026-10-16, because every
# channel keeps its candidates for all source lines against all target lines.
# Such a comparison is never refused. It runs the source in consecutive blocks
# of FUSION_PART_SOURCE_LINES lines, each against the whole target, so memory
# follows the block and not the work.
#
# Splitting leaves every score unchanged: a pair's score depends on the pair,
# on the two whole texts' token counts (the text-pair document frequencies are
# keyed on the texts and the lemma, not on the block) and on the channel
# weights. One input is set once from the whole pair before the parts run: the
# semantic floor of Persian, Urdu and Arabic (_share_semantic_floor). Three things that look across pairs are done once, over the merged
# rows, never per block: the passage-context confirmation (top 3,000 rows),
# the removal of overlapping windows, and the merge of the line and window
# levels.
FUSION_PART_THRESHOLD = 4_000_000        # source lines x target lines
FUSION_PART_SOURCE_LINES = 500           # source lines per part (1,000 was killed at 10 GB)
FUSION_PART_KEEP_MIN = 20000             # rows kept per part and level, at least
# A window spans two lines, so adjacent parts overlap by one line: the window
# over the last line of a part and the first line of the next belongs to the
# earlier part.
FUSION_PART_OVERLAP_LINES = 1

# One large comparison at a time in each web process. A second waits its turn.
# The comparison itself may run its parts in FUSION_PART_PROCESSES worker
# processes (see _run_parts_in_processes), so the semaphore still counts
# comparisons, and each holds at most that many extra processes, with their
# channel pools, until it ends.
_LARGE_SEMAPHORE = threading.Semaphore(1)
_LARGE_GC_THRESHOLD = (200000, 20, 100)   # generation thresholds while a comparison runs in parts
_large_waiters = []
_large_waiters_lock = threading.Lock()


# The estimate shown before a large comparison.
# A comparison that runs whole takes FUSION_SECONDS_PER_MILLION_PAIRS seconds
# per million source-by-target line pairs (measured 2026-10-16, semantic channel
# off: the whole Thebaid against the whole Aeneid, 96.3 million pairs, 26 minutes
# 42 seconds in 500-line parts, before the changes of 2026-10-27).
FUSION_SECONDS_PER_MILLION_PAIRS = 17
# One run in parts takes FUSION_PART_BASE_SECONDS (the closing merge and the
# context confirmation) plus FUSION_SECONDS_PER_PART for each part plus
# FUSION_PART_SECONDS_PER_MILLION_PAIRS for each million pairs. Refitted
# 2026-10-27 (second fit, round three code) to four offline runs with the
# parts in two worker processes, each within 18 percent: Hafez against Zabur-e
# Ajam (11.9 million pairs, 20 parts, 94.5 s, estimate +17 percent), the Aeneid
# against Punica part 1 (6.9 million, 20 parts, 118 s, -17 percent), Lucretius
# against Lucan part 4 (6.1 million, 15 parts, 81.5 s, +5 percent) and the whole
# Aeneid against the whole of Lucan (79.8 million, 20 parts, 350 s, -18
# percent). The Culex against the Metamorphoses (5.0 million, run whole,
# 97 s offline) is estimated at 84 s by the whole-run constant above. These are
# offline seconds on an idle machine. A live worker already holds the passage
# index (about 14 s less) but shares the machine with other requests. A
# comparison that runs its parts in one process (the machine is short of memory,
# see _part_process_count) takes about 1.8 times as long.
FUSION_PART_BASE_SECONDS = 40
FUSION_SECONDS_PER_PART = 2.0
FUSION_PART_SECONDS_PER_MILLION_PAIRS = 2.6
FUSION_ESTIMATE_FLOOR_SECONDS = 60
# The constants above were fitted on offline runs on an otherwise idle machine.
# On the live site, where the web workers also answer other requests, the same
# comparisons run about 1.5 times longer: Punica against the Aeneid 242 s live
# against 160 s offline and Lucretius against Lucan 4 367 s against 246 s on
# 2026-10-27 (the hand warm-up), and the Aeneid against Thebaid part 1 274 s live
# against its 181 s offline estimate the same day. The estimate shown to a
# visitor carries this factor.
FUSION_LIVE_FACTOR = 1.5


def _use_parts_counts(n_source, n_target, in_parts=None):
    """True when a search of this many source and target lines runs in parts.

    in_parts=False never splits, in_parts=True always does, None (the default)
    splits above FUSION_PART_THRESHOLD pairs. A source that fits in one part
    is not split.
    """
    if in_parts is False:
        return False
    if n_source <= FUSION_PART_SOURCE_LINES:
        return False
    if in_parts is True:
        return True
    return n_source * n_target > FUSION_PART_THRESHOLD


def _use_parts(source_units, target_units, in_parts):
    """True when this search runs in parts (see _use_parts_counts)."""
    return _use_parts_counts(len(source_units), len(target_units), in_parts)


def estimate_fusion(n_source, n_target):
    """What a fusion search of these two texts will cost, from the line counts alone.

    Returns {pairs, in_parts, parts, estimated_seconds, source_lines,
    target_lines}. A search in parts follows FUSION_PART_BASE_SECONDS, FUSION_SECONDS_PER_PART and
    FUSION_PART_SECONDS_PER_MILLION_PAIRS, a search run whole follows
    FUSION_SECONDS_PER_MILLION_PAIRS, both with a floor of
    FUSION_ESTIMATE_FLOOR_SECONDS.
    """
    pairs = n_source * n_target
    in_parts = _use_parts_counts(n_source, n_target)
    parts = len(_part_ranges(n_source)) if in_parts else 1
    if in_parts:
        raw = (FUSION_PART_BASE_SECONDS + parts * FUSION_SECONDS_PER_PART
               + pairs / 1_000_000 * FUSION_PART_SECONDS_PER_MILLION_PAIRS)
    else:
        raw = pairs / 1_000_000 * FUSION_SECONDS_PER_MILLION_PAIRS
    seconds = max(FUSION_ESTIMATE_FLOOR_SECONDS, int(round(raw * FUSION_LIVE_FACTOR)))
    return {
        'pairs': pairs,
        'in_parts': in_parts,
        'parts': parts,
        'estimated_seconds': seconds,
        'source_lines': n_source,
        'target_lines': n_target,
    }


def _part_ranges(n_units):
    """(start, stop, own_stop) per part: stop includes the overlap line, own_stop does not."""
    size = FUSION_PART_SOURCE_LINES
    ranges = []
    for start in range(0, n_units, size):
        own_stop = min(start + size, n_units)
        stop = min(own_stop + FUSION_PART_OVERLAP_LINES, n_units)
        ranges.append((start, stop, own_stop))
    return ranges


def _keep_top(rows, keep):
    """The best `keep` rows (rows arrive sorted by score) and how many were cut."""
    if keep and len(rows) > keep:
        return rows[:keep], len(rows) - keep
    return rows, 0


def _by_score(rows):
    """Rows by fused score, best first; equal scores by source ref, then target ref.

    The order in which equal-score rows arrive depends on the part they came
    from, so the parts path fixes it. (The path without parts keeps its own order.)
    """
    return sorted(rows, key=lambda r: (-r.get('fused_score', 0),
                                       (r.get('source') or {}).get('ref', ''),
                                       (r.get('target') or {}).get('ref', '')))


class _PartPreview:
    """The best-so-far rows shown while the parts of a large comparison run.

    Each part's rows are penalized and merged (_finish_levels) on their own and
    added to a running list that never holds more than `cap` rows, so a part
    costs the same as the first. The parts take consecutive source lines, so a
    line row and the window that replaces it come from the same part. Only a
    window that straddles two parts is not matched against the rows of the
    other part, which can leave one extra preview row at such a seam. The
    final answer does not use this list: it is the one merge over all kept rows.
    """

    def __init__(self, mode, cap, user_settings):
        self.mode = mode
        self.cap = cap
        self.user_settings = user_settings
        self.best = []
        self.total = 0

    def add_part(self, line_rows, window_rows):
        """Add one part's (sorted) rows; return (top rows, rows seen so far)."""
        # The window rows are copied because penalizing and merging change them.
        part = _finish_levels(
            self.mode, _by_score(line_rows),
            [dict(r) for r in _by_score(window_rows)] if window_rows is not None else None,
            ordered=True)
        # The filter judges each row alone, so it can run on the part.
        kept, _hidden = apply_formula_filter(
            part, (self.user_settings or {}).get('formula_max'),
            bool((self.user_settings or {}).get('formula_only', False)))
        self.total += len(kept)
        self.best = _by_score(self.best + _by_score(kept)[:self.cap])[:self.cap]
        return list(self.best), self.total


def _trim_part(line_fused, window_fused, source_units, own_stop, stop, keep):
    """One part's kept rows: (line rows, rows cut, window rows or None, rows cut).

    The overlap line belongs to the next part's line pass, so its rows are
    dropped here. Both levels are put in score order and cut to `keep` rows.
    """
    if stop > own_stop:
        overlap_refs = {u.get('ref', '') for u in source_units[own_stop:stop]}
        line_fused = [r for r in line_fused
                      if (r.get('source') or {}).get('ref', '') not in overlap_refs]
    line_fused, n_line = _keep_top(_by_score(line_fused), keep)
    n_window = 0
    if window_fused is not None:
        window_fused, n_window = _keep_top(_by_score(window_fused), keep)
    return line_fused, n_line, window_fused, n_window


def _share_semantic_floor(plan, source_units, target_units, source_path, target_path, language):
    """The plan with the semantic floor of the whole pair in the semantic channel's settings.

    Persian, Urdu and Arabic take the floor from the pair's own similarities. A
    part must not take it from its own rows, or the same pair would score
    differently in each part (and differently from a run in one piece), so it is
    computed once here from the two whole sides. Other languages return the plan
    unchanged.
    """
    effective_weights, configs, available_channels, line_channels = plan
    cfg = configs.get('semantic')
    if cfg is None or 'semantic' not in line_channels:
        return plan
    from backend.semantic_similarity import E5_LANGUAGES, pair_e5_floor
    if language not in E5_LANGUAGES:
        return plan
    settings = dict(cfg)
    settings['source_text_path'] = source_path
    settings['target_text_path'] = target_path
    floor = pair_e5_floor(source_units, target_units, settings)
    if floor is None:
        return plan
    logger.info(f"[FUSION] semantic floor for the whole pair: {floor:.4f}")
    configs = dict(configs)
    configs['semantic'] = {**cfg, 'e5_floor': floor}
    return effective_weights, configs, available_channels, line_channels


# --- parts in worker processes -------------------------------------------
# The parts of a large comparison are independent until the closing merge, so
# FUSION_PART_PROCESSES worker processes (forked, so they share the loaded
# texts and tables copy-on-write) each take parts off a short queue and send
# back the kept rows. The calling process keeps the events (queued, parts,
# heartbeats, the preview) and the closing merge, in part order, so the answer
# is the one the single-process loop gives.
FUSION_PART_PROCESSES = 2
# Fewer free gigabytes than this and the parts run in the calling process.
FUSION_PART_PROCESSES_MIN_FREE_GB = 12
_PARTS_IN_FLIGHT = 2        # parts queued to each worker at a time (one running, one waiting)
# A part takes about ten seconds. If no part has come back from any worker for this
# long, the workers are taken to be stuck (a forked process can inherit a lock held
# by another thread at the moment of the fork) and the remaining parts run in this
# process instead, so the visitor still gets the answer (2026-10-27 review).
_PART_STALL_SECONDS = 180


def _part_process_count(total_parts):
    """How many worker processes a comparison of this many parts uses (1 means none)."""
    n = FUSION_PART_PROCESSES
    env = os.environ.get('TESSERAE_FUSION_PART_PROCESSES')
    if env and env.isdigit():
        n = int(env)
    n = max(1, min(n, total_parts))
    if n > 1:
        from backend.memory_util import get_available_memory_gb
        free = get_available_memory_gb()
        if free != float('inf') and free < FUSION_PART_PROCESSES_MIN_FREE_GB:
            logger.warning(f"[FUSION] {free:.1f} GB free: running the parts in one process")
            return 1
    return n


def _drain(gen):
    """Run a generator to its end and return its value, dropping the events."""
    try:
        while True:
            next(gen)
    except StopIteration as stop:
        return stop.value


def _die_with_parent(parent_pid):
    """Ask the kernel to kill this worker if the process that forked it dies.

    Without this a worker whose web worker was killed in the middle of a
    comparison could linger, holding its memory; one test worker did so for
    six hours on 2026-10-27. Linux only; elsewhere this does nothing."""
    try:
        import ctypes
        import signal
        libc = ctypes.CDLL('libc.so.6', use_errno=True)
        PR_SET_PDEATHSIG = 1
        libc.prctl(PR_SET_PDEATHSIG, signal.SIGKILL)
        if os.getppid() != parent_pid:      # the parent died before the call took effect
            os._exit(0)
    except (OSError, AttributeError):
        pass


def _part_worker(conn, other_conns, parent_pid, run_part):
    """Body of a worker process: run the parts named on `conn`, send each one's rows back."""
    try:
        os.setpgrp()            # own process group, so the parent can stop this worker and its pools together
    except OSError:
        pass
    _die_with_parent(parent_pid)
    for c in other_conns:
        try:
            c.close()
        except OSError:
            pass
    idx = None
    try:
        while True:
            idx = conn.recv()
            if idx is None or os.getppid() != parent_pid:
                break
            conn.send(('part', idx, run_part(idx)))
    except (EOFError, BrokenPipeError):
        pass
    except BaseException as exc:    # noqa: BLE001 - reported to the parent, which raises a plain error
        try:
            cancelled = type(exc).__name__ == 'SearchCancelled'
            conn.send(('cancelled' if cancelled else 'error', idx, f"{type(exc).__name__}: {exc}"))
        except (OSError, ValueError):
            pass
    finally:
        try:
            conn.close()
        except OSError:
            pass


def _stop_workers(procs, conns):
    """Kill every worker (and the pools it started) and wait for them. Safe to call twice."""
    import signal
    for p in procs:
        if p.pid is None or p.exitcode is not None:
            continue
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            try:
                p.kill()
            except (OSError, ValueError):
                pass
    for p in procs:
        try:
            p.join(timeout=10)
        except (OSError, ValueError, AssertionError):
            pass
    for c in conns:
        try:
            c.close()
        except OSError:
            pass


def _run_parts_in_processes(nproc, ranges, run_part, cancellation, preview, line_channels,
                            mode, max_results):
    """Generator: the parts across `nproc` worker processes, events in part order.

    Yields the same ("parts", ...) and ("intermediate", ...) events as the
    single-process loop plus a heartbeat each HEARTBEAT_INTERVAL while it waits.
    Returns (line_rows, window_rows, windows_ran, cut) with the rows in part order.
    A cancelled comparison kills its workers on the next beat. A worker that dies
    or fails ends the comparison with a RuntimeError, never a hang.
    """
    import multiprocessing
    from multiprocessing import connection as mp_connection
    total_parts = len(ranges)
    ctx = multiprocessing.get_context('fork')
    pipes = [ctx.Pipe(duplex=True) for _ in range(nproc)]
    parent_ends = [p[0] for p in pipes]
    child_ends = [p[1] for p in pipes]
    procs = []
    try:
        for w in range(nproc):
            others = parent_ends + [c for i, c in enumerate(child_ends) if i != w]
            p = ctx.Process(target=_part_worker, name=f"tesserae-part-worker-{w}",
                            args=(child_ends[w], others, os.getpid(), run_part))
            with fork_gate.exclusive():     # no thread of this process is inside a matrix product while it forks
                p.start()
            procs.append(p)
            try:
                os.setpgid(p.pid, p.pid)     # also done by the child; whichever runs first wins
            except OSError:
                pass
        for c in child_ends:
            c.close()

        queued = [[] for _ in range(nproc)]      # part indices sent to each worker, not yet returned
        next_part = 0

        def feed(w):
            nonlocal next_part
            while len(queued[w]) < _PARTS_IN_FLIGHT and next_part < total_parts:
                parent_ends[w].send(next_part)
                queued[w].append(next_part)
                next_part += 1

        for w in range(nproc):
            feed(w)

        line_rows, window_rows, windows_ran, cut = [], [], False, 0
        arrived = {}
        emitted = 0
        announced = 0
        last_event = time.monotonic()
        last_part_at = time.monotonic()
        fell_back = False
        while emitted < total_parts:
            if cancellation:
                cancellation.check()
            while announced < emitted + 1:
                announced += 1
                last_event = time.monotonic()
                yield ("parts", {"part": announced, "total_parts": total_parts})
            ready = [] if fell_back else mp_connection.wait(parent_ends, timeout=HEARTBEAT_INTERVAL)
            if fell_back or ready:
                last_part_at = time.monotonic()
            elif time.monotonic() - last_part_at > _PART_STALL_SECONDS:
                logger.warning('[FUSION] part workers silent for %ds; running the remaining parts in process',
                               _PART_STALL_SECONDS)
                _stop_workers(procs, parent_ends)
                for idx in range(total_parts):
                    if idx < emitted or idx in arrived:
                        continue
                    if cancellation:
                        cancellation.check()
                    arrived[idx] = run_part(idx)
                    yield ("heartbeat", {"channel": None})
                for w in range(nproc):
                    queued[w] = []
                next_part = total_parts
                fell_back = True
            for conn in ready:
                w = parent_ends.index(conn)
                try:
                    kind, idx, payload = conn.recv()
                except (EOFError, OSError):
                    raise RuntimeError(
                        "A process working on this comparison stopped unexpectedly. "
                        "The comparison was stopped. Please try again.") from None
                if kind == 'cancelled':
                    if cancellation:
                        cancellation.check()
                    raise RuntimeError("This comparison was stopped.")
                if kind == 'error':
                    raise RuntimeError(f"Part {(idx or 0) + 1} of this comparison failed ({payload}).")
                queued[w].remove(idx)
                arrived[idx] = payload
                feed(w)
            # A worker that died with parts outstanding is a failure, even if its pipe is still held open.
            for w, p in enumerate(procs):
                if not fell_back and queued[w] and p.exitcode is not None and not parent_ends[w].poll():
                    raise RuntimeError(
                        "A process working on this comparison stopped unexpectedly "
                        f"(exit code {p.exitcode}). The comparison was stopped. Please try again.")
            while emitted in arrived:
                while announced < emitted + 1:
                    announced += 1
                    yield ("parts", {"part": announced, "total_parts": total_parts})
                line_fused, n1, window_fused, n2 = arrived.pop(emitted)
                emitted += 1
                cut += n1 + n2
                line_rows.extend(line_fused)
                if window_fused is not None:
                    windows_ran = True
                    window_rows.extend(window_fused)
                top, preview_total = preview.add_part(
                    line_fused, window_fused if windows_ran else None)
                last_event = time.monotonic()
                yield ("intermediate", {
                    "results": top,
                    "total_results": preview_total,
                    "channels_done": list(line_channels),
                    "channels_total": len(line_channels),
                    "phase": "line",
                    "part": emitted,
                    "total_parts": total_parts,
                })
            if emitted < total_parts and time.monotonic() - last_event >= HEARTBEAT_INTERVAL:
                last_event = time.monotonic()
                yield ("heartbeat", {"channel": None})
        for w in range(nproc):
            try:
                parent_ends[w].send(None)
            except (OSError, ValueError):
                pass
        for p in procs:
            p.join(timeout=10)
        return line_rows, window_rows, windows_ran, cut
    finally:
        _stop_workers(procs, parent_ends)
        for c in child_ends:
            try:
                c.close()
            except OSError:
                pass


def _run_parts(source_units, target_units, matcher, scorer,
               source_id, target_id, language, mode, max_results,
               source_path, target_path, user_settings,
               source_language, target_language, freq_basis,
               channel_weights, enabled_channels, cancellation):
    """Generator: the whole pipeline over consecutive source blocks, merged once."""
    plan = _fusion_plan(language, user_settings, channel_weights, enabled_channels)
    plan = _share_semantic_floor(plan, source_units, target_units, source_path, target_path, language)
    line_channels = plan[3]
    ranges = _part_ranges(len(source_units))
    total_parts = len(ranges)
    keep = max(FUSION_PART_KEEP_MIN, 4 * max_results) if max_results > 0 else 0

    # Frequencies come from the two whole texts, never from the part.
    freq_line = (source_units, target_units)
    freq_window = (make_window_units(source_units), make_window_units(target_units))
    preview = _PartPreview(mode, min(max_results, 500) if max_results > 0 else 500,
                           user_settings)

    def block(idx, part_cancellation):
        start, stop, own_stop = ranges[idx]
        return _fusion_block(
            source_units[start:stop], target_units, plan, matcher, scorer,
            source_id, target_id, language, mode, max_results,
            source_path, target_path, user_settings,
            source_language, target_language, freq_basis, part_cancellation,
            emit_intermediate=False, confirm_context=False,
            freq_line=freq_line, freq_window=freq_window)

    nproc = _part_process_count(total_parts)
    if nproc > 1:
        def run_part(idx):
            _start, stop, own_stop = ranges[idx]
            line_fused, window_fused = _drain(block(idx, cancellation))
            return _trim_part(line_fused, window_fused, source_units, own_stop, stop, keep)

        line_rows, window_rows, windows_ran, cut = yield from _run_parts_in_processes(
            nproc, ranges, run_part, cancellation, preview, line_channels, mode, max_results)
    else:
        line_rows = []
        window_rows = []
        windows_ran = False
        cut = 0
        for part, (start, stop, own_stop) in enumerate(ranges, 1):
            if cancellation:
                cancellation.check()
            yield ("parts", {"part": part, "total_parts": total_parts})
            line_fused, window_fused = yield from block(part - 1, cancellation)
            line_fused, n_line, window_fused, n_window = _trim_part(
                line_fused, window_fused, source_units, own_stop, stop, keep)
            cut += n_line + n_window
            line_rows.extend(line_fused)
            if window_fused is not None:
                windows_ran = True
                window_rows.extend(window_fused)

            # Best so far across the parts finished: only this part's rows are
            # merged, into a short running list (see _PartPreview).
            top, preview_total = preview.add_part(
                line_fused, window_fused if windows_ran else None)
            yield ("intermediate", {
                "results": top,
                "total_results": preview_total,
                "channels_done": list(line_channels),
                "channels_total": len(line_channels),
                "phase": "line",
                "part": part,
                "total_parts": total_parts,
            })

    # One confirmation pass over the best rows of the whole comparison.
    line_all = apply_context_confirmation(
        _by_score(line_rows), language=language, source_id=source_id, target_id=target_id)
    window_all = None
    if windows_ran:
        window_all = apply_context_confirmation(
            _by_score(window_rows), language=language, source_id=source_id, target_id=target_id)
    merged = _finish_levels(mode, line_all, window_all, ordered=True)
    event_type, data = _final_event(merged, max_results, user_settings)
    data["total_results"] += cut
    yield (event_type, data)


def _iter_fusion_in_parts(*args, cancellation=None, **kwargs):
    """Generator: _run_parts, one large comparison at a time in this process.

    A second request yields ("queued", {position}) and then a heartbeat each
    second until the first finishes, checking the cancellation object as it waits.
    """
    ticket = object()
    with _large_waiters_lock:
        _large_waiters.append(ticket)
    announced = None
    try:
        while True:
            with _large_waiters_lock:
                position = _large_waiters.index(ticket) + 1
            if position == 1 and _LARGE_SEMAPHORE.acquire(blocking=False):
                break
            if position != announced:
                announced = position
                yield ("queued", {"position": position, "large": True})
            time.sleep(HEARTBEAT_INTERVAL)
            if cancellation:
                cancellation.check()
            yield ("heartbeat", {"channel": None})
        with _large_waiters_lock:
            _large_waiters.remove(ticket)
        # Python's collector walks every object kept so far each time it runs
        # its oldest generation, and a comparison keeps millions of row
        # dictionaries. Measured 2026-10-27, that was about three seconds of
        # every ten-second part. The rows hold no reference cycles, so the
        # collector is asked to run far less often for the length of this
        # comparison and set back afterwards. The threshold is set here, before
        # the worker processes are forked, so the workers inherit it; they hold
        # the same rows for the length of a part and end with it.
        old_threshold = gc.get_threshold()
        gc.set_threshold(*_LARGE_GC_THRESHOLD)
        try:
            yield from _run_parts(*args, cancellation=cancellation, **kwargs)
        finally:
            gc.set_threshold(*old_threshold)
            _LARGE_SEMAPHORE.release()
    finally:
        with _large_waiters_lock:
            if ticket in _large_waiters:
                _large_waiters.remove(ticket)


def iter_fusion_search(source_units, target_units, matcher, scorer,
                       source_id, target_id, language='la',
                       mode='merged', max_results=5000,
                       source_path=None, target_path=None,
                       user_settings=None,
                       source_language=None, target_language=None,
                       freq_basis='corpus', channel_weights=None,
                       enabled_channels=None, cancellation=None,
                       in_parts=None):
    """Generator version of run_fusion_search for progressive SSE streaming.

    Yields (event_type, data) tuples as the search progresses:
        ("channel_start", {channel, step, total, phase})
        ("channel_done",  {channel, count, step, total, phase})
        ("intermediate",  {results, total_results, channels_done, phase})
        ("complete",      {results, total_results})
    and, for a large comparison run in parts:
        ("parts",  {part, total_parts})   before each part
        ("queued", {position, large})     while another large comparison runs

    Uses CHANNEL_ORDER (fast channels first) so intermediate results
    appear within seconds of starting the search.

    channel_weights: optional dict of per-channel weight overrides supplied by
    the user (Advanced UI). When None or empty, weights fall through to the
    language-default profile and behavior is unchanged. When provided, the
    overrides are merged over the language-default profile (so a user need
    only override a subset of channels) and passed to every fuse_results call.

    enabled_channels: optional iterable of channel keys the user has left ON
    (Advanced UI on/off switches). When None or empty, every language-available
    channel runs (behavior unchanged). When provided, only channels in this set
    run at all — unchecked channels are excluded entirely, so they cannot pull
    pairs in through the convergence bonus. As a guard rail, if the filter would
    exclude every available channel (e.g. the user turned everything off), the
    full available set runs instead of returning nothing.

    in_parts: None (default) runs source times target lines above
    FUSION_PART_THRESHOLD in parts of FUSION_PART_SOURCE_LINES source lines,
    one large comparison at a time per process, so memory follows the part
    and not the whole work. False never splits. True always splits (a source
    of one part's length or less is still run whole). The results are the
    same either way.
    """
    user_settings = user_settings or {}
    if cancellation:
        cancellation.check()
    if source_language is None:
        source_language = language
    if target_language is None:
        target_language = language

    if _use_parts(source_units, target_units, in_parts):
        yield from _iter_fusion_in_parts(
            source_units, target_units, matcher, scorer,
            source_id, target_id, language, mode, max_results,
            source_path, target_path, user_settings,
            source_language, target_language, freq_basis,
            channel_weights, enabled_channels, cancellation=cancellation)
        return

    plan = _fusion_plan(language, user_settings, channel_weights, enabled_channels)
    line_fused, window_fused = yield from _fusion_block(
        source_units, target_units, plan, matcher, scorer,
        source_id, target_id, language, mode, max_results,
        source_path, target_path, user_settings,
        source_language, target_language, freq_basis, cancellation)
    # --- Merge: line results first, then novel window results ---
    yield _final_event(_finish_levels(mode, line_fused, window_fused),
                       max_results, user_settings)


def run_fusion_search(source_units, target_units, matcher, scorer,
                      source_id, target_id, language='la',
                      mode='merged', max_results=500,
                      source_path=None, target_path=None,
                      progress_callback=None,
                      source_language=None, target_language=None,
                      freq_basis='corpus', formula_max=None, formula_only=False):
    """Run two-pass weighted fusion search.

    Pass 1 (line-level): All 9 channels run on individual verse lines.
    Pass 2 (window-level): Lexical channels only run on 2-line sliding
        windows, capturing enjambed allusions. Sub-lexical and
        distributional channels are omitted because their pairwise
        token comparisons are already exhaustive at the line level.

    Args:
        source_units: Processed line units for source text
        target_units: Processed line units for target text
        matcher: Matcher instance
        scorer: Scorer instance
        source_id: Source text filename
        target_id: Target text filename
        language: Language code ('la', 'grc', 'en')
        mode: 'line' (lines only), 'window' (windows only), 'merged' (both)
        max_results: Maximum results to return (0 = unlimited)
        source_path: Full path to source .tess file (for semantic)
        target_path: Full path to target .tess file (for semantic)
        progress_callback: Optional fn(step, total, channel_name, phase) for SSE
        freq_basis: IDF baseline ('corpus', 'meter', or 'text_pair')

    Returns:
        List of result dicts sorted by fused_score descending.
    """
    if source_language is None:
        source_language = language
    if target_language is None:
        target_language = language

    # Update language in all configs
    configs = {}
    for name, cfg in CHANNEL_CONFIGS.items():
        c = dict(cfg)
        if "language" in c:
            c["language"] = language
        configs[name] = c

    # --- Pass 1: Line-level (language-appropriate channels) ---
    available_channels = get_channels_for_language(language)
    line_channels = [ch for ch in available_channels if ch in configs]
    # run_fusion_search always uses the language-default weight profile, so drop
    # heavy channels the profile zeroes (English: sound + edit_distance).
    line_channels = _drop_zero_weight_heavy(line_channels, None, language)

    line_channel_results = _run_channels_sequential(
        line_channels, configs, source_units, target_units,
        matcher, scorer, source_id, target_id,
        source_path, target_path, "line",
        progress_callback,
        source_language=source_language, target_language=target_language,
    )

    # Recover semantic scores for structural fingerprint pairs that were
    # filtered by the semantic_top_n cap. This lets fusion combine syntax +
    # semantic evidence for pairs with no shared lemmas.
    if "syntax_structural" in line_channel_results and source_path and target_path:
        _recover_semantic_for_structural(
            line_channel_results, source_units, target_units,
            source_path, target_path, language)

        # Gate: keep structural pairs that have semantic confirmation AND
        # either (a) dictionary synonym confirmation or (b) high cosine.
        from backend.synonym_dict import find_synonym_pairs_in_passages as _find_syn2
        semantic_scores2 = {}
        for r in line_channel_results.get("semantic", []):
            rs = r.get("source", {}).get("ref", "")
            rt = r.get("target", {}).get("ref", "")
            score = r.get("score", r.get("overall_score", 0))
            if score > semantic_scores2.get((rs, rt), 0):
                semantic_scores2[(rs, rt)] = score

        src_ref_to_idx2 = {u.get("ref", ""): i for i, u in enumerate(source_units)}
        tgt_ref_to_idx2 = {u.get("ref", ""): i for i, u in enumerate(target_units)}

        MIN_COSINE_NO_DICT2 = 0.70
        before = len(line_channel_results["syntax_structural"])
        kept2 = []
        for r in line_channel_results["syntax_structural"]:
            src_ref = r.get("source", {}).get("ref", "")
            tgt_ref = r.get("target", {}).get("ref", "")
            pair_key = (src_ref, tgt_ref)
            if pair_key not in semantic_scores2:
                continue
            cosine = semantic_scores2[pair_key]
            si = src_ref_to_idx2.get(src_ref)
            ti = tgt_ref_to_idx2.get(tgt_ref)
            has_dict = False
            if si is not None and ti is not None:
                sl = source_units[si].get("lemmas", [])
                tl = target_units[ti].get("lemmas", [])
                if sl and tl:
                    has_dict = len(_find_syn2(sl, tl, language, include_lemma_matches=True)) > 0
            if has_dict or cosine >= MIN_COSINE_NO_DICT2:
                kept2.append(r)

        line_channel_results["syntax_structural"] = kept2
        after = len(kept2)
        if before != after:
            logger.info(f"[STRUCTURAL GATE] Kept {after}/{before} structural pairs "
                        f"(dictionary or cosine >= {MIN_COSINE_NO_DICT2})")

    line_fused = fuse_results(line_channel_results, language=language,
                               freq_basis=freq_basis,
                               source_id=source_id, target_id=target_id)

    if mode == 'line':
        kept, _hidden = apply_formula_filter(line_fused, formula_max, formula_only)
        return kept[:max_results] if max_results > 0 else kept

    # Skip the window pass on prose-vs-prose pairs (see iter_fusion_search
    # for rationale).
    try:
        from backend.distance_filter import is_prose_text
        # Gated to Coptic: the prose-vs-prose window skip is a biblical-Coptic
        # optimization. Latin/Greek prose-vs-prose keeps the window pass so
        # existing search behavior is unchanged.
        both_prose = (language == 'cop' and
                      is_prose_text(source_id, language) and
                      is_prose_text(target_id, language))
    except Exception:
        both_prose = False
    if both_prose and mode == 'merged':
        logger.info(f"[FUSION] Skipping window pass: both {source_id} and "
                    f"{target_id} are prose")
        kept, _hidden = apply_formula_filter(line_fused, formula_max, formula_only)
        return kept[:max_results] if max_results > 0 else kept

    # --- Pass 2: Window-level (lexical channels only) ---
    # Only lexical channels benefit from windowing — see module docstring
    # for the channel-appropriate granularity rationale.
    window_channels = [ch for ch in WINDOW_CHANNELS if ch in configs
                       and ch in available_channels]

    source_windows = make_window_units(source_units)
    target_windows = make_window_units(target_units)

    window_channel_results = _run_channels_sequential(
        window_channels, configs, source_windows, target_windows,
        matcher, scorer, source_id, target_id,
        source_path, target_path, "window",
        progress_callback,
        source_language=source_language, target_language=target_language,
    )
    window_fused = fuse_results(window_channel_results, language=language,
                                 freq_basis=freq_basis,
                                 source_id=source_id, target_id=target_id)
    window_fused = penalize_single_line_windows(
        window_fused, annotate_for_merge=(mode != 'window'))

    if mode == 'window':
        kept, _hidden = apply_formula_filter(window_fused, formula_max, formula_only)
        return kept[:max_results] if max_results > 0 else kept

    # --- Merge: line results first, then novel window results ---
    merged = merge_line_and_window(line_fused, window_fused)

    kept, _hidden = apply_formula_filter(merged, formula_max, formula_only)
    return kept[:max_results] if max_results > 0 else kept
