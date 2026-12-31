import React, { useEffect, useState } from 'react';
import { fetchFusionDefaultWeights } from '../../utils/api';

// Plain-English labels for the fusion channels shown in the Advanced weights
// panel. Which rows actually render is driven by the per-language defaults from
// /api/fusion-default-weights (see the filter in the render), so a channel that
// doesn't apply to the current language isn't shown. Two channels are handled
// by the backend and never appear here: `quotation` (managed by the Coptic
// biblical profile) and `syntax_structural` ("Structure"), a gated sub-channel
// that runs together with Syntax and isn't separately tunable.
// The table itself lives in utils/channels.js, shared with the findings block
// above the results assistant, so the two panels use one vocabulary.
import { CHANNEL_LABELS, channelDescription, channelLabel } from '../../utils/channels';

const SearchSettings = ({ settings, setSettings, showAdvanced, setShowAdvanced, language = 'la' }) => {
  const stopwordExamples = {
    la: 'pietas not pietate, bellum not bello',
    grc: 'λόγος not λόγον, θεός not θεῷ',
    en: 'king not kings, speak not speaking',
    cop: 'use lemmatized (sub-word) dictionary forms, not inflected forms'
  };

  // Advanced channel-weights panel state.
  const [showChannelWeights, setShowChannelWeights] = useState(false);
  // One line under each channel saying what it matches (owner, 2026-10-16:
  // a link to Help, or tooltips, to explain the channels; the hover text
  // alone was easy to miss).
  const [showChannelNotes, setShowChannelNotes] = useState(false);
  const openChannelsHelp = () => {
    window.dispatchEvent(new CustomEvent('tesserae:open-help', { detail: { section: 'results', anchor: 'channels' } }));
  };
  const [defaultWeights, setDefaultWeights] = useState(null);
  const [weightRange, setWeightRange] = useState({ min: 0, max: 20 });

  // Fetch the tuned defaults for the active language so the inputs pre-fill
  // with them (and so "Reset to defaults" knows what to restore).
  useEffect(() => {
    if (settings.match_type !== 'fusion') return;
    let cancelled = false;
    fetchFusionDefaultWeights(language)
      .then((d) => {
        if (cancelled) return;
        setDefaultWeights(d.weights || {});
        setWeightRange({ min: d.min ?? 0, max: d.max ?? 20 });
      })
      .catch(() => { /* non-fatal: panel just won't pre-fill */ });
    return () => { cancelled = true; };
  }, [language, settings.match_type]);

  const channelWeights = settings.channel_weights || {};
  const overrideCount = Object.keys(channelWeights).length;

  // On/off switches. settings.disabled_channels holds the channels the user
  // turned OFF (empty => every channel runs, the default). We store the OFF
  // list rather than the ON list so a search with nothing disabled sends no
  // restriction and behaves byte-identically to today.
  const disabledChannels = settings.disabled_channels || [];
  const disabledSet = new Set(disabledChannels);
  const disabledCount = disabledChannels.length;
  const isChannelOn = (ch) => !disabledSet.has(ch);

  const toggleChannel = (ch) => {
    setSettings((prev) => {
      const current = new Set(prev.disabled_channels || []);
      if (current.has(ch)) {
        current.delete(ch);  // turn back ON
      } else {
        current.add(ch);     // turn OFF
      }
      return { ...prev, disabled_channels: Array.from(current) };
    });
  };

  // Displayed value: user override if set, otherwise the language default.
  const weightValue = (ch) => {
    if (channelWeights[ch] !== undefined) return channelWeights[ch];
    if (defaultWeights && defaultWeights[ch] !== undefined) return defaultWeights[ch];
    return '';
  };

  const setChannelWeight = (ch, raw) => {
    setSettings((prev) => {
      const next = { ...(prev.channel_weights || {}) };
      if (raw === '' || raw === null || raw === undefined) {
        // Empty input clears the override for this channel (back to default).
        delete next[ch];
      } else {
        let num = parseFloat(raw);
        if (Number.isNaN(num)) return prev;
        num = Math.max(weightRange.min, Math.min(weightRange.max, num));
        next[ch] = num;
      }
      return { ...prev, channel_weights: next };
    });
  };

  // Reset restores BOTH the weights (back to tuned defaults) and the on/off
  // state (all channels on).
  const resetChannelWeights = () => {
    setSettings((prev) => ({ ...prev, channel_weights: {}, disabled_channels: [] }));
  };
  const isDirty = overrideCount > 0 || disabledCount > 0;

  // Formula filter: hide or isolate parallels whose shared words recur across
  // many works (set phrases like a biblical narrative formula). Derived from
  // two settings fields (formula_max, formula_only) rather than its own
  // tri-state field, so "no filtering" is just formula_max === null/undefined
  // — the same shape the backend reads.
  const formulaMax = settings.formula_max ?? null;
  const formulaOnly = !!settings.formula_only;
  const formulaMode = formulaMax == null ? 'all' : (formulaOnly ? 'only' : 'hide');
  const setFormulaMode = (mode) => {
    setSettings(prev => {
      if (mode === 'all') return { ...prev, formula_max: null, formula_only: false };
      const threshold = prev.formula_max ?? 5;
      return { ...prev, formula_max: threshold, formula_only: mode === 'only' };
    });
  };
  const setFormulaThreshold = (raw) => {
    const val = raw.replace(/[^0-9]/g, '');
    setSettings(prev => ({ ...prev, formula_max: val === '' ? '' : Math.max(1, parseInt(val)) }));
  };

  const handleChange = (key, value) => {
    const updates = { [key]: value };
    
    // Auto-set stoplist defaults when match type changes
    if (key === 'match_type') {
      if ((value === 'edit_distance' || value === 'sound') && settings.stoplist_size === 0) {
        updates.stoplist_size = 200;
      } else if (value === 'exact' && settings.stoplist_size === 0) {
        updates.stoplist_size = 100;
      }
    }
    
    setSettings(prev => ({ ...prev, ...updates }));
  };

  useEffect(() => {
    // Reset freq_basis to 'corpus' if it is currently 'meter' and language is not Latin
    if (language !== 'la' && settings.freq_basis === 'meter') {
      handleChange('freq_basis', 'corpus');
    }
  }, [language, settings.freq_basis]);

  return (
    <div className="bg-gray-50 rounded-lg p-4">
      <div className="flex justify-between items-center mb-3">
        <h4 className="font-medium text-gray-900">Search Settings</h4>
        <button
          onClick={() => setShowAdvanced(!showAdvanced)}
          className="text-sm text-red-600 hover:text-red-800"
        >
          {showAdvanced ? 'Hide Advanced' : 'Show Advanced'}
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Search Method
          </label>
          <p className="w-full border rounded px-2 py-2 text-base sm:text-sm bg-gray-50 text-gray-800">
            Fusion — all channels
          </p>
          {settings.match_type === 'fusion' && (
            <p className="text-xs text-gray-500 mt-1">
              Runs all eleven channels with weighted scoring. A comparison of two long works runs in parts
              and takes a few minutes the first time, with progress shown. Repeat searches are instant.
            </p>
          )}
        </div>

        {settings.match_type !== 'fusion' && (
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Minimum Matches
          </label>
          <input
            type="text"
            inputMode="numeric"
            pattern="[0-9]*"
            value={settings.min_matches}
            onChange={(e) => {
              const val = e.target.value.replace(/[^0-9]/g, '');
              handleChange('min_matches', val === '' ? '' : Math.min(10, Math.max(1, parseInt(val))));
            }}
            onBlur={(e) => {
              if (settings.min_matches === '' || settings.min_matches < 1) {
                handleChange('min_matches', 2);
              }
            }}
            className="w-full border rounded px-2 py-2 text-base sm:text-sm"
          />
        </div>
        )}
      </div>

      {showAdvanced && (
        <div className="mt-4 pt-4 border-t grid grid-cols-1 sm:grid-cols-2 gap-4">
          {settings.match_type !== 'fusion' && (
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Stoplist Basis
            </label>
            <select
              value={settings.stoplist_basis}
              onChange={(e) => handleChange('stoplist_basis', e.target.value)}
              className="w-full border rounded px-2 py-2 text-base sm:text-sm"
            >
              <option value="source_target">Source + Target</option>
              <option value="source">Source Only</option>
              <option value="target">Target Only</option>
              <option value="corpus">Full Corpus</option>
            </select>
          </div>
          )}

          {settings.match_type !== 'fusion' && (
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Stoplist Size
            </label>
            <input
              type="text"
              inputMode="numeric"
              value={settings.stoplist_size === 0 ? 'Default' : settings.stoplist_size}
              onChange={(e) => {
                const val = e.target.value.replace(/[^0-9]/g, '');
                if (val === '' || e.target.value.toLowerCase() === 'default') {
                  handleChange('stoplist_size', 0);
                } else {
                  handleChange('stoplist_size', Math.min(500, parseInt(val)));
                }
              }}
              onBlur={() => {
                if (settings.stoplist_size === '' || settings.stoplist_size === 'Default') {
                  handleChange('stoplist_size', 0);
                }
              }}
              onFocus={(e) => {
                if (settings.stoplist_size === 0) {
                  e.target.select();
                }
              }}
              placeholder="Default"
              className="w-full border rounded px-2 py-2 text-base sm:text-sm"
            />
            <p className="text-xs text-gray-500 mt-1">Default = curated list + high-frequency words</p>
          </div>
          )}

          {settings.match_type === 'fusion' && (
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Frequency Baseline
            </label>
            <select
              value={
                // Reset 'meter' to 'corpus' if not on Latin (meter is Latin-only)
                (settings.freq_basis === 'meter' && language !== 'la')
                  ? 'corpus'
                  : (settings.freq_basis || 'corpus')
              }
              onChange={(e) => handleChange('freq_basis', e.target.value)}
              className="w-full border rounded px-2 py-2 text-base sm:text-sm"
            >
              <option value="corpus">Full corpus</option>
              {language === 'la' && <option value="meter">Same meter</option>}
              <option value="text_pair">Text pair only</option>
            </select>
            <p className="text-xs text-gray-500 mt-1">
              {settings.freq_basis === 'meter'
                ? 'IDF computed from texts in the same meter (e.g., hexameter only). Falls back to full corpus if texts differ in meter.'
                : settings.freq_basis === 'text_pair'
                ? 'IDF computed only from the two compared texts (source and target).'
                : 'IDF computed from all texts in the corpus (default).'}
            </p>
          </div>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Source Unit Type
            </label>
            <select
              value={settings.source_unit_type}
              onChange={(e) => handleChange('source_unit_type', e.target.value)}
              className="w-full border rounded px-2 py-2 text-base sm:text-sm"
            >
              <option value="line">Line</option>
              <option value="phrase">Phrase</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Target Unit Type
            </label>
            <select
              value={settings.target_unit_type}
              onChange={(e) => handleChange('target_unit_type', e.target.value)}
              className="w-full border rounded px-2 py-2 text-base sm:text-sm"
            >
              <option value="line">Line</option>
              <option value="phrase">Phrase</option>
            </select>
          </div>

          {settings.match_type !== 'fusion' && (
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Max Distance (words)
            </label>
            <input
              type="text"
              inputMode="numeric"
              pattern="[0-9]*"
              value={settings.max_distance}
              onChange={(e) => {
                const val = e.target.value.replace(/[^0-9]/g, '');
                handleChange('max_distance', val === '' ? '' : Math.min(999, Math.max(1, parseInt(val))));
              }}
              onBlur={() => {
                if (settings.max_distance === '' || settings.max_distance < 1) handleChange('max_distance', 999);
              }}
              className="w-full border rounded px-2 py-2 text-base sm:text-sm"
            />
          </div>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Max Results (0 = unlimited)
            </label>
            <input
              type="number"
              min="0"
              value={settings.max_results}
              onChange={(e) => handleChange('max_results', parseInt(e.target.value) || 0)}
              className="w-full border rounded px-2 py-2 text-base sm:text-sm"
            />
          </div>

          {settings.match_type !== 'fusion' && (
          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Custom Stopwords (comma-separated)
            </label>
            <input
              type="text"
              value={settings.custom_stopwords}
              onChange={(e) => handleChange('custom_stopwords', e.target.value)}
              className="w-full border rounded px-2 py-2 text-base sm:text-sm"
            />
            <p className="text-xs text-gray-500 mt-1">Use dictionary forms (lemmata): {stopwordExamples[language] || stopwordExamples.la}</p>
          </div>
          )}

          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Formulas
            </label>
            <p className="text-xs text-gray-500 mb-2">
              A result's shared words can recur across many works (a set phrase, like a Hebrew
              narrative formula) rather than mark a one-off echo. Formula counts show how many
              works in the corpus share a result's shared wording.
            </p>
            <div className="flex flex-col gap-1.5">
              <label className="flex items-center gap-2 text-sm text-gray-700">
                <input type="radio" name="formula_mode" checked={formulaMode === 'all'}
                  onChange={() => setFormulaMode('all')}
                  className="border-gray-300" />
                Show all (default)
              </label>
              <label className="flex items-center gap-2 text-sm text-gray-700">
                <input type="radio" name="formula_mode" checked={formulaMode === 'hide'}
                  onChange={() => setFormulaMode('hide')}
                  className="border-gray-300" />
                <span>Hide formulas that recur in more than</span>
                <input
                  type="text"
                  inputMode="numeric"
                  pattern="[0-9]*"
                  disabled={formulaMode !== 'hide'}
                  value={formulaMode === 'hide' ? (formulaMax ?? '') : ''}
                  onChange={(e) => setFormulaThreshold(e.target.value)}
                  onBlur={() => { if (formulaMode === 'hide' && (formulaMax === '' || !formulaMax)) setFormulaThreshold('5'); }}
                  onFocus={() => { if (formulaMode !== 'hide') setFormulaMode('hide'); }}
                  className={`w-16 border rounded px-2 py-1 text-sm text-center ${formulaMode !== 'hide' ? 'bg-gray-100 text-gray-400' : ''}`}
                />
                <span>works</span>
              </label>
              <label className="flex items-center gap-2 text-sm text-gray-700">
                <input type="radio" name="formula_mode" checked={formulaMode === 'only'}
                  onChange={() => setFormulaMode('only')}
                  className="border-gray-300" />
                <span>Show only formulas (</span>
                <input
                  type="text"
                  inputMode="numeric"
                  pattern="[0-9]*"
                  disabled={formulaMode !== 'only'}
                  value={formulaMode === 'only' ? (formulaMax ?? '') : ''}
                  onChange={(e) => setFormulaThreshold(e.target.value)}
                  onBlur={() => { if (formulaMode === 'only' && (formulaMax === '' || !formulaMax)) setFormulaThreshold('5'); }}
                  onFocus={() => { if (formulaMode !== 'only') setFormulaMode('only'); }}
                  className={`w-16 border rounded px-2 py-1 text-sm text-center ${formulaMode !== 'only' ? 'bg-gray-100 text-gray-400' : ''}`}
                />
                <span>or more works)</span>
              </label>
            </div>
          </div>

          <div className="sm:col-span-2 pt-2 border-t">
            <p className="text-xs text-gray-500 mb-2">{settings.match_type === 'fusion' ? 'Fusion score boosting:' : 'Score boosting and matching features:'}</p>
            <div className="flex flex-wrap gap-4">
              {settings.match_type !== 'fusion' && (
              <label className="flex items-center gap-2 text-sm text-gray-700">
                <input type="checkbox" checked={settings.bigram_boost || false}
                  onChange={(e) => handleChange('bigram_boost', e.target.checked)}
                  className="rounded border-gray-300" />
                <span>Bigram frequency boost</span>
                <span className="text-xs text-gray-500">(rare word pairs)</span>
              </label>
              )}
              {settings.match_type !== 'fusion' && (
              <label className="flex items-center gap-2 text-sm text-gray-700">
                <input type="checkbox" checked={settings.use_pos || false}
                  onChange={(e) => handleChange('use_pos', e.target.checked)}
                  className="rounded border-gray-300" />
                Part-of-speech filtering
              </label>
              )}
              {language === 'la' && (
              <label className="flex items-center gap-2 text-sm text-gray-700">
                <input type="checkbox" checked={settings.use_meter || false}
                  onChange={(e) => handleChange('use_meter', e.target.checked)}
                  className="rounded border-gray-300" />
                Metrical patterns
              </label>
              )}
              {settings.match_type !== 'fusion' && (
              <label className="flex items-center gap-2 text-sm text-gray-700 group relative">
                <input type="checkbox" checked={settings.use_syntax || false}
                  onChange={(e) => handleChange('use_syntax', e.target.checked)}
                  className="rounded border-gray-300" />
                <span>Syntax matching <span className="text-gray-500 text-xs">(limited texts)</span></span>
                <span className="invisible group-hover:visible absolute left-0 top-6 z-10 bg-gray-800 text-white text-xs rounded px-2 py-1 whitespace-nowrap">
                  See User Guide for list of texts with syntax data
                </span>
              </label>
              )}
            </div>
            {settings.match_type !== 'fusion' && (
            <p className="text-xs text-gray-500 mt-1">Note: Some features require pre-computed linguistic annotations for selected texts.</p>
            )}
          </div>

          {settings.match_type === 'fusion' && (
          <div className="sm:col-span-2 pt-2 border-t">
            <button
              type="button"
              onClick={() => setShowChannelWeights((v) => !v)}
              className="flex items-center gap-1 text-sm font-medium text-gray-700 hover:text-gray-900"
            >
              <span className="text-xs">{showChannelWeights ? '▼' : '▶'}</span>
              Channels and weights (advanced)
              {disabledCount > 0 && (
                <span className="ml-1 text-xs text-red-600">({disabledCount} off)</span>
              )}
              {overrideCount > 0 && (
                <span className="ml-1 text-xs text-red-600">({overrideCount} custom)</span>
              )}
            </button>

            {showChannelWeights && (
            <div className="mt-3">
              <p className="text-xs text-gray-500 mb-2">
                The defaults are tuned, and custom settings can reduce recall. Uncheck a channel to
                turn it off, so it does not run at all. Each channel that stays on contributes to a
                match's score in proportion to its weight (range {weightRange.min} to {weightRange.max}).
                Leave a weight at its default to keep it unchanged.
              </p>
              <p className="text-xs mb-3 flex flex-wrap gap-x-4 gap-y-1">
                {/* Order and wording set by the owner (2026-10-16): the
                    explanations first, then Help. */}
                <button type="button" onClick={() => setShowChannelNotes((v) => !v)} className="text-red-700 hover:underline" aria-expanded={showChannelNotes} data-testid="channels-notes-toggle">
                  {showChannelNotes ? 'Hide channel explanations' : 'Channel explanations'}
                </button>
                <button type="button" onClick={openChannelsHelp} className="text-red-700 hover:underline" data-testid="channels-help-link">
                  More in Help
                </button>
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-3">
                {CHANNEL_LABELS.filter(([ch]) => !defaultWeights || defaultWeights[ch] !== undefined).map(([ch, label]) => {
                  const on = isChannelOn(ch);
                  return (
                  <div key={ch} className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={on}
                      onChange={() => toggleChannel(ch)}
                      aria-label={`Enable ${label} channel`}
                      className="h-4 w-4 flex-shrink-0"
                    />
                    <div className="flex-1 min-w-0">
                      <label
                        className={`block text-xs font-medium truncate ${on ? 'text-gray-700' : 'text-gray-500 line-through'}`}
                        title={channelDescription(ch) || label}
                      >
                        {label}
                        {on && channelWeights[ch] !== undefined && (
                          <span className="text-red-600"> *</span>
                        )}
                      </label>
                      {showChannelNotes && channelDescription(ch) && (
                        <p className="text-[11px] leading-snug text-gray-500" data-testid={`channel-note-${ch}`}>{channelDescription(ch)}</p>
                      )}
                    </div>
                    <input
                      type="number"
                      min={weightRange.min}
                      max={weightRange.max}
                      step="0.1"
                      value={weightValue(ch)}
                      onChange={(e) => setChannelWeight(ch, e.target.value)}
                      disabled={!on}
                      title={on ? undefined : 'Turn this channel on to set its weight'}
                      className={`w-20 border rounded px-2 py-1.5 text-sm ${on ? '' : 'bg-gray-100 text-gray-500 cursor-not-allowed'}`}
                    />
                  </div>
                  );
                })}
              </div>
              {showChannelNotes && (
                // Two parts of the search have no weight box (owner's word of
                // 30 December 2026, coordination issue 46): the structural
                // syntax path, which runs with Syntax, and the adjustment for
                // surrounding passages, which runs after the channels.
                <div className="mt-3 text-[11px] leading-snug text-gray-500 space-y-1" data-testid="channels-without-weights">
                  <p data-testid="channel-note-syntax_structural">
                    <span className="font-medium text-gray-700">{channelLabel('syntax_structural')}</span> runs with Syntax where the language has grammatical parses, and has no box of its own. {channelDescription('syntax_structural')}
                  </p>
                  <p data-testid="channel-note-context">
                    <span className="font-medium text-gray-700">{channelLabel('context')}</span> is an adjustment after the channels are combined, raising a pair's score by up to 15 percent when the surrounding passages are alike, and cannot be turned off. {channelDescription('context')}
                  </p>
                </div>
              )}
              <div className="mt-3 flex items-center gap-3">
                <button
                  type="button"
                  onClick={resetChannelWeights}
                  disabled={!isDirty}
                  className="text-sm text-red-600 hover:text-red-800 disabled:text-gray-300 disabled:cursor-not-allowed"
                >
                  Reset to defaults
                </button>
                {isDirty && (
                  <span className="text-xs text-gray-500">
                    {disabledCount > 0 && `${disabledCount} off`}
                    {disabledCount > 0 && overrideCount > 0 && ', '}
                    {overrideCount > 0 && `${overrideCount} reweighted`}
                  </span>
                )}
              </div>
            </div>
            )}
          </div>
          )}
        </div>
      )}
    </div>
  );
};

export default SearchSettings;
