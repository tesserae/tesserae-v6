// One source for what each search does, what it covers, where it is weak and
// how well it has been measured (2026-10-10). The scope box on every search
// page and the Help table "How well does it work?" both read from here, so a
// figure is written once. Every measured row was moved word for word from the
// Help table or taken from the scope spec of 2026-10-10. Where a search has not
// been measured, the row says "Not measured yet".
//
// A measured row carries language, against, result and date. It also carries
// `search`, the label of the Help table's first column. A row that belongs to
// two searches (the Hebrew fusion row also describes Cross-Language) is one
// object, so the Help table lists it once.

const FUSION_LA = { search: "Verbal parallels (Fusion)", language: "Latin", against: "862 parallels from five published commentaries and studies (Lucan, Valerius Flaccus and Statius against Vergil, Ovid and Statius)", result: "789 of 862 (91.5 percent) in the run of March 2026 that the preprint reports. The same test on the code of 13 November 2026 found 751 of 862 (87 percent), because a limit set in September 2026 on how many candidates each channel keeps drops some low-ranked matches. On the Valerius Flaccus set, nine of the first ten results are attested in the commentaries (March 2026)", date: "November 2026" };
const FUSION_GRC = { search: "Verbal parallels (Fusion)", language: "Greek", against: "121 Homeric parallels in later epic (Iliad and Odyssey benchmarks)", result: "69 percent found searching whole works, 97 percent searching book by book", date: "early 2026" };
const FUSION_COP = { search: "Verbal parallels (Fusion)", language: "Coptic", against: "Scripture quoted in scripture: the 22 marked citations of Isaiah in Romans (held out from all tuning), and a broad 124-pair reference list", result: "On the held-out citations, 59 percent in the first hundred and eight of the first ten are genuine; on the broad list, 14.5 percent in the first hundred, since Coptic search is tuned for quotation rather than loose allusion", date: "August 2026" };
const FUSION_HE = { search: "Verbal parallels (Fusion)", language: "Hebrew", against: "The 22 marked citations of Isaiah in Romans, searched from the Hebrew through the Septuagint into the Greek New Testament", result: "15 of 22 in the first hundred, 9 in the first ten; the direct word-for-word route found none", date: "August 2026" };
const FUSION_EN = { search: "Verbal parallels (Fusion)", language: "English", against: "No published list of parallels has been run yet", result: "Not measured", date: "" };
const CROSS_GRC_LA = { search: "Cross-Language (Greek to Latin)", language: "Greek and Latin", against: "412 Homeric parallels in the Aeneid from Knauer's index", result: "171 of 412 (41.5 percent) in the first fifty for a given target line and 99 of 412 (24 percent) in the first ten, with the dictionary in use. 411 of 412 register on at least one channel somewhere in the ranking", date: "October 2026" };
const THEME_LAGRC = { search: "Theme Search", language: "Latin, Greek and English", against: "Confidence band: 178 test subjects in eight language settings, 30 each for Latin, Greek and English and 17 or 18 for the other four, two thirds present in the corpus and a third absent, fitted on 12 October 2026 to the index of 693,611 windows and refitted on 10 November 2026 to 1,006,240. Recall: the works Curtius cites for eleven topoi (57 works held here)", result: "The band of 10 November agrees with the test set on 83 percent of the 178 subjects. The fit of 12 October agreed on 86 percent, 80 percent of Latin and of Greek subjects and 73 percent of English. At that fit, of sixty historical subjects with graded lists two fell in the lowest band, and lists in that band were as relevant as lists in the moderate band. Of Curtius's 57 works, 23 appear somewhere in the returned lists and 7 among the first ten, and a frontier language model asked the same questions from memory names 14 and 13 (September 2026, on an index of 625,154 windows). Precision of the first ten results, sixteen test themes, judged against a scholar's grading rule: about 29 percent by description order, about 43 percent after the reading step (see The reading step under Theme Search)", date: "November 2026" };
const THEME_OTHER = { search: "Theme Search", language: "Persian, Urdu, Hebrew, Coptic", against: "Confidence band: 17 or 18 test subjects a language, two thirds present and a third absent, at the fit of 8 October 2026 on an index of about 531,000 windows. The later fits report the total over all eight language settings only", result: "The band agreed with the test set on 17 of 18 Persian subjects, 16 of 18 Urdu, 17 of 17 Hebrew and 16 of 17 Coptic", date: "October 2026" };
const RARE_ALL = { search: "Rare words, rare pairs, line and string search", language: "All", against: "Exact lookups in the index", result: "They return every occurrence the index holds; there is no recall to measure, only the coverage of the corpus and the accuracy of the dictionary forms (see each language section)", date: "" };

