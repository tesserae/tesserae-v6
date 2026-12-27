export default function PrivacyPage() {
  return (
    <div className="bg-white rounded-lg shadow p-6 sm:p-8 max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Privacy Policy</h1>
      <p className="text-sm text-gray-500 mb-4">The <a href="/terms" className="text-red-700 hover:underline">Terms of Use</a> state what the service may be used for.</p>
      
      <div className="prose max-w-none text-gray-700 space-y-6">
        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">Data Collection</h2>
          <p>
            Tesserae V6 collects minimal personal information necessary to provide our intertextual
            analysis services. If you create an account, we keep your name, your email address and
            your password to identify your account and attribute your contributions. The password is
            stored only in scrambled (hashed) form, so no one can read it.
          </p>
        </section>

        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">How We Use Your Data</h2>
          <ul className="list-disc list-inside space-y-1">
            <li>To provide personalized features like saved searches and personal intertext collections</li>
            <li>To attribute contributions to the Intertext Repository</li>
            <li>To respond to text requests and feedback submissions</li>
            <li>To improve the Tesserae platform and user experience</li>
          </ul>
        </section>

        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">ORCID Integration</h2>
          <p>
            If you choose to link your ORCID identifier, this information is stored to provide 
            proper academic attribution for your contributions. ORCID linking is entirely optional 
            and can be removed at any time from your profile settings.
          </p>
        </section>

        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">Data Storage</h2>
          <p>
            Your data is stored on the University at Buffalo server that runs this site. Search
            configurations may be stored locally in your browser's localStorage for convenience.
            Intertext contributions you mark as "public" will be visible to other users. Questions
            put to Tessa, the assistant, and her answers are kept on the server without any
            identifier, so that a sample can be read for accuracy; her model runs on the
            university's own AI platform, so the text of a question does not leave campus.
          </p>
        </section>

        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">Speed Log</h2>
          <p>
            To measure how fast the site answers, the server logs each search request with its
            time, the kind of request and how long it took. Your search terms are not logged, and
            neither is your address. Each line carries a code that changes every day and cannot be
            traced back to you. It only tells one visitor&apos;s requests apart from another&apos;s
            on the same day.
          </p>
        </section>
        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">Search Log</h2>
          <p>
            Separately from the speed log, the server keeps a record of searches to learn how the
            site is used. Each entry holds the kind of search (Line Search, Theme Search, Similar
            Passages, Compare Works and the others), its settings, the texts involved, the words of
            the query or question, the number of results, the time, your IP address and the
            approximate city and country derived from it, and your account if you are signed in.
            Searches made through the Claude connector are recorded the same way, with the address
            of the person using it. Requests the server makes to itself are marked and left out of
            the usage counts.
          </p>
        </section>
        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">Third-Party Services</h2>
          <p>
            Tesserae uses the following third-party services:
          </p>
          <ul className="list-disc list-inside space-y-1">
            <li><strong>Logeion (University of Chicago):</strong> Dictionary entries for the Reader's Look up and the connector's define tool. The word you look up is sent to Logeion. Nothing else is sent, and answers are kept on our server so a word is sent once.</li>
            <li><strong>Wiktionary API:</strong> Dictionary definitions for rare words and for English</li>
            <li><strong>Perseus Digital Library:</strong> Fallback definitions</li>
            <li><strong>Free Dictionary API (dictionaryapi.dev):</strong> English definitions for rare words when Wiktionary has none. The word alone is sent.</li>
            <li><strong>ipinfo.io, with ip-api.com as the fallback:</strong> the approximate city and country recorded in the search log are derived from your IP address by one of these services. The address alone is sent.</li>
            <li><strong>Map tiles on the Events page:</strong> the Digital Atlas of the Roman Empire, served by the University of Gothenburg, is the default map for events in the Roman world, and OpenStreetMap is the other. Your browser fetches the tiles from the service's servers, so the service sees your address and the map area requested. Nothing else is sent.</li>
          </ul>
        </section>

        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">Your Rights</h2>
          <p>
            You may request deletion of your account and associated data by contacting us through 
            the feedback form. You can also manage your saved searches and intertext collections 
            directly through the application.
          </p>
        </section>

        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">Research Use</h2>
          <p>
            Tesserae is an academic research tool. Anonymized usage statistics may be used for 
            research purposes to improve intertextual analysis methodologies. No personally 
            identifiable information is shared in research publications.
          </p>
        </section>

        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">Contact</h2>
          <p>
            For privacy-related inquiries, please use the feedback form in the Help & Support 
            section or contact the Tesserae project team.
          </p>
        </section>

        <div className="text-sm text-gray-500 pt-4 border-t">
          Last updated: November 2026
        </div>
      </div>
    </div>
  );
}
