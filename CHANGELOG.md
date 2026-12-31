# Tesserae V6 Changelog

Newest first. Every pull request adds a line here; production data
operations that are not code (index rebuilds, cache rebuilds, corpus
repairs) are listed under "Data operations" with the script that did them,
so the state of the live site can be reconstructed from this file and
docs/DATA_OPERATIONS.md. Method and scoring decisions, with the measurement
behind each, are in docs/DECISIONS.md.

## 2026-12-31

- **Help: the semantic channel's limits, the surrounding-passages adjustment, and the end of the Match Type menu.** Three changes to the Help page and the Channels and weights panel, approved by the owner on 30 December 2026 (coordination issue 46). (1) The Match Types entry for the semantic channel gains a paragraph on its limits: the cosine floor of 0.5, the 100 closest lines kept per line, the weight of 1.0 beside Rare word 7.0 and Quotation 10.0, the rarity rule that leaves a pair found by this channel alone 0.25 percent of its score, and the Cross-Language page's Min Matches setting. (2) The two places that still told readers to choose a channel from the Match Type dropdown, removed on 10 August 2026 (Fusion Search, Individual Channels, and the opening of Match Types), now point to the Channels and weights (advanced) panel, where unchecking channels leaves one running. (3) A Help entry under Match Types describes the adjustment for surrounding passages (the context channel of August 2026): the 3,000 highest-scoring pairs are checked against the Theme Search passage index and a pair whose two windows are closer in content than is usual for the two works is raised by up to 15 percent, with no weight box and no way to turn it off. The panel's Channel explanations now also carry a line for the structural syntax path and one for this adjustment, the two parts of the search that run without a weight box. Test: client/src/components/search/__tests__/SearchSettings.channelsHelp.test.jsx.

## 2026-12-30

- **Connection map: the staleness note counts the same windows the build does.** When the map's cache is older than the passage index, its API answers carry a note with the cache's window count and the current one. The current count took only line-cut windows, while the build also takes the paragraph windows of a work with no line-cut windows (Cassius Dio, Nonius, Martianus and Diodorus's books 1 to 5 and 18 to 20 among them), so on 29 December the note reported a difference of 5,831 windows for a swap that removed 376. The count now follows the build's rule. No page shows the note.

## 2026-12-29

- **Pliny the Younger, Letters: one passage window per letter.** The 524 passage windows of the Letters were cut by line count and 467 of them ran across more than one letter, so a Theme Search for Pliny's wife Calpurnia inside the Letters ranked the letters to her behind mixed windows (a user's remark of 28 December through the coordination mailbox). The ten books are now cut one letter to a window, a letter over 2,400 characters split at section boundaries (364 letters, 429 windows), described and encoded like the other prose windows and installed in the live index on 29 December at 21:46 EST, with the window names, People and Places, density files and the coverage check following (docs/DATA_OPERATIONS.md, 2026-12-29 Pliny). The Calpurnia search now answers with the letters 4.19, 6.7, 7.5, 6.4 and 10.120 first. The other letter collections keep their line-count windows until the owner decides.
- **Latin synonyms meet u-spelled lemmas, and the cross-language two-lemma gate keeps single-word pairs.** Two results of the fusion article of March 2026 had gone missing from the live site (coordination issue 42, traced 29 December 2026). The structural pairing of Georgics 3.481 with De rerum natura 6.1140 rested on a synonym row added in March and spelled with v (corrumpo, vasto) while the live lemma caches spell with u (conrumpo, uasto), so the string comparison in the synonym pairing and in the dictionary channel never met it; both now compare Latin with u and v as one letter (backend/synonym_dict.py latin_canonical), which revives the 61 v-spelled rows (80 words) of the table. The two-lemma gate of the cross-language search, which since 20 May 2026 dropped every pair whose dictionary match was one word on either side (Iliad 1.1 and Achilleid 1.1, whose two Greek names translate to the one word Aeaciden, and every semantic-only pair with it), now defaults to its penalty mode (the pair keeps half its score and stays in the list) and to off when the page asks for Min Matches 1, so "Any (include semantic-only)" again differs from "2+ words"; an explicit gate setting still wins. The search cache stamps Latin and cross-language keys with the new rules, so no old answer is served; Greek, English, Persian and the other languages keep their keys. Help, Cross-Language Search, says what the setting does. Tests: tests/test_uv_synonyms_and_cross_gate_default.py.
- **People and Places counts the letter-cut prose windows.** The store's window count took only ids with the scales `prosem` and `fine`; the one-letter-to-a-window ids of Pliny's Letters (`prosel`, 429 windows, installed 29 December 2026) were not counted, so the build filed no rows for them. Both prose scales now count, and the fine windows of a work that has either are left out as before. Found on the way, not changed: the ids with the scales `prose` (6,438 windows in 32 works) and `poem` (12,395 windows) are not counted either.
- **Cassius Dio, Roman History, books 56 to 80 added.** The corpus held Dio from 36.18.1 to 55.9.4, where the Perseus edition of Cary's Loeb Greek ends, so a Theme Search for the death of Augustus could not find Dio 56.29 to 56.31 (a user's report of 28 December 2026). The 25 books from 56 to 80 come from the CLLG Freed Corpus (the TLG CD-ROM E texts released as TEI, CC0 for the text), which carries Boissevain's edition (Weidmann, 1895 to 1901) under the same book, chapter and section numbers Cary used, in 2,935 lines of one section each, and the whole-work file grows from 4,403 to 7,338 lines. Dio's own text survives for most of books 56 to 60 and parts of 78 and 79; books 61 to 77 and 80 are what Boissevain assembled under Dio's numbers from the epitome of Xiphilinus, the Excerpta Constantiniana, Petrus Patricius, the Suda, Zonaras and John of Antioch, and 110 of the 2,931 new lines of eight words or more repeat a run of eight words held in the Constantine Porphyrogenitus, John of Antioch or Zonaras files. Boissevain's source marks were removed from the text, four sections that were only a mark were dropped, and his double book numbers (68b, 69b, 70b, 74b, 75b, 75c in the TLG) are filed in the book of their number with their own citations. Cary's translation (Loeb, 1914 to 1927, from LacusCurtius, US public domain) is aligned for 7,157 of the 7,338 sections by exact citation, Thayer's page anchors read as Boissevain's numbers (scripts/translations/align_dio_36_80.py). The credit row and About this text say which books come from which edition. Converter: scripts/corpus/cassius_dio_56_80.py.
- **Theme Search: a Without field in all three scopes.** A user remarked that Theme Search serves one who knows how to exclude irrelevant material, and the pages offered no way to. Under the search box of each scope a Without field takes terms or names separated by commas, and the route drops every passage of the page whose description, theme labels, named participants, setting or indexed names carry one of them (for a two-text comparison, every pair in which either passage does). The exclusion runs after ranking and the re-order, so the confidence rating, the scores and the strong marks are the search's own, and the page says how many passages it left out. Terms match as the word index matches, by the porter stemmer ("teach" also leaves out "teaching"), with the f and fe plurals the stemmer keeps apart added ("wife" also leaves out "wives"), and a term of several words matches as a phrase. The link in the address bar carries the field, and the Download results file records the terms and the count. An empty field changes nothing, and Help's Theme Search section and the scope boxes describe the field.
- **Theme Search: Download results in all three scopes.** A user writing an article from Theme Search had no way to keep a one-text search as it stood on the day, since the lists change when the index changes and the only export on that page was the scholarship panel's. Each scope now has a Download results button beside its list. The file (CSV, with a byte-order mark for Excel) opens with the question as typed, the scope, the language, the text or texts, the date and time, the corpus version, the ranking, the link that reruns the search, and the confidence rating with its note, and then holds one row per passage shown in the order shown (position, author, work, first and last reference, score, strong mark, description). The two-text comparison's Download CSV becomes this file with the same rows as before under the new opening block, and the comparison route now reports the corpus version. The whole-corpus page keeps its PDF, printable page and server CSV, the last now labeled "Download CSV with passage text". Help's Theme Search section and the three scope boxes say what the file holds. Ranking, ratings and the scholarship export are unchanged.
- **Four small changes from two users' reports of 24 and 28 December 2026.** (1) Theme Search, one text: under the lowest confidence level, "Closest passages", the banner now says that the closest passages are listed below it and that no summary is written at that level, because a user took the gray banner and the missing summary for an empty result, and the line and the ranking are unchanged. (2) Events: the name box also searches the participants Wikidata lists for each event (mostly states and peoples, a few persons), so "Augustus" finds the Battle of Actium beside the two campaigns named for him, and the box and Help say what it searches. (3) Theme Search: a strong mark now stays with the passage that earned it after the second reading reorders the list, where since 18 October 2026 the marks had been handed to the head of the new order, and the whole-corpus page says that its Best match order is by work, each work's passages kept together. (4) Reader, Similar passages: a line above the list says how many of the passages are strong matches, how far the closest stands above the typical score of the index, and where strong begins, and says when none is strong. Help and the scope boxes updated for each.

## 2026-12-28

- **Line Search keeps the closest lines when it cuts, and a dialog no longer loses the cursor while the user types.** Line Search (and the Reader's Verbal parallels tab, which calls it) used to build its result list in the order of the text files and stop at the requested number, so a passage with hundreds of qualifying lines showed lines from the works first in that order, and the Reader showed three lines of Augustine for the opening of the Aeneid and none of its famous imitations. Every candidate line is now ranked first on what the index knows (how many of the query's words it shares, how rare they are, how close together they stand) and the cap keeps the top of that order; the display order by date is unchanged. The line excluded as the selection itself is now excluded from a work's book files as well as its whole-work file. The shared dialog component kept moving the keyboard focus to its Close button on every keystroke, because callers pass it a new closing function on every render, so a space bar closed the Save Parallel dialog while an annotation was being typed; the dialog now watches only whether it is open. Help's Verbal parallels paragraph and the tab's scope box say what the cut keeps. Found through two users' reports of 24 and 28 December 2026.
- **Passage descriptions: the instruction named in Help, the describing model named in each release manifest.** Help's section How the system is built now points to the public instruction the describing model follows (the text named SYS in scripts/corpus/describe_windows.py, unchanged since 30 August 2026). The release builder (scripts/build_passage_index_release.py) no longer stamps every slice manifest with the August model, Qwen2.5-32B-Instruct. It counts each slice's descriptions by the run that wrote them (the `described_by` field) and names the model behind each run, GLM 5.3 Flash for the whole-corpus run of 30 September to 3 October 2026 and Qwen 3.8 27B for the later imports, in `describer_model` and `describer_runs`. Data operation: the manifests inside the five released slices corrected the same day (docs/DATA_OPERATIONS.md).

## 2026-12-27

- **Theme Search, two faults seen in the SCS demo rehearsal** (#1421). A passage reference whose locus carries a labeled level (Valerius Maximus "1.7(ext).10", a preface "1.pr.1", Euclid "1.Def.1") showed only its last number; the short-locus rule keeps such levels now (11,850 reference ends in 136 works on 27 December 2026). The scholarship summary named an article's title as its author, because the article line given to the model carried no author; the line now begins with the authors.
- **Work descriptions marked as written by a model** (#1420). The orientation note of a work, in Browse Corpus and in the Reader's About panel, ends with the small line "Description written by a language model.", the mark the passage summaries and machine translations already carry (the owner's decision of 27 December 2026). Help says so.
- **Line-vector ZIPs streamed** (#1419). The Latin and Greek line-vector downloads used to build a multi-gigabyte ZIP in a temporary file before sending a byte, and the Latin one answered 504 at the proxy's 300-second limit. The route now writes the archive straight into the response (the .npy arrays stored, the .meta.json files deflated, the LICENSE.txt first), and the Downloads page's ZIP buttons are direct links, so the browser saves the stream to disk instead of holding it in memory.
- **Greek line-vector ZIP repaired** (#1418). The download of the Greek line vectors answered 500 since Greek-lettered file names entered backend/embeddings/grc (the works added in November and December): under the web server's locale the names carry surrogate escapes that the ZIP writer cannot encode. The route restores the UTF-8 name before writing. The Latin ZIP, whose names are plain, was not affected.
- **Data operation: the two pseudo-Tertullianic duplicates removed from every production store** (#1416). The tail of #1414 on production: lemma caches, the Latin search index, the passage index, the window texts, the People & Places store, the window names, the Latin syntax store and the line vectors cleared of tertullian_pseudo.de_iona_propheta and tertullian_pseudo.de_sodoma, the Latin frequency table, document frequencies, word index and rare-bigram table rebuilt, the results cache cleared. Reference searches unchanged; 1,933 Latin files in the coverage check, 15 lacking an identifier. Entry in docs/DATA_OPERATIONS.md.
- **Noncommercial terms throughout the releases** (#1417). The Downloads, Help and data-folder pages, docs/DATA_FILES_REFERENCE.md and the README state the rule of 27 November 2026 everywhere: the project's own datasets are CC BY-NC 4.0, the texts keep their sources' terms, and the share-alike stores stay share-alike. The passage-window slices' license files and the release script say the descriptions and vectors are the project's work under CC BY-NC 4.0. The dictionaries' license file puts the V3 files under CC BY-SA and the V6 additions and review pairs under CC BY-NC 4.0. The benchmark and evaluation folders and the embeddings ZIP carry a license file, and the seven archives without one received a LICENSE.txt and README.txt on production. Decision entry in docs/DECISIONS.md.
- **Disclosures: the coding agents named, the lemmatization sentence corrected, six inputs named** (#1415). The About page and README say that Tesserae V6 was built with AI coding assistants, Replit and Cursor in January 2026 and Claude (Anthropic) from February 2026, under the owner's direction and review. The About page's sentence on lemmatization now says the lookup tables answer searches and names the treebanks they were built from, with CLTK and Stanza used when the tables were built. The Sources page gains the four Universal Dependencies treebanks, the Perseus Dynamic Lexicon and the three Coptic-Greek lexica, and the Privacy page names the Free Dictionary API and the two address-lookup services (ipinfo.io, ip-api.com).
- **Two pseudo-Tertullianic duplicates retired** (#1414). The files tertullian_pseudo.de_iona_propheta and tertullian_pseudo.de_sodoma held the same two poems as cyprian_pseudo.de_iona and cyprian_pseudo.sodoma in an edition with scanning errors (43 of 105 and 56 of 166 lines identical to the kept copies), and were moved to texts/la/_dedup_removed_20261227/ at the owner's word. Their CTS URNs pass to the kept copies, their credit rows are marked retired, and their genre rows are dropped. The production stores follow as a data operation (docs/DATA_OPERATIONS.md, entry of 2026-12-27).
- **Records of the texts, the owner's decisions: Bertharius credited to Musisque Deoque, Lucan's row retitled to the Perseus edition the text matches, the Greek Anthology's 16 books titled "Anthologia Palatina"** (#1413). Files with no credit row under the displayed title fall from 29 to 2 (docs/DATA_OPERATIONS.md, second entry of 2026-12-27).
- **Records of the texts: 61 more identifiers, 286 files matched to their credit rows, 190 files given a source, 56 licenses read** (#1411). The URN table gains 61 works read against the Perseus Catalog and 27 reasoned "none" entries (2,725 entries, check clean). In the credit file, 42 rows are retitled to the author and title the site displays, 7 are added, 8 placeholders are filled, 7 Carolingian rows name Musisque Deoque after their text was compared with its pages, and 41 licenses are read from the sources' terms, leaving 26 rows "unknown" with the reason in each. The Reader's About panel and the Credits page now show a credit and a license for 286 files that showed none (docs/DATA_OPERATIONS.md, entry of 2026-12-27).

## 2026-12-26

- **Coverage gaps closed where the record allowed** (#1409). The coverage check of 26 December reported 1,273 of 5,406 live files short of a required store. After this change 233 remain, all of them Latin and Greek works whose CTS URN the inventories lack or leave doubtful. The URN table gains 119 works read against the Perseus and Open Greek and Latin inventories and 187 reasoned "none" entries (2,637 entries, check clean), the author dates of the comic poet Alcaeus and the historian Theognis are keyed to their display names so the browser shows their era, and 52 short Greek and Coptic texts that name nobody are exempted from the name-store columns. Data operations the same evening: the Coptic rare-phrase table rebuilt and Sappho's line vectors recomputed to the current text (docs/DATA_OPERATIONS.md, entry of 2026-12-26).

## 2026-12-21

- **Search One Text: highlight timer cancelled on leaving the page**. Jumping to a result card lit the card for 1.6 seconds with a timer that kept running after the page was left. The Frontend Build check on main failed once (commit 09cb6f56, 21 December 01:40 UTC) when that timer fired after a test had finished, with all 1,983 tests passed. The page now cancels the timer when it unmounts.

## 2026-12-20

- **News page**. A page of dated posts by the project at /news, under More in the top row, newest first, each post at its own address /news/<slug>. The posts are Markdown files in the repository's news/ folder (title, date and author at the top; format in news/README.md), read at build time. First post: the Version 3 blog on the Research page. Help's page list names it.
- **Research page archive: images from the preserved copy**. The 43 image addresses of the Version 3 blog archive now point at `/v3-blog/wp-content/uploads/`, the preserved copy of the blog, in place of the running WordPress installation's uploads folder, so the archive keeps its images when that installation is switched off; `scripts/blog/build_v3_blog_posts.py` writes the addresses that way.
- **News page: only dated files are posts**. The page read every Markdown file in news/, so news/README.md appeared as a post at /news/README. Only a file named YYYY-MM-DD-slug.md is a post now, and /news/README answers like any unknown News address. A test checks that a file without the leading date is not published. The first post is now "Tesserae Version 6" (/news/tesserae-version-6), in place of the post about the Version 3 blog.

## 2026-12-19

- **Research page: the complete Version 3 blog**. The archive list now holds all 75 posts and 5 pages of the V3 blog (October 2012 to May 2021), read from the blog's own REST route by `scripts/blog/build_v3_blog_posts.py`, in place of the 61 posts and 4 pages transcribed from Wayback Machine captures; each item links to its address on the blog, and the pages are marked as pages.
- **The Version 3 blog preserved at /v3-blog/**. The blog's 75 posts, 5 pages, archive pages and feeds are served as a static copy (made 19 December 2026 from the blog itself, links rewritten on 20 December to stay within /v3-blog/) through a link inside dist/ that scripts/keep_old_bundles.sh restore remakes on every deploy; the copy's files are not in the repository. The Research page's archive items link to their original pages there. Record in docs/DATA_OPERATIONS.md.

## 2026-12-15

- **Data operations: Sahidic New Testament verse labels corrected**. In fifteen runs of verses in Matthew, Luke, John, Acts, Romans and Revelation the labels ran on past a verse the Sahidic lacks; 286 labels now carry the standard verse numbers in the text files, the two aggregate files, the unit caches, the index, the syntax store, the passage store, the names store and the embeddings metadata, with no verse text, token or score changed. Record in docs/DATA_OPERATIONS.md.
- **One analyser for Coptic, divided phrase units, and the context step in direct runs**. (1) `scripts/batch_lemma_cache.py` and `scripts/corpus/stage_lemma_cache.py` hand Coptic files to the web app's `TextProcessor.process_file` instead of their own tokenizer, so a cache built by script is identical to one the web app writes (checked on three texts); the Coptic skip of the morning's entry is gone. (2) The phrase branch of `TextProcessor.process_file` divides Coptic by the Coptic Scriptorium sub-word annotation, line by line, as the line branch does; until now every Coptic phrase unit held one token per written word. Other languages' phrase units are unchanged (test). (3) The passage-context step of fusion loads the passage index when its files are present and not yet loaded; the web workers load it at start, so the live site is unchanged, and a direct run of the pipeline now confirms the same pairs the live site does. Tests for all three.

- **Lemma cache scripts skip Coptic**. `scripts/batch_lemma_cache.py` and `scripts/corpus/stage_lemma_cache.py` print a notice and build nothing for `cop`: their analyser tokenizes Coptic bound groups whole and never reads the Coptic Scriptorium sub-word annotation, so the 163 Coptic caches the batch script wrote on 2026-10-28 held one undivided token per written word, and the live Coptic search lost most quotation and lemma matches for those texts until the repair of 2026-12-15 (docs/DATA_OPERATIONS.md, entry of that date). Step 11 of the adding-texts procedure says so. A test covers the skip.

## 2026-12-14

- **Downloads page: version 2 of the Coptic development benchmark listed, zip size corrected**. Under "Coptic Text-Reuse Study" a new entry follows the 124-pair entry, linking `gold/tsk_hebrews_psalms_gold_v2_references_69.csv` (69 references) and `gold/tsk_hebrews_psalms_gold_v2_pairs_101.csv` (101 verse pairs). The complete-release link said about 575 KB; the zip as served is 632,866 bytes, and the line now says so. Nothing else on the page changed. The rendered page Tessa reads and the render-recording snapshot updated with it.
- **Coptic data release: development benchmark, version 2**. Two gold files join the release, `gold/tsk_hebrews_psalms_gold_v2_references_69.csv` (the 69 Hebrews-Psalms cross-references with 20 votes or more, one row each, with the LXX psalm, the verse range after the title shift, the shift applied, the votes, and whether the range holds one of the 29 verified verbatim quotations) and `gold/tsk_hebrews_psalms_gold_v2_pairs_101.csv` (the same references verse by verse, 101 pairs). Version 1 (`gold/tsk_hebrews_psalms_gold_124.csv`) is unchanged and remains the file the article reports on. Version 2 keeps each cross-reference as one item, maps Hebrews 13:6 with Psalm 115:9-11 (Hebrew numbering) to LXX Psalm 113:17-19 where version 1 had all 26 verses of LXX Psalm 113, and adds the title-verse shift of the Sahidic Psalter to the 24 references that version 1 pointed one verse early. The README gains the section "Development benchmark, version 2" and a pointer in its gold/ list; MANIFEST 48 to 50 rows; zip 50 to 52 members (632,866 bytes). The files and the README text came from the owner on 13 December; every count was checked against version 1, the verbatim list and the Sahidic Psalter before release (detail in docs/DATA_OPERATIONS.md). The Downloads page line followed the same morning (the entry above).

## 2026-12-06

- **Theme Search within one work: three changes to the ranking**. (1) The duplicate filter on prose windows keys on the whole reference (start, end and sub-reference). The old key, the start alone, dropped 6,252 windows in 135 works across the index (Athenaeus 1,384, Thucydides 1,112, Plato's Republic 391, Suetonius 278) on both the restricted and the unrestricted route, and 1,040 true duplicates are still dropped. (2) In a prose work that has chapter-sized windows, its 30-section windows leave the ranking. (3) For a search inside one work, the university gateway's language model reads the first hundred passages and scores each against the question, and the list is ordered by that score with similarity deciding ties. When the gateway does not answer the list stays in similarity order and the response says so. On 33 held-out chapters of Valerius Maximus used as questions, first-ten results from the chapter asked about rose from 56 to 82 of 330, and sections found within the first ten from 110 to 157 of 330. On the 18 type-scenes of Arend inside the Iliad, from 51 to 64 of 188 within ten, and inside the Odyssey from 51 to 71 of 201. Measurement in `docs/DECISIONS.md`. Help: updated.
- **Theme Search within one work: the confidence band re-measured**. The 140 questions of the October fit over eleven works, run again with the new ranking, agree with the band on 118, so the band keeps its rule. The strong level now begins at a top-passage lift of 0.062, above the highest lift any untreated subject reached (0.0616), where it began at 0.055. A refit on the mean lift of the top ten, proposed on 3 December from Valerius Maximus alone, would have marked 16 of the 86 untreated subjects strong and was not adopted. Help: updated.

## 2026-12-05

- **Scholarship tab, OpenAlex key probe**: the weekly key check (`scripts/ops/check_scholarship_keys.py`, Monday 08:00) also sends one request to OpenAlex with `OPENALEX_API_KEY` and reports a refused or missing key. The key itself was requested and activated on 5 December and is set on the live site.
- **Scholarship tab, OpenAlex key**: OpenAlex now counts a request without a key against a free daily budget shared by every machine behind the site's network address and, once it is spent, answers 429 until midnight UTC (found 5 December, when the Sappho 31 articles came back empty). The article search sends `OPENALEX_API_KEY` from the environment as a bearer token when it is set; without it the request goes as before. Test added.

## 2026-12-04

- **Scholarship tab, fragment citations as scholars write them**: a comparison of old against new rules over fourteen passages showed the range-aware match of #1389 missing "fr . 19.1-3 West" (Google's spaced period), "(19.1 W.," and "19.1W." (an edition siglum after the number), the second number in a window ("Archilochus 3.2-3, 5.1-2"), and a fragment number in the snippet of a book whose title or author field names the author (Masson's edition of Hipponax). The match now closes spaced abbreviations, reads every number in the window, accepts a number inside the passage followed by an edition siglum for a fragment collection, and accepts a fragment number alone when the book's title or author field names the author; section numbers, dates and three-part numbers still do not count. Over the fourteen passages the books kept for Archilochus 5, 19 and 128 and Hipponax 32 went from 0, 1, 6 and 0 under #1389 to 4, 4, 5 and 3, with every Sallust, Josephus and Horace false hit still out.
- **Scholarship tab, articles and full-text snippets held to the same rules as books**: for a work whose title many authors share, an article or a snippet counts only when it also names the author (four reviews of an edition of Sallust's historiarum fragmenta, cited "Fragmenta 1.1-146", had come back for Archilochus, Fragmenta 1.1); the citation match now reads any number within forty characters after the work's name and keeps it when it falls inside the passage, so "Aeneid (1990) 1.5-7" cites the proem and "Aeneid 1.50" does not; a fragment collection is also cited by a fragment word ("fr. 2 W." counts for every line of fragment 2); a book's title, author and snippet are kept apart so a number in the snippet cannot borrow the title's name. Help and the Scholarship sources page say so.
- **Data operations: the twenty-two Greek and seven Latin authors of the two pull requests above installed through every store in one pass** (docs/DATA_OPERATIONS.md, 2026-12-04, evening entry): lemma caches, the Greek and Latin indexes swapped (3,024 and 1,935 texts), bigrams, frequencies, line vectors, grammar stores, 5,650 passage windows described and appended (passage index 1,019,629 to 1,025,279 windows), word index, window names, People & Places (431 new entities), reuse tables, connection map, density files, archives (Greek 3,024 files, Latin 1,829); `verify_text_coverage.py` exit 0 for all 71 files after the map, and the golden check 69 of 69 the same after 26 import consequences were re-recorded.
- **Scholarship tab, book pages cite the passage**: a Google Books result is kept only when its snippet shows the passage's number within forty characters after the author's name, the work's title or abbreviation, or, for a fragment collection, a fragment word, and the number falls inside the passage (`_book_cites_locus` in `backend/scholarship.py`; a citation of the whole fragment or book counts for its lines). Archilochus, Fragmenta 2.1 had listed five books that named Archilochus and carried a 2.1 from elsewhere (a chapter heading, Horace's Odes 2.1, a cross-reference). Help and the Scholarship sources page say so.
- **Scholarship tab, book pages for a shared title**: the Google Books search now carries the author's name in both of its queries, and for a work whose title many authors share (`Fragmenta`, `Epistulae`, `Carmina`, or any title held by three or more authors of the corpus) a book is kept only when its title, author or snippet names the author (`_names_author_if_generic` in `backend/scholarship.py`). Archilochus, Fragmenta 2.2 had listed a 1730 Sallust, Lyco's fragments and an index of Greek colour terms beside the one true hit, a commentary on the Iliad. Help and the Scholarship sources page say so.
- **Latin corpus: seventeen late antique works from seven digilibLT authors added** (36 files in `texts/la/`, 14,025 lines and 219,483 tokens in the 17 whole files: Dares Phrygius, De excidio Troiae historia; Dictys Cretensis, Ephemeris belli Troiani; Aelius Donatus, the Ars maior and Ars minor, the Excerpta de comoedia, the letter to Munatius, the preface to the Eclogues and the lives of Terence and Vergil; Fulgentius, the Mythologiae, De aetatibus mundi, the Expositio Virgilianae continentiae and the Expositio sermonum antiquorum; Nonius Marcellus, De compendiosa doctrina, with 19 book parts; Palladius, De insitione and De veterinaria medicina; Terentianus Maurus, De litteris, de syllabis, de metris), from the digilibLT TEI files DLT000115, 144, 150 to 157, 224 to 227, 368, 383, 384 and 580 (CC BY-NC-SA 3.0 IT) through `scripts/corpus/digiliblt_tei_to_tess.py`, which gains a `--mode` option for the editions' other layouts and gives the Martianus files unchanged, with the credit rows, descriptions, author dates, CTS URNs for 11 of the works, genre rows and text types; Help says 1,935 Latin files and the Downloads page 1,829 in the archive. The converter cuts a unit of more than 2,000 characters at sentence ends into pieces of about 1,500 (51 units). Three works whose TEI headers name no Creative Commons license are left out, which also leaves out the eighth author requested, Tiberius Claudius Donatus (Interpretationes Vergilianae, DLT000089; the Terence commentary of Aelius Donatus, DLT000152; Palladius, Opus agriculturae, DLT000385). Stages C to E run on production after the merge.

- **Persian and Urdu texts enter the repository** (`texts/fa/`, 26 files, and `texts/ur/`, 20 files, 1,004,371 lines in all, copied byte for byte from the production server, where the live site has served them since 2026-10-07 without git holding them). `.gitignore` now tracks the two folders and keeps out the eleven Iqbal collections from the Iqbal Demystified Dataset, which has no license file (the data release of 2026-10-19 left them out for the same reason). The site goes on serving those eleven from the server. No visitor sees anything different. Record of the operation in `docs/DATA_OPERATIONS.md`, the decision in `docs/DECISIONS.md`.
- **Latin corpus: Martianus Capella, De nuptiis Philologiae et Mercurii, added** (`texts/la/martianus_capella.de_nuptiis_philologiae_et_mercurii.tess`, 1,888 lines, 79,066 tokens, with nine book part files), from the digilibLT TEI file DLT000355 (CC BY-NC-SA 3.0 IT) through the new `scripts/corpus/digiliblt_tei_to_tess.py` (one line per numbered paragraph of prose, one per verse line, cited book.paragraph and book.paragraph.line), with the credit row, description, author date, CTS URN, genre rows and text types; Help and Downloads say 1,899 Latin files and 1,793 in the archive. Answers text request 2 of 14 March 2026, whose submitted file had its quotation marks and Greek words mangled by an encoding fault. Stages C to E run on production after the merge.

- **Greek corpus: Archilochus and Hipponax added** (`texts/grc/archilochus.fragmenta.tess`, 1,037 lines; `archilochus.fragmenta_lyrica.tess`, the Cologne epode, 58 lines; `hipponax.fragmenta.tess`, 626 lines), from the CLLG Freed Corpus files of the West (1971) and Page (1974) editions, converted with `scripts/corpus/cllg_tei_to_tess.py`, with credit rows, descriptions, author dates, CTS URNs and text types; Help and Downloads say 2,989 Greek files. Answers request issue #1380. The two Anthology epigrams in the TLG's third Archilochus file are already held in the Greek Anthology (6.133, 7.441) and are left out. Stages C to E run on production after the merge (docs/DATA_OPERATIONS.md).
- **Greek corpus: thirty-five files from twenty-two archaic and later authors added** (`texts/grc/`, 15,251 lines and 104,232 tokens in all), from the CLLG Freed Corpus (CC0 text), converted with `scripts/corpus/cllg_tei_to_tess.py`. They hold the elegists Theognis, Callinus, Mimnermus, Solon and Tyrtaeus, the iambic poet Semonides, the lyric poets Alcman, Stesichorus, Ibycus, Alcaeus of Mytilene, Anacreon, Simonides and Corinna, the fragments of Pindar and Bacchylides, and Moschus, Herodas, Xenophanes, Longinus (On the Sublime), Himerius and Musaeus, each with a credit row, description, author date, CTS URN and text type. The existing files `alcaeus.fragmenta` (the comic poet) and `theognis.fragmentum` (the historian) keep their names and display as "Alcaeus (comic poet)" and "Theognis (historian)". The converter has a new option, `--split-paragraphs`, that writes one line per paragraph for a prose division holding several and cuts a unit over 2,000 characters at sentence ends (Himerius, 478 lines instead of 60, the longest 1,993 characters). Help and Downloads say 3,024 Greek files, and Help names the new authors. The search stores follow after the merge (docs/DATA_OPERATIONS.md, 2026-12-04).
- **Data operations: Archilochus, Hipponax and Martianus Capella installed through every store in one batch** (docs/DATA_OPERATIONS.md, 2026-12-04): lemma caches, the Greek and Latin indexes swapped with their postings checks, bigrams and frequency tables, line vectors, the Greek and Latin syntax databases swapped, 398 fine and coarse plus 193 poem windows (Greek) and 596 prose windows (Latin) described on the campus gateway and appended to the passage index (1,018,442 to 1,019,629 rows), word index and vocabulary, window names, People & Places, both reuse tables, the connection map and density cache, and the Greek and Latin archives.

## 2026-12-03

- **Text requests: approving a request prepares the files for its pull request and writes nothing to the server** (`POST /api/admin/requests/<id>/prepare`, `backend/request_bundle.py`; the old address `.../approve` answers the same way). The admin panel's Approve & Add to Corpus button had written the `.tess` file into the live texts folder and run four of the twenty-eight steps of the standard procedure inside the web request, so the site held texts the repository did not, four records changed outside any commit, and the line numbers were wrong whenever the text had blank lines. The button is now Approve & prepare files: it returns the `.tess` file, the credit row, the author's dates, the provenance entry and an empty description for download, and the text goes live through the pull request and the procedure (docs/DATA_OPERATIONS.md, "Adding a text", the new intake paragraph). The Requests tab explains the route, and Help's paragraph on the Suggest a change form says how an accepted text comes in. Tests: `tests/test_request_bundle.py` (the numbering, the records, and that the route writes no file), the tab and API client tests updated.
- **Data operations: Vida's Christias taken off the live site** (RUN 15:50 to 16:04 EST, by hand, at the owner's word). The file, its lemma cache and its index rows removed, the Latin frequency, bigram and rare-words tables rebuilt, the four changed records restored from git, the Latin search cache cleared. Entry in docs/DATA_OPERATIONS.md.

## 2026-11-30

- **People & Places: a restamp mode for the inscriptions and papyri table** (`scripts/build_entity_index.py --restamp-documents --store LIVE --out COPY [--documents-dir DIR]`). The store records the sizes of the two documents indexes when its `document_mentions` table was built, and `--check` has reported the table as "built against a different documents index" since the Greek index changed on 22 October and the Latin on 24 October. The new mode copies the store, checks that every document the table links (by language and document id) is still in the current index, and writes the current sizes on the copy; no row changes. It refuses with the count and examples when a linked document is gone, and refuses an output path under /var/www. The `--check` line now names the mode. Two tests. A rebuild was measured on a copy and set aside (docs/DATA_OPERATIONS.md, 2026-11-30).
- **People & Places: a restamp mode for the mention store** (`scripts/build_entity_index.py --restamp --store LIVE --out COPY --previous-ids OLD_ids.json`). When the passage index gains only windows of uncounted scales (the whole-poem windows of 29 November, or coarse windows), no mention row changes, and the lockstep check reports only its two stale stamps (the index total and the names store's window count). The new mode checks that the previous ids.json has the stored total and the same counted-window set, window for window, as the live one, then copies the store and writes the two stamps on the copy; it refuses when any counted window was added or removed. The check now says when only the stamps differ. No change to what a visitor sees. Data operation: docs/DATA_OPERATIONS.md, 2026-11-30.

## 2026-11-29

- **Theme Search: whole-poem windows for poetry collections.** A third window scale, `poem`: one window per whole poem or fragment of 4 to 30 lines in 379 poetry collections (the Greek Anthology, Martial, Catullus, Sappho, the Persian and Urdu divans and others), 12,202 windows described and indexed beside the existing 12-line and 30-line windows, which are untouched; five long poems with poem-like references (Chanson de Roland, Seneca's Phoenissae, Attar's Mantiq al-tayr, the Shahnameh, Dante) were left out by the owner's decision, and the nine Seneca tragedies drop out by rule because their lines are tagged in five-line blocks. Cutter `scripts/corpus/cut_poem_windows.py`, inserter `scripts/corpus/insert_window_rows.py`; the `scale` parameter of the passage routes accepts `poem`. Help explains the third scale and carries the new count (1,018,442 windows since 29 November 2026), and the scope boxes the same. Measured before the install on a copy (research record): the Curtius locus amoenus query over Latin, Greek, English and Italian keeps 48 of its first 50 rows, the sixteen-query benchmark is level (49 and 49 passages judged yes of 160 in index order, 97 and 98 after the reader), the Juhnke scene test moves by two rows at most. Data operation of the same day in docs/DATA_OPERATIONS.md. Installed at the owner's decision of 29 November.

## 2026-11-27

- **Downloads, Help, About, Privacy: counts from the timed Help check of 27 November.** Corpus text archives: Latin 1,783 texts and about 64 MB, Greek 2,986 and about 124 MB, English 164, Coptic 158, Hebrew 39 (from the archive manifests; the page said about 1,890, 1,630, 160, 130 and 40). Developer files: the Latin index holds 1,783 texts at 548 MB packed (not about 1,430 and 567 MB), the Greek index 1,332 texts (not about 650), the syntax archives 1,429 and 650 texts with their archive dates, the window texts 487 MB (not 496); the indexes are about 3.2 GB packed and about 8 GB unpacked (the page said 8 GB packed). Help: Latin about 1.0 million lines (1,005,267 non-blank lines in the production folder; the page said 1.08 million). About: more than 5,300 texts (3,500). Privacy: last updated November 2026. Each count was checked by opening the archive or counting the folder on 27 November 2026.
- **Downloads page, dataset license**: the project's own datasets are CC BY-NC 4.0, as About and Terms have said since 24 October; the benchmark section's "CC BY 4.0" sentence of 30 August and the CC BY 4.0 notes on the text descriptions and the citation indexes are corrected. Decision recorded in docs/DECISIONS.md. (NC, 27 November: "CC BY-NC 4.0.")

## 2026-11-26

- **Help, About, Downloads, Privacy, the scope boxes and Tessa's facts: 20 stale statements corrected** after the first run of the monthly Help check (verified against the live API, the sources and the vendors' pages on 26 November 2026). Latin: 1,889 files, every one parsed (was about 1,830 and 1,433); Coptic 187 of 187 parsed (was 186); Persian 33 texts, about 944,000 lines (was 28); Urdu 24 texts, about 72,000 lines, with the three prose works named (was 21, 62,000); the FAQ's "92% ... August 2026" now gives 789 of 862 (March 2026) and 751 of 862 (13 November); Tessa "answers in seconds" (two sentences disagreed); Gemini's web app can add a custom connector app (Google's help, US adults, personal account, English), so the sentence calling it sandboxed goes; Claude's path is Customize, Connectors, + Add; OpenAI retires custom GPTs on every plan on 11 December 2026; About: the ETCBC/BHSA morphology for Hebrew with Stanza as fallback, 1,880+/2,980+/160+/187 texts, about 1,000,000 windows; Downloads: the methods link goes to the preprint (the drafts file is no longer in the repository); Privacy names both map tile services (the Digital Atlas of the Roman Empire and OpenStreetMap); scope boxes: about 250,000 documents (the Coptic documents phrase dropped, the API lists none), 28,612 early-journal articles; the Scholarship sources page's "What is not here" paragraph now takes the JSTOR index into account instead of listing the Classical Quarterly, the Journal of Roman Studies and nine other journals as absent (Philologus alone is).
- **Reader on a phone**: the line number and the reuse marks share one margin column (the marks under the number) instead of two, the text is one step smaller (16 instead of 17 pixels) with a half-em hanging indent instead of one em, and the Tessa tab sits low on the right edge, above the Reader's tab strip, instead of at mid-height over the text. The text column grows from about two thirds to about 85 percent of a 393-pixel screen. Wide screens are unchanged. (NC, 26 November, screenshot: "this mobile layout is a little awkward".)
- **Events, "What this search does" box**: the four sentences on the nearby inscriptions, the name check, the quote-confirmed passages and the article rating are replaced by one that names them and points to the Help section on Events, which explains each. The two sentences on where the events come from and how their passages are gathered stay, with the closing sentence. (NC, 26 November: "make that change for the events box as well".)
- **Theme Search, one text, "What this search does" box**: the eleven sentences describing the summary, the Scholarship paragraph, the five article services, the Cite links and the citation-index list are replaced by two that name them and point to the Help section, which describes each in full. The six sentences about the search itself stay. (NC, 26 November: the box read as an explanation of secondary scholarship.)

## 2026-11-25

- **Tessa reads the pages as rendered**: the Help, About, Downloads and Privacy pages are rendered with React (`npm run render:tessa`, `client/src/tessa/renderPagesForTessa.jsx`, every Help section opened in turn) to `backend/assistant/rendered_pages/`, committed, and `site_help.py` reads those copies instead of the JSX source, so a branch of the source that never renders can no longer reach her as fact (the "official Tesserae GPT" of 25 November). `renderedPages.test.jsx` fails when the copies are behind the pages. The Scholarship sources page keeps the source route because its content is fetched. The extractor lays the HTML out one tag or text per line, drops drawings, comments, long copy boxes and duplicate chunks. Help: the Latin recall line in the Languages section, "about 92 percent ... as of August 2026", now gives 751 of 862 on the code of 13 November 2026, the figure the rest of Help gives. (NC, 25 November: "feed Tessa the pages as rendered".)
- **Tessa and Help, Use with your AI**: Tessa told a reader to "use the official Tesserae GPT, with no setup" and said nothing about Claude. The sentence came from a branch of the Help page's source that never renders (no such GPT exists), because Tessa reads the page's source; the branch and its constant are removed, and a test keeps the sentence out. The plan facts are brought up to date against the vendors' help pages of 25 November 2026: Claude custom connectors are on every plan including Free (one connector on Free), so "paid plan, minimum Claude Pro" goes; OpenAI no longer lets personal accounts create GPTs and retires GPTs in Enterprise workspaces from 11 December 2026, so "Building GPTs is included in ChatGPT Plus" goes; the untested claim that the paste-in guide needs ChatGPT Plus becomes "not tested on the free plan". Tessa's connector facts say the same and answer a connector question with Claude first. (NC, 25 November, screenshot of Tessa's answer.)
- **Top row**: String Search follows Theme Search in both views (its code is now in each view's `menuOrder` in `collectionsConfig.js`; before, an unlisted code fell to the end of the row, after Help & Support). The More button no longer hangs off the right edge: `fitTabs` counts the More button when deciding whether every tab fits, and the hidden measuring row uses the semibold weight of the open page's tab, so its measure is never narrower than the row it stands for. (NC, 25 November: "string search should be after theme search in the tabs, and More is getting cut off.")
- **Research page**: a new first entry under Publications, Coffee and Scheirer 2026, "Multi-Channel Fusion Search for Coptic Text Reuse," preprint on Zenodo of 25 November 2026, under review, linked by its concept DOI https://doi.org/10.5281/zenodo.24542318, in the format of the Feature Fusion entry below it. Nothing else on the page changed. (NC asked, 25 November.)
- **Coptic data release**: the two baseline reruns of 24 November 2026 that note 6 of the article cites are added as `outputs/coptic_hebrews_psalms_baseline_latin_epic_2026-11-24.json` and `outputs/greek_hebrews_psalms_baseline_latin_epic_2026-11-24.json`, with `scripts/baseline_rerun_diag.py`; README and MANIFEST updated (48 rows), zip rebuilt (50 members). The owner raised it.
- **The connector has two standing pointers**: a line at the foot of every page ("Use Tesserae from Claude or ChatGPT: see Use with your AI") and an entry Use with your AI under More, both opening the Help section that gives the connector URL and the steps. The owner asked for a middle ground between the old banner on every page and nothing. Help says where the section is reached from.
- **Coptic data release README**, Licensing section: the pointer "see the article's Data Availability statement" removed, because the article now sends the reader to the README for the license breakdown and the README gives it. Zip rebuilt, 47 members; MANIFEST unchanged. The owner raised it.
- **String Search in the top row**, with About moved under More to keep the row's width. String Search looks a word or pattern up across the corpus and compares no two texts, so it leaves the sub-tab row of the Intertext Search page (Phrases, Lines, Rare Pairs and Rare Words remain) for its own place beside Theme Search, and the language row shows on its page. The old sub-tab address /?tab=string opens /string-search. The owner asked ("no one will think to look for string search under Intertext Search"). Help updated.
- **Coptic data release README**: the logs/ section said no result in the article depends on the experimental thematic profile. Note 15 of the article (Section 5) reports that profile's figures, so the sentence now names the row they come from (iteration 24 of optimization_thematic_wide_log.jsonl) and says that no table uses the profile and the deployed profile does not derive from it. Zip rebuilt with the same 47 members; MANIFEST unchanged. The owner raised it.
- **Intertext Search** is the new name of the Intertextual Search tab, page title, Start here panel, About page and Help sections (every place the site named the feature). The owner found the adjective awkward, and the site already uses the noun "intertext" throughout. The SCS 2027 paper title on the Research page keeps its own wording. Nothing else changes.

## 2026-11-24
- Scope boxes ("What this search does") and Help brought to the records, after the owner asked whether the Ask a Work box was current. Checked every box in `client/src/data/searchScope.js` claim by claim against the code, the stores and the dated records. Corrected: the window length (twelve lines of verse or a paragraph of long prose, not twenty lines, in the one-text and two-texts boxes); the Ask a Work measurement (the re-run of 12 October 2026 on the prose windows now in use, 15 of 15, 0.59 and 0.80, nDCG 0.71, beside the pilot of 11 October) and its missing list of articles that cite the passages found; Greek syntax (every text parsed since October 2026, not about half); the Latin fusion figure (789 of 862 in March 2026, the preprint's run, and 751 of 862 on the code of 13 November 2026, in place of "788 to 798, September 2026"); the Knauer figures (171 and 99 of 412 at 50 and 10 from the October remeasure, in place of an unrecorded 94 and 31 percent); the Theme Search band (refitted 10 November 2026 on 1,006,240 windows, 83 percent of 178 subjects, with the per-language figures of 8 October for Persian, Urdu, Hebrew and Coptic in place of "94 percent in each"); the passage index count (1,006,240 since 10 November); Events (43 passages listed by hand, precision at 20 of 0.61 with the model check); People & Places (about 74,000 names, 3,683 persons, 2,208 places, 962 peoples); Reader Scholarship (397 commentary files, the JSTOR index of 222,035 articles from 54 journals added to the three lines that omitted it, and the hand check of 200 rows, 181 and 167 of 200, in place of 58 of 60); Reuse (five languages); Line Search (common words kept when fewer than two words would remain, queries cut to their twelve rarest words); Rare Pairs and Rare Words (ranked by how many works hold the pair or word); Inscriptions (source filter, about 2,400 Coptic). Help: updated, the same statements in HelpPage.jsx.
- Coptic data release: the README is now plain ASCII. The 24 em dashes are hyphens and the 11 section signs read "Section 3.2" and so on, the form the article uses, because the file is served as text/markdown with no charset and a browser showed the dashes and section signs as garbled characters. Zip rebuilt (47 members), manifest unchanged (45 rows, no data file changed). Downloads page, V6 Evaluation Results: the Latin Benchmarks headline now reads 789/862 (91.5%), the sum of the five rows below it and the count marked in the five downloadable files (the preprint's figure). The earlier 792 was the benchmark script's own count, which runs up to three pairs above the export's because of multiprocessing (recall_summary.csv, notes column). Help: not needed, two text corrections on the Downloads page and in a release README, which Help does not describe.

## 2026-11-23
- Coptic data release: the README and the Downloads page now give the article's current title, "Multi-Channel Fusion Search for Coptic Text Reuse," by Neil Coffee and Walter Scheirer. The README's section pointers follow the article's current numbering (benchmarks §3.2, Greek diagnostic §3.3, semantic test §3.4, Besa dictionary test §3.5, top-50 precision §4.1, held-out Romans-Isaiah test §4.2, Shenoute review §4.3, licensing in the Data Availability statement). Three statements corrected: the 18 of 124 in the released Hebrews-Psalms run is the figure of the last row of the article's Table 2 (the May 2026 sweep reached 17); the strict eleven-pair subset holds five verbatim quotations and six thematic cross-references, as Appendix B says, not eleven quotations; the Greek diagnostic of Table 1 was scored on the 124 of the 849 Greek pairs with 20 or more votes. Zip rebuilt (47 members), manifest unchanged (45 rows, no data file changed). Help: not needed, a text correction in the Downloads page's Coptic section, which Help does not describe.

## 2026-11-18
- Sources and credits: a Scholarship row for Matteo Romanello's CitationExtractor and HuCit knowledge base (GPL-3.0), whose rules and abbreviations the site's citation recognition is built from; the same credit in the "How a citation is recognized" method on the Scholarship sources page and in the Help passage on the Scholarship tab. (#1353)

## 2026-11-17
- Research page: the SCS blog review of Tesserae (Yolles 2019) moved from Publications to References to Tesserae, and a space put between each publication and its link. Help: not needed, Help does not describe the Research page's lists. (#1352)
- About page: the founder's name in the history paragraph links to his University at Buffalo faculty page, as the co-founder's already did. Help: not needed, the About page's own text changes. (#1351)
- Research page: every publication links to its publisher page or DOI, five marked open access; 19 Tesserae presentations and two organized conferences added from the owner's October 2026 CV (2010 to 2028, forthcoming ones marked); 44 works citing Tesserae publications added to References to Tesserae (2016 to 2026), each verified against its Crossref record and linked by DOI. Help: not needed, Help does not describe the Research page's lists. (#1350)
- About page, What is Tesserae: the opening paragraph rewritten (owner, 2026-11-17). "Ancient literature" becomes "texts", since the corpus runs to English, Persian and Urdu and the site holds inscriptions, coins and objects; the sentences "and it still does that", "Around that search it has grown into a place to read" and the one-text-scope sentence are cut. Help: not needed, the About page's own text changes and Help does not quote it. (#1349)
- Research page added to the More menu at the right end of the top row (it was reached only from a card low on the About page or at /research since 2026-10-10, and could not be found on a phone). The About card stays. Help sentence. (#1348)

## 2026-11-14
- The fusion article preprint (Coffee and Scheirer 2026, https://doi.org/10.5281/zenodo.24206123) linked wherever the site or the repository describes the fusion method or said an article was forthcoming: Help (the settings box under How Fusion Search Works, the measured-figures introduction, the Latin invitation), About (citation paragraph), Downloads (V6 Evaluation Results introduction and the expert-ratings description), Research (Evaluation Data), CITATION.cff (references), README, docs/FUSION_ARCHITECTURE.md, docs/HOW_TESSERAE_SEARCHES.md. (#1347)
- Research page, Publications: the V6 fusion article preprint added at the head of the list, Coffee, Neil, and Walter Scheirer. 2026. "Feature Fusion for Computational Intertextuality Detection in Tesserae V6." Preprint, Zenodo, November 14, 2026, linked to https://doi.org/10.5281/zenodo.24206123. Help: not needed, Help does not describe the publication list. (#1346)
- Downloads page, Latin benchmarks: one file added, `lucan_vergil_top50_ratings_coffee.csv`, the owner's ratings on the Coffee et al. 2012 type scale of the 32 pairs among the top 50 rows of the archived Lucan-Vergil output of 10 March 2026 that are not benchmark parallels (13 of type 4, 10 of type 3, 9 of type 2), with a description on the page; the file itself is installed by copy (docs/DATA_OPERATIONS.md, 2026-11-14). Help sentence. (#1345)
- Reader on a phone: a finger moving on the results sheet (Similar, Reuse, Parallels, Scholarship, Translation) no longer scrolls the text behind it. When the sheet's body had nothing to scroll, or had reached its end, the browser passed the movement to the page; the sheet now keeps vertical drags to itself, sideways drags on the tab strip and the desktop column are unchanged. (#1344)

## 2026-11-13
- Data operation: two public-domain English commentaries installed on the Scholarship tab, read from the Internet Archive's page images by a vision model because the Archive's OCR text was unusable: John Upton (1758) on The Faerie Queene, Books III to VI (1,158 notes in four part files) and Charles S. Jerram (1877) on Paradise Regained (936 notes); credits record extended (docs/DATA_OPERATIONS.md, 2026-11-13).

## 2026-11-12
- Coptic article data release (static/downloads/coptic_article): two scripts and four outputs added, scripts/greek_two_pairs_latin_epic.py with outputs/greek_hebrews_psalms_two_pairs_latin_epic_2026-11-12.json and its scoring table (the Table 1 pair on today's code under the latin_epic profile, per-channel scores and the rarity multiplier) and scripts/semantic_ablation_lists.py with outputs/hebrews_psalms_semantic_ablation_2026-11-12.json and its three ranked lists (the semantic ablation compared list against list); README and manifest updated, zip rebuilt with 47 members.
- Data operation: the Events store's Scholarship table was relinked to the three citation indexes (16,165 to 206,225 rows, events with an article 1,130 to 1,356 of 1,485) and the 179,719 new (event, article) pairs were judged for relevance by the gateway model (179,162 verdicts, 557 left unjudged); installed 13:15 EST with backup (`docs/DATA_OPERATIONS.md`, 2026-11-12 Events entry).
- Scholarship tab and viewer: an article's printed pages are listed in page order (numbers by value, then any range or roman numeral as text) instead of the order the citations were indexed in; the viewer shows the first of them. Backend only.
- Data operation: the JSTOR citation index gained a first printed page for 112,890 of its 222,035 articles (from the running heads of the page texts, confirmed against OpenAlex and Crossref where those have a record) and a `kind` column (article, review, other) from the delivery's content types, so the Scholarship tab and viewer print "p. N" for 522,738 of the 769,269 JSTOR citations and the viewer's kind filter counts the JSTOR rows by kind. Detail in docs/DATA_OPERATIONS.md, 2026-11-12.
- Scholarship list: the read of the three citation indexes is cached once per work (ten minutes, four works held) and the scope flags of each citation are computed per request, so a second passage of the same work no longer reads the indexes again; same answers, sooner. Backend only. (#1339)

## 2026-11-11
- Coptic article data release: the README entry for the 29 Hebrews-Psalms quotations records their check against Nestle-Aland 28, Appendix III (28 of 29 direct citations, Hebrews 10:13 with Psalm 109:1 listed as an allusion at 10:12); zip rebuilt. (#1338)
- Coptic article data release (static/downloads/coptic_article): the Besa against Psalms comparison added, scripts/besa_wordnet.py and four outputs/besa_* files (the 2026-11-11 run on the deployed code with and without the dictionary channel and under the May weights), README and manifest updated, zip rebuilt with 41 members. (#1337)
- Data operations: the collected Shenoute file (shenoute.all, 19 works, 3,209 lines) added to the Coptic syntax database by copying its works' rows, installed 2026-11-11 21:37 with a backup (docs/DATA_OPERATIONS.md); the coverage check no longer exempts it from the syntax column. (#1337)
- Reader, Scholarship tab: the "See all N articles for this passage" link to the Scholarship viewer is a red button-shaped bar under the counts, with a line saying the viewer searches, sorts and filters the articles; same link, same place. (#1336)
- Intertextual Search, the "What are you trying to do?" panel: the seven answers are tiles in a grid, each with the search's name on its own line and the description under it, on a warm band with a one-line lead; same links, order, labels and Skip behavior. (#1335)
- Reader, Scholarship tab: the "See all articles for this passage" link to the Scholarship viewer moves to the summary line at the top of the column, beside the counts, where a reader sees it before the commentary. (#1334)
- Scholarship viewer: a new page, `/scholarship/view`, lists every article in the three citation indexes that cites a passage, its book or the whole work, with search over titles, authors, journals and the stored citing sentences (JSTOR sentences matched, never shown), filters for source, kind, years and journal, five sort orders, a summary by source and decade, fifty rows a page and RIS export up to 500; opened from the Reader's Scholarship tab, the Events pages and the Ask page; Help section. (#1333)
- Scholarship: a new route `/api/scholarship/list` lists every article in the three citation indexes that cites a passage, its book or the whole work, with filters (source, years, journal, kind), search over titles, authors, journals and the citing sentences (accent- and case-insensitive; a JSTOR article found through its sentence is listed with no sentence), five sort orders, paging and facet counts, one article once across the indexes. It reads every citation (the Reader tab's reader cuts each index at 5,000 rows). A first request for the Aeneid takes about 1.3 seconds on the live indexes and a repeat within ten minutes under 0.15 seconds. Backend only; the page that uses it is a separate pull request.
- Scholarship tab: a JSTOR citation lists the citing page as a printed page number when the index knows the article's first printed page (first page plus the page's index in the scan); the link opens the article on that page either way. The page table itself is installed as a data operation. Help sentence. (#1331)
- Coptic article data release: the hand-curated list of 29 verbatim Hebrews x Psalms quotations (`gold/hebrews_psalms_verbatim_29.csv`, references and English glosses) joins the release, so every evaluation set the article uses is public; the shared-runs script reads it by default, and the manifest, README and zip are updated. (#1330)
- Coptic article data release: a per-pair table for the 124-pair Hebrews x Psalms benchmark (`outputs/hebrews_psalms_benchmark124_shared_runs.csv`, longest run of shared words and lemmas in Sahidic and Greek, 94 of 124 with no three-word run in either) and the script that makes it, with the manifest, README and zip updated. (#1329)
- Data operations: the Reader density cache recomputed for all 5,017 works on the group one passage index (fingerprint 44847231-1794285111), run 2026-11-10 04:29 to 2026-11-11 00:54 with two pauses, 0 failed, peak 4.6 GB (docs/DATA_OPERATIONS.md). (#1327)
- Coptic article data release: the docstring of `sample_weight_config` in `run_optimization.py` now matches the code (the bias is rare_word 0.5x, sound 1.5x, lemma 1.25x, nothing else; it had named lemma_min1). Docstring only, no behavior change. The release manifest row and the release zip carry the corrected file. (#1326)

## 2026-11-10
- Data operations: the Latin reuse table rebuilt with the rare single n-gram rule's containment floor at 0.10 and installed on 2026-11-10 (137,734 pairs, 70,203 by the rare rule, 17.1 percent of Latin lines marked, against 343,532 pairs and 31.6 percent before); Latin and Greek now carry different floors for a written reason, line length (docs/DECISIONS.md), the run in docs/DATA_OPERATIONS.md. (#1326)
- Data operations: the Greek reuse table rebuilt with the rare single n-gram rule's containment floor at 0.15 and installed on 2026-11-10 (234,687 pairs, 36,365 by the rare rule, 13.3 percent of Greek lines marked, against 1,705,136 pairs and 50 percent before); the owner's decision from a five-setting comparison is in docs/DECISIONS.md, the run in docs/DATA_OPERATIONS.md. (#1326)
- Theme Search confidence refitted to the enlarged index: the floor of the lowest band moves from 0.060 to 0.066 and the recorded index size to 1,006,240 windows, so the provisional sentence on every answer goes; measured on the two probe sets (83.0 percent right over both, 78.7 at the old floor). Decision in docs/DECISIONS.md. (#1326)
- Events pages: an event lists up to fifty citing articles (the ones the relevance check marked relevant first, newest first within that, by passage rank after that), grouped under the passage they cite, with a count of the rest and a link to the Reader's Scholarship tab; the route returns the total before the cut and takes a `scholarship_limit` (default 50, at most 500). The year is parsed from the citation text, since the table keeps no year column. Help updated. (#1323)
- The standard text-import procedure (docs/DATA_OPERATIONS.md, step 26) now ends with a look at the Help table "What each language has" and the removal of its hour-long cache file after an install. (#1326)
- Help: a new section "What each language has" shows, for every language the site serves, which of twelve capabilities are in place (texts, dictionary forms, grammar parse, scansion, passage windows, names and People & Places, translations, the reuse table, the connection map, documents, dictionary lookup, cross-language search) as red, half-red and gray dots with counts on hover, read from the installed stores by the new `/api/scope/capabilities` route (cached an hour in the process and in a file), and names the Requests page for anyone who wants to fill a gap. (#1320)
- Performance: the passage index no longer holds every window's description in every web worker's memory. Per-window facts (work, language, scale, whether it has a gist) sit in compact arrays, and a description is read from `descriptions.jsonl` by byte offset when a request needs it, behind a 20,000-entry cache. Measured on the 1,006,240-window index with the worker memory probe (line searches left out): private memory after the same requests fell from 4,719 MB to 585 MB (index load 4,321 MB to 169 MB), and request times are unchanged within noise. Every one of 25 passage, theme, reader and map requests answers identically before and after (new `scripts/review/passages_testclient_record.py`). (#1319)
- Data operations: 103 People & Places entries from the group one build that are not names (geometric point labels such as ΒΞΓ, scholia sigla such as MoSCHOP, all-capital iota-adscript words) removed from the live store with `scripts/entities/drop_label_tokens.py` (new) on 2026-11-10. Record in docs/DATA_OPERATIONS.md. (#1326)
- Data operations: the 1,025 Greek works of the CLLG Freed Corpus group one (1,351 files, 1,127,684 lines) carried through every search and content store on production, 2026-11-09 14:36 to 2026-11-10 04:48: lemma caches, the Greek index (2,986 texts), bigrams, line vectors, the grammar parse (every Greek file), 275,848 passage windows described and encoded (1,006,240 windows live), word index and vocabulary, window names, People & Places, the Greek reuse table, the connection map, the Greek text archive. Record in docs/DATA_OPERATIONS.md. (#1326)
- Help: the Greek corpus paragraph, the syntax coverage box and the parsing FAQ now say every Greek file is parsed (2,986 files, about 1.8 million lines) and describe the November 2026 additions. (#1326)
- People & Places new-works builder: a new name id already in the store (the 2026-10-25 run filed 2,344 `nm:KEY:nN` ids and a later run numbers its clusters from 1 again) gets a run suffix instead of failing the build; test added. (#1326)
- Coverage check: a whole work whose windows belong to its parts, when every part is under the ten-line window minimum, is exempt from the connection map column as it already was from the window columns. (#1326)
- The Scholarship tab lists an article held by more than one citation index once (one key function, `article_key`: the JSTOR stable id, else the DOI, else normalized title and year; EJC sentences kept) and lists up to forty articles from each index instead of cutting the combined list at forty, which had dropped the pre-1923 articles with sentences. The Events relink script reads the JSTOR index too (`--jstor-index`). Help text updated. (#1316)

## 2026-11-09
- Data operations: the three citation indexes rebuilt with recognizer rounds 9 and 9b and installed on 2026-11-09 (EJC 43,353, MUSE 29,895, JSTOR 769,269 citations). Record in docs/DATA_OPERATIONS.md. (#1326)
- Citation recognizer round 9b, after reading the round 9 rebuild: the De inventione context needs "inventione" (the word "inventory" had satisfied it), the parser no longer reads "il" or a lowercase "li" as a Roman numeral (the Italian "Per il" had survived as Pericles 49 when Plutarch was named nearby), and a Eutropius locus beyond the Breviarium's ten books is dropped. (#1326)
- Citation recognizer round 9, from the JSTOR index audit: a bare Per. needs Plutarch named ahead unless the locus has two levels (the Italian "Per il" had been read as Pericles 49), a bare inv. needs Cicero or the title named ahead (museum inventory numbers had been read as De inventione), and Eutrop. without Claudian named is Eutropius's Breviarium. Three context rules, no code change; the three indexes are rebuilt with them. (#1326)
- Data operations: the JSTOR citation index (773,047 citations from 222,035 articles of 54 classics journals, 1832 to 2025, read under JSTOR's text-analysis terms) installed as the third index on 2026-11-09; shown as citation and link only. Record in docs/DATA_OPERATIONS.md. (#1326)
- The pull request classifier reads the file list from a file, not the environment: a 1,397-file corpus import had failed the check with "Argument list too long". (#1309)
- CLLG Freed Corpus group one staged: 1,025 Greek texts (13.1 million tokens; 1,351 .tess files with 326 part files, 1,127,684 lines) converted from the CC0 TEI of the TLG CD-ROM E release (Aristotle commentators, Byzantine historians, fragments of the Greek historians and comic poets, scholia, medical writers, Christian writers) by the new `scripts/corpus/cllg_tei_to_tess.py` and `cllg_tier1_convert.py`. Page-cited editions are filed one printed line per .tess line, cited page.line. 36 of the group's 1,061 files are left out (15 comic titles with no text, 8 probable duplicates of texts we hold, 13 editions of 1930 or later: Beckby's Anthologia Graeca epigrams and Jacoby's FGrH volumes 3B and 3C). `validate_tess.py` gains `--edition-order` for citations that follow the print. Credit rows, descriptions, dates and Help come in the metadata pull request for this import. (#1326)
- CLLG Freed Corpus group one, records for the 1,025 Greek texts staged in #1307: 1,025 credit rows in `backend/text_sources.json` (print source from each TEI header, CC0 text with CC BY 4.0 metadata), 1,025 descriptions in `data/text_descriptions.json`, 651 author date entries and 27 work date entries in `backend/author_dates.json`, display names for 439 files in `backend/text_metadata_overrides.json` (scholia, anonymous commentaries, the Greek Anthology Appendix, authors that share a name, spurious and doubtful works marked), a row in `data/sources_credits.json`, and the Greek figures in Help and the search scope boxes brought to 1,927 works in 2,987 files (the Greek translation share falls from about 79 to about 20 percent, and the parsed share to 1,635 of 2,987 files). (#1308)
- Scholarship: a JSTOR article's link opens on the citing page (the stable link with ?seq=, since the delivery carries no printed page numbers) and no page number is listed for it. (#1326)
- Scholarship: a third citation index, the JSTOR text-analysis delivery, read when TESSERAE_CITATIONS_JSTOR names its file. Its articles are listed as citation and link back to JSTOR with no sentence, at JSTOR's request; the Scholarship-about page and Help say so. (#1326)

## 2026-11-08
- Reader word lookup follows "see X" cross-references as well as "v. X" (Autenrieth writes "Πηληϊάδης: see Πηλείδης"). (#1326)
- Reader word lookup: a form none of our tables knows (ψυχὰς, πολύτροπον, Πηληϊάδεω in Homer's first lines, amavisset) is parsed by Logeion and its headword looked up, so the entry comes back where the Wiktionary line "accusative plural of ψυχή" or nothing did. A short entry that only points at another (Troia, "v. Tros"; Διός, "gen. of Ζεύς") now carries the entry it points at after it. For Greek the two Homeric lexicons, Autenrieth and Cunliffe, answer when LSJ and Middle Liddell have nothing (the patronymics Πηληϊάδης and Ἀτρεΐδης). (#1326)
- Reader word lookup for Greek reaches the LSJ entry: the Greek lemma table is spelled without accents or breathings (μηνιν gives μηνισ) and the dictionary answers only the headword as spelled (μῆνις), so the first word of the Iliad and most inflected Greek forms found no entry. A new table, data/lemma_tables/greek_headwords.json (63,230 stripped spellings to their accented LSJ headwords, from the Perseus text of LSJ, CC BY-SA, built by scripts/corpus/build_greek_headwords.py), bridges the two; a grave accent is read as the acute, and the spelling in the text leads when it is itself a headword (θεά before θέα). Of fifteen words from the openings of the Iliad and Odyssey, thirteen answer with their LSJ entry where six did before. (#1326)
- Reader word lookup finds names: Lewis and Short and LSJ file names under a capital (Troia, Iuno, Ἀχιλλεύς) and answer nothing to the lower-case form the lemma table gives, so "Troiae" in the first line of the Aeneid found no entry. Each spelling is now tried with a capital as well, and the entry, lemma and link come back in the dictionary's spelling. (#1326)
- Reader word lookup takes the whole word: a drag over some of a word's letters ("irumq" out of "virumque") used to search and look up the fragment, and with the browser's highlight hidden nothing showed that only a few letters were swept. A sweep inside one word now names the whole word, in Word mode the letters being swept show in red while the drag lasts, the line loses its pink band so only the word reads as selected, and a click after a marked word marks the right letters (the offsets were counted from the wrong text node). Help updated. (#1326)
- Reader word lookup is one switch, "Look up words", filled red while on; in that mode every word clicked opens its entry, and pressing the switch again returns to Line (the earlier "Look up" button sat unlit while the mode was on). A spelling that heads more than one dictionary entry (labor, to slip, and labor, toil) now shows each entry in turn, where the first alone was shown before. Help updated. (#1301)
- Reader Word mode holds: with the toolbar on Word, the clicked word is marked in its line, its dictionary entry opens at once, and each click on another word opens that word's entry; a click no longer drops the toolbar back to Line while Word is on. "Look up a word" opens the entry for the word already clicked. Help updated. (#1300)
- Reader Look up from one click: a plain click on a line now also records the word under the pointer, so the toolbar's Word scope and Look up work on it without a double-click (the browser's own highlight is switched off in the Reader, so a double-click gave no visible sign that it had taken). A click still seeds Line; "Look up a word" switches to Word for the clicked word. Help updated. (#1299)
- Reader Look up, two fixes after the first use: the button is in every state of the toolbar (with a line or passage selected it reads "Look up a word" and switches to Word, where the hint now says the double-click looks a word up), and a Latin word is lemmatized the way the table is keyed (v read as u, j as i) and without a final -que, -ve or -ne when the whole word has no entry ("inferretque" is looked up under "infero"; -ve and -ne come off only when the base is a known form). The answer names the enclitic taken off, and for Latin the dictionary spelling with v ("vir" for the table's "uir") is the one tried and returned. (#1298)
- License records corrected for 46 rows of `backend/text_sources.json`, no text changed: Sulpicius Severus (4 rows, the URL pointed at the wrong text group, csel-dev stoa0261 is Sidonius; now stoa0270, CC BY-SA 4.0 from the TEI headers), Gorgias of Leontini (4 rows, First1KGreek TEI headers, CC BY-SA 4.0), SBL Greek New Testament (38 rows, the license string now cites sblgnt.com/license, CC BY 4.0). Rows labeled `unknown` go from 90 to 82; the rest are listed in docs/DATA_OPERATIONS.md. From the comparison with Nabu's license register.
- Every passage, result and text the connector returns now carries its license class (public-domain, cc-by, cc-by-sa, cc-by-nc, cc-by-nc-sa, noncommercial, academic-only, restricted, unknown) and a one-line credit, from one lookup in `backend/text_license.py` over `backend/text_sources.json` and the restricted-texts registry (tools changed: list_texts, line_search, string_search, theme_search, get_passage, describe_text, similar_passages, theme_compare, find_mentions, and source_license/target_license on rare_pairs, rare_words, compare_texts, fusion_search, cross_language). The Reader's About panel shows one License row. The restricted fields are unchanged. No change to any text or label.
- Dictionary lookup in the Reader and the connector: a new route `/api/define?word=&language=` lemmatizes the word and returns the lemma, the definition, the dictionary's name and a link to the full entry (Lewis and Short for Latin and LSJ for Greek through Logeion, falling back to the rare-word pages' Wiktionary and Perseus fetchers; the English dictionary API for English; the external dictionary link alone, definition null, for Coptic, Hebrew, Persian, Urdu and Arabic). Results are cached in `cache/definitions/<language>.json`, 50,000 entries at most per language. The Reader's selection toolbar gains "Look up" beside the word search, and the connector gains a `define` tool. Help updated. No change to result cards or Browse pages.
- A passage can be asked for by CTS URN, the citation form Perseus, Scaife and the Open Greek and Latin repositories use. `GET /api/passages/by-urn?urn=urn:cts:latinLit:phi0690.phi003:1.1-1.7` returns the same answer as `/api/passages/lines` for Aeneid 1.1 to 1.7, plus `urn` and `resolved` (language, text file, locus); 400 for a string that is not a CTS URN, 404 for a work Tesserae does not hold or a locus the text lacks. The connector's `get_passage` takes an optional `urn` in place of `work` and `ref_start`, and its passages, `list_texts` entries and Theme Search and Similar Passages results carry a `urn` when the table has one. The table is `data/cts_urns.json` (1,250 entries: 465 of 765 Latin works, 785 of 903 Greek works, folded from parts; 1,065 of 1,889 Latin files and 1,248 of 1,635 Greek files), filled by `scripts/corpus/cts_urns.py fill` from the Perseus and Open Greek and Latin inventories (canonical-latinLit, canonical-greekLit, First1KGreek, csel-dev) by author and title, then by the Perseus hopper document id in the credit row. Works in no inventory (mostly medieval Latin and Latin Library texts) are left out and listed. `verify_text_coverage.py` gains a required `urn` column (la and grc; `n/a` for other languages), and `docs/DATA_OPERATIONS.md` gains step 3b. Help gains one line in the connector section. Nothing else changes for a visitor.

## 2026-11-07
- Every text's prose or poetry label is now recorded in one table, `data/text_types.json` (#1293; 4,125 entries after the production texts folder was read in, one per `.tess` file), and `detect_text_type` reads it after the overrides file. The name markers and line-length rule remain, but only propose a value for a new text (`scripts/corpus/text_types.py fill`); `verify_text_coverage.py` gains a required `type` column. No label changes on the live site.
- Upload Your Text reachable from the More menu (#1292, continuing #1291): the page had no menu entry since the Help reorganization of 2026-10-19; it now sits under More by its own name, and Help lists it under Reference & tools.
- Prose and poetry labels live (#1289, issue #1288): 82 texts change label on the live site (51 Greek, 17 Latin, 14 Hebrew Bible books), which sets their word-distance limit in Line Search and the matcher. No index or cache rebuild; three cached Hebrew searches removed and re-run; eight golden records re-recorded (corpus listings and one Petrarch line). Data operation recorded in docs/DATA_OPERATIONS.md.

## 2026-11-04
- Greek corpus: the remaining stray breathing and accent marks on consonants, spaces and non-Greek characters are removed from 394 Greek texts, 6,781 lines, 10,445 marks (#1290, issue #1137, the broader follow-up to #1133). A mark that stood before a capital vowel is moved onto it (Sappho fr. 111 Ὑμήναον). The script `scripts/fix_stray_marks_broad.py` edits only the marked positions and leaves each line's normalization form as it was. Data operation: the lemma caches of the 394 files rebuilt and the files reindexed in the Greek index; run record in docs/DATA_OPERATIONS.md.

## 2026-11-03
- Hebrew Bible typed prose or poetry by book (#1288, part 1): the 14 books set mostly as verse in the critical editions (BHS), namely Psalms, Proverbs, Job, Song of Songs, Lamentations, Isaiah, Hosea, Joel, Amos, Obadiah, Micah, Nahum, Habakkuk and Zephaniah, are poetry; the other 25 (the Torah, the Former Prophets, the Writings in prose, Ecclesiastes, Jeremiah, Ezekiel, Jonah, Haggai, Zechariah and Malachi, whose verse and prose are mixed or mostly prose) stay prose. Each book has a `text_type` in `backend/text_metadata_overrides.json`; before, the `bible` prose marker typed all 39 as prose. A poetry book takes the poetry word-distance limit in search (10 rather than 4).
- Latin and Greek works typed prose or poetry correctly, from an audit of all 3,518 files: 35 verse files were typed prose and 26 prose files poetry. The prose marker `fall` (meant for Gibbon) is removed, which types Quintus Smyrnaeus's Fall of Troy (15 files) as poetry; Petrarch's Africa, Gregory of Nazianzus's Christus Patiens and Ausonius's Commemoratio Professorum Burdigalensium, caught by the markers `petrarch`, `gregory` and `galen`, are poetry by override, as are verse works whose files hold a whole poem or book on one line (Orientius, Paulinus of Pella, Paulinus of Périgueux, Claudius Marius Victor, Sedulius's hymns and the Carmina ad Sedulium spectantia, Ausonius's De XII Caesaribus and De Bissula, Babrius, Pseudo-Scymnus, Dionysius son of Calliphon, the Aetia, Epicharmus and the Orphic fragments). Prose split into short entries is prose by override: the 18 Greek New Testament books the line rule had typed poetry (now all 27 are prose), Septuagint 1 Chronicles, Julius Obsequens, the Bordeaux Itinerary, the Stadiasmus, Hero's Geeponicus, the Nicomachus excerpts, Eucherius's Formulae and Priscillian's Canones.
- Septuagint typed prose throughout (#1288): every book of the Greek Old Testament (55 files) is prose, the poetic books and verse prophets included, because the Septuagint is a prose translation; the Vulgate already was, by the `jerome` marker. A new `septuaginta` prose marker replaces the line-length rule, which had typed some books poetry and others prose by how the verses happened to be split, and the 1 Chronicles override it makes redundant is removed. These books take the prose word-distance limit in search (4 rather than 10).

## 2026-10-29
- Coptic works dated by a stated rule: the 21 Coptic works that had no era or year (eleven saints' Lives and other anonymous works, eight pseudonymous homilies, Theodosius of Alexandria and the documentary papyri) now carry both. Each year is the midpoint of the earliest and latest possible dates, and each note gives the basis. A new Coptic era, Medieval Coptic, covers years after 700.
- Coptic names found inside bound groups: the Coptic pass of `scripts/corpus/build_window_names.py` now also reads the names from the parse (the PROPN part of a bound group such as ϩⲓⲉⲣⲟⲩⲥⲁⲗⲏⲙ inside ⲉⲧⲃⲉⲧϩⲓⲉⲣⲟⲩⲥⲁⲗⲏⲙ), joined to the old whole-word match; `--coptic-only LIVE OUT` replaces only the Coptic rows of a copy. Coptic name pairs 17,094 to 54,154, windows with a name 8,806 to 13,310. New files PREPARED, not yet installed (docs/DATA_OPERATIONS.md).
- Coptic labels: thirteen literary works filed under "Sahidic Coptic" beside the Bible books (the Gospel of Thomas, Pistis Sophia, the Mysteries of John, the Encomium of Mercurius and nine saints' Lives) are listed under "Anonymous", as Coptic Scriptorium gives no author; the Gospel of Thomas and Pistis Sophia are dated Early Coptic (350) by their 4th-century manuscripts, the others carry no date rather than the Bible's.
- Coptic Bible books carry an era: the Sahidic books Early Coptic (300) and the Bohairic books Early Coptic (350), dated by the translation as the Septuagint and the King James Version are. The 153 books had none, so the era filter could not select them, and the older Bohairic entry (900, the manuscripts' date) disagreed with the Map's 300.
- Data operations: connection map and Reader margins rebuilt over the 730,392-window passage index, so the 34 Coptic works added on 2026-10-28 appear on the Map and in the Reader margin.

## 2026-10-28
- Data operations: the new Latin and Greek syntax databases swapped in, and the reuse tables rebuilt for Latin, Greek, Persian and Urdu, so every work added since each table was built has its reuse marks.
- Coverage check: a work absent from its language's reuse table counts as covered when the table was built after the text last changed, since the table lists only lines that another work repeats.
- Coptic passage windows: 34 Coptic works that had none (Acts of Pilate, Gospel of Thomas, the Bohairic Psalms, Sahidic Proverbs and Daniel, fourteen Shenoute works, Theodosius of Alexandria and others) have 2,471 windows, described on the campus gateway (GLM 5.3 Flash) and encoded (multilingual-e5-large), built on copies with the word index, vocabulary, window names and People & Places rows; scripts in `scripts/corpus/coptic_windows_2026-10-28/`. The seven whole-collection files (`bohairic.bible`, `bohairic.nt`, `bohairic.ot`, `sahidic.bible`, `sahidic.ot`, `sahidica.nt`, `shenoute.all`) are listed in `scripts/corpus/coverage_exemptions.json` as not applicable for the window, description, vector, connection map and index columns. The stores are swapped in separately (docs/DATA_OPERATIONS.md).
- Syntax parses for every Latin and Greek file: scripts under `scripts/syntax/` plan, parse (local LatinPipe for Latin, Stanza for Greek), build and check two new database files, `syntax_latin.db` (1,889 of 1,889 live files with a parse, from 1,281, the restricted and withheld texts parsed locally) and `syntax_greek.db` (1,635 of 1,635, from 577), and rekey old rows stored under a ref the channel never read. The Greek `syntax_source` row names the package the rows were made with (perseus). The files are prepared, not yet swapped in (docs/DATA_OPERATIONS.md, 2026-10-28). Help gives the new figures. Measured effect on search in docs/DECISIONS.md.
- Coverage check: `scripts/corpus/coverage_exemptions.json` lists works confirmed to lack a store, with the reason (23 short Latin, Greek and English works that name nobody), and the checker reports those columns as not applicable for them.
- Data operations: People & Places and Similar Passages names for eleven Persian and Urdu works added since the names were built, among them the Gulistan, Kalila va Demna, Ab-e Hayat and the three new rekhta poets.
- Data operations: line vectors for 31 Latin and Greek files rebuilt and installed (two were out of step with their texts, about ten had edited lines), and lemma caches built for 163 Coptic texts that had none.
- Coverage check: the line-vector column compares the vector rows with the lines that carry text, the rule the vector files follow, so a heading tag with no text no longer reads as a missing vector.
- Coverage check: `scripts/corpus/verify_text_coverage.py` now also checks the grammar parse (syntax), People & Places (names), Similar Passages names (wnames), the Theme Search word index (descfts) and the reuse table (reuse) as required columns, and reports Latin verse scansion (meter) and author and title labels (label) as optional columns to read. Read only; the checks follow the standard procedure in docs/DATA_OPERATIONS.md.
- Records: `docs/DATA_OPERATIONS.md` gains "Adding a text: the standard procedure", the 28 steps every new text goes through, from the license check to the coverage check, including the grammar parse, People & Places, the reuse table, scansion and Help.
- Help: the Hebrew and Persian or Urdu typing answers name the keyboard settings themselves instead of pointing to the Greek answer above, so each reads whole when the assistant quotes it alone.
- Meter: Martial's De Spectaculis lines find their Musisque Deoque scansions. Its line tags (`mart. libe. 1.1`) were not parsed by the Martial branch of the scansion lookup, so its 220 scanned lines never counted toward the metrical patterns boost.
- Help covers all seven live languages where it had named only some: People & Places and its overview now say they cover every language (they did already), the Reuse tab names the five languages with reuse tables, the rare-word cutoff is given per language, and the Coptic and Hebrew sections no longer list the others. The syntax question becomes "Which languages does syntax matching work for?" with current figures (Coptic 186 of 187 files, Latin 1,281 of 1,889, Greek 577 of 1,635; English, Hebrew, Persian and Urdu not parsed). The meter answer says which languages do not weigh meter, and two typing questions join the Greek one, for Hebrew and for Persian or Urdu.
- Help: every page of the site that Help names in its text (Text Credits and Provenance, Sources, About, Downloads, Terms of Use, Privacy, Upload Your Text, Events, Coins, Objects, Inscriptions & Papyri, People & Places, Theme Search, Line Search, String Search, Browse Corpus, Repository) is now a link, as is every other Help section it names (Search Settings, Stoplists, How well does it work?, Coptic Search, Coins, Theme Search, One text), and the repository's changelog and data-operations record on GitHub.
- Reader, Reuse tab: the possible-echoes heading puts works first ("5 works with 9 passages"), starting with the figure the box beside the line shows.

## 2026-10-27
- Reader, Reuse tab: the possible-echoes heading gives passages and works ("9 passages in 5 works"), so it matches the dashed box beside the line, which counts other works. Before, the heading gave only the passage count, and a box of 5 beside a heading of 9 looked like an error. Help explains the two counts and lists Persian and Urdu among the languages with boxes.
- Author labels: Martial's De Spectaculis is listed under Martial with the Epigrams, no longer under a second author "Martialis". Ten Coptic works whose file names had been split into an author and a title get proper labels: seven anonymous works under "Anonymous" (Acts of Pilate, Apophthegmata Patrum, Book of Bartholomew, Dormition of John, Lament of Mary, Martyrdom of Victor, Magical Spell on Papyrus), the encomium on Elijah under Stephen of Hnes, and the homily on repentance under Pseudo-Chrysostom. Each keeps its era and date. The change is in `backend/text_metadata_overrides.json`, with the matching credit rows in `backend/text_sources.json` retitled. Work ids, indexes and caches are unchanged.
- Theme Search: the reader service can order its passages by token length (`READER_SORT=tokens`) and score them in batches of 4, which took the reader from 4.9 s to 3.1 s per search offline with the same page order on all 18 distinct probe searches (scores differ by under 6e-7). Searches took 6.8 s end to end before and 4.5 s with the setting. The web side's work-name lookups are remembered (results byte-identical, ranking 0.34 s to 0.27 s). The setting takes effect when the reader service's drop-in is changed.
- Large comparisons run on the first click: a pair under the 100 million line-pair limit no longer waits behind a confirmation panel. The search starts at once, and a line above the results gives the line pairs and the time expected, with a link "Compare chosen books instead" that stops the run and goes to the book menus. Pairs above the limit still stop with the choice of books or a prepared file. The Search Method note and Help are reworded to match.
- Text selector: an author with a single work has it chosen at once, so Find Parallels is ready without a second click.
- Live comparisons now run up to 100 million line pairs (the limit was 12 million). The whole Aeneid against the whole of Lucan, 79.8 million pairs, took 350 s offline at a peak of 7.2 GB, about nine minutes live. The estimate's constants are refitted to four offline runs (40 s, 2.0 s per part, 2.6 s per million pairs, each run within 18 percent), and the messages that said a large comparison takes about an hour (the too-large panel, the answer the connector reads, the prepared-file page and Help) now say what is true. Pairs above 100 million are still offered by book or as a prepared file.
- Large comparisons, round three: the parts of a large comparison run in two worker processes, where one process ran them one after another. The three reference pairs went from 184 s, 204 s and 139 s to 94 s, 118 s and 82 s offline (three processes 76 s, 98 s and 70 s), with byte-identical results for Latin and for Persian with the floor change set aside (the same random seed gives the same 5,000 rows, field for field) and the same peak memory of 6.0 to 6.2 GB. A comparison that is cancelled stops its workers within one second and leaves no process behind, and a worker that stops or fails ends the comparison with a plain message. A comparison runs in one process when under 12 GB of memory is free. Forks wait for any matrix product running in another thread of the web worker (`backend/fork_gate.py`), because a fork that lands inside one can hang. `/fusion-estimate` is refitted to 72 s plus 1 s a part plus 1.2 s per million pairs.
- Persian, Urdu and Arabic: the semantic channel's floor, a percentile of the pair's own similarities, is now set once from the whole pair before a large comparison runs in parts. Each part used to set it from its own lines, so splitting moved the floor and the scores (Rudaki against Khayyam, semantic channel alone, had 1,098 of 2,270 shared rows that differed by up to 0.013, and the part run returned 2,340 rows against 2,430 whole). A part run now equals a whole run on both test pairs, with no row different. This changes results for large Persian, Urdu and Arabic comparisons by design, and the Persian answer-poem (7 of 7 in the top 10) and Urdu shared-refrain (1, 3, 6 and 10 of 23 in the top 1, 10, 50 and 100) benchmarks are unchanged. Latin and Greek are unaffected.
- Comparison estimate: the time shown before a large comparison carries a live factor of 1.5 over the offline fit, measured on three live runs of 2026-10-27.
- Comparison estimate: decides the meter setting the way the search routes do, so the page no longer shows the large-comparison warning for a cached prose pair it would answer at once.
- Large comparisons, round two: the passage-context confirmation that closes a comparison looks windows up from a table prepared once per work, finds a window's row in a dictionary, and reads each window's vector once. On the Persian pair it went from 64 s to under half a second, and the same window is chosen for every selection (45,374 lookups on the production index compared with the old scan).
- Large comparisons: the reference parsers and the short-locus formatter remember their answers, which saves 4 to 8 percent of a run.
- Large comparisons: the overlap removal compares each window only with the kept windows on its own line pairs, where it compared it with every kept window on one of its target lines (100 million comparisons on the Persian pair). The single-line window penalty lowercases each row's tokens once, and the pair table reads each pair's entry once per result.
- Large comparisons: Python's garbage collector runs far less often while a comparison runs in parts, and is set back afterwards. It had been walking every kept row, about three seconds of every ten-second part.
- Large comparisons: the three reference pairs went from 372 s, 341 s and 246 s to 174 s, 205 s and 138 s offline, with byte-identical results (the same random seed gives the same 5,000 rows, field for field) and the same peak memory. `/fusion-estimate` is refitted to 70 s plus 4.75 s a part plus 2.25 s per million pairs for a search in parts.
- Comparisons that must wait say so: the concurrency gate reports each waiting request's place in line (shared by all worker processes) and the poll route answers `status: queued` with the reason, the seconds waited, the place in line and the wait limit, where it answered "running" before. The page shows "Waiting to start" with the same line, and when the wait limit runs out both routes give a plain message (and the poll route a 503 with `code: queue_timeout`) in place of the raw exception text. The connector, the API documentation and Help describe it.

- Large comparisons: a channel that has finished is collected at once, where it waited for a once-a-second timer, and the part-by-part preview merges only the new part's rows into a running list of 500, where it merged every kept row after every part. The Persian pair of Hafez and Iqbal (11.9 million line pairs) went from 982 s to 353 s offline, and the Aeneid against Punica part 1 from 857 s to 343 s, with the same top 5,000 rows. The `/fusion-estimate` seconds now follow the number of parts (16.1 s a part plus 2.4 s per million pairs for a search in parts), so the page's warning gives about the time the search takes.

## 2026-10-26
- String Search: the API documentation (`backend/blueprints/api_docs.py`) and the connector tool `string_search` (`backend/blueprints/mcp_http.py`) now carry the `spelling` choice (`variants`, `strict`, and `points` for Hebrew), the `matching` block and `match_note`; the connector passes `spelling` through to the search.
- Form channel (Persian and Urdu): the rhyme of a ghazal is now the longest ending, two to six letters, that its rhyme words share, where a two-letter ending used to make Wali's -lī and Mir's -ālī the same rhyme (request issues 1231, 1233, 1234). A refrain shared with a rhyme that is the ending of the other's scores as a partial rhyme at the refrain-only base, each rhyme word and rhyme phrase both ghazals use adds a bounded bonus, and the result card's Rhyme badge shows the tier, the shared rhyme words and a meter note (not available for Urdu). The corpus signature tables `form_signatures_fa.json` and `form_signatures_ur.json` are rebuilt for the new rhymes. The Urdu refrain benchmark (23) and the Persian answer-poem benchmark (7) do not regress. Help describes the rule.
- Data operation: the three Urdu works of Fa'iz, Abru and Hatim installed (texts, lemma caches, index, bigrams, frequency cache, 659 described windows with campus GPU vectors, line vectors, description indexes, connection map); run record in docs/DATA_OPERATIONS.md.
- Urdu: Fa'iz Dehlavi, Shah Mubarak Abru and Hatim from Urdu Wikisource staged (three works, 2,836 lines, planned and not installed), with their credit rows, descriptions and era entries, and Help's Urdu holdings updated for the day they are installed. The staging scripts fetch a given list of Wikisource pages, convert poems to .tess, and prepare and assemble the GPU encoder's inputs. The staged lemma-cache builder now registers the plugin languages.
- String Search: a third spelling choice for Hebrew, Vowel points kept (`spelling=points`), honors the vowel points and the shin and sin dots you type and ignores only the cantillation accents, meteg, rafe and the two puncta, results found only because of an accent carry the note `accents ignored`, the rules label is now `string-fold-2`, and Help describes the choice (`backend/string_fold.py`, `backend/wildcard_search.py`, `client/src/components/search/WildcardSearch.jsx`).
- String Search: Persian, Urdu, Arabic and Hebrew match spelling variants by default (vowel marks, kaf, yeh, heh and hamza-alef code points, tatweel and direction marks; a space, a zero-width non-joiner or nothing between the parts of a compound), with an Exact spelling choice (`spelling=strict`) that matches the characters as typed; a stray space or non-joiner at the edge of a query is trimmed in both modes, results say why they matched (`match_note`), the response and the CSV export carry the query as typed, the mode and the rules label `string-fold-1`, and Help states the rules (`backend/string_fold.py`, `backend/wildcard_search.py`).

- Security header: the application's Strict-Transport-Security max-age now matches the web server's (63072000), so a response no longer carries two values; browsers read the server's header first, so nothing changes for visitors.

## 2026-10-25
- Search log: Theme Search, Similar Passages and Compare Works write a row each (scope, works, question, result count, reranker); an `internal` flag marks the server's own requests (backfilled over 1,780 rows), connector calls carry the caller's address and are never internal, the admin usage counts leave internal rows out, and `scripts/review/usage_report.py` prints the outside figures; the Privacy page and Help now state what the search log holds (#1240).
- Restricted texts: Augustine's De doctrina christiana (augustinus.it, all rights reserved) joins the registry and leaves the repository tree, with its credit line beside every passage; the Downloads page and Help state why the Musisque Deoque, Corpus Thomisticum and augustinus.it texts are searchable but in no public archive; the ignore-block script writes one rule pair per text and says to run it on the checkout that holds the files.
- Passage index: every window in the live store is now described and indexed (12:45 to 13:54): 4,557 windows of Thucydides (3,577 fine and coarse), Salutati's De laboribus Herculis (937), Cicero's De legibus (42) and one Celsus window that a scan of the window store against the index found undescribed, described on the gateway model (the Celsus window by hand, the gateway refusing it), encoded on the campus GPU and appended (722,705 to 727,262, the store's own count); word index, vocabulary and connection map rebuilt, twelve golden records re-recorded for the counts and fourth-decimal baseline shifts.
- People & Places: 50 rule-based headings (an inflected first form folded to its nominative, Childeberthum to Childeberthus) and the Polyxena repair installed 10:42; the fourth regroup pass over the names new on 2026-10-25 (497 splits, 32 of 40 right on a sample) stays on a copy pending a decision (#1223).
- Greek cleanup installed (10:20 to 12:03): the 71 cleaned texts of 16 works in every store (lemma caches, line vectors re-encoded on the campus GPU, the Greek index, window rows, 1,539 passage descriptions replaced, bigrams, the frequency cache rebuilt offline), then the word index, vocabulary, names store and connection map rebuilt once for the day's two installs (#1220).
- Persian and Urdu: the ten works staged on 2026-10-24 installed (03:12 to 10:08): Rumi's Masnavi, Saadi's Bustan and Gulistan, Attar's Mantiq al-Tayr and Tazkirat al-Awliya, Nizami Arudi's Chahar Maqala and Nasrallah Munshi's Kalila va Demna as whole works cut out of the diwans, and three Urdu prose classics (Bagh o Bahar, Fasana-e-Ajaib, Ab-e-Hayat); 21,156 described passage windows, line vectors, five translations, the two part.1 files retired; Persian and Urdu frequency caches rebuilt offline with scripts/corpus/rebuild_frequency_cache.py (the old Urdu cache was empty).
- Translations, Part H, installed 09:18: 28 of the 30 earlier Plato translation files re-aligned from the Perseus TEI with the page-break rule (775 units regain their lost tails, 122 references gain English, 28,904 words in all, nothing shortened), Cleitophon and Hipparchus on the reading, and the Laws at 327 Stephanus pages from Bury 1926 instead of 12 book units (#1222: scripts, README pipeline 20, a second Perseus habit handled, a bare page number standing for a section Perseus leaves unlabeled).
- Reader: the ten Persian and Urdu works installed on 2026-10-25 show their own sections in the header list (the Masnavi's 972 sections under the six daftars, the prose works by chapter), with previous and next section links; the structure route reads sections.json beside stories.json (#1221).
- Records: run record for the People & Places names store install (02:39, 89,422 new mention rows live, the old store kept beside it).
- Credit rows: 103 texts (Greek 73, English 6, Coptic 14, Persian 6, Urdu 4) had no row in `backend/text_sources.json` under the author and work the Reader shows. 48 rows that sat under an older title (a Greek title replaced at the 2026-10-18 rename, `Life | Cyrus`, `Ferdowsi | Diwan`, `Asrar E Khudi`) are retitled in place, rows are added for the Homeric Hymns (Perseus, Evelyn-White) and Spenser's Faerie Queene (Project Gutenberg, J. C. Smith), and a part whose file name has no work name (the Greek Anthology) takes its author's one row, in the Downloads manifests and the coverage checker. The Life of Paul of Tamma row now reads CC BY-NC-SA 4.0, as the corpus annotation says. Test `tests/test_every_text_has_credit_row.py` fails when a text file has no row.
- Greek tranche cleanup (text changes prepared, not installed): the converter drops apparatus, sigla, margin marks, section and verse numbers and line-start marks that the First1KGreek OCR left inside the running text of 16 of the 48 works (Philostorgius, Origen on John, Anna Comnena, Theodoret, Enoch and eleven more), 922 lines in the 48 whole-work files, no reference changed; 1,540 passage windows to refresh. New `scripts/corpus/grc_residue_scan.py` finds the residue, `changed_windows.py`, `stage_changed_window_texts.py` and `embed_described_rows.py` build the derived rows on copies. Run record in docs/DATA_OPERATIONS.md.
- Coverage checker: a short part (under four lines, such as Hermas parts 6 and 20) is exempt from the window columns the way a short whole file was, so `hermas.pastor` no longer reads as missing windows; test added.
- Browse Corpus: Greek gains a "Byzantine" era after Late Imperial (its own color); Anna Comnena and John of Damascus (Barlaam and Ioasaph) move from Late Antique to Byzantine.
- Translations: `merge_translation_files.py` gives every source of a merged file its own license (else the license of the input it came from) and writes the file-level license as one sentence naming each source; test added.
- People & Places: mentions for the Greek and Latin works added on 2026-10-24 and Cicero's De legibus (89,422 rows, 3,583 new corpus names; Latin -que forms filed under the base name, book abbreviations such as Matth. and Polit. left out) are built on a copy of the live names store by the new `--works` option of `scripts/build_entity_index.py` (`backend/entity_new_works.py`), which files rows the way the live store already files each spelling and rebuilds nothing that exists. Built, not installed.
- Records: run records for the Part G translation install (67 files, 01:48) and the text archive rebuild (01:51, three sources withheld, a license in every manifest row).
- Translations, Part G (prepared, nothing installed): section-level English from the Perseus TEI of the Loeb translations for 60 Demosthenes speeches (3,636 references, replacing the whole-speech files), the whole Republic (Shorey, two volumes, one unit per Stephanus section, 99.9 percent), Isocrates speeches 9 to 21 and the letters (Van Hook 1945, merged over the installed Norlin file), and Alcibiades I and II and the Epistles of Plato, which had no English. Scripts in `scripts/translations/` (README, Pipeline 19), install order in docs/DATA_OPERATIONS.md.
- Downloads: texts whose source allows no online copy (Musisque Deoque: paper or offline media only; Corpus Thomisticum and augustinus.it: all rights reserved) are left out of the bulk text archives and counted in each archive's README; they stay searchable on the site.
- Records: the Greek tranche (48 works), the Latin tranche (12 works) and the Part C translations (45 files) turned from planned entries into run records in docs/DATA_OPERATIONS.md (every step, time, count and backup, the final rebuild of the derived stores, the coverage and golden checks); a stray heading from a merge removed.
- Translations: every source of a merged translation file carries its own license line (fix_merged_source_licenses.py, run on the Pausanias, Josephus, Pliny the Elder and Silius files), so a Shilleto unit is no longer shown with the Loeb volume's terms.
- Downloads: the corpus texts come as one static archive per language (Latin, Greek, English, Coptic, Hebrew) with a MANIFEST.tsv (author, work, lines, electronic and print source, license) and a README.txt inside and the manifest beside it, built by the new `scripts/corpus/build_text_archives.py` at every import. The route `/api/downloads/texts/<language>` serves the archive when it exists and zips on the fly only when it does not, restricted texts left out either way. The Downloads page lists sizes and manifests, and Help describes them.
- Theme Search: one tab with three scopes, one text, two texts, whole corpus (the scope is in the address as scope=one, two or corpus, the one-text scope is the home page, and /ask-a-work addresses keep working); Search One Text retired as a name, Help and the start box updated.
- Sources: the 2,432 credit rows in `backend/text_sources.json` that had no license now carry one, read from each source's own terms (Perseus, Open Greek and Latin, Latin Library, Musisque Deoque, digilibLT, Gutenberg, Sefaria, SBLGNT and others), with 90 rows marked unknown where the terms could not be read. The rule and evidence for each source are in `docs/text_source_licenses.md`. The text archive manifests read the field.

## 2026-10-24
- Persian and Urdu texts staged, not yet installed: Rumi's Masnavi (six books), Saadi's Bustan and Gulistan, Attar's Mantiq al-Tayr and Tazkirat al-Awliya (each split out of the diwan file that carries it), Nizami Arudi's Chahar Maqala, the Persian Kalila va Demna, Mir Amman's Bagh o Bahar, Suroor's Fasana-e-Ajaib and Azad's Ab-e-Hayat, with converters, metadata, English alignments (Nicholson Books I to IV, Clarke, Eastwick, Browne) and the reference plan for the split diwans. See docs/DATA_OPERATIONS.md.
- License: the code moves from the MIT License to the PolyForm Noncommercial License 1.0.0 (noncommercial use free, commercial use by separate license, copyright Neil Coffee); earlier versions stay MIT; the project's own datasets move from CC BY 4.0 to CC BY-NC 4.0.
- Sources: the Latin tranche credit rows match the titles the site's text list shows (all 60 files tie to a row), plus its collection record on the Sources page.
- Corpus: the Latin import tranche is prepared for install (nothing installed): Servius on the Aeneid, the Eclogues and the Georgics (Thilo 1881, replacing the Latin Library Georgics), Aquinas Summa Theologiae I-II, II-II and III, Gregory of Tours, Geoffrey of Monmouth, the Gesta Romanorum (Oesterley 1872), Valla on the Donation of Constantine and two Latin poems of Milton. This pull request carries the converters, the credits, dates, genres and About blurbs, and the translation scripts. The texts, indexes, windows and descriptions stay in a staging folder until the install, which docs/DATA_OPERATIONS.md lists as PLANNED.
- Sources: the Greek tranche's credit rows now carry the title the site's text list shows (24 works, 77 files), so every one of the 303 files matches its row, and the Sources page lists the Perseus and First Thousand Years of Greek collection with its translation sources.
- Greek tranche of 2026-10-24 (prepared, not installed): 48 works in 303 files from the Perseus and First1KGreek TEI, among them Diogenes Laertius, Plotinus, Dio Chrysostom (Orations 1 to 13 and 19 to 80), the late antique church historians, Anna Comnena, Origen, the Apostolic Fathers and apologists, Athanasius, Julian, Nicander and the three Greek romances, with 22 aligned public-domain translations, credit rows, About-this-text blurbs and author dates. New converter scripts/corpus/perseus_greek_tei_to_tess.py, driver, lemma-cache stager and translation aligners. Data and the install order are in docs/DATA_OPERATIONS.md.
- Records: seventeen translation files from unrenewed Loeb volumes installed (Part F), run record.
- Translations (built, not yet installed): 85 chapter, section and speech level alignments for Greek and Latin works with public-domain English (Pipeline 9 in `scripts/translations/README.md`), among them Pausanias, Eusebius, Arrian, Isocrates, 41 speeches of Demosthenes, eleven works of Aristotle, Cicero's Verrines, Florus and Clement of Alexandria. Each file records the check that vouched for it, four wait for a reading, and nothing is installed until the files are copied in.
- Translations: scripts and records for 18 aligned English files from Loeb volumes of 1931 to 1963 with no renewal found (Nonnus, Pliny the Elder, Josephus, Dionysius of Halicarnassus, Sextus Empiricus, Grattius, Calpurnius Siculus, Silius Italicus 9 to 17, Prudentius, Ptolemy, Pausanias, Plato's Republic 6 to 10). Built on staging copies, nothing installed.
- Records: thirty-four translation files installed (Parts A, B and D of the 2026-10-24 alignment batch), run records.
- Translations: scripts for six re-alignments where the installed English covered far less than its complete public-domain source. Greek Anthology books 7, 8, 14, 15, 16 (58 to 63 percent, now 91 to 99 in staging) and 10 to 13, Martial (67 to 99), Pliny the Younger's letters (47 to 86), Petronius (28 to 77), the Apocolocyntosis (42 to 100) and Josephus's Life (18 to 100). The data files are staged with checksums and not installed.
- Translations (built on copies, not installed): six Coptic Septuagint books paired with Brenton's English of 1851 (Bohairic Psalter, Bohairic Daniel with Susanna and Bel, Sahidic Proverbs, the Epistle of Jeremiah, and the testable parts of Sahidic Habakkuk and Daniel), each judged by proper names and length against a displaced control. The installed Bohairic Daniel paired chapters 3 to 12 with the wrong English because the Bohairic text divides Daniel differently from the Hebrew, and the new file replaces it. Budge's section-level English for four Coptic texts and the Persian and Urdu sources failed their checks and are not written, with the reasons in `scripts/translations/README.md` (Pipeline 9).
- Translations: seven alignment scripts and one shared helper under `scripts/translations/` build aligned public-domain English for fourteen works that had none (Oppian, Colluthus, Tryphiodorus, Aratus, Callimachus Hymns, Lycophron, Bion's Lament for Adonis, Theocritus Idylls, Pindar, Tibullus, Lysias, Gregory's Dialogues Books 1 to 3, Polyaenus), each checked by proper names and by length and read against the original, with footnote text stripped from the single-page units. The built files are installed separately (planned entry in docs/DATA_OPERATIONS.md). Scripts and records only.
- Coins: the stored thumbnails keep their 30-day cache header (the site-wide no-store rule exempted them), and the install run record.
- Coins: the 12,156 Roman coin types that the American Numismatic Society holds show a small stored picture of front and back, the Society's own public-domain photograph, with a credit line on the card and the coin page. Other coins keep the link out.
- Reader: a machine translation on request, from the free campus model, with its test reliability stated.
- Compare: the download queue's email notice depends on a new setting, `VISITOR_MAIL_ENABLED` (true only for `1`, default off), instead of `SMTP_HOST`, because the server's relay does not reach outside addresses. With it off the page shows no email box, the runner sends no mail, and the status page and the "Your prepared comparisons" list are the notice. Help loses its email sentence.
- Records: 74 coin accounts corrected by hand after the first pass of the step 5 review (install5d).
- Records: 127 coin accounts corrected by rule (restoration coins, consulship numbers, mint codes), install5e.

- Records: the Compare download queue install run record (timer enabled, live checks).
- Compare: whole-work pairs above twelve million line pairs offer book by book now or a prepared download later. The comparison route (and the connector's `compare_texts` and `fusion_search`) answers a pair above `COMPARE_MAX_LINE_PAIRS` with the per-book files of each side and the address of a download queue instead of running it. A queued job (table `comparison_jobs`, `POST /api/comparisons/jobs`, a status page at `/comparisons/<id>`) is run one at a time by `scripts/comparison_queue_runner.py` under a systemd user timer (`server/systemd/`) and written as a CSV with the page's export columns and no row cap (every scored pair), kept 14 days, and the Compare page lists the visitor's own prepared comparisons. Help describes the new choice.
- Records: the coin accounts install (pass 5, the 4,943 checked rows) run record.
- Records: a planned entry for the second coin accounts install (pass 5, the 17,319 wording-only rows that passed the fact check). Documentation only.
- Records: the People & Places regroup install run record (19,321 spelling groups separated, 60,254 entries).
- People & Places: `scripts/entities/capitalize_carved_labels.py` capitalizes the first letter of the label of the 221 carved entries (ids ending :r<number>) whose label began with a lower-case Latin letter (hecataeus, sextius, aegae), in the entry label, the display labels, the matching search names and the catalog's label fields. A dry run is the default, it refuses a store under /var/www, and Greek and Hebrew labels are left alone. Store repair on a copy, nothing else changes.
- Continuous integration: the frontend workflow runs the vitest suite, so a stale snapshot fails the build.

- Tests: four tests that hung or failed only on the development machine now run everywhere (`tests/test_endpoints.py`, the documents place filter and stage 3b-3 tests, the exclude-author test, the Downloads snapshot and the documents collection tests). Test files and recorded output only, no application code.
- Line Search: exact phrases and common-word lemma searches return the same results several times faster. An exact phrase is first tested against each file's kept, case-folded text and only the files that can hold it are read (a Latin exact search drops from about 3.5 seconds to 0.4 on a test server, Greek from 9 to 0.3, at a cost of about 290 MB for Latin and 250 MB for Greek in each web worker once a search has run). A lemma search that holds a very common word (sum, et) finds its lines from the other words and looks the common word up on those lines only, and a listing of one common word no longer reads every position list. `scripts/review/line_search_equivalence.py` checks sixty queries old against new (all identical), and `scripts/review/line_search_postings_vs_lines_check.py` checks the two index tables the lemma change relies on.
- Records: the refreshed events store install run record (distances refreshed, 296 stale rule rows removed).

- Events: `scripts/events/drop_stale_rule_rows.py` removes the document rows that the distance refresh moved from inside the rule's radius to outside it and that do not name the event (naming rows are kept, a distance alone never removes a row).

- Documents: a checker compares the Trismegistos-to-Pleiades crosswalk with the center of EDH's own findspots (`scripts/documents/check_crosswalk_against_edh.py`), `repair_crosswalk.py` writes a repaired crosswalk (Ostia no longer under Roma, the Italian Aquileia no longer the German one, Turris Libisonis no longer under Virunum), `apply_crosswalk_repair.py` writes the repaired ids into a copy of `metadata.db`, and `rerun_event_documents.py` can take an old crosswalk. `scripts/events/refresh_document_distances.py` recomputes the lat, lon and distance of the events' document rows from the documents' current places (the rows an earlier rerun kept carried the old crosswalk's values).
- Events page: the documents that name an event's place are found through the event's own Pleiades id first, the label only as a fallback (the 435 BCE Actium no longer highlights Akriai's stones).

- Records: the Latin documents rebuild install run record (glosses in parentheses, gap and gloss positions, line joins).

- Records: the events place-by-id install run record (15 misplaced document rows removed from four events).

- Data scripts, not run on production: the events' naming step (`scripts/events/add_naming_documents.py`) now resolves an event's place by its Pleiades id before its label (the 435 BCE battle labeled "Akri", Pleiades 530771, had resolved to Akriai in Laconia and listed two Agrigentum stones 654 km away), refuses a label hit whose own Pleiades id differs, and gains `--only-events` and `--report-place-resolution`. New `scripts/events/remove_misresolved_place_documents.py` removes the rows a label-resolved place wrongly gave (15 rows in 4 events on the 2026-10-24 store) and can add the right place's documents. Install planned, see docs/DATA_OPERATIONS.md.
- Tessa: a question naming a person and an author now lists the name's lines in every work of that author.
- Records: the document places install run record (116,688 documents given a Pleiades place from their name, 334 events gain inscriptions and papyri).
- Data scripts, not run on production: `scripts/documents/resolve_places_by_name.py` gives the 142,000 documents with no usable Pleiades place one from the place name they carry (siblings with the same name, then an exact title or name in the Pleiades dump, then the region and the free gateway model), 116,688 documents in a test on a copy, and `scripts/events/rerun_event_documents.py` redoes each event's nearby dated documents after that fill without touching the rows other steps added (334 events gain documents in a test on a copy, among them the Battle of Perugia's lead glandes and the Dura-Europos papyri). Planned install order in docs/DATA_OPERATIONS.md.
- Inscriptions: an editor's gloss on a word already written out (EDR's `<expan><ex>duoviri</ex></expan>` after `IIviri`) is kept once, in parentheses ("IIviri (duoviri)"), instead of as a second word; on the search-page card the gloss shows in parentheses ("iiuiri (duouiri)") through a new `gloss_indices` in the sidecar and in each document hit, and the restored and fragment marks follow the card's own token list; a gap in the stone (text lost, not restored) shows as a gray "[...]" on a card at its place in the line (new `gap_before` in the restored-word sidecar and in each document hit). Built on copies, not installed. Help says so.
- Records: the Shahnameh install run record (references rewritten in every store, Warner's translation installed, word index and density cache rebuilt); `scripts/precompute_passage_density.py` knows every indexed language and takes `--work`.
- Reader: a Stories list and story-by-story paging for works divided into stories (the Shahnameh). New route `GET /api/texts/structure/<work>` serves `data/text_structure/<work>/stories.json`; the header lists the 857 stories (grouped by reign, Persian title after the English), says "857 stories" in place of the line count, and previous and next step by story. Help says so.

## 2026-10-23
- Data script, not run on production: `scripts/corpus/remap_refs.py` rewrites a work's old running references (`ferdowsi.shahnameh.N`) to the new story.couplet.hemistich shape in every store that holds one (inverted index, passage index, descriptions, entity index, reuse pairs, both connections maps, embeddings meta, lemma cache, text file), refusing before any write if a reference is not in the map. `scripts/corpus/check_remapped_refs.py` checks the result. Tested on copies: 46.6 s, 0.7 GB peak, every check passes. Nothing a visitor sees changes yet.
- Reader: in a Persian or Urdu work whose references run story.couplet.hemistich, the margin numbers every fifth couplet (on its first hemistich) instead of going blank, since the last number of such a reference is only ever 1 or 2. Help says so.
- Reader: Go to line takes a dotted reference ("1.18" in the Masnavi, "151.1.1" in a work divided into stories), not only a bare line number or a space-separated book and line; an entry that names several places asks for the part before it. Help says so.
- Shahnameh (built, not yet installed). The text is divided into Ganjoor's 857 stories with references `ferdowsi.shahnameh.S.C.H` (story, couplet, hemistich), a map takes every old number to its new reference, and A. G. and E. Warner's public-domain English (1905 to 1925) is aligned to 98.6% of the stories and 99.3% of the lines by order, length, proper names and an induced word list. The scripts and the story list are committed. The text and the translation file stay out of git, which ignores `texts/fa` and `data/translations`. See docs/DATA_OPERATIONS.md.
- Greek corpus: stray accents and breathings removed from 133 texts (#1133) and a Scylax numeral read as koppa (#1128); the 134 files reindexed on 2026-10-23 (docs/DATA_OPERATIONS.md).
- Tessa: asked about an event, she also gives the first coins of its Coins tab with their short accounts. If the meaning search is not answering, she answers about the event without them. Help says so.
- Coins: every coin card, coin page and Reader match carries a line "In brief (written by a language model)" saying what the type shows and what it commemorates or proclaims. The meaning search on the Coins page and the Coins choice in Theme Search read the catalog description together with this account (new vectors `data/coins/descriptions_meaning.npy`): on 24 test searches worded as meanings a right coin reached the first ten for 17, against 9 before. The Reader's Related imagery keeps the description vectors, which did better on its ten test passages. Tessa sees the account in coin results. Help explains the line and its checks.
- Events: an event page has a Coins tab, the coin types struck from three years before the event to five after it, nearest in meaning to the event, those whose account names the place first (`/api/events/<id>/coins`). Help describes it.
- Help: the Scholarship services paragraph names all five online services and says that a search starting from a question keeps only items whose title or abstract shares its words.

## 2026-10-22
- Events: the rule that counts a document as naming a participant leaves out peoples and states ("Germanic people", "Ancient Rome"), frontier zones, and emperors' victory titles (Germanici, Parthici) unless the participant carries that name.
- Events: an inscription that names a participant in its text, also where the editor restored part of the name ("[Augus]to") or by Augustus's title "Divi Iuli f(ilius)", goes in the group that names a participant, and the name is highlighted on its card.
- Events: the Battle of Actium lists Octavian's dedication of his camp to Neptune and Mars and two Augustan dedications from Nicopolis under Inscriptions & Papyri.
- People & Places: in an inscription's edition, a name written with the editor's signs inside it ("Rus(ellanorum)", "R(usellanorum)") is highlighted like the plain form.
- Similarity Map: each grid's column heading sits over the column names and its row heading runs beside the row names, instead of both standing in a key in the corner; the name column and the strip above the grid are no wider or taller than their labels need.
- Reader: the reference above the text keeps the act of a play cited by act, scene and line ("Hamlet I.2.201", not "Hamlet 2.201").
- Tessa: an answer that compares two texts, or declines to compare two long whole works, ends with a button that opens the comparison page with both texts filled in.
- Tessa: the switch to the classic Tessa is gone from her panel. Every visitor gets the Tessa who runs the searches a question needs, and the classic Tessa answers only when she cannot. Help says plainly what she does.
- Tessa: before saying who speaks, what happens or what a line says, she reads the passage; an answer that cites or quotes something no search returned is sent back to her once to run the search; she adds no facts from memory; misspelled work names (Aenied, Virgil) are corrected.
- Greek documents: the 6,179 papyri whose only text is papyri.info's placeholder "This text has not been added to papyri.info yet." are removed from the Greek documents index and from Browse (`scripts/documents/remove_placeholder_documents.py`). Browse of papyri lists 61,801 instead of 67,980 and the document count falls from 260,878 to 254,699. Searches are unchanged. Help's count in Where each search looks updated.
- Tessa chooses her own searches by default (the mode of #1125, #1129, #1138). The box at the top of her panel, or ?tessa=classic, returns a browser to the classic Tessa. Help updated.
- Events: Theme Search passages for about 280 more events (635 such passages in 297 events), kept where the passage names the event's place or a participant, a strict second reading confirms the event with a quoted line, and a third places it in the event's year (`scripts/events/strict_theme_filter.py`, `scripts/events/occasion_check.py`). A sample read about two in three right, one in ten wrong. Help says so.
- Tessa: a comparison still running on the server is waited for (up to four minutes, with its running time shown in her panel), so she answers from the finished results instead of asking the reader to come back.
- Tessa: asked how big the corpus is, she gets the number of works and authors in each language instead of a list cut short.
- People & Places: Pliny's plant, stone and other common words (radish, sorrel, gentian, lead ore) are no longer listed under people and places of similar name.
- Experimental Tessa: a follow-up about an earlier comparison fetches it again before she answers; Theme Search results give her the names in each passage and the start of its text, so she keeps only passages that name the person asked about (she had attached Aeneas killing Tarquitus to the death of Pallas); rare words come with the number of texts holding each word, apart from the rarity limit.
- Inscriptions: an editor's note is marked as a note in the plain text too, for a document that has no edition text (AE 1964, 254 under Rusellae).
- People & Places: an entry's heading gives its adjective lines and documents too, and an entry named only by its adjective says so instead of "No mentions found" (Rusellae).
- Theme Search: an empty answer with no rating says the search did not finish and to search again, instead of "Nothing in the corpus resembles that description" (seen once while the site restarted).
- People & Places: Pliny's Natural History, printed in lower case in our edition, is scanned by its spellings (33,640 mentions added, `scripts/entities/scan_lowercase_work.py`), and 1,365 inscription matches that came only from editors' notes are removed. Rusellae now has Pliny 3.26 beside Livy, and four inscriptions where two of its six were notes.
- Experimental Tessa: names a person in a passage only when the search result does. She had called Aeneid 10.817 (the death of Lausus) the death of Nisus, guessing a name the passage summary leaves out.
- Reader: the column of numbered boxes beside each line is wide enough for two boxes (quoted and possible echo, since #1025) and, with documents on, a third. The second box had been squeezed under the text.
- Inscriptions: People & Places shows the edition text in its list of inscriptions and papyri too, and an editor's note written into the text (EDR's 〈: 〉) is shown as [editor's note: ...] on the cards and the document page, not as words of the stone.
- Inscriptions & Papyri: an Attic inscription whose Greek PHI records in several parts (155 documents) shows all of them, in the order Attic Inscriptions Online lists them, and the credit names every PHI number with a link for each (`source_link` rows in the document's display fields). A part repeating an earlier one is left out. `scripts/documents/build_phi_aio_install.sh` rebuilds the copies. Built on copies, installed separately (docs/DATA_OPERATIONS.md, 2026-10-22).
- Tessa, experimental mode (opt-in with ?tessa=new, switch in the panel): the model reads the conversation and chooses the searches itself through the gateway's tool calling (`backend/assistant/agent_tools.py`), with a citation check that drops any sentence citing a reference no search returned. The ordinary Tessa is unchanged and answers if the experimental one fails. Help updated.
- People & Places: the search list gives, beside the lines naming an entry, the lines that name a place only by its adjective and the inscriptions and papyri that name it. Rusellae had read "no mentions" with three lines of Livy (Rusellanum) and six Latin inscriptions on its page.
- Inscriptions and papyri: a document's page and its card on an event page show the text as its edition prints it, with the Leiden signs ([---] lost, [abc] restored, a(bc) expanded, a dot below an uncertain letter), from `data/documents/leiden.sqlite` (`scripts/documents/build_leiden_display.py`, 207,697 documents). The searched reading is unchanged. EDR107014 had read "uf IIviri duoviri". Help explains the signs.
- Tessa: a wider panel on large screens, and an Enlarge button that makes her tall and wide for long answers (remembered in the browser). Help updated.
- Tessa: after a comparison, "can you give me some analysis of those results?" or "which of them are the strongest?" reads the first page of that comparison. She had answered that she could not see any results.
- Line Search, the inscriptions search and the reuse tables open one database connection per thread (`backend/thread_connections.py`). With one connection per process shared by Apache's threads, 1 of 12 Line Searches run at once failed with HTTP 500 ("bad parameter or other API misuse"), and the change to eight threads a process would have made it more frequent.
- A pull request check, Help coverage (`.github/workflows/help-coverage.yml`, `.github/scripts/help_coverage.py`): a pull request that changes visitor-facing code (client/src, backend, services, tests aside) must also change the Help page or the "What this search does" boxes, or say in its description "Help: not needed, <reason>". Over the last 30 merged pull requests it would have stopped 11. Help now also says how to pick one of several same-named events or entries Tessa lists.
- Inscriptions & Papyri: the Greek of 809 more Attic inscriptions, taken from PHI Greek Inscriptions (Packard Humanities Institute, used with permission for search only), is paired with the English translations of Attic Inscriptions Online. Each page credits PHI with its number and a link, marks the document as held for indexing and search only (`indexing_only`, `X-Robots-Tag: noindex, noarchive`), and no route offers the text as a download. `aio_convert.py --phi-dir`, `aio_fetch.py --html-for-phi`, credit rows in `aio_metadata.py`, a Sources and credits entry and the Help sentence on the sources. The index is built on copies and installed separately (docs/DATA_OPERATIONS.md, 2026-10-22).
- Tessa: "How do I type Greek if I don't have a Greek keyboard?" gets the Help answer (add the computer's Greek keyboard, accents optional). The model had told a reader to type Greek in Latin letters, which the boxes do not convert. The Help-answer match treats "if I don't have" like "without". Found in a comparison of three gateway models on 100 site questions (Qwen3.8 27B, the current model, stays).

## 2026-10-21
- Events: Theme Search passages for the siege of Perusia and nineteen well-known battles (Marathon now has Herodotus 6.108 to 6.116), 144 new passages, each read by hand. `add_theme_passages.py` gains a scene query, notes for events without a summary, a second strict reading with a quoted line, parallel judging and a lines cache. It was run over all 1,485 events, but a sample of 40 additions read 17 right, 7 partly right and 11 wrong, so `keep_theme_additions.py` keeps only the hand-read events (`scripts/events/theme_additions_keep_2026-10-21.txt`). Help updated.
- People & Places: Lavinia, daughter of Latinus, has her own entry (80 passages), apart from the town Lavinium and the adjective Lavinian (105). Each line was read by the free gateway model with the lead correcting 13 answers, decisions in `scripts/entities/lavinia_rows.csv`, applied by `scripts/entities/split_lavinia.py` (see docs/DATA_OPERATIONS.md). Links to the old town id keep working.
- People & Places: `scripts/entities/regroup_names.py` takes spellings of a different name out of the entry they were grouped under (Ἑκαταῖος under Echecrates, Leuconoe under Leucon): a layer of rules, then the campus model, then a move into the entry the spelling is a case form of or a new corpus name. It works on a copy of the store only. The search puts the entry a typed spelling was filed under ahead of a short name that the text only begins (`backend/entity_regroup.py`).
- People & Places: a name in any case form that the texts contain (Rhodum, Thyesten, Νέστορ) finds the entry whose page lists its lines, through a new table of the scanned spellings (`scripts/entities/write_form_index.py`, see docs/DATA_OPERATIONS.md). Before it, 22 percent of the Reader's "Shared names" links (by passage, in a sample of 1,500 rare names) opened an empty search, after it under 1 percent.
- Similarity Map: every grid now carries a two-line key in its top-left corner saying what the rows and the columns are. The book-by-book grid names the work on each axis ("Homer, Iliad · books", or "lines" for a work with no books), the works grid names the two authors, the corpus-wide grid says whether it lists authors, works, centuries or genres and which way each reads, and the one-work row names its work. The book-by-book hover tooltip names the work with each book. Help explains how to read them.
- People & Places: a Latin name with -que attached (Laviniaque, the Reader's "Shared names" link on Aeneid 1.2) finds its entry, and -ve or -ne is dropped when the word as typed finds nothing. Lavinium, which the build had filed under the river Labinios and so hidden from the search, is one entry again with its Latin and Greek spellings and its inscriptions (`scripts/entities/correct_lavinium.py`, see docs/DATA_OPERATIONS.md).
- Tessa: a reply naming the kind or order of one of several People & Places entries she listed ("the god", "the second") opens that entry, as #1110 does for events. The golden check's sample object, one of the Neolithic idols removed in #1103, is now the Cycladic kandila (cma:1991.166).
- Tessa: a reply to her question about which of several same-named events is meant ("the one in 31 BCE", "the second", "the earlier one") opens that event. After listing the two Battles of Actium she had taken such a reply for a phrase and searched the corpus for it.
- Load: the Theme Search reader scores one request at a time, and the Similarity Map keeps its answers in memory. A load test of 20 simulated visitors for three minutes (2026-10-21) drove the reader service from 2.6 GB to its 6 GB cap in two and a half minutes, because every request ran the model at once, and the service was killed. Requests now wait for one lock and one that cannot start within 10 seconds gets a quick 503, so the page falls back to description order without a queue building. The map took 11 s at the median and 39 s for one request in ten under the same load, against 1 s alone, adding up its stored table on every request. Its answers are now kept until the stored map changes or Refresh map is pressed.
- Help: two answers, on Theme Search's Closest passages label and on whether an account is needed, each headed by the question as readers ask it. In the 100-question test of Tessa on 2026-10-21 she said that label does not exist, though Help described it, and tied accounts to the local connector rather than the Repository.
- Tessa searches the Inscriptions & Papyri, the Coins and the Objects herself (the project lead wants visitors to try them through her at the demo of 2026-10-23). "Find inscriptions that mention Augustus", "are there papyri about grain from Oxyrhynchus?" and "Latin inscriptions with the phrase dis manibus from Pompeii" run the documents search the Inscriptions & Papyri page makes, with the findspot read from the page's own list (Oxyrhynchus finds Oxyrhynchos), a century as a date range, and an English subject put into the Latin or Greek words the documents hold (she says which words she searched). She reports how many documents match and five of them, each with its edition written out as the page writes it, its date, findspot and matching line. "Coins of Hadrian with Felicitas" and "coin types showing an elephant" run the Coins search (a mint she is told of, and a denomination such as denarii, become the page's own Mint and Denomination filters) and report the count and five types with legend, mint and date. "Museum objects showing Medusa" and "Etruscan mirrors" run the Objects search and report the count and five objects with museum, date and title. A collection word and something to look for must both be in the question, so a question about a page ("how do I search the Coins page?"), a work named for Search One Text, a comparison, a quoted phrase search in the literature and the 100 site questions of 2026-10-21 go where they went. An empty result, or a findspot the page does not list, is answered in code with no model call. Each answer carries a control that opens the page with the search filled in. The Coins and Objects pages now read `?q=`, `?date_from=` and `?date_to=` from the address (Coins also `?mint=`, `?denomination=`, `?authority=` and `?material=`), which they ignored. Help lists the three under Tessa. Code in `backend/assistant/collections_searches.py`, tests in `tests/test_assistant_collections_searches.py`.
- Tessa runs three more searches herself, Search One Text, People & Places and Events (the project lead wants visitors to try them through her at the demo of 2026-10-23). A question that names one work and a subject ("what does the Aeneid say about storms?", "in Hamlet, where does a ghost appear?") runs the Theme Search restricted to that work, the request the Search One Text page makes, and she reports the best passages with their references and the match band the page gives them. A question about where a person, place or god is named ("where is Sarpedon mentioned?", "how often does Tibullus mention Delia?") looks the name up in People & Places and reports the entry, its lines and works and the works with most lines, limited to an author or work when the question names one. A question about a battle, siege, treaty or campaign ("tell me about the battle of Cannae") looks it up on the Events page and reports its date and place as the page writes them, its passages, documents and articles and its first narrative passages. Where two events or two entries carry the name (two Battles of Actium) the answer lists them with their dates or counts and asks which, written in code with no model call, as is the answer when nothing is found. Each answer carries a control that opens the page on the same work and question, entry or event. The routing is narrow, so a quoted phrase, a theme question with no work named, a comparison and a question about the site go where they went, and the 100 site questions of 2026-10-21 are routed as before. The Events name search also matches the ancient name of the place, so "Perusia" finds the Battle of Perugia. Help lists the three under Tessa. Code in `backend/assistant/three_searches.py`, tests in `tests/test_assistant_three_searches.py`.
- "What this search does" on every search page, and up to date (the project lead, 2026-10-21: "People and Places doesn't have 'what this search does'. Fix that, and check that all searches have them and they're all up to date."). People & Places gains its box, and the Similarity Map and Compare two works tabs of Theme Search their own, in place of Theme Search's. Corrected: Inscriptions & Papyri (about 255,000 documents from six sources, with the Attic inscriptions), Scholarship in the Reader (the Project MUSE index and five live lookups, not two), and Events (names that mean someone else set aside, Theme Search passages checked by a quoting model, articles rated by a model). Help's table "How well does it work?" gains People & Places (38 of 40 literary lines, 95 of 100 Attic links) and the two Theme Search tabs (not measured yet). Tessa answers "where do I start?" and questions about the kinds of search with the whole site, written in code with a link to each page, since her own account still named only the comparison searches.
- Tessa knows the whole site (the project lead, 2026-10-21, on "what about search types?": "She still seems to only know about intertextual search"). Her instructions listed only the searches she can run herself and told her that anything else was not on the site. They now list the site's pages, the eight of the Start here panel and the others of the top row (Intertextual Search, Cross-Language, Similarity Map, Events, Inscriptions & Papyri, Coins, Objects, Browse Corpus, Repository, Downloads), and ask her to cover the whole site when asked what it offers.
- Tessa: an answer written from a corpus listing is no longer cut off (the project lead, 2026-10-21: "This still gets cut off."). "What kinds of resources do you have?" stopped at "such as *Lucan, Bell" because a hand-off answer the model writes itself was capped at 90 tokens, a limit set when the model ran on this server's CPU. The cap is now 400, and an answer that reaches its cap mid-sentence is continued just to the end of that sentence.
- Objects: eight records outside the collection's scope removed (the project lead, 2026-10-21: "why do we have neolithic objects?" and "Edit the objects to remove Neolithic, etc. as you suggest"). The museums' Greek and Roman departments hold earlier pieces. The early Aegean ones are kept, and two Neolithic idols from Vinča, a Hungarian Bronze Age armlet and five metal fittings from the support of the New York obelisk, dated by the obelisk to 1479 BCE, are gone. 1,353 objects remain. Help and the Downloads note give the new counts. Data operation in docs/DATA_OPERATIONS.md.
- Tessa keeps answering when her model fails (the project lead, 2026-10-21: "switch to another Bulls AI model if one dies, then keep checking to revert back when it's working"). That afternoon GLM-5.3-Flash and GLM-5.2 returned HTTP 500 for every request, and an answer to "what kinds of resources do you have?" broke off at "poetry, prose, and epistolary" and was shown as finished. A model that fails is marked down and the next in `TESSERAE_LLM_FALLBACK_MODELS` answers (default Qwen3.6-27B, Gemma 4 31B, GPT-OSS 120B, all on the gateway), and a model marked down is checked in the background once a minute and used again when it answers. A stream that ends without the model's finish signal is continued from the text already sent (the gateway's continue_final_message), on the next model if need be. Two old tests that described Coptic and Greek as missing from the Cross-Language tab now describe the Arabic pairs, which still are. Help says what happens.
- Events: the Battle of Actium gains the passages Theme Search finds for it (the project lead plans it as an example for a presentation on 2026-10-23). Its first list of 100 candidates, gathered by names on 2026-10-09, missed the accounts of the battle itself. `scripts/events/add_theme_passages.py` runs three Theme Searches per event (the description, the name with place and participants, and a nameless one-sentence account of the scene written by the free gateway model), keeps results that share no line with a passage the event has, and labels them with the original instructions of the 2026-10-09 judge, four passages a request. Actium now shows 30 passages (13 narrating the battle, among them Plutarch, Antony 64 and 66, Cassius Dio 50.32, Aeneid 8.691 and Horace, Epode 9), with labels read by hand and six corrected. Run on Actium only. Data operation in docs/DATA_OPERATIONS.md.
- Events: each passage shows a short excerpt of every line that holds a name found, with its reference, and a name that belongs to a different person is not counted (the project lead, 2026-10-21, on the Battle of Actium: "why does it say agrippa was found in the first passage but his name doesn't appear?"). The card had shown the first 150 characters of the window, cut inside a word, while the Agrippa it listed was Augustus's grandson in "Agrippam nepotem" (Suetonius, Augustus 19.2). `scripts/events/check_participant_names.py` asks the free BullsAI gateway model, for up to three lines of each participant's name in each passage, whether the name there means that participant, and sets the name aside only when every line is someone else. The card lists it as not counted, with the reason. The excerpts read Greek whose accents are stored as separate marks, and fall back to the corpus files for a work the window text store lacks (Velleius Paterculus). Help says both. Data operation in docs/DATA_OPERATIONS.md.
- Tessa, third round. "How does the theme search work?" was answered with a theme comparison of Lucretius and Ovid, the subject of a question the day before: the page sent an empty conversation and the server filled it from the questions remembered in the session. The remembered questions now fill the conversation only for a page that sends none, and a question asking how a named feature works, or what it is, goes to the explanation. Her list of the Cross-Language tab's pairs gains Coptic and Greek (on the tab since #1032, she said it could not be run), with a test that keeps the list equal to the tab. The Cross-Language answer says how Greek and Latin, and Hebrew and Greek (through the Septuagint), are matched. Inline code and emphasis stay in their sentences, so the Coptic keyboard letters reach her. Help gains answers on typing Greek without a Greek keyboard, meter in Latin and Persian verse, and the privacy of searches.
- Tessa, second round (the 60-question test of the morning: 33 good, 10 partial and 17 wrong before #1097, 45, 4 and 11 after it). Link text stays in its sentence, so the About page no longer reads as if J. P. Koenig alone founded the site. Word endings are ignored in matching ("edition" finds "editions", "rated" finds "rating"). A question about where the site's texts, inscriptions, translations or coordinates come from, or which edition a work is in, is answered from the site pages instead of a corpus listing. Help gains four answers: can I add my own text, who made Tesserae and how it is funded, how People & Places recognizes a name (with Rome and the Romans as two entries), and the place names of the time in an event's heading, which shipped with #1094 without a Help line.
- Tessa reads the About, Downloads, Scholarship sources and Privacy pages as well as Help, and is given whole sections, up to seven and about 9,000 characters per question, in place of four fragments (the project lead, 2026-10-21: "for your average scholarly user who wants to drill down and know where do these texts come from, how does this search work ... can she give good answers on that?"). Twelve test questions that morning gave 4 good answers, 5 partial and 3 wrong, among them "the site does not say" for where the Latin texts come from and a denial that the "Closest passages" label exists. Her instructions now say that a feature the pages describe exists. Help gains "Where do the texts come from, and which editions are they?", naming the main electronic sources and pointing to the Text Credits page.
- Events: the battle of Actium of 31 BCE, the Battle of Perugia and the Battle of Cumae under their right Pleiades places, so their headings read "Actium (modern Aktio)", "Perusia (modern Perugia)" and "Cumae (modern Cuma)". The list `EVENT_PLACES` in `scripts/events/choose_place_names.py` holds the three with their reasons, the Cumae point moved from the center of the Bay of Naples to Cumae, and the passages highlight the ancient place name as well as the modern one. Data operation in docs/DATA_OPERATIONS.md.

## 2026-10-20
- Events: the place of an event in the time of the event (the project lead, 2026-10-20: place names "should all be in English. And they should be the names at the time of the event, ideally"). The heading of an event and its row in the list show the Pleiades name attested in the event's period, "Perusia (modern Perugia)", and the place alone where the two are the same or no name is attested. 756 of the 776 events with a Pleiades place gain one (the free gateway model chooses among the Pleiades names in Latin, English, Greek or no stated language, and a short hand table corrects nine places). Events whose stored point is the center of a region, sea or river are flagged, and the Map tab says under the map "The event is placed at the center of <place>, so the distances are approximate." (234 events, installed with the store, `docs/DATA_OPERATIONS.md`). New scripts `scripts/events/fetch_pleiades_names.py`, `choose_place_names.py`, `fetch_wikidata_places.py` and `classify_event_points.py`, and a test of the `doc_prefix` branch of `build_document_mentions`. Where the event's English title spells the chosen name in its Latinized form and the chosen name is a Greek transliteration (Siege of Themiscyra, not Themiskyra), the heading takes the title's spelling, which changed 31 headings after the lead's check of 60 sampled headings found 52 right.
- Tessa reads the whole of every Help paragraph (the project lead, 2026-10-20: "Is she up to date on the help pages?"). Her extract cut each paragraph at 900 characters, which lost the end of twelve paragraphs (about 3,750 characters), among them the rules that order an event's articles, so she answered that the text "cuts off". A long paragraph is now split at sentence ends into several pieces, each under its heading, and her cached extract rebuilds.
- Events: the names are highlighted in the passages as well as the documents (the project lead, 2026-10-20: "Why is the term Perugia in Greek not highlighted in these cards?", "We should highlight all matching terms in documents related to events"). A passage marks the forms listed under Names found and the words of the event's place and participants. Both passages and document cards match another case of the same name by its stem (Μαραθῶνα recorded, Μαραθῶνι in the passage, Marathon in "apud Marathona").
- Help brought up to date with the day's changes (the project lead, 2026-10-20: "Make sure all Help is up to date on the features we've recently added"). Events is rewritten with where the events come from, the list's order and dropdown, how passages are found, the rule and order of the Inscriptions & Papyri tab with the text and highlighting, the Scholarship ratings and the four rules that order the articles, and the map's ancient names. People & Places explains the stricter rules for the Attic inscriptions, Inscriptions & Papyri the written-out editions and the AIO translations, Tessa the comparison of two named books, and the Beta line drops Inscriptions & Papyri.
- Records: the Attic inscriptions links, event documents, text repairs and corrected event coordinates installed at 22:57 (`docs/DATA_OPERATIONS.md`).
- Events map and findspots in English (the project lead, 2026-10-20: "the names of places are in different languages, when they should all be in English. And they should be the names at the time of the event, ideally"). The map opens on the Digital Atlas of the Roman Empire (Johan Åhlfeldt, CC BY), which labels places with their ancient names (Actium, Brundisium, Perusia), wherever the event lies in the Roman world, with a switch to the modern OpenStreetMap map, which stays the default elsewhere. Findspot names lose the German qualifiers of the Heidelberg database ("Cannae, bei" is now "near Cannae", "aus" is "from").
- Events map: the red event marker is drawn last, so on top, with a dark outline, so a findspot at the same place no longer hides it (the project lead, 2026-10-20, on the Battle of Perugia map, where Perusia lies 150 m from the event's point).
- Attic inscriptions: links to People & Places and to Events, and two text repairs (the project lead, 2026-10-20). An Attic matcher (`backend/attic_mentions.py`, `backend/attic_demes.py`) writes 2,674 document_mentions rows for 1,221 AIO documents and 230 entities as added rows, after the generic builder's two faults were fixed (promoted entities missing from the name index, a missing name string stopping the build). Events gain 2,260 AIO stones in 119 events (`scripts/events/add_aio_documents.py`, and `add_naming_documents.py --only-prefix aio:`). Words broken at a line end and letters set apart in the Berlin and AIO Greek are joined (148 documents). 45 events with wrong stored coordinates are corrected and their dated documents recomputed from all sources (`scripts/events/fix_event_coords.py`). The built copies wait to be installed (`docs/DATA_OPERATIONS.md`).
- Records: the Attic Inscriptions Online import installed (2,641 inscriptions with Greek, live at 20:36), and why its links to events and People & Places are held (the document matcher misreads Attic names, `docs/DATA_OPERATIONS.md`).
- Attic Inscriptions Online and the Berlin Inscriptiones Graecae join the inscriptions collection (the project lead, 2026-10-20, with the permission of AIO's chief editor). 2,641 Attic inscriptions with their English translations, each shown under its edition number (IG II2 18, not AIO 798), 546 with the Greek text of AIO and 2,095 with the Greek text of the Berlin digital edition (CC BY 4.0). The credit line names both sources, their licenses and links. The new documents index and metadata are built and waiting to be installed (see docs/DATA_OPERATIONS.md).
- Records: journal citation index round 8 installed (43,588 and 29,997 rows), the Events article lists relinked to it (17 more events with articles) and the 737 new links rated with Claude for about $2 on the project lead's approval (`docs/DATA_OPERATIONS.md`).
- Search One Text: the passage summary links references written with a Roman act number, as plays are cited (the project lead, 2026-10-20, on a Hamlet search whose summary cited III.1.66 and I.2.135 without links).
- Inscriptions and papyri show their text and spell out their editions (the project lead, 2026-10-20: "We get all the meta information about the inscription. Everything but the text itself", and on "Not. Sc.": "We have the room to spell things out"). Each document card on an event page shows the text of the inscription or papyrus, cut at 800 characters, above its record line, with the words that name a participant or the place highlighted (the word forms the Mentions store recorded for that document). Edition abbreviations are written out with the abbreviation kept in parentheses ("Corpus Inscriptionum Latinarum (CIL) 11, 01923", "Notizie degli Scavi di Antichità (Not. Sc.)") on event cards, the document page and the documents results list. Forty-six certain expansions in `client/src/utils/editionNames.js`, unknown abbreviations left as written.
- Events, Coins and Objects open in every view (the project lead, 2026-10-20: Events chosen from the People, Places & Things menu in the Literature view returned to Intertextual Search). The three pages no longer send a visitor back to Search when their collection is switched off, and an event page shows all four tabs in every view. The collection switches still decide what a search covers. The event page also survives a response that lacks one of its lists.
- Tessa reads a book and a short title in a comparison request (the project lead, 2026-10-20, on "compare Lucretius book 1 with Ovid Met book 1": "This is a dumb response"). "Lucretius book 1" and "Ovid Met book 1" now give Lucretius 1 against Metamorphoses 1, where Tessa offered all of Lucretius against all of Ovid. A short title counts only right after its author, and an author with several works named with a book is still not guessed. Her reply says what the link sets up and to press Search, and the link shows the two texts by name.
- Events page: the list opens in alphabetical order, the same as the name box, and the Order menu offers By date, earliest first, and Most passages and documents (the project lead, 2026-10-20, "Shouldn't they be alphabetical by default then orderable by chronology?"). The route gains `sort=name` and keeps its own default for the connector.
- Events page: the name box is a dropdown you can type into (the project lead, 2026-10-20, "there still no dropdown to select events from"). A click or the arrow button opens every event with passages or documents in alphabetical order, typing narrows it from the first letter, and the ten-row cap is gone.
- The Events article ratings script never spends by default (the project lead, 2026-10-20, "you always need to ask me before spending any money"). The free gateway model is the default again, and Claude runs only with `--provider anthropic` plus `--spend-approved` naming the approval, otherwise the script refuses.
- Events article ratings remade with Claude Sonnet for all 1,113 events with articles (the project lead, 2026-10-20). YES 335 to 132, so fewer articles that cite another passage sit in the main list. `scripts/events/judge_scholarship_relevance.py` rates with Claude by default (`--provider gateway` for the old model) and reads a model reply that writes the tab as backslash and t. Run record in `docs/DATA_OPERATIONS.md`.
- People & Places: a place's page lists, under "Named by its adjective", the lines that name it only through a Latin adjective of its name (Livy's Rusellanum for Rusellae, which the corpus never names itself), after the project lead's decision of 2026-10-20. The adjectives stay their own corpus-name entities and nothing in the store is merged. The link table is `data/entity_index/place_adjectives.json` (24 places, 25 adjective entities, 970 rows, 747 lines), built by `scripts/entities/build_place_adjectives.py` from the pass 4e territory list with Gordianus (the emperor) and Phradates (a Persian name) left out and 10 Tusculanum rows (9 lines) left out because the form stands before disputatio (Cicero's Tusculanae disputationes). `GET /api/entities/<id>` gains `adjective_names`, and `/mentions` takes `adjective_of=<place id>` to apply the exclusions. Tests in `tests/test_entities_place_adjectives.py` and `client/src/components/mentions/__tests__/MentionsPage.test.jsx`.
- Records: citation indexes of round 7 installed with De legibus (145 and 85 rows), the Events article lists relinked to them, and the People & Places store of pass 4e installed (the project lead, 2026-10-20, `docs/DATA_OPERATIONS.md`).
- Citation recognizer round 8 (`backend/citations/extractor.py`, `abbrev_context_rules.json`, `abbrev_aliases.json`, tests in `tests/test_citation_round8.py`), from a second hand check on 200 fresh rows: (1) the capitalized word right before a shared abbreviation, or the author of the item before it in a list, decides the work (`Opp. Cyn.` is Oppian, `Sueton Claud. 35, Oth. 1` is Suetonius, `Schol. in Luc. Eun.` is Lucian), a name that is no author of the corpus drops a shared form (`Aristaenetus (Epist. 1.10)`), `Schol. on Lys.` with a number above the thirty-five speeches is the Lysistrata, `Eum.` beside Nepos is the life tagged `eum`, `Ars am.` keeps its first word, `Marc.` beside Luther or `Gen.` is the Gospel, and `Theog.` after lyric poets with fragment numbers is not Hesiod. It runs after the existing nearest-author lookup and before the `disambiguate` table. (2) Modern references are dropped: a single `p.` after a locus of a one-number work, a format word after the digit (`4to`), a bracketed count, a list of known abbreviations (`Thes. L. L.`, `Bull. d. Comm.`, `T. and C.`), a number past the last book of a two-level work (`Cons. 11, 42`), a bare number past 200 after `Inv.` or 100 after `Cons.`, a number and a capital word after a name written without a period (`Livy. 21 TLL`), and Middle English with the thorn read as f. (3) Two chapters after a comma (`Hdt. IV, 77, 156` is 4.77 and 4.156), the next line of a verse work after a comma (`Ars am. 2.691, 721`), and a dotted pair of consecutive lines in a one-number work (`Av. 17. 18`). The rebuilt indexes (EJC 41,724 to 43,588 rows, MUSE 28,559 to 29,997) wait for the project lead to install (PENDING in `docs/DATA_OPERATIONS.md`).
- Citation recognizer round 7 (`backend/citations/extractor.py`, `parser.py`, `scripts/citations/derive_work_line_limits.py`, tests in `tests/test_citation_round7.py`): a bare number past the last number of a work whose every corpus locus has one level is dropped (`Vit. 466` for the Life of Josephus, which ends at 430), a line past the last line of its book is dropped or goes to the other work named nearby for verse works cited by book and line (`Juv. III. 463` is Juvencus), and a number in parentheses glued to a book number is no locus level (`Ac. 1(4).15` is book 1, section 15). Both limit tables are in `data/citations/`, with two sections of slack. `Legg.` and `Laws` follow the author named like `Leg.` (the De legibus form list had given them to Cicero alone, which sent Plato's Laws to De legibus), and Cicero, De legibus joins the depth, line, book, journal and section tables. The rebuilt indexes wait for the project lead to install (PENDING in `docs/DATA_OPERATIONS.md`).
- People & Places, pass 4e contents repairs. Five entities held names that belong elsewhere and are repaired by `scripts/entity_pass4e_repairs.py` (dry run by default). The Greek epithet Κύπρις and its case forms (705 rows) leave the Cypriots for the entity Cypris, the Caresus river leaves the Carii for a new place entity (the 2 rows of the English word caresses are dropped as not a name), Γεδσούρ joins the place Geshur, Ταρρακίνα joins the place Tarracina, and the people headed Nicaeans is headed Nicopolitans. In `backend/entity_mergeback.py` a Greek form that is the people of a place (Κρῆτες, Κρῆτας beside the heading Κρήτης) is no longer read as a case form of the place name, so the place-against-inhabitants veto holds for Greek and the Cretans no longer need a hand revert (`kreta` leaves `backend/entity_merge_hand_lists.json`). Tests in `tests/test_entity_mergeback.py`. The repaired store is built, not installed.
- The whole-app render recordings in `client/src/test` are re-recorded after the day's page changes (the People, Places & Things menu, the Beta marks, the Downloads page, the Search One Text examples), and the raw-reference check no longer counts React's `ref=` attribute as a passage reference (the project lead, 2026-10-20). All 53 tests in that folder pass again.

## 2026-10-19
- Search One Text: the twelve example subjects now name themes that recur through a work (a mother mourns her son in the Aeneid, a host welcomes a stranger in the Odyssey, a dream warns a king in Herodotus, an accused senator kills himself in the Annals, wedding songs in Sappho, a besieged city surrenders in Thucydides, prodigies in Livy, the customs of the Gauls and Germans in Caesar, omens of an emperor's death in Suetonius), after the project lead found the earlier ones described single scenes (2026-10-19, "they should describe a theme or a topic"). Every subject was run live and read before it went in.
- `scripts/download_data.py` writes a stamp beside each unpacked data file with the checksum of the archive it came from, and fetches the file again when the manifest now lists a different archive (the project lead, 2026-10-19). A file unpacked before stamps existed is still skipped, and `--check` marks a stale file STALE. Tests in `tests/test_download_data_stamp.py`.
- Inscriptions & Papyri loses its Beta mark (the project lead, 2026-10-19). The mark was kept that morning until the Latin documents index was rebuilt after the Latin lemma corrections, and that rebuild had been installed at 00:20 the same day (`docs/DATA_OPERATIONS.md`), so the condition was already met.
- The core bundle is rebuilt with the Coptic bigram table in the corrected letter spelling and offered as the 20 October bundle (the project lead, 2026-10-19 evening). The substitutes map points at the regenerated filtered copies. Run record in `docs/DATA_OPERATIONS.md`.
- The Coptic bigram table is rebuilt in the current letter spelling and installed (the project lead, 2026-10-19, 21:51). The 8 August table wrote seven letters in another Unicode block than the lemmas, so a shared word pair with one of them was never found and counted as the rarest possible. The Rare Bigrams search for Coptic now rates those pairs by their real counts (Hebrews against Psalms 282 rare shared pairs where it listed 924). Run record in `docs/DATA_OPERATIONS.md`.
- Records: connection map rebuilt with the prose windows of nine prose-only works (De legibus now in the gutter and the map), the Coptic bigram table tried in the current letter spelling and restored pending a measured decision (the 8 August table never finds a word pair containing one of seven letters), core bundle install record (the project lead, 2026-10-19, `docs/DATA_OPERATIONS.md`).
- The core bundle "Run your own Tesserae" is rebuilt without the Sahidica New Testament (the project lead, 2026-10-19). `public_bundle_exclusions.json` gains a `substitutes` map and the builder uses a filtered copy for the Coptic word index, bigram table, lemma frequencies and translation-pair list, stops if a listed copy is missing, and refuses to plan when a whole-language file with restricted works is not replaced. New `scripts/corpus/filter_language_caches_by_registry.py`. The Downloads page offers the 19 October bundle (3.1 GB) with its checksum, manifest and license file again, and the recipe and data files reference name it. The project lead installed the four files at 20:26 (run record in `docs/DATA_OPERATIONS.md`).
- `DATA_MANIFEST.json` verifies again with `scripts/download_data.py` (the project lead, 2026-10-19): the five index entries regenerated on 19 October (Latin, Greek, English, Coptic, Hebrew) carried the checksum of the extracted file while the script checks the archive, so every download of them failed its check. The archive checksums from the served `SHA256SUMS.txt` are now in `sha256`, the earlier values moved to `sha256_extracted`, the Persian index entry is removed (Persian is not offered for download and the archive is no longer served), and the notes no longer say the embeddings are in the repository. Found by the delegate that built the ten new archives.
- Ten data sets are added to the Downloads page, each with a license file and a README (the project lead, 2026-10-19): the Urdu index, the People & Places and events stores, coins, museum objects, the synonym dictionaries, the Latin lemma tables, text descriptions, the citation indexes with the article sentences removed, and the window texts republished without the Sahidica New Testament, the Arabic and Persian works and eleven Iqbal collections. The project lead installed the archives in the public data folder at 18:20 after checking them, the page, `DATA_MANIFEST.json` and `docs/DATA_FILES_REFERENCE.md` list them, `scripts/download_data.py` can unpack an archive whose members sit in subfolders (the coins), and the exclusions are in `docs/DECISIONS.md` and `docs/DATA_OPERATIONS.md`.
- Cicero, De legibus is installed and live in every store (the project lead, 2026-10-19, run record in docs/DATA_OPERATIONS.md): searchable in Latin, in Theme Search and Similar Passages, in the Reader with Barham's translation. The citation recognizer reads "Leg." as Cicero's De legibus when Cicero is named and as Plato's Laws when Plato is named, the author named nearest before the citation winning when both are, and leaves a bare "Leg." unresolved (`backend/citations/abbrev_context_rules.json`, six tests in `tests/test_citation_context_rules_legibus.py`, five of them through the recognizer against the production table), and the Search One Text scope note gives the new window count. Found on the way and recorded as the next item: a work whose passage windows are all prose-sized has no entry in the connection map and an empty Reader gutter.
- A work whose passage windows are all paragraph-sized (long prose imported since 2026-10-11, such as Cicero's De legibus and the parts of Cassius Dio and Diodorus cut that way, 37 works) now gets a Reader gutter and a place in the connection map (the project lead, 2026-10-19). `connection_density` answers with the work's prose windows when it has no fine windows, and `scripts/build_connections_map.py` (`select_subset`) adds those works' prose windows to the fine-window subset. A work with both scales keeps its fine windows. Tests in `tests/test_prose_only_gutter.py`. The map is rebuilt after the merge (run record in docs/DATA_OPERATIONS.md).
- Events: every judged article row shows the model's one-line reason under it, not only the rejected rows, so a reader sees why an article on Plato's Cave is listed for the Sicilian Expedition (it compares the Syracusan quarries).
- The People, Places & Things menu lists all five pages in both views (the project lead, 2026-10-19). The collection switches decide what a search covers and which Reader tabs show, and no longer hide a page from the menu. The documents pages stay gated on the server switch alone.
- Events page: the "Search by name or place" box suggests up to ten matching events as you type (two characters or more, accents and case ignored, label starts first), arrow keys and Enter open the highlighted event, and Enter with nothing highlighted still searches. New route `GET /api/events/names` (every event once, cached in the process and for an hour in the browser, not exposed to the connector). Tests in `client/src/components/events/__tests__/events.test.jsx` and `tests/test_events_api.py`.
- Help reorganized around how a visitor meets the site (the project lead, 2026-10-19): six groups (Start here, Searching the literature, Reading, People, Places & Things, Languages, Reference & tools), Help opens on Start here, Getting Started and The Types of Search merge into Start here, Understanding Results and Reading the results merge into Reading the results, Search One Text and Cross-Language Search move into the searching group, Theme Search and the Reader are shortened with their method detail moved to How the system is built, the String Search patterns move to Match Types, and Upload Your Text has its own page at /upload-help. The old section ids still open the sections they merged into. The Collections and People, Places & Things sentences now say the menu lists all five pages in both views.
- The Downloads page and the data files reference are brought up to date with the public folder (the project lead, 2026-10-19): the Persian, Urdu and Arabic text and embedding buttons are gone (the route refused them), the page says the 14 October bundle and the window-text archive were withdrawn and links neither, the developer file list covers the Hebrew and Coptic indexes, the Coptic parses and the passage window archives, counts and sizes are those of the folder, the methodology link points at a file that is in git, and a "For developers" list names the API description, the local connector and the AI guide. Records: three public downloads withdrawn (window texts archive, 14 October bundle, GPU job inputs) in docs/DATA_OPERATIONS.md.
- Help corrected against the site as it is: the "in testing" labels of Events, Coins and Objects are gone (Events says it carries a Beta mark), the Coins total is 106,176, Coins and Objects now sit in the People, Places & Things menu and are on in the History view, Events opens only with Inscriptions or Papyri, the Literary profile includes Scholarship, the Reader's tab order and the papyri source (DDbDP texts, HGV records) are corrected, Theme Search states 684,503 windows, paragraph windows for long prose and the 300-row reading step, the language counts follow the live list, the dictionary and cross-language dictionary counts are brought up to date, the Latin 92 percent figure is dated and marked as not re-run since the October lemma-table change, and the AI guide link points at the current file. Prose cleaned (em dashes, semicolons, many colons, British spellings), and a new Help section, "Collections, Beta marks and other controls", after the views section. No behavior changes. Test in `client/src/components/pages/__tests__/HelpPage.controls.test.jsx`.
- Cicero, De legibus added from The Latin Library (181 sections: 63, 69 and 49 in the three surviving books), with Francis Barham's 1841 translation aligned by speaker turn (all 181 sections, 69 units, public domain). `scripts/corpus/latinlibrary_to_tess.py` gains the converter (`de_legibus`), `scripts/translations/align_de_legibus.py` the aligner, `data/citations/abbrev_patch_round7.json` the abbreviation record the citation tables lack. The text, provenance row, description and genre row are in the pull request. Every store is staged and the install is PENDING in docs/DATA_OPERATIONS.md.
- The Start here panel scrolls to just below the sticky bars when opened from the header (it used to land half under them), gains an eighth answer for People & Places, and its descriptions are brought up to date (the Reader's translations and scholarship, Theme Search in every corpus language, Collections switched on from the top row). Tessa's "where do I start" answer changes with it.
- Records: the round 6 citation indexes installed with the De legibus table slip fixed and the events Scholarship table relinked, the connector mentions tool switched on at 09:01, and the connector notes that still called People & Places a trial corrected.
- Coins and Objects lose their Beta marks in the top row (the project lead, 2026-10-19): both pages show the coin types and museum objects as their sources publish them, and neither has changed in substance since it appeared. Search One Text, Inscriptions & Papyri and Events keep theirs.
- The top row groups People & Places, Events, Inscriptions & Papyri, Coins and Objects under one menu labeled "People, Places & Things" (the literary pages stay direct tabs), and a bare visit to the site address opens the page and address the visitor last left, kept in the browser only.
- Records: the repaired People & Places store (pass 4e) installed on production and the page live for everyone, with the before-and-after entity search checks (#1046).
- People & Places goes live for everyone on the repaired entity store: the `?entities=1` trial gate and its hook are removed, so the navigation entry (no longer marked beta), the page, the Reader's Shared names links and the Help section show to every visitor, and the Help section describes the page as a live feature. No route refuses without a flag, and the connector tools stay off until `TESSERAE_ENTITY_TOOLS=1` (the lead's production step). Installing the repaired store is also the lead's step.
- The public Coptic index download leaves out the Sahidica New Testament (27 works indexed, academic-use license): `scripts/corpus/filter_index_by_registry.py` removes every registry work from a copy of an index, recomputes `lemma_doc_freq` and vacuums. The downloads page entry points readers to Coptic Scriptorium. The site search keeps the text. Install is PENDING in docs/DATA_OPERATIONS.md.
- Records: the vector untracking and the Greek-Latin set A load marked run with their figures (13,760 pairs inserted, 13,943 accepted entries, Od. 5.306 against Aen. 1.94 at rank 15 of 526); two decisions recorded (Rome and the Romans stay separate, Sahidica leaves the public Coptic download); the review-table loader puts the repository root on its path so it runs from any folder (#1044).
- The 1,703 per-line vector files under backend/embeddings/ leave git (untracked, the directory stays ignored); the data files reference and the setup notes say they are built or downloaded. A text replacement re-encodes its vector file as a documented production step (#1041).
- Dictionary: `scripts/dictionary/load_review_entries.py` loads judged Greek-Latin pairs into the `dictionary_review` table under one source name (dry run by default, exclusion file, per-row notes from the two models' verdicts, `--unload SOURCE` removes the whole set). No pair is loaded by this change. The first set, 13,831 pairs both gateway models accepted, is recorded as PENDING in docs/DATA_OPERATIONS.md.
- Data downloads: the five index archives and the passage index (now per-language slices with their licences) regenerated from the live stores; DATA_MANIFEST.json and the data files reference updated (docs/DATA_OPERATIONS.md).
- Document image links: two more rewrite rules, each checked in a headless browser on five ids. The U.S. Epigraphy Project's dead image paths (59 rows) now point to the inscription's own page, which shows its photographs, and the 18 leftover old CIL viewer links point to `cil.bbaw.de/ace/id/KO...`, which lists the photographs. The USEP host leaves the dead-host list. The APIS (papyri.info) and I.Sicily replacements were checked too and fail: the APIS page shows metadata with no image (and one id gave 404), and the I.Sicily host refuses a browser with an access-denied page, so those rows stay hidden. Rules and tests in `scripts/documents/image_url_rules.py` and `tests/test_document_image_links.py`. Production needs `fix_image_urls.py --apply` run before the page code is deployed, or the 59 USEP rows show their old addresses.
- Front-end faults: Search One Text shows no band label and no band color when the route's note says confidence is not rated (it printed "Strong match." over that sentence). The Reader's selection toolbar goes above the first selected line when the pane and the screen have room for its measured height, otherwise below the last selected line, so it no longer hangs over the two lines after the selection. Theme Search never puts the "weak neighbor" tag on the best-scoring result. The comparison grid's header reads "Blocks of 100 lines" when the works have no book divisions. The Cross-Language page offers Coptic to Greek, which the server already listed.
- Documents search: the default relevance order puts a hit whose matched words are all stock formula words (the lists in `data/documents/formula_words_*.txt`) behind every hit that matched something else, and `hide_formulas` drops the formula hits before their metadata, restored-word and ranking lookups (same results and hidden count; dis manibus 1.6 s to 1.0 s, hic situs est 1.1 s to 0.2 s worst case). `data/documents/formula_words_cop.txt` added for Coptic (function words, 91 lemmas).
- Citation recognizer round 6, from a hand check of 200 sampled rows: (1) a letter followed by an apostrophe (`Per l'inclita`, `Sert l'enging`, `dell'`, `d'`, `c'`, `qu'`) is Italian or French, never a Roman numeral or part of an abbreviation. (2) A locus followed by `pp.` or by a publication year (with at most a page range between), a locus that is itself a year no line or book of the work reaches, and the words after a capitalized abbreviation plus `for`, `fur`, `of`, `de` or `zur` (a journal title: `Tid. for fil. og paed.`) are bibliography, not citations; lower-case `mos.` joins `man.`, `long.`, `lat.` and `publ.` as no work. (3) A short form yields to a nearer author: an author named right before it or in the previous item of the same list (`Sen. Ep. 95, 22; de Ira` is Seneca's De ira), `Tert.`, `Lact.`, `Nep.` and `Juvenc.` before a title make it that author's work, a list of Christian poets makes `Juv.` Juvencus, `vit. Att.` is not Cicero's letters, `Apo.` needs Aristotle named, a biblical book (`Marc. 9:48`, `Num.` after `Exod.`) is no classical work, a locus beyond the work's last line or book is dropped (or goes to the other work: `Phoen. 1005` is Euripides), and a Pindar ode number above fourteen is dropped. (4) A parenthesized line after a locus of two or more levels is the other numbering of the same line: Plautus takes the continuous line (`Men. 1, 1, 26 (102)` is 102), Terence keeps act, scene and line. (5) A comma plus a space and a number with a point (`Iul. 2, 49.1-4`, `Dem. 20.35, 49.52`) or, after a locus of two levels or a range, a range, a Roman book after an Arabic chapter (`Hdt. I 191, VIII 40`), and Plautus line numbers above five (`Mil. 146, 298`) separate loci. (6) For Cicero's speeches and treatises (`backend/citations/work_section_numbered.json`, written by `scripts/citations/derive_work_section_numbered.py`) a printed locus with one level more than the corpus depth drops its chapter level when both last levels are numbers and the section is not smaller than the chapter (`de orat. 1, 52, 225` is 1.225). (7) A number after a closing parenthesis and a comma belongs to the next list item (`Eur. Hipp.), 2.10`). Tests in `tests/test_citation_round6.py`; nine tests in `tests/test_citations_forms.py` and one in `tests/test_document_citations.py` changed because they asserted the old chapter-level and `CIL VI` behavior. The index rebuilds and installs are the lead's.
- Citation recognizer round 5: a Pindar book letter now also reaches a list of odes (`Pind. Pyth. IV, V, IX` gives p.4, p.5, p.9) and a letter written after the author's name (`Pi. I. 8.47` gives i.8.47); a colon followed by a space or a closing parenthesis ends a locus, so a page number after it no longer joins on (`Isth. I, 23: 07`, `Aen. 7.803-17).2`); a level that starts with a zero is not a level; the lower-case words `man.`, `long.`, `lat.` and `publ.` are not works; `Ann.` (two levels), `Th.` (two levels), `Str.` (two levels), `Arr.` (three levels) and `Ben.` (three levels) resolve to Tacitus, Thucydides, Strabo, the Anabasis and Seneca when no author is named. Tests in `tests/test_citation_round5.py`; the table and index steps are the lead's.

## 2026-10-18
- Events: each Scholarship article is judged for its bearing on the event by the gateway model (YES, PARTLY or NO, with a reason of fifteen words), from the article's title, journal, year and the sentences in which it cites the event's passages (the citation indexes hold no abstracts). The tab lists YES rows first, PARTLY next with a small tag, and keeps the NO rows under one line ("N articles cite the passage for another reason") that opens on click. The verdicts live in a `scholarship_relevance` table of the events store, built by `scripts/events/judge_scholarship_relevance.py`; a store without the table shows the tab as before.
- Events: when no inscription or papyrus names a participant or the place of the event, the Inscriptions & Papyri tab says so and keeps the regional list (documents from the region dated within the event's years) behind a disclosure, instead of presenting loom weights and votives as evidence about the event.
- Events: the Scholarship tab orders each group by whether the article's title names the event (its label, place or a participant), then by how many of the event's passages it cites, then by passage rank, and journal apparatus rows ("Reports", "Brief Mention", "Volume Information") are dropped. The production events store was rebuilt the same night with the documents that name the participants or the place and the Scholarship table against both citation indexes (docs/DATA_OPERATIONS.md).
- Search One Text: Tessa's summary of the passages found is a synthesis of up to 220 words over the first twenty passages, naming the aspects of the subject with cited examples (was 120 words over twelve). Reader: the first-visit notice is three short sentences. Fourteen Coptic texts named from file fragments ("Life, John.kalybites") now read "Sahidic Coptic, Life of John Kalybites" and the like, and Theodosius of Alexandria's Encomium on Michael the Archangel is named.
- Reader: a line quoted outright and echoed elsewhere now shows both gutter boxes, the solid count first and the dashed possible-echo count beside it. The solid mark had hidden the dashed one, so Aeneid 1.1 showed "2" while its Reuse tab listed seven possible echoes.
- Loci keep every level: a Hamlet card read "1.66" for III.1.66 and a Faerie Queene card under Book 3 read "9.359" for 3.9.359, because the server's short-locus rule cut a Roman-numeral act as if it were a text-id prefix and the Reader's card rule kept the last two levels only. Both now keep the whole locus (`format_short_locus`, `shortRef`).
- Greek-Latin dictionary: the numeral adverbs (δίς bis, τρίς ter, τετράκις quater, through μυριάκις milies, with ὁσάκις quotiens and τοσάκις totiens) are added. The best-known Knauer parallel, Od. 5.306 "τρὶς μάκαρες Δαναοὶ καὶ τετράκις" against Aen. 1.94 "o terque quaterque beati", shared one dictionary word (μάκαρ = beatus) and the two-word gate of the Greek-Latin search dropped it; it now shares three. Approved by the project lead.
- Events store scripts: `scripts/events/add_naming_documents.py` adds to each event the inscriptions and papyri that the Mentions store links to its participants or place and that fall within its years widened by fifty (an option leaves out the undated ones), and `scripts/events/relink_scholarship.py` now joins the Project MUSE index to the EJC index in one run prints the article count from each, and adds a second group of articles that cite within the span the event's leading passages cover (the Events page shows the two groups under separate headings). No production store changes with this pull request.
- Events store scripts: `scripts/events/add_naming_documents.py` adds to each event the inscriptions and papyri that the Mentions store links to its participants or place and that fall within its years widened by fifty (an option leaves out the undated ones), and `scripts/events/relink_scholarship.py` now joins the Project MUSE index to the EJC index in one run prints the article count from each, and adds a second group of articles that cite within the span of the event's leading passages in each book (the Events page shows the two groups under separate headings). No production store changes with this pull request.
- History view: Coins and Objects move up the menu to sit with Inscriptions & Papyri, ahead of Theme Search and Intertextual Search (they had fallen into the More menu on ordinary screens).
- Events store scripts: `scripts/events/add_naming_documents.py` adds to each event the inscriptions and papyri that the Mentions store links to its participants or place and that fall within its years widened by fifty (an option leaves out the undated ones), and `scripts/events/relink_scholarship.py` now joins the Project MUSE index to the EJC index in one run and prints the article count from each. No production store changes with this pull request.
- Events page: the passage labels read Narrative and Mention (defined in Help), the Inscriptions & Papyri tab leaves out documents whose dating span is wider than fifty years and lists first those that name a participant or the place (found through the Mentions store), every card shows its record id, and the Events tab in the navigation returns from an open event to the list.
- Theme Search and Search One Text: the strong marks follow the order of the list. They were set from the index score against the work's band before the reader re-ordered the list by its own score, so a result marked strong could stand below unmarked ones (Hamlet, the soliloquy at place six). The band's count of strong results is kept and the marks go to the head of the reader's order.
- Reader: the History view opens on a historian (Livy for Latin, Herodotus for Greek, the same two works Intertextual Search starts from in that view) and follows a view switch while nothing is selected; before, it opened on the Aeneid in every view. Search One Text: the author control follows the work, so a work set by a view switch or a link never sits under another author with an empty work box. Intertextual Search: the large-comparison warning no longer appears for a pair whose result is already in the results cache (`/api/fusion-estimate` answers `cached: true`; the Persian default pair warned of a long search and then answered at once). Author notes: the Anthologia Graeca and Eberhard notes are cut to their dates, the rest kept in the unsent `editorial` field. A work filed under its own name (Chanson de Roland, Nibelungenlied, Carmina Burana) is no longer named twice on cards and in citations.
- Thirty-six Greek-titled works and Ferdowsi's Shahnameh renamed to Latin titles in the repository: the 36 Greek-letter text files in `texts/grc` are renamed with their line tags rewritten (`<work N>` form, and the two Antisthenes files' broken `<antisthenes. N>` tag now `<antisthenes.aiax N>` and `<antisthenes.odysseus N>`), and every tracked file that names an old id (citation tables, descriptions, genres, text-type override, poetics signatures, recorded request lists, tests) takes the new id. `ferdowsi.diwan` becomes `ferdowsi.shahnameh` in the tracked files (its text file is not tracked). New `scripts/corpus/rename_batch_2026-10-18.sh` runs `scripts/corpus/rename_work.py` over the 37 rows on production, dry run then `--apply` per row, and prints the follow-up checklist. List: research/corpus/renames_2026-10-18.tsv.
- The Mentions page is named People & Places (the project lead, 2026-10-18): navigation label, page heading, Help topic and section, the Reader's shared-name link and the connector tool's description; the address `/mentions` and the trial flag `?entities=1` are unchanged, and the word mention stays for the lines themselves. Reader: the results panel no longer paints over the navigation's More menu on large screens (the panel's phone bottom-sheet stacking value stayed in force at every width, so the menu's lower items, Help & Support among them, were hidden on the Reader page).
- Reader: inscriptions and papyri are listed under Verbal parallels (when Inscriptions or Papyri is on) in a section of their own, found by the same request as the literary list (query, refs, `rare_focus`) with `collection: 'documents'` and 20 results at first, and the Documents tab is removed. `/api/line-search` with `collection: 'documents'` now applies `rare_focus` like the literary path (`rare_focus_filter` passed to `_line_search_documents_only`): a document sharing only commonplaces is hidden and counted in `rare_focus.hidden`. The Line Search page does not send `rare_focus`, so it is unchanged. Tests in `tests/test_documents_rare_focus.py` and `ResultsPanel.documentsSection.test.jsx`.
- Rename tool (`scripts/corpus/rename_work.py`, `rename_work_in_passage_index.py`): line tags and references keep their own separator, so the Greek corpus's "<work N>" form and a broken "<author. N>" tag (through `--old-tag`) are rewritten along with the Latin "<work.N>" form, in the text file, the inverted index and the lemma cache. A change of the work title now moves the passage index through the passage tool's leaf mode, with the references included, where before it was refused. The Mentions store (`data/entity_index/entities.sqlite`, windows and mention line references) is an eighth store the tool renames. Groundwork for renaming the 36 Greek-titled works and Ferdowsi's Shahnameh; five tests added.
- Mentions (trial, `?entities=1`): the Reader's "Shared names" on a Similar Passages card link to the Mentions page with the name as the query (only while the trial is on), and the page reads `?q=` on load and runs the search. The connector gains the tool `find_mentions` (a name returns the matching entities with headings, types and line counts, an `entity_id` with optional `language` and `page` returns that entity's mention lines, 50 a page), hidden and refused unless `TESSERAE_ENTITY_TOOLS=1`, off by default. Help gets a Mentions section (`#mentions`) after Theme Search. Tests in `tests/test_mcp_find_mentions.py`, `HelpPage.mentions.test.jsx`, `ResultsPanel.sameNames.test.jsx` and `MentionsPage.test.jsx`.
- Entity mentions, stage 4: the Mentions store gets four changes and is rebuilt on the corrected Latin lemma table. Key collisions are split by stem (the spellings of a corpus-name key are grouped by their first six transliterated letters, and when two or more groups each hold 5 lines in 2 works the model names each group, so the key `massi` becomes Massilia, Masinissa and Massiva, `karno` becomes Carnutes, Carni and Carnuntum, 2,596 keys are tested and 1,109 split into 2,519 names). Every corpus name and promoted entity gets search names made from the stems of its spellings (`search_names` source `form`) that `/api/entities/search` matches, so Massilia and Marseille find Massilia. The heading of a place entity ranks demonym endings (`backend/entity_demonym_suffixes.json`) below place names and builds the nominative in -a from an oblique first-declension stem, a rule that reaches the Greek headings of eight list places. A Greek label that is a spelling of another name of the same key is left out, so Carnutes no longer carries Κάρνοι. On the 180 fixed pairs precision on kept is 88.46 percent as before, and the new mentions that the corrected table adds to the list entities are right in 14 of 40, so the store is not for install until the maintainer decides. Fix pass 4b: a group is carved only when the model names it a different entity that holds 10 lines in 3 works on its own, everything else stays with the existing entity (892 keys split into 1,342 names, against 1,109 into 2,519 before, and no carve removes an installed id), demonym endings demote forms of places and regions only, and the 20 (list entity, lemma) pairs the corrected lemma table adds go through the confirmation question (8 token links blocked). The 50 new list mentions are right in 25, so the store still waits for the maintainer. Fix pass 4c: each new lemma pair also gets the question whether the word is the name itself or an adjective or ethnic formed from it, and a lemma with a derived-adjective ending is blocked when the entity lists a noun form of its own name, which leaves 37 new list mentions, 25 of them right. Merge pass 4d: a carved name that names the same referent as the entity it was carved from (Nerea for Nereus, Tyrians for Tyrii, Tolosa for Toulouse) is merged back, first by a stem rule on the case endings and then by a model question answered SAME, DIFFERENT or UNCLEAR, with a veto for a place beside its inhabitants (`backend/entity_mergeback.py`, step `merge4d` of `scripts/entity_promote.py`; 69 of 1,326 carved names merged, the 180 fixed pairs and the 37 new list pairs unchanged). Pass 4e: after the maintainer read the 69 merges, 14 are reverted and 3 are made by hand (`backend/entity_merge_hand_lists.json`, `--hand-lists`), which leaves 58 names merged. (#1016).
- Date chips read centuries whole: "fl. 3rd c. CE" showed a chip "3" with "rd c. CE" beneath it (Quintus Smyrnaeus on a Theme Search card), because the card took the leading digits of the note as a year. The 44 author notes written as centuries now give chips such as "3rd c. CE" and "c. 2nd-3rd c. CE". The internal commentary that 43 author notes carried after the date (import sources, era-label rules, rename history) moved to an `editorial` field the API does not send, so cards show only the date. The Hebrew Bible, undated and so listed last in chronological order, takes year -600 and the note "comp. c. 10th-2nd cent. BCE".
- Latin lemma table, corrections file and fill from the corpus parse: `backend/lemma_tables.py` `load_latin_lemma_table()` loads `data/lemma_tables/latin_lemmas.json` and applies `data/lemma_tables/latin_corrections.json` over it, and the lemmatizer, the index builder, the hapax and fusion paths, the lemma expander, the prose-window rarity loader and the cache manifest now all call it. The file holds 76,391 forms (5 hand corrections including `c`, `facies` and `actius`, 2,774 assimilated-prefix spellings, 73,612 forms filled from the LatinPipe parse of the corpus under an 80 percent agreement rule, after the maintainer's reading dropped 263 filled forms with 856 tokens), each with its source and evidence in `data/lemma_tables/latin_corrections_provenance.csv`. The cache manifest hashes the corrections file and reports a cache built without it as stale. Nothing is live until the Latin caches, index and bigram table are rebuilt from it and swapped on production. (#1009).
- Greek-Latin evaluation scorer, new defaults: the evaluation scorer now counts distinct words (`crosslingual_dict_count` `words`, `XL_DICT_COUNT` in the benchmark scripts) and holds the rarity multiplier at 1.0 for a pair that rests on one distinct dictionary word and has no syntax match (`XL_RARITY_VARIANT` `v2`, which the site's evaluation path already used, so the benchmark scripts and the site now agree). `crosslingual_lone_pair` stays `keep`. The cache key and the poll job key of an evaluation-scorer search now always carry the count (`count_words` or `count_pairs`), so no result cached under the old counting is served for a default request. The live scorer and every default site result are untouched, because only a request that chooses `crosslingual_scorer=evaluation` is affected. `crosslingual_dict_count=pairs` and `XL_RARITY_VARIANT=baseline` restore the earlier figures, and the connector's `cross_language` tool now passes `pairs` through. Measurements in docs/DECISIONS.md.
- Data operation: the Greek and Latin reuse tables (`cache/reuse_pairs/grc.db`, `la.db`, the Reader's Reuse tab) rebuilt from the 2026-10-17 caches with the streaming builder and installed on production 09:23 EDT (Greek 902 works, 111,066 pairs; Latin 783 works, 309,361 pairs; peaks under 1 GB), with `.bak-prestream-20261018` copies; entry in docs/DATA_OPERATIONS.md (#1007).
- Reuse table builder reads one lemma cache at a time and takes `--root DIR` (`scripts/reuse/build_reuse_table.py`). The per-line tokens and lemmas the commonplace pass needs now go to the temporary index database instead of memory, so Greek (5.7 GB of cache JSON) builds at a 0.91 GB resident peak and Latin at 0.89 GB, where the all-at-once loader stalled at 12.2 GB on 2026-10-17. `--root` points the texts, caches and index it reads at another checkout, and the build prints resident memory at each stage. Output schema and statistics keys are unchanged. `stream_corpus` is the new loader, `discover_corpus` keeps its old all-at-once return for the documents builder. Tests in `tests/test_build_reuse_table_streaming.py`.
- Greek-Latin dictionary, the accepted review entries now load: `load_accepted_review_entries` in `backend/synonym_dict.py` imported `get_db_cursor` from `backend.db`, which does not exist (the function is in `backend/db_utils.py`), so the `dictionary_review` entries with status accepted (183 on production) were never added to `CURATED_GREEK_LATIN`, at start-up or from the admin reload-dictionary button, and the log carried a warning that the accepted review entries could not be loaded. With the import fixed, 17 of the 183 are pairs the loaded dictionary files do not hold and the other 166 are already present. This changes the matches of any Greek-Latin search that meets one of the 17 pairs. Test in `tests/test_review_entries_loader.py`.
- Entity mentions, stage 3b (trial, switch `?entities=1`): the recall gap in oblique cases, search names with near spellings, and three label faults. (1) A list entity's lemma set gains the table lemma of every capitalized case form of the stem of each listed form (`case_form_extension` in `backend/entity_lemma.py`, `build_store(case_forms=True)`), so Latin Rhodi, Rhodo and Rhodum, whose table lemma is rhodos, count for the island listed as Rhodus. Each new (entity, lemma) pair is judged by the campus gateway model as in stage 1d, and the windows of lemmas judged another entity's name are put to the model in both candidate orders. (2) Every list and promoted entity has search names, the usual English name and up to three other spellings a model gives, stored in the table `search_names` and used only to find an entity, never to match a mention. The usual name ranks like a label and the other names half a step behind. A search whose exact and prefix matches are only corpus names, or whose best match has fewer lines than a list or promoted entity within edit distance two, lists those entities under "Near spellings". (3) A merged group of promoted entities takes its label by the heading rule and not from the surviving key, a promoted entity keeps a Greek label only when its names key is the entity's key or the key of one of its Latin-script forms, and a split whose main spellings share no start with its label is asked for the label. The built stores stay out of git; the one without the extension (`entities_stage3b_noext.sqlite`) was installed on production on 2026-10-18 at 03:26. The case-form extension is off by default (`--case-forms` in `scripts/entity_stage3b.py`) and stays a measured option. Fix pass: a case-form lemma must be stem-consistent with the listed form and a gateway question must call it a name, the Greek label rule compares stems with the entity's Greek forms, a second split label must pass the five-letter and one-script tests, and near spellings need a query of five letters or more. Tests in `tests/test_entities_stage3b.py` and the page test (#1004).
- Data operation: 33 per-line semantic vector files (22 Latin, 7 Greek, Macrobius, Lamentations, Salutati, the English New Testament) whose row counts differed from their texts were re-encoded and replaced on production, with backups (docs/DATA_OPERATIONS.md, 2026-10-18 02:09). The 2026-10-06 fill had counted tag lines, so a text with empty tag lines had one row too many per such line and every later line read the vector of the line before. New `scripts/corpus/embedding_census.py` (census of every vector file against the cached search units, and a rebuild of the mismatched ones into a staging folder).

## 2026-10-17
- Greek-Latin dictionary, two rows removed after a reading of the first blind sheet: `διάνδιχα,biremis` (a V3 row of `greek_latin_dict.csv`; διάνδιχα means "in two parts" and biremis is a ship with two banks of oars) and `ὁδόσ,modus` (a row of `perseus_greek_latin_v6_additions.csv`; the Latin adverb modo is lemmatized as modus, so every "modo" matched ὁδός). Both files are static, with no generator, and `originals_v3/` is untouched. This changes the matches of any search that used those rows.
- Greek-Latin evaluation scorer, two settings that default to today's behavior: `crosslingual_dict_count` (`pairs`, default, or `words`) counts a dictionary match as matched word pairs or as distinct words (the smaller of the distinct Greek and Latin lemmas, so one Latin word matched to a name and its patronymic is one word), and `crosslingual_lone_pair` (`keep`, default, `rare` or `drop`) treats a pair that rests on one distinct word: `rare` keeps its dictionary channel only when every matched word is at or under its language's `rare_word_threshold` on corpus document frequency and otherwise leaves the pair to its other channels, `drop` removes it. Read where `crosslingual_scorer` is read (request body, poll route, connector tool), part of the cache and poll keys only when not default, honored by `make_fused_scorer` (also through `XL_DICT_COUNT` and `XL_LONE_PAIR`) and by `backend/crosslingual_evaluation_path.py`; the live scorer already counts distinct words and ignores both. The two benchmark scripts count a pair removed by `drop` as not retrieved. New `scripts/review/crosslingual_count_measure.py` (recall, precision, thresholds, key table and sheet runs on read-only lemma caches). Tests in `tests/test_crosslingual_count_setting.py`.
- Data operation: Latin and Greek lemma caches, inverted indexes and bigram tables rebuilt table-only with the production interpreter and swapped in (22:07 EDT); `cache/lemmas/MANIFEST.json` written and checked with `scripts/corpus/lemma_cache_manifest.py --check`; reference search and golden check unchanged in content; detail in docs/DATA_OPERATIONS.md.
- Entity mentions, stage 3a (trial, switch `?entities=1`): every corpus name gets a proper heading and the frequent ones become entities. A corpus name's heading is now the best Latin-script nominative among its spellings with the Greek form beside it ("Sarpedon · Σαρπηδών"), not its most frequent raw spelling, and every route returns `display_label`, `display_label_la` and `display_label_grc`. Corpus names with at least ten lines in at least three works (7,734) were judged by the campus gateway model (type, Latin and Greek nominative label, one-line description, and whether the spellings hold more than one name). Names judged person, place, deity or people become entities of source `promoted` with id `pn:<key>` (5,809), ranked in the search with the list entries and labeled "Named in the corpus, identified by a language model" with their type and description. A name whose Latin label is a list entity's label or form (821) is an alias of that entity and stays listed under it, and the list entities' own mentions are untouched. New module `backend/entity_promote.py`, new script `scripts/entity_promote.py` (prepare, ask, build, draw), new tables `entity_labels` and `entity_merges`, and the catalog reads them. Promoted entities that share a type and a Latin label (or a Latin label and another's Greek label after the names transliteration) are one entity with every key kept in `entity_aliases` (5,809 became 4,679), splits that contradicted their label were asked again, and each promoted description is kept only when the model confirms it or its own correction (1,967 of 4,679 remain, the page shows the type alone for the rest). `ei.translit` is the names transliteration without the cut to five letters. Tests in `tests/test_entity_promote.py` and the Mentions page test (#1001).
- Line Search: a regex search of one pattern with no whitespace lists its lines, as a single exact word does. It used to return nothing, because the rule that wants two distinct matched words applied to every regex search. A regex with a space still wants two matched words, exact mode is unchanged, and the matched words of a one-pattern regex are the strings the pattern matched. A count-only regex search no longer answers with a word's document frequency.
- Entity mentions, stage 2b (trial, switch `?entities=1`): the Mentions search also lists the corpus's own capitalized names under "Names in the corpus", an entity view says which corpus names belong to it ("Named in the corpus as Rusellanum (6)", adjective forms marked), a search with no match offers near spellings (edit distance two), and the counts and rows are lines, not windows: `mention_rows` gains `line_ref` and `form_key`, so two overlapping windows that hold one matched line are one row. A new route `/api/entities/<id>/documents` and a section "Inscriptions and papyri" list the documents (`document_mentions` table, credit on every row, 503 unless the documents collection is on). `scripts/build_entity_index.py` gains `--lines` and `--documents`, `--check` covers both; code in `backend/entity_extras.py`. A list entity claims a corpus name only by its own forms or, for a place, its stem plus an adjective suffix; the documents table leaves out documentary formula words and words that are mostly lower case in the literary corpus; and `--catalog` stores the search catalog as the table `entity_catalog`, so a cold worker answers its first search in under a second.
- Lemma cache manifest (no route, no data change): `scripts/corpus/lemma_cache_manifest.py` writes `MANIFEST.json` beside a lemma cache folder (build date, builder, code commit, sha256 and modification date of the four lemma tables and of `backend/text_processor.py`, interpreter, whether fallback lemmatizers were available, file counts, differing shares) and `--check` compares it with the tables and tokenizer in a checkout, printing `in step` or `stale` (exit 1). A cache file records only the hash of its text, so until now a cache built before a table change looked like a current one. Standalone, since no shared stale-stores check exists. Test: `tests/test_lemma_cache_manifest.py`.
- Entity mentions, stage 2 (trial, switch `?entities=1`): duplicate entries merged at build time (`merge_duplicate_entities` in `backend/entity_index.py`: same label and type, a Pleiades place and a list entry of one label, or two list places with nested Pleiades ids and two shared forms, each merged entity keeping both ids in the `entity_aliases` table), stage 1d judgments carried over the merge (`reuse_answers`, `decisions_by_index` in `backend/entity_lemma.py`), new steps `evalstore` and `movers` in `scripts/entity_model_pass.py`. New read-only routes `/api/entities/search`, `/api/entities/<id>` and `/api/entities/<id>/mentions` (`backend/blueprints/entities.py`, store path from `TESSERAE_ENTITY_STORE`, 503 when absent, listed as site only in the connector manifest), and a Mentions page at `/mentions` with a tab after Theme Search, shown only when the visit carries `?entities=1`. Tests in `tests/test_entities_routes.py`, `tests/test_entity_index.py` and `client/src/components/mentions/__tests__/MentionsPage.test.jsx` (#996).
- Entity mentions, stage 1d (no page, no route): a model pass on the entity lemma sets and on the windows that share a name between entities, run through the campus language-model gateway. `backend/entity_gateway.py` is the client (address and key read from the production `.env`, never logged), `backend/entity_model_pass.py` holds the two prompts and the answer parsers, and `scripts/entity_model_pass.py` runs the steps (prepare, pass1, plan2, pass2, eval, build, draw) with resumable judgment files kept outside the repository. `assemble_matcher` takes per-lemma decisions (drop, keep, other) and `scan_windows_lemma` takes per-window answers; `build_store(lemma_decisions=, homonym_answers=)` writes the store. Tests in `tests/test_entity_model_pass.py` use a fake gateway (#994).
- Entity mentions, stage 1c (no page, no route): an audit of the lemma sets. The lemma matcher drops a place's demonym or adjective lemma (endings in `backend/entity_lemma_suffixes.json`, rule in `backend/entity_lemma_audit.py`) and counts the forms listed in `backend/entity_lemma_overrides.json` as names for eight entities whose names the lemmatizer cannot reach. `scripts/build_entity_index.py --no-audit-fixes` rebuilds the stage 1b table, and `scripts/audit_entity_lemmas.py` measures the fixes. Tests in `tests/test_entity_index.py` (#994).
- Entity mentions, stage 1b (no page, no route): a second matcher, `backend/entity_lemma.py`, selected by `scripts/build_entity_index.py --matcher lemma`. A mention is a capitalized window token whose lemma is a name-like lemma of the entity, and a lemma shared by two entities is flagged `homonym`. The stem matcher stays the default. `mention_rows` gains the columns `matcher` and `homonym`. Test in `tests/test_entity_index.py` (#994).
- Entity mentions, stage 1 (no page, no route): `backend/entity_index.py` and `scripts/build_entity_index.py` build `data/entity_index/entities.sqlite`, the places, people and deities of the proper-name list merged by Pleiades id and label, their mentions in the Latin, Greek and English passage windows, and the corpus's own capitalized names from `window_names.db` as a second source. A per-entity stoplist and a neighbor-word list are in `backend/entity_stoplists.json`. `scripts/build_entity_index.py --check` reports the store stale when the passage index or the names store changed, and `drop_lines_from_work.py` lists it among the follow-up steps. Tests in `tests/test_entity_index.py` (#994).
- Reference tests: the exact-mode "arma virum" expectation is 31 results dated 2026-10-17, with the two Martial lines named (#992).
- Cross-language search, Greek-Latin: a new setting `crosslingual_scorer` (request settings, the poll route's query string and the connector's `cross_language` tool) takes `live`, the default, which leaves every search exactly as it was, or `evaluation`, which ranks pairs by the rules of the evaluation benchmarks (corpus word frequencies, the squared rarity multiplier, the benchmark's convergence bonus, syntax, and a lone dictionary pair kept from the rarity boost) with the two-lemma gate off unless asked. The phonetic channel and the translated-run boost are not part of the evaluation scorer and are left out under it. New `backend/crosslingual_evaluation_path.py`; the evaluation scorer's `make_fused_scorer` gains a `lone_pair_rule` argument (default unchanged), and a test and `scripts/review/crosslingual_evaluation_identity.py` check that on Aeneid 1 against Iliad 1 the live path's top 200 scores equal the evaluation scorer's (#991).
- Decisions: the Greek-Latin pivot dictionary through LSJ and Lewis and Short is parked, with the measurement behind the decision (#987).
- Line Search and Documents, exact mode: for Latin, u and v, i and j are interchangeable in the phrase, so "arma virum" finds Martial 8.55.19 "ARMA VIRVMQVE" and "iuvenis" finds "juvenis" (#986).
- Line Search: punctuation on the ends of a query word is stripped before lemmatizing, so a Reader line sent as it stands ("fatorum," "colla;") no longer loses every word before a mark (#985).
- Connector: `channel_token_attrs` passes through the MCP compare_texts slim dictionary and the stdio fusion_search, an outside contribution (#983, merged 2026-10-16).

## 2026-10-16
- Decisions: the Hebrew-to-Greek route through the Septuagint (default since 2026-08-27, a per-search choice since 2026-09-30, with a server switch) now has its entry in docs/DECISIONS.md.
- Evaluation: the lost LSJ/Lewis-Short pivot filter rewritten as a tracked script, `evaluation/scripts/finalize_lsj_pivot.py` (#981; the pivot dictionary itself stays undeployed pending a decision).
- Greek New Testament license: the SBLGNT is Creative Commons Attribution 4.0 since its public version 1.1 (2022-12-19); the site credit and `texts/grc/SBLGNT_LICENSE.txt` now say so instead of citing the earlier end user agreement (docs/DECISIONS.md entry).
- Data operations: Libanius orations tail run on production (lemma caches, Greek index rows, five stores, two stores' stale work ids, connections map, Theme Search word index); the planned entry is now a run record.
- Libanius orations: the three part files' line tags now read `<libanius. orations. N.M>` like the whole file (were `orations_1-11.`, `orations_26-50.`, `orations_51-64.`), so the whole-versus-parts check passes for all 145 works. New `scripts/corpus/fix_ref_prefix.py` (dry run by default, `--fix WORK OLD NEW`) rewrites the old prefix in the passage index, descriptions, reuse tables, events store and embeddings metadata; production steps in docs/DATA_OPERATIONS.md (planned). New `scripts/corpus/rename_stale_work_ids.py` renames the three old part work ids that the 2026-10-13 rename left in the reuse table and the events store. Tests in `tests/test_fix_ref_prefix.py` and `tests/test_rename_stale_work_ids.py`.
- Evaluation: the cross-language recall benchmark can query every line of a Latin range and report by a grade column.
- Evaluation: cross-language recall benchmark script generalized to any Latin work against Homer, gold passed by path.
- Channels panel: the two links read "Channel explanations" (first) and "More in Help".
- Phrase Search, channels panel (now headed "Channels and weights (advanced)"): a link that opens Help at the channels section, and a toggle that puts the one-line description under each channel; the intro no longer uses dashes and semicolons.
- Data operations (2026-10-16 12:22 to 12:42, by the lead): round 4 abbreviation patch applied; the 1827 to 1922 index rebuilt as v14 (42,212 citations in 537 works) and the Project MUSE index as v7 (26,879 citations from 1,741 articles), both installed.
- Scholarship sources page and Help: a section "What is not here, and where to look" names the years and journals the citation indexes do not cover (computed from the indexes' year spans), the in-copyright books, modern commentaries and reference works that are not indexed, and the tools a complete search needs (L'Annee philologique, JSTOR's search, the library catalog, Google Scholar); the Help page's stale article counts now defer to the live page.
- Citation recognizer, round 4. `Dem. 21.72`, `Aeschin.`, `Andoc.`, `Din.` and the bare `D.` (with Demosthenes named) reach the right speech file from the speech number (`backend/citations/speech_numbers.json`). Pindar loci carry the book letter (`o.1.1`) and the bare letters `O.`, `P.`, `N.`, `I.` count with Pindar named. `Theoc.`, `Theocr.`, `Id.`, `B.`, `Bacch.` and `Bacchyl.` resolve to the idylls, epigrams, epinicians or dithyrambs. `Lys.` and `Isoc.` with two locus levels are the speeches. The Libanius and `Aug. Ep.` ties collapse to the whole work. The table patch `data/citations/abbrev_patch_round4.json` (17 forms) is applied by the lead, see docs/DATA_OPERATIONS.md.
- Channel names in the About page and the fusion flowchart: the About page sentence now names the channels by their technical terms (lemma, exact form, sound, edit distance, semantic embeddings, dictionary synonyms, syntax, rare words and quotation), and the Help page flowchart renders its eleven chips, weight rows and result badges from `CHANNEL_SHORT` in `client/src/utils/channels.js` instead of literal strings (two-word labels are set on two lines inside the 54-wide chips). The Coptic and Hebrew method lists in Help call the embedding method "Semantic (embeddings)". Test in `FusionFlowchart.test.jsx`.
- Data operations (2026-10-16, by the lead, see docs/DATA_OPERATIONS.md): round 3 abbreviation patch applied to the recognizer table; the 1827 to 1922 citation index rebuilt as v13 (40,566 citations, was 36,163) and installed; the Project MUSE index rebuilt in full with Arethusa (25,555 citations from 1,733 articles, was 15,577 from 1,246) and installed; the Sahidica files set aside and restored at the production pull; the image host status file seeded and the weekly check timer enabled.
- Search One Text: choosing an author who has one work chooses that work at once.
- Scholarship: sources and methods. A new page, `/scholarship-sources` (under More, after Help), says what the scholarship results are made from, on what terms and by what method, from a new read-only route `GET /api/scholarship/about` (kept for an hour, `backend/scholarship_about.py`). It lists the commentaries held, grouped by the language of the works, the two journal citation indexes with each journal's years, articles, articles with a citation and citations (JSTOR Early Journal Content, public domain, and Project MUSE, licensed text shown only as one sentence), the live online services and what each returns, the methods with the measured figures (58 of 60 citing sentences right, 13 of 15 theme questions) and when each index and the commentaries folder was last updated. An "About these sources" link opens it at the matching section from the Reader's Scholarship tab, the Search One Text Scholarship box, the Theme Search scholarship list, the Events Scholarship tab, the Documents Scholarship block and the Help section. `GET /api/scholarship/sources` is unchanged (its language lookup moved to the new module). Tests in `tests/test_scholarship_about.py` and `ScholarshipSourcesPage.test.jsx`.
- Search One Text, Scholarship box: the paragraph is headed "Summary of the scholarship found" with a line saying it covers the notes and articles held here and the abstracts found online and leaves out the citing articles; the part headings and their export links wrap onto two lines instead of squeezing the heading.
- Events page: each work's passages are headed by author and title from the corpus text map ("Thucydides, Peloponnesian War") and show the locus short ("7.49.3 to 7.53.2") instead of the raw file tag, on the Passages and Scholarship tabs. Corpus rename tool `scripts/corpus/rename_work.py` now also renames a work in the events store (`data/events/event_dossiers.sqlite`) and in the translations (file, manifest, `links/`), with a `--force` flag for rows already under the new name. Covered by `tests/test_rename_work.py`.
- Render recording test: the blog archive page waits for its posts (a dynamic import) before the snapshot, so the recording no longer depends on how busy the machine is.
- Similarity Map, book by book: the hover names a row or column as "Genesis", "Book 7" or "Lines 101 to 200" (was "book Genesis"), and clicking a named book's cell lists its passages (the pair view now groups references the way the grid does).
- Image host check: a host that answers the probe with a bot refusal (401, 403, 429) counts as answering, since it serves the same pages to a browser (www.uni-koeln.de, 2026-10-16); down means no answer, 404 or 410, or a server error.
- Suggest a change dialog: the note under the email field reads "Email addresses only for replies to users. They are not published."
- Similarity Map, book by book: a scripture file holding several books (the Pentateuch, a Testament, a whole Bible) is divided by its named books in canonical order (Genesis, Exodus, ...) instead of pooling chapter numbers across books, and the hatched diagonal is drawn only when the two works are the same work (a book 1 against another work's book 1 is an ordinary cell).
- Scope box on the search pages: the generic sentence "The literary corpus, by language." no longer follows the live work counts (it is shown only while the counts have not loaded), and the Phrase Search scope names the eleven channels by their technical terms.
- Citation recognizer, round 3: the audit of 2,407 Project MUSE articles listed 37,208 citation forms the recognizer could not resolve; the top 150 forms are now decided (`data/citations/abbrev_patch_round3.json`, applied to the production table by `scripts/citations/apply_abbrev_patch.py`, which is a dry run by default). Added: 45 forms for 32 works, among them `Polyb.`, `Diod.`, `Diod. Sic.`, `Xen. Hell.`, `Theog.`, `Mostell.`, `Anth. Pal.`, `Ath. Pol.`, `Suet. Aug.`, `BGall.`, `BCiv.`, `Dion. Hal.`, `Vell. Pat.`; Diodorus, Xenophon's Hellenica and Cassius Dio get new table records. Forms that mean another work without the author (`G.`, `Her.`, `Ben.`, `Leg.`, `Gall.`, `Hell.`, `Cass.`, `Pun.`) are dropped unless the author is named nearby. A new `disambiguate` table in `backend/citations/abbrev_context_rules.json` lets the author named closest before the citation choose among works that share a form: `Met.` (Ovid, Apuleius), `Ep.`/`Epist.` (Horace, Seneca, Pliny, Ovid), `Ecl.`, `Od.` (Homer, Horace), `Tr.`, `Th.`, `Rust.`, `Arg.`, `Sat.`, `Ann.` and 20 more. With no author named they stay unresolved as before. The round 2 test for `Ath. Pol.` now asserts "not the Politics". Not changed: 29 forms for works the corpus does not hold (Cyropaedia, Diogenes Laertius, Heliodorus, the Digest, Rhetorica ad Herennium, Theognis) and publisher or place names. Demosthenes, Aeschines and Andocides speech numbers need a speech-to-work map. Production steps in docs/DATA_OPERATIONS.md (planned). Tests: `tests/test_citation_round3.py`.
- Pairwise fusion search over two whole works runs in parts instead of exhausting memory. When source lines times target lines exceed 4,000,000, `iter_fusion_search` (`backend/fusion.py`) runs the source in blocks of `FUSION_PART_SOURCE_LINES` lines (500, since 1,000 was killed at the 10 GB cap) against the whole target, one large comparison at a time per process (a second waits and the page says "Waiting for another large comparison to finish"), and merges once. The page shows "Large comparison: running in N parts, part k". `Scorer.score_matches` and `run_channel` take an optional `freq_units` (the two whole texts) so a part is scored with the whole texts' frequencies; with it unset nothing changes. `in_parts=False` turns the split off. Whole Thebaid against whole Aeneid: peak 7.4 GB, 26 min 42 s (docs/DECISIONS.md). Before a search of that size is sent, the Phrase Search page asks `GET /api/fusion-estimate` (line counts only: pairs, whether it runs in parts, the number of parts, estimated seconds at `FUSION_SECONDS_PER_MILLION_PAIRS` = 17 with a 60-second floor) and shows a confirmation panel ("Run the full comparison" or "Choose books instead"); while it runs the progress line reads "Large comparison: part k of N, about R minutes left", from the measured time of the parts done. Tests in `tests/test_fusion_in_parts.py`, `tests/test_fusion_estimate.py` and `fusionParts.test.js`.
- Restricted texts: the Sahidica New Testament (Coptic Scriptorium's sahidica.nt, license "(c)2000-2006 by J Warren Wells, for academic use only") is entered in `data/restricted_texts.json`: 28 `texts/cop/sahidica.*` files (27 books and the whole-NT file) plus `sahidic.bible`, which holds the same text beside the Old Testament. The texts stay searchable and show the credit line, but the per-language Coptic download leaves them out, `.gitignore` names them, and the files leave the repository's tree (they stay on disk). The two live-registry tests now read the committed HEAD instead of origin/main so a pull request that adds an entry can pass before it merges. Plan in docs/DATA_OPERATIONS.md.
- Fusion channels named by their technical terms everywhere the front end names them (Lemma, Exact form, Sound (trigrams), Edit distance, Semantic (embeddings), Dictionary synonyms, Syntax, Syntax (structural), Rare word, Quotation), with a one-line description as the tooltip in the Advanced channels panel; result-card badges use the short forms (lemma + sound). Was Shared words, Spelling, Meaning, Synonyms, Verbatim run. The beta badge in the navigation no longer raises its tab's line box (the Read tab sat higher than its neighbors).
- Search One Text: the Scholarship box gains a part, "Articles that cite these passages", between the paragraph and the list found online. New route `POST /api/passages/ask-citing` (a work and at most 25 passage ranges) reads both citation indexes (journals of 1827 to 1922, and Project MUSE journals from 1996 on) for each range and returns the articles merged by article (DOI, else source and title), each with the passages it cites, newest first and then by the number of passages cited. Early-journal articles carry one sentence per cited passage in the response; Project MUSE articles never carry a sentence. Answers are cached for an hour per work and set of ranges. The page shows eight with a "Show all" toggle, each cited passage links to its card, and the Cite and export buttons include the articles.
- Ask a Work side panel: the summary box is headed "Summary of the passages found" (was "The work"), and the held notes and the list found online sit in one Scholarship box with a heading saying how each was found (was two boxes, one of them "Books and articles found online").
- Document pages: an image link is hidden while its host has failed its last two weekly checks, with a line naming the host ("Image at <name> unavailable (the host has not answered since <date>)"), and shown again when the host answers; nothing is deleted. `scripts/documents/check_image_hosts.py` probes up to six sample links per host and keeps twelve checks per host in `data/documents/image_host_status.json` (a host is ok when at least half the samples return 200). `GET /api/documents/<id>` gains `image_hosts_down` (`[{host, down_since}]`, only hosts in that document's own links; empty without the status file). The fixed `deadHosts` list is unchanged. Tests in `tests/test_image_host_status.py`, `tests/test_documents_stage3b3.py` and the `imageLinks` and `DocumentView` tests.
- Citation recognizer: the Verrines are recognized (`Verr.`, `Cic. Ver.`, `In Verr.`) under their current work id, `Cic. Div.` means De Divinatione only, Thucydides is keyed by its current id in the alias table, and the Divinatio in Caecilium gains its short forms (`Div. Caec.`, `Div. in Caec.`). The production abbreviation table was corrected by hand and the 1827 to 1922 index rebuilt (docs/DATA_OPERATIONS.md).
- Corpus rename tool: `scripts/corpus/rename_work_in_passage_index.py` also renames the work in `data/passage_index/works_by_language.json`, the sidecar the Theme Search author filter and Browse Corpus read instead of loading the index, and restamps its index_version. The Thucydides rename of 2026-10-15 left that file on the old name, so the filter offered the new name and found nothing (repaired by hand that night). Covered by `tests/test_rename_work.py`.
- Text credits: each of the 187 Coptic works now has its own source row in `backend/text_sources.json` (before, only the collection-level credit existed), read from Coptic Scriptorium's own metadata (TEI headers, `meta.json`). Each row names the Scriptorium corpus, the license as the metadata states it, the text preparer and translation, and the document URN (`urn:cts:copticLit:...`); 62 link to a data.copticscriptorium.org page that resolves, 125 to the corpus folder in the Scriptorium GitHub repository because the data site has no page for them, 49 name an edition. Twenty-seven rows (the Sahidic New Testament, from the Sahidica edition, and the whole-collection files that include it) carry the metadata's license text "for academic use only". Clone and counts in docs/DATA_OPERATIONS.md.
- Citation recognizer, round 2: short forms that meant another work most of the time need the author named in the sentence or the one before (`form.` for Eucherius, `Mem.`, `Hel.`, `Pol.`, `Merc.`, `Apr.`, `Phaed.`, `Astr.`, rules in `backend/citations/abbrev_context_rules.json`), with vetoes for `Xen. Mem.`, `Gorgias, Hel.`, `ad Pol.`, `Ath. Pol.`, `h. Merc.`, `adv. Ruf.` and commentary titles (`Damascius In Phaed.`, `Simplicius: On Aristotle On the Heavens`). `Ep. Hdt.` is Epicurus' letter, not Herodotus. A page with a letter a to e (`Men. 97d`) is Stephanus and goes to a Platonic work only. A single-level locus beyond the highest book of a work cited at two levels (`Aen. 1583`) is dropped (`work_max_book.json`, `scripts/citations/derive_work_max_book.py`). `citations.extract(text, context)` takes the previous sentence; the Scholarship tab passes it. On the 2,000-article sample: 2,369 citations before, 2,265 after, Eucherius 26 to 0, 13 added (Plato's Republic with a Stephanus letter below 327). One earlier test (`Aen. 1888` kept) now asserts the drop.
- Thucydides work id renamed from `thucydides.peleponnesian_war` to `thucydides.peloponnesian_war` (the whole file and its eight part files; content and line tags unchanged). The display override added for the title is removed, and the work id is updated in the citation tables, the work description, the History view's Greek default, the Ask a Work example, the tests and the speed-request list. Production stores change by the steps in docs/DATA_OPERATIONS.md ("Thucydides work id renamed (to run)").
- Scholarship tab (and Search One Text and Theme Search, which show it): a second citation index can be read beside the one from before 1923. The environment variable `TESSERAE_CITATIONS_EXTRA` names its database; absent, nothing changes and the answers are byte-identical, and a path that does not exist is logged once and ignored. Its rows carry `source: 'muse'`, show under the tag "journal article, Project MUSE" with the year, and link to `https://doi.org/<doi>`, with the one citing sentence and no full text. The first database, of 1,628 articles from two Project MUSE journals (11,181 citations after cleaning), is installed by the steps in docs/DATA_OPERATIONS.md. Help names Project MUSE in the Scholarship sources paragraph. Inscription and papyrus pages read their own citation database and are not changed.
- Citations: a book file whose part label is "Book N" and whose locus begins with N cites the whole work ("Thucydides, Peloponnesian War 2.57.1", not "Peloponnesian War, Book 2 2.57.1"). Named parts such as Genesis or books_21-30 keep their label.
- Text credits: the Hebrew Bible Samuel, Kings and Chronicles rows read 1 and 2, as the Reader and the files do, instead of I and II.
- Corpus browser era filter for Coptic: it already reads the Coptic table in `utils/eras.js` (the separate table that lacked the key was removed on 2026-09-21); a test now pins the table to the eras the live Coptic list sends.
- About this text: the 187 Coptic works and 39 Hebrew works now have descriptions in `data/text_descriptions.json` (new `cop` and `he` sections, 226 entries, where none existed before). Each is a paragraph of 60 to 120 words, and Bible books name the book and the version (Sahidic, Bohairic or Hebrew Masoretic text) in the first sentence, and books that survive only in part say so. `scripts/corpus/describe_works.py` takes `cop` and `he` and repeated `--lang` flags.
- Citation recognizer: Thucydides, Livy, Pliny the Elder, Apollonius Rhodius and Tibullus are now recognized in prose. The generated abbreviation table did not list "Thuc.", "Livy", "Plin. N. H."/"Plin. HN", "Ap. Rhod." or "Tibull.", and "Liv." and "Plin. Nat." tied across a work and its parts, so none resolved (`backend/citations/abbrev_aliases.json`, whole-and-parts tie in `resolver.py`). The same change drops author-year references ("Quint. 1989, 37"), stops a locus at a blank line (a footnote number), reads OCR "Ill" as 3, and refuses a bare author name followed by one ordinary word ("Livy did"). On 2,000 sampled early-journal articles the citations went from 2,082 to 2,369, 210 of them to the five authors.

## 2026-10-15
- Passage references: every Similar Passages, Theme Search, Search One Text and gutter result now carries `locus`, `locus_start`, `locus_end` and `citation` from the server (the short locus, "2.57.1" or "2.57.1–2.58.3", never the file's tag "thuc. pele. 2.57.1"), and the Theme Search cards, Search One Text cards, the Reader's English view and the Reader panel's full translation print it, with the file's tag as hover text. `ref_start` and `ref_end` are unchanged. A test (`noRawRefs.test.js`) fails if a page prints a raw tag again.
- Theme Search export: the order note reads "chronological: oldest first, undated last" (the test expected the word chronological and had been failing).
- Thucydides is titled Peloponnesian War (the file name's spelling, Peleponnesian, showed on the site).
- Search One Text: passage references on the cards and in the work summary show the locus alone (1.75.5) instead of the file's tag (thuc. pele. 1.75.5); the full tag is in the hover text.
- Phrase Search, "Across the corpus": the chart for a parallel is drawn for Greek, Persian, Urdu, Hebrew and Coptic shared words that are not surface forms (Iliad 1 against Argonautica 1, αγορευω θεοπροπια, showed no chart). Line Search takes an optional `lemmas` list (also on the Claude connector's line_search) that is searched as dictionary forms without lemmatizing a second time; the panel sends it, and says "No other line in the corpus has these words together." when nothing answers. Answers without `lemmas` are unchanged.
- Similarity Map: author labels no longer carry the language tag ("Milton (en)"); the tag appears only where two authors of different languages share a name. Century labels keep theirs.
- Help, How Fusion Works: the diagram shows all eleven channels (Quotation was missing) and notes the twelfth, poetic form, for Persian and Urdu; the Fusion setting's note said 9 channels and now says eleven.
- King James Bible: Revelation moves into the New Testament. The file `world_english_bible.revelation.tess` becomes the 27th part, `world_english_bible.new_testament.part.27.revelation.tess`, and the whole-work file `world_english_bible.new_testament.tess` gains Revelation's 404 lines after Jude (7,548 to 7,952 lines). The line tags stay `<WEB Revelation N.M>`. The description, translation-pair, citation-table and download-list entries follow the new id; the search index, caches and passage index change in a production run described in docs/DATA_OPERATIONS.md.
- Similarity Map: the map build now includes Italian, Old French and Middle High German (Dante, the Chanson de Roland, the Nibelungenlied), which were served but missing from the map; takes effect at the next cache rebuild.
- Search One Text and Theme Search: the online results box is named Books and articles found online, and each item is marked book or article, since Google Books results are books.
- Inscriptions and papyri: a Place filter beside Region, on this page and on the Lines page. Type two letters and the box suggests up to twelve findspots with their document counts (ancient name, commonest modern name in parentheses); the search then keeps the documents found there, by either name, so "Rusellae" gives the 155 documents found at Rusellae ("Rusellae, bei" and "Rusellae?" included) and not only the 7 that name the town, while "Cosa" does not match Torviscosa. New request parameter `doc_place` on `/api/line-search` (also the connector's `line_search`) and on `/api/documents/browse`, which narrows every count of the browse tree; new route `/api/documents/places` (about 9,500 places, `q`, `limit`, `language`). The Help page lists the filter.
- Search One Text: when none of the held notes or articles bears on the question, the "Articles found online" box comes first and the Scholarship note follows in small type, instead of an empty box above the articles.
- Articles found online: the excerpt under a Google Books result no longer shows only the tail of the fragment ("weaknesses of each."); the leading and trailing ellipses are trimmed before the sentence is chosen, and a match under 40 characters gives way to the whole fragment.
- Search One Text: switching between Literature and History while on the page now moves to that view's work (the Annals for History, the Aeneid for Literature) when no subject has been typed; before, the page kept the old view's work.
- Inscriptions and papyri: when a one-word dictionary-form search finds nothing and the page retries by letters, the literature side of a combined search is kept too (a search for Rusellae now shows Livy's and Pliny's mentions beside the inscriptions).
- Inscriptions and papyri: the two "Both" choices are named for what they cover. "Search in" offers "Inscriptions and papyri" or "Inscriptions, papyri and the literature" (on the Lines page: "Literature", "Inscriptions and papyri", "Literature, inscriptions and papyri"); "Kind" offers "Inscriptions and papyri" first, then "Inscriptions only" and "Papyri only".
- Reader Parallels tab: the first page is 50 matches (it was 25), and a "Show more matches" button asks for 50 more at a time, up to 200. The button shows when the search reports it reached its limit; choosing another selection starts again at 50. Line Search itself accepts any `max_results`, so 200 is the page's own limit.
- Reader Parallels tab: a switch "Hide Vergil's own works" (the selected work's author) above the list, off by default and remembered in the browser. Line Search (`/api/line-search`) takes a new `exclude_author` parameter (the first part of the text id, for example `vergil`), which removes every work of that author, whole files and book files, before the per-work counts and the result limit, so a full page of other authors comes back and `by_work_all` and `lines_all` describe the filtered set. The single-word document-frequency count (`count_only` with one word) is not filtered. The Claude connector's `line_search` tool accepts it too. Without the parameter every answer is unchanged.
- Reader, Reuse tab: when the inscriptions and papyri are switched off, a line says how many of them quote the selected line, with "Show them" to switch the collections on. Before, those hits were dropped without a word.
- Scholarship tab: names that arrive with accented letters as escape text ("Ar\ue9valo") read correctly ("Arévalo"); a record that names no author, such as an edited volume, starts with its title instead of "Unknown author"; Google Books titles carry their subtitle.
- The Reader and Theme Search no longer carry the Beta label (menu and page headers).
- Ennius, Annales: fragments of uncertain book and of uncertain work now read "481 (book uncertain)" and "uncertain work 37" instead of the file's labels "sedinc.481" and "opinc.37" (cards, Reader, citations). The numbers are Skutsch's.
- The Privacy page no longer says the site is hosted on Replit or that sign-in goes through Replit: accounts are the site's own (name, email, hashed password) on the University at Buffalo server.
- Rare Words (`/api/hapax-search`) no longer sends `all_corpus_locations`, the list of every place each word occurs in the corpus, unless the request carries `include_corpus_locations: true`. That list was 96 to 98 percent of every response (30.0 MB of 30.9 MB on the Aeneid with the Metamorphoses, 32.1 MB of 32.5 MB on Iliad 1 with Argonautica 1) and nothing on the site, in the Claude connector or in Tessa reads it. Every word is still returned. With the flag the response is byte-identical to before. The Rare Words page keeps Export CSV as it was and adds Download everything (CSV), which asks again with the flag and saves one row per corpus occurrence (word, lemma, work, citation, line text) with the source and target locations. Recorded golden requests to re-record after deploy: `rare_words`.
- Rare Words (`/api/hapax-search`) reads each work's text once per request (it read it again for every word) and does less repeated work on every line it checks. Every answer is unchanged byte for byte. On ten recorded pairs (Latin and Greek, parts and whole works) the median server time with warm caches went from 17.2 s to 1.5 s. The Aeneid with the Metamorphoses, as whole works, went from 55 s to 2.9 s, and Iliad 1 with Argonautica 1 from 21 s to 1.7 s.
- The request-timing log gives each visitor a daily code (a keyed hash of the day, address and browser name, no address stored) and marks the server's own checks as local, so speed reports can leave them out; the Privacy page says so.
- A translation credit that already names the translator in a short form ("H. A. Bellows") no longer repeats the name in full in front of it.
- The Reader's About this text panel uses the whole row on a wide screen: the description on the left, a box on the right with the date, period, form and length, the edition and translation, and the two links. A translation's credit now names its translator ("Theodore C. Williams (1910), via Perseus Digital Library, Tufts University"); for 101 Latin works it had named only the website. The Downloads page's recorded rendering is updated for the bundle section added on 2026-10-14.
- The passage index can be loaded at web-worker start (TESSERAE_WARM_PASSAGES=1), so the first Theme Search or Similar Passages request after a worker is replaced no longer waits about 23 seconds for it.

## 2026-10-14
- Line Search and Wildcard search are faster where they were slowest, and every answer is the same. In-process times, on a machine shared with other jobs: the 258 recorded Line Search requests have a median of 0.61 s (was 1.21 s), a 90th percentile of 3.5 s (was 7.1 s) and a slowest of 16.1 s (was 70.6 s). The 60 recorded wildcard queries have a median of 3.2 s (was 38 s), a 90th percentile of 11 s (was 108 s) and a slowest of 23 s (was 568 s). A Wildcard search folds each text once and tests only the lines that can match, where it used to fold and test every line and look up the title of every text whether or not it held a match. It scans the texts one after another, since the eight threads it used took turns on one interpreter lock, and builds the display text and highlighting only for the rows it returns. An exact-phrase Line Search folds the whole text and finds the candidate lines the same way. A lemma search on common words reads the stored positions only of lines that hold enough of the query's lemmas, reads them with the JSON scanner directly, and finds the closest pair of words in a line by merging the position lists. A text's title and kind, and the poetry or prose reading taken from its first lines, are remembered while the text file and the two metadata files are unchanged. A regular expression that does not compile no longer scans the corpus. Rows of a Wildcard search that share one sort key (the same reference under one author, as in a work held whole and in book files) used to come back in whichever order the eight threads finished. They now come back in the folder's order every time. `scripts/review/line_search_profile.py` records, checks and times both searches in process, and `scripts/review/wildcard_requests.json` is the 60-query wildcard set. Scoring, filtering, the order by era, year and author, the result caps and the corpus are untouched. Greek exact-phrase search (10 s) and regular-expression search (7 s) still read the whole language.
- Greek word comparison is faster, with every answer the same. The search for fuzzy (edit-distance) matches between two long Greek texts removed the accents from the same few thousand words about five million times; the two Greek normalizers in `backend/matcher.py` now remember their answers (bounded at 200,000 words each), so the Aeschylus and Sophocles pair takes 2.2 seconds in process instead of 4.1 and 6.8 instead of 13.5 through the search route, and the two Latin pairs measured take 0.6 instead of 1.0. The bigram table loader (`backend/bigram_frequency.py`) now reads a language's file once even when several requests arrive together, and a new opt-in setting, `TESSERAE_WARM_BIGRAMS` (for example `la,grc`), reads the named tables in a background thread when a web worker starts, so the first rare-pair or rare-word request no longer pays 6 seconds for Latin or 12 for Greek (1.1 and 0.5 seconds with the table already read). It is off by default because the two tables hold about 0.9 GB per worker. Checked with the recorded fusion searches (15 of 15), 258 Line Search requests, the 69-request API check, and the rare-word, rare-pair and search requests: all the same as before.
- The recorded API check compares Theme Search reader scores to five decimals: since the per-passage score cache and the length-sorted reader batches, the seventh decimal varies from run to run while the order of results does not.
- Search One Text says so plainly when no held note or article bears on the question. The scholarship model is now told to reply with the single token NONE in that case, and the route also recognizes a reply whose first sentence says the notes or articles do not address the question. Either way it returns `available: true`, an empty `summary` and `none_relevant: true`, and the page shows one fixed line saying that none of the commentary notes or journal articles held for the work discuss the question, with the holdings line, the Articles found online list and the link to every note and article as before. Before, the model wrote its own sentence saying the provided notes do not address the question. Checked on a preview with the live gateway: a Thucydides question on the strengths and weaknesses of democracy gave `none_relevant` in three of three runs, and a question on the plague at Athens still gave a normal paragraph. The 68-request golden check does not include this route.
- The inscriptions browser, Rare Words, Rare Word Pairs and cached fusion results are faster, and every answer is unchanged. On a preview, 144 recorded answers from main came back the same. The standard 68-request check differs from its recording only in the last digits of the Theme Search reader scores, as a preview of main does too. Rare Word Pairs went from a 5.7 s median to 0.2 s, because the search read and parsed the whole bigram table (hundreds of megabytes) on every request and built a citation for every occurrence of every pair in both texts, including every pair it never shows. Rare Words went from a 34.7 s 90th percentile to 5.8 s (an English list of the rarest words, from 115.7 s to 9.5 s), because it read the line text of every occurrence of every shared word through a file cache that holds twenty works. It now reads the lines of the words it shows, one pass per work, and keeps them between requests (up to 150,000 lines). Repeats in the inscriptions browser went from 0.24 s to 0.005 s, with the facet counts kept per filter set (the last 32) and the first line of each document kept (up to 4,096). Its first load after a restart went from 2.6 s to 1.9 s. A cached fusion result repeats in 0.007 s, down from 0.16 s,, with the parsed result and its formula counts kept in memory (up to 32 MB of result files per worker) while the file and the bigram and index tables it reads are unchanged. Search One Text (`/api/search` and `/api/search-stream`) uses the same kept results when a cached search is repeated. New: `scripts/review/route_speed_record.py` with `route_speed_requests.json` to record and compare these routes, and `tests/test_route_speed.py`. Left for its owner: Greek edit-distance matching (`matcher.normalize_greek`, 36 s on one 1,600-line pair).
- Theme Search repeats are answered about ten times faster, and a first search reads its passage texts faster. Measured in process on the 57 probe queries (all languages, same machine state): a repeated search or a second page takes 0.72 s instead of 7.4 s (median) because the re-ranking reader's scores are kept per query and window, the query vector per exact text and the word-index rows per match string, each for the life of a web worker. A first search is 7.4 s to 7.5 s either way: the reader's own computation is 6.2 s of it, and what is left (encoding 0.15 s, scoring 0.4 s, ranking 0.3 s) barely moves. The passage texts the reader reads (300 per search) are now read by eight threads: 1.0 s to 0.3 s on cold texts, same text. The whole-index sort is done once instead of three times (0.3 s to 0.24 s). The answers do not change: a check of 134 recorded responses (both language modes, second pages, restricted searches, with every field) and the 68-request golden check against the 12 October recording were identical. `services/reader_server.py` gains two settings, both off, that sort passages by length and set the batch size (6.2 s to 4.7 s measured, scores differ in the seventh decimal); nothing changes until they are set. New: `scripts/review/theme_search_profile.py` (time of each stage) and `scripts/review/theme_search_record.py` (record and check of whole responses).
- "Run your own Tesserae" is published: the core data bundle (3.3 GB, 14 October, code version a508a6db) with its checksum, manifest and license file under Downloads, and the recipe in docs/RUN_YOUR_OWN.md pointing at it. Offered for non-commercial use. The full bundle (passage windows and vectors) is described in the recipe but not yet published.
- The request-timings report no longer stops on a request path with a stray byte (a probe sent one on 2026-10-13); such a byte is shown as a replacement character.

## 2026-10-13
- Two duplicate texts retired: Ennodius's epigrams were held twice (the CSEL edition under Magnus Felix Ennodius is kept, the Latin Library copy goes) and an 18-line Aretaeus file was a fragment of the longer one. The rename tools handle a file already renamed by a pull and files whose line references are abbreviations, and the passage-index rename takes a single work id; a small set of descriptions can be encoded with the site's own encoder. The #904 production steps were run the same evening (record in docs/DATA_OPERATIONS.md): Libanius and the Verrines under their new names everywhere, Salutati's 1,349 paragraph windows described and indexed, fourteen whole works' duplicate windows dropped, the Roland window filled.
- The admin tabs and the assistant dock now send their requests through the shared helper in `client/src/utils/api.js`, the pass #898 left for later. The 56 `fetch` calls in `AdminPanel.jsx` and the admin tabs, and the status check in `AssistantDock.jsx`, became named functions (`fetchAdminUsers`, `updateAdminSource`, `clearAdminCache` and so on). Each sends the same URL, method, headers and body as before, and a test per function checks that. A server error page (from Apache or a proxy) now shows as a message such as "502 from /api/admin/settings: <html>...", where it used to read "Unexpected token '<'". The assistant's event stream and the world-map file loads in `GeographicMap.jsx` stay on `fetch`. The Analytics tab now says why when its first load fails. Before, an error as the first answer left it drawing an empty page and stopping.
- Tessa's round pill no longer sits over the last tab of the Reader's results sheet between 768 and 1023 pixels, where the sheet is fixed along the bottom edge with a tab strip 2.75 rem tall. There the pill rides 3.75 rem above the bottom edge (the strip plus its old 1 rem margin). At 1024 pixels and wider, where the sheet is a side column, and below 768, where Tessa is the side tab, nothing changes.
- On a Persian result card, "theme +0.02" dropped to a line of its own in 2 of the first 50 cards, because that card has one more badge in the row ("form in 3 poems") and a long channels badge left no room beside it. The theme badge now comes before the channels badge, so it fills the room the long badge cannot use (1 of 50 cards, with the whole row 2 lines shorter in total, measured in a browser on a preview).
- Commentary rows on the event page and in a document's Scholarship section now show the same Cite control as the Reader's commentary notes (copy, RIS, BibTeX) when the row carries the edition fields the server now sends (#905). A row without an edition shows no control.
- Eight small backend fixes. A Wildcard search with several operators now reads them in the ordinary order (NOT first, then ~, then AND, then OR), so "amor AND dolor OR x" means the pair, or x, and no longer looks for a line holding "dolor OR x" as text; queries with one operator are unchanged. A Wildcard search of a Coptic file now treats it as prose. A comparison of very few distinct words no longer stoplists every word. In a few MQDQ lines (205, patterned "not scanned") the scansion shown was a made-up pattern and is now the stored one. Diogenianus's proverb collection is typed as prose in the corpus list. A test now pins how a cached fusion comparison reports its size under and at the cap of 5,000. The inflected forms of iusiurandum and senatusconsultum in Line Search were already in place (#865), so nothing was added for them. The texts folder in `backend/blueprints/meta.py` is found from a module-level root and `line_search.py` imports `current_app` under its own name.
- The paragraph on Search One Text that summarizes commentary notes and articles no longer names a note or article that does not bear on the question, even to say it does not address it; the prompt now tells the model to leave such items out and name only those that answer. Tested by a string check on the prompt and by a live-model check with one relevant note and one unrelated article.
- Ask Tessa on a results page labels each pair's shared words common, uncommon or rare, and gives the number of works where the pairing recurs, whichever page sends the rows. The page sends rows and two display names but no language code, so the labels were left out; the server now takes the language from the request when given and otherwise from the index that holds the shared lemmas. The recorded `_prepare` check (211 questions, 422 runs) is identical.
- Commentary rows on an event page and in a document's scholarship now carry the fields the Cite control reads on commentary notes: commentator, work, the note's reference and the edition, taken from the held commentary the row names. A row whose commentary is not held carries the commentator and work only. The client does not yet show the Cite control on these two lists.
- Confucius Sinarum philosophus: 40 continuation lines of part 2 (and of the whole file) that carried no tag, so the parser dropped them, are joined onto the tagged heading or paragraph they belong to. No reference changes. `scripts/corpus/join_continuation_lines.py` does it for any file.
- Libanius: the three declamation parts and the three oration parts are renamed to `libanius.declamations.part.N` and `libanius.orations.part.N`, so the whole files and their parts share a base name and corpus-wide counts no longer treat them as two works. The keyed names in `data/text_descriptions.json` and `backend/citations/` follow.
- Salutati, De laboribus Herculis: the 97 chapter-sized units (median 1,233 words) are cut into 1,450 paragraph units of about 97 words, numbered `chapter.paragraph` on top of the old reference (1.1 becomes 1.1.1). De tyranno already has units of 111 words and is unchanged. `scripts/corpus/resegment_paragraphs.py`.
- Septuagint Lamentations: the sentence that introduces the book before 1.1 ("And it came to pass, after Israel was taken captive...") is added as reference `1.head`, the form Isaiah 32 uses for a heading line.
- `scripts/build_window_texts.py --work ID --db COPY` rebuilds one work's stored passage text and line rows in a copy of `window_texts.db` and touches no other row. A window whose own references are partly absent from the file now gets the lines that are present.
- `scripts/corpus/build_batch_windows.py --min-lines N` lowers the four-line floor for windows, so a one-to-three line poem can have a window of its own.
- Cicero's Verrines are renamed from `cicero.divinatio_in_c_verrem` to `cicero.in_verrem` (the whole file and six parts, which hold Actio prima and the five books of Actio secunda). The description now describes the Verrines, and the source rows and keyed names follow. The Divinatio in Caecilium was already in the corpus as `cicero.divinatio_in_q_caecilium`.
- `scripts/corpus/scan_opening_lines.py`: the read-only duplicate scan by opening words, kept as a script.
- Save Parallel works again for a row from an Intertextual Search: the dialog read the row's channels as one string, as a cross-language card sends them, while a search row sends a list of names, so every such save failed with ".split is not a function". The channel names are now saved as tags either way. Found by the render recording made for the front-end split.
- The Navigation view test expects the History menu order #881 set (Search One Text, then Read, then Events); it had failed on main since that change.

### App.jsx is split: the Save Parallel dialog, the routing, the Search Corpus panel, the admin-session check and the default texts are their own files
`client/src/App.jsx` (1,584 lines) is now 892. The Save Parallel dialog with its state and its request moved to `components/register/RegisterParallelModal.jsx`. The path-to-page maps, the choice of the opening page, the address sync, the tab title, the lock to the admin page, the back button and the move to a view's home page moved to `hooks/useRoute.js`. The Search Corpus side panel's state and handler moved to `hooks/useCorpusSearchPanel.js`, the admin-session check to `hooks/useAdminSession.js`, the clearing of texts and results on a tab or view change and the language's default pair to `hooks/useDefaultTexts.js`, and the starting search settings and the address helpers to `utils/searchDefaults.js` and `utils/searchUrl.js`. The code is moved, not rewritten; the only edits are the arguments the hooks take and a few added entries in dependency lists (setters that were stable state setters in App and are returned by hooks now). Nothing a visitor sees changes: the 94 recorded renderings made before the SearchResults split (the result list, the pages, the search, Search Corpus and Save Parallel flows) are identical, and the standard recording of 68 requests and the reference searches pass on a preview. `recharts` stays: the admin Analytics tab draws two area charts, a line chart and a pie chart, and its only test covers the visitors table.
- The corpus timeline's date axis and dots are back: #899 had redrawn it as a bar chart, which lost the time scale. The original drawing now lives in its own component (`ResultsTimeline.jsx`), unchanged, with the same authors, labels, colors and click. The cleaning rule is that nothing a visitor sees goes backwards.

### The result list is split into parts, one way to highlight matched words, and the corpus timeline is a bar chart
`client/src/components/search/SearchResults.jsx` (1,630 lines) is now 833. The three functions that marked matched words (in the CSV export, on the result card and in the corpus panel) are one module, `client/src/utils/highlight.js`, checked against 60 inputs recorded from the old functions. The CSV and PDF exports moved to `exportHandlers.js`, the corpus half of the chart sidebar (its state, its two requests and its markup) to `CorpusDistributionPanel.jsx`, and the streaming-search banner, the scansion line, the citation and the bars of the "In this comparison" chart to files of their own. The corpus timeline was redrawn as a Chart.js bar chart in this change and restored to its original D3 drawing the same evening (see the entry above). Three components nothing imported (`AiAnnouncement.jsx`, `pages/LoginPage.jsx`, `reader/SelectionPopup.jsx`) were deleted. Nothing else a visitor sees changes: 94 recorded renderings of the result list, the pages and the search flows, made before the split, are identical except the timeline's markup, the CSV from a real search is byte for byte the same, and the standard recording of 68 requests and the reference searches pass on a preview.

### Superseded scripts moved aside, one hash removed, two more scripts that overwrite data made safe
Three scripts that a newer script replaces (`build_hebrew_greek_dict.py`, `precompute_hebrew_embeddings.py`, `extract_bhsa_hebrew.py`) moved to `scripts/superseded/`, each with a header naming its replacement, so none can silently overwrite the dictionary, the Hebrew embeddings or the Hebrew tables the newer script builds. `scripts/corpus/add_texts_to_index.py` now finds a lemma cache entry through `backend.lemma_cache.get_cache_path` instead of its own copy of the hash, which missed the slash replacement and the surrogate-escape round trip (a test covers an ASCII, a Greek and a slashed filename). `latinlibrary_to_tess.py` and `repair_zosimus_procopius_text.py` now default to a dry run and, with `--apply`, back up the file and swap it in by rename; what they compute is unchanged.

### The assistant's request preparation is now a sequence of named steps, and every fact block is unchanged
`_prepare()` in `backend/assistant/agent.py`, which runs the searches and builds the fact block for the assistant, Tessa, was one body of 674 lines. It is now a short body that calls named steps in the order of the old early returns, beginning with the availability check, the one routing judgment, the guide short-circuit, the acceptance of a pending offer, the carried subject, the decision to seed holdings, the translations-of-one-work answer, the one-language holdings answer, the language listings, the two-languages-named hand-off, the Theme Comparison of two texts, the offered comparison, the text to open in the Reader, the theme search, the phrase search, the chooser, the two fallbacks and the reduction to computed facts. The state the steps share travels in one small record, `PrepState`. Every comment moved with the code it describes. Nothing a visitor sees changes. The proof ran 211 questions (those in the assistant tests and in the graded question set, plus 45 of our own covering each fast path, with a short conversation where the path needs one) with the model's answers and the site's search results held at what a real run gave, with model routing on and off (422 runs), and every returned fact block, list of searches run, progress message and ordered list of outside calls is identical on the branch and on main. The recorder is `scripts/review/assistant_prepare_record.py`.

### A bad number in a request gets the same clear answer everywhere, and the browser's shared helper reports a server error readably
A number that is not a number in a request (for example `limit=abc` on Rare Words, the rare-word cloud, rare pairs, the two shared-word searches and the admin dictionary review) now gets a 400 and a plain message such as `limit must be a whole number`, through one helper in `backend/request_params.py`. Before, those routes answered 500 and printed Python's own message. A valid request gives the answer it gave before (the standard recording of 68 requests is the same, and the reference searches pass). Routes that already answered 400 or already fell back to a default were left alone. In the browser, every function exported by `client/src/utils/api.js` now goes through one careful request helper that checks the status, reads the text first and, on an error, throws the server's own message (or the status and a short preview), so a server error page no longer shows as "Unexpected token '<'". Tests: `tests/test_request_params.py`, `client/src/utils/api.test.js` (the request each function sends and the readable error) and `client/src/utils/migratedCallSites.test.js`. Public pages that called `fetch` themselves (the language lists, the corpus and Browse Corpus loads, Line Search and the Inscriptions page, Theme Search, the Similarity Map, Search One Text, the Reader's descriptions, density and translation loads, the scholarship tab, the shared-word and corpus-chart calls in the search results, the sign-in and feedback forms, the Help, About and Requests pages) now use it, 69 call sites in all. The admin tabs, the assistant and calls that already check the status with their own message wait for a later pass.

### Daylight prototype: topics covered for one work and not for comparable works (nothing on the site)
Scripts `scripts/scholarship/daylight_*.py` label the 29,055 articles of the JSTOR Early Journal Content citation index (24 journals, 1827 to 1922) against a written vocabulary of 37 approaches and 109 themes, build topic coverage tables per cited work normalised by each work's article total, group comparable works by language, genre or era and metre and by profile correlation, and score each work's gaps against its neighbours. A gap is relative to those holdings only. The labels and tables are kept outside the repository; no article text is stored.

### Tools for fetching licensed journal text, dry-run only
`scripts/scholarship/licensed_lists.py` builds from Crossref's public metadata the article lists of the Project MUSE classics journals (American Journal of Philology, Transactions of the American Philological Association, The Classical Journal, Arethusa) and of De Gruyter Brill's Philologus and Mnemosyne, plus the classics book series Crossref records, and compares a list with the JSTOR list by DOI and by year, volume, page and author. `scripts/scholarship/licensed_fetch.py` retrieves the text one article a minute, only from the web server's address, stops on the first refusal or captcha page, resumes from its log, keeps files readable by the owner's account alone, and can delete the text at project end while keeping the metadata. It was exercised against a local stand-in server only. Nothing has been fetched from any publisher. Tests: `tests/test_licensed_fetch.py`. A draft entry for the first run is in docs/DATA_OPERATIONS.md.

### A lemma's document frequency no longer depends on the lookups made before it
In `backend/fusion.py` the corpus, meter and text-pair document-frequency lookups cached a value per lemma that depended on which lemmas had been asked for first. A Latin variant pair took whichever spelling came first in the list, and a lemma whose headword was itself looked up earlier read the headword's already-raised value. The same text pair could therefore score slightly differently after other searches in the same worker. Each lemma now has a raw value (the larger of the lemma and its i/j partner form, each form queried on its own so that u/v partners never share a call) and a final value (the larger of its raw value and its headword's raw value), both written once and never revised. On nine recorded fusion searches (5,123,959 candidate rows replayed) 10 rows changed, all one pair of lines (Aeneid 1.98 with Metamorphoses 1.552, in five early passes of two searches), by at most 0.167 in fused score. Two runs of all nine searches in one process without clearing the caches are identical. Test: `tests/test_doc_freq_order_independence.py`. The recorder `scripts/review/fusion_direct_record.py` gains `--no-clear` and `--again`.

### The two English cross-language pairs are held back until the English texts are re-embedded
Latin to English and Greek to English searches were failing: the English passage embeddings were built with a different model from the Latin and Greek ones (384 numbers per passage against 768), so the comparison stopped with a size error. The server now lists held pairs with a plain reason, the Cross-Language page shows that reason under the pair buttons instead of offering the pairs, and a direct request for a held pair gets the same sentence back instead of an error. The pairs return when the English texts have been re-embedded in the same space, which is the next job.

### Latin-English and Greek-English searches get their own English embeddings, and are tuned
The English texts now have two sets of line embeddings. The set that already served English-English search (MiniLM, 384 numbers per line) is untouched and keeps serving it, so nothing changes for English-English search. A second set (SPhilBERTa, 768 numbers per line, the same space as the Latin and Greek lines, 164 files built on the campus GPU) serves only the cross-language searches and lives in `backend/embeddings/en_cross/`. The two English pairs were held offline (#887) because the one English set could not be compared with Latin and Greek lines. The hold now lifts itself when `en_cross/` holds files. The admin routes that build embeddings take the model from `semantic_similarity.model_name_for` (MiniLM for English) or `cross_model_name_for` (SPhilBERTa), the functions the search uses, and a new `space` option builds `en_cross`. English pairs also read their own settings (`ENGLISH_CROSS_SETTINGS` in `backend/blueprints/search.py`), tuned on a new probe set of 24 borrowings of Paradise Lost from Vergil, Homer and Ovid (`evaluation/benchmarks/milton_classical_probe.json`): the two-lemma gate becomes a penalty (it threw out every pair without two dictionary hits, so only 1 of 16 Latin and 1 of 13 Greek items came back at all), early-modern spellings such as "chang'd" and "wolfe" are folded to dictionary headwords, and the cosine is corrected for hub lines (CSLS). The probe now returns 12 of 16 and 8 of 13 items, with 3 of each in the first hundred rows, against 1 and 1 before. Greek-Latin, Hebrew and Coptic searches are unchanged row for row. The pairs return on the live site once the staged files are copied in.

### Two merges of this morning restored
The merge of the Latin scanner change (#880) carried a stale copy of two files and so undid two earlier merges: the fusion scorer went back to its unsplit form and its recording script disappeared (#878), and the unused scoring module came back (#879). Nothing a visitor saw changed, since the split kept every score identical. Both are restored here exactly as merged, with their decision entries. The merge chain now refuses to merge when a pull request's file list has grown beyond the records files since it was opened.

### Streamed answers reach the browser again as they are produced
The request-timing record added this morning (#876) asked every answer for its size, and for a streamed answer (the Intertextual Search's progress events and batches, the downloads) Werkzeug supplies that by reading the whole stream first. From 06:04 to the fix, a fusion search showed "Searching for parallels" with no progress until the whole search was over. The record now takes the size only of an answer already held in memory and writes -1 for a stream, whose recorded time is the time to its first byte. A test sends a two-chunk stream through the hook and checks the second chunk is still unproduced when the request returns.

### An unused scoring module removed
`backend/composite_scorer.py` (821 lines, a four-signal "composite" scorer from the first months of V6) was imported by nothing in the application, the scripts or the evaluation code. It is removed from the repository; its last state is in the git history (commit ec21eb2f and earlier) and in the project's private archive. No visible change.
### The History view opens on Search One Text, with history examples
A visit in the History view used to open the Reader on the first book of Tacitus's Annals. It now opens Search One Text on the Annals, as the Literature view opens it on the Aeneid, with six example subjects of its own: Lucretia and Sextus Tarquinius in Livy, the Pannonian mutiny in the Annals, Solon and Croesus in Herodotus, Caesar's bridge over the Rhine, the plague at Athens in Thucydides and the murder of Caesar in Suetonius, each run on the live site and read before it was chosen. The History menu is led by Search One Text and Read. The Help page says so.
### The Latin scanner now knows vowel lengths, so lines like Aeneid 1.1 scan
For texts without a scansion in the MQDQ table the site scans Latin verse itself, and that scanner read syllable length from position and from macrons only. Without macrons "Arma virumque cano, Troiae qui primus ab oris" left two syllables unknown and two patterns possible, so the line was marked invalid and got no meter score. A table of 209,072 Latin word forms with their vowel lengths (`data/scansion/latin_macrons.json`, built by `scripts/corpus/build_latin_macrons.py` from the Classical Language Toolkit's Latin models, MIT) is now applied before scanning. Measured against the MQDQ scansions of 400 lines each of the Aeneid, the Metamorphoses and the Pharsalia: lines scanned correctly rose from 32 to 36 percent to 46 to 48, and lines scanned wrongly fell from 6.5 to 7.2 percent to 3.5 to 4.2. Scansions are kept in memory per process, so a line is scanned once. A fault in the copied scanner is fixed as well: with its optional transform on, every line that did not scan called itself until Python stopped it. The scoring and parsing tests record the new scansions (Aeneid 1.1 now DDSS as MQDQ has it; the base of Catullus 1.1 now spondaic).

### Tests now record what the scoring and parsing core does, module by module
Eight modules that carry search scoring and text parsing had few or no tests: the feature extractor, the distance filter, the syntax parser, the metrical scanner, the wildcard search, the database helpers, and parts of the matcher. Each now has a test file that feeds fixed inputs and checks the exact output the code gives today (268 tests, about nine seconds, no index, database or network needed). A later cleaning step that changes what any of these functions answers now fails a test instead of passing unnoticed. The three Latin spelling folds named `normalize_latin` are pinned side by side in one file. Line coverage of the eight modules, before and after: database helpers 36% to 98%, distance filter 96% to 100%, feature extractor 55% to 95%, matcher 71% to 79%, metrical scanner 22% to 82%, syntax parser 14% to 69%, wildcard search 62% to 96%, scorer 44% unchanged (its three public methods already had tests). No application file changed.
### The site can now record how long each API request takes
A new switch writes one line per API request to a daily file: the time, the method, the path without anything after a question mark, the status, the milliseconds the server took, the size of the answer and the worker process. It never records what a visitor searched for, because the words of a search travel in the query string or the request body and neither is read. The switch is off unless the setting `TESSERAE_TIMING_DIR` names an existing folder, so nothing changes for a visitor. It adds about 0.06 milliseconds to a request (measured over 2,000 requests of the languages list). `scripts/review/request_timings_report.py FILE...` turns the daily files into a table per route (count, median, 90th percentile, maximum, total seconds and share of all waiting), the twenty slowest requests, the error counts and the requests per hour. The hook is `backend/request_timing.py`, with tests in `tests/test_request_timing.py`. On the live site the application is mounted under `/api` by the web server, so the recorded path is the full path the visitor sent (the mount point plus the route), and the hook decides on that full path too (#877).

### The cross-language search is now a sequence of named steps, and its answers are unchanged
`_direct_crosslingual_core()` in `backend/blueprints/search.py`, the function that answers every Cross-Language search not answered by the Septuagint route, was one function of 571 lines. It is now 47 lines that call named steps. The steps read the settings and the language pair, run one channel each (meaning, dictionary, syntax, sound, and the Persian-Urdu refrain and rhyme), recover the dictionary-only pairs, count local word frequencies, merge the channels, fuse the pairs and cap the number of results. The fusion loop is one block, moved whole. Nothing a visitor sees changes. Ten recorded searches (Greek to Latin and back, Latin and Greek to English, Hebrew to Greek by the direct route, Coptic to Greek, Persian to Urdu, and Greek to Latin under each of the two other lemma-gate settings) give the same rows, field for field, before and after, and the standard recording of 68 requests is the same on a preview. A new script, `scripts/review/crosslingual_direct_record.py`, makes and checks that recording for the next change to this function.

### The generator behind every fusion search is now a sequence of named steps, and its events and rows are unchanged
`iter_fusion_search()` in `backend/fusion.py` prepared the channels and weights, ran the line-level channels, gated the structural pairs, ran the window-level channels and merged the two levels in one body of 308 lines. It is now a short body that calls named steps: the plan (channel list, enabled set, effective weights, the zero-weight skip), the line-level channels, the structural gate, the test for two prose texts, the window-level channels, the window fusion, the merge and the closing event. Each loop over channels is one block, moved whole, with no new call inside it. Nothing a visitor sees changes: eleven recorded searches (Latin, Greek, Coptic and Persian pairs, with the meter, without context confirmation, with three channels enabled and with custom weights) give the same rows in every fusion call and the same events in the same order on the branch as on main, and the recorder `scripts/review/fusion_direct_record.py` now stores the events as well as the rows.

### The streaming fusion search is now a sequence of named steps, and its events are unchanged
`search_fusion_stream()` in `backend/blueprints/fusion.py`, the route that answers the Intertextual Search page with a stream of progress, batch and result events, held its whole work in one nested function of 330 lines. That function is now short and calls named steps. They read the request into one record of settings, check the pair and find the files, build the cache key, answer from the cache, wait for a search slot, register the search for the inspector, load the two texts, relay the events of the search, and store, filter and announce the result. The loop that turns the search's events into stream events is one block, moved whole. Nothing a visitor sees changes. Fifteen recorded requests (Latin, Greek by line and by window, Coptic, Persian, with and without the cache, with the formula filter on both settings, with channels switched off, with custom weights, with the meter, paged, and the two error cases) give the same stream, event for event and score for score, before and after, and the standard recording of 68 requests is the same on a preview. A new script, `scripts/review/fusion_stream_record.py`, makes and checks that recording for the next change to this route.

### Line Search is now a sequence of named steps, and its answers are unchanged
`line_search()` in `backend/blueprints/line_search.py` was one function of 944 lines that read thirty request parameters, found the matching lines and built the answer in one pass. It is now 55 lines that call named steps (read the parameters, answer from the documents alone, build the stoplist, find the query's lemmas, the Hebrew unpointed fallbacks, drop stopwords, reduce a passage-sized query, the joined-or-apart Latin words, the one-word count, the index path, the corpus scan, sort, remove duplicates, rare focus, the answer's fields, add the documents). The code of each step is the code that was in the function, moved without change, with its comments. Reading the parameters lives in `backend/line_search_params.py`. Nothing a visitor sees changes. A recording of 258 Line Search requests (every search type and language, passage-sized queries, joined words, Hebrew without points, the Reader's path, one-word and pair counts, every document filter and sort, both collections, the error cases, GET as well as POST) gives the same answers from the new code, as does the standard recording of 68 requests. The 56 Line Search tests and the reference searches pass, and ten representative requests are no slower. The 258 requests are in `scripts/review/line_search_requests.json`.

## 2026-10-12

### Greek and Hebrew words in the written paragraphs keep their own letters
The Scholarship paragraph on Search One Text showed "*euzen*" where the note by How and Wells has the Greek words for the good life, because the model had transliterated the Greek and put asterisks round it. The model is now told to quote Greek, Latin and Hebrew words in their own letters, and its answer is checked: asterisks and any word that is the transliteration of a Greek or Hebrew word in the notes make the server ask once more, naming the fault, and the answer carries a `script_problems` list that is empty when clean. The page then shows each Greek or Hebrew word in its own letters followed by a transliteration in parentheses, made by a fixed table of letters in the code (`backend/transliterate.py` and `client/src/utils/transliterate.js`, tested against one shared list of 52 cases), never by the model. A link under the Scholarship box hides the transliterations or shows them again, and the choice is kept in the browser. Theme Search's Scholarship list shows its notes the same way. Beta code is available as a function for export controls and is not shown on any page.

### Cite links and exports on every piece of scholarship
The Reader's Scholarship tab, Theme Search's Scholarship list and Search One Text now give every note and article a Cite link. It opens a plain reference to copy, with buttons to copy it as RIS for Zotero and EndNote, save an RIS file, or save a BibTeX file. Journal articles, chapters, books, theses (a Durham e-Theses record is cited as a thesis) and commentary notes each get the matching record type. A commentary note cites the edition the text comes from (for Servius, Thilo and Hagen's Teubner edition) and the passage it comments on. Each list with two or more items has an Export citations link that saves all of them in one file, and the Scholarship paragraph in Search One Text exports the notes and articles its bracketed numbers cite; hovering a bracketed number shows its reference. The scholarship rows on an inscription or papyrus page that come from journals have Cite links too. The old "copy for Zotero" link on the Reader tab is replaced by Cite. The `ask-scholarship` answer's cites carry more fields (title, authors, year, journal, venue, doi, url, oa_url, commentator, work, ref_start, ref_end), and a document's scholarship rows carry their authors; nothing was removed.
### File operations no longer depend on the web server's locale
Apache starts the site with a plain-ASCII file-system setting, and 36 Greek texts have Greek letters in their file names. Code that read those files by name failed without saying so. The visible effect: seventeen Greek prose texts were listed as poetry in the Greek list (the program could not open their files to measure line length), and Line Search over them applied the poetry rules. They are now listed as prose. The same silent failure sat behind Greek works whose description facts, translation text, book lookup and stored semantic vectors were not found. All file calls on text, translation and embedding names now go through `backend/fspaths.py`, which hands the operating system bytes instead of text, so the answer is the same under any locale; the frequency-cache checksum of the Greek corpus is now the same under both locales and equals the one stored in the cache. `scripts/review/greek_names_requests.json` lists 438 requests that touch the 36 texts by name; the check compares a server started in the ASCII state with one in UTF-8. The Reader's connection-density cache named every Greek-named work's file by replacing each Greek letter with an underscore, so works that differ only in their Greek letters (the pseudolucian dialogues, for one) shared one file and showed the first one's density; the file name now carries a short hash of the real name, and ASCII names are unchanged. Two request lists were measured before and after. Line Search with an exact phrase restricted to one Greek-named text still needs two lines in `backend/app.py` (the file listing and the open call in the slow path), which another change is moving, so they are not edited here. No cache was rebuilt; the old shared density files are simply no longer read. The recorded API check's Greek texts list is re-recorded with this change, since the seventeen texts now answer as prose.

### Search One Text: the passages first, the written boxes beside them
The summary of the work, the Scholarship paragraph and the article list sat above the passages and pushed them down the page. The passages, their strip and the named-passage list now come first, and the three boxes stand in a column to their right on a wide screen, under them on a phone. The article list is called "Articles found online" rather than "Recent articles", since the services list work of any year (a 1955 article appeared under the old heading), and the line under the Scholarship paragraph says "articles online" rather than "recent articles". Theme Search's Scholarship list uses the same heading.

### The main Flask module is now an application factory and its routes live in blueprints
`backend/app.py` was 4,236 lines that built the application at import and also held twenty-seven routes of its own. It now holds the application-wide hooks, the error handler and the static pages, and a `create_app()` that builds the application, registers every blueprint and returns it; `from backend.app import app` still works for the `.wsgi`, the scripts and the tests. The shared objects (text processor, matcher, scorer, loggers, author dates, table set-up, cache start-up) moved to `backend/runtime.py`, and the routes moved, unchanged, to seven new blueprints: `auth`, `meta` (health, version, languages, stats, check-meter, author dates), `text`, `documents`, `line_search`, `feedback` and `features`, with the lemma helper they share in `backend/line_search_support.py`. Nothing it answers changed, as the recorded check shows: every request in the golden list gives the same answer, the URL map is identical in paths, methods and order, and every moved function has an identical body by syntax tree. The pull request carries the figures. New helpers: `scripts/review/url_map_dump.py` and `scripts/review/moved_functions_check.py`. Six tests now look up Line Search and documents helpers (and patch the frequency loader) in the modules where they live now, and `scripts/import_connections.py` imports `app` instead of calling `create_app()`.
### Three faults the new linters found, fixed
The header's Suggest a change button sends an event whose handler called a setter that no longer existed after the footer's removal earlier today, so the button did nothing from the early afternoon until this fix; the dialog now lives at the top of the app again. The navigation bar ran one of its hooks after an early return for the admin-only menu, against React's rule that hooks run in the same order every render; the early return moved below the hooks. The Reader's Scholarship tab lookup appended to a list that was never defined, which would have failed with an error whenever CORE ran without its key; the list is defined and returned. Each fault's entry is removed from the linters' baselines, and a test covers each.

### A recorded check that a change left the site's answers the same
`scripts/review/golden_api.py` sends about seventy requests (Line Search in three languages, fusion search, rare words and pairs, Theme Search, Similar Passages, the Reader, documents, coins, objects, events, the corpus lists) to a server and compares the answers with a recording made earlier. It runs against a preview of a branch before a merge and against the live site after a deploy. The steps are in `scripts/review/README_GOLDEN.md`. No site behaviour changes.
### Linters pinned to the code as it stands
Ruff (Python) and ESLint (the React code) now run in the pull-request checks. Both pass on today's code: every fault that exists today is recorded in `ruff.toml` and `eslint-suppressions.json`, so a check fails only on a new fault. Formatting is not enforced. Four comments that switched off a check that was not reporting anything were removed; no other line of the application changed.
### Line Search: the inflected forms of respublica, iusiurandum, paterfamilias and senatusconsultum
The four joined compounds that decline were found only in the forms the lemma table knew (rempublicam, reipublicae, patremfamilias). A search for "ius iurandum" missed a line printing iurisiurandi or iureiurando, "senatus consultum" missed senatusconsulto and senatusconsulti, and a search for the joined senatusconsulto found ten lines instead of the ones that print senatus consulto. Each of the four now carries its list of printed joined forms (respublica, reipublicae, rempublicam, republica, rerumpublicarum and others; iurisiurandi, iureiurando, iuraiuranda; patrisfamilias, patremfamilias, patrumfamilias, patribusfamilias and the spellings in -familiae; senatusconsulti, senatusconsulto, senatusconsulta, senatusconsultorum, senatusconsultis). A joined form in a line answers the parts a query types in any case, and a joined form in a query finds the parts side by side, in order, in any case. Nothing in the index, the lemma cache or the lemma table changed.
### Google Books: one retry after a temporary failure
Google Books answers some queries with a passing 503 ("service temporarily unavailable"). The Reader's book search and the recent-articles search now send the request once more after one second when the answer is a server error (5xx), and report the service as unavailable only if the second try fails too.
### Recent articles: a tighter rule for what is kept
An article, chapter or book is kept for a question about a work only when its title or abstract names the author or the work. Naming that happens only in a full text (CORE) or in a Google Books excerpt no longer passes, and neither does a question word found only after the first 1,500 characters of an abstract. Schoolbook and exam-board titles (A Level, GCSE, OCR, Component, Revision Guide, Student's Book, Workbook, Exam) are dropped. Items whose title names the work come first, then those matching more of the question's words, then the newest.
### Theme Search, Scholarship choice: recent articles from the live services
Under the commentary and journal list, Theme Search's Scholarship choice now has a Recent articles section built from OpenAlex, Crossref, CORE, Google Books and Semantic Scholar, each service's answer shown as it arrives. Without a work, an article is kept when its title or abstract holds at least two of the question's words (all of them for a short question) and the title holds at least one, and it also names an author of the corpus or carries a classics word (Latin, Greek, epic, a famous title such as the Odyssey), which keeps out an opera or a watermarking contest. The link "See every note and article for this question" in Search One Text carries the work, so the list then uses the work-aware rule. The route /api/passages/recent-scholarship takes the work as optional.
### Reader: a long parallel passage is cut around its matched words, found as whole words
In the Reader's Parallels tab a long prose hit is shortened to a window around the words that matched. The window was placed by a plain letter search, so for Tacitus, Annals 4.58 the word "Roma" was first found inside "Romanus" in the opening sentence, the card showed the opening, and nothing was highlighted because the real "Roma" and "reditus" were past the cut. The window is now placed on whole words, folding u and v as the highlighting does, and grows a little to keep a second matched word in view.
### About page: what Tesserae is now
The opening paragraph still described an intertext search tool and "a modern reimplementation of the V3 algorithm". It now describes the site as it is: the intertext search with its kinds of evidence, the Reader, Theme Search, Search One Text, and the inscriptions, papyri, coins, objects and events beside the literature, with the corpus's seven languages and its size. The six feature cards are rewritten to the same picture, and the technical list names the passage index and the taggers for Hebrew, Persian and Urdu.
### The More menu in the top bar opens where it can be seen
Clicking More did nothing visible. The menu did open, under the button, but the button sits in the row of tabs, which scrolls sideways on a narrow screen, and a scrolling box clips whatever hangs below it. The menu is now placed from the button's position on the screen itself, outside the row, and closes when the page scrolls or the window changes size.
### Line Search: Latin words printed joined or apart match both ways
A Latin Lemma search for the words of a phrase that one edition prints apart (quo usque) came back with a line from another work that prints them joined (quousque), but the joined word was not marked and the line was labelled as holding only two key words, because the lemma table gives the joined form its own dictionary form and the query's parts shared nothing with it. A fixed list of nineteen such words (quousque, quamdiu, quemadmodum, quapropter, quamobrem, quodsi, siquidem, etiamsi, nihilominus, quandoquidem, quominus, postquam, antequam, priusquam, uerumtamen, respublica, iusiurandum, paterfamilias, senatusconsultum) now works in both directions. A joined word in a line answers each part the query typed and is highlighted, and the closeness label counts it as the parts it stands for. A query that types the joined word also finds lines that print the parts, but only where the parts stand next to each other in order. The index lookup now lets one fallback reading count for several query words. Nothing in the index, the lemma cache or the lemma table changed, and the Inscriptions and Papyri collection does not take part yet.
### The last two calls to the local model go through the gateway client
Theme Search's expansion of a short query into sentence-shaped forms, and the Scholarship tab's translation of a commentary note, each posted to the local model server on this machine by themselves, while the assistant and every other model call already go through the configured client, which points at the campus gateway on the live site. Both now use that client. An environment setting can still name a bare endpoint for either. With nothing left depending on it, the local model server, which holds twenty gigabytes of memory, can be stopped during heavy work.

### Inscriptions & Papyri: a search that finds nothing says so, and a one-word dictionary-form search falls back to the letters
Searches for "rusellorum" and then "rusell" in Lemma mode found nothing, and the page showed nothing at all, so there was no way to tell whether the search had run. It now prints a line saying that no inscription or papyrus has the word as a dictionary form (or contains it, in Exact mode). When a one-word dictionary-form search finds nothing, the page runs the same search on the letters at once and, if documents come back, shows them under a note that says so. The Help page explains both.
### Search One Text: recent articles from the live services join the scholarship paragraph
The Scholarship paragraph read only the held commentaries and the pre-1923 journal articles. It now also asks OpenAlex, Crossref, CORE and Google Books (and Semantic Scholar where a key is set) for recent articles on the question, keeps those that name the author or the work and share a word with the question, and lets the paragraph cite up to four of them. They are known only from an abstract or a short open-access excerpt, and the paragraph says so when it cites one. Each service is asked in its own request, so a "Recent articles" list under the paragraph fills as each answers, with a link to a free copy where one exists, and a small line names the services still pending. The line under the paragraph now also says how many recent articles the live services listed, or that some did not answer. New route `GET /api/passages/recent-scholarship`.
### Theme Search: a tidier head of the page
The Beta mark sits beside the title instead of under it. The sentence "Describe what happens in a passage and this finds passages that match the description" is gone, since the "What this search does" line says the same, and the count of covered works with its link to the list has moved into that box, under Details, with the rest of what the search covers. The note "fewer languages show more of each" beside the language chips is gone.

### Theme Search and Search One Text show a spinner and a clock while they run
While a search ran, both pages showed one line of italic text and nothing else, so a reader could not tell whether anything was still happening. Both now show a spinner, the line, and a clock in whole seconds, the same indication the other searches give.

### The running clock on a search shows whole seconds
While a search runs, the clock under the spinner (Rare Words, Rare Pairs, the parallel search, the corpus search, Cross-Language) counted "21.0s", a decimal that never changed because the clock ticks once a second. It now reads "21s". The time shown when a search has finished keeps its decimal, since that one is measured.

### Inscriptions & Papyri: the whole-collection browser folds away once a search has answered
The browser of every inscription and papyrus by kind, region, findspot and century sat under each result list, and a reader who had just searched took it for more results. Once a search has answered, it folds behind one line with a button to open it.

### Search One Text: a link from the scholarship paragraph to every note and article for the question
The paragraph reads at most eight sources. A link under it opens Theme Search on the scholarship collection with the same question, where every matching note and article is listed. Theme Search now opens on that collection when the address says `in=scholarship`.

### Search One Text: journal articles hold a share of the scholarship paragraph
The paragraph's eight sources filled in the search's order, and a commentary note on the very lines outranks an article's passing mention every time, so the Aeneid paragraph drew on notes alone though articles mentioning Dido and Aeneas exist. Two of the eight are now reserved for articles when any qualify, the search looks a hundred deep, and an article qualifies when its title or snippet names the author, the work, or a capitalised name from the question.

### Search One Text: the Beta mark sits beside the title, and the strip's legend says what light red is
The mark no longer takes a line of its own. The legend reads, for example, "Dark red: a strong match, far above the work's typical score. Light red: the rest of the 25 passages closest to your question. Grey: passages that name Pannonia and Augustus, listed further down."
### Search One Text: the scholarship paragraph starts with what the notes say
It had opened with a clause about where its material came from ("The sources on hand say the notes address..."), which the line under it already states. The model is now told to start straight in, naming the commentator or article.

### Search One Text: the passages come first, in the order of the work on request, under a shorter banner
The list of passages now follows the strip directly, with "Passages that name" after it, and a switch above the list orders the passages by closeness to the question (the default) or in the order of the work. The sentence under the band is one line, and the sentence about how the band was fitted is left to Help and the scope box. The scholarship paragraph is told what kinds of source it has, so it no longer writes "the commentaries and articles" over commentary notes alone.

### The stray footer link is gone; the Search One Text strip explains its shades; the scholarship search names the author
A merge had left "Requests made so far" outside the footer at the foot of every page; it is removed, and the list is reached from inside the Suggest a change dialog. Under the strip on Search One Text a line now says what the shades mean (dark red a strong match, light red the other passages, grey the passages that name the person asked about, or darker for a closer match when nothing is strong), and each bar says on hover which passage it is. The scholarship search behind the second paragraph now carries the author's and the work's names in front of the question, keeps notes on other works that name the author, and its "no sources" sentences all say "for this question": "the plague at Athens" alone reached nothing naming Thucydides in the first thirty results, with his name in front it reaches twelve.

### Search One Text: the two paragraphs are headed "The work" and "Scholarship"
In place of "What the work says, from the passages below" and "What the secondary literature says" (the owner, 2026-10-12).

### Search One Text: the example chips say "in the Aeneid", not "on"
One word in the six example chips.
### Search One Text: a second paragraph on what the secondary literature says
The owner's instruction: "Maybe say in every case briefly the state of the secondary literature. So 'The secondary sources I have access to say' or something, if there is anything. If not, 'I don't have access to any matching secondary sources' or something similar. Probably better if it's not the same verbatim phrases every time." Under "What the work says", a second paragraph, "What the secondary literature says", is now written by the assistant from the commentary notes on the chosen work and from the pre-1923 journal articles that name its author or title, at most eight, each claim carrying a bracketed number that links to the note in the Reader or the article on JSTOR. A line in small grey type says what the collection holds for the work, in one of five phrasings picked from the question (the same question always gets the same line). Where the collection has nothing on the work, as for Sappho, only that line appears and the model is not called. New route `POST /api/passages/ask-scholarship`; the Help page and the scope box describe it.

### Search One Text: strip labels placed by position, and the unit named from the references
The row of numbers under "Where in the work" squeezed each label into its own column, so for a work of 137 fragments "16" showed as "1". About twelve labels (six on a phone) are now placed at their columns' centres, each as wide as its number. The summary line names the unit the references use: fragments for Sappho, poems for Catullus, letters for Pliny, books otherwise.

### Footer link removed; the list of requests is inside the Suggest a change dialog; Search One Text strip labels thin out
The footer's "Requests made so far" link is gone. The same link now sits inside the Suggest a change dialog, so one button reaches both the form and the list. On Search One Text, the strip of books under "Where in the work" labelled every unit, which for Sappho's 141 fragments ran the numbers together; it now labels about thirty on a wide screen and ten on a phone.
### Search One Text: the band inside one work refitted on eleven works, and its lowest level no longer claims absence
Three right answers had been labelled "a nearest neighbor, not a finding": Browning's sonnet 43 for the poet counting the ways she loves, Ferdowsi for Rostam and the White Div, and Annals 4.1 for the rise of Sejanus. The band read the spread of the work's scores, fitted on three works; re-measured on eleven works of very different lengths it was right 74 percent of the time and 42 percent on the Shahnameh. Nineteen measures were swept and none holds across works on its own. The band now reads the best passage's lift over the work's typical score together with the coherence of the top twenty (84 percent on the same set, 82 percent leaving each work out in turn), its lowest level is "Closest passages" with a caution about the order and no claim of absence, the list is shown under every level, and "strong" sits above every absent subject measured. Help, the scope box and tests updated; measurement in docs/DECISIONS.md.

### Search One Text: six example searches across six works, one of them Sappho
The example chips were four Aeneid searches plus two others. They are now one search each on Sappho (jealousy at the sight of the beloved with a man), the Aeneid (Dido falls in love with Aeneas), the Odyssey (Odysseus strings the bow), Thucydides (the plague at Athens), Herodotus (Solon tells Croesus no man is happy before death) and the Annals (the Pannonian legions mutiny). Each was run live and read before being chosen: the first five answers are about the subject in every case.

### Objects: the picture cache folder is created group-writable
When the server creates `data/objects/images/` on the first picture fetched, it now makes the folder writable by the shared group, so the warm-up script can add to it. Data operations: the warm-up run recorded (684 of 694 pictures cached).

### Objects: pictures served from our own server
An object's picture was loaded by the visitor's browser straight from the museum's image server, and in at least one browser the Art Institute of Chicago picture did not show. Our server now fetches each picture once, keeps it on disk and serves it from there (`/api/objects/image/<id>`), for the Cleveland and Chicago objects whose licence is open. If a picture cannot be had, the picture box is left out instead of showing a broken-image icon. The Object page link and credit line are unchanged. Production needs the one-off warm-up in docs/DATA_OPERATIONS.md.
### Two features renamed, and Search One Text comes first
"Ask a Work" is now "Search One Text", and the main page that compares two texts, with Line Search and Rare words, is now "Intertextual Search". The owner's reason: "intertext search should not be first anymore. Either search one text or maybe the reader should be first." In the Literature view Search One Text now leads the menu and the Start here list, and it is the page a plain visit opens on, with the Aeneid already chosen and three example subjects shown (Dido falls in love with Aeneas, the fall of Troy, a storm scatters the fleet). In the History view it sits second, after Read. The new names appear in the menu, page titles, the Start here panel, Tessa's answer to "where do I start", the Help page and the search scope table. Page addresses (`/ask-a-work` and `/`), page codes, API routes and connector tool names are unchanged.

### Footer: one link, to the requests made so far
The footer carried "Suggest a change" beside "Requests". The header already has the Suggest a change button, so the footer's copy is gone, and the remaining link is labelled "Requests made so far" to say what the page is: the public list of suggestions and corrections filed, not a second way to file one.
### Inscriptions: "Hr." written out as Henchir, and "unknown" chips left off
An inscription's findspot line carried the Heidelberg database's abbreviation as it stood ("Hr. Oumkif"); Hr. is Henchir, the North African word for a ruin site, and the card now writes it out (also Kh. for Khirbet). The three chips under the heading that each read "unknown" (text type, object, material) are left off when that is all they say. On the document page, the Reader's Documents tab and the Inscriptions & Papyri results.

### Theme Search scope box and Help carry the October refit
The "What this search does" box on Theme Search gave the confidence figures of the September fit (32 subjects, 88 to 91 percent) and listed Coptic, Hebrew and English as unmeasured. It now gives the 12 October refit (178 subjects in eight language settings, 86 percent overall, with the per-language figures), says the lowest band is "Closest passages", and states the index size at the release and now in one sentence instead of two. The Help paragraph on the band carries the same figures.
### Reader: only the selected sentences of a prose chapter are painted
When some sentences of a long prose unit are selected, the unit is no longer painted pink behind them. The lit sentences could not be told from the rest, so a sentence selection looked like a selection of the whole chapter. The unit keeps its red left bar, and a selection of every sentence paints the unit as before.

### Theme Search: the lowest confidence band is "Closest passages", and its thresholds are refitted to the enlarged index
The band that was labelled "Low confidence" is now labelled "Closest passages", with the sentence under it rewritten (no passage stands far above the rest of the corpus on this subject, so the order is less certain than usual). The owner read a good list under the old label and found it deflating, and the measurement of 2026-10-11 had already shown that lists under this band are as relevant as lists under the moderate band. The floor between the lowest band and the moderate band (`HEAD_WEAK`) moves from 0.0738 to 0.060, refitted against the index of 693,611 windows left by the prose-windows run: accuracy on the 178-query probe set rises from 74.7 to 86.0 percent, on the original 57-query set from 66.7 to 77.2 percent, and of sixty historical subjects whose lists a model had graded, two read lowest instead of eighteen. The moderate note no longer says the corpus holds the subject, because some absent subjects from the modern world now read moderate. The "provisional thresholds" paragraph, which had opened every result since the index grew past the fitted size, is no longer printed on the page: it travels as `confidence.calibration` in the answer for anyone checking the fit, and the fitted size is updated so it is empty today. Help text and tests updated. Measurements in docs/DECISIONS.md.

## 2026-10-11

### Records: the full prose-windows run and the description vocabulary installed
The data-operations entries are marked run with the figures: 153,404 windows described and encoded, the Thucydides re-cut swapped in, the passage index at 693,611 windows, the keyword, names and vocabulary indexes rebuilt, the checks passed.

### Theme Search: the low-band sentence no longer repeats its own label
The band label and the note both began with the words low confidence, so the banner read them twice. The note now starts with what the band means.
### Theme Search: a query of words no passage description contains is told so
The response's `confidence` carries `vocab_checked`, `unknown_words` and `no_known_words`, read from `desc_vocab.json` (the words found in at least two passage descriptions, built by `scripts/corpus/build_desc_vocab.py`; the check is off when the file is absent). A query none of whose content words appears is answered "Nothing to search for" with no list, since no confidence score separates nonsense from a thin subject; a query with some unknown words names them in the note. Ask a Work shows the same sentence. The check runs on the typed words, not the expanded query. Help says so.

### Theme Search: a low confidence band no longer hides the list
The passages are shown whatever the band says, under a one-line caution when the band is low. Only a search nothing in the corpus resembles (degenerate coherence, the band's weak match) is held behind a link, and only that case says the corpus lacks the subject. Measured on 60 historical subjects and the 15 Ask a Work pilot questions with a model grading the top ten: of 31 queries marked low, 27 had a relevant list. The response carries `confidence.degenerate`. The short-query hint is kept for the degenerate case. The weak-neighbor tag is left off rows under a low band, where every row would carry it. Help says so.

### Reader: select a sentence inside a prose chapter, and the scope toggle no longer clips
In a prose work a chapter or section longer than 400 characters is now drawn as its sentences (the text is unchanged). A click or tap selects one sentence, a drag selects the sentences it touches, and the toolbar offers Word, Sentence, Section and Passage. Similar Passages sends the sentence's character offsets and the server picks the prose window holding it (`window_for_passage` takes `char_start` and `char_end`), Parallels and Documents search the sentence's own words, and Reuse and Translation stay on the section. The scope buttons no longer cut off their labels on a narrow pane: they keep their width and the toolbar wraps.
### Inscriptions and papyri page: filters with real choices, a kind switch, sharper examples, quieter chips
Region, Text type, Material and Source on the Inscriptions & Papyri page (and the Documents option of Lines search) are drop-downs of the values the index holds, with counts, case variants merged and values under 20 documents left out. A new Kind control (Inscriptions, Papyri, Both) sends `kind` to `/api/line-search`, which keeps only that kind of document. The example searches are replaced with well-known, pungent texts (Latin and Greek), the example chips lose their amber fill, the page's duplicate "About this page" link is removed in favour of the scope box's Details, and Theme Search offers its own six examples in the History view.

### Records: the day's four decisions written out in plain language
`docs/DECISIONS.md` gains entries for the prose scale (the problem of chapter-sized windows, the audit, the paragraph-sized cut, the chapter windows kept for the Reader but withdrawn from rankings, the merging of short sections for the full run, and what remains open), the second judge of the Ask a Work pilot, the confidence band within one work and the kept reader re-rank. No code changes.

### Ask a Work: the measured row and Help now report two judges
A second judge, the university gateway's Qwen model, re-graded the pilot's 293 passages: agreement with the first judge on 69 percent of grades (kappa 0.71 with quadratic weights), the strong marks' precision 0.87 for passages at least touching the subject. The scope box and the Help section say so.
### Prose windows for every long-prose work: merged short units, Thucydides re-cut, the full run described in the background
The prose window cutter now joins consecutive short units of one part file into a window of about 1,200 characters (`--merge-units`, the default; a window carries the first and last unit's reference and a `units` count), which turns Thucydides' 3,577 one-section windows into 1,159, and cuts the other 991 long-prose works into 153,405 windows. `apply_passage_rows.py` gains `--mode remove`. The windows and their descriptions are staged and the description run is under way; the install is recorded as "to run" in docs/DATA_OPERATIONS.md.

### Inscriptions and papyri: a passage-sized query searches on its rarest words
The Reader's new Documents tab sends the whole selection to the documents search. A chapter of Tacitus (120 words) took over four minutes and a sentence eleven seconds, where the same search over literature answers in under a second because it caps a long query at its twelve rarest words. The documents search now applies the same cap, by document frequency in the documents index, and says so in the response as the literary search does.
### Inscriptions and papyri: mid-length queries answer in under a second
The documents search ran one index lookup per distinct set of matched words to fill in the in-N-documents count (225 lookups for one sentence), and asked for each file's distance limit once per hit. It now reads the count off the candidates its single lookup already returned and asks for the distance limit once per file. Same documents, same order, same counts. Measured on the production index (median of three, search only): the first sentence of Annals 1.1 3.75 s to 0.53 s, "tribunicia potestate imperator caesar augustus" 9.3 s to 0.85 s, "decreto decurionum locus datus" 2.2 s to 0.51 s, seven common Latin words 20.2 s to 0.67 s.
### Reader: the Documents tab names the words a long selection was matched on
When a passage-sized selection is searched over the inscriptions and papyri on its rarest words, the Documents tab now says which words, as the Parallels tab does.

### Reader in the History view: Similar first, a Documents tab for inscriptions and papyri, the tab strip within the panel
In the History view the Reader's tabs now run Similar, Documents, Coins, Scholarship, Reuse, Parallels, Translation, and Literature gains Documents after Parallels. The Documents tab sends the selected lines to Line Search over the inscriptions and papyri (`collection: 'documents'`) and lists the documents that share two or more words, with date, place, the shared words marked and a link to the document. It shows when Inscriptions or Papyri is on. From the `xl` breakpoint the panel is 32rem wide and the tab buttons are `px-2`, `text-[13px]`, which fits all seven History tabs (502 pixels measured at 1440 wide against a 511-pixel strip); below `xl` the strip scrolls and the chosen tab is kept in view.

### Ask a Work: the names list ranked by closeness to the question, and names found in the text when the descriptions anonymise
The list of passages that name a person is now ordered by how close each passage is to the question, with the number of mentions as a tie-breaker, and the route takes `q=`. A name the descriptions never mention (Pericles in Thucydides, whose descriptions say "an experienced king") is looked up in the text of the windows, in Latin and Greek, by word beginning. The route reports `ranked_by` and `source`, each hit reports `found_in`, and `source=text` forces the text search.

### Ask a Work: confidence within one work, measured, and shipped only where it holds
A Theme Search restricted to one work (or some of its books) now returns a provisional confidence band read from the spread of that work's own scores, and marks a passage strong when it stands three standard deviations above the work's median score and the search is not rated low. The corpus-wide bands could not be reused. On 45 queries over the Aeneid, Thucydides and the Annals (15 the works treat, 15 they do not, 15 nonsense), a one-threshold rule on the spread called 40 correctly (0.889, 0.867 leaving one work out), where head lift, top-hit lift and coherence reached 0.822 and fell to 0.62 to 0.76 leaving a work out. On the 293 judged passages the strong mark has precision 0.905 for grades 1 and 2 at recall 0.415 for grade 2, where the raw score reaches 0.80 at recall 0.09. Searches over several works or an author are still not rated. The page shows the Theme Search banners and the Help section and scope box state the outcome.

### Finer passage windows for long prose chapters
A new window scale, `prose`, cuts the long units of prose works (the Annals, where one fine window ran to 15,000 characters) into windows of about 1,200 characters made of whole sentences, each keeping its chapter reference and a `sub` number. A work that has them is ranked, covered and mapped at that scale and its fine windows are left out of Theme Search, so one chapter is not offered twice. The audit, the cutter, the describing script and the data are staged. The install is recorded as "to run" in docs/DATA_OPERATIONS.md.


### Ask a Work: one entry per passage in the names list, short citations written out in the summary
The list of passages that name a person showed a passage twice when the index holds it at two scales. The summary cited Tacitus and Thucydides by bare locus, (1.73), which the page could not link; the server now writes such citations out as the full reference and lists them.

### Ask a Work on the server: passages that name a person, books of a work, a summary of what the work says
Theme Search takes `books=1,2` or `books=1-6` with one work in `works=` and searches only those numbered books, and `works=` accepts part ids such as `tacitus.annales.part.2`. A new `GET /api/passages/mentions` lists the windows of a work whose description names a person, matched as whole words and ranked by names matched, mentions and position. A new `POST /api/passages/ask-summary` asks the assistant's model for a short answer drawn only from the gists the page sends, or answers that it is unavailable. Both routes are site-only in the connector manifest.
### Ask a Work on the page: books of a work, passages that name a person, what the work says

The page gains two menus to search a run of books, a list of passages whose description names a person in the question (grey marks on the strip), and a short summary written by Tessa from the best twelve passages, each reference linking to its card. Help and the scope box describe all three.

### Reader on a phone: the page no longer shifts sideways after a tap on a tile
After a tap on a reuse tile on an iPhone the whole page, menu included, came up shifted about a hundred pixels to the left. On a phone the document can no longer scroll sideways, and the Reader scrolls to a line vertically only, placing it in the part of the screen above the results sheet instead of under it.

### Tessa on a phone: the question box under the header, two example questions, the sheet clear of the browser toolbar
On a screen narrower than 768 pixels the question box and Ask button sit directly under the Tessa header, the box takes focus when the sheet opens so the keyboard comes up at once, and the introduction and examples scroll beneath it. The introduction is one sentence everywhere, the examples are cut to three (two on a phone), and the sheet is limited to 85 percent of the visible screen height with bottom padding for the phone's safe area so nothing sits under the browser toolbar. The desktop panel keeps the box at the bottom. This is a client change only, in `client/src/components/assistant/AssistantDock.jsx`.
### Similar Passages: an unloaded index is reported as unavailable and retried
The Reader's Similar tab said no indexed window covered Aeneid 1.20 to 22 ten minutes after a server reload. The index had not loaded on that worker, and a failed load was recorded as final for the life of the worker and reported with the wrong message. The server now tells the two cases apart, retries a failed load after a minute, and the Similar tab says the index is not available and asks again twice before giving up.

### Menu on a phone: one row, the view switch as a button with Collections inside it
Below 640 pixels the view switch and the Collections button become one button showing the current view, with Literature, History and Collections in its menu, so the page tabs share its row. The beta superscript is left off the tabs there. Wider screens are unchanged.
### Ask a Work: what one work says about a subject, Theme Search inside the work with a strip of where the passages fall
A new page at `/ask-a-work` (beta, after Theme Search in both views). Pick a language, author and work, type a subject in plain words, and the passages of that work about it are listed by score, fifty at a time, with a strip called Where in the work above them. The strip lays the work's books left to right at equal widths and puts one mark at each passage, taller and darker for a better match, and tapping a mark scrolls to its card. It calls the existing `GET /api/passages/theme-search` with `works=<work id>`, so there is no new route and the connector manifest is unchanged. The Reader's About panel links to the page, Start here and Tessa gain a seventh answer, and the scope box and Help gain an Ask a Work entry whose measured row says "Not measured yet".

### Reader on a phone: text and book choice behind the title line, legend behind Key, slimmer margin, Tessa off the tab bar
On a screen narrower than 768 pixels the Reader header is one line reading the position ("Vergil, Aeneid, Book 1") and the line count. Tapping it opens a bottom sheet with the Language, Author, Work and Book choices, Go to line, the previous and next book buttons and the About this text content. The sticky navigation strip is replaced by a round Back to top button that appears after scrolling, the legend row keeps only Key, Original and English with the swatch lines moved into the key, the margin gutter, line numbers and page padding are narrower, a wrapped line is indented under its first, and Tessa closes to the side tab so the results sheet's tabs are free. The tab strip shows a fade at the right edge when it scrolls. Nothing is removed and the desktop layout is unchanged. This is a client change only, with the phone test in `client/src/hooks/useIsPhone.js`.
### Translations: a script to strip the facing-page OCR noise from 25 Loeb-scan files
Twenty-five translation files aligned from Loeb scans carry the OCR of the facing Greek or Latin page in their English. `scripts/translations/strip_ocr_noise.py` removes runs of eight or more non-English tokens and the running headers, keeps every unit at its index, and refuses a file whose content words fall by more than 3 percent. Cleaned files are written to a review folder; installing them is under "to run" in docs/DATA_OPERATIONS.md.

### Phrase Search: the corpus chart counts the lines the list keeps
The "Across the corpus" chart beside a parallel counted every corpus line containing the shared words, while the list under it kept only lines that pass the closeness rule (at most three words between in prose, twenty in verse). So the chart could say "Tacitus (1)" and the list "Tacitus, 0 instances": the one hit was a whole prose chapter (Histories 3.55) with the words forty words apart. The count now applies the same rule from the index's word positions before counting, so the chart and the list agree. Two stale collections tests updated for Scholarship in the Literary profile.


## 2026-10-10

### Records: Diodorus books 11 to 17 and the scholarship theme index installed
The operations record marks the Diodorus import's production steps and the scholarship theme index install as run, with their counts and checks.

### Translations: HTML character entities decoded
Fourteen translation files transcribed from web pages carried entities such as "C&aelig;sar" into the Reader. The files were corrected on the server, and the loader now decodes any entity it meets.
### Theme Search over scholarship: a Scholarship choice ranked by meaning and keyword together
Theme Search gains a Scholarship choice beside Coins and Objects, shown when the Scholarship collection is on. It searches 82,814 windows of commentary notes and journal sentences and shows its own list, never mixed into the passage ranking. `GET /api/scholarship/theme?q=&k=` (`backend/scholarship_theme.py`) encodes the query through the encoder service, takes the 50 nearest windows by cosine and the 50 best FTS5 keyword matches, merges them by reciprocal rank fusion (k = 60) and returns the top `k` (10 by default, at most 30) with a snippet, the two source ranks and a Reader or JSTOR link; without the files it answers `available: false`. The packed files come from `scripts/scholarship/pack_scholarship_theme.py` and are read from `TESSERAE_SCHOLARSHIP_THEME_DIR` (default `data/scholarship_theme/`). A `scholarship_theme` entry joins the scope box and the Help table, `/api/scope` gains `scholarship_windows`, and the route is site-only in the connector manifest. The prototype's build and evaluation scripts (#738) come with it. Install steps are under "to run" in docs/DATA_OPERATIONS.md.

### Two views, Literature and History: the same resources, two orders and two sets of defaults
A switch at the left of the menu row chooses between a Literature view and a History view, and the Collections control becomes a smaller button beside it. Literature opens on the Search page. History turns every collection on, opens on the Reader at Tacitus, Annals 1, leads the menu with Read and Events, leads the Reader's side tabs with Reuse and Scholarship, opens the Phrase Search on Livy against Tacitus (Latin) and Herodotus against Thucydides (Greek), and puts the inscriptions, papyri, events and coins first in the Start here list. Nothing is withheld in either view. The choice is remembered, `?view=history` in a link sets it for a visit, and Help and Tessa describe it.
### Collections: Literature is shown as always on
The Literature box in the Collections control could be unticked but changed nothing, since the Search, Read, Theme Search and Browse pages never depended on it. It is now a fixed line marked "always on", and the control's sentence says the other switches add material to the literature.
### The main menu folds what does not fit into More
With every collection on, the last entries of the menu row faded off the right edge. The row now measures itself and moves the trailing entries into the More menu, at any width, so nothing is cut off; Repository and Downloads stay there always.
### Reader: each side-panel tab says what it does, with the same scope box as the search pages
With nothing selected, the side panel lists its tabs with one line each on what they do, and shows the "What this does" box for the current tab. With a selection, a small "What this does" link above each tab's results opens the same box. The entries (Similar, Reuse, Parallels, Scholarship, Translation, Coins) live in the scope data file beside the search pages' entries, and the Help table "How well does it work?" gains the Reuse and Scholarship rows.

### Inscriptions & Papyri examples lead with epigraphy; the Events box says where the events come from
The one-click examples on the Inscriptions & Papyri page now begin with the emperors' dating formula, a town council's decree and the freedmen's priesthood, with the literary quotations last, and the Greek tab gains the decree formulas. The Events scope box names Wikidata as the source of the events and says plainly how passages are gathered (by names and by theme, merged) and where that fails.
### The sources of the Coins and Objects collections move into the scope box
The Coins and Objects pages open with one short line, and the catalogues and museums, with their licences, are listed under Texts and collections in the What this search does box, after the live count.
### Reader: the Similar tab opens on Same kind of scene
The scene group stands first in the box at the top of the Similar tab and opens by default, with Same people and places a click away.

### Records: the event dossier install
The operations record marks the install of the dossier database with the Wikipedia summaries and passage-linked scholarship as run.

### Reader: tabs in the order Similar, Reuse, Parallels, Scholarship, Translation
The owner's order for the Reader's side tabs.
### Collections moves to the left of the menu row
The Collections control now stands first in the menu row, before Search, as the choice that decides which entries the row has.

### Events: document cards lead with the edition, and an article is listed once
A document card on an event page showed the internal identifier ("merged:282114", a stone both inscription databases record). It now leads with the edition reference ("CIL 09, 03200") or the document type, and names the databases that record it. The Scholarship tab listed an article once per passage it cites; it lists each article once.

### Events: a real map with coastlines
The Map tab of an event was a bare scatter of points on a white rectangle. It is now a Leaflet map (Leaflet 1.9.4, bundled from npm) on OpenStreetMap tiles with the attribution shown. The event is a red marker and each findspot of documents a grey one sized by the number of documents. Hovering names the place and clicking gives its coordinates and document count. The scroll wheel zooms only after the map is clicked. If the tiles cannot be loaded, the markers stay over a plain background with a note. The table of coordinates stays under the map, and the Privacy page lists OpenStreetMap among the third-party services.
### Scholarship on in the Literary profile; a More menu; the Collections control explains itself
The Literary profile now includes the Scholarship tab in the Reader, so a literary reader gets the commentaries and citing articles without changing profile. Repository and Downloads sit under a small More menu at the end of the main row, since with every collection on the row no longer fit and its last entries faded off the edge. The Collections control opens with a sentence on what the switches do.
### Reader: both kinds of similar passage named in a box at the top
The Similar tab opened on "Same people and places" with "Same kind of scene" folded below it, so the second choice was easy to miss. A two-button box at the top of the tab now names both with their counts and shows one at a time, the names group first, or the scene group when the passage has few distinctive names.

### The Reader's About this text panel and the coin page, in plain words
The About this text panel is one column: the work's name as a heading, one quiet line of date, era, kind and length (each with a plain tooltip), the description at reading width, and the sources as a small footnote ("Text from ... through Perseus. Translation by ...") ending in Full credits. The print edition is decoded for display, and 37 records in `backend/text_sources.json` that held `&amp;` now hold `&`. The coin type page opens with a plain description built from the fields ("Silver denarius of Augustus, minted at Rome, 27 to 25 BCE"), the catalogue's own name for the type under it, Front and Back columns each with Shows and Inscription, Issued by and Portrait in words, and one link, "See coin images at Corpus Nummorum", where there were two. The identifier box is gone and the id sits on the credit line. The list cards use the same headings and a short "See images" link. Help explains obverse, reverse and legend.
### Events: a Wikipedia description on each event page, and scholarship tied to its passage
The header card of an event now shows the opening paragraph of its English Wikipedia article (at most 600 characters, cut at a sentence end) with the credit "From Wikipedia, CC BY-SA 4.0" and a link to the article. An event without an article keeps its Wikidata description. In the Scholarship tab each article names the passage that brought it in ("on caes. bel. civ. 1.16.2-1.18.5"), a link that opens the Passages tab at that passage, and the tab lists only articles citing the event's leading passages (rank 10 or better, or judged to tell of the event). The API returns `summary`, `summary_source`, `summary_url` and `summary_licence` on the event and `passage_rank` and `passage_ref` on each scholarship row, one row per article. Two scripts rebuild the database file: `scripts/events/add_summaries.py` and `scripts/events/relink_scholarship.py`. Wikipedia has a record in the sources credits and a sentence in Help. The rebuilt file is installed by hand (see docs/DATA_OPERATIONS.md).
### A scope box on every search page
Each search page opens with one grey line, "What this search does", with a Details link. Opened, it gives the search's scope, the texts and collections it covers with live counts, its limits and its measured performance, and links to the search's Help section. It appears on the five Search modes (Phrases, Line, Strings, Rare Pairs, Rare Words), Cross-Language, Theme Search, Inscriptions & Papyri, Events, Coins and Objects, and remembers whether it was open. The facts live in `client/src/data/searchScope.js`, and the Help table "How well does it work?" now renders from the same data, so a figure is written once. A new route, `/api/scope` (site-only in the connector manifest), answers the counts: works per served language, documents, passage windows, events, coins and objects, cached for ten minutes.
### Start here: smaller, feature names first
The Start here panel took the top of the Search page with six boxes. It is now one short card with the feature's name and a half-line of what it does ("Line Search: every line in the corpus where a phrase or a pair of words occurs"), three to a row, with Skip beside the question. The Collections button in the menu bar is now shown to every visitor, so the inscriptions, papyri, events, coins and objects the panel names can be switched on from the top of the page; the default profile is still Literary.
### Research moves under About
The Research entry leaves the main menu (most visitors will not look at the project's studies regularly). The page stays at /research and is reached from a Research block on the About page, beside Text Credits.
### Coins: a Latin passage's related imagery comes from the Roman catalogues
With the seven Greek catalogues installed, the Reader's Coins tab ranked every description for every passage, and on the ten Latin test passages the Greek types took 27 of the 50 top-five places with about three real matches (Persian kings for Actium, Dionysus heads for the Ara Pacis), so the measured hit rate fell from 0.34 to about 0.26. A Latin passage now ranks the two Roman catalogues only, which restores the measured lists; a Greek passage searches all nine. The operations record marks the Greek coins and Objects installs as run and drops a duplicated entry left by a merge.

### Start here: the collections answer switches every collection on
The sixth answer on the Start here panel ("Search inscriptions, papyri, events and coins") opened the Historical profile, which has no coins or objects. It now opens the Everything profile, so every collection it names is on.

### Greek coin types in the Coins collection (in testing, off by default)
The Coins page now lists 106,176 Greek and Roman coin types. They are the 58,715 Roman types and 47,461 Greek types from seven catalogues published through nomisma.org (IRIS 13,399, Corpus Nummorum 11,913, Seleucid Coins Online 8,694, PELLA 7,228, Ptolemaic Coins Online 3,650, BIGR 2,107, Levantine Coinages Online 470), under the Open Database Licence except Corpus Nummorum (Creative Commons non-commercial, share-alike). The Source filter shows each under a short label and each card carries its own credit line. The converter takes any number of `--dataset CODE=PATH` arguments and a new `scripts/coins/fetch_nomisma.py` downloads a catalogue's type records. A Greek legend can be typed without accents or with either sigma, and Latin look-alike capitals inside Greek words (a Latin B and A in a Seleucid legend) are read as Greek. The Help section, the Coins page text, the collection blurb and Tessa's description of the site say "Greek and Roman". `embed_descriptions.py` gains `--rows-out`, which lists each distinct description with the types that carry it (46,244, of which 19,783 are new). Seven credits records were added. The data file is rebuilt and installed by the steps in docs/DATA_OPERATIONS.md.
### Tessa's holdings sentence is built per request, and the coins data is installed
Tessa named only Latin, Greek and English for most of the day. Her prompt module built the holdings sentence when it was imported, before the language plugins register, and the ten-minute cache kept that version because the web workers recycle before it expires. The sentence is now built when she answers and a version naming no optional language is never cached. The records of the coins installs (database and description vectors, both run) are updated.
### Objects: museum catalogue descriptions as a collection (in testing, off by default)
A new Objects collection holds 1,361 Greek, Roman and Etruscan objects with the museum's own catalogue description: 305 from the Cleveland Museum of Art (CC0), 395 from the Art Institute of Chicago (records CC0, descriptions CC BY 4.0) and 661 from the Smithsonian (CC0, the National Museum of Natural History's Greek vases and Roman lamps). An object is kept when its record has a description or note of at least 40 characters. Coins are left out, because they have their own collection. The Objects page (`/objects`, `/objects/<id>`) searches titles, descriptions, labels and inscriptions and filters by museum, object type, culture, material and date. Each card carries the credit line and licence and links to the museum's own record, and shows the museum's image only where it is free to reuse. Theme Search gets an Objects choice beside Coins, ranking the description vectors on their own, never mixed into the passage list. Objects is switched on by the Archaeological and Everything profiles. The data and vectors are built offline (`scripts/objects/`) and are not in git. Not installed on the live site until the steps in docs/DATA_OPERATIONS.md are run.

### Coins tab in the Reader and a Coins choice in Theme Search (in testing, off by default)
With the Coins collection on, the Reader gains a Coins tab. "Named on coins" lists people named on a coin type (as authority or obverse portrait) and in the selected Latin lines, labelled as a name link and not an echo, each linking to the coin list for that person. "Related imagery" lists the five coin descriptions nearest the gist of the covering passage window, found through the query encoder service with a cosine against 26,461 description vectors, each with a confidence level and the measured hit rate of about one in three (17 of 50 on ten test passages). Theme Search gains a Coins choice that searches the coin descriptions on their own and shows a separate list. New routes `/api/coins/for-passage` and `/api/coins/theme` and a `person` filter on `/api/coins` (all site-only in the connector manifest), `scripts/coins/pack_descriptions.py` and `scripts/coins/measure_for_passage.py`, and the hand-written Latin name table `backend/coins_authority_names.json`. The vectors are installed by the steps in docs/DATA_OPERATIONS.md.
### Line Search: "whole phrase" means the phrase as typed
The first form of the closeness tag counted only the query's content words, and the lemma search drops common words such as "sit" and "tibi", so for "sit tibi terra levis" it marked 23 of 36 lines as the whole phrase, Caesar's "levibus cratibus terraque" among them, and put Martial's "Sit tibi terra leuis" twelfth. A line is now a quotation only when it also carries the query's own words in surface form, common ones included, with at most one inflected or missing. The tags say "key words" when common words were dropped ("key words together", "key words apart", "1 of 2 key words"), and the Closest match order ranks by quotation, then by how many of the typed words a line carries, then by the width of the window holding them, then by date.
### Search: a work against itself shows where it repeats itself
Comparing a work with itself on the Search page returned every line paired with its own twin. When source and target are the same work in the same unit, a line is no longer paired with itself and each pair of lines appears once, the earlier line as the source, so the list shows the phrases the work repeats.

### Start here: a front door on the Search page
The Search page asks a first-time visitor what they are trying to do and opens the right search; a header link brings the question back; Tessa answers 'where do I start' with the same six choices.
### Events: the best-attested events first, empty ones hidden
The Events list opened on the earliest events in the database, several of them with no passage and no document attached. It now opens on the events with the most attached passages and nearby documents (an Order control offers the chronological order), leaves out the events with neither until a box is ticked, says how many it left out, and shows the count of each type in the Type menu. Four Wikidata items with no label beyond their identifier are no longer listed.
### Tessa describes what the server holds from its own state
Asked what the site holds, Tessa named five languages from a fixed sentence in her prompt, written before Persian, Urdu, the inscriptions and papyri, the scholarship and the events were added. The sentence is now built when she answers, from the same checks the site makes: the language flags and text folders behind the language tabs, the documents indexes, the scholarship data and the events database, with the coins collection named once its database exists. A test holds the helper to the languages route so the two cannot drift apart.
### Line Search: lines that quote the phrase come first
A search for several words ("sit tibi terra levis") listed its literary hits by era, so lines sharing one word of the phrase stood above lines quoting it. Each literary hit now carries how many of the query's content words it shares and whether it has them all within a short window (a near quotation). A query of two or more words opens on a "Closest match" order (quotations first, then lines sharing more words, then the older text) with a tag beside each line ("whole phrase", "3 of 4 words"); By Era and A-Z remain. On the Inscriptions & Papyri page the "Both" search now shows the documents first and the literary companions after them, ranked the same way and folded to five until opened.
### Coins collection with a Coins page and search (in testing, off by default)
A Coins page lists 58,715 Roman coin types (56,113 from OCRE, 2,602 from CRRO, nomisma.org, ODbL), searchable over legends and descriptions and filterable by authority, mint, denomination, material, source and date, with a detail view for each type and a link to the type's own page for specimens and photographs. The new `scripts/coins/build_coins_db.py` writes the SQLite file (FTS5 index) that the new `/api/coins`, `/api/coins/facets` and `/api/coins/<id>` routes read. The converter now also records each type's obverse portrait and region. Coins is a collection switch, on in the Archaeological and Everything profiles, and the menu entry and page follow it. Help gains "Coins (in testing)". Tests cover the loader and API on a 12-type fixture, the page, the menu gate and manifest parity. The data file is built and installed by the steps in docs/DATA_OPERATIONS.md.

### Usage summary: referrers from real browsers only, rotated logs read, one bot list
A referring site now counts only when the referred address also loaded the application that month, which removes forged referrers sent by scanners. The script reads rotated copies of the access log (plain or compressed) before the current file, and takes its bot list from the module the page-view route uses.

### Reader: the key folds away, and the inscriptions box opens the Reuse tab on the inscriptions
The key to the marks in the text (gutter colours and the quotation boxes) took three rows at the top of the Reader. It is now one slim row with the two colours and a Key button that opens the rest, remembered in the browser. Clicking the amber box on a line (quoted in that many inscriptions or papyri) opens the Reuse tab with the inscriptions and papyri first and the literary quotations below under their own heading, where before the literary quotations came first.

### Tessa leaves beta
The "beta" tag on the assistant's header is gone. A live check of twenty-one questions covering what the Help page promises (holdings by language and author, where a phrase occurs, comparisons within and across languages, how the site works, follow-up questions) was answered correctly throughout after the fixes of 10 October. The translations fact she reads now names the translation's language, so she no longer calls an English translation a Latin version.
### The site records each visit's pages in its own database, and the admin panel shows the paths

Each page a browser opens during a visit is now recorded in a new `page_views` table in the site's own database, with the visit's random token, the page, the language, the outside referrer host, and the city and country the address suggests. The city and country are looked up once per visit, in the same way the search log does it. The admin Analytics tab has a new section, "Paths through the site", and the About page now says what the site records.

### Tessa's collapsed button reads "Tessa"
The closed assistant was a red circle with a bare T at the bottom right of the page, which told a first-time visitor nothing. It is now a pill of the same height that reads "Tessa".
### Latin verse scansion on every server: the CLTK scanners carried in the backend
The hexameter, pentameter and hendecasyllable scanners from the Classical Language Toolkit (MIT licence, eleven pure-Python modules) now live in backend/prosody_lat and are used when the CLTK distribution itself is not installed. The production server had no CLTK (its dependencies run to several gigabytes), so every verse outside the precomputed MQDQ table went unscanned. Verified in the production environment: Catullus 1.1 scans as a valid hendecasyllable.
### Admin panel: visitors and feature use from the web server log
The Analytics tab now has a section headed "Visitors (from the web server log)" with the addresses that loaded the application each month, the addresses that made a request, request totals, feature use by month, and the main referring sites. The existing tab reads only the search log table, which misses everyone who browses without searching. A script, `scripts/usage/build_usage_stats.py`, reads the access log once and writes a small JSON summary that a new route, `GET /api/admin/usage`, serves to administrators. Robots and the server's own addresses are removed. The summary is built by hand until the nightly timer is installed.

### Metre scanner: a missing scanner is reported once, not once per verse
On the production server the optional CLTK prosody modules are not installed, so every verse offered to the hendecasyllable scanner raised an error that was written to the web server's error log, thousands of lines per search, 22 GB by October. The scanner now returns no scansion for a metre it cannot scan and writes one warning per process.
### Tessa: two-title comparisons, Greek-Latin pairs, the Scholarship tab, translations of a work, and a quieter number check

A question that names two titles, such as Thebaid 1 and Aeneid 1, now resolves to those two works instead of one author's Silvae. A Greek-Latin pair, or any pair the Cross-Language tab serves, now runs the cross-language comparison the way a same-language pair runs, and when it does not finish she names the pair and links the Cross-Language tab with both texts chosen. Her Help excerpt now carries the Scholarship tab, the Collections button, Inscriptions and Papyri, and Events, and a question about the translations of a named work is answered from the site's record of aligned translations. The number check reads 1,326 as one number and no longer flags number words that count a listing.

### Tessa lists a language's holdings when asked what the corpus holds in Persian, Urdu, Greek or Coptic

A question about Persian works made Tessa look "Persian" up as a work name and name a Greek play. A question about holdings in one language is now answered from that language's listing with the authors and titles, and Arabic is reported as not served.

### Site subtitle becomes "Literary and Historical Discovery"
The header line under the title, and the two citation forms on the About page, read "Literary and Historical Discovery" in place of "Intertextual and Literary Discovery", since the site now serves inscriptions, papyri and events beside the literary texts. Chosen by the project lead on 2026-10-10.

### Sources and credits: coverage of the journal index, Wikidata for the Events page, photographs as links
The record for JSTOR Early Journal Content now says what the offline index covers (24 journals, 1827 to 1922, 29,055 articles read, 5,193 citing 437 held works, plus 956 sentences citing 742 inscriptions and papyri) and no longer calls it a live service. New records: Wikidata (CC0) for the Events page, and the photographs of inscriptions and papyri, which are links to the holding institutions and never copied. The Help page's Scholarship, Events and Inscriptions sections carry the same facts, and a document's Scholarship section says where its sentences come from. The table of literary texts drops four stale "World English Bible" rows (the files hold the King James text) and gains the King James New Testament. Data operation: seven Studies in Philology articles re-dated from 1992 to 1922 in the citation index.

## 2026-10-09

### Roman coins prototype: converter for OCRE and CRRO type records (draft, nothing loaded into the site)
- `scripts/coins/convert_ocre.py` turns the 58,715 OCRE and CRRO coin types
  (nomisma.org export, ODbL) into the documents collection's intermediate
  JSONL, one document per type, with kind `coin`, legends as the indexed
  text, the obverse and reverse descriptions kept separate, mint with a
  Pleiades id, dates, authority, denomination and material. Two further
  scripts embed the descriptions and query them with literary passages.
  `data/sources_credits.json` gains records for OCRE and CRRO.

### Inscription and papyrus pages gain a Scholarship section of journal sentences that cite the document
- `scripts/documents/build_document_citation_index.py` runs the document-citation recogniser over the Early Journal Content full text and the commentary notes, links each reference to documents through their stored edition references, and writes `data/citation_index/document_citations.db` (one row per citing sentence and document). `GET /api/documents/<id>/scholarship` returns citation, one excerpt and a link (JSTOR stable address, or the commentary file), newest first, with a count. `/document` shows a Scholarship section under the text when there is at least one hit. The route is site-only (not a connector tool). Without the index file the section does not appear.
### Theme Search: optional "in this author or work" restriction
- `/api/passages/theme-search` takes `author=` (one author id, all that author's works with passage windows in the chosen languages) and `works=` (comma-separated work ids). An unknown author or work answers 200 with an empty result and a `note`. A restricted search returns a flat list of passages, up to 10 per work when several works are involved and no cap for a single work, and states that confidence is not rated, because the confidence figures were fitted to corpus-wide queries. The Theme Search page has a "Search within" picker (Author, then Work) that is closed by default, shows the restriction in the results header, and carries it in the address. The `theme_search` connector tool accepts the same two parameters. Measurement and cap choice are in docs/DECISIONS.md.
### Tessa: the cross-language pair list matches the search again
- The search has offered Persian with Urdu, Arabic with Persian and Arabic with Urdu since 5 September, and the assistant's own list of pairs had not been told, so its test against the search's list failed. The three pairs are added; Persian with Urdu is marked as reachable from the Cross-Language tab, the two Arabic pairs as supported while the Arabic texts are held back.
### Reader: the selection popup sits under the selected line on every path; legend names the inscriptions marks
- The popup used to sit at the top of the pane, over the opening lines, when the selection came from a click on a quotation mark or from a URL, because those paths set no anchor; the line is now measured from the page. With the documents trial on, the legend gains the two amber inscriptions marks (quoted in that many inscriptions or papyri; possible echo), which had no entry and could be read as the grey "possible echo" mark.
### Inscription and papyrus pages: image links named by institution, dead hosts hidden, moved addresses rewritten
- The Images list on `/document` shows "Photo F034014 at Epigraphic Database Heidelberg" style labels (address in the href and title) and omits links to hosts that no longer serve them, with a note giving the count. Labels and the dead-host list are in `client/src/components/documents/imageHosts.json`. `scripts/documents/image_url_rules.py` holds the rewrite rules (old Heidelberg photo host, old CIL photo files) and the extractor applies them; `scripts/documents/fix_image_urls.py --dry-run|--apply --db PATH` fixes an existing metadata.db (backup first).
### Reader: the inscriptions mark no longer overlaps the line
- With the documents trial on, a line can carry both the "quoted in N works" mark and the amber inscriptions mark, and the mark column fitted one: the second sat over the text (Aeneid 1.1). The column is wider whenever the trial is on, so every line keeps the same left edge. The mark's tooltip says "papyri", not "papyruses".
### Documentary reuse: phrases common across the literature discounted, word order no longer required
- `scripts/reuse/build_documents_reuse_table.py` gains `--max-literary-works N` (a single-phrase pair is dropped when its phrase occurs in more than N distinct literary works; pairs sharing two or more phrases are kept whatever the phrase's currency), an order-free rule (three content lemmas within six tokens in any order, so the Pompeian fullers' parody of Aeneid 1.1 is found), a candidates cache for threshold sweeps in seconds, and per-work pairs per thousand lines in the stats file. Installed at N=10 (see DATA_OPERATIONS). `backend/reuse_documents.py` admits order-free pairs (their jaccard is 0 by construction) when the table carries a `rule` column, so the Reuse tab shows them as "possible".
### Events page (in testing): a focus view for a battle, siege or treaty
- New `/events` list and `/events/<id>` focus view with Passages, Inscriptions & Papyri, Scholarship and Map tabs, read-only `GET /api/events` and `/api/events/<id>` over an offline dossier SQLite (`TESSERAE_EVENTS_DB`, default `data/events/event_dossiers.sqlite`, built by `scripts/events/load_dossiers_sqlite.py`). Shown when Collections has Inscriptions, Papyri or Scholarship on (`PAGE_NEEDS.events`). The Reader shows a link back to the event when opened from it. Help gains a paragraph.
### Run your own Tesserae: a public data bundle builder and install recipe (draft)
- `scripts/ops/build_public_bundle.sh --core` and `--full` build a redistributable data bundle (tar.zst, MANIFEST.tsv with a hash and licence source for every file, LICENSES.md) from the production data. What it leaves out is in `scripts/ops/public_bundle_exclusions.json`, read by both the script and `tests/test_public_bundle.py`: Persian, Urdu and Arabic, restricted texts, translations whose licence is not public domain or open, commentary files whose own licence line is missing, unknown or forbids republication, scholarship caches, the citation index, keys, the database dump and the trained reader. The owner's four decisions of 2026-10-11 are applied: the bundle is offered for non-commercial use as a whole (the Koine Greek and Hebrew lemma tables stay in); Latin Library and Forum Romanum texts stay in; commentaries travel when their own header states public domain or Creative Commons (326 of 392 files, 66 left out for a missing or unknown licence); and Dante's Commedia, the Chanson de Roland and the Nibelungenlied go in as theme-tier languages (texts and passage windows, no lemma caches or word indexes). The full bundle filters the passage index, names index and connections map to the eight bundled languages with `scripts/ops/filter_passage_index.py`. Built 2026-10-11: core bundle 3.3 GB archived, 18.6 GB unpacked; full bundle 8.6 GB archived, 29.2 GB unpacked; every manifest hash verified after unpacking. `docs/RUN_YOUR_OWN.md` is the install recipe. Nothing is published yet.
### Scholarship tab: an expired CORE key no longer switches CORE off
- On a 401 or 403 the full-text search retries CORE once without the key, paced to CORE's keyless limit across workers, and says the key needs renewing while results keep coming. A 429 waits and retries once. `scripts/ops/check_scholarship_keys.py` and timer templates in `scripts/ops/systemd/` check both keys weekly.
### Xenophon, Hellenica and Cassius Dio, Roman History 36 to 55, added with English translations
- `xenophon.hellenica` (1,146 lines, seven books) and `cassius_dio.roman_history`
  (4,403 lines, books 36 to 55), each as a whole-work file plus one file per
  book (29 `.tess` files), from the Perseus canonical-greekLit TEI
  (tlg0032.tlg001 and tlg0385.tlg001, CC BY-SA 4.0), converted by the new
  `scripts/corpus/perseus_greek_history_to_tess.py`. Dio's tables of contents
  at the head of books 37 to 55 are chapter 0, and eleven words broken across
  a printed page are rejoined. Perseus's Greek for Dio begins at 36.18 and
  stops at 55.9.4.
- Translations: Brownson's Loeb (1918 to 1921) for the Hellenica, from the
  Perseus TEI, exact by book.chapter.section, 1,146 of 1,146 lines
  (`scripts/translations/align_hellenica.py`), and Cary's Loeb (1914 to 1927)
  for Dio from LacusCurtius, exact by chapter and section, 4,384 of 4,403
  lines, the other 19 being the tables of contents
  (`scripts/translations/align_dio.py`).
- Descriptions, provenance rows and a Dio date entry added. Production
  steps are in docs/DATA_OPERATIONS.md under the 2026-10-09 entry for these
  two works. Nothing has been run on production.
### Collections control replaces the trial switches
- A "Collections" button in the main menu turns literature, inscriptions,
  papyri, scholarship (and later coins and objects) on and off and sets four
  profiles (Literary, Historical, Archaeological, Everything). The choice is
  saved in the browser; Literary is the default and matches the site as it
  was. The Reader's Scholarship tab, the Reuse tab's inscriptions and
  papyri group, the Inscriptions & Papyri page and menu entry, and the
  Browse Corpus documents view follow it. `?documents=1` and
  `?scholarship=1` still work. See docs/COLLECTIONS.md.

### Scholarship tab: Semantic Scholar snippets read in their real shape, one source's failure no longer takes the tab down
- The snippet endpoint returns authors as name strings and carries no
  year, venue or identifiers, with the DOI only inside the open-access
  disclaimer. The reader expected dicts and raised, and the whole
  `/api/scholarship` route answered 500 while a key was set. It now accepts
  both shapes, reads the DOI from the disclaimer, spaces requests at one a
  second with one retry after a 429, and any unexpected answer from one
  full-text source is logged and skipped with a warning in the response.
### Documentary reuse build reads one literary cache at a time
- `scripts/reuse/build_documents_reuse_table.py` loaded every literary lemma
  cache at once, and the Greek build stalled at its 12 GB memory cap. It now
  lists the corpus files first and loads one cache at a time. The Latin
  table it builds is identical to the live one (6,769 pairs), with peak
  memory 1.9 GB.
- The build now also drops pairs that share fewer than two distinct content
  lemmas (lemmas not on the new `data/documents/function_words_la.txt` and
  `function_words_grc.txt`, taken from CLTK's stopword lists) or whose longest
  contiguous run of shared lemmas is shorter than two. A hand check had found
  87% of Greek and 70% of Latin pairs were coincidences sharing only function
  words. Numerals count as non-content (Latin and Greek cardinals, ordinals and
  distributives on the lists, Roman numerals and Greek alphabetic numerals
  recognised in code). Pair counts: Greek 11,124 to 1,509, Latin 6,769 to
  3,412. Options
  `--min-content-lemmas`, `--min-run` and `--no-quality-filter`. The pairs
  table gains a `content_shared` column, which the Reader route ignores
  because it selects columns by name.
### Sources and credits for every collection
- New "Sources and credits" section at the top of the Text Credits page, grouped by collection (literary texts, translations, inscriptions and papyri, scholarship, places and identifiers), built from `data/sources_credits.json` through `/api/sources-credits`. It names each source with its licence, version and retrieval date, including the four document sources (EDH, papyri.info, I.Sicily, EDR), the commentary collections, the scholarship search services, Pleiades and Trismegistos. The Help paragraph on inscriptions and papyri now names the licences. Every future import adds one record to the file (rule in docs/DATA_OPERATIONS.md).

### Scholarship tab: offered by the language of the work, not of the commentary
- `/api/scholarship/sources` listed the languages commentaries are written
  in (mostly English), so the Reader hid the tab on Greek works annotated in
  English. It now lists the languages of the works commented on, with
  scripture commentaries counting for every language that holds a Bible
  version. On current data: Latin, Greek, Hebrew, English and Coptic.

### Inscriptions & Papyri: a page of its own, papyri grouped by nome, impossible dates excluded from the century facet (#724)
- New route `/inscriptions-papyri`, shown in the main navigation beside
  Theme Search only when the documents trial is active (server
  `TESSERAE_DOCUMENTS=1` and the client's `documents_trial` session flag,
  set by `?documents=1`). The page redirects to the main search when the
  flag is not set. It combines the documents-collection search (filters,
  restoration/formula options, ranking, totals, paging, the century/region
  chart) with the browse-by-facet view on one page. The search logic moved
  out of `LineSearch.jsx` into shared code under
  `client/src/components/documents/` so Lines search's own "Documents"/
  "Both" option (kept as a secondary route) and the new page share one
  implementation. Help & Support gained a short section on the page and
  its sources.
- Browse Corpus's Documents section now groups papyri by nome (the
  Egyptian administrative district, e.g. "Arsinoites"), with the town or
  village a document names (the findspot, e.g. "Karanis") nested under it.
  The old flat region level put a document naming only a town and one
  naming only its nome in two unrelated top-level buckets (checked
  2026-10-09: Oxyrhynchos the town and Oxyrhynchites the nome, 4,440 and
  1,637 documents, now one "Oxyrhynchites" group of 6,081). The nome comes
  from HGV's own structured field where the raw papyri.info corpus records
  it (`data/documents/papyri_nome_map.json`), with a fallback to the
  document's own text when that names the nome directly. See
  `docs/DECISIONS.md` for the full before/after top-20 counts.
- The century facet's earliest buckets ("31st century BC", "16th century
  BC", "13th century BC") are gone. All 8 documents behind them were
  source-data errors, not genuine early material: one EDR epitaph and 7
  `O.Trim.` ostraca from an otherwise correctly Roman/Late-Antique-dated
  series. A `date_not_before` earlier than 1000 BC now files under a new
  "Date uncertain" bucket. Genuinely early 7th/8th-century-BC inscriptions
  keep their own bucket. See
  `docs/DECISIONS.md`.

### Diodorus Siculus books 11 to 17 from the Loeb Greek (draft, decision pending)
- Seven new part files `diodorus_siculus.bibliotheca_historica.part.11` to
  `.part.17` (3,957 lines: 491, 401, 691, 694, 448, 513 and 719) and the
  whole-work file extended from 4,166 to 8,123 lines, with the new books
  between 5 and 18. The Greek is Perseus canonical-greekLit
  `tlg0060.tlg001.perseus-grc4`, the Loeb Greek of Oldfather, Sherman and
  Welles (CC BY-SA 4.0 on the Perseus encoding). Existing part files are
  unchanged. The converter was used as it stands. The English is the Loeb
  translation from LacusCurtius, exact by book.chapter.section, 3,950 of
  3,957 new lines. `scripts/translations/align_diodorus.py` now covers books
  11 to 17. The pull request is a draft because whether to import these
  books is undecided. Nothing has been run on production.

### Diodorus Siculus (books 1 to 5, 18 to 20), Procopius' Wars, Zosimus and four Plutarch Lives added with English translations
- `diodorus_siculus.bibliotheca_historica` (4,166 lines, books 1 to 5 and
  18 to 20), `procopius.wars` (7,240 lines, eight books), `zosimus.historia_nova`
  (1,071 lines, six books), each as a whole-work file plus one file per book,
  and `plutarch.lysander` (155), `plutarch.dion` (388), `plutarch.eumenes` (98)
  and `plutarch.demosthenes` (130) as one file each: 29 `.tess` files. The
  Greek is the Perseus canonical-greekLit TEI for Diodorus (tlg0060.tlg001
  grc5 and grc6, the Teubner texts), Procopius (tlg4029.tlg001, Dewing's Loeb
  Greek) and Plutarch (tlg0007, Perrin's Loeb Greek), and First1KGreek for
  Zosimus (tlg4084.tlg001, Mendelssohn's Teubner of 1887). All are CC BY-SA
  4.0. Diodorus books 11 to 17 are left out. `scripts/corpus/perseus_greek_history_to_tess.py`
  gained `--no-book` for the Plutarch Lives, drops an English source label
  (the "Unknown" Perseus puts after two quoted lines of the Lysander) and
  removes three stray question marks inside Greek words.
- The Zosimus Greek is an OCR of the Teubner scan and has 20 places where a
  letter was lost ("??" in the file). `scripts/corpus/repair_zosimus_procopius_text.py`
  restores 18 words and drops 2 unreadable consular numerals (6.2.1), and
  puts a space back at two places in Procopius where a combining breathing
  joined two words.
- Translations: Oldfather (books 1 to 5) and Geer (books 18 to 20), Loeb, from
  LacusCurtius, exact by book.chapter.section, 4,158 of 4,166 lines
  (`scripts/translations/align_diodorus.py`). Dewing's Loeb of the Wars from
  LacusCurtius, exact, 7,240 of 7,240 (`align_procopius.py`). Perrin's Loeb for
  the four Lives, from the Perseus TEI, exact by chapter.section, 771 of 771
  lines (`align_plutarch.py`). Zosimus from the Green and Chaplin translation
  of 1814 (Internet Archive scan, OCR), which has no chapter numbers, so each
  Greek line is mapped to an English paragraph by dynamic programming and the
  file is marked approximate: 1,071 of 1,071 lines in 314 blocks
  (`align_zosimus.py`).
- Descriptions, provenance rows and dates (Diodorus, Procopius, Zosimus) added.
  Production steps are in docs/DATA_OPERATIONS.md under the 2026-10-09 entry for
  these works. Nothing has been run on production.

## 2026-10-08

### Reader About panel in two columns, Scholarship tab on one line, documents deep link fixed
- The Reader's "About this text" panel is now two columns on wide screens
  (one on phones): the description, and a facts list (author, work, date,
  era, kind, line count, print and digital edition, attached translation,
  with a "Full credits" link), each row left out when there is no data for
  it. `GET /api/text-descriptions` carries the facts additively.
- The results panel's tab row (Similar, Parallels, Translation, Reuse,
  Scholarship) now fits one line at the panel's normal width instead of
  wrapping the fifth tab to a second line; it scrolls horizontally rather
  than wrapping if a narrower width still will not fit them all.
- The Scholarship tab (behind the `?scholarship=1` trial switch) now
  offers itself only for a language the site actually holds secondary
  scholarship for, read from `GET /api/scholarship/sources`' new
  `languages` field instead of a fixed list.
- `/line-search?documents=1` now opens directly in "Input Search Text"
  mode, where the Literature/Documents/Both control lives, instead of
  landing on "Find Text to Search". The `documents=1` and `scholarship=1`
  trial switches are now captured once when the app itself first loads, so
  either holds for the rest of the visit even from a page other than the
  one that reads it.

### Reader "Shared names": a Greek name no longer cut short by a misplaced accent
- `window_texts.db` stores some accents and breathings as combining marks
  separate from the letter they belong to, and sometimes standing BEFORE
  that letter rather than after it. The names-panel tokenizer treated any
  combining mark as the end of a word, so a name cut short at the first
  such mark: "Αναυ" for the river Anauros, "Ηρακλη", "Ποσειδα", "Ελλα",
  "Υψιπυ". `scripts/corpus/build_window_names.py`'s la/grc/en pass now
  normalizes each window to NFC before tokenizing, moving a leading
  combining mark onto the letter it belongs to first so NFC can compose
  the two, and its token regex continues through any combining mark NFC
  had no precomposed form to fold into. A full copy of production's
  `window_texts.db` rebuilt both ways: 61,048 of 74,365 named Greek
  windows changed (15,587 Greek name keys before, 17,712 after), 1,517 of
  130,342 named Latin windows changed (quoted Greek inside a Latin text),
  and English, Hebrew, Coptic, Persian and Urdu were byte-for-byte
  unchanged. The generic mark-repositioning rule was tried over Hebrew,
  Coptic, Persian and Urdu too and reverted: their own tokenizers already
  include each script's combining-mark ranges in the word regex, so none
  of them had this truncation, and the repositioning rule actively broke
  one Hebrew case (the traditional free-standing "Jerusalem" hiriq) by
  moving it across a letter boundary it does not belong on either side
  of. Tests added (`tests/test_build_window_names_marks.py`).

### Reader header and selection bar: a citation for the open work, not a split abbreviation
- The header and selection toolbar read "A, R 1.1" for Apollonius Rhodius's
  Argonautica, because the .tess line tag ("<A.R. 1.1>") uses an
  abbreviation the citation helper's static table does not list, which then
  read the two letters as an author and a work. Both now build the citation
  from the open work's own corpus-list entry (author, title, and a part's
  label where one applies) plus the numeric locus read off the ref, so the
  result no longer depends on whether the tag's own abbreviation is one the
  static tables happen to carry. A survey of `texts/la`, `texts/grc` and
  `texts/en` found 1,116, 868, and 162 files respectively whose leading tag
  abbreviation the static tables do not resolve; this fixes the header and
  selection bar for all of them. Tests added.

### Documentary reuse in the Reuse tab
- When a literary line is quoted or near-quoted in an inscription or
  papyrus, the Reader's Reuse tab now shows those documents in a separate
  group, "In inscriptions and papyri", below the literary groups, and the
  margin gutter carries a separate "quoted in N inscriptions or papyri"
  mark alongside the existing "quoted in N works" one (shown as its own
  badge, not merged into that count, so an already-shipped number keeps
  its meaning).
- New cross-collection table per language, `cache/reuse_pairs/<lang>_documents.db`
  (`scripts/reuse/build_documents_reuse_table.py`), built with the same
  word-triple containment logic and strict/possible tiers as the literary
  table (`scripts/reuse/build_reuse_table.py`), scored between literary
  lines and documentary lines only. A shared n-gram made entirely of
  documentary formula words (`data/documents/formula_words_<lang>.txt`,
  or a lemma used by more than 100 individual documents) is excluded, the
  documentary equivalent of the literary table's commonplace-word
  exclusion; see `docs/DECISIONS.md`.
- `GET /api/reuse/line` and `GET /api/reuse/marks` (`backend/blueprints/reuse.py`,
  `backend/reuse_documents.py`) carry the documentary hits/counts
  additionally, only when `TESSERAE_DOCUMENTS=1`; the existing literary
  response is unchanged otherwise. No new route, so no connector manifest
  change.
- Client: behind the `documents_trial` session flag (`?documents=1`, the
  same flag the documents collection search already uses) -- without it
  the Reader is unchanged. Tests added for the builder, the route, and
  the Reuse tab's new group.
- Validation build against the dev checkout's own data (not yet on
  production): Latin, 453,830 literary lines against 411,466 documentary
  lines, 5,414 pairs kept, peak 11.0 GB, 9m8s; Greek figures and the
  production install steps are in `docs/DATA_OPERATIONS.md`.

### Scholarship tab: titles shared by more than one author, and a shorter footer
- A citation of a bare work title that more than one author in the corpus
  uses, such as Argonautica (Apollonius Rhodius and Valerius Flaccus) or
  Metamorphoses (Ovid and Apuleius), was accepted for either author's
  passage with no check on which one the citing piece actually names. The
  Google Books channel has no author check of its own, so the Apollonius
  Rhodius, Argonautica 1.5-17 tab listed "Valerio Flaco (2016).
  Argonáuticas" and a Smallwood note on "Valerius Flaccus' Argonautica
  1.5-21" for exactly this reason. `backend/scholarship.py` now builds the
  list of shared titles from the corpus file list and, for one of them,
  requires the right author's name or citation abbreviation near the
  match (drawn from `data/citations/abbreviations.json` on production)
  and rejects a match naming a competing author of the same title
  instead, in the Google Books channel and in the OpenAlex, Crossref and
  journal-index channels alike. Without that table (every dev and test
  environment) the check does not run, so an untracked filing quirk in
  the corpus (a stray "Aeneid"-titled duplicate of Maffeo Veggio's own
  Supplementum) cannot force ordinary Vergil citations to name "Vergil"
  outright. Tests added. docs/DECISIONS.md has the before and after
  counts, measured against production's live data.
- The long "Found by title and abstract in OpenAlex and Crossref..." and
  HathiTrust paragraphs under every Scholarship result list are replaced
  by one short line: "Where these results come from" (a new Help section,
  `client/src/components/pages/HelpPage.jsx`, under The Reader) and the
  existing HathiTrust search link on its own. Tests added.

### A Documents section in Browse Corpus, behind the documents trial
- Browse Corpus can now show the documentary corpus (inscriptions, papyri)
  as its own section: kind (Inscriptions, Papyri and ostraca), region
  under each kind (Roman province, or for Italy the Augustan region,
  nome or findspot for papyri), and century under each region, every
  level carrying its own count. Filters for text type, material, object,
  and language narrow the same selection down to a paged list of
  documents that open the existing document Reader view.
- New read-only `GET /api/documents/browse` route, gated behind
  `TESSERAE_DOCUMENTS=1` like the rest of this feature. The switch off
  returns 404, the same as the rest of this feature.
  `backend/documents_browse.py` builds an in-memory, normalized facet
  index over `metadata.db` once per process and rebuilds it only if the
  file changes. Added to `backend/blueprints/mcp_manifest.py` as
  site-only.
- The section itself is behind the client's own documents trial
  (`?documents=1`, remembered for the visit), the same gate
  `LineSearch.jsx` already uses, and lives entirely inside
  `CorpusBrowser.jsx` as a new tab backed by
  `client/src/components/corpus/DocumentsBrowser.jsx`.
- Tests: `tests/test_documents_browse.py` covers region normalization,
  century bucketing, facet counts, paging, and the gate. Vitest covers
  the new tab and a filter.

### Documents results: example searches, relevance ranking, uncapped totals, German labels translated
- The documents trial's results page (behind the existing `?documents=1`
  trial) gets four one-click example searches, verified against the live
  documents indexes: "arma virumque cano" (Vergil's opening plus a Pompeii
  fuller's parody of it, Both), "conticuere omnes" (Aeneid 2.1 scratched
  into Pompeian walls, Both, exact match), "sit tibi terra levis" (an
  epitaph wish with its own literary echoes, Both), and a Greek epitaph
  phrase on the Greek tab (Documents).
- Document results are ranked by relevance by default: an exact adjacent
  phrase before matched words scattered across the line, a match on
  surviving text before one resting on editorially restored text, fewer
  restorations elsewhere on the line, then earliest date. A sort control
  adds Oldest first, Newest first, and Region. Computed server side
  (`backend/app.py`, `backend/documents.py`) from the same index position
  data `find_co_occurring_lemmas` already returns, so ranking tens of
  thousands of matches needs no extra line-text fetch.
- A document hit no longer stops at a fixed 500-row cap. The true total is
  counted from the documents index the same cheap way the existing
  stock-formula count works, the list pages 50 rows at a time server side,
  and a compact chart breaks every match down by century and by region
  (not just the visible page), reusing the Line Search page's existing
  chart styling.
- German placeholder and connector words from EDH/EDCS/Trismegistos
  metadata ("unbekannt", "bei", "oder", and others) are translated to
  English for display. A document's place is left off the card when the
  underlying value is one of these placeholders in German, English, or
  Latin. The raw metadata value is never changed. The mapping table is
  `data/documents/german_label_translations.json`, with the counts
  behind it in `docs/DECISIONS.md`.
- Tests: `tests/test_documents_stage4_polish.py` covers ranking order,
  sort modes, uncapped totals, 50-row paging, the German mapping, and
  place hiding. `client/src/components/search/__tests__/
  LineSearch.documentsPolish.test.jsx` covers the example buttons, the
  sort control, and chart rendering. The existing documents-collection
  parity test and the rest of the vitest suite for the documents trial
  both still pass unchanged.
- The "Filter by Text" section of the Line Search page (author/work/line
  range, which only ever filters the literature half of a search) is
  hidden entirely when Documents alone is selected, and relabeled "Filter
  the literature (optional)" under Both.

### Records: the Rumi translation install and the editorial-prose rule
- `docs/DATA_OPERATIONS.md` records the installation of the Masnavi opening
  translation. `docs/DECISIONS.md` records which prose inside Persian and
  Urdu poetry files is removed and which is kept. No code change.

### Citations name the corpus version for every search
- The Cite popup on the main pair search showed no corpus version, because
  that response carried no stamp. The page now asks a new
  `GET /api/corpus-version?language=` route when a search finishes.
- The stamp itself was stale (Latin read 2026-08-16): it is written only
  by full index rebuilds, and texts added or removed since left it behind.
  `get_corpus_version` now uses the later of the stamp and the index
  file's own date. Tests added.

### Result cards: a "Report a problem" link beside Cite
- Every result card on the main and Cross-Language searches shows a red
  "Report a problem" link with a pencil icon right after Cite, opening the
  same request form with the result's details filled in. The link inside
  the Cite popup stays.

### Suggest a change: visible in the header, and the in-context links marked
- An outlined "Suggest a change" button with a pencil icon sits in the
  header beside Sign In on every page (wider screens; the footer link
  remains for phones). "Suggest a correction" in the Reader's selection bar
  and "Report a problem with this result" in the Cite popup are shown as
  red links with the same icon, where they were plain gray text.

### A per-verse Ghalib link to Frances W. Pritchett's commentary in the Translation tab
- Her site ("A Desertful of Roses") states no licence. Her English cannot
  be copied into the site, so the Translation tab links to her own page for
  the matching verse, named and opening in a new tab. A passage with an
  aligned translation still shows it, with the link added below. Ghalib has
  no aligned translation at all, so for Ghalib the link is the only thing
  the tab shows.
- `scripts/build_ghalib_pritchett_links.py` builds the lookup table
  (`data/translations/links/ur__ghalib_pritchett_links.json`) by aligning
  `ghalib.diwan_wikisource` (272 ghazals, the only Ghalib edition that
  ships in `texts/ur/`) against a retired, Pritchett-numbered edition kept
  outside the repository for exactly this cross-reference. Matching goes by
  text, not by number, at two levels. First each ghazal's opening verse,
  then verse by verse inside each matched pair. 2,514 of 3,345 Wikisource
  verses (75%) now link to a verse page. Most of the rest are ghazals she
  does not cover (expected, since she covers a selection of the diwan).
  18 Pritchett ghazals whose verse count could not be split unambiguously
  from the local copy are left unmapped, reported, and not guessed at.
- `backend/translation_links.py` is the new loader. `backend/translations.py`
  `for_passage()` adds an `external_links` field, additive alongside the
  existing `text`/`available` fields, present (as an empty list when there
  is nothing to show) with or without an aligned translation. The MCP
  connector's `get_passage(translation=true)` carries the same field
  through for parity.

### Compare two works: a heading per side, plain field labels
- Each side of Compare two works is headed "First work" or "Second work",
  and its fields read "Language", "Author" and "Work" (they read "First
  work Work" before). The main search keeps its "Source Author" style
  labels. The side name stays in the screen-reader labels.

### Reader: readable names in the Reuse tab and in Urdu and Persian references
- The Reuse tab names each quoting work and line the way the rest of the
  site does ("Sauda, Kulliyat 6.6", not "Sauda, Kulliyat Wikisource" over a
  raw site ID), and its caption no longer limits it to Latin, Greek and
  English.
- References that open with a section name read as words and keep it:
  "Ghalib, Diwan, ghazal 1.1-7", "Mir, Kulliyat, marsiya 3.2". One
  collection can hold several numbered sections, so the name stays.

### Translation aligner: Rumi's Masnavi opening ("Song of the Reed") from Nicholson's 1925/1926 translation
- `scripts/translations/align_rumi_masnavi_nicholson.py`, built on the shared
  `write_aligned.py` helper. Our corpus holds only the eighteen-line reed-flute
  prologue of Book I (`texts/fa/rumi.masnavi.part.1.tess`), and R. A.
  Nicholson's English translation (public domain, published 1925/1926, more
  than 95 years ago) numbers its couplets continuously from 1, so this is a
  one-to-one, exact-confidence alignment with no offset or proportional
  block. 18/18 refs covered. Its output is staged for installation as
  `data/translations/fa__rumi.masnavi.part.1.json` (not tracked in git).

### Corpus tool fix: drop-lines-from-work rebuilds the lemma cache instead of deleting it
- `scripts/corpus/drop_lines_from_work.py` deleted the one cached lemma
  analysis after rewriting a work's text, on the mistaken assumption that
  the cache filename was a hash of the file's content (it hashes the
  work's path, not its content -- `backend/lemma_cache.py`'s
  `get_cache_path`), so the next request would rebuild it under a new
  name. It does not: the stale file sits at the exact path the correct
  one belongs at, and for a language whose cache build needs a library
  production deliberately does not carry (Urdu's Stanza pipeline), there
  was no next request that could rebuild it there at all -- the rare-
  bigram rebuild for that work failed until the cache was rebuilt by hand
  under the development environment. The tool now rebuilds the one
  work's cache itself, right after the text rewrite, with a backup of the
  old file kept either way. If the language's processor cannot be
  imported in the current environment, nothing is deleted or changed: the
  old cache is left exactly as it was, the exact command to run elsewhere
  is printed, and the tool exits non-zero so this is never silently
  missed. Tests for both paths added to `tests/test_drop_lines_from_work.py`.

### Theme Search: confidence bands refit for Latin, Greek, and English
- `HEAD_WEAK` (the floor for a Theme Search result to count as a match)
  moved from 0.0750 to 0.0738, refit against the production index
  (530,917 windows) and an extended 178-query labeled set (30 queries
  each for Latin, Greek, and English, was 17), with the original 57-query
  set kept as a regression check. Latin rose from 56.7% to 66.7% and
  English from 43.3% to 46.7%; Greek is unchanged (63.3%) because no Greek
  query in this set sits in the safe range. `HEAD_STRONG` and
  `FITTED_AT_WINDOWS` (now 530,917) were also reviewed; only
  `FITTED_AT_WINDOWS` changed. Zero absent queries were promoted on either
  probe set at either value. See `docs/DECISIONS.md`.
### Translation aligner: Saadi's Gulistan from Eastwick's 1880 translation
- `scripts/translations/align_saadi_gulistan_eastwick.py`, on the shared
  `write_aligned.py` helper. The Gulistan is bundled whole inside
  `texts/fa/saadi.diwan.tess` (refs `.29808`-`.32003`, confirmed by its own
  opening and closing sentences, 2,196 refs). This ships as one whole-work
  unit rather than a chapter-or-story split: this digitization of the
  Persian has no inline chapter dividers, and a check of chapter-signature
  word clustering across the range (king words, dervish words, and so on,
  binned by position) found the signal too noisy to anchor a split on
  without guessing. 2196/2196 refs covered, confidence exact (the Persian
  range is exactly the work translated, start to finish), served as a
  single `block_only` unit the same way Lucretius already is. Public
  domain (Eastwick, Trübner & Co., 1880). Its output is staged for
  installation as `data/translations/fa__saadi.diwan.json` (not tracked in
  git).

### Records: Persian and Urdu data operations of 2026-10-08
- `docs/DATA_OPERATIONS.md` records the Khayyam and Ghalib removals, the
  Similar Passages and Theme Search outage and its repair, the cache and
  table rebuilds, the Asrar-e Khudi translation and the new reuse tables.

### Theme Search: the "runs through the corpus" message no longer repeats itself
- A short query that lands in the pervasive outcome showed the pervasive
  message and the short-query hint, both asking for a description of what
  happens. It now shows the pervasive message alone.

### Theme Search: a third confidence outcome for a theme common in one language
- A Theme Search narrowed to one language (`languages=fa`, etc.) used to
  report the SAME confidence numbers as the unfiltered, whole-corpus
  search for the identical query text, because the language filter never
  reached the statistics, only the results list: a Persian search for
  "passionate love" returned Rumi, Rudaki, and Anvari addressing the
  beloved and still reported "the corpus does not appear to contain
  passages of this kind." A single-language search now additionally
  checks whether that language's own median score for the query sits well
  above the whole corpus's, and promotes a `low`/`moderate` call to a
  third outcome, `pervasive` ("this theme runs through much of the
  Persian corpus..."), when it does; it can only ever promote, never
  demote, so it cannot make any language's accuracy worse than before.
  Measured on a 139-query labeled set, read-only against production:
  62.6% to 79.9% overall, with Coptic, Persian, and Hebrew each gaining
  30-47 points and Latin, Greek, and English unchanged. A query of three
  words or fewer that doesn't score as a clear match now also gets a line
  suggesting a full sentence instead. See docs/DECISIONS.md, 2026-10-08.
  `backend/passage_index.py`, `evaluation/scripts/calibrate_confidence.py`
  (new), tests in `tests/test_theme_confidence_classification.py`.

### Theme Search page: the language-coverage line now names the languages this server actually serves
- The line under the language chips named a fixed four languages (Latin,
  Greek, English, Coptic) regardless of what the server actually
  indexed, so a Hebrew, Persian, or Urdu reader was told their language
  wasn't covered at all even once it was. It now reads the server's own
  `/api/languages` list. `client/src/components/passages/ThemeSearchPage.jsx`.

### Cite popup opens toward the side with room
- On cards whose Cite button sits near the left edge of the page (the
  Cross-Language results), the popup opened off-screen. It now opens to the
  right when there is no room on the left.

### Translation aligner: Iqbal's Asrar-e Khudi from Nicholson's 1920 translation
- `scripts/translations/align_asrar_nicholson.py` plus its shared
  `write_aligned.py` helper, which writes the served (compact) shape
  `backend/translations.py` reads (`units` + `ref_to_unit`) directly, the
  same fields the earlier Latin and Greek aligners record inline. Aligns
  R. A. Nicholson's *The Secrets of the Self* (Project Gutenberg 57317,
  public domain, 1920) to `texts/fa/iqbal.asrar_e_khudi.tess` couplet for
  couplet in 17 of 19 sections (the Prologue needs a hemistich offset for
  our opening epigraph), one section in blocks of two couplets, and
  leaves Nicholson's section XVII untranslated rather than misaligned
  (43 couplets in his English against 61 of ours). 872/872 refs covered;
  its output is already installed on production as
  `data/translations/fa__iqbal.asrar_e_khudi.json` (not tracked in git).
  This PR ports the script itself to `main` for reproducibility.

### Reuse table builder confirmed language-generic; Persian and Urdu built on the dev checkout
- `scripts/reuse/build_reuse_table.py` and `backend/reuse_table.py` named
  no language anywhere in either (both already drive off `--language`
  and `cache/reuse_pairs/<lang>.db`'s existence); `is_available()` for
  Persian and Urdu was simply never tried. Dropped the stale "Latin only"
  docstring claim and added a test exercising the whole stack (the
  builder's own fixture shape, `is_available`, `/api/reuse/line`,
  `/api/reuse/marks`) with Persian script and a language code with no
  entry in the cross-lingual stoplists, so a future change cannot
  silently reintroduce a Latin/Greek/English-only assumption.
- Built on the dev checkout's own corpus (not production): Persian 28
  works, 942,922 lines, 1,663,213 pairs kept, 298s, peak 6.3 GB
  (`cache/reuse_pairs/fa.db`, 238 MB); Urdu 18 works, 58,857 lines, 38,258
  pairs kept, 17s, peak well under 1 GB (`cache/reuse_pairs/ur.db`).
  Neither directory is tracked in git. Production steps for both follow
  the Latin pattern already in `docs/DATA_OPERATIONS.md`.

### Cross-Language results: the same tools as single-language results, plus citation guidance
- The Cross-Language result card gained the same actions the single-language
  card has: Cite (naming both sides, the language pair and the site, with
  the "Report a problem with this result" link that already comes with
  CiteButton), Register (recording both languages, both texts and refs, and
  the channels, no schema change needed since `source_language`/
  `target_language` were already independent columns), and one Search
  Corpus action per side (a cross-language pair's two lines are in two
  different languages, so each side searches only its own language's
  corpus).
- Page-level parity: pagination with a page-size control above the list and
  navigation below it, Export PDF alongside the existing Export CSV, Refresh
  results (clears the cache and reruns), a Share link extended with the
  cross-language parameters (`pair`, `source`, `target`, `min_matches`, on
  top of the existing `lang=cross`) so a shared link reopens the same
  search, Saved Searches under its own storage key (a language pair is not
  a language the single-language list's loader could reopen), Ask Tessa,
  and the highlight legend with its Help link.
- Cite popup (`client/src/components/common/CiteButton.jsx`): one sentence
  above the citation says one citation of the project per publication is
  enough, with a link to the About page's "How to Cite" section (now
  `id="how-to-cite"`, and `AboutPage` takes an `initialAnchor` the same way
  `HelpPage` already does). The same sentence and link are in Help's
  "Reading the results" section.
- Removed the one-line description above the Cross-Language page and the
  em dash in the bigram description (`SearchDescription.jsx`).
- Backend: `backend/assistant/findings.py` `_channels_of` read a
  cross-language result's `channels` (a comma-joined string, not a list)
  with `set()`, which silently returned a set of characters, so Tessa's
  "Ask" on a cross-language result always computed "weak" evidence
  regardless of what the channels actually were. It now parses that string
  form too.

### Corpus tool fix: drop-lines-from-work keeps the passage index in lockstep and no longer over-drops scattered refs
- `scripts/corpus/drop_lines_from_work.py` had two defects found on its
  first production run. (1) Dropping windows removed rows from
  `ids.json` and `descriptions.jsonl` but left `data/passage_index/
  embeddings.npy` untouched, even though the tool's own report claimed
  those rows were dropped; the three fell out of lockstep and the passage
  index refused to load (Similar Passages and Theme Search both down
  until the extra embedding rows were removed by hand). `embeddings.npy`
  is now dropped by the same row positions, backed up first, written
  atomically, and the three stores' row counts are asserted equal before
  any of the four window files is swapped into place and again after,
  aborting and restoring every backup if they ever disagree. (2) Passing
  several scattered refs (e.g. two unrelated footnotes far apart in a
  file) was planning drops for every window between the first and the
  last of them, not just the windows actually touching one; windows are
  now matched against each contiguous run of dropped refs in file order.
  Caught in dry run against a scratch copy of production data before
  anything was applied. Tests added for both:
  `tests/test_drop_lines_from_work.py`.

### Sign-in box: plain wording
- The sign-in box opened by Register is titled "Sign in", and the note for
  accounts created by the site's administrators now reads "If we created
  your account for you, you will be asked to choose a new password after
  you sign in."

### Corpus tool: drop specific lines from a work across every store that names a line by its ref
- `scripts/corpus/drop_lines_from_work.py`, following an audit of Persian
  and Urdu imports that found a signed, dated modern editor's essay
  bundled into a diwan file alongside the poem it prefaces. Dry run by
  default; `--apply` rewrites the `.tess` file (remaining lines keep their
  original ref labels, nothing renumbered), the matching rows of the
  language's inverted index (with `lemma_doc_freq` recomputed under the
  canonical per-work rule), the matching rows of the work's embeddings
  `.npy`/`.meta.json` (dropped by ref, not recomputed: the surviving
  rows' text did not change), and any passage window whose span touches a
  dropped ref, with its description and vector rows. Prints the
  whole-language/whole-corpus follow-up (lemma cache rebuild, bigram
  rebuild, names-index and connections-map rebuild) it does not attempt
  itself. Backups and copy-modify-swap throughout, per
  `scripts/corpus/corpus_safety.py`. Tests only, against a fixture; not
  yet run against production. `tests/test_drop_lines_from_work.py`.

### Result card tidy, second pass: hover popovers, one legend line, Search Corpus highlighting
- `client/src/components/common/InfoBadge.jsx`: no more info icon or help
  cursor on every badge; the badge itself is the trigger. A popover opens
  after about 150ms on hover (no flicker crossing the card), at once on
  keyboard focus or tap, and stays open while the pointer is over the
  badge or the popover; it closes on Escape or a tap outside. Content is
  one short sentence plus a "More" link into Help, with no heading.
- Every badge's explanation on `SearchResults.jsx` and
  `CrossLingualSearch.jsx` is now one sentence; the fuller version moved
  to a new "Reading the results" section in `HelpPage.jsx`, with an id
  anchor per label (score, refrain, rhyme, meter, refrain-lines,
  works-count, form-count, channels, theme) that the "More" links and the
  new legend line both point to.
- The old "Colours" and "Badge colours" legends are replaced with one line
  above the results, naming the highlight colors (when a poetic result is
  on screen) and linking to Help; badge colors themselves are unchanged.
- The result card's second row (how-common badges, evidence badges, and
  the Search Corpus / Register / Cite buttons) no longer wraps the buttons
  to a third row at desktop widths: the buttons sit in their own
  non-wrapping group at the row's right.
- American spelling throughout `client/`: colour, licence, judgement,
  labelled, and neighbour(hood) in user-visible text are now color,
  license, judgment, labeled, and neighbor(hood).
- Cross-Language (Persian -> Urdu and the other script-sharing pairs):
  citations now show "Author, Work reference" on both the source and
  target side (the target-only fix was never actually applied, since the
  state that freezes the chosen texts' names was never set); a refrain-
  and-rhyme result now marks the rhyme word in rose, not just the refrain
  in yellow, reusing the single-language card's own position logic; the
  settings bar's description is the per-pair sentence the page already
  computes (SPhilBERTa only for the classical pairs) instead of one fixed
  sentence for every pair; and badge order is Score, form (refrain,
  rhyme), then evidence (a channel-count-and-names badge first, the
  semantic percentage after it, both in the evidence blue rather than
  semantic's old amber).
- Search Corpus (`CorpusSearchResults.jsx`): a Persian or Urdu line with
  Arabic-script punctuation attached to a word (e.g. a trailing "،") now
  highlights correctly. The highlighter walks the same word-runs the
  Persian/Urdu tokenizers use server-side (`backend/persian/processor.py`,
  `backend/urdu/processor.py`), so a punctuation mark never consumes a
  token position the way a whitespace-only split could. The query header's
  citation now resolves through the corpus text map, the same resolver the
  result cards use, instead of showing a raw internal id.

### Requests workflow: three new entry points, a public Requests page
- A scholar can now ask for something, report a problem with a result, or
  suggest a text correction without ever touching GitHub. One dialog
  (`client/src/components/common/RequestDialog.jsx`) opens from: the Cite
  popup's "Report a problem with this result" (`CiteButton.jsx`, so every
  result card that already shows Cite gets it with no change of its own),
  the Reader's "Suggest a correction" when a line or range is selected
  (`SelectionToolbar.jsx`, pre-filled with the work, refs and selected
  text), and a plain "Suggest a change" link in the footer and on the Help
  page, with just the page URL as context.
- `POST /api/feature-request` now accepts three new types (`result-problem`,
  `text-correction`, `suggestion`) alongside the connector's existing
  feature/language/text/bug/other, and files a GitHub issue for every type,
  labelled `request` plus `request:<type>` (labels are created if the repo
  doesn't have them yet). Contact info stays in the private DB record and
  email only, never the issue. Free text is HTML-stripped before it reaches
  a public issue body.
- `GET /api/requests`: a public, read-only mirror of those GitHub issues
  (`backend/github_requests.py`), grouped open vs. done, status mapped from
  GitHub's own state/state_reason/labels, with the merged pull request link
  when a "done" issue has one. Only a short line after a "Summary:" marker
  in the issue body is ever shown. The rest of the body never leaves the
  server. Cached in process for 10 minutes, mirrored to disk so a restarted
  worker doesn't refetch immediately.
- New page `/requests` ("Requests"), linked from the footer and Help, not
  the main navigation.
- `backend/blueprints/mcp_manifest.py`: noted the extension and the new
  read-only route for the connector-parity tests.

### Cross-Language: Persian to Urdu no longer crashes the page; only served pairs shown
- `CrossLingualSearch.jsx` fetched text lists for a fixed four languages
  (Greek, Latin, English, Hebrew), so choosing Persian -> Urdu found no list
  and the page went blank, and it showed the Arabic pairs although the
  server does not serve Arabic. It now reads the served pairs from
  `/api/languages`, shows only those, loads a list for every language in
  them, and guards the menus against a missing list. Test added (fails on
  the old code).

### Result card: the info mark drawn as an icon, and Iqbal's titles with -e
- The info mark on explained badges is a small drawn icon in place of the
  circled-i character, which showed as an empty box where a font lacks it.
- `backend/utils.py` `DISPLAY_NAMES`: Iqbal's nine Persian and Urdu titles
  join the connective -e to the word before it ("Zabur-e Ajam", not
  "Zabur E Ajam"), in citations and the text lists.

### Result card tidy: badges, explanations, citations
- Every badge on a pair-search result card (and the matching ones on the
  cross-lingual search page) now opens a real popover on hover, keyboard
  focus, or tap -- `client/src/components/common/InfoBadge.jsx` -- instead
  of a native `title` tooltip, which showed nothing for a second or two and
  gave no sign an explanation existed. Each badge carries a small info mark
  so the explanation is visible before anyone hovers.
- Badge colour now marks one of three categories consistently: yellow/
  rose/purple for the poem's form (refrain, rhyme, meter), gray for how
  common the shared wording or form is, blue for the evidence that found
  the match (channels, theme lift). A legend line above the results says
  so. The channel-count badge ("2 channels") is gone; one blue badge names
  the channels ("form + sound"). "Matches:" is omitted when the matched
  words are exactly the refrain words a badge already shows.
- Citations resolve "Author, Work reference" for every language, not only
  Latin, Greek, and English: `client/src/utils/textNames.js` now falls
  back to the corpus list (`/api/texts?language=<lang>`) for Persian, Urdu,
  or any other language without a static abbreviation table, the same
  author/title record the corpus browser and the Reader read from. The raw
  site id stays available as the Cite popup's last line and the refrain-
  lines popover names each work once with its lines collapsed into ranges.

### Documentary texts, stage 3b-3: restored-word exclusion, a stock-formula filter, and a document Reader view
- `/api/line-search` (documents/both): each document hit now carries
  `matched_restored` (every matched token is one the source marked
  restored) and `partly_restored` (some are). New optional
  `exclude_restored=1` drops a hit whose match rests entirely on restored
  text; the response reports `restored_excluded_count`. The card states
  "match on restored text" for a fully-restored hit, and Line Search gets
  a "Leave out matches on restored words" checkbox next to the existing
  documents filters.
- Each document hit also carries `formula_count`: how many documents in
  the SAME documents index share its matched lemma pair or phrase,
  computed from postings the same way line search counts co-occurrence
  candidates (not a corpus scan), cached per query. A lemma search also
  returns a `formula_summary` for the query as a whole. New optional
  `hide_formulas=N` drops a hit whose `formula_count` exceeds N
  (`formulas_hidden_count` reported); Line Search gets a "Hide stock
  formulas" checkbox using a measured default (100 — see
  `docs/DECISIONS.md`). The soft-penalty word lists
  (`data/documents/formula_words_la.txt`/`_grc.txt`) are still not applied
  as a down-rank: document hits carry no score or rank for either
  collection to attach one to, the same finding stage 3b-2 already
  recorded.
- A new route, `GET /api/documents/<doc_id>` (behind `TESSERAE_DOCUMENTS=1`,
  404 otherwise), returns one document's own lines with restored/fragment
  positions, credit, date/place/labels, and the stage 3a display fields
  (museum, inventory, dimensions, translation, apparatus, commentary,
  image links). Listed `site_only` in the connector parity manifest (a
  website trial, not yet exposed to the connector).
- Client: clicking a document hit's citation opens a document view
  (`/document?doc=...`) with the text (restored words marked), the
  credit, date/place (with a Pleiades link), labels, and the display
  fields, apparatus and commentary collapsed; a back link returns to Line
  Search with the originating query, type and language intact. The
  literary Reader is unchanged; this view is reachable only from a
  document hit.

### Records: documents trial opened on the live site
- `docs/DATA_OPERATIONS.md` records the server switch that opens the
  `?documents=1` trial. No code change.

### Documents: a trial behind ?documents=1, and a separate switch for the connector
- The Literature/Documents/Both control on the corpus-wide phrase search
  appears only after a visit with `?documents=1` (remembered for the rest
  of the visit), and only when the server also has documents on, the same
  pattern as the Scholarship tab. The server switch can therefore be on
  without every reader seeing the option.
- The connector's `line_search` forwards `collection` and the documents
  filters only when `TESSERAE_DOCUMENTS_CONNECTOR=1`, so the trial is not
  opened to every connector user. Tests for both.

### Documents: the credit shows each source's deposit licence
- `scripts/documents/extract_metadata.py` takes the licence for every
  document from the source's own deposit record, not from the sentence in
  each file's header. EDR's headers still carry an older "reserved rights"
  template although its 2026 deposit is CC BY 4.0, and EDH's headers give a
  full sentence where a licence name belongs. Test added. The metadata
  database was rebuilt (257,428 documents: EDH CC BY-SA 4.0, EDR CC BY 4.0,
  I.Sicily CC BY 4.0, papyri.info CC BY 3.0).

### Documentary texts, stage 3b-2: documents in the corpus-wide phrase search, behind a switch
- `backend/documents.py`: lazy, read-only access to the stage 3b-1
  documents index(es), stage 3a's metadata database, and the per-bucket
  restored-word sidecars, all path-configurable by env var. `enabled()`
  reads `TESSERAE_DOCUMENTS` fresh on every call, so the switch can be
  flipped on a running process without a restart. Everything else in this
  entry is unreachable unless it is on.
- `backend/inverted_index.py`: `lookup_lemmas`, `find_co_occurring_lemmas`,
  `has_lines_data` and `get_lines_batch` gained an optional `conn=` override
  (default `None`, every existing caller unchanged) so `backend/documents.py`
  reuses this module's own query and Latin u/v, i/j variant-expansion logic
  against a documents-index connection, keyed on the real language code
  rather than a pseudo-language.
- `backend/app.py`: `/api/line-search` gains an optional `collection`
  (`literature` default, `documents`, `both`) and, when documents are
  requested, `date_from`/`date_to`/`region`/`text_type`/`material`/`source`
  filters. With `collection` omitted, or the switch off, the response is
  unchanged byte-for-byte — the literary code path runs exactly as before;
  the documents search is reached only through two new, additive insertion
  points (an early return for `collection=documents`, a pre-return merge for
  `both`). A document hit carries `collection:'documents'`, `doc_id`, a
  credit block (licence, source, principal edition), date range, place,
  region, type/object/material labels, and restored/fragment token
  positions, grouped separately from literary works in
  `documents_by_source_region`. Rarity for a document hit is left to the
  documents index's own `lemma_doc_freq` (not computed here, since line
  search computes no score for either collection); `rare_focus_filter`
  (which DOES read the literary table) is applied only to literary rows.
  Formula words (`data/documents/formula_words_la.txt`/`_grc.txt`) are NOT
  yet applied as a penalty: line search has no per-result scoring step for
  either collection to attach one to, so this is left for a later phase.
- `/api/languages` reports `documents_enabled` (the switch on AND at least
  one language's documents index actually present) so the client can show
  the collection control.
- `backend/blueprints/mcp_http.py`: the `line_search` connector tool gained
  the same `collection`/filter parameters, forwarded as-is; a document
  result in its output carries `doc_id`/`credit`/date/place/labels instead
  of author/work/era/year, and `both` adds `documents_total` alongside the
  literature-only `total`.
- Client: `LineSearch.jsx` (the corpus-wide phrase search) shows a
  Literature/Documents/Both control, and the filters, only when
  `documents_enabled`; a document hit gets its own card (credit line
  linking to the source record, principal edition as the citation, date and
  place, type/object/material labels) in a section separate from literary
  results, so no existing literary rendering path changes. Restored words
  are marked with a light dotted underline (not the scholarly square
  brackets): the matched-word highlight already uses `<mark>`, and the
  corpus's own angle-bracket convention is reserved for editorial brackets
  carried in the source text itself.
- Unit tests for `backend/documents.py` against a tiny fixture index +
  metadata db + sidecar (`tests/test_documents.py`); a golden check that the
  literary response is byte-identical with the switch off and with
  `collection` omitted; `tests/test_mcp_parity.py` still passes unchanged.
- `docs/DATA_OPERATIONS.md`: a "to be applied" entry listing the files
  production needs copied (the two documents indexes, the metadata
  database, the restored-word sidecars) and the env line, for the main
  session to apply.

### Records: the Origo translation applied on the live site
- `docs/DATA_OPERATIONS.md`: the Origo translation entry now records the
  production step, and an older entry describes a log message in place of
  quoting it.

### Documentary texts, stage 3b-1: a separate documents index, built dark (no site change)
- `scripts/documents/write_document_tess.py`: writes the documentary
  corpus into packed `.tess` files, one per source/region/century
  bucket (264 files for Latin+Greek together, not one file per
  document), reusing the existing bucketing and restoration-token
  rules unchanged. Text is the restored reading with the gap
  placeholder dropped (kept only as a count) and a mixed
  gap/real-character token split into its surviving pieces; restored-
  word and fragment positions go to a sidecar JSONL per bucket, never
  into the `.tess` text itself. A document's own merged-corpus id is
  its citation tag, so it joins directly against the metadata
  database from stage 3a.
- `scripts/documents/build_documents_index.py`: builds a SEPARATE
  `<lang>_documents_index.db` per language by reusing the existing
  index-build code unchanged (same schema, same per-lemma document-
  frequency table, now scoped to the documentary corpus alone so it
  never shifts literary word rarity), plus a new `doc_meta` table
  mapping each document to its bucket file and line range. Guards
  refuse to write under `/var/www` or to any literary index filename.
- `scripts/documents/query_documents_index.py`: a dev-only lemma/
  phrase lookup against a documents index, joined against the
  metadata database for licence and source credit.
- `backend/lemma_cache.py`'s `rebuild_lemma_cache()` gained three
  optional, default-preserving parameters: `file_filter` (a subset of
  filenames, for sharding), `fast_greek` (Greek only, the same
  table-only lookup the index build's own fast mode uses, cutting the
  Greek cache rebuild from 63.8s to 0.1s per ~1,500 lines and measured
  at 100% lemma agreement with a fast-mode-built index), and
  `build_phrase_units` (default True; False for documents, after
  measuring `process_file`'s phrase-accumulation at 5.24 GB peak RSS
  on one epigraphic bucket file with a 706-line unterminated run,
  against 1.45 GB for line mode alone on the same file; nothing in
  this stage reads a documents phrase cache entry).
- `scripts/documents/build_lemma_cache_shard.py`: builds one shard of
  a language's lemma cache, files balanced by line count across
  shards (the documentary buckets are heavily skewed), so bucket files
  cache in parallel across `tess-job` scopes.
- A 2-bucket pilot measured real per-line costs first, before deciding
  whether to run a full build; the initial projection (CLTK-bound
  Greek lemma-cache rebuild, ~8.6 hours alone) exceeded the 6-hour
  budget, so the fast-Greek and skip-phrase-units fixes above were
  built and re-measured. Full Latin and Greek documents indexes and
  lemma caches are now built: `la_documents_index.db` (411,466 lines,
  160 texts, 160 cache files) and `grc_documents_index.db` (711,801
  lines, 104 texts, 104 cache files), together well under 20 minutes
  wall time, no concurrency slowdown measured between 4 and 7 parallel
  Latin cache shards on this 32-core machine.
- 54 tests across five new/extended test files, plus the existing
  search reference wiring test, all passing. One pre-existing,
  unrelated test failure on `main` itself (a cross-lingual pair list
  mismatch in the assistant actions module) is untouched by this work.
- No change to any literary index or to the live site. The literary
  index files were checksummed before and after and are unchanged.

### Origo Gentis Romanae: a public-domain English translation added
- `scripts/translations/align_origo.py` aligns the 2004 collaborative
  translation published at tertullian.org (ed. Roger Pearse, public
  domain) to all 126 refs of `pseudo_aurelius_victor.origo_gentis_romanae`
  (coverage 1.0, proper-name check 0.99). Three refs where the corpus's
  Latin Library line carries two of the translation's numbered sections
  are merged, listed by hand in the script. Closes the gap the Aurelius
  Victor addition below left open. The built translation file is data. It
  stays out of git, like every other file under `data/translations/`. The
  data operation is recorded in docs/DATA_OPERATIONS.md.

### Aurelius Victor additions: dates entry and the record of the production steps
- `backend/author_dates.json`: era and date for the two works transmitted
  with Aurelius Victor, so the corpus browser shows them as Late Antique.
- `docs/DATA_OPERATIONS.md`: the planned steps for these works replaced by
  the record of what was run on the live site.

### Documentary texts, stage 3a: per-document metadata layer (no site change)
- `scripts/documents/extract_metadata.py` reads the stage 2 merged
  documentary corpus plus the raw EDH/EDR/I.Sicily/papyri.info EpiDoc
  files, and writes a SQLite database (`documents` + `display` tables,
  schema in the script's own docstring). For every document: licence
  and a link back to the source's own page (EDH's canonical domain and
  EDR's actual query parameter both corrected from what was assumed
  going in), the principal edition citation, EAGLE-vocabulary text
  type/object type/material translated to English, date range, place,
  languages, and a verse flag. The flag is set only for I.Sicily, the
  one source whose format marks a verse line structurally. Confirmed
  by checking directly against the full raw export.
  Separately, museum, inventory, dimensions, letter height,
  layout/hand notes, apparatus, commentary, translation, and image
  links. Every field is optional, and a missing one never drops a
  document. 257,428 documents written, matching the stage 2 merged
  total exactly.
- `data/documents/eagle_labels.csv`: an English label for 290 EAGLE
  Network vocabulary terms used across the corpus, built from EAGLE's
  own SKOS/RDF records where one exists, by hand for the roughly 70
  concepts EAGLE's own vocabulary carries no English label for at all,
  plus 8 corrections where EAGLE's own data mistags a German or
  Hungarian string as English.
- `tests/test_extract_metadata.py`: 31 tests against
  `tests/fixtures/epidoc/`, covering licence/source-link/citation
  extraction per source, the EAGLE term-to-English mapping, I.Sicily's
  translation and image links, that a document with no findable raw
  file still gets a row of its own, and (added after the PR's own
  automated review caught a duplicate-key bug) that
  `eagle_labels.csv` can never hold two rows for the same vocabulary
  term again.
- Follow-up: papyri.info/HGV tag `material` and document type as plain
  text with no EAGLE vocabulary link at all, so the first pass left
  them almost entirely unmapped. Added hand-built English mappings for
  all 75 distinct `material` values (63,856 documents: "Papyrus",
  "Ostrakon", "Pergament"/parchment, "Wachstafel"/wax tablet, and 72
  rarer terms) and the top 40 `text_type` keyword values by count
  ("Quittung"/receipt, "Vertrag"/contract, "Liste"/list, and 37 more),
  reusing the same `material`/`typeins` fallback the other three
  sources' own ref-less free text already used. Papyri's
  `material_label` coverage: 4.0% to 97.9%. `text_type_label`: 0.3% to
  81.8%.


### Records: scholarship sources installed, and the terms they are held on
- `docs/DATA_OPERATIONS.md` records the installation of the commentary
  catalogue, citation index, abbreviation table and service keys on the live
  site. `docs/DECISIONS.md` records what the Scholarship tab draws on and the
  licence rule for commentaries. No code change.

### De Viris Illustribus and Origo Gentis Romanae added to the Aurelius Victor corpus
- Two pseudonymous Latin prose works transmitted with the Aurelius Victor
  corpus, from The Latin Library (edition not stated):
  `pseudo_aurelius_victor.de_viris_illustribus.tess` (86 chapters, 519
  lines) and `pseudo_aurelius_victor.origo_gentis_romanae.tess` (23
  chapters plus an unnumbered preface, 126 lines). Neither work is by
  Aurelius Victor, and the authorship of both remains unknown.
  `scripts/corpus/latinlibrary_to_tess.py` gained two converters,
  `de_viris_illustribus` and `origo_gentis_romanae`, each following its
  source page's own chapter and section numbering (the first page marks
  sections with inline `<FONT size=2>` tags, the second with plain
  digits). Both keep the source transcription's own numbering gaps. The
  converter documents each one. Descriptions added to
  `data/text_descriptions.json`, provenance rows to
  `backend/text_sources.json`, and genre and era rows (Late Antique,
  prose, historiography) to `data/text_genres.csv`, matching the existing
  `aurelius_victor.*` entries. Both files pass
  `scripts/corpus/validate_tess.py`.

### Scholarship: the commentary credits list is cached
- `commentary_sources()` in `backend/scholarship.py` read and parsed every
  commentary file on each call, which takes seconds once the full catalogue
  (about 400 files) is installed. The rows are now kept until a commentary
  file is added, removed or rewritten, using the same change stamp that
  already governs the per-work commentary cache. Output unchanged. Test in
  `tests/test_scholarship.py`.

## 2026-10-07

### Connector: find_scholarship and get_commentary, behind TESSERAE_SCHOLARSHIP_TOOLS=1
- Two new MCP tools in `backend/blueprints/mcp_http.py`: `find_scholarship`
  (articles, chapters and books that cite a passage or a pair of passages,
  via the backend PR's `/api/scholarship`) and `get_commentary` (the
  public-domain commentators' notes at a span, via
  `/api/scholarship/commentary`). Both are defined in `TOOLS` unconditionally,
  so the connector-parity manifest and its tests stay internally consistent
  either way, but are hidden from `tools/list` and refused by `tools/call`
  ("Unknown tool") unless the environment carries
  `TESSERAE_SCHOLARSHIP_TOOLS=1`, checked per request. `backend/blueprints/
  mcp_manifest.py` gained the four `/api/scholarship*` route entries
  (two tool-covered, two site-only: the Sources credits list and the
  on-demand note translation, neither useful to an agent). No other tool's
  behaviour changed. Two new tests cover both flag states directly: both
  tools absent from `tools/list` and refused by `tools/call` with the
  flag unset, both listed and callable with it set to `1`.

### Documentary texts, stage 2: dedup, restoration tokens, formula candidates, lemmatizer gaps, places crosswalk, index layout (no site change)
- `scripts/documents/dedupe_sources.py` merges the 10,238 Trismegistos ids
  shared between EDH and EDR into one record each (recorded per-field rule:
  text by lower supplied share, date by narrower non-null range, findspot by
  a resolved place identifier first, then the longer named place), keeps
  both source ids and a provenance field, attaches EDH's Trismegistos/
  Pleiades place identifiers to every merged record regardless of which
  source's findspot text displays (93.78% of merged records now carry a
  resolved Pleiades id), flags (does not merge) the smaller cross-source
  overlaps with papyri.info and I.Sicily. 257,428 deduplicated records.
- `scripts/documents/restoration_tokens.py` maps character-level restoration
  to word tokens: a gap-only token is dropped (position kept on the next
  token), a token split by a gap becomes two excludable fragments, a token
  is marked restored when a strict majority of its characters were supplied.
  5.4% of all tokens touch a gap boundary; a quarter are whole supplied words.
- `scripts/documents/formula_stoplist.py` lists the top 300 words by document
  frequency per language with Latin/Greek formula and function words marked,
  for review (not finalized, and the candidate list itself is kept out of
  this public repository).
- `scripts/documents/lemmatizer_gaps.py` classifies Roman numerals (I V X L C
  D M letter runs), measures a 43,170-entry name-candidate list's coverage,
  and excludes gap fragments from the unresolved tally; combined unresolved
  share on a 200-docs-per-source rerun drops from 9.22% to 5.43%.
- `scripts/documents/places_crosswalk.py` builds a Trismegistos-place to
  Pleiades crosswalk from EDH's own geography file and the Pleiades dump's
  Trismegistos backlinks (both openly licensed); EDH's Pleiades coverage
  rises from 0.0% to 73.6%. EDR carries no place identifier anywhere in its
  raw export (confirmed over the full 115,591 files), so its coverage stays
  at 0.0%. A 30-case spot check of the 291 entries where EDH's own file and
  the Pleiades dump disagree confirms EDH as the more reliable source (right
  in 11 of 30 against 3 for the other side, the rest ambiguous or
  inconclusive).
- `scripts/documents/index_layout.py` prototypes and counts a `.tess`-format
  file layout (one index line per short document, grouped by source, region,
  and (for any bucket over 10,000 documents) century of date; one file per
  long document, line by line): 39,111 files, 1,222,573 index lines for the
  full corpus, 0 lines failing the `.tess` format regex. Found and fixed at
  the source a converter bug that had left raw newline/tab whitespace inside
  7,751 documents' text (`epidoc_convert.py`'s text/tail handling now
  collapses whitespace; all four converted sources and the merged corpus
  were regenerated).
- Added `ijson` to `requirements.txt` (streaming JSON parsing; a naive
  `json.load` of the Pleiades dump measured 16.3GB peak memory).
- `data/documents/formula_words_la.txt` and `formula_words_grc.txt`: a
  soft-penalty (not a hard stoplist) formula-word list for documentary
  matching, built from the reviewed candidate list plus three Latin words
  added by hand (solvit, fronte, pedes); excludes personal names and
  numerals by design.
- No data from any source is in this repository. Nothing in this change
  touches the live site, the search index, or the database.

### Scholarship: a secondary-scholarship backend, no UI yet
- `backend/scholarship.py` asks the open scholarly metadata services
  (OpenAlex, then Crossref), Unpaywall for a legal open-access copy, and
  Semantic Scholar/CORE full text, for articles, chapters and books that
  cite a passage or a pair of passages, ranked by whether a piece names the
  work and the exact locus; it also reads the site's own public-domain
  commentaries (`data/commentaries/`) and, where one has been built, an
  offline citation index (`data/citation_index/citations.db`, not shipped
  here). `backend/citations/` is a citation-grammar extractor for ancient
  texts ("Aen. 1.1", "Verg. A. I 1"), reimplemented from Matteo Romanello's
  CitationParser rules; it degrades to finding nothing without its
  abbreviation table (`data/citations/abbreviations.json`, GPL-3.0,
  intentionally not committed). `backend/scripture.py` gives scripture one
  citation key across Hebrew, Greek, Coptic and English Bible versions, so
  a commentary on a verse serves every version. New route
  `GET /api/scholarship` (plus `/commentary`, `/sources`, `/translate`),
  registered in `backend/app.py`; no existing route changed. Keys are
  environment variables only (`S2_API_KEY`, `CORE_API_KEY`,
  `TESSERAE_CONTACT_EMAIL`, `GOOGLE_BOOKS_KEY`); nothing hard-coded beyond
  the existing contact default. `/scholarship/translate` only ever
  translates a note the site already holds at the given work and ref
  (checked word for word against what `commentary_at()` returns), never
  arbitrary submitted text. No UI: the Reader tab and the connector tools
  are separate PRs, both behind their own switch.
### Scholarship tab in the Reader, behind ?scholarship=1
- A fifth Reader panel tab, "Scholarship" (commentators, articles and
  books on the selected lines), added to `ResultsPanel.jsx` beside
  Similar, Parallels, Translation and Reuse. Hidden unless the address
  carries `?scholarship=1`, which then remembers the setting in
  `sessionStorage` for the rest of the visit, the same pattern the names
  grouping used behind `?names=1`. With the flag off the panel is byte-for
  -byte the same four tabs as before. `ScholarshipTab.jsx` calls
  `GET /api/scholarship` (added in the backend PR) and needs no other change to the existing
  Similar/Parallels/Translation/Reuse tabs. The cross-link that lets a
  Similar Passages or Verbal Parallels row set a second passage for a
  "scholarship on both" lookup was left out of this change to avoid
  touching those tabs' own rendering; a later change can add it.
- `data/commentaries/`: Servius on the Aeneid, Eclogues and Georgics
  (14,205 notes; Thilo-Hagen text via the Perseus Digital Library's
  open-source TEI, CC BY-SA 3.0 US), credited in
  `data/commentaries/README.md`. A much larger commentary
  catalogue exists (Perseus's other authors, Sefaria, Matthew Henry, several
  scanned English literary editions) but was not brought into the repository;
  the README explains how to add more, since the commentary loader reads
  every file in the directory by its work id regardless of who installed it.

### Documentary texts, stage 1: an EpiDoc converter, no site change
- `scripts/documents/epidoc_convert.py` converts EpiDoc TEI-XML (the Heidelberg
  and Roma epigraphic databases, I.Sicily, papyri.info's DDbDP and HGV
  metadata) into one normalized JSON record per document: id, Trismegistos
  and source-local ids, language(s), date range, findspot with a Pleiades id
  where the source gives one, and a diplomatic/expanded/plain reading per
  line with which characters were supplied by an editor flagged. Handles
  `<choice>` (keeps the regularized reading), `<expan>`/`<abbr>`/`<ex>`,
  `<supplied>`, `<gap>`, and line breaks across a word boundary
  (`<lb break="no">`). Tests in `tests/test_epidoc_convert.py` run against
  17 small real EpiDoc samples in `tests/fixtures/epidoc/` (credited in that
  folder's README). No data from any source is in this repository: raw
  downloads and converted output live outside it, documented in a local
  `SOURCES.md`, per the open licences each source carries (CC BY-SA 4.0,
  CC BY 4.0, CC BY 3.0). Nothing in this change touches the live site, the
  search index, or the database.

### Help: corrections from a claim-by-claim audit
- Sixteen statements corrected against the code and the live site: stoplist
  sizes, the rare-vocabulary threshold (about one in eight works, not a fixed
  100), the quotation channel (every language, not Coptic only), the Max Results
  default (all results, not 5,000), the Latin qualifier on the 92 percent figure
  and its date, one consistent Arabic count (149 texts), Arabic pairs described as
  opening with Arabic, the cross-language setting's real name (Min Matches), four
  Greek-Latin channels not two, the Knauer benchmark (94 percent found somewhere
  in the ranking), and what the AI connector returns (a link, not charts).

### Help: Fusion page names every served language
- The Fusion page's note on examples now lists Hebrew, Persian and Urdu beside
  Greek, English and Coptic, and says correctly which channels Persian and Urdu
  run (nine: eight of the eleven plus refrain and rhyme) and that Greek has syntax
  data for about half its texts.

### Help: section blocks reordered to match the sidebar
- In HelpPage.jsx the content block for each section sat in an order
  unrelated to the sidebar's `sections` array, making the file hard to
  edit (2026-10-07 Help audit, item 7). Blocks moved, nothing else
  changed: reader-visible output is identical. Verified mechanically
  (same ids, each block byte-identical by SHA-256, code outside the
  blocks unchanged, new order equals the sidebar order).

### Help: one colour for the card bars
- The cards in Help carried thirteen different left-bar colours that meant
  nothing to a reader. They now share one light gray bar.

### Help: readable headings, one style per level, tidier contents
- Sidebar group labels are bold and dark with a rule above each group, and the
  entries sit indented under them. The labels had been smaller and lighter than
  the entries. This restores the fix approved on 2026-09-06, which was made on a
  branch that never merged.
- One style per level: every section title (24px bold, ruled), every subsection
  (18px semibold, above the 16px body; five competing styles before), every box
  label (small bold capitals in the box's colour).
- Boxes follow one colour rule: amber for cautions, blue for worked examples,
  gray for reference. Ten boxes in other colours were brought into it.
- Titles match the sidebar ("The Types of Search", "Repository", "Languages
  overview"). The cross-language card in The Types of Search links to the full
  page instead of repeating it. Understanding Results explains the "in N works"
  badge, the Formulas setting and the refrain and rhyme colours.

### Names rarity per script; how names are found, documented
- "Same people and places" counts a name's rarity within its script group, so
  extending the names index to Hebrew, Coptic, Persian and Urdu leaves Latin,
  Greek and English results unchanged. The builder writes one total per group
  and the reader uses the selected passage's.
- docs/DECISIONS.md and Help describe how names are found in each language.

### Sources page credits every Persian and Urdu text
- `backend/text_sources.json` had no entries for any of the 28 Persian or
  18 Urdu texts, so the Sources page credited nothing for either language.
  Added one entry per work (28 + 18): the Chronological Persian Poetry
  Dataset (CC BY-SA 4.0, built on Ganjoor) for 21 Persian works, the Iqbal
  Demystified Dataset for 11 Iqbal works across both languages (no LICENSE
  file, served as is per the 2026-09-03 decision), and Urdu Wikisource
  (CC BY-SA 4.0) for the other 14 Urdu works, Ghalib and Mir among them.
  Every source URL checked (`curl -sI`) before adding it.
- `scripts/corpus/verify_text_coverage.py -l fa --all` and `-l ur --all` now
  report `sources ok` for all 46 texts.

### "Same people and places" extended to Hebrew, Coptic, Persian and Urdu
- `scripts/corpus/build_window_names.py` (behind Similar Passages' "Same
  people and places" group) now marks names in four more languages, each
  from its own existing source rather than a new tagger run: Hebrew from the
  BHSA `nmpr` table already in `data/lemma_tables/hebrew_pos.json`; Coptic
  from `data/inverted_index/syntax_coptic.db`'s hand-curated UD tags, kept
  where a form is tagged PROPN at least 85% of the time and seen twice;
  Persian and Urdu from the Stanza tags already cached per line in
  `cache/lemmas/{fa,ur}/`, same 85%/3-occurrence purity rule, unioned with a
  short hand-built lexicon (Quranic/biblical figures, Persian and Urdu
  ghazal's stock beloved names, Karbala names for Urdu) and, for Urdu only,
  minus a hand stoplist of stock ghazal nature-images (wine, a ruby, dew, a
  leaf, a tulip, stars, eyelashes...) that the tagger treats almost as
  consistently as a real name. Latin, Greek and English are unchanged,
  confirmed byte-for-byte identical against the live index. Arabic stays
  held (Stanza finds no proper nouns at all in its 132-line corpus).
- Unit tests in `tests/test_build_window_names_other_scripts.py` cover the
  new per-language logic with toy fixtures, including an end-to-end
  `main()` run and the Urdu stoplist/lexicon precedence.

### Similarity Map includes Persian and Urdu
- `scripts/build_connections_map.py` and the map page's language list now include
  Persian and Urdu, served since today; the map is rebuilt on production with them.

### Quotation rows show their words; Tessa out of the way; safer passage rename
- Quotation-only results now list the words of the quoted run. They had no
  matched words once the scorer's markers were dropped, so the corpus chart
  called "jan-e man o jan-e shoma" (Hafez, quoted by Iqbal) a one-word parallel.
- The corpus chart's word filter keeps words with combining marks or the
  zero-width joiner, which Persian and Urdu words carry.
- Closed, Tessa is a small round button, and its x tucks it into a slim tab on
  the right edge, remembered in the browser. The two-line pill covered the
  corner of every page.
- `scripts/corpus/rename_work_in_passage_index.py` updates window_texts.db on a
  copy and swaps it in, since the live file is held open by the web workers.

### Persian and Urdu: refrain and rhyme across the pair; stoplists listed
- The Persian against Urdu search matches two poems that share refrain and
  rhyme in the shared letter forms (`backend/poetics.find_cross_form_matches`),
  as the single-language search does, excluding refrains of function words.
  Ten poem pairs across the two corpora, among them Hafez and Ghalib on "dost".
  Result cards show the refrain (docs/DECISIONS.md).
- The Persian and Urdu function-word stoplists, already used in matching, are
  listed on the Help page's Stoplists section.
- Similar Passages: an "In other languages" row under the list, one button per
  language with few results in it, opening that language's five best matches,
  for every language alike (docs/DECISIONS.md).

### Iqbal's diwan renamed into his other Persian works
- The Persian divan filed separately as `iqbal_lahori.diwan` (Ganjoor's Iqbal
  collection) is renamed `iqbal.diwan`, joining the seven other Persian-titled
  works already filed under `iqbal`. The two filings split one poet's charts
  and lists in two; the rename merges them under one author key.
  `backend/author_dates.json`, `client/src/utils/eras.js`,
  `data/poetics/form_signatures_fa.json`, `data/text_descriptions.json` and
  `data/text_genres.csv` updated; `data/poetics/ganjoor_iqbal_lahori.diwan.json`
  moved to `ganjoor_iqbal.diwan.json` with its ref ids rewritten. A new
  production script, `scripts/corpus/rename_work.py`, does the equivalent
  rename everywhere a work's name is held outside git (the `.tess` file and
  its line tags, the inverted index, the lemma cache, the passage index, the
  embeddings): dry run by default, `--apply` to act, every file backed up
  first. Production run (the `.tess`, the index, the caches) is a follow-up
  data operation, not part of this pull request.

### Help brought up to date; connector names Persian and Urdu
- Help: Persian and Urdu in the language lists; Arabic shown as indexed but not
  yet open, with its page left out of the menu until the site serves it; the
  Cross-Language page covers all seven open pairs; the Urdu page describes the
  eighteen texts now held; corpus, passage and parse counts match the live site
  (one figure per fact); the Reader section describes the two Similar Passages
  groups, opening a result at its passage with a way back, and the possible-echo
  rule; the English corpus is described correctly (the King James Bible, not a
  modern translation); the AI setup text lists eleven signals and the Persian
  and Urdu codes.
- Connector: tool descriptions name Persian (fa), Urdu (ur) and the fa-ur pair,
  and Theme Search is described as covering every served language.

### Corpus chart counts every work, not the first 500 lines
- Line search now returns `by_work_all`, the number of co-occurring lines in
  every work (a work held whole and in books counted once), taken from the
  index lines it already gathers, and `lines_all`, their total.
- The search results' "Across the corpus" chart (timeline, era, work) draws
  from those counts. It had drawn from the first 500 lines in index order, so
  for a common pair such as the Persian refrain "man ast" (4,759 lines in 25
  works) it showed two or three poets and left out Hafez and Iqbal, the poets
  being compared. Clicking an author whose lines were not among the 500 loaded
  fetches that author's own lines, and the caption gives the true total.

### The site remembers your language
- The search page and the Reader open in the language chosen last, kept in the
  browser's own storage (no account, nothing sent to the server). "Open in" at
  the end of the language tabs fixes a start language instead, for a reader who
  visits other languages but always starts in one. A link that names a language
  or a work still opens there. Help describes it under Languages.

### Reuse tab: Greek highlights, fewer empty "possible echoes"; Persian corpus chart
- Greek reuse lines now highlight their shared words. The Greek text stores
  accents as separate marks after their letters, and the word-edge test treated
  a mark as a non-letter, so a word ending in one never matched.
- A possible echo (one shared rare word-triple) needs a word-triple overlap of
  at least 0.002 with the other passage to be listed or counted in the gutter.
  This drops matches buried in long prose paragraphs, such as Argonautica 1.2
  beside a paragraph of Galen on the stomach (docs/DECISIONS.md).
- The search results' "Across the corpus" chart opens on the first parallel
  with two or more shared words, and the menu marks one-word rows. Persian and
  Urdu lists lead with one-word refrain matches, so the chart had opened empty.
- The Reuse tab and Help no longer say Latin only.

### Test fix: corpus picker race test reads the hook's author field
- `useCorpus.race.test.jsx` read `authors[0].name`, the API's field, where the
  hook hands out `author`; it failed on main for that reason alone. The hook is
  unchanged.

### Reader: a Similar or Verbal Parallels result opens at its passage, with a way back
- Opening a result in another work used to land at that work's first line and
  leave no way back but the browser. It now opens at the passage, selected, under
  a banner naming the passage left ("Opened from Quintus Curtius, Histories
  3.20") with a "back to" link that returns to that passage. The browser's
  Back button also returns to the line left instead of the top of the work.
- The arrival selection applies once, so drawing more lines while scrolling no
  longer reselects it over a line the reader has since clicked.

### Text removal finds every lemma cache file
- `scripts/corpus/remove_restricted_text.py` matched only `<work>.json` in the
  lemma cache and missed the content-hashed `<work>-<hash>.json` the cache also
  writes, for a work without book files. Found on its first run against real
  data, the duplicate Augustine fragment, where the hashed copy was removed by
  hand. A licence ending requires every copy deleted, so the finder now strips
  the hash before matching; the test covers both names.

### Duplicate Augustine fragment retired
- `texts/la/unknown.corpus_scriptorum_ecclesiasticorum_latin.tess`, a
  20-line excerpt listed as "Unknown", is chapters 32 to 46 of Augustine's
  De natura et gratia from the CSEL edition (volume 60), a work the corpus
  already holds whole. Its file, genre row, description, provenance and
  credit entries are removed; the index, passage windows, vectors and lemma
  cache are cleared on production (docs/DATA_OPERATIONS.md, 2026-10-07).

### Reader type
- The Reader's Gentium is served from the site itself (SIL's Gentium Book
  7.000, compressed to WOFF2 with its data unchanged, licence in
  `client/public/fonts/gentium-book/OFL.txt`). Google's copy lacked the
  free-standing combining accents the corpus stores, so grave accents drew
  detached from their vowels; the diagnosis is John James's (#624). Each
  style is about 360 KB, fetched only by pages that use it and shown with
  `font-display: swap`, so text appears at once in the fallback.

### Coverage gaps closed
- A work can carry its own date in `backend/author_dates.json`
  (`author.work`), which wins over its author's; dates added for 30
  anonymous Latin works (Carolingian poems, pilgrim itineraries) and two
  anonymous Greek geographies, which the browser showed as undated.
- Six Latin works gain genre rows; the Paschasius Radbertus book file
  had old-style line endings (carriage returns only) and is converted.
- The Sources page lists the eleven works whose source is not yet traced,
  marked "Source to be confirmed".
- The coverage checker no longer expects texts under ten lines in the
  connection map.
### Similar Passages: two groups by default
- The Reader's Similar tab now opens with "Same people and places" above
  "Same kind of scene" for every reader (trialled behind ?names=1 earlier
  today; ?names=0 shows the single list for comparison). The name index's
  builder is `scripts/corpus/build_window_names.py`, run after any change to
  the passage index.

### Similar Passages: same people and places (trial, behind a switch)
- With `?names=1` on a Reader address, the Similar tab shows two groups:
  passages in other works that share rare proper names with the selection
  (ranked by scene similarity and the names' rarity, each card naming the
  shared names, commentaries on a work set aside), then the usual
  same-kind-of-scene results without those passages. `/passages/similar`
  gains a `same_names` field when asked with `same_names=1`; without it the
  response is unchanged. Reads `data/passage_index/window_names.db`.

### Rare word-pair tables
- The rebuild counts bigrams as it reads them instead of holding every
  occurrence in one list, which grew past the 12 GB cap for Greek; with the
  lemma cache unused the English table comes out identical. It now reads
  each text's units from the lemma cache, the units the search itself uses,
  falling back to processing the file: ten times faster, and the English
  table differs from a fresh processing run by 0.3 percent of occurrences.

## 2026-10-06

- Vegio's Supplementum (`maffeo_veggio.supplementum`): line numbers made
  sequential within each book. The file carried numbers with their trailing
  zero lost (1.10 written 1.1, 1.100 written 1.10), so 16 references repeated.

### Corpus
- The text filed as Polignac, "Imitatio", is Maffeo Vegio's Aeneid
  supplement (book 13, opening "Turnus ut extremo devictus Marte profudit"),
  a second edition beside `maffeo_veggio.aeneid`. Renamed to
  `maffeo_veggio.supplementum` with line tags `vegg. supp.`; credits, genre
  and description follow. The index, passage windows and vectors are moved
  by the data operation recorded in docs/DATA_OPERATIONS.md.

### Sources page
- 297 works that had no entry on the Sources page are credited (166 Greek,
  99 Latin, 32 English), each with its digital source and, where known, the
  print edition, traced from the import records; credited to "Tesserae
  Project". Nine works remain untraced.

### Text descriptions
- About-this-text descriptions for Erchempert's verse martyrology,
  Callimachus' Iambi and Philo's Allegories of the Laws, the three works the
  coverage checker found without one.
### Corpus browser
- Dates and eras for authors the browser showed as undated: pseudo-Caesar,
  Censorinus, Germanicus, Grattius, Obsequens, Solinus, Vegetius, Francis
  Glass and the Confucius Sinarum Philosophus; the Septuagint books (filed
  under the key "septuagint") now show the Hellenistic date their entry
  already carried.

### Menus
- Every menu that lists names (Reader author, work and book; Search work and
  text; Line Search author and work; Cross-language work and section) opens
  as a full list on click and also narrows as you type: names starting with
  the typed letters first, then names containing them, ignoring case and
  accents (shared `SearchableSelect` component; phones keep the native menu).

### Reader: Similar Passages for a selection
- A Reader selection is matched to the passage window that covers it by
  every reference coordinate, within the book being read. It compared only
  the last two numbers and searched every book, so in works cited
  book.chapter.section (Curtius, Livy, Ammianus and others) a selection
  could get another book's window: Curtius 3.1.1-4 showed Similar Passages
  for 10.1.1-12. The same match feeds the fusion search's context channel
  and the connector's theme_pair_lift.

### Theme Search
- 19,978 more Persian, Urdu and Arabic passage windows in the index (Urdu
  coverage grows from 2,150 windows to 14,759); Arabic is held out of results
  (data operation recorded in docs/DATA_OPERATIONS.md).
- Arabic passage windows are held out of Theme Search and Similar Passages
  until a reader has graded Arabic (`held_languages()` in
  backend/passage_index.py; TESSERAE_HELD_LANGUAGES overrides; a server that
  serves Arabic through TESSERAE_LANGUAGES, the preview, still shows them).
  The windows stay indexed, so opening Arabic needs no rebuild.

### Semantic channel
- Semantic vectors now exist for every Latin, Greek and English work, so the
  semantic channel runs in every comparison. Before, 443 Latin works, 284 Greek
  and all 41 English had none and the channel silently returned nothing for them;
  31 older vector files with the wrong number of rows were re-encoded and
  replaced (data operation recorded in docs/DATA_OPERATIONS.md).

### Persian and Urdu search (from the first expert review)
- The refrain-and-rhyme channel returns one result per pair of poems, the
  opening-line pair, with the poems' other refrain lines listed on the
  result card. Before, every line pair of the two poems was a separate
  result, so a ranking of 200 held a handful of poem pairs repeated.
- A shared refrain and rhyme is weighed by how many poems in the whole
  corpus of the language carry it (scripts/build_form_signatures.py writes
  data/poetics/form_signatures_<lang>.json; the result card shows "form in
  N poems"). Before, rarity was measured only within the two texts.
- Cross-language results carry the formula count (how many works share the
  result's wording), looked up in each side's own language tables, so the
  "in N works" badge and the hide control work for Persian against Urdu.
### Translations
- Quintus Curtius, History of Alexander (books 3-10): J. C. Rolfe's 1946 Loeb
  translation, public domain in the United States, aligned section by section
  (96.5% of sections exact, four chapters whole) for the Reader and the
  translation shown beside search results (`scripts/translations/align_curtius.py`;
  the data operation is recorded in docs/DATA_OPERATIONS.md).

### Search and interface (collaborators' changes)
- The main search results can be sent a page at a time: with a page_size the
  search stores its full ranked list for six hours and returns the first page
  with a result id, and further pages, sorting, filtering and the export are
  served from that stored list without searching again. Without page_size the
  response is as before, so the connector and scripts are unchanged (#614).
- Pagination behaves the same way across the search results and the data
  views (#615, rebased onto main after #614).
- The admin request listing is paginated, filtered and sorted on the server,
  with every filter and sort value checked against a fixed list (#610).

- Each fused search result carries channel_token_attrs: for every channel
  that matched the pair, the word positions it matched on each side, so a
  display can mark lexical, sound and other matches differently without
  searching again. Results computed before this change and served from the
  results cache carry the field empty until the search is run again (#618,
  a collaborator's change).

### Connector
- The installed (stdio) connector gains the seven tools the web connector
  already had: compare_texts, theme_search, get_passage, similar_passages,
  theme_compare, theme_pair_lift and describe_text (#619).

## 2026-10-05

### Admin and corpus
- The admin user listing fetches every user's roles in one query where it
  made one query per user (#609, a collaborator's change).
- The Text Credits page's parsed metadata is cached between requests and
  reread only when the file's modification time or size changes (#612, a
  collaborator's change).

### Data operations
- 2026-10-05 06:18 to 06:20 EDT: the Persian, Urdu and Arabic texts, inverted
  indexes, lemma caches, bigram and frequency tables and line embeddings
  copied into production from the development checkout, unserved: the
  languages endpoint is unchanged until TESSERAE_LANGUAGES names them.
  Record in docs/DATA_OPERATIONS.md.


## 2026-10-04

### Languages
- The search engine's hook points for Persian, Urdu and Arabic, ported from
  the development branch onto the current code: the per-language stoplist
  dispatch in the matcher, the sound channel's gate and cap for Arabic
  script, the form channel (refrain and rhyme for ghazals, default weight 0,
  enabled by the persian_ghazal profile), the Arabic root rarity in the
  scorer, the per-search e5 floor in the semantic channel, the cross-script
  dictionary channel and inflected-form line search, the rare-words list
  rules, the hemistich marks in the text processor, and the passage index
  and Theme Search paths for the three languages. The three languages
  register, and join the corpus list, only when TESSERAE_LANGUAGES names
  them, so production carries the code and serves nothing new. Tests: the
  six ported suites pass, two assumptions in them updated to main's current
  constants (the quotation weight, twelve channels).

### Interface
- The pages know Persian, Urdu and Arabic: tabs in Browse Corpus and the
  Rare Words Explorer, era lists for the three, right-to-left text and the
  Arabic-script folding used to highlight matches, the refrain, rhyme and
  meter badges on a result pair, inflected-form hints in Line Search, the
  Arabic-script font in PDF exports, dictionary links for the three, and
  Downloads entries. Only the demo branch's language-related changes were
  taken; main's own citations, help text, sample searches and era table
  stand. Nothing shows until a server serves one of the languages.

### Search
- The results page no longer downloads every parallel to show one page of
  them. A parallel search now asks for its page size; the server still runs
  the whole search exactly as before, keeps the finished list on disk for
  six hours (`tmp/search_results/`, at most 1 GB, oldest removed first) and
  sends the first page with an id. Later pages, the Sort menu and the chart's
  bar filter are requests to `GET /api/search-results/<id>`, which filters
  and sorts the whole list before cutting the page. The chart counts come
  from the server, CSV/PDF export fetches the full list when clicked, and the
  "Across the corpus" picker lists the parallels on the current page. On a
  1,456-row lemma search the final response fell from 3.8 MB to 0.1 MB.
  Search time is unchanged. Requests without `page_size` (connector, agents,
  scripts) get the same full response as before.

### Tessa
- "Are you still working?", "is it done?" and the like, asked after a
  comparison that outlasted her wait, are now answered about that
  comparison: the two texts come from the reader's earlier turn (with any
  shared book number), the finished run is read from the cache at once,
  and an unfinished one is reported as still running. Before, a question
  that named no text got a stock answer about the tool.

### Corpus
- `texts/grc/aelius_herodianus.on_enclitics.tess` carried CTS-URN line tags
  on all 26 lines, the same fault #578 fixed in 21 Septuagint files. The
  tags are now the plain form every other Greek file uses, with the line
  text unchanged. The stored references derived from the file are rebuilt
  in a data operation after this merges.
- Lemma tables, poetics data and a font added for Arabic, Persian and Urdu:
  three surface-lemma tables, ten poetics data files, and the Arabic-script
  font `NotoNaskhArabic-Variable.ttf`, all new files. Metadata entries for
  the 194 works in these languages were added to `data/text_descriptions.json`,
  `data/text_genres.csv` and `backend/author_dates.json`, leaving every
  existing entry in those files unchanged. The text files themselves are not
  in the repository. Nothing is served yet: no language handler is
  registered for `ar`, `fa` or `ur`, so none of the three appears in the
  corpus list, Browse Corpus, Theme Search or downloads.
- The per-language modules for Arabic, Persian and Urdu (tokenizers,
  normalizers, stoplists, the shared Perso-Arabic comparison form and the
  poetics/form-matching module) are now in the repository as new files
  under `backend/arabic/`, `backend/persian/`, `backend/urdu/`,
  `backend/perso_arabic.py`, `backend/poetics.py`,
  `backend/served_languages.py` and `backend/surface_lemmas.py`, each with
  its own `register()` function in the same pattern as Hebrew and Coptic.
  Registered by nothing: no file on main calls `register()` for these three
  languages, so they serve nothing yet and the corpus list, Browse Corpus,
  Theme Search and downloads are unchanged. The hook points that will call
  them, add the `form` fusion channel and apply the curated stoplists are a
  later pull request.

### Data operations
- 2026-10-04 12:45 to 12:51 EDT: the Herodian On Enclitics line tags
  followed into the Greek index (one file replaced, `lemma_doc_freq`
  rebuilt, backup kept), the passage index and the map caches; no URN
  reference remains anywhere. Record in docs/DATA_OPERATIONS.md.
- 2026-10-04 08:12 to 08:18 EDT: 175 more passage windows received their
  new description and vector in the live index (510,759 of 510,839 now
  carry the re-described text, 80 keep the August text); word index
  rebuilt. Record in docs/DATA_OPERATIONS.md.

## 2026-10-03

### Blurbs
- 1,559 of the 1,649 work descriptions rewritten for readability: three to
  nine sentences of at most 40 words, no list over four items, no Latin or
  Greek quoted except a title, each Latin or Greek title glossed in English
  at its first mention (199 glosses, every one checked, 8 corrected or
  removed), and the sentence explaining a title or a work's background
  restored where the complete-text rewrite had dropped it. Across the
  changed descriptions the longest sentence fell from a median of 55 words
  to 27. 90 descriptions keep their text; two more were edited by hand.

### Search
- The semantic channel computes similarity in blocks of 512 source rows
  against pre-normalised vectors, never the whole matrix. A pair of 9,502
  by 157,780 lines (two Persian diwans, all results) built a 6 GB table
  twice over and was killed at a 20 GB memory cap three times in an hour on
  the demo server; the same code ran on the live site. The pairs returned
  are the same as before, in the same order (test).

### Jobs
- A GPU job on the campus cluster can return its result file: `PUT
  /api/jobs/upload/<job>/<name>` with the job's token in `X-Job-Token`
  stores the body under `data/job_uploads/<job>/` and answers with the size
  and SHA-256. The token is a file the maintainer writes before submitting
  the job (`scripts/jobs/new_upload_token.py`), compared in constant time;
  names are plain tokens, the body streams to disk, and one upload is
  capped at 512 MB so a large result goes in parts. Until now the cluster
  could fetch our inputs but return only log lines.

### Tessa
- Two more reading rules: "suggests", "suggesting", "reinforcing the idea"
  and "supports a reading" count as hedges like "likely" and "may", and
  authors are spelled as the site spells them (Vergil, never Virgil).
- "compare Aeneid 1 and Silius Italicus Punica 1" now compares the two first
  books. The author's name resolved first, to the whole Punica, and the
  two-text limit stopped the reading before "Punica 1" could narrow it, so
  Tessa ran one book against seventeen and reported the comparison still
  running. A later, narrower mention of a text now replaces the whole-work
  hit, and every capitalised name in the question is read before the limit
  applies.

### Help
- "How the system is built" says how the server reaches the two BullsAI
  parts: the gateway with a project key that carries a daily allowance, the
  compute with a service account that lets the server start GPU jobs on its
  own, since a person's sign-in expires after a few hours. Both boxes in the
  diagram carry an access line. No credential appears anywhere in the page
  or the code.

### Browse Corpus and Reader
- The button that opens a work's description now reads "About this text"
  in both places (it read "About", which said too little, especially in the
  Reader's header). The description itself is set at a reading width of
  about 65 characters with a looser line height, in a slightly larger type
  in Browse Corpus, where it had run the full width of the page as a slab
  of 300-character lines. The "Theme Search" badge on a covered work, a
  plain label until now, opens Theme Search with that language chosen, and
  the Theme Search page takes the language from such a link whether or not
  a query comes with it.

### Corpus
- Fixed 208,992 breathing and accent marks in 774 Greek files that were
  stored before the Greek vowel, or rho, they belong to (stored as
  ` ̔Ηροδότου`, should read `Ἡροδότου`), the result of a conversion
  convention that wrote the mark to the left of a letter. 207,362 of these
  sat before a capital, 1,630 before a lowercase word-initial vowel at a
  line start or after a space, the same fault (Strabo: marks before "ετι"
  for "ἔτι"). `scripts/corpus/fix_greek_capital_marks.py` moves each run of
  marks onto its letter and composes the precomposed form with NFC. A
  breathing or accent only ever belongs on a vowel, or a rough breathing on
  rho, so the fix is restricted to those letters: a mark before any other
  consonant, capital or lowercase, is left exactly as stored. Achilles
  Tatius 2.11.3 is the case that set this restriction: ` ̓μέθυστος` is a
  damaged ἀμέθυστος missing its alpha, and an earlier, wider version of
  this fix moved the smooth breathing onto the following mu, producing the
  nonsense `μ̓έθυστος`. The restriction leaves 97 capital-consonant and
  1,074 lowercase-consonant cases untouched, on top of about 130 further
  cases where an accent or breathing sits on a consonant mid-word, a space
  with no letter following, or a non-Greek character. All of these, 1,347
  cases in 133 files, are listed in
  `data/proposals/greek_stray_marks_2026-10-03.csv` for manual correction
  against an edition. This pull request does not change them. A sample of
  twenty affected lines, checked against the production tokenizer, showed
  the surface token wrong in all twenty cases (breaking exact-match and
  display) and the lemma wrong in one of twenty, where the word fell
  through the lookup table to the neural fallback. The Greek lemma caches,
  the Greek search index, and the stored passage wording for the changed
  files are rebuilt in a data operation after this merges (the maintainer
  runs it).

### Downloads
- The licence box states the current terms: open digital editions named
  on the Sources page, the Hebrew Bible text under CC BY-SA 4.0, translations
  public domain or non-commercial with attribution, and the derived tables'
  terms (BHSA CC BY-NC, Koine CC BY-NC-SA, GLAUx CC BY-SA, MQDQ CC BY-NC-ND).
  It had named PHI Latin Texts, which the corpus does not hold.

### Tessa
- When reading results she reports the engine's commonness figures as what
  the data says and no longer writes that a parallel "likely" reflects
  convention or allusion; anything beyond the figures goes in a sentence
  beginning "As background".
- Her health check of the campus model service allows eight seconds and
  keeps her available for three minutes after a good answer, so one slow
  reply under load no longer turns every question into "the assistant is
  not running just now" for the next twenty seconds.

### Data operations
- 2026-10-03 23:30 to 23:35 EDT: the passage descriptions behind Theme
  Search and Similar Passages replaced by the whole-corpus re-description
  (GLM 5.3 Flash; 510,584 of 510,839 windows), with their vectors and the
  word index, after retrieval measured level or slightly better (precision
  at ten 0.381 to 0.403). Record in docs/DATA_OPERATIONS.md.
- 2026-10-03 10:23 to 11:30 EDT: full Greek rebuild after #590 (lemma caches,
  index with `lemma_doc_freq`, bigram and frequency tables) and the stored
  wording of 21,395 passage windows refreshed for the 459 changed works.
  Scan afterwards: 0 misplaced marks remain in 1,268 files. Record in
  docs/DATA_OPERATIONS.md.

## 2026-10-02

### Tessa
- Every pair Tessa reads now carries corpus-wide figures on its shared
  words (in how many of the language's texts each occurs: rare, uncommon or
  common) and on how many works the pairing recurs in, so a verdict of convention or allusion rests
  on the data in front of her.
- When Tessa reads results she treats Latin u/v and i/j as one letter (arua
  and arva are the same word, never a spelling difference), and she may call
  a parallel convention or shared stock only when a fact in front of her
  shows it, in place of "appears to reflect" with nothing behind it.
- Tessa reports "running the comparison of X with Y" before she asks the
  search for it; for a small pair the comparison computes inside that call
  and the panel had shown "reading your question" for forty seconds.
- "Compare book 1 of each" scopes the comparison to the two books; the
  whole works had been compared, a run of many minutes. When a comparison
  outlasts her wait she now says it is still running and points at the
  results page, where the same run appears when it finishes, in place of
  the stock sentence that the corpus holds both texts.

### Data operations
- Septuagint retag (#578): lemma caches and index rows for 21 files,
  stored references in the passage index and the map caches rewritten
  (run 10:24 to 10:30 EDT). Backups `grc_index.db.bak-lxxrefs-20261002-1024`
  and `*.bak-lxxrefs-20261002-102838`. Record in docs/DATA_OPERATIONS.md.

### Texts
- The 21 Septuagint files that still carried CTS-URN line tags
  (`<septuaginta.tlg001 urn:cts:greekLit:tlg0527.tlg001.1st1K-grc1.1.1>`) are
  retagged to the plain form the other 34 use (`<septuaginta.genesis 1.1>`),
  13,729 lines; the stored references in the passage index and the
  connections-map caches follow through
  `scripts/corpus/retag_septuagint_refs.py`, and the search index rows and
  lemma caches are rebuilt for the 21 files (#564, data operation recorded
  in docs/DATA_OPERATIONS.md).
- The 55 Septuagint files show readers' book names, the Greek book's
  conventional English name with the Hebrew Bible's name in brackets where
  the two differ: "1 Kingdoms (1 Samuel)", "3 Kingdoms (1 Kings)", "Judges",
  "3 Maccabees", "Lamentations", "Daniel (Theodotion)"; the author shows as
  "Septuagint". They had shown transliterated file names (Basileion G,
  Kritai, Machabaeorum G) (#564, display overrides in
  `backend/text_metadata_overrides.json`).

### Corpus
- Per-text blurbs, second pass: 621 of the 894 works held back by the first
  check (#539) now have a blurb in `data/text_descriptions.json` (Greek 375,
  Latin 240, English 6), written by GLM 5.3 Flash from an 80-line opening
  and checked for contradictions by Qwen 3.8; 257 are still held back and 16
  returned no blurb. `scripts/corpus/describe_works.py` gained the
  second-pass mode (`--second-pass`, `BLURBS_JOB_DIR`, `BLURBS_OPENING_LINES`).

### Texts
- A part file that carries a label after its number is titled by the label:
  Livy "Books 21-30", Suetonius "Vespasian", Pliny "Preface", the
  Vulgate's "1 Chronicles", the English Bible's "Matthew" (#565, and the
  Vulgate and English Bible rows of #564). Eleven works and two Bibles, 219
  files, had shown "Book N" by file order. Files with a bare number are
  unchanged.

### Search
- Search result cards and Corpus search show `Author, Work title locus` for
  every text, built on the server the way Line Search has always built it,
  instead of the browser guessing author and work from the raw `.tess` tag.
  The guess broke on any text outside the browser's hand-kept abbreviation
  tables: doubled dots (`Ach..Tat..1.1.0`), raw file-id slugs
  (`bohairic.i_corinthians.1.1`), CTS URNs. A sweep of the first, middle and
  last tag of all 3,496 texts found 1,551 broken on search cards and 634 in
  Corpus search; the server-side citation builder now passes the same sweep
  (`scripts/review/check_result_citations.py`) at zero. The browser's old
  tag-parsing tables stay as a fallback for results cached before this
  shipped. (#577)

## 2026-10-01

### Tessa
- A request the campus gateway refuses (HTTP 429, or 502 and 503) is retried
  up to four times with a short pause before the assistant gives up. On the
  evening of 2026-10-01 the gateway refused about four requests in ten,
  intermittently, and half of Tessa's answers failed.

### Hebrew
- A Line Search word typed without vowel points matches every homograph
  reading of its consonants: a bare אל finds אל "to", אל² "not" and אל³
  "God", where it found only the commonest reading. A reading the stoplist
  drops gives way to the first content reading, so אל in a longer query
  still reaches "God". Pointed queries are unchanged.

### Help
- The Tessa page says what she does and where she runs (an open model on the
  university's AI platform, questions stay on campus). The paragraph that
  still placed her on the Tesserae server, and the sentences that described
  her by what she is not, are gone.

### Admin
- The Performance tab's concurrency controls keep following the server
  after the first load, and when running searches exceed a lowered cap the
  card says the system is draining and shows the count (#148).

### Greek
- A classical lemma table for the forms neither the treebank table nor the
  Koine table covers: `data/lemma_tables/greek_classical_lemmas.json`,
  365,997 forms built by `scripts/corpus/build_greek_classical_table.py`
  from the GLAUx treebank corpus, 936 treebank files of ancient Greek
  literature published by the Perseids Project under a Creative Commons
  Attribution-ShareAlike licence, attribution in
  `GREEK_CLASSICAL_LICENSE.txt`. It loads after the treebank table and the
  Koine table and fills only what both still lack, and the 6,136 forms
  where it disagrees with an existing table are kept in
  `greek_classical_conflicts.json` for review and not applied. The forms
  neither existing table covered were 14.4% of all Greek tokens on the
  production index, and the new table resolves 90% of them, the Iliad and
  Thucydides covered almost entirely. Greek lemma caches and index to be
  rebuilt.

### Corpus
- Septuagint text: 262 occurrences of a bare κα, on 244 lines of 11 books,
  corrected to καὶ, the same class of error as the κοὶ of #554 and found
  while measuring the Greek lemmatizer on the Septuagint. The list is
  `data/proposals/septuagint_ka_2026-10-01.csv`; no other word changed.
  Index rows and stored wording refreshed in the Greek rebuild that
  follows the tokenizer and Koine table changes.
### Greek
- A Koine lemma table for the forms the treebank table lacks:
  `data/lemma_tables/greek_koine_lemmas.json`, 31,069 forms built by
  `scripts/corpus/build_greek_koine_table.py` from the Rahlfs Septuagint
  morphology repository (Creative Commons Attribution-NonCommercial-ShareAlike
  4.0, a derivative of the CCAT analysis, attribution in
  `GREEK_KOINE_LICENSE.txt`). The treebank table wins wherever both have a
  form, and the 1,336 forms where the two disagree are kept in
  `greek_koine_conflicts.json` and not applied. On the production index 11%
  of Septuagint tokens carried a lemma that is no known lemma, and the table
  covers four fifths of them. Greek lemma caches and index to be rebuilt.

### Dictionaries
- Hebrew-Greek: 74 equivalents added from the second pass on the 1,787
  verse-alignment candidates of #519 (`backend/synonymy/v6_additions/hebrew_greek.csv`,
  comment line dated 2026-10-01). A model judged each pair with its BHSA
  glosses, 88 of its 216 yes rows were dropped because the Greek side was a
  lemmatizer artifact, and the remaining 128 were read by hand: 97 kept, 23
  of them already present. Among the additions: עד with αἰών, μάρτυς and
  μέχρι, אשרי with μακάριος, מאד with σφοδρός, שבע with ὄμνυμι and ἕβδομος.
- Hebrew-Latin: the bridged dictionary of 29,901 pairs is filtered to
  5,922. Pairs that share aligned Hebrew/Vulgate verses across 36 books
  (Psalms now included through Jerome's psalter from the Hebrew) stay when
  they co-occur well above chance and a model judge does not reject them,
  which removes frequent companions such as gold against argentum.
  Unattested pairs stay when two models independently judged them
  translation equivalents at high confidence and the Hebrew side is a
  dictionary form,
  and the rest are listed with reasons in
  `data/proposals/hebrew_latin_dropped_2026-10-01.csv` (HE.5). The medial-
  letter spellings the bridge inherited from CATSS are now matched as the
  lemmatizer writes them.
### Greek
- The Greek tokenizer treats the ano teleia, the middle dot, the Greek
  question mark and the spacing breathings and accents of the Extended
  block as word boundaries. They sit inside the Greek Unicode blocks and
  had ridden along on the word: the Septuagint text writes "αὐτοῦ·" and
  "᾿Ισραήλ", which the index held as the tokens "αυτου·" and "᾿ισραηλ",
  lemmatized as themselves. Greek lemma caches and index to be rebuilt.

### Data operations
- Full Greek rebuild for the classical lemma table (#571), 19:46 to 20:34
  EDT: lemma caches, index (221,708 distinct lemmas, from 464,732, as
  unresolved surface forms fold into dictionary forms), frequency table and
  bigram table. Backups `grc_index.db.bak-greek-20261001-1946` and
  `cache/lemmas/grc.bak-greek-20261001-1946/`. Record in docs/DATA_OPERATIONS.md.
- Full Greek rebuild for #558, #559 and #560: lemma caches, index, frequency
  and bigram tables, stored wording of the κα books (docs/DATA_OPERATIONS.md,
  2026-10-01).
- Hebrew index, lemma cache, frequency table and bigram table rebuilt for
  the homograph lemmas of #552 (docs/DATA_OPERATIONS.md, 2026-10-01).
- Greek index rows, lemma caches and stored passage wording refreshed for
  the 15 Septuagint books corrected in #554 (docs/DATA_OPERATIONS.md,
  2026-10-01).

### Scripts
- `scripts/corpus/rebuild_bigrams.py` registers the plugin languages before
  counting, and refuses to swap in a table with no bigrams. Without the
  registration a Hebrew or Coptic rebuild fell through to the Latin
  tokenizer and wrote an empty table over the live one.
### Corpus
- Septuagint text: 158 occurrences of κοὶ (and κοί) corrected to καὶ (καί)
  across 15 books (#523). The 157 in
  `data/proposals/septuagint_koi_2026-09-30.csv` plus one in the Psalms of
  Solomon that a paragraph mark had hidden from the search. No other word
  changed, and standalone κοὶ no longer occurs in the Septuagint files. The
  Greek index rows, lemma caches and passage-window text for the 15 books
  are refreshed in the matching data operation.

### Hebrew
- Homographs are told apart by their vowel points (#483). One consonantal
  spelling often covers several words (אל is "to", "not" and "God", עם is
  "with" and "people", מלך is "king" and "he reigned"), and the lemma table
  keyed by consonants gave 5.2% of BHSA's word occurrences the wrong lemma.
  The lemmatizer and tagger now look a word up by its pointed form first
  (`data/lemma_tables/hebrew_lemmas_pointed.json`, `hebrew_pos_pointed.json`,
  built with the consonantal tables by `scripts/corpus/build_hebrew_tables.py`)
  and by consonants when that misses. Homographs carry a superscript numeral
  in order of frequency (אל, אל², אל³), and `hebrew_homographs.json` lists
  every group with its gloss. The cross-language dictionaries, keyed by consonants,
  are reached through the numeral-stripped form. The stoplist stops the
  function readings only: it had stopped אף "nose" and נגד "report" for
  "even" and "opposite", and had left עם "with" and שם "there" off because
  their one lemma also meant "people" and "name". Wrong lemmas on BHSA fall
  from 21,687 occurrences to 4,804. On the held-out doublet 2 Samuel 22 =
  Psalm 18 (51 verse pairs) the default search finds 10, 35, 40 and 47 of
  them in the top 10, 50, 100 and 500, against 10, 36, 43 and 47 before.
  The one large mover is the pair whose extra shared word was עם "with",
  now stopped as the function word it is.
### Help and Tessa
- Tessa's dock reads "AI Assistant" under her name.
- The system schematic says which path is Theme Search's alone (the query
  encoder and the Reader) and which jobs go where: corpus jobs rebuild the
  data on disk, describing batches go to the gateway, GPU jobs run on the
  compute.

### Help
- The system schematic simplified: port numbers, the memory-cap note and
  the entries on paid models and preview sites are out, and the compute
  column names only what it does.

### Help
- A "How the system is built" topic under Reference & tools: a drawn
  schematic of every machine part (the server, its two helper services, the
  BullsAI gateway and compute), the data each reads, and the recurrent and
  one-off jobs.

### Infrastructure
- Stanza is pinned below 1.15. The 1.15.0 release of 2026-10-01 changed how
  the Hebrew model splits prefixed words, and an unpinned install made the
  test suite fail on every pull request opened after the release. Local and
  production installs run older versions and are unaffected.

### Search
- Formula filter: a parallel's shared words carry a formula_count, the
  number of corpus works where they recur together (a shared bigram of the
  two rarest shared lemmas, or one lemma's own count when only one is
  shared). A new search setting hides parallels above a chosen count or
  shows only those at or above it, so a set phrase like a Hebrew narrative
  formula can be hidden as clutter or isolated as the object of study. The
  "Formulas" control sits beside the stoplist settings, and a grey "in N
  works" tag marks each counted result. Measured on the cached Aeneid 1 vs.
  Lucan 1 fusion run: 36 of the top 100 parallels had no bigram-table entry,
  42 recurred in more than 5 works, 21 in more than 20.

### Corpus
- A text can now be licensed for indexing and search only: it sits on the
  server under `texts/<lang>/` like any other text and every search, the
  Reader and the passage windows treat it the same way, but it never reaches
  the public repository or a downloadable bundle. A registry
  (`data/restricted_texts.json`, empty by default) names which texts these
  are. `backend/restricted_texts.py` is the one place that answers whether a
  given text is one of them. Enforced at both exits a text could otherwise
  leave by: the per-language texts download and the passage-index release
  script withhold a restricted text and report how many were withheld.
  `scripts/corpus/restricted_texts_gitignore.py` turns a registry entry into
  a `.gitignore` rule so it is never committed. Wherever a passage is shown
  (search results, the Reader header, Similar Passages, Theme Comparison,
  and the Sources page) a small credit line now appears beneath it when the
  text is restricted. `scripts/corpus/remove_restricted_text.py` is the
  removal procedure for when a licence ends. It is a dry run by default,
  reporting what it would remove from the texts, the lemma cache, the
  inverted index and the passage index before anything is deleted.

## 2026-09-30

### Tests
- A graded set of forty questions checks the assistant's facts and refusals
  against the live site, `scripts/assistant_accuracy_check.py`.

### Corpus
- Seven Latin poetic texts (Prudentius five works, Dracontius Orestes and
  Satisfactio) re-sourced from Musisque Deoque to Perseus and Corpus
  Corporum. The converter keeps one line per verse in bare-verse TEI.
- Per-text blurbs written for 33 English, 355 Latin and 301 Greek works that
  had none, by GLM 5.3 Flash on the campus gateway from each work's opening
  lines and source record, checked by a second model (Qwen 3.8) for
  contradictions and implausible specifics against the same inputs rather
  than for unverified detail. 894 of 1,583 attempted were held back.
  `scripts/corpus/describe_works.py`.

### Search
- Hebrew-Greek dictionary: twenty-six equivalents for the commonest Hebrew
  words that the CATSS-derived list lacked (ποιέω for עשה, ἕως for עד, νῦν
  for עתה, πατάσσω for נכה and others), chosen from the pairs that co-occur
  far above chance across 20,240 aligned Hebrew and Septuagint verses
  (#519). The full list of candidates stays under data/proposals/. (#538)
- Hebrew-to-Greek search can route around the Septuagint pivot. A new
  setting answers the search through the Septuagint (default, unchanged),
  directly by dictionary, or both at once with each result labelled by the
  route that found it. Added to the Cross-Language form and the connector.
  (#536)
- Hebrew-Latin dictionary rebuilt from the main Greek-Latin dictionary and
  the curated pairs Greek-to-Latin search itself uses, not only the two
  small V6-additions CSVs. 20,631 to 29,907 lines. Vulgate Genesis token
  coverage 42.7 to 59.3 percent. (#536, closes #518)
- An exact-phrase Line Search of a single word returns its lines again. The
  two-lemma rule that belongs to co-occurrence searches no longer applies to
  exact searches, so a one-word Coptic query that returned nothing returns
  its 500 lines. (#509, closes #502)
- Hebrew cross-lingual dictionaries match lemmas written with final letters.
  The Hebrew-Greek and Hebrew-Latin tables write a word-final kaf, mem, nun,
  pe or tsade in medial form, so 1,125 and 552 keys could never match the
  lemmatizer's output. The loader now converts them. (#524, closes #517)
- Hebrew stoplist: ten entries that could never match a lemma removed, and
  the words for "with" and "there" taken off because as consonantal lemmas
  they cover "people" and "name" more often than the function words.
  Measured over the whole Hebrew Bible, decision recorded in
  docs/DECISIONS.md. (#507, part of #483)
- Cross-lingual dictionary matching: duplicate word matches for a lemma
  repeated in a line are collapsed, so they no longer inflate rarity scores.
  The Latin stoplist is folded to the u and i spelling the lemmas use. The
  vector-similarity recovery step is skipped for Hebrew and Coptic, whose
  embeddings live in a different space from the Latin and Greek ones. (#525,
  closes #520, #521, #522)
- Theme Comparison: two works or books read against each other by content,
  on the Theme Search page and in the connector as theme_compare (#535)
- Theme Comparison shows the shared wording inside each pair when the
  word-level comparison is cached, and word-level results carry the theme
  lift of their surrounding passages (#541)

### Assistant
- Asked to compare two texts, Tessa now runs the comparison and reads its
  first page, waiting up to a hundred seconds if the run has just started,
  instead of only handing over the control that opens it. The copy that
  called her search help now says search, read, interpret, and the results
  page invites the reader to ask her what the evidence shows. (#533)
- Two checks on the assistant's accuracy. Every exchange is kept on the
  server, without any identifier, for a weekly reading
  (`scripts/assistant_record_review.py`), and a second pass asks the model
  which specific claims in an answer (a date, an attribution, a title, a
  work's contents) the material it was shown does not support, and replaces
  or drops those sentences before the page keeps them. The Privacy page
  says so and no longer names a hosting company the site left. (#532)
- Tessa's prompts ask for judgement as well as report, now that a larger
  model answers: which parallels look like deliberate allusion and which
  like the stock of the genre, why a genuine one would matter, background
  marked as background. She sees ten passages instead of five, may write
  two paragraphs, is handed the corpus's holdings for any author a
  question names, and every citation, quotation and number guard still
  runs. The Help page says what she does. (#531)
- Tessa's model client can reach a keyed OpenAI-compatible gateway as well as
  the local model server, by configuration alone. It adds a bearer key, extra
  request fields (a model's thinking switch), a broader health check and a
  twenty-second availability cache. Unset, nothing changes. The Help page's
  sentence on where her model runs is updated. (#528)

### Data operations
- Afternoon: the assistant switched to the campus AI gateway and its local
  model server retired; the seven re-sourced Latin poems rebuilt into the
  Latin index, lemma caches, frequency cache, rare-bigram table and stored
  window text; the whole-corpus passage re-description with GLM 5.3 Flash
  begun (docs/DATA_OPERATIONS.md, 2026-09-30 afternoon entry).
- The four fixes above pulled onto production and the app reloaded, 07:25
  EDT, no bundle change. Reference searches passed. The Coptic single-word
  exact search returns 500 lines on the live site.

## 2026-09-29

### Data operations
- The nine works of #516 are live in every search path: Latin index 1,655
  texts, 697 passage windows described on UB's campus AI service and
  appended (510,839 windows), word index, density and map caches
  recomputed. `lxml` installed in the production environment. Details in
  docs/DATA_OPERATIONS.md, 2026-09-29.

### Corpus
- Nine Latin works added: three Pseudo-Caesar continuations of the civil-war
  commentaries (De Bello Africo, Alexandrino, Hispaniensi; Perseus/OGL
  canonical-latinLit, CC BY-SA 4.0), Vegetius' Epitoma Rei Militaris (4
  books, The Latin Library), and five short Latin Library texts (Grattius'
  Cynegetica, Germanicus' Aratea, Solinus' Collectanea Rerum Memorabilium,
  Censorinus' De Die Natali, Julius Obsequens' Liber de Prodigiis). Cicero's
  In Verrem and the Carmina Priapea were dropped from the candidate list
  after the duplicate check found both already in the corpus under other
  names. `scripts/corpus/latinlibrary_to_tess.py` gained handlers for all
  five Latin Library shapes. Metadata in `backend/text_sources.json` and
  `data/text_genres.csv`; per-text blurbs and the index/window rebuild are
  still owed.
- The text converter also reads the older TEI shape used by Corpus Corporum
  and MGH-derived files (numbered `div1` to `div7` nesting, no namespace or
  the TEI P4 one, sections marked by milestones, leaf text in paragraphs or
  verse lines), tried only when the modern shape yields nothing, so no
  existing file converts differently. 22 new tests on synthetic fixtures.

## 2026-09-28

### Housekeeping
- Comments, docstrings and test descriptions state the outcome or the rule
  and no longer name or quote anyone: 237 lines in 67 files rewritten, code
  unchanged. The automated pull-request review addresses the maintainer by
  role. The working list and the research notes are no longer in the
  repository (#510, #511).

### Data operations
- The passage index no longer holds a work twice. The whole-file windows of
  129 works stored both as one file and as book files were dropped
  (`scripts/corpus/drop_whole_file_windows.py`), 620,773 windows to
  510,142, the word index rebuilt and the density and connections-map
  caches recomputed. Eight works keep both copies until fifteen short book
  files have windows of their own. The Septuagint's Lamentations has fresh
  descriptions for its restored text, the first batch described by the
  free local model. docs/DATA_OPERATIONS.md, 2026-09-28.

## 2026-09-27

### Passage index
- A tool to drop a work's whole-file windows from the passage index once
  its book files carry their own (`scripts/corpus/drop_whole_file_windows.py`,
  dry run by default, refusing any work whose book files are not all
  indexed). 129 works are stored both ways with full book coverage, 110,631
  duplicate windows. Ends the double entry a passage could get in Similar
  Passages under two names. Decision in docs/DECISIONS.md. (#504)

### Search
- A third shared word now raises a parallel's score instead of lowering it.
  The score summed the rarity of the shared words and then divided by how
  many there were, which made it an average, so an extra shared word helped
  only when it was rarer than the ones already counted. That contradicted
  the method the code cites and its own description. Measured on Lucan 1
  against the whole Aeneid before the change, results sharing three words
  averaged 0.53 against 0.70 for two. After it, 1.60 against 1.41, and the
  commentator-attested parallels moved up, three more into the top half and
  seventy places in mean rank, while the fusion search held or improved at
  every depth. The scorer's description now matches the code, and the rules
  the scorer promises have tests for the first time (issue #465). The name
  of the scoring rule is now part of every results cache key, so a future
  change to the formula can no longer serve old scores from the cache.

### Coptic
- The seven Coptic-only letters (shei, fei, khei, hori, gangia, shima, dei)
  are stored as themselves. The normaliser had moved them from their only
  Unicode code points, U+03E2 to U+03EF, to U+2CB2 to U+2CBF, which Unicode
  assigns to seven different letters. Matching was unaffected, since both
  sides were moved alike, but every stored form carried the wrong letters:
  11,722 of the 29,323 lemmas in the Coptic index, 7,791 entries across the
  three Coptic dictionaries, and the stoplist, and two display work-arounds
  existed only to move them back for the reader. The normaliser now leaves
  them in place and strips U+2CB2 to U+2CBF, which in our texts occur only
  as editorial marks and were being read as letters, so that ':ⲻⲁⲗⲗⲁ' indexed
  as a word beginning with gangia. Dictionaries and stoplist are corrected
  in place, the interface's copy of the map and two dictionary-building
  scripts now use the one backend normaliser, the work-arounds are gone,
  and the Rare Words Explorer keeps traditional Coptic order through its
  sort key alone. The Coptic caches and index are rebuilt at deploy (issue
  #493).

### Corpus
- The Septuagint's Lamentations has its text back. Eighty-eight of its 150
  verses held nothing but the acrostic letter name, because the converter
  that brings texts in from Open Greek and Latin kept only the paragraphs of
  a verse and dropped its lines, and Swete's edition marks the letter as a
  paragraph and the verse as lines. The converter now keeps both in order,
  the file is regenerated from the same source with the same 150 references
  (664 words become 2,447), and a converter test holds the rule. The
  Septuagint's own introductory sentence before 1.1, which the converter
  has never carried for chapter-level prose, is still absent (issue #276).

## 2026-09-25

### Search
- The part-of-speech boost filed every proper noun among the pronouns,
  because it told tag schemes apart by prefix and `PROPN` begins with `PR`.
  A name therefore matched a pronoun and failed to match a noun (issue
  #487). Reading the stored tags showed more. Greek, and Latin where it is
  tagged, use the nine-position Perseus code, of which only the noun and
  verb positions were recognised, so adjectives, adverbs, pronouns,
  prepositions, conjunctions, articles and participles all collapsed into
  one class that matched itself. Untagged words, 82 percent of stored Latin
  tags, did the same. Each scheme is now matched exactly, and an untagged
  word is left out of the count. The boost is off by default and in
  production, so no live result changes. There was no test of this code
  before. There is one now.
- Hebrew: Jerusalem is read as one word. A combining grapheme joiner
  (U+034F) sits inside the name 562 times across 23 files, and the tokenizer
  split the word at it, so the index held the name under a truncated lemma
  481 times and under the correct one 118 times. A search for Jerusalem
  reached fewer than one occurrence in five. The joiner is now removed
  before tokenizing (#485). After the rebuild the correct lemma carries 625
  postings and the truncated one none. A live search returns 611 lines.
- Hebrew: a word outside the lookup table that goes to the Stanza fallback
  keeps its own lemma. The fallback was fed all the unknown words of a
  verse joined into one string and its output re-split, so a word Stanza
  chose to split or join shifted every lemma after it by one, and a rare
  name took the lemma of the word before it. Each word now goes through on
  its own, and parts of speech come from the lookup table's own tagging
  where it has the word (#491, replacing #486). In the live index, 519
  one-letter tokens carried a lemma of three letters or more before the
  rebuild. None do now.
- The Help page shows the Hebrew and Coptic stoplists beside the Latin,
  Greek and English ones, Hebrew reading right to left, and the Coptic
  letters shown as themselves rather than as the code points the matcher
  normalises them to (#488).
- Line Search: in the line list, a Hebrew or Coptic line's tag no longer runs
  into its text. Those tags carry the text's whole identifier with no
  spaces, so they could not wrap inside their column. The list now shows the
  locus alone, as the results below it already did, and Hebrew lines are
  right-aligned (#489).

- Hebrew: the optional Stanza fallback for words the lookup table lacks is
  off unless asked for, on the server and at build time alike. The
  production server never had Stanza while the index was built with it, so
  the two disagreed on a fraction of a percent of words (200 of 305,550).
  The index was rebuilt without it, and they now agree.

### Corpus
- A script renames a work inside the passage index without re-describing
  it. It rewrites the window ids, the description records and the four
  columns of the window text table, runs dry by default and leaves dated
  backups. It was used for Archimedes on 23 September (#476).

## 2026-09-23

### Reader
- Sixty-eight books that had no passages of their own now have them, so
  Similar Passages and Theme Search can reach them and their margin marks
  are their own. Statius' Achilleid book 1, all five books of Sedulius'
  Carmen paschale, twelve lives of Suetonius and nine books of Valerius
  Maximus were among them. Until now the margin showed whatever the whole
  work held, so opening Suetonius' life of Augustus drew the marks belonging
  to the life of Julius.
- A book with no passages of its own now shows an empty margin rather than
  another book's (#463).
- The Reader asked for a typeface nobody had loaded. It named Gentium Book
  Plus, the page fetched only Crimson Pro, Inter and Noto Sans, so every
  reader fell through to Georgia, which has no polytonic Greek and no Hebrew.
  Greek fell back glyph by glyph to whatever the machine held and Hebrew
  borrowed a system face that sits small at the same size. Two reported
  faults, one missing link. Gentium Book Plus, Noto Serif Hebrew and Noto
  Sans Coptic now load, and the reading pane tells the browser which
  language it is showing (#477).
- Switching the Reader to Greek lands on the Argonautica again. The retiring
  of duplicate texts on 10 September removed the copy the Reader's default
  pointed at, so the failed load fell back to the first Greek author in the
  list (#472).

### Corpus
- Archimedes is one author, not two. Eleven works imported under the French
  form of his name are filed with the twelfth under the Latin form, 826 line
  tags and the provenance entries with them, no text changed (#474). The
  passage index was renamed to match the same afternoon, see
  docs/DATA_OPERATIONS.md.

## 2026-09-22

### Search
- A parallel's score is no longer flattened at 1.0. On a single-channel
  search a sixth of the results computed above that and were all given the
  same number, so between 19 and 35 results per search arrived in no
  particular order. Twenty of the 47 parallels the commentators attest, out
  of the Lucan benchmark, were sitting in that undifferentiated block.
  Releasing the scores puts thirteen of those twenty in the top half of
  their block and lifts attested parallels in the top ten of a search from
  five to thirteen. The default fusion search was never affected, because it
  had already switched the ceiling off for itself, and that inconsistency
  between the two paths is what this removes. Results cached under the old
  ceiling are not reused.
- The scorer's own description of its formula said that more matching words
  raise the score. The code divides by the number of matching words, so they
  do not. The description now matches the code, and whether the code is
  right is an open question with the measurement attached (issue #465).
- A word counts as rare when it appears in at most 12% of the works in its
  own language's corpus, instead of a fixed 100 works in every language.
  100 was chosen for Latin, which holds 744 works. English holds 42, and its
  commonest word appears in all of them, so nothing could fail the test and
  every shared word counted as rare. Latin, Greek and Coptic barely move;
  English and Hebrew get a threshold that can exclude a word for the first
  time. This is also what caused an English comparison to produce 431,000
  matches and exhaust 12 GB of memory in September.

### Documentation
- The settings behind a search are now findable from the site. The Help
  page's fusion section links to the three documents that carry them: how
  the search works, how the channels are combined, and the dated decisions
  log with the measurement behind each choice.
- "How Tesserae Searches" gains a section on how rarity is measured, which
  had never been written down: a continuous scale that scores every result,
  a separate yes-or-no gate used by one channel, and the fact that the two
  count different things.

### Corpus
- Four Greek texts had English translators' notes and Latin apparatus
  pasted into the Greek itself, where the search treated them as part of
  the text. They are removed (#446). Five Greek capitals that a scanner had
  read as Latin lookalikes are corrected, so Miletus and Naxos now match
  those names elsewhere in the corpus. The Greek index has to be rebuilt
  before this reaches the live site.
- Arnobius book 1, Arnobius book 6 and the preface to Pliny's Natural
  History now appear in Similar Passages and in Theme Search. Those three
  books had text but no stored passages, so they were invisible to both.
  Nineteen passages were read and described locally and added to the index.
- Adding them changes the passage index, and the Reader's margin marks are
  cached against it, so every work's margin is being computed again. Until
  that finishes a work opened for the first time is slow.

## 2026-09-21

### Corpus
- The wording quoted by Similar Passages and Theme Search is refreshed for
  the works corrected last night. Across those works 2,526 stored passages
  quoted the superseded text and were rewritten. Four in five differ only
  in punctuation. The rest lose a printed page or line number that the
  scanned edition had dropped into the middle of a word, so a word such as
  the Greek for "he orders" is whole again instead of broken in two. No
  passage changed its sense, so they keep their existing descriptions
  rather than being sent through a language model again. An earlier
  version of this entry said 353 passages, which counted only the opening
  of each passage rather than all of it.

### Corpus
- Where a work is stored twice, as one file and as separate books, the books
  are now the authority and the single file is rebuilt from them, which is
  what a reader of one book sees. Six works were rebuilt: Apuleius,
  Arnobius, Prudentius, Ovid's Metamorphoses, Orosius and the Georgics. The
  differences were an OCR error reading "erg6" for "ergo", a running header
  glued into a line, lines split in two places, curly quotation marks, and
  spacing before punctuation.
- The Georgics went the other way first, because its book files held 42
  corrupted lines where the single file was sound, so those were repaired
  before the file was rebuilt from them.
- Pliny's preface and Arnobius book 6 had no book file at all and now do.
  Arnobius book 1 existed under a misspelled name and is renamed.
- The check that compares the two copies was only recognising books numbered
  with digits, so eleven files named for what they hold, a preface, the
  fragments, the Old Latin Psalms, looked missing when they were present.
  That is why an earlier count of works needing repair was far too high: of
  137 works stored both ways, 136 now agree.
- Arrian's Anabasis replaced with the canonical text of the same edition,
  Roos 1907, from the Perseus TEI rather than a scrape of a reading page.
  The old file was missing two sections, carried stray editorial numbers
  inside the Greek on 27 lines, and printed a percent sign where the edition
  has a dagger. The new one restores the two sections and the editor's own
  brackets.

### Corpus
- Prepared, not yet run: the two remaining works with genuinely missing
  book files get them (Arnobius' Against the Nations book 6, and the
  preface of Pliny's Natural History), and Arnobius book 1 is restored to
  the group under its correct filename, having been sitting under a
  misspelled name all along. Checking the corpus first found that ten of
  the twelve works on the 2026-09-21 missing-book-files list already have
  complete book files: their prefaces and fragment sections exist under
  names such as `.part.pr.` or `.part.preface.` that the comparison
  script's filename pattern does not recognize as a book file, so it
  reported them as missing when they were not. Also prepared: Ovid's
  Metamorphoses and Orosius' Histories Against the Pagans get their whole
  file regenerated from their book files, now the canonical copy, removing
  the curly-quote and em-dash spelling differences between the two copies
  of each work. Vergil's Georgics and Arrian's Anabasis were left alone:
  checking first found the Georgics' book files are mostly corrupted
  encoding, not the plain diaeresis difference expected, and Arrian's book
  files are a mixed improvement (two merged lines correctly split) and
  regression (two lines with a stray digit from the critical apparatus
  left in the text), so neither is a clean case for making the book files
  canonical.
- Switching language tabs quickly no longer shows the wrong corpus. Clicking
  Latin, then Greek, then English left three requests in the air, and
  whichever answered last won rather than whichever was asked for last, so
  the author and text pickers could list one language's works under another
  language's tab with nothing to say so.

### Internal
- Three small correctness fixes from the code review, none of which showed
  as a failure: the syntax database connection is now closed even when a row
  cannot be read, failed logins are written to the application log rather
  than to standard output where nobody sees them, and an exception clause
  that caught everything, including a request to shut the server down, now
  catches only errors.

### Internal
- The administrative panel has tests for the first time. It holds the powers
  with the most reach in the project, deleting a user, granting roles,
  resetting a password, and it had none. The 37 new tests cover who is
  allowed to act and the things that must never happen: an administrator
  cannot delete their own account, the last two senior accounts cannot be
  deleted, a session that has been revoked stops working at once, a failed
  deletion is rolled back rather than left half done, and repeated wrong
  passwords are locked out.
### Reader
- The coloured margin now answers for the book you are reading whichever way
  the text is named. Asked with the file name as it appears on disk, it fell
  back to the whole work, so a reader of Philippic 7 could have been shown
  marks belonging to Philippics 1 through 14. The Reader itself always asked
  the other way, so nobody saw it; anything else calling the same address
  did.

### Search
- How a multi-part work is collapsed to its own name is now decided in one
  place instead of fourteen. Three different rules were in use and one of
  them was wrong: it required the part number to end the name, so the 215
  files whose part carries a label, such as Pindar's Nemeans or the books
  of the Vulgate, were never recognised as belonging to their work. Their
  descriptions, translations and counts were looked up under a name nothing
  holds. Nothing errored, which is why it went unnoticed.
### Internal
- The reference search is checked by machine now, not by memory. It has said
  since August that a search for "arma virum" must return Ovid, Quintilian
  and Seneca, and nothing ran it. A script now asks a running site and fails
  loudly if an author disappears or the count collapses, and a test runs the
  same lookup machinery over a miniature index so every change is checked
  automatically.

### Reader
- The Reader says why it is waiting. Opening a text for the first time takes
  a few minutes to work out where the rest of the corpus connects to it,
  because every passage in the text is compared with the whole corpus. A
  note now appears after a few seconds, names the text, and says the wait
  happens once. Nothing appears for a text whose answer is already stored,
  which is the usual case and returns instantly.
### Search
- Latin u and v, i and j are now decided in one place instead of five. The
  rules had drifted apart, so the same two words could count as the same in
  one part of a search and different in another. Two real effects, both
  measured on the corpus: a function word spelled with a j, such as the
  1,691 occurrences of "jam" for "iam", was not recognised as a function
  word and was matched on as though it carried meaning, 1,705 occurrences in
  all; and a word at the start of a line, which editions capitalise, did not
  match its own lemma when the distance between matched words was measured,
  so pairs were measured from the wrong place. Searching the printed text
  keeps its own rule, including the old spelling of "divom" for "divum",
  which must not be applied to a dictionary lookup: the dictionary has both,
  and they are different words.

### Site
- The "Saved Searches" button on the search page opens its dialog again. It
  had done nothing at all when clicked: the dialog was rendered without the
  one property that tells it to draw itself, so it returned nothing and no
  error appeared anywhere.

### Repository
- New text files are visible to git again. `texts/` was ignored wholesale,
  which never untracked the 3,484 files already committed but silently hid
  every new one: an imported text did not show up in `git status`, was
  skipped by `git add texts/`, and was never committed, while the index
  build and the deploy after it behaved as though it had shipped. The
  languages that ship are now listed one by one; Persian, Urdu and Arabic
  stay ignored on purpose, as do scratch folders inside a language
  directory, the runtime caches and the pre-computed embeddings (those are
  recomputable, and a run writes gigabytes).
- The developer and contributor guides no longer tell you to build the
  front end with `cd client && npm run build`, which cannot work: there is
  no `package.json` under `client/`, and the build runs from the repository
  root.
### Internal
- About 970 lines of `backend/app.py` deleted: 24 web-address handlers that
  Flask could never reach, because the blueprint files registered the same
  addresses earlier in the same file. They had drifted from the live
  versions (the dead admin routes checked a weaker password path), so
  anyone debugging one of those addresses could have read, changed and
  tested the wrong function without noticing. Every remaining address was
  checked to answer with exactly the same function as before, in both
  deployment modes.

### Site
- Tessa, the assistant, was mounted twice on every page: two copies asked the
  assistant service for its status on each page load, shared one stored
  conversation, and drew the floating button on top of itself. One copy now.
- The popup used for Save Parallel, adding or editing an intertext in the
  Repository, and the rare-word definition viewer now announces itself as a
  dialog, and pressing Escape closes it. Opening it moves the keyboard focus
  inside, tabbing no longer escapes into the page behind it, and closing it
  returns focus to whatever button opened it. None of this changes how the
  popup looks or works with a mouse.
- The highlighted tab in the top navigation and the language row is no longer
  shown by color alone: it now also reads slightly bolder, and screen readers
  are told which one is selected. No layout change.

### Theme Search
- The Similarity Map on a phone: the column of work names took a fixed 190
  pixels, leaving about 200 for the map itself. On a narrow screen the names
  now take a third of the width and truncate to fit, and the slanted labels
  along the top truncate sooner, which also lowers the header strip. Desktop
  is unchanged.
### Corpus
- Eighty-seven damaged lines repaired in book files, found by comparing
  every work's whole file with its book files. Greek words inside Pliny's
  Natural History (77 lines) and three lines of Claudian were mojibake, the
  usual symptom of a file read in the wrong character encoding; Philippic 7
  was missing the opening bracket of its first line, so that line was not
  indexed from that file; three lines of Orosius carried the author's name
  twice in their reference; and Galen's first book was missing its first
  line. In every case the work's whole file already had the sound version,
  which is what the repair uses.
- A shared helper (`scripts/corpus/corpus_safety.py`) now gives any
  corpus-mutating script the three things the safety convention in
  `docs/DATA_OPERATIONS.md` asks for: a dry run by default, a dated backup
  that a rerun never overwrites, and a write-beside-and-rename swap that
  never leaves a half-written file. The audit of 2026-09-21 found that
  fewer than half the scripts under `scripts/corpus/` followed the
  convention, including `fix_hebrew_clitic_spacing.py`, which overwrote a
  `.tess` file in place with no backup at all. That script and
  `repair_lactantius_placidus.py` now use the helper; both were checked
  against the pre-change scripts on fixture data and produce byte-for-byte
  identical output when run with the new write flag.

### Language names
- Browse Corpus and the Rare Words Explorer showed the raw code "he" or "fa"
  in their headings instead of "Hebrew" or "Persian" whenever those
  languages reach those pages, and the admin Corpus Metadata table showed
  "English" for every Coptic or Hebrew work. A code review found the site
  had accumulated a dozen separate places that each spelled out their own
  list of language codes and names by hand, several missing the newer
  languages and one (an admin analytics export) calling Persian "Farsi"
  where the rest of the site says "Persian." All of them now read from the
  one shared list. Browse Corpus's era filter had also drifted from the
  site's own era list: English's "18th Century" option matched no work,
  since the site tags that period Neoclassical or Augustan, so it now reads
  from the same shared list too and offers the eras that are actually there.
### Corpus Browser and Rare Words Explorer
- Hebrew is now a tab on both pages, placed after English and before
  Coptic, matching the order already used in the Reader's language picker
  and Theme Search's language checkboxes. Both pages hardcoded their tabs
  to Latin, Greek, English and Coptic even though Hebrew has shipped
  elsewhere on the site since August, so it was unreachable from either
  page.
- The Rare Words Explorer can actually show Hebrew now. Its list is built
  by a step on the server that had a rule for Latin, Greek, English and
  Coptic and none for Hebrew, so it produced an empty list: the page would
  have shown a Hebrew tab with nothing in it. Hebrew words counted ten
  times or fewer in the corpus now qualify, leaving out single letters,
  transcription marks and the curated list of function words.
- Corpus Browser's era filter offers Biblical for Hebrew instead of
  falling back to the Latin era list, which is what happened before the
  filter had a Hebrew entry at all (the same gap already fixed for Coptic
  in a prior release). The live Hebrew corpus is 39 Hebrew Bible books, all
  one era, so Biblical plus Unknown is the whole list for now.
- Both pages now read language display names from the shared
  `languageNames.js` helper instead of a local, hand-rolled copy that did
  not know about Hebrew.
- The Rare Words Explorer's dictionary link sent every non-Latin,
  non-Greek, non-Coptic, non-English word to Logeion, a Greek and Latin
  lexicon; Hebrew words now link to Wiktionary instead, as English words
  already do.

## 2026-09-20

### Reader
- Works held in books open one book at a time: a whole-file work that also
  exists as book files (the Punica, the Aeneid, the Iliad and about 130
  others) opens on the book that holds the requested line, or on Book 1,
  so the books no longer run together and the previous/next links apply.
- A floating navigator at the bottom left of the window (to the top, to
  the end, previous and next book) that stays on screen wherever the
  reader is in the text.
- The gutter key now explains the numbered boxes: the count of other works
  that quote the line, click to see them.
- A passage opened from the Similarity Map says so and links back to the
  map; its link used to re-run "connections map: Vergil" as a Theme Search.
- The Read tab, clicked while the Reader is open, takes the Reader back to
  its starting page; it used to do nothing.
- Which book holds a line is now looked up by the server in the book files
  instead of read off the line number, which was wrong for Alcuin and
  Theodulf (a book file may hold several poems), the Verrines (part 3 is
  actio 2 book 2) and Hyperides (whole file and parts tag lines
  differently); book files with a suffix after their number count too.
- In Verbal Parallels a Latin word spelt with v or j is marked even when
  the match was reported in the other text's u or i spelling ("catervas"
  for "cateruas").
- The key above the text keeps "darker = more connections" with the two
  gutter colours it describes, and names both forms of quotation box:
  solid for a quotation, dashed for a possible echo (one rare shared
  phrase).

### Help and About
- The Reader help describes the quotation boxes (solid and dashed), the
  Reuse tab, reading a work book by book and the floating navigator; its
  gutter key text matches the key on the page (colours, not the old W and
  C letters). The Translation tab note says translators are named under
  each passage and that a few open non-commercial translations are used
  with attribution.
- The Sources page has a Translations block: the translation policy in
  plain words and, on request, the list of every translated work with its
  translator, per language, drawn from the same files the Reader credits.


### Theme Search
- The reader client's timeout grows with the rows sent (6 s for 100,
  12 s for 300). A fixed 6 s cut the 300-row call off just as it
  answered, so for nine minutes after the depth change every Theme Search
  ran without the reader; the depth was set back to 100 through the
  environment while this was fixed.
- The reader re-scores the whole composed list (about 300 rows), not its
  first hundred, so a work whose rows sat past the hundred can reach the
  page: the Odyssey's recognitions on "a wife or child recognizes someone
  long thought dead or lost" were at rows 146 to 148 and land at row 15.
  Precision neutral on the 16-query benchmark (0.444 against 0.453 with
  the lexical boost at 100 rows); about 9 s a query instead of 4 s.
- A word index over the passage descriptions (SQLite FTS5, BM25;
  `scripts/build_desc_fts.py`) adds a small lexical boost to the embedding
  similarity, so a description that shares words with the query rises a
  little. Measured on the real code path on the 16-query benchmark:
  first-ten precision 0.434 to 0.453, the four held-out topoi 0.325 to
  0.375 (docs/DECISIONS.md, 2026-09-20). The index is rebuilt after every passage-index change; the
  app refuses a stale one and runs without the boost, saying so in its log.
- Dates for the Nibelungenlied (c. 1200), the Chanson de Roland (c. 1100)
  and Dante (d. 1321), which had none because their languages were absent
  from the date table; and a work with an era but no year (the Hebrew
  Bible, "Biblical") shows the era instead of "undated".

- Sample searches re-measured on production: the recognition query (rated
  moderate, and it misses the Odyssey) is replaced by "funeral games with
  athletic contests held in honor of the dead" (the benchmark's best theme,
  first-ten precision 1.00) and "a storm at sea batters ships and terrifies
  the crew"; all five chips rated strong on 2026-09-20.

### Search
- Fusion channels no longer treat function words as matching features, and
  their candidate lists are bounded. The lemma, lemma_min1 and exact
  channels ran the matcher with an empty stopword set, so every pair of
  lines or two-line windows sharing "the", "and", "qui" or "sum" became a
  candidate held in memory (5.3 million window pairs for Paradise Lost
  against Hyperion; a web worker at 25.6 GB for 19 minutes on 2026-09-19).
  The curated function-word list now applies in those channels (a user's
  own "-1" in the classic search still means no stoplist at all),
  the matcher keeps only the top candidates by quick IDF (four times the
  channel's cap, the set the old pre-filter kept), and lemma, exact,
  dictionary and rare_word get the 50,000 result cap the other channels
  have (the dictionary channel alone blew a 12 GB cap on Seneca's Letters
  against the Aeneid; rare_word did the same on the whole of Paradise
  Lost). Whole Paradise Lost against Hyperion: 25.6 GB and 19 minutes
  before, 2.8 GB and 1.7 minutes after. Measurement and rationale in
  docs/DECISIONS.md (2026-09-20).

- English line search: the Latin u/v and i/j spelling fold applied to
  every language but Greek, so English queries for any word with a v or a
  j were looked up in Spenser's spelling ("love" as "loue", "voice" as
  "uoice") and returned only Spenser or nothing. The fold now applies to
  Latin only. The results page's "Across the corpus" panel, blank for
  such shared words, works for English again.

### Site
- Changing tabs no longer carries the previous page's query string along,
  so a Theme Search query no longer re-runs itself every time the Theme
  Search tab is reopened. Links opened at a page's own address keep their
  parameters as before.

### Corpus
- The English Bible is displayed as the King James Bible: the files named
  world_english_bible hold the Authorized Version of 1611 (a legacy label;
  the sources registry already credits it correctly). File identifiers
  unchanged; the rename of the files is a later corpus operation.
- Four works whose whole file and book files disagreed (found while
  verifying today's book-by-book Reader rule) are now consistent: Isocrates'
  Letters (parts 2 and 3 had every line tagged with a doubled bracket),
  Hyperides' Speeches (the whole file was missing the "speeches." segment
  its own part files use), Dionysius of Halicarnassus' Antiquitates
  Romanae (one line, 16.1.0, was missing from the part 12-20 file), and the
  Couplet et alii Confucius Sinarum Philosophus (part 1's lines carried a
  shortened "Couplet." tag instead of "Couplet et alii."). Text unchanged
  in every case except Dionysius, where the missing line was inserted. A
  new check script, `scripts/corpus/check_whole_vs_parts.py`, confirms the
  fix and, run against the whole corpus, found 137 works pairing a whole
  file with book files, of which 117 already agree and, beyond this
  batch's four, 20 more disagree pre-existing and out of this batch's
  scope (listed in the PR for a follow-up). The store-side ref rename these four needed
  (`scripts/corpus/apply_whole_vs_parts_refs.py`) is prepared but not yet
  run on production; see docs/DATA_OPERATIONS.md.
- Four files began with a byte-order mark that hid their first line from
  the indexes (Aretaeus, Confucius Sinarum Philosophus part 2, Macrobius'
  fragment, Ovid's Ibis); the mark is removed.

### Reader
- Kline's translation added for Punica 9-17 and the gaps of 1-8,
  non-commercial licence, attribution shown per passage.

## 2026-09-19

### Search
- English function-word list rebuilt from sources (275 words): the Snowball
  stopword list plus the same words in their Early Modern inflections after
  Barber, Early Modern English (1997). Seven content verbs the old list held
  (get, go, know, make, say, see, take) are gone, 27 Snowball function words
  it lacked are in, two duplicates removed. Rule recorded in
  docs/DECISIONS.md: stoplists are function words only; common content
  words are down-weighted, never removed. Help page and docs carry the
  sources; the list itself is visible on the Help page and at /api/stoplists.
- The batch lemma-cache builder's English path lemmatized every word as a
  noun, so past tenses ("stood", "went", "fled", "began") stayed as they
  were in the English caches while the index builder reduced them; in a
  Milton search Milton's own verbs then looked as rare as proper names and
  ranked high. The fast path now applies the main processor's noun-or-verb
  rule. English caches, index and Quotation table rebuilt (DATA_OPERATIONS).
- The quotation channel now carries weight 10 in the Latin and Greek fusion
  profile (it was 0). Measured on 32 prose quotations of Vergil (Gellius,
  Macrobius, Quintilian, Servius): first-ten recall 8 to 19, recall at 100
  14 to 28, for one Lucan pair lost at rank 100 on the poetry benchmarks and
  none in the top ten (evaluation/quotation_weight_test/REPORT.md). English
  keeps 0 until measured.
- The search page falls back to its default text pair whenever the
  remembered selection is not valid for the language; a stale remembered
  pair used to leave the English page with no texts chosen.

### Reader
- Quotation table builder: the "all shared n-grams commonplace" drop is now
  per language (`--drop-all-commonplace auto|on|off`, auto = English only).
  Measured on Latin it removed 1,863 strict pairs and gained none, among them
  genuine short scripture quotations made entirely of common words (John
  10.30 "ego et pater unum sumus" in Hilary); the English function-word junk
  it was written for does not occur in Latin or Greek at that scale.
- Quotation table builder: the commonplace rule is now "drop a pair only when
  every shared n-gram is commonplace-only". The earlier "count commonplace
  n-grams for nothing" removed Hamlet's function-word matches but, rebuilt on
  Latin, also lost 5,445 strict pairs, mostly the Fathers quoting the Vulgate
  in wording made of common words (Augustine, Conf. 7.13 and John 1.3). All
  shared n-grams count again for the totals and the shared count; the pair is
  refused only if none of them carries a content word.
- Quotation table builder: a word also counts as commonplace when it is in
  the language's stoplist (the cross-lingual function-word lists in
  backend/synonym_dict.py, accent-stripped and u/v folded). The data-driven
  threshold alone missed "shall" and "do" on the English corpus, so "what
  shall I do" still linked Hamlet to Bunyan after the previous fix.
- Quotation table builder: two rules tightened after the first English build
  marked Hamlet's "What shall I do?" as strictly quoted by eight Bible verses
  and paired the Faerie Queene's books with each other. An n-gram made only of
  commonplace words now counts toward no rule and no line total (before, the
  commonplace set only guarded the rare single-n-gram rule), and part files of
  one work count as the same work. The English table was taken off production
  until it is rebuilt under these rules; Latin and Greek are rebuilt too.
- Quotation table builder (`scripts/reuse/build_reuse_table.py`): a Greek
  lemma cache whose text_id holds a Greek file name as escaped bytes (eight
  such caches, written under an ASCII locale) crashed the Greek build with
  "surrogates not allowed"; the builder now decodes those ids back to UTF-8
  (the same round trip backend/lemma_cache.py already does) and reports how
  many it repaired.
- The connection gutter's density computation now scores a work's windows
  256 at a time instead of all at once. The old single block cost 2.5 MB per
  window (5 GB for the whole Punica, 11.6 GB for the Vulgate), which is what
  pushed a preview server past its memory caps and what a production worker
  paid on the first open of any large uncached work. Same answer, under
  0.7 GB. Also: the works-route unit test no longer writes the real coverage
  sidecar (it did, through a worktree symlink, on 2026-09-19).
- Navigation inside a text: a thin strip stays at the top of the text column
  with previous and next book, a Go to line box (a locus such as 6.851, or a
  bare line number within the open book) and Back to top, and the book links
  repeat at the end of the text. Until now the only way out of the bottom of a
  long book was a scroll back to the header.
- The side panel (Similar Passages, Verbal Parallels, Translation, Reuse) now
  stays on screen while the page scrolls. Its sticky rule had been cancelled
  by the outer card's overflow clipping since the Reader shipped, so deep in a
  text the panel sat above the fold and looked absent.

### Infrastructure
- The Python test workflow on main had failed since the Theme Search re-ranker
  merged: the security scan flagged the re-ranker client's URL open. The client
  now refuses a THEME_READER_URL without an http or https scheme and the scan
  line is marked as checked. No behaviour change for the configured service.

### Reader
- Similar Passages in the Reader showed the raw work id ("quintus_smyrnaeus.fall_of_troy")
  instead of a proper title. The passage index already sends author, title and
  display_name from `get_text_metadata` -- the same source Browse Corpus and
  Theme Search use -- but the Reader's card built its own rough label from the
  id instead of reading them. It now reads `display_name`, falling back to the
  old label only for a response that predates the field.
- Corpus-wide reuse table and "Reuse" tab: a small mark beside a line the
  corpus repeats verbatim elsewhere ("quoted in N works" on hover) opens a
  new Reuse tab beside Similar Passages, Verbal Parallels and Translation,
  listing the repeating lines grouped by work, newest-first by author date
  where known. Built from `scripts/reuse/build_reuse_table.py --language la`
  (ported from the `research/reuse_table/` prototype, containment-gated
  n-gram matching, see `research/reuse_table/REPORT_2026-09-18.md`), reading
  `texts/la/` as the live corpus so retired files are excluded automatically;
  writes `cache/reuse_pairs/la.db`. First run: 679 works, 516,458 lines,
  52,855 pairs kept in 419s under a 12G cap (98 live files skipped, Gellius
  among them, because the loader guessed the plain `<work>.json` cache
  filename instead of resolving the hashed name). Fixed to call
  `backend.lemma_cache.get_cached_units` and rebuilt: 777 works, 652,003
  lines, 62,265 pairs kept in ~30 minutes, 0 works skipped for missing
  cache; see docs/DATA_OPERATIONS.md and
  `research/reuse_table/REPORT_2026-09-18_production_build.md`. New endpoints
  `GET /api/reuse/line` and `GET /api/reuse/marks`
  (`backend/reuse_table.py`, `backend/blueprints/reuse.py`), registered
  site_only in `mcp_manifest.py`. Backend tests
  (`tests/test_reuse_routes.py`) and Vitest
  (`client/src/components/reader/ReuseTab.test.jsx`,
  `TextPane.reuse.test.jsx`). Help page: new Reuse paragraph under the
  Reader topic.

### Theme Search
- #388 The list of covered works is reachable, not just a checkbox in Browse
  Corpus: `/corpus?theme=1&language=la` opens Browse Corpus with the filter
  and language already set, with a heading, a Copy list button, and a
  Download list button for the works on screen. The Help page's Theme
  Search topic links to it, and the Theme Search page itself shows how much
  of the current language it reaches, with the same link (only when exactly
  one of the four Browse Corpus languages is selected). Verified against
  production: 765 of 782 Latin works covered, computed identically by both
  pages off one shared helper (`client/src/utils/passageCoverage.js`); a
  new App-level test confirms the `/corpus` deep link's query string
  survives the rewrite to the real route, `/browse`.
- The covered-works link (#388, above) only showed with exactly one of the
  four Browse Corpus languages selected, so the default "All languages"
  view had no link at all. The line under the language row now always
  shows: the per-language sentence stays for one covered language, a
  summed sentence ("Theme Search covers N works in 4 languages") for the
  default or several languages picked together, and a fixed sentence for
  a language Browse Corpus doesn't index (Hebrew, Persian, Urdu). The link
  always goes to the Latin list, `/corpus?theme=1&language=la`. Review
  follow-up: the single-covered-language sentence was still gated on
  `coverage.total > 0`, so a covered language with a zero or not-yet-loaded
  count rendered none of the three sentences; it now shows a loading
  sentence while unresolved and the fixed four-language sentence if the
  count resolves to zero. The summed fetch also used to run on every
  mount regardless of the picker; it now runs only the first time the
  summed or fixed sentence is actually needed, and `language`'s initial
  value is read synchronously from a shared link's `languages=` param
  (rather than set later in an effect) so that check is accurate on the
  very first render.

### Corpus
- Retire the Eugippius duplicate and resegment Ennodius Book 2 (batch 3):
  `eugippius.excerpta_ex_operibus_augustini` (correctly spelled, but drops
  the real Augustine wording for 183 of 390 excerpts in favor of one-line
  summaries) is retired; `eugippius.exerpta_ex_operibus_augustini`
  (misspelled filename, kept, has complete text for all 390) gets its
  displayed title corrected in code so the misspelling never surfaces.
  `magnus_felix_ennodius.carmina` (152 Book 2 poems stored one whole poem
  per line) is retired and replaced by `magnus_felix_ennodius.carmina_2`,
  rebuilt at proper one-verse-per-line granularity directly from the
  edition's own EpiDoc XML source, which also recovers a poem missing from
  the old file and drops a miscoded apparatus line. See
  docs/DATA_OPERATIONS.md for the excerpt-containment check, the
  verse-by-verse verification, and the registries edited. Archived:
  `~/tesserae-backups/retired_duplicates_2026-09-19b/`.
  Also checked whether the Sodoma and Iona poems, each transmitted under
  both a Cyprian and a Tertullian attribution, are duplicate copies:
  `tertullian_pseudo.de_sodoma`/`cyprian_pseudo.sodoma` and
  `tertullian_pseudo.de_iona_propheta`/`cyprian_pseudo.de_iona` both run
  around 53% word-chunk containment (well below the 90%+ seen for genuine
  same-edition duplicates elsewhere in this document, and the differences
  are word-choice-level, not OCR-level), so both pairs are kept as distinct
  recensions rather than deduplicated. Removed three orphaned
  `backend/text_sources.json` citation entries found while checking
  credits for this comparison.
  Also preserved the two Book 1 prose items flagged when the whole-poem
  file was retired: they turn out to be prose prefaces ("Dictio Ennodi
  diaconi quando de Roma rediit" and "Fausto Praefatio") attached to poems
  6 and 7, whose verse is already covered by `ennodius.carmina.tess`; the
  prefaces themselves are not duplicated anywhere, so they are kept in a
  new file, `magnus_felix_ennodius.carmina_1_praefationes.tess` (2 lines).

- Retire two more duplicate Latin files (batch 2):
  `juvencus_caius_vettius_aquilinus.evangeliorum_libri_quattuor` (whole
  books stored one per line; `juvencus.historia_evangelica` already
  carries the same poem at per-verse granularity) and
  `pseudo_cyprian.carmina` (a six-poem bundle; five of its six poems
  already exist as separate, per-verse `cyprian_pseudo.*` files, kept).
  Also dropped a stale `data/text_genres.csv` row and a stale
  `backend/text_sources.json` entry left over from the 2026-09-18 batch,
  for a file already gone. See docs/DATA_OPERATIONS.md for the containment
  checks and the registries edited. Archived:
  `~/tesserae-backups/retired_duplicates_2026-09-19/`.

- Retire 40 duplicate Latin files, rebuild Martial from the per-book files:
  `martial.epigrams` and its 14 `.part.N` files, missing dozens of epigrams
  per book, are rebuilt from the 14 `martialis.epigrammata_N` files that
  held the complete text (6,399 verse-lines to 9,375); those 14 per-book
  files and 26 other duplicate or stray files are retired (40 total; see
  docs/DATA_OPERATIONS.md for why the file count and the "33" the source
  report used disagree, a count the merge commit's own title (`de8863e`,
  "(#389)") carried forward unchanged). Archived, not deleted outright:
  `~/tesserae-backups/retired_duplicates_2026-09-18/`.

- #390 Fixed the coverage list going blank mid-deploy. Right after a deploy
  reload, each Apache worker loads the 2GB passage index on its first
  request (about 90 seconds), and `/api/passages/works` used to answer
  slow or empty during that window, which Browse Corpus and Theme Search
  both read as "0 of 782 works are covered" -- indistinguishable from a
  real gap. The route now reads a small `works_by_language.json` sidecar
  next to the index first, falling back to loading the full index only
  when that file is missing or stamped with a different index version;
  the sidecar is written by the index merge script
  (`scripts/merge_index.py`) and, as a backstop, by whichever worker loads
  the index first. On the client, both pages retry a failed or empty
  coverage fetch once at +3s and once more at +10s, and show "Theme
  Search coverage is loading" instead of asserting "0 of N" while that is
  still unresolved.
- Theme Similarity Map: a "Similarity Map" tab beside Theme Search showing how
  strongly authors, works, centuries or genres connect to one another,
  built from the same passage-index description embeddings Theme Search
  and Similar Passages already use (`backend/connections_map.py`,
  `scripts/build_connections_map.py`). Canvas heatmap, click a cell for
  the work pairs behind it, click a work pair for the strongest passage
  pairs, click a passage pair to open the Reader. Translation pairs (the
  same text in two languages) are flagged two ways -- a curated list
  (`data/translation_pairs.json`, 730 pairs) and a
  heuristic (window-order correlation) -- and hidden by default. New
  routes `/api/passages/map`, `/api/passages/map/cell`,
  `/api/passages/map/pair`, `/api/passages/map/work`, all site-only in
  `backend/blueprints/mcp_manifest.py` (read-only picture of an existing
  signal, not a new tool a connector caller needs). Help page: a
  paragraph under Theme Search.
- Similarity Map details settled on the preview (2026-09-19 to 20):
  authors in chronological order, log colour scale with a "relative to
  size" mode, hover highlights the row and column and boxes both names,
  frozen column headers, drill-down work by work, then book by book, then
  passages, with the browser's Back button unwinding each step; a "Map
  built <date>" footer with a "Refresh map" button instead of any notice
  that the stored map is older than the corpus (the API still reports it
  as `stale` for operators; `?refresh=1` clears the process caches). Help
  page section "The Similarity Map".

### Data operations
- Corpus connections map cache built for the first time
  (`cache/connections_map/<index_fingerprint>.db`, detail in
  docs/DATA_OPERATIONS.md, 2026-09-19).

## 2026-09-18

### Theme Search
- #382 The re-ranker: a small model trained once on 32,000 readings by a paid
  model reads the top hundred results against the query and re-orders
  them. Judged precision in the top ten on sixteen test themes rises from
  0.42 to 0.59 (the paid reader itself reaches 0.71); every scene query
  and every sealed Curtius topos improved. It runs as its own service
  (`services/reader_server.py`, port 8091, the pattern of the query
  encoder) so the web application never loads the model, adds about three
  seconds to a first-page search, and when it is down or slow the page
  comes back in index order with no error. `?reader=0` shows the old
  order. The reproducible citation names the re-ranker's version.
  Records: evaluation/theme_benchmark/distill_train/REPORT.md.

- Query expansion removed from Theme Search retrieval (`find_by_text`
  defaults to `expand=False`): measured no effect on 15 of 16 test queries
  and, on the one it touched, it pushed a right answer out of the top
  hundred before the reader ever saw it
  (evaluation/theme_benchmark/expansion_test/REPORT.md). Help page's
  reading-step figures corrected from 42/59 percent, measured on a
  different candidate set, to the live page's own 29/43 percent on the
  same sixteen test themes.
- #385 Help: names are precise and paraphrases broad in Theme Search, and
  what to type when a search finds little (from a user report).
- #383 Browse Corpus marks every work Theme Search covers with a "Theme
  Search" badge, shows how many of a language's works are covered, and can
  list only those; the Help page says what the index holds.

### Data operations
- Planned: `scripts/precompute_passage_density.py` warms the Reader gutter's
  passage-density cache (`cache/passage_density/`) and, with `--lexical`, the
  lexical-density cache (`cache/lexical_density/`) for every work in the
  passage index, so a first Reader open of a large work no longer pays the
  ~100s/1.4 GB the live `/api/passages/density` computation costs on an
  Apache worker. Not yet run against the production index (detail in
  docs/DATA_OPERATIONS.md).
- The re-ranker service installed and switched on (detail in
  docs/DATA_OPERATIONS.md, 2026-09-18).

## 2026-09-16

### Corpus
- #380 Milton, Paradise Lost: every book now runs from line 1. The file
  had begun each book at 2 with a duplicated number a few lines in, so
  the opening lines were cited one too high and Verity's notes missed
  them; a blank row in Book 4 is gone. `scripts/corpus/apply_paradise_lost_numbering.py`
  brought the stores into line (data operation below) and
  `rekey_verity_paradise_lost.py` re-keyed the commentary.
- #378 Wordsworth, The Prelude (1850): Books XIII and XIV get their own
  numbers. The file had run them together under Book XII, so a line of the
  Snowdon ascent read "Prelude 12.900". Part files 13 and 14 added, part 12
  cut to Book XII; `scripts/corpus/apply_prelude_books.py` brought the
  passage index and the English index into line (data operation below).

### Data operations
- Paradise Lost refs remapped in the passage index (69 windows, 138 line
  refs, 2 blank rows dropped), English lemma caches and index updated for
  the thirteen files.
- The Prelude's refs remapped in the passage index (197 whole-work windows,
  192 part windows moved to the new parts, ids kept in embedding order),
  English lemma caches rebuilt (139 had been missing), English index
  updated for the four files with document frequency rebuilt.

## 2026-09-13

### Help
- Help gains "How well does it work?": one dated, measured figure per
  search and language (Latin, Greek, Coptic, Hebrew, English, Cross-Language,
  Theme Search), with "not measured" where that is the truth, and a
  standing invitation under each language for specialists' feedback and
  help; articles with full details are noted as in preparation.

### Corpus
- Lucan, Bellum Civile: six misreadings in the whole-work file corrected
  from its book files ("vitum" to "victum", "Tentates" to "Teutates" and
  four more); whole and books now agree line for line.
- Lucretius, De Rerum Natura: the six book files, which came from a
  different (Latin Library) edition with transposed lines, are regenerated
  from the Perseus whole-work file (Leonard), and the whole file's tags
  take the site's usual form "lucr. 1.1". One edition, one citation form.
  `scripts/corpus/apply_lucretius_lucan_editions.py` brings the passage
  index, the translation map and cached results into line.

### Fixes
- #375 Lemma cache saves write beside the file and rename over it, and a
  failed save is logged and counted as an error; files owned by another
  account had made saves fail silently.

### Data operations
- Document frequency restored to the canonical one-document-per-work rule
  in the Latin and Greek indexes (book files collapse to their base work;
  Latin 782 works, Greek 853). The stale-entry drop of the day before had
  recomputed it per file. Scripts touching the table now all call
  `build_lemma_doc_freq`. Found on the way: the book files of Lucretius and
  of Lucan come from a different edition than their whole-work files.

## 2026-09-12

### Corpus
- #371 Repaired malformed line tags in 54 files (double space, doubled
  period: `<sal.  Cat..58.15>` is now `<sal. Cat. 58.15>`), 32,256 tags,
  text unchanged; `tests/test_tess_tags_clean.py` lints every corpus file.
- #372 `scripts/corpus/repair_ref_tags.py`: fixes from the production run
  (atomic writes, unique backup stamps, duplicate-heading handling).

### Data operations
- The same repair applied to every store that had copied the raw tags:
  lemma caches, Latin and Greek inverted indexes, passage index
  (descriptions and window texts), 41 translation maps, one cached result.
- Stale index entries dropped: 33 Greek (old Septuagint leftovers, retired
  duplicates, renamed Philo works) and 1 English.
  `scripts/corpus/drop_stale_index_entries.py`.
- Rare-bigram caches rebuilt from the corpus for Greek (610 to 900
  documents) and Latin (899 to 812; retired duplicates no longer counted).
  `scripts/corpus/rebuild_bigrams.py`.

### Decisions
- Poem-level book files (Catullus, Horace, Juvenal, Vergil and others; 178
  files) stay out of the inverted index: indexing them beside the whole
  works would inflate document frequencies (2026-09-12).

## 2026-09-11

### Ports from the preview branch (general improvements, no new language)
- #367 Fusion-route fixes (context confirmation once per search, compute at
  the storage cap, meter decided server-side); Tessa reads the top 25, 100
  or all loaded parallels and says so; Cite button with a reproducible
  reference, MLA and Chicago, and a corpus-version stamp on fusion and
  Theme Search responses; interface audit (contrast, one focus ring, phone
  tab-strip fade, link previews, page titles, Theme Search query in the
  address with Copy link, screen-reader labels); Theme Search offers any
  set of languages.
- #368 Reader on phones (bottom sheet, tap to select), long texts drawn in
  1,000-line stretches, selection fixes; #370 hotfix limits the Reader's
  index-lemma shortcut to Persian, Urdu and Arabic after it changed Latin
  results.
- #369 Scorer: a synonym pair scores in the dictionary channel again
  (benchmark 781 to 788 of 862).

### Connector
- #366 References are cleaned before the connector shows them, and
  passage lookups accept the cleaned form.

## 2026-09-10

### Corpus
- #360 Curtius batch: Greek Anthology (16 books), Tiberianus, Pentadius,
  Prudentius Cathemerinon, Matthew of Vendome, Geoffrey of Vinsauf,
  Eberhard the German, Peter Riga, complete Carmina Burana, Aelian re-cut
  by sentence; Greek lemma-cache normalisation fixed.
- #362 45 duplicate texts retired (weaker copy of each pair).
- #363 Paton's Greek Anthology translation aligned (76.5%); #365 Pope's
  Prudentius aligned (99.4%); #364 Aeschines Against Ctesiphon trimmed to
  the speech.

### Assistant and connector
- #355 to #359 Tessa prose and guards (plain verdict words, no arithmetic,
  no speculation about access, cleaner citations, caveat wording).
- #361 Connector parity with the site, with a parity test.

---

# Earlier (January to February 2026, as first written)

## Published (January 26, 2026)

Initial public release of Tesserae V6 at https://tesserae-v-6.replit.app

### Features
- Phrase search with V3-style scoring (IDF + distance penalties)
- Corpus-wide line search across 800,000+ indexed lines
- Rare word pairs search with bigram frequency analysis
- Rare words explorer with dictionary definitions
- Cross-lingual search (Greek-Latin) using SPhilBERTa embeddings
- Intertext repository for saving and sharing discovered parallels
- User authentication via Replit OpenID Connect with ORCID linking
- Metrical scansion display from MQDQ/Pede Certo data
- Text viewer with highlighted matches
- CSV export for search results
- Saved searches (localStorage)
- Shareable search URLs

### Corpus
- 1,444+ Latin texts
- 650+ Greek texts
- 14+ English texts

---

## Pending

Changes made after the January 26, 2026 release, awaiting next deployment:

### Fusion Search (February 21–22, 2026)
- **9-channel fusion search** available as "Fusion — All Channels (best recall)" in match type dropdown
- Combines lemma, lemma_min1, exact, edit_distance, sound, semantic, dictionary, syntax, and rare_word channels
- Weighted score fusion with convergence bonus (Config D weights)
- Two-pass line/window architecture: line pass (all 9 channels) + window pass (4 channels: lemma, lemma_min1, rare_word, dictionary) for enjambed allusions
- Syntax channel restored using syntax_latin.db (542K pre-parsed lines, lemma-inverted-index pruning)
- SSE streaming with per-channel progress updates
- Channel badges on results showing which channels found each pair
- Fused score display and sorting
- Per-channel result capping (top 50K per channel before fusion)
- Internal parallelization of edit_distance and sound channels (8 worker processes)

### Fixes
- Rare Words Explorer: Fixed asterisk display issue in lemma column
- Rare Words Explorer: Added author and work columns (previously empty)
- Rare Words Explorer: Added clickable links to text viewer for each location
- Corpus-wide line search: Fixed highlighting to show all matched word forms (not just exact lemma matches)
- Rare Words Explorer (Greek): Added diacritics lookup for Greek lemmas using corpus text forms
- Repository: Fixed word highlighting using platform-standard u/v normalization (consistent with matcher.py)
- Rare Words Explorer: Fixed "First Work" column to show properly capitalized work title (client-side formatting)

### Enhancements
- Repository: Added submitter attribution showing name AND ORCID when both available
- About page: Added automatic "Last Updated" date (reads from git)
- Created CHANGELOG.md for version tracking
- Enhanced article methods draft with feature examples and benchmark testing sections
- Repository: Simplified status system (flagged/normal instead of pending/confirmed)
- Repository: Added hierarchical "By Work" browse view (Language→Author→Work)
- Repository: Added flag toggle button for logged-in users
- Repository: Added 500-character limit on contributor notes
- Rare Words Explorer: Mobile-responsive layout with compact headers

### Documentation
- docs/ARTICLE_METHODS_DRAFT.md: Comprehensive methods article featuring Vergil-Lucan parallel case study

---

## Version History

| Version | Date | Notes |
|---------|------|-------|
| 6.0 | January 26, 2026 | Initial public release |
