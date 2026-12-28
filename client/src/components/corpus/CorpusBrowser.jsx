import { useState, useEffect, useMemo } from 'react';
import useCollections from '../../hooks/useCollections';
import useDocumentsTrial from '../../hooks/useDocumentsTrial';
import { LoadingSpinner } from '../common';
import { baseWorkId, coverageCounts, fetchCoveredWorks } from '../../utils/passageCoverage';
import { languageName } from '../../utils/languageNames';
import { ERA_ORDER_BY_LANG, eraRank } from '../../utils/eras';
import DocumentsBrowser from './DocumentsBrowser';
import { fetchLanguages, getJson, fetchTranslationIndex, fetchTextDescriptions, fetchStats } from '../../utils/api';

// Languages the corpus tabs offer, read from the URL's `language` param so
// a link (Help, Theme Search) can land here already on the right tab.
// Order matches the rest of the site: Latin, Greek, English, then the
// others in the order they were added (Hebrew 2026-09-21, before Coptic
// per the Reader's LANG_ORDER and Theme Search's LANG_CHOICES).
const VALID_LANGUAGES = ['la', 'grc', 'en', 'he', 'cop'];

export default function CorpusBrowser() {
  // A link can open this page with the Theme Search filter already on and a
  // language chosen (`/corpus?theme=1&language=la`), so Help and Theme
  // Search can point straight at "the list" instead of describing where to
  // find the checkbox (2026-09-18: the separate list was not visible).
  const [language, setLanguage] = useState(() => {
    const lang = new URLSearchParams(window.location.search).get('language');
    return VALID_LANGUAGES.includes(lang) ? lang : 'la';
  });
  const [corpus, setCorpus] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchFilter, setSearchFilter] = useState('');
  const [selectedEra, setSelectedEra] = useState('all');
  // Alphabetical by default (2026-08-30): finding a known author is the
  // common case, and era order buries the back half of the alphabet.
  const [sortOrder, setSortOrder] = useState('alphabetical');
  const [expandedAuthors, setExpandedAuthors] = useState(new Set());
  const [translated, setTranslated] = useState({});
  // Base work ids with passage windows, for the Theme Search badge. A work
  // missing from this set has no passage windows and never appears in Theme
  // Search or Similar Passages.
  const [coveredWorks, setCoveredWorks] = useState(new Set());
  // Show only the works Theme Search covers (a list on demand). `theme=1`
  // in the URL turns this on at load.
  const [coveredOnly, setCoveredOnly] = useState(() => (
    new URLSearchParams(window.location.search).get('theme') === '1'
  ));
  // Confirms a copied covered-works list on the button itself, briefly.
  const [listCopied, setListCopied] = useState(false);
  // Orientation blurbs (data/text_descriptions.json), and which rows have
  // theirs open. Not every work has one; the ⓘ only shows where one exists.
  const [descriptions, setDescriptions] = useState({});
  const [openDescs, setOpenDescs] = useState(new Set());
  const [stats, setStats] = useState(null);
  const [selectedSource, setSelectedSource] = useState(null);
  const [selectedTarget, setSelectedTarget] = useState(null);

  // Documents section (inscriptions, papyri), behind the documents trial:
  // ?documents=1 switches it on and remembers that for the rest of the
  // visit (same pattern LineSearch.jsx uses for its own documents control),
  // and the tab only appears once /api/languages also confirms the server
  // has TESSERAE_DOCUMENTS=1 set.
  const documentsTrial = useDocumentsTrial();
  const [documentsEnabled, setDocumentsEnabled] = useState(false);
  // The Archaeological profile opens Browse on the documents; a ?view=
  // link always wins.
  const { layout: collectionsLayout } = useCollections();
  const [activeView, setActiveView] = useState(() => (
    new URLSearchParams(window.location.search).get('view') === 'documents'
      || (collectionsLayout.browseView === 'documents' && documentsTrial)
      ? 'documents' : 'language'
  ));

  // Every language the site knows; the served subset comes from
  // /api/languages (a preview serves a few), and the page opens on the first
  // served one. The fixed four-entry list opened a Persian-only preview on
  // Latin, whose "not served" reply is not a list, and the page went blank.
  const ALL_LANGUAGE_TABS = [
    { code: 'la', label: 'Latin' },
    { code: 'grc', label: 'Greek' },
    { code: 'en', label: 'English' },
    { code: 'he', label: 'Hebrew' },
    { code: 'cop', label: 'Coptic' },
    { code: 'fa', label: 'Persian' },
    { code: 'ur', label: 'Urdu' },
    { code: 'ar', label: 'Arabic' }
  ];
  const [languageTabs, setLanguageTabs] = useState(ALL_LANGUAGE_TABS);
  useEffect(() => {
    fetchLanguages().then(data => {
      const codes = (data.languages || []).map(l => l.code);
      const served = ALL_LANGUAGE_TABS.filter(t => codes.includes(t.code));
      if (served.length) {
        setLanguageTabs(served);
        if (!codes.includes(language)) setLanguage(served[0].code);
      }
      setDocumentsEnabled(documentsTrial && !!data.documents_enabled);
    }).catch(() => {});
  }, []);

  // The era filter's id for a label is the same lowercase/underscore form
  // `normalizeEra` (below) derives from a work's raw `era` field, so the
  // dropdown always lines up with what a work can actually be tagged with.
  const eraId = (label) => label.toLowerCase().replace(/\s+/g, '_');

  // Era options for the filter dropdown, per language. This used to be a
  // second, hand-written era table that had drifted from `utils/eras.js`
  // (English's "18th Century" here didn't match any work, which is tagged
  // "Neoclassical" or "Augustan" by the backend; Hebrew had no entry at
  // all). Reading from the one shared table means the dropdown can't go
  // stale like that again (code review 2026-09-21, finding 4).
  const eras = [
    { id: 'all', label: 'All Eras' },
    ...(ERA_ORDER_BY_LANG[language] || ERA_ORDER_BY_LANG.la).map((label) => ({
      id: eraId(label),
      label,
    })),
  ];

  const formatEraLabel = (era) => {
    if (!era || era === 'unknown') return '';
    return era.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
  };

  useEffect(() => {
    loadCorpus();
  }, [language]);

  useEffect(() => {
    loadStats();
  }, []);

  const loadCorpus = async () => {
    setLoading(true);
    setExpandedAuthors(new Set());
    let loadedCorpus = [];
    try {
      const data = await getJson(`/api/texts?language=${language}`);
      loadedCorpus = data || [];
      setCorpus(loadedCorpus);
    } catch (err) {
      console.error('Failed to load corpus:', err);
    }
    setLoading(false);
    // Which of these works have aligned English, for the EN badges. A
    // failure here only costs the badges, so it stays silent.
    try {
      const td = await fetchTranslationIndex(language);
      setTranslated(td?.works || {});
    } catch {
      setTranslated({});
    }
    // Which of these works have passage windows, for the Theme Search
    // badge. Right after a deploy reload this can come back slow, empty,
    // or failed while the passage index is still loading on this worker;
    // fetchCoveredWorks retries at +3s and +10s before giving up, so the
    // count line below doesn't have to trust a first answer of zero.
    const covered = await fetchCoveredWorks(language, loadedCorpus.length > 0);
    setCoveredWorks(new Set(covered));
    // Orientation blurbs; a failure only costs the ⓘ buttons.
    setOpenDescs(new Set());
    try {
      const dd = await fetchTextDescriptions(language);
      setDescriptions(dd?.descriptions || {});
    } catch {
      setDescriptions({});
    }
  };

  const translationOf = (id) => translated[baseWorkId(id)];

  const descriptionOf = (id) => descriptions[baseWorkId(id)];

  const isCovered = (id) => coveredWorks.has(baseWorkId(id));

  const toggleDesc = (id) => setOpenDescs((prev) => {
    const next = new Set(prev);
    if (next.has(id)) next.delete(id); else next.add(id);
    return next;
  });

  const loadStats = async () => {
    try {
      const data = await fetchStats();
      setStats(data);
    } catch (err) {
      console.error('Failed to load stats:', err);
    }
  };

  // Distinct works (part files collapsed) in the current language, and how
  // many of those are covered by Theme Search, for the count line under the
  // corpus heading. Same helper Theme Search's own count uses (see
  // utils/passageCoverage), so the two numbers can't drift apart.
  const coverageCount = useMemo(() => coverageCounts(corpus, coveredWorks), [corpus, coveredWorks]);

  const groupedByAuthor = useMemo(() => {
    const groups = {};
    corpus.forEach(text => {
      const author = text.author || 'Unknown';
      if (!groups[author]) {
        groups[author] = {
          author,
          author_key: text.author_key,
          era: text.era || 'unknown',
          year: text.year,
          texts: []
        };
      }
      groups[author].texts.push(text);
    });
    return Object.values(groups);
  }, [corpus]);

  const sortedAuthors = useMemo(() => {
    const sorted = [...groupedByAuthor];
    if (sortOrder === 'alphabetical') {
      return sorted.sort((a, b) => a.author.localeCompare(b.author));
    } else {
      return sorted.sort((a, b) => {
        // The rank comes from the one shared table in utils/eras.js, which
        // holds the era LABELS the backend sends ('Early Imperial'). This
        // used to be a second copy written in snake_case, so nothing ever
        // matched and the era step did nothing.
        const eraA = eraRank(language, a.era);
        const eraB = eraRank(language, b.era);
        if (eraA !== eraB) return eraA - eraB;
        // Within same era, sort by year (earliest first), then alphabetically
        const yearA = a.year ?? 9999;
        const yearB = b.year ?? 9999;
        if (yearA !== yearB) return yearA - yearB;
        return a.author.localeCompare(b.author);
      });
    }
  }, [groupedByAuthor, sortOrder, language]);

  const normalizeEra = (era) => {
    if (!era) return 'unknown';
    return era.toLowerCase().replace(/\s+/g, '_');
  };

  const filteredAuthors = useMemo(() => {
    const groups = coveredOnly
      ? sortedAuthors
          .map((group) => ({ ...group, texts: group.texts.filter((t) => isCovered(t.id)) }))
          .filter((group) => group.texts.length > 0)
      : sortedAuthors;
    return groups.filter(group => {
      const matchesSearch = !searchFilter || 
        group.author.toLowerCase().includes(searchFilter.toLowerCase()) ||
        group.texts.some(t => t.title?.toLowerCase().includes(searchFilter.toLowerCase()));
      const matchesEra = selectedEra === 'all' || normalizeEra(group.era) === selectedEra;
      return matchesSearch && matchesEra;
    });
  }, [sortedAuthors, searchFilter, selectedEra, coveredOnly, coveredWorks]);

  // Plain text lines (author, title) for the covered works currently on
  // screen, so the filtered list can leave the page as more than a checkbox
  // — Copy list and Download list below use this.
  const coveredListText = useMemo(() => (
    coveredOnly
      ? filteredAuthors
          .flatMap((group) => group.texts.map((t) => `${group.author}, ${t.title}`))
          .join('\n')
      : ''
  ), [coveredOnly, filteredAuthors]);

  const copyCoveredList = () => {
    if (!coveredListText || !navigator.clipboard?.writeText) return;
    navigator.clipboard.writeText(coveredListText)
      .then(() => {
        setListCopied(true);
        setTimeout(() => setListCopied(false), 2500);
      })
      .catch(() => {});
  };

  const toggleAuthor = (author) => {
    const newExpanded = new Set(expandedAuthors);
    if (newExpanded.has(author)) {
      newExpanded.delete(author);
    } else {
      newExpanded.add(author);
    }
    setExpandedAuthors(newExpanded);
  };

  const handleSourceSelect = (text, author) => {
    if (selectedSource?.text.id === text.id) {
      setSelectedSource(null);
    } else {
      setSelectedSource({ text, author, language });
      sessionStorage.setItem('tesserae_compareSource', JSON.stringify({ 
        textId: text.id, 
        authorKey: author.author_key || author.author?.toLowerCase().replace(/\s+/g, '_'),
        language 
      }));
    }
  };

  const handleTargetSelect = (text, author) => {
    if (selectedTarget?.text.id === text.id) {
      setSelectedTarget(null);
    } else {
      setSelectedTarget({ text, author, language });
      sessionStorage.setItem('tesserae_compareTarget', JSON.stringify({ 
        textId: text.id, 
        authorKey: author.author_key || author.author?.toLowerCase().replace(/\s+/g, '_'),
        language 
      }));
    }
  };

  const goToCompare = () => {
    if (selectedSource && selectedTarget) {
      const sourceAuthorKey = selectedSource.author.author_key || selectedSource.author.author?.toLowerCase().replace(/\s+/g, '_') || '';
      const targetAuthorKey = selectedTarget.author.author_key || selectedTarget.author.author?.toLowerCase().replace(/\s+/g, '_') || '';
      sessionStorage.setItem('tesserae_activeTab', language);
      sessionStorage.setItem('tesserae_sourceAuthor', sourceAuthorKey);
      sessionStorage.setItem('tesserae_sourceText', selectedSource.text.id);
      sessionStorage.setItem('tesserae_targetAuthor', targetAuthorKey);
      sessionStorage.setItem('tesserae_targetText', selectedTarget.text.id);
      window.location.href = '/';
    }
  };


  return (
    <div className="space-y-4">
      <div className="flex overflow-x-auto scrollbar-hide border-b">
        {languageTabs.map(tab => (
          <button
            key={tab.code}
            onClick={() => { setLanguage(tab.code); setSelectedEra('all'); setActiveView('language'); }}
            className={`px-4 py-2 text-sm font-medium whitespace-nowrap ${
              activeView === 'language' && language === tab.code
                ? 'text-red-700 border-b-2 border-red-700'
                : 'text-gray-600 hover:text-red-600'
            }`}
          >
            {tab.label}
          </button>
        ))}
        {documentsEnabled && (
          <button
            onClick={() => setActiveView('documents')}
            className={`px-4 py-2 text-sm font-medium whitespace-nowrap ${
              activeView === 'documents'
                ? 'text-red-700 border-b-2 border-red-700'
                : 'text-gray-600 hover:text-red-600'
            }`}
          >
            Documents
          </button>
        )}
      </div>

      {activeView === 'documents' ? (
        <DocumentsBrowser documentsTrial={documentsTrial} />
      ) : (
      <>
      {(selectedSource || selectedTarget) && (
        <div className="bg-amber-50 border border-amber-200 rounded p-3 text-sm">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <span className="font-medium text-amber-800">Compare:</span>
            <span>
              <span className="text-gray-500">Source:</span>{' '}
              {selectedSource ? (
                <span className="font-medium">{selectedSource.author.author}, {selectedSource.text.title}</span>
              ) : (
                <span className="text-gray-500">none</span>
              )}
            </span>
            <span>
              <span className="text-gray-500">Target:</span>{' '}
              {selectedTarget ? (
                <span className="font-medium">{selectedTarget.author.author}, {selectedTarget.text.title}</span>
              ) : (
                <span className="text-gray-500">none</span>
              )}
            </span>
            <div className="flex gap-2 ml-auto">
              <button
                onClick={() => { setSelectedSource(null); setSelectedTarget(null); }}
                className="text-gray-500 hover:text-gray-700 text-xs"
              >
                Clear
              </button>
              <button
                onClick={goToCompare}
                disabled={!selectedSource || !selectedTarget}
                className="px-3 py-1 bg-red-700 text-white text-xs rounded hover:bg-red-800 disabled:opacity-50"
              >
                Search
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="flex flex-col sm:flex-row gap-3 items-start sm:items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">
            {languageName(language)} Corpus
          </h2>
          <p className="text-sm text-gray-500">
            {stats?.[language]?.texts || corpus.length} texts
          </p>
          {coverageCount.total > 0 && (
            <p className="text-xs text-gray-500">
              {coverageCount.covered > 0
                // A covered count of zero is indistinguishable from "the
                // coverage fetch hasn't succeeded yet" (see
                // fetchCoveredWorks), so this never asserts "0 of N": that
                // reads as a real gap when it usually just means the
                // passage index is still loading on this server.
                ? <>{coverageCount.covered} of {coverageCount.total} works are covered by Theme Search.{' '}</>
                : <>Theme Search coverage is loading.{' '}</>}
              <label className="inline-flex items-center gap-1 cursor-pointer">
                <input type="checkbox" checked={coveredOnly} onChange={(e) => setCoveredOnly(e.target.checked)}
                       className="accent-red-700" aria-label="Show only works covered by Theme Search" />
                <span>show only those</span>
              </label>
            </p>
          )}
        </div>
        <div className="flex flex-wrap gap-2 w-full sm:w-auto">
          <input
            type="text"
            placeholder="Filter..."
            value={searchFilter}
            onChange={e => setSearchFilter(e.target.value)}
            className="border rounded px-2 py-1.5 text-sm flex-1 sm:flex-none sm:w-48"
          />
          <select
            value={selectedEra}
            onChange={e => setSelectedEra(e.target.value)}
            className="border rounded px-2 py-1.5 text-sm"
          >
            {eras.map(era => (
              <option key={era.id} value={era.id}>{era.label}</option>
            ))}
          </select>
          <select
            value={sortOrder}
            onChange={e => setSortOrder(e.target.value)}
            className="border rounded px-2 py-1.5 text-sm"
          >
            <option value="alphabetical">A-Z</option>
            <option value="chronological">By Era</option>
          </select>
        </div>
      </div>

      <div className="text-xs text-gray-500 mb-2">
        Click author to expand works. Use checkboxes to select Source (S) or Target (T).
      </div>

      {coveredOnly && coverageCount.total > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-2 border border-purple-200 bg-purple-50 rounded px-3 py-2 mb-2">
          <h3 className="text-sm font-medium text-purple-900">
            Works covered by Theme Search: {coverageCount.covered} of {coverageCount.total} in {languageName(language)}
          </h3>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={copyCoveredList}
              className="text-xs px-2 py-1 border border-purple-300 rounded bg-white text-purple-800 hover:bg-purple-100"
            >
              {listCopied ? 'Copied' : 'Copy list'}
            </button>
            <a
              href={`data:text/plain;charset=utf-8,${encodeURIComponent(coveredListText)}`}
              download={`theme-search-works-${language}.txt`}
              className="text-xs px-2 py-1 border border-purple-300 rounded bg-white text-purple-800 hover:bg-purple-100"
            >
              Download list
            </a>
          </div>
        </div>
      )}

      {loading ? (
        <LoadingSpinner text="Loading corpus..." />
      ) : (
        <div className="border rounded bg-white divide-y max-h-[600px] overflow-y-auto">
          {filteredAuthors.map(group => (
            <div key={group.author}>
              <div
                onClick={() => toggleAuthor(group.author)}
                className="flex items-center gap-2 px-3 py-2 hover:bg-gray-50 cursor-pointer"
              >
                <span className="text-gray-500 text-xs w-4">
                  {expandedAuthors.has(group.author) ? '▼' : '▶'}
                </span>
                <span className="font-medium text-gray-900 flex-1">{group.author}</span>
                <span className="text-xs text-gray-500">
                  {group.texts.length} {group.texts.length === 1 ? 'work' : 'works'}
                </span>
                {group.era && group.era !== 'unknown' && (
                  <span className="text-xs text-gray-500 bg-gray-100 px-1.5 py-0.5 rounded">
                    {formatEraLabel(group.era)}
                  </span>
                )}
              </div>
              
              {expandedAuthors.has(group.author) && (
                <div className="bg-gray-50 border-t">
                  {group.texts.map(text => {
                    const isSource = selectedSource?.text.id === text.id;
                    const isTarget = selectedTarget?.text.id === text.id;
                    const blurb = descriptionOf(text.id);
                    return (
                      <div key={text.id} className="border-b border-gray-100 last:border-b-0">
                      <div
                        className={`flex items-center gap-2 px-3 py-1.5 pl-8 text-sm ${
                          isSource ? 'bg-amber-50' : isTarget ? 'bg-red-50' : ''
                        }`}
                      >
                        <label className="flex items-center gap-1 cursor-pointer" title="Set as Source">
                          <input
                            type="checkbox"
                            checked={isSource}
                            onChange={() => handleSourceSelect(text, group)}
                            className="w-3.5 h-3.5 accent-amber-600"
                          />
                          <span className="text-xs text-amber-700 font-medium">S</span>
                        </label>
                        <label className="flex items-center gap-1 cursor-pointer" title="Set as Target">
                          <input
                            type="checkbox"
                            checked={isTarget}
                            onChange={() => handleTargetSelect(text, group)}
                            className="w-3.5 h-3.5 accent-red-600"
                          />
                          <span className="text-xs text-red-700 font-medium">T</span>
                        </label>
                        <span className="text-gray-700 flex-1">{text.title}</span>
                        {blurb && (
                          <button
                            onClick={() => toggleDesc(text.id)}
                            aria-expanded={openDescs.has(text.id)}
                            aria-label={`About ${text.title}`}
                            title="What is this text?"
                            className={`text-[10px] font-bold uppercase tracking-wide rounded px-1 whitespace-nowrap ${
                              openDescs.has(text.id)
                                ? 'bg-red-100 text-red-800 hover:bg-red-200'
                                : 'bg-gray-200 text-gray-700 hover:bg-gray-300'}`}
                          >
                            About this text
                          </button>
                        )}
                        {translationOf(text.id) && (
                          <a
                            href={`/read?lang=${language}&work=${encodeURIComponent(text.id)}&view=english`}
                            className="text-[10px] font-bold uppercase tracking-wide bg-emerald-100
                                       text-emerald-800 rounded px-1 hover:bg-emerald-200"
                            title={`English available: ${translationOf(text.id).attribution}. Open in the Reader.`}
                          >
                            EN
                          </a>
                        )}
                        {isCovered(text.id) && (
                          <a
                            href={`/theme-search?languages=${encodeURIComponent(language)}`}
                            className="text-[10px] font-bold uppercase tracking-wide bg-purple-100
                                       text-purple-800 rounded px-1 whitespace-nowrap hover:bg-purple-200"
                            title="Covered by Theme Search and Similar Passages. Open Theme Search."
                          >
                            Theme Search
                          </a>
                        )}
                        {text.line_count && (
                          <span className="text-xs text-gray-500">{text.line_count} lines</span>
                        )}
                      </div>
                      {blurb && openDescs.has(text.id) && (
                        <div className="max-w-prose px-3 pb-3 pl-8 pr-4">
                          <p className="text-sm leading-relaxed text-gray-700">{blurb}</p>
                          {/* Owner's word of 27 December 2026 (coordination #22): every model-made
                              input is marked, in the wording the passage summaries use. */}
                          <p className="mt-1 text-xs text-gray-500">Description written by a language model.</p>
                        </div>
                      )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          ))}

          {filteredAuthors.length === 0 && (
            <div className="text-center py-6 text-gray-500 text-sm">
              No texts match your filter.
            </div>
          )}
        </div>
      )}
      </>
      )}
    </div>
  );
}
