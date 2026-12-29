# Reader parallels: ten passages from a user, 28 December 2026

A standing test of the Reader's side panel, built on 29 December 2026 from
the assessment of ten passages a user reported on 28 December: Pliny,
Letters 1.1, 4.19, 6.16, 8.8 and 10.96, and Aeneid 1.1, 2.1, 4.1, 6.1 and
12.1. Each Pliny letter gives two selectable units (the salutation line, .0,
and the first section, .1), so `probes.json` holds fifteen probes.

Each probe has the unit's reference and text, the three requests the panel
sends (Similar passages, Verbal parallels, Reuse), the Similar passages list
and the Verbal parallels list of 28 December 2026 as the baseline (code
c0f17318, the Verbal parallels list then being the first 50 qualifying lines
in file order), and the Verbal parallels list of 29 December 2026 after pull
request 1424, which ranks every candidate line before the cut. The full live
responses are kept outside the repository, in the project's private working
notes (research/plans/feedback_2026-12-28/issue34/raw/ and
issue39/after_1424/ on the server), because they run to several megabytes.

The `expected` list of each unit is empty. It waits for a reader to name the
parallels a commentary or their own reading would expect. The measure
proposed is the share of those among the first 15 Similar passages and the
first 50 Verbal parallels, before and after a change, with the same requests
rerun. `grades` is empty in every probe and takes, per listed result, yes,
partly or no with the grader's initials and the date.