const NOT_YET = 'Not measured yet';

const ASK_A_WORK_ROW = { search: 'Theme Search, one text', language: 'Latin and Greek', against: 'Fifteen questions on the Aeneid, Thucydides 1 and 2 and Annals 1 to 6, the first twenty passages of each graded by a Sonnet model, with the gateway\'s Qwen model as a second judge, run on 11 October 2026 and again on 12 October on the paragraph windows for prose in use since', result: 'On the windows in use now, a passage directly about the subject in the first five for 15 of 15 questions. Of the first ten, 0.59 were directly about it and 0.80 at least touched it, and the order of the first ten scored 0.71 on a scale of 0 to 1 (nDCG at 10). The first run gave 14 of 15, 0.44, 0.75 and 0.75, and its second judge agreed with the first on 69 percent of grades (kappa 0.71 with quadratic weights) and put the precision of the strong marks at 0.87 for passages at least touching the subject. Weakest when one account fills a few windows (the plague) or the question is a named speaker\'s view', date: 'October 2026' };

const DOCUMENTS_ROW = { search: 'Inscriptions & Papyri', language: 'Latin and Greek', against: 'No test list yet', result: NOT_YET, date: '' };
const EVENTS_ROW = { search: 'Events', language: 'Latin and Greek', against: 'Twelve events with 43 passages listed by hand from the researcher\'s own knowledge, and the first twenty passages listed for each event read by eye', result: 'With the model check the site uses, about six in ten of the first twenty passages listed for an event were about it (precision at 20 of 0.61), and 33 of the 43 hand-listed passages stood in the first twenty. Without the check, 0.22 to 0.40 by method', date: 'October 2026' };
const COINS_ROW = { search: 'Coins', language: 'Latin', against: "Ten passages with known coin parallels, the Reader's related imagery", result: '17 of the 50 coin types offered were real parallels (about one in three). The Greek catalogues, included for a test, took 27 of the 50 places with about three real ones, so a Latin passage now uses the Roman catalogues only', date: 'October 2026' };
const MENTIONS_ROW = { search: 'People & Places', language: 'Latin, Greek and English', against: 'Lines drawn at random and read by eye: a fresh sample of 40 literary lines (17 October, before the repair of 19 October), and 100 links from the Attic inscriptions (20 October)', result: '38 of 40 literary lines name the person, place or god they are listed under (33 if a god standing for a thing, Mars for war, is counted wrong); 95 of the 100 Attic links are right', date: 'October 2026' };
const MAP_ROW = { search: 'Similarity Map', language: 'All', against: 'No test list yet', result: NOT_YET, date: '' };
const COMPARE_WORKS_ROW = { search: 'Compare two works (Theme Search)', language: 'All', against: 'No test list yet', result: NOT_YET, date: '' };
const OBJECTS_ROW = { search: 'Objects', language: 'English descriptions', against: 'No test list yet', result: NOT_YET, date: '' };

