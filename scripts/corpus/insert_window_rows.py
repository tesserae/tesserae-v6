#!/usr/bin/env python3
"""Insert staged passage windows' wording into window_texts.db.

The window text store (`window_texts` table: id, language, work, ref_start,
ref_end, text) holds the wording Theme Search and Similar Passages show for
each indexed window. When windows are appended to the passage index from a
staged windows.jsonl (as the poem windows of 29 November 2026 were), their
rows go in with this script. The per-line `lines` table is untouched: the
lines of these works already exist there.

Only the windows named in --ids (the ids that actually received a vector and
a description, e.g. the --vector-ids file of apply_passage_rows.py) are
written, so a window whose description failed stays out of both stores.

A dated copy of the store is made first (`window_texts.db.bak-<tag>`).
Writing under /var/www needs --production, as a guard against running on the
live store by accident.

Usage:
  python3 -I scripts/corpus/insert_window_rows.py --db data/passage_index/window_texts.db \
      --windows windows.jsonl --ids vec_ids.json --tag poem-20261129 [--production]
"""
import argparse
import json
import os
import shutil
import sqlite3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', required=True)
    ap.add_argument('--windows', required=True, help='windows.jsonl: id, language, work, ref_start, ref_end, text')
    ap.add_argument('--ids', required=True, help='JSON list of the ids to write')
    ap.add_argument('--tag', required=True, help='suffix of the backup copy')
    ap.add_argument('--production', action='store_true', help='allow a path under /var/www')
    a = ap.parse_args()
    if '/var/www/' in os.path.abspath(a.db) and not a.production:
        raise SystemExit('refusing to write under /var/www without --production')
    want = set(json.load(open(a.ids)))
    rows = []
    for line in open(a.windows, encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            if r['id'] in want:
                rows.append((r['id'], r['language'], r['work'], r['ref_start'], r['ref_end'], r['text']))
    missing = want - {r[0] for r in rows}
    if missing:
        raise SystemExit(f'{len(missing)} ids have no window in {a.windows}, e.g. {sorted(missing)[:3]}')
    bak = f'{a.db}.bak-{a.tag}'
    if not os.path.exists(bak):
        shutil.copy2(a.db, bak)
        print('backup', bak, flush=True)
    con = sqlite3.connect(a.db)
    before = con.execute('select count(*) from window_texts').fetchone()[0]
    present = sum(1 for (i,) in con.execute('select id from window_texts') if i in want)
    con.executemany('INSERT OR REPLACE INTO window_texts VALUES (?,?,?,?,?,?)', rows)
    con.commit()
    after = con.execute('select count(*) from window_texts').fetchone()[0]
    con.close()
    print(f'window_texts rows {before:,} -> {after:,} ({len(rows):,} written, {present:,} of them already present)', flush=True)
    if after != before + len(rows) - present:
        raise SystemExit('row count does not add up')


if __name__ == '__main__':
    main()
