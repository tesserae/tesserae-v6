"""The Coptic search described in the submitted Coptic text-reuse article is pinned here.

The article was submitted on 25 November 2026 (tag coptic-article-submission). Every
figure in it was produced by the biblical_coptic profile with the weights below, the
quotation channel's minimum run of three tokens and its score of run length divided by
five. These tests fail if any of that moves, so that later work on the Coptic search
cannot change the published search unnoticed. Experimental Coptic search lives in the
development checkout or under a new profile name; this profile and the default Coptic
search on the site do not change without the project owner's word (work-list rule of
15 December 2026).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DEPLOYMENT_ENV', 'dev')

from backend.fusion import WEIGHT_PROFILES, get_weight_profile  # noqa: E402
from backend.matcher import Matcher  # noqa: E402
from backend.scorer import Scorer  # noqa: E402

# The weights of the biblical_coptic profile as submitted, to three decimals.
SUBMITTED_WEIGHTS = {
    'edit_distance': 0.795,
    'sound': 24.277,
    'exact': 0.698,
    'lemma': 0.320,
    'dictionary': 0.123,
    'semantic': 11.216,
    'rare_word': 0.550,
    'syntax': 0.102,
    'syntax_structural': 0.081,
    'lemma_min1': 0.088,
    'quotation': 35.052,
}

QUOTATION_MIN_RUN = 3


def test_biblical_coptic_weights_are_as_submitted():
    profile = WEIGHT_PROFILES['biblical_coptic']
    for channel, expected in SUBMITTED_WEIGHTS.items():
        assert channel in profile, channel
        assert round(profile[channel], 3) == expected, (channel, profile[channel], expected)


def test_no_other_weighted_channel_in_the_profile():
    """A channel added to the profile with a nonzero weight would change the search."""
    profile = WEIGHT_PROFILES['biblical_coptic']
    extra = {ch: w for ch, w in profile.items() if ch not in SUBMITTED_WEIGHTS and w != 0.0}
    assert extra == {}, extra


def test_default_coptic_search_uses_the_profile():
    assert get_weight_profile(language='cop') == WEIGHT_PROFILES['biblical_coptic']


def _unit(index, tokens):
    return {'ref': '1.%d' % (index + 1), 'text': ' '.join(tokens), 'tokens': list(tokens),
            'words': list(tokens), 'lemmas': [], 'index': index, 'line_number': index + 1}


def test_quotation_minimum_is_three_tokens():
    """Two shared tokens in a row give no quotation match, three do, at the default settings."""
    matcher = Matcher()
    source = [_unit(0, ['a1', 'b2', 'x3', 'y4'])]
    two = [_unit(0, ['a1', 'b2', 'z9', 'q8'])]
    three = [_unit(0, ['a1', 'b2', 'x3', 'q8'])]
    assert matcher.find_quotation_matches(source, two, {})[0] == []
    found, _ = matcher.find_quotation_matches(source, three, {})
    assert len(found) == 1
    assert found[0]['run_length'] == QUOTATION_MIN_RUN
    assert found[0]['match_basis'] == 'quotation'


def test_quotation_score_is_run_length_over_five():
    """The matcher's raw score and the scorer's final score are both the run length divided by five."""
    matcher = Matcher()
    scorer = Scorer()
    for n in (3, 5, 8):
        tokens = ['t%d' % i for i in range(n)]
        source = [_unit(0, tokens + ['end1'])]
        target = [_unit(0, ['start0'] + tokens)]
        found, _ = matcher.find_quotation_matches(source, target, {})
        assert len(found) == 1, n
        assert found[0]['run_length'] == n
        assert found[0]['quotation_score'] == n / 5.0
        scored = scorer.score_matches(found, source, target, {})
        assert len(scored) == 1, n
        assert scored[0]['match_basis'] == 'quotation'
        assert scored[0]['overall_score'] == n / 5.0
        assert scored[0]['quotation_run_length'] == n