const SCHOLARSHIP_THEME_ROW = { search: 'Scholarship (Theme Search)', language: 'English and Latin and Greek notes', against: 'Fifteen scholar questions, one judge, the first 230 characters of each note', result: 'A strongly relevant note in the first ten for 13 of 15 questions (nDCG at 10 of 0.64). Meaning alone 11 of 15, keyword alone 12 of 15', date: 'October 2026' };

const REUSE_ROW = { search: 'Reuse (Reader)', language: 'Latin, Greek, English, Persian and Urdu', against: 'No test list yet', result: NOT_YET, date: '' };
const SCHOLARSHIP_ROW = { search: 'Scholarship (Reader)', language: 'Latin and Greek', against: 'Two hundred citing rows from the journal citation indexes, outside the tuning sample, read by eye', result: '181 of 200 name the right work and 167 of 200 the right work and passage (the 1827 to 1922 index 86 of 100, Project MUSE 95 of 100)', date: 'October 2026' };
const TRANSLATION_ROW = { search: 'Translation (Reader)', language: 'Latin and Greek', against: 'Not a search', result: 'Not measured', date: '' };

const NO_CONFIDENCE_NOTE = 'A search restricted to one author or work has no confidence band.';

export const SEARCH_SCOPE = {
  parallel: {
    id: 'parallel',
    name: 'Phrase Search',
    does: 'You set only the texts to compare; the search finds the most similar phrases between them, based on a variety of similarity types.',
    scope: 'Two chosen works are compared line by line through eleven channels (lemma, single lemma, exact form, sound, edit distance, semantic, dictionary synonyms, syntax, structural syntax, rare word and quotation), and the channels\' scores are fused into one. A result is a pair of lines, one from each work.',
    covers: 'The literary corpus, by language.',
    liveOnly: true,
    limits: 'It compares one pair of works at a time. English has no syntax data, and every Latin and Greek text has it since October 2026. Coptic is tuned for quotation, and Persian and Urdu run nine channels, including a refrain-and-rhyme channel of their own.',
    measured: [FUSION_LA, FUSION_GRC, FUSION_COP, FUSION_HE, FUSION_EN],
    helpSection: 'fusion-search',
  },
  cross: {
    id: 'cross',
    name: 'Cross-Language',
    does: 'Compares a work in one language with a work in another through dictionaries, shared script and meaning.',
    scope: 'A work in one language is compared with a work in another through a dictionary, shared vocabulary and a model of meaning trained on both. A result is a pair of passages, one from each work.',
    covers: 'The literary corpus, by language.',
    liveOnly: true,
    limits: 'Seven language pairs are open, and each works through what its two languages have in common. Greek to Latin puts fewer than half of the known parallels in the first fifty. Persian to Urdu works through the vocabulary the two languages share.',
    measured: [CROSS_GRC_LA, FUSION_HE],
    helpSection: 'cross-lingual',
  },
  theme: {
    id: 'theme',
    name: 'Theme Search: whole corpus',
    does: 'Describe a scene or an idea in English and get the passages about it, across languages, ranked by meaning.',
    scope: 'Your description is compared with a short description written for each passage, and the closest passages come back from every indexed language at once. A result is a passage window. On the page the works stand in the order of their best-scoring passage, each work\'s passages kept together, and a strong mark stays with the passage that earned it. Download results saves the list as shown with the question, the date, the corpus version, the link and the rating above it. A Without field leaves out, after ranking, every passage whose description or names carry a term you type.',
    covers: 'The passage index: 603,594 windows at the 2026-08-25 release, 1,018,442 since 2026-11-29 (paragraph-sized prose windows since 2026-10-11, duplicate whole-work windows dropped on 2026-10-13, 1,025 Greek works of the CLLG Freed Corpus added on 2026-11-09, 12,202 whole-poem windows of 379 poetry collections added on 2026-11-29).',
    limits: `A subject that is absent from the corpus gets the lowest band, "Closest passages", and not an empty list, and a modern subject can read as a moderate match over its nearest neighbours. ${NO_CONFIDENCE_NOTE} The ranking rests on a model's description of each passage, so very short or fragmentary passages rank poorly.`,
    measured: [THEME_LAGRC, THEME_OTHER],
    helpSection: 'theme-search',
  },
  ask_a_work: {
    id: 'ask_a_work',
    name: 'Theme Search: one text',
    does: 'Every passage in one work whose content matches a subject you describe, listed by how well it matches, with a strip showing where in the work they fall.',
    scope: 'The Theme Search index restricted to one work, or to a run of its books. The model-written description of each passage window is matched against the subject. When the question names a person, a second list gives the passages whose description contains that name, the closest to the question first. In Latin and Greek works whose descriptions leave the person unnamed, the text is searched for the name. Beside the passages the page shows a written summary, what the scholarship collection and five article services hold for the question, and the articles in the citation indexes that cite the passages found. The Help section on Theme Search, one text describes each. Download results saves the list as shown with the question, the date, the corpus version, the link and the rating above it. A Without field leaves out, after ranking, every passage whose description or names carry a term you type.',
    covers: 'Any work the passage index holds.',
    limits: 'A passage is a window of about twelve lines of verse, or a paragraph of long prose, so a subject spread thinly through a long chapter can be missed. The search matches content, so it does not find a name on its own as a word search would. The summary is written from the descriptions, not the text. The band inside one work was refitted in October 2026 on 55 subjects the works treat and 86 they do not, over eleven works, and agrees with that set on 84 percent. Its lowest level, "Closest passages", is a caution about the order and claims nothing about absence. Under it the page lists the closest passages and writes no summary.',
    measured: [ASK_A_WORK_ROW],
    helpSection: 'ask-a-work',
  },
  line: {
    id: 'line',
    name: 'Line Search',
    does: 'Enter a line to find other lines like it. Choose an existing line to search or write your own.',
    scope: 'Every line in the corpus that carries the words you type, with the lines that quote the whole phrase first.',
    covers: 'The literary corpus, by language.',
    liveOnly: true,
    limits: 'It matches dictionary forms, so an inflected form is found but a misspelling is not. Common words are dropped unless that would leave fewer than two words, and a query of more than twelve words is cut to its twelve rarest. It searches one language at a time.',
    measured: [RARE_ALL],
    helpSection: 'start-here',
  },
  string: {
    id: 'string',
    name: 'Strings',
    does: 'Enter specific terms, optionally with wildcards (am*), phrases, or AND/OR operators.',
    scope: 'Every line in the corpus that contains the exact characters, words, phrases or wildcard patterns you type.',
    covers: 'The literary corpus, by language.',
    liveOnly: true,
    limits: 'It matches exact characters only, so it does not join an inflected form to its dictionary form. It searches one language at a time.',
    measured: [RARE_ALL],
    helpSection: 'start-here',
  },
  bigram: {
    id: 'bigram',
    name: 'Rare Pairs',
    does: 'Finds rare two-word combinations that two chosen texts share. It can catch unusual pairings of otherwise ordinary words.',
    scope: 'Two chosen works are searched for word pairs they share that occur in few other works, ranked by how many works hold the pair. A result is a pair of words and the two lines that hold it.',
    covers: 'The literary corpus, by language.',
    liveOnly: true,
    limits: 'Rarity is measured against the corpus held here, so a word that was common in lost literature can look rare.',
    measured: [RARE_ALL],
    helpSection: 'start-here',
  },
  hapax: {
    id: 'hapax',
    name: 'Rare Words',
    does: 'Finds rare individual words that two chosen texts share.',
    scope: 'Two chosen works are searched for words they share that occur in few other works, ranked by how many works hold the word. A result is a word and the two lines that hold it.',
    covers: 'The literary corpus, by language.',
    liveOnly: true,
    limits: 'Rarity is measured against the corpus held here, so a word that was common in lost literature can look rare.',
    measured: [RARE_ALL],
    helpSection: 'start-here',
  },
  documents: {
    id: 'documents',
    name: 'Inscriptions & Papyri',
    does: 'Finds the words of a phrase in about 250,000 inscriptions and papyri, with the literature or on their own.',
    scope: 'A phrase is looked up in the inscriptions and papyri, alone or together with the literature, and the list can be narrowed by date, region, place, kind, material and source. A result is a line of a document, with its edition, date, findspot and source.',
    covers: 'About 250,000 inscriptions and papyri in Latin and Greek, from the Epigraphic Database Heidelberg, the Epigraphic Database Roma, papyri.info, I.Sicily, and Attic Inscriptions Online with the Greek of the Berlin Inscriptiones Graecae and of PHI Greek Inscriptions.',
    limits: 'Restored text is marked and can be excluded. Formulas (phrases common on stone) can be hidden. Coverage follows the source corpora named in Help, and editions are shown as each source records them.',
    measured: [DOCUMENTS_ROW],
    helpSection: 'documents',
  },
  events: {
    id: 'events',
    name: 'Events',
    does: 'Lists historical events with the passages that tell of them, the inscriptions and papyri from nearby and the scholarship.',
    scope: 'The events are the battles, sieges, campaigns and treaties of 800 BCE to 600 CE recorded in Wikidata, with their dates, places and participants. The name box searches the names of the events, their places and their listed participants, not persons in general. For each event, passages are gathered in two ways, by the names of the people and places involved and by Theme Search on a description of the event, and the two rankings are merged. The Help section on Events describes the rest of the dossier, the inscriptions and papyri from near the event, the check that sets aside a name meaning a different person, and the articles rated for whether each is about the event. A result is an event with that dossier.',
    covers: 'Events from Wikidata (CC0), with the literature, the inscriptions and papyri and the citation index behind each dossier.',
    limits: 'A famous name pulls in unrelated lines, and the theme route alone cannot tell one battle from another, so an event told without its own names ranks its passages poorly. Each event\'s description comes from Wikipedia where an article exists, otherwise from Wikidata\'s one line.',
    measured: [EVENTS_ROW],
    helpSection: 'events',
  },
  coins: {
    id: 'coins',
    name: 'Coins',
    does: 'Searches the legends and catalogue descriptions of Greek and Roman coin types.',
    scope: 'Coin legends and the catalogues\' descriptions of what each side shows are searched. A result is a coin type.',
    covers: 'Nine catalogues published through nomisma.org: Online Coins of the Roman Empire and Coinage of the Roman Republic Online (Roman), Corpus Nummorum, Seleucid Coins Online, PELLA, Ptolemaic Coins Online, Bactrian and Indo-Greek Rulers, IRIS and Levantine Coinages Online (Greek). Corpus Nummorum is under a Creative Commons non-commercial licence, the others under the Open Database Licence.',
    limits: 'A coin type is a catalogue entry and not one coin, and pictures are stored only for coins the American Numismatic Society holds (its own public-domain photographs, about a fifth of the Roman types) while the others link to the catalogues\' own pages. The Reader\'s related imagery matches a description to a passage and is not a coin known to refer to it. For a Latin passage it draws on the Roman catalogues only.',
    measured: [COINS_ROW],
    helpSection: 'coins',
  },
  objects: {
    id: 'objects',
    name: 'Objects',
    does: 'Searches museum catalogue descriptions of Greek, Roman and Etruscan objects.',
    scope: 'The titles, descriptions, labels and inscriptions of museum objects are searched. A result is an object.',
    covers: 'Three museums so far: the Cleveland Museum of Art (CC0), the Art Institute of Chicago (records CC0, descriptions CC BY 4.0) and the Smithsonian (CC0).',
    limits: 'Three museums are held so far. The descriptions are the museums\' own and vary from a paragraph to a catalogue-card line.',
    measured: [OBJECTS_ROW],
    helpSection: 'objects',
  },
  mentions: {
    id: 'mentions',
    name: 'People & Places',
    does: 'Every line where a named person, place or god is mentioned, grouped by work under one heading for each.',
    scope: 'A name is looked up by its English, Latin or Greek form, and close spellings are offered. An entry lists its lines work by work, each opening in the Reader, then the inscriptions and papyri that carry the name, and for a place the lines that name it only by its adjective (Rusellanum for Rusellae). A result is an entry for one person, place or god.',
    covers: 'The Latin, Greek and English literary works: about 74,000 names (November 2026), among them 3,683 persons, 2,208 places, 962 peoples and 165 gods, with their lines in the literature and some 600,000 mentions in inscriptions and papyri.',
    limits: 'The entries are built from a list of names by rules and a language model, so a line can be filed under the wrong person who shares a name. Inscriptions and papyri are matched by the forms of the name alone, without the model\'s check, and in the Attic inscriptions persons are not linked at all. A people and its city are separate entries (the Romans and Rome).',
    measured: [MENTIONS_ROW],
    helpSection: 'mentions',
  },
  theme_map: {
    id: 'theme_map',
    name: 'Similarity Map',
    does: 'A grid of how alike authors, works, centuries or genres are in content, opening onto the most similar passages.',
    scope: 'Every pair of passage windows whose model-written descriptions came out close is counted for the two authors, works, centuries or genres they belong to. A cell can show the raw count or the count relative to what the two sizes alone would predict. A cell opens work by work, then book by book, then passage by passage, and a passage pair opens in the Reader.',
    covers: 'The passage index, computed in advance; the line under the grid gives the date it was built.',
    limits: 'It shows resemblance of content, not borrowing: two works on the same subject come out close whether or not one knew the other. Translation pairs (the Vulgate and the Septuagint) are hidden by default because their signal swamps the rest.',
    measured: [MAP_ROW],
    helpSection: 'theme-search',
  },
  theme_compare: {
    id: 'theme_compare',
    name: 'Theme Search: two texts',
    does: 'Two whole works, or two books, read against each other for the passages most alike in content, across languages as well.',
    scope: 'Each passage window of one work is compared with each of the other by their model-written descriptions. A pair marked strong stands well above the two works\' general resemblance, and a confidence line says whether the works echo one another or only resemble each other as most texts do. Where a word-level search of the same works has been run, each pair also lists the wording they share. Download results saves the pairs as shown with the works, the date, the corpus version, the link and the rating above them. A Without field leaves out, after ranking, every pair in which either passage carries a term you type.',
    covers: 'Any two works the passage index holds.',
    limits: 'It matches content, so a shared scene type (a storm, an invocation) can look like an echo. It reads windows of about twelve lines of verse, or paragraphs of long prose, so a brief echo inside a long passage can be missed.',
    measured: [COMPARE_WORKS_ROW],
    helpSection: 'theme-search',
  },
  reader_similar: {
    id: 'reader_similar',
    name: 'Similar (Reader)',
    does: 'Passages whose content is closest to the lines you selected, from every language in the index.',
    scope: 'Your selection is matched by the model-written description of its passage window against every other window\'s description, in two groups: Same kind of scene (the closest in meaning), and Same people and places (the closest that also share a rare proper name). A result is a passage with its description. A line above the list says how many of the passages are strong matches, how far the closest stands above the typical score of the index, and where strong begins.',
    covers: 'The passage index: 603,594 windows at the 2026-08-25 release, 1,018,442 since 2026-11-29 (paragraph-sized prose windows since 2026-10-11, duplicate whole-work windows dropped on 2026-10-13, 1,025 Greek works of the CLLG Freed Corpus added on 2026-11-09, 12,202 whole-poem windows of 379 poetry collections added on 2026-11-29).',
    limits: 'The names group is weak for a passage with few distinctive names, and the scene group ranks a short or fragmentary passage poorly. Both groups are the Theme Search index at work, so they share its measured figures.',
    measured: [THEME_LAGRC, THEME_OTHER],
    helpSection: 'reader',
  },
  reader_reuse: {
    id: 'reader_reuse',
    name: 'Reuse (Reader)',
    does: 'Other works that repeat the selected line closely, and the inscriptions and papyri that quote it.',
    scope: 'A line is compared with every line in the corpus and with the documents for shared rare phrases. A solid count on a line means that many other works quote it, a dashed count a possible echo through one rare shared phrase, and an amber count that many inscriptions or papyri carry it.',
    covers: 'The literary corpus and about 250,000 inscriptions and papyri in Latin and Greek.',
    limits: 'Stock phrases that many works share are not quotations, so very common lines show nothing. A quotation that changes every word is missed.',
    measured: [REUSE_ROW],
    helpSection: 'reader',
  },
  reader_parallels: {
    id: 'reader_parallels',
    name: 'Parallels (Reader)',
    does: 'Lines anywhere in the corpus that share words with the selected line.',
    scope: 'The selected line is sent to Line Search as a query: every line that carries two or more of its words. When more lines qualify than the panel shows, it keeps the lines that share the most of those words, the rarest words first, and lists them by date.',
    covers: 'The literary corpus, by language.',
    liveOnly: true,
    limits: 'It matches dictionary forms, so an inflected form is found but a misspelling is not. Common words are dropped unless that would leave fewer than two words, and a query of more than twelve words is cut to its twelve rarest. It searches one language at a time.',
    measured: [RARE_ALL],
    helpSection: 'start-here',
  },
  reader_scholarship: {
    id: 'reader_scholarship',
    name: 'Scholarship (Reader)',
    does: 'Commentaries, articles and books on the selected passage.',
    scope: 'The passage\'s reference is looked up in the public-domain commentaries held here, in the citation index of journals from 1827 to 1922, in the index of Project MUSE journals from 1996 on where the library\'s license allows, in the index of 222,035 JSTOR articles from 54 journals (1832 to 2025), and live in OpenAlex, Crossref, Semantic Scholar, CORE and Google Books. Every note and article can be cited as a reference line, RIS or BibTeX, and the whole tab exported in one file.',
    covers: '397 commentary files, a citation index of 28,612 articles from 24 journals (1827 to 1922), the Project MUSE index of 3,034 articles from four journals (1996 on, where licensed), the JSTOR index of 222,035 articles from 54 journals (1832 to 2025), and five live lookups.',
    limits: 'The early index stops at 1922 and the Project MUSE index covers four American journals from 1996, so the twentieth century rests on the 54 journals of the JSTOR index and on the live lookups, which depend on those services and know a recent article only from its abstract or a short excerpt. A reference the indexes could not read is missed.',
    measured: [SCHOLARSHIP_ROW],
    helpSection: 'reader',
  },
  scholarship_theme: {
    id: 'scholarship_theme',
    name: 'Scholarship (Theme Search)',
    does: 'Finds commentary notes and journal sentences about a theme, a passage or a point of interpretation.',
    scope: 'Your words are matched with each note by meaning and by keyword, and the two rankings are merged into one list. A result is a commentary note, linked to its passage in the Reader, or a sentence from a journal article, linked to the article. Under the list, Articles found online are asked for live from OpenAlex, Crossref, CORE, Google Books and Semantic Scholar, of any year, and each appears as its service answers. Each result has a Cite link, and the list can be exported as RIS or BibTeX.',
    covers: '82,814 windows of commentary notes and article sentences.',
    limits: 'Only the commentaries and early journals held here are searched, and the journal sentences come from articles of 1922 and earlier. The judge read only the first 230 characters of each note, so a note that answers a question later in its text was not credited for it.',
    measured: [SCHOLARSHIP_THEME_ROW],
    helpSection: 'theme-search',
  },
  reader_translation: {
    id: 'reader_translation',
    name: 'Translation (Reader)',
    does: 'The English translation of the passage, where the site holds one.',
    scope: 'The translation lined up with the selected lines is shown beside the original, or the whole translation of the work on request.',
    covers: 'Translations held for about 20 percent of Greek lines (November 2026) and 48 percent of Latin lines (August 2026).',
    limits: 'A translation is a published one, often a century old, and lines do not always match one to one.',
    measured: [TRANSLATION_ROW],
    helpSection: 'reader',
  },
  reader_coins: {
    id: 'reader_coins',
    name: 'Coins (Reader)',
    does: 'Coin types that name the same people as the selection, and coin imagery close to it.',
    scope: 'The people named in the selected lines are matched with the people named on coin types, and the passage\'s description is matched with the catalogues\' descriptions of what each side shows. A result is a coin type.',
    covers: 'Greek and Roman coin types from nine catalogues published through nomisma.org.',
    limits: 'A coin type is a catalogue entry and not one coin. The related imagery matches a description to a passage and is not a coin known to refer to it. For a Latin passage it draws on the Roman catalogues only.',
    measured: [COINS_ROW],
    helpSection: 'coins',
  },
};

