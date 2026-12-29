# Theme Search: three searches from a user, 28 December 2026

A standing test of Theme Search ranking, built on 29 December 2026 from the
assessment of three searches a user reported on 28 December.

`probes.json` holds three probes. Each has the query, the scope (one text or
the whole corpus), the request the page sends, the right passages as known
now, the known wrong passages, a list marked unconfirmed where a candidate
list came from the book project's assistant and was not checked against the
text, and the baseline: the first 25 results of 28 December 2026 (work,
reference, index score, strong mark, reader score) with the confidence block.
`baseline_2026-12-28/` holds the live responses those lists come from, as
the pages received them (code c0f17318, corpus version 2026-12-27, reader
applied on every page).

The third probe, "death of Augustus", names Cassius Dio 56.29 to 56.31 as
right and outside the corpus on the baseline date, and books 56 to 80 of Dio were
added on 29 December 2026, so a run after that date should find it.

How to measure a change: run the three requests on the same corpus version
and index fingerprint before and after, and count the right passages among
the first 10 and the first 25 and the known wrong passages among the first
10. No grades have been entered. The `grades` field is empty in every probe and takes,
per shown passage, yes, partly or no with the grader's initials and the
date.
