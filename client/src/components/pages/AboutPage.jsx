import { useState, useEffect } from 'react';
import SourcesIntro from '../about/SourcesIntro';
import { getJson } from '../../utils/api';

export default function AboutPage({ onNavigate, initialAnchor = null, onAnchorConsumed }) {
  const [versionInfo, setVersionInfo] = useState({ version: '6.0', last_updated: null });

  useEffect(() => {
    getJson('/api/version')
      .then(data => setVersionInfo(data))
      .catch(err => console.error('Failed to fetch version info:', err));
  }, []);

  // Opened at a specific anchor (the Cite popup's "How to cite Tesserae"
  // link, or the matching Help sentence): scroll to that section once on
  // mount, then let the parent clear the request (same pattern as
  // HelpPage's initialSection/initialAnchor, result card tidy, 2026-10-08).
  useEffect(() => {
    if (initialAnchor) {
      if (onAnchorConsumed) onAnchorConsumed();
      requestAnimationFrame(() => {
        const target = document.getElementById(initialAnchor);
        if (target) target.scrollIntoView({ block: 'start' });
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const currentYear = new Date().getFullYear();

  return (
    <div className="bg-white rounded-lg shadow p-4 sm:p-8">
      <h2 className="text-2xl font-semibold text-gray-900 mb-6">About Tesserae</h2>
      
      <div className="prose max-w-none space-y-8">
        <section>
          <h3 className="text-lg font-semibold text-gray-900 mb-3">What is Tesserae?</h3>
          <p className="text-gray-700 leading-relaxed mb-3">
            Tesserae is a free, open tool for finding connections between texts. Its central tool is the
            search for intertexts, the places where one author echoes, adapts or quotes another. Give it two
            works and it finds the passages that share words, phrases, rare vocabulary, sound, syntax or
            meaning, in one language or across languages. The Reader shows a text with its parallels, similar
            passages, later quotations, commentary and translation at the side. Theme Search finds the passages
            about a scene or an idea you describe in English, in one text, in two texts compared, or across the
            whole corpus at once. Inscriptions and papyri, coins, museum objects and dated events sit beside the
            texts, so a passage can be read next to the documents and things of its world.
          </p>
          <p className="text-gray-700 leading-relaxed mb-3">
            The corpus holds more than 5,300 texts in Latin, Greek, English, Hebrew, Coptic, Persian and Urdu,
            from Homer to the Renaissance and beyond, with an English translation wherever a public-domain one
            exists. Founded in 2008 by{' '}
            <a
              href="https://arts-sciences.buffalo.edu/classics/faculty/core-faculty/coffee-neil.html"
              target="_blank"
              rel="noopener noreferrer"
              className="text-amber-600 hover:underline"
            >
              Neil Coffee
            </a>{' '}
            (Department of Classics) and{' '}
            <a
              href="https://arts-sciences.buffalo.edu/linguistics/faculty/jean-pierre-koenig.html"
              target="_blank"
              rel="noopener noreferrer"
              className="text-amber-600 hover:underline"
            >
              J.&nbsp;P. Koenig
            </a>{' '}
            (Department of Linguistics) at the University at Buffalo, SUNY, Tesserae is now in its sixth
            version, rebuilt from the ground up around the scoring its earlier versions were known for.
          </p>
          <p className="text-gray-700 leading-relaxed">
            The name "Tesserae" refers to the small tiles used in Roman mosaics. Just as these tiles combine 
            to form larger images, textual parallels reveal the interconnected nature of classical literature.
          </p>
        </section>

        <section className="bg-amber-50 border border-amber-200 rounded-lg p-5">
          <h3 className="text-lg font-semibold text-amber-900 mb-3">Creation & Credits</h3>
          <p className="text-gray-700 mb-3">
            <strong>Tesserae V6</strong> was created in January 2026 by{' '}
            <a 
              href="https://arts-sciences.buffalo.edu/classics/faculty/core-faculty/coffee-neil.html" 
              target="_blank" 
              rel="noopener noreferrer"
              className="text-amber-600 hover:underline font-semibold"
            >
              Neil Coffee
            </a>{' '}
            (University at Buffalo). He built it with AI coding assistants: Replit and Cursor in January 2026,
            and from February 2026 Claude (Anthropic), which has written the code and the project's records
            under his direction and review.
          </p>
          <p className="text-gray-700 mb-4">
            Tesserae is a collaboration between{' '}
            <a 
              href="https://arts-sciences.buffalo.edu/classics/faculty/core-faculty/coffee-neil.html"
              target="_blank" 
              rel="noopener noreferrer"
              className="text-amber-600 hover:underline font-semibold"
            >
              Neil Coffee
            </a>{' '}
            (University at Buffalo) and{' '}
            <a 
              href="https://engineering.nd.edu/faculty/walter-scheirer/" 
              target="_blank" 
              rel="noopener noreferrer"
              className="text-amber-600 hover:underline font-semibold"
            >
              Walter Scheirer
            </a>{' '}
            (University of Notre Dame). Neil created V6 and the team collaborates on its ongoing development.
          </p>
          <p className="text-gray-700 mb-4">
            <a 
              href="https://mta.ca/directory/chris-forstall" 
              target="_blank" 
              rel="noopener noreferrer"
              className="text-amber-600 hover:underline font-semibold"
            >
              Chris Forstall
            </a>{' '}
            (Mount Allison University) was the lead developer of Tesserae V3, which established the 
            core algorithms and infrastructure that V6 builds upon.
          </p>
          <p className="text-gray-700 mb-4">
            Graduate Tesserae Fellows have been at the core of the project from its inception. In chronological 
            order from the beginning of the project in 2008, they are (UB = U. Buffalo graduate student, 
            ND = Notre Dame graduate student): Poornima Shakthi (UB), Roelant Ossewarde (UB), Chris Forstall (UB), 
            James Gawley (UB), Jeffery Kinnison (ND), Tessa Little (UB), Nozomu Okuda (UB), Joseph Miller (UB), Travis Qualls (UB), John James (UB), Abby Swenor (ND).
          </p>
          <div className="text-sm text-gray-700 space-y-2">
            <p><strong>Built upon:</strong></p>
            <ul className="list-disc list-inside ml-2 space-y-1">
              <li><strong>Tesserae V3</strong>: Original scoring algorithm, text corpus, and synonym dictionaries (developed by Chris Forstall at University at Buffalo)</li>
              <li><strong>Tesserae V5</strong>: API design concepts and modern architecture patterns (developed with Walter Scheirer)</li>
            </ul>
            <div className="mt-3 space-y-1">
              <p><strong>Code:</strong> PolyForm Noncommercial License 1.0.0 &mdash; free for academic, educational, personal and nonprofit use, including modification and redistribution under the same terms; commercial use needs a separate license. Copyright Neil Coffee.</p>
              <p><strong>Original datasets</strong> (benchmark sets, gold standards, translation
                alignments, passage descriptions): CC BY-NC 4.0 &mdash; free to use with attribution for
                noncommercial purposes.</p>
              <p><strong>Corpus texts:</strong> individual licenses per source; see the Text
                Credits section for provenance and terms.</p>
              <p><strong>Using the service:</strong> the <a href="/terms" className="text-red-700 hover:underline">Terms of Use</a> state
                what the site, the API and the connector may be used for.</p>
            </div>
          </div>
        </section>

        <section id="how-to-cite">
          <h3 className="text-lg font-semibold text-gray-900 mb-3">How to Cite</h3>
          <div className="text-sm text-gray-700 space-y-2">
            <p>
              If Tesserae contributed to published research, please cite the project:
            </p>
            <p className="bg-gray-50 border border-gray-200 rounded p-3 font-mono text-xs">
              Coffee, N., &amp; The Tesserae Project Team (2026). Tesserae V6: Literary
              and Historical Discovery (Version 6.0) [Software].
              https://tesserae.caset.buffalo.edu
            </p>
            <p>
              GitHub&rsquo;s &ldquo;Cite this repository&rdquo; button on{' '}
              <a href="https://github.com/tesserae/tesserae-v6"
                 className="text-red-600 hover:underline">the project repository</a>{' '}
              provides BibTeX and APA forms. The journal article describing the V6 method is under
              review. Its preprint is Coffee, Neil, and Walter Scheirer. 2026.
              &ldquo;Feature Fusion for Computational Intertextuality Detection in Tesserae V6.&rdquo; Zenodo.{' '}
              <a href="https://doi.org/10.5281/zenodo.24206123"
                 target="_blank" rel="noopener noreferrer"
                 className="text-red-600 hover:underline">https://doi.org/10.5281/zenodo.24206123</a>.
              It will become the preferred citation on acceptance.
            </p>
          </div>
        </section>

        <section>
          <h3 className="text-lg font-semibold text-gray-900 mb-3">Key Features</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-gray-50 p-4 rounded-lg">
              <h4 className="font-medium text-red-700 mb-2">Intertext Search</h4>
              <p className="text-sm text-gray-600">
                Compare two works, or one work against the whole corpus. Lemma, exact form, sound, edit distance, semantic embeddings, dictionary synonyms, syntax, rare words and quotation are weighed together, and every result shows what it rests on.
              </p>
            </div>
            <div className="bg-gray-50 p-4 rounded-lg">
              <h4 className="font-medium text-red-700 mb-2">Across Languages</h4>
              <p className="text-sm text-gray-600">
                A passage finds its counterpart in another language through dictionaries and a model of meaning, between Greek and Latin, Latin and English, Hebrew and Greek, and Coptic and Greek.
              </p>
            </div>
            <div className="bg-gray-50 p-4 rounded-lg">
              <h4 className="font-medium text-red-700 mb-2">Theme Search</h4>
              <p className="text-sm text-gray-600">
                Describe a scene or an idea in English and get the passages about it, from every language at once, ranked by meaning and marked with how confident the match is.
              </p>
            </div>
            <div className="bg-gray-50 p-4 rounded-lg">
              <h4 className="font-medium text-red-700 mb-2">The Reader</h4>
              <p className="text-sm text-gray-600">
                Read a text with a gutter that marks every line’s connections. Open its parallels, similar passages, quotations in later writers, commentary notes, articles and a translation beside it.
              </p>
            </div>
            <div className="bg-gray-50 p-4 rounded-lg">
              <h4 className="font-medium text-red-700 mb-2">Theme Search, one text</h4>
              <p className="text-sm text-gray-600">
                Ask one work what it says about a subject. The passages come back in order of fit, on a strip that shows where in the work they fall, with a short account of what the work says and what the commentaries say.
              </p>
            </div>
            <div className="bg-gray-50 p-4 rounded-lg">
              <h4 className="font-medium text-red-700 mb-2">History</h4>
              <p className="text-sm text-gray-600">
                Inscriptions and papyri, coins, museum objects and dated events, searchable beside the literature they quote or echo, each linked to its source collection.
              </p>
            </div>
          </div>
        </section>

        <section>
          <h3 className="text-lg font-semibold text-gray-900 mb-3">The Corpus</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
            <div className="text-center p-4 bg-red-50 rounded-lg">
              <div className="text-3xl font-bold text-red-700">1,880+</div>
              <div className="text-sm text-gray-600">Latin Texts</div>
            </div>
            <div className="text-center p-4 bg-amber-50 rounded-lg">
              <div className="text-3xl font-bold text-amber-700">2,980+</div>
              <div className="text-sm text-gray-600">Greek Texts</div>
            </div>
            <div className="text-center p-4 bg-amber-50 rounded-lg">
              <div className="text-3xl font-bold text-amber-700">160+</div>
              <div className="text-sm text-gray-600">English Texts</div>
            </div>
            <div className="text-center p-4 bg-green-50 rounded-lg">
              <div className="text-3xl font-bold text-green-700">187</div>
              <div className="text-sm text-gray-600">Coptic Texts</div>
            </div>
          </div>
          <p className="text-gray-700 text-sm mb-3">
            Our corpus draws from authoritative sources including Perseus Digital Library, CSEL, and other 
            scholarly editions. Provenance information is tracked for each text.
          </p>
        </section>

        <section>
          <button
            onClick={() => onNavigate && onNavigate('text-credits')}
            className="w-full text-left bg-amber-50 border border-amber-200 rounded-lg p-5 hover:bg-amber-100 hover:border-amber-300 transition-colors group cursor-pointer"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold text-amber-800 group-hover:text-amber-900">
                Text Credits and Provenance
              </h3>
              <svg className="w-5 h-5 text-amber-600 group-hover:translate-x-1 transition-transform" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </div>
            <p className="text-sm text-amber-700 mt-2">
              View the sources and licences of every collection (texts, translations, inscriptions and papyri, scholarship), and the electronic and print source of every text in our corpus, with links to the original databases.
            </p>
          </button>
        </section>

        <section>
          <button
            onClick={() => onNavigate && onNavigate('research')}
            className="w-full text-left bg-amber-50 border border-amber-200 rounded-lg p-5 hover:bg-amber-100 hover:border-amber-300 transition-colors group cursor-pointer"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold text-amber-800 group-hover:text-amber-900">
                Research
              </h3>
              <svg className="w-5 h-5 text-amber-600 group-hover:translate-x-1 transition-transform" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </div>
            <p className="text-sm text-amber-700 mt-2">
              The studies, evaluations and articles behind the site: how the matching is scored, how well it works, and what was measured when a method changed.
            </p>
          </button>
        </section>

        <section>
          <h3 className="text-lg font-semibold text-gray-900 mb-3">Technical Details</h3>
          <ul className="list-disc list-inside text-gray-700 space-y-2">
            <li>Lemmatization at search time from lookup tables: for Latin and Greek, tables built from the Universal Dependencies treebanks (Latin-Perseus, Latin-PROIEL, Ancient Greek-Perseus, Ancient Greek-PROIEL), the GLAUx treebanks and the LatinPipe parses, with CLTK (Classical Language Toolkit) and Stanza used when the tables were built; for Hebrew, the ETCBC/BHSA morphology; for Persian, Urdu and Arabic, tables of the forms the Stanza tagger lemmatized when the texts were prepared</li>
            <li>NLTK for English text processing</li>
            <li>A passage index of about 1,000,000 windows, each with a model-written description and an embedding, behind Theme Search, Similar Passages and the Reader</li>
            <li>SPhilBERTa model for cross-lingual semantic similarity</li>
            <li>Universal Dependencies treebank support for syntax analysis</li>
            <li>Metrical scansion data integrated from MQDQ/Pede Certo</li>
          </ul>
        </section>

        <section className="bg-amber-50 border border-amber-200 rounded-lg p-5">
          <h3 className="text-lg font-semibold text-amber-900 mb-4">Grant Support & Acknowledgments</h3>
          <p className="text-gray-700 mb-4">
            The Tesserae Project has been made possible by the generous support of the following organizations:
          </p>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <div className="bg-white p-4 rounded-lg border border-amber-200">
              <a 
                href="https://www.neh.gov/divisions/odh" 
                target="_blank" 
                rel="noopener noreferrer"
                className="flex items-center gap-3 hover:opacity-80"
              >
                <img 
                  src="/logos/neh-logo.jpg" 
                  alt="NEH Logo" 
                  className="w-20 h-auto object-contain flex-shrink-0"
                />
                <div>
                  <div className="font-semibold text-gray-900">National Endowment for the Humanities</div>
                  <div className="text-sm text-gray-600">Office of Digital Humanities</div>
                  <div className="text-xs text-gray-500">Digital Humanities Advancement Grant (2018-2020)</div>
                  <div className="text-xs text-gray-500">Start-Up Phase II Grant (2012-2013)</div>
                </div>
              </a>
            </div>
            
            <div className="bg-white p-4 rounded-lg border border-amber-200">
              <a 
                href="https://arts-sciences.buffalo.edu/classics.html" 
                target="_blank" 
                rel="noopener noreferrer"
                className="flex items-center gap-3 hover:opacity-80"
              >
                <img 
                  src="/logos/ub-logo.png" 
                  alt="University at Buffalo Logo" 
                  className="w-20 h-auto object-contain flex-shrink-0"
                />
                <div>
                  <div className="font-semibold text-gray-900">University at Buffalo, SUNY</div>
                  <div className="text-sm text-gray-600">Department of Classics</div>
                  <div className="text-xs text-gray-500">Institutional home and ongoing support</div>
                </div>
              </a>
            </div>
            
            <div className="bg-white p-4 rounded-lg border border-amber-200">
              <a 
                href="https://www.snf.ch/en" 
                target="_blank" 
                rel="noopener noreferrer"
                className="flex items-center gap-3 hover:opacity-80"
              >
                <img 
                  src="/logos/snsf-logo.png" 
                  alt="Swiss National Science Foundation Logo" 
                  className="w-24 h-auto object-contain flex-shrink-0"
                />
                <div>
                  <div className="font-semibold text-gray-900">Swiss National Science Foundation</div>
                  <div className="text-sm text-gray-600">Intertextuality in Flavian Epic Poetry</div>
                  <div className="text-xs text-gray-500">Research Grant (2013-2016)</div>
                </div>
              </a>
            </div>
            
            <div className="bg-white p-4 rounded-lg border border-amber-200">
              <a 
                href="https://www.fmsh.fr/" 
                target="_blank" 
                rel="noopener noreferrer"
                className="flex items-center gap-3 hover:opacity-80"
              >
                <img 
                  src="/logos/fmsh-logo.png" 
                  alt="Fondation Maison des Sciences de l'Homme Logo" 
                  className="w-20 h-auto object-contain flex-shrink-0"
                />
                <div>
                  <div className="font-semibold text-gray-900">Fondation Maison des Sciences de l'Homme</div>
                  <div className="text-sm text-gray-600">Transatlantic Program for Digital Humanities</div>
                  <div className="text-xs text-gray-500">TESSERAE MUSIVAE Project (2016-2017)</div>
                </div>
              </a>
            </div>
            
            <div className="bg-white p-4 rounded-lg border border-amber-200">
              <a 
                href="https://aws.amazon.com/" 
                target="_blank" 
                rel="noopener noreferrer"
                className="flex items-center gap-3 hover:opacity-80"
              >
                <div className="w-16 h-16 bg-orange-500 rounded-lg flex items-center justify-center flex-shrink-0">
                  <span className="text-white font-bold text-sm">AWS</span>
                </div>
                <div>
                  <div className="font-semibold text-gray-900">Amazon Web Services</div>
                  <div className="text-sm text-gray-600">Cloud Computing Resources</div>
                  <div className="text-xs text-gray-500">In-kind grant (2016-2017)</div>
                </div>
              </a>
            </div>
            
            <div className="bg-white p-4 rounded-lg border border-amber-200">
              <a 
                href="https://arts-sciences.buffalo.edu/humanities-institute.html" 
                target="_blank" 
                rel="noopener noreferrer"
                className="flex items-center gap-3 hover:opacity-80"
              >
                <div className="w-16 h-16 bg-blue-800 rounded-lg flex items-center justify-center flex-shrink-0">
                  <span className="text-white font-bold text-xs">UBHI</span>
                </div>
                <div>
                  <div className="font-semibold text-gray-900">UB Humanities Institute</div>
                  <div className="text-sm text-gray-600">Digital Humanities Institute at Buffalo</div>
                  <div className="text-xs text-gray-500">Seed Grants & Fellowships (2008-2020)</div>
                </div>
              </a>
            </div>
          </div>
          
          <p className="text-sm text-gray-600 italic">
            We are grateful to all our supporters who have made this research possible over the years.
          </p>
        </section>

        <section>
          <h3 className="text-lg font-semibold text-gray-900 mb-3">Contact</h3>
          <p className="text-gray-700">
            Questions or feedback? Contact{' '}
            <a href="mailto:ncoffee@buffalo.edu" className="text-amber-600 hover:underline">
              ncoffee@buffalo.edu
            </a>
          </p>
          <p className="text-gray-700 mt-2">
            <strong>Neil Coffee</strong>, Department of Classics, University at Buffalo
          </p>
        </section>

        <section>
          <h3 className="text-lg font-semibold text-gray-900 mb-3">Citation</h3>
          <div className="bg-gray-100 p-4 rounded font-mono text-sm">
            Coffee, Neil, Walter Scheirer, et al. Tesserae V6: Literary and
            Historical Discovery. University at Buffalo, 2026{currentYear > 2026 ? `–${currentYear}` : ''}.
            https://tesserae.caset.buffalo.edu
          </div>
          <p className="text-sm text-gray-600 mt-3">
            Please cite the full project on first reference, together with the
            specific tool, corpus text, or query you used. Include the version
            (currently {versionInfo.version}) and your access date, since the
            corpus and tools are updated regularly.
          </p>
        </section>

        <section>
          <h3 className="text-lg font-semibold text-gray-900 mb-3">What the site records</h3>
          <p className="text-gray-700">
            To understand how the site is used, it records which pages a browser opens during one visit, the network address and the city and country that address suggests, and the searches run. A visit is one browser tab's session, identified by a random token that is discarded when the tab closes. No account or personal detail is involved, and nothing is sent to an outside analytics service.
          </p>
        </section>

        <section className="bg-amber-50 border border-amber-200 rounded-lg p-5">
          <h3 className="text-lg font-semibold text-amber-900 mb-3">Text Sources</h3>
          <SourcesIntro />
        </section>

        {versionInfo.last_updated && (
          <section className="border-t pt-4 mt-6">
            <p className="text-sm text-gray-500">
              <strong>Last Updated:</strong> {versionInfo.last_updated}
            </p>
          </section>
        )}
      </div>
    </div>
  );
}