// The Help table lists each distinct row once, entries in this order.
const HELP_ORDER = ['parallel', 'cross', 'theme', 'ask_a_work', 'theme_map', 'theme_compare', 'mentions', 'line', 'string', 'bigram', 'hapax', 'documents', 'events', 'coins', 'objects', 'reader_reuse', 'reader_scholarship', 'scholarship_theme'];

export function allMeasuredRows() {
  const seen = new Set();
  const out = [];
  for (const id of HELP_ORDER) {
    for (const row of SEARCH_SCOPE[id].measured) {
      if (!seen.has(row)) {
        seen.add(row);
        out.push(row);
      }
    }
  }
  return out;
}

const n = (v) => Number(v).toLocaleString('en-US');

function worksHeld(counts, names) {
  const t = counts && counts.texts;
  if (!t) return null;
  const parts = Object.entries(t).map(([code, k]) => `${names[code] || code.toUpperCase()} ${n(k)}`);
  return parts.length ? `Works held now: ${parts.join(', ')}.` : null;
}

// The live version of an entry's `covers` line, from /api/scope, or null when
// the route has no figure (the box then shows the dated line above).
export function liveCovers(id, counts, names = {}) {
  if (!counts) return null;
  switch (id) {
    case 'theme':
    case 'ask_a_work':
    case 'reader_similar':
    case 'theme_map':
    case 'theme_compare':
      return counts.passage_windows ? `The passage index, ${n(counts.passage_windows)} windows now.` : null;
    case 'documents': {
      const d = counts.documents || {};
      const parts = Object.entries(d).map(([code, k]) => `${names[code] || code.toUpperCase()} ${n(k)}`);
      return parts.length ? `Inscriptions and papyri held now: ${parts.join(', ')}.` : null;
    }
    case 'scholarship_theme':
      return counts.scholarship_windows ? `${n(counts.scholarship_windows)} windows now.` : null;
    case 'events':
      return counts.events ? `${n(counts.events)} events held now.` : null;
    case 'reader_scholarship':
    case 'reader_translation':
    case 'mentions':
      return null;
    case 'reader_reuse': {
      const lit = worksHeld(counts, names);
      const d = counts.documents || {};
      const parts = Object.entries(d).map(([code, k]) => `${names[code] || code.toUpperCase()} ${n(k)}`);
      const docs = parts.length ? `Documents held now: ${parts.join(', ')}.` : null;
      return [lit, docs].filter(Boolean).join(' ') || null;
    }
    case 'coins':
    case 'reader_coins':
      return counts.coins ? `${n(counts.coins)} coin types held now.` : null;
    case 'objects':
      return counts.objects ? `${n(counts.objects)} objects held now.` : null;
    default:
      return worksHeld(counts, names);
  }
}
