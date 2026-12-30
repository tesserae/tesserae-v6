"""
Tesserae V6 - Result Cache
Caches search results for instant repeated queries
"""
import os
import json
import hashlib

from backend.score_bounds import UNBOUNDED_DEFAULT, SCORING_RULE
from datetime import datetime

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'cache')

def ensure_cache_dir():
    """Ensure cache directory exists"""
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)

def get_cache_key(source_id, target_id, language, settings):
    """Generate a unique cache key for a search configuration"""
    key_parts = {
        'source': source_id,
        'target': target_id,
        'language': language,
        'source_language': settings.get('source_language', language),
        'target_language': settings.get('target_language', language),
        'match_type': settings.get('match_type', 'lemma'),
        'min_matches': settings.get('min_matches', 2),
        'stoplist_mode': settings.get('stoplist_mode', 'auto'),
        'stoplist_size': settings.get('stoplist_size', 0),
        'max_distance': settings.get('max_distance', 999),
        'use_meter': settings.get('use_meter', False),
        'use_sound': settings.get('use_sound', False),
        'use_edit_distance': settings.get('use_edit_distance', False),
        'use_pos': settings.get('use_pos', False),
        'use_syntax': settings.get('use_syntax', False),
        'source_unit_type': settings.get('source_unit_type', 'line'),
        'target_unit_type': settings.get('target_unit_type', 'line'),
        'stoplist_basis': settings.get('stoplist_basis', 'source_target'),
        'bigram_boost': settings.get('bigram_boost', False),
        'unbounded_scoring': settings.get('unbounded_scoring', UNBOUNDED_DEFAULT),
        'custom_stopwords': settings.get('custom_stopwords', ''),
        'freq_basis': settings.get('freq_basis', 'corpus'),
        # Not a setting: the rule the scores were computed under. A changed
        # rule gives every search a new key, so no manual cache clear is
        # needed and none can be forgotten (backend/score_bounds.py).
        'scoring_rule': SCORING_RULE,
    }
    # Two matching rules changed on 2026-12-29 (coordination issue 42): Latin
    # synonyms are compared with u and v as one letter, which changes every
    # Latin result that has the dictionary or structure channel, and the
    # cross-language two-lemma gate defaults to penalty (off at Min Matches 1),
    # which changes every cross-language result. Each stamp joins only the
    # keys it changes, so Greek, English, Persian and the rest keep theirs.
    if language == 'la':
        key_parts['latin_synonym_rule'] = 'uv-2026-12-29'
    if key_parts['source_language'] != key_parts['target_language']:
        key_parts['cross_gate_rule'] = 'penalty-2026-12-29'
    # Advanced fusion knobs (channel weight overrides + on/off switches) are
    # only added to the key when actually supplied, so a default search keeps a
    # byte-identical key (and reuses existing cache entries), while each custom
    # configuration gets its own distinct cache entry instead of colliding with
    # the default or with a differently-configured custom search.
    if settings.get('channel_weights'):
        key_parts['channel_weights'] = settings['channel_weights']
    if settings.get('enabled_channels'):
        key_parts['enabled_channels'] = settings['enabled_channels']
    # The evaluation scorer (2026-10-17) ranks Greek-Latin pairs differently, and
    # under it the lemma gate has its own default. Added only when requested, so a
    # default search keeps its key.
    if settings.get('crosslingual_scorer', 'live') != 'live':
        key_parts['crosslingual_scorer'] = settings['crosslingual_scorer']
        key_parts['crosslingual_lemma_gate'] = settings.get('crosslingual_lemma_gate', 'off')
        key_parts['crosslingual_penalty_factor'] = settings.get('crosslingual_penalty_factor', 0.5)
        # The count always joins the key under the evaluation scorer: a result cached
        # before 2026-10-18 carries no count and was computed under 'pairs', so it must
        # never be served for a request that now defaults to 'words'. The lone-pair
        # option joins only when it is not the default.
        key_parts['crosslingual_dict_count'] = settings.get('crosslingual_dict_count', 'words')
        if settings.get('crosslingual_lone_pair', 'keep') != 'keep':
            key_parts['crosslingual_lone_pair'] = settings['crosslingual_lone_pair']
    # Only version caches that explicitly opt in.  Leaving this out preserves
    # cache keys for unrelated search implementations.
    if 'result_version' in settings:
        key_parts['result_version'] = settings['result_version']
    key_str = json.dumps(key_parts, sort_keys=True)
    return hashlib.md5(key_str.encode()).hexdigest()  # nosec B324

def get_cached_results(source_id, target_id, language, settings):
    """Retrieve cached results if they exist"""
    ensure_cache_dir()
    cache_key = get_cache_key(source_id, target_id, language, settings)
    cache_file = os.path.join(CACHE_DIR, f"{cache_key}.json")
    
    if os.path.exists(cache_file):
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cached = json.load(f)
                return cached.get('results'), cached.get('metadata')
        except (json.JSONDecodeError, IOError):
            return None, None
    return None, None

def save_cached_results(source_id, target_id, language, settings, results, metadata):
    """Save search results to cache"""
    ensure_cache_dir()
    cache_key = get_cache_key(source_id, target_id, language, settings)
    cache_file = os.path.join(CACHE_DIR, f"{cache_key}.json")
    
    cache_data = {
        'results': results,
        'metadata': metadata,
        'cached_at': datetime.now().isoformat(),
        'source': source_id,
        'target': target_id,
        'language': language,
        'settings': settings
    }
    
    try:
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f)
        return True
    except IOError:
        return False

def clear_cache():
    """Clear all cached results"""
    ensure_cache_dir()
    count = 0
    for f in os.listdir(CACHE_DIR):
        if f.endswith('.json'):
            os.remove(os.path.join(CACHE_DIR, f))
            count += 1
    return count

def clear_cache_for_language(language):
    """Clear cached results for a specific language"""
    ensure_cache_dir()
    count = 0
    for f in os.listdir(CACHE_DIR):
        if f.endswith('.json'):
            cache_file = os.path.join(CACHE_DIR, f)
            try:
                with open(cache_file, 'r', encoding='utf-8') as cf:
                    cached = json.load(cf)
                    if cached.get('language') == language:
                        os.remove(cache_file)
                        count += 1
            except (json.JSONDecodeError, IOError):
                pass
    return count

def get_cache_stats():
    """Get cache statistics"""
    ensure_cache_dir()
    files = [f for f in os.listdir(CACHE_DIR) if f.endswith('.json')]
    total_size = sum(os.path.getsize(os.path.join(CACHE_DIR, f)) for f in files)
    return {
        'cached_searches': len(files),
        'total_size_mb': round(total_size / (1024 * 1024), 2)
    }
