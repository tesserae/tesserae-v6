/**
 * The "Download results" file of Theme Search, one builder for its three scopes.
 *
 * A user writing an article from Theme Search needs to keep each search as it
 * stood on the day, because the lists change when the index changes (a report
 * of 29 December 2026). The file therefore opens with the facts that cite and
 * rerun the search (the question as typed, the scope, the language, the text
 * or texts, the date and time, the corpus version, the link, the confidence
 * rating and its note) and then holds one row per passage shown, in the order
 * shown. It is a CSV, the form the site's other downloads take (Intertext
 * Search's Export CSV, the two-text comparison's file), with a byte-order mark
 * so that Excel reads Greek, Coptic and Persian text as UTF-8. The opening
 * block is written as two-cell rows, so a spreadsheet shows it as a small table
 * above the list, and a blank row separates it from the column headings.
 */

export function csvCell(v) {
  const s = String(v ?? '');
  return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

/** The moment of the search, local time with its zone and the same instant in UTC. */
export function whenText(date = new Date()) {
  const pad = (n) => String(n).padStart(2, '0');
  const local = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} `
    + `${pad(date.getHours())}:${pad(date.getMinutes())}`;
  let zone = '';
  try {
    zone = new Intl.DateTimeFormat(undefined, { timeZoneName: 'short' })
      .formatToParts(date).find((p) => p.type === 'timeZoneName')?.value || '';
  } catch { zone = ''; }
  return `${local}${zone ? ' ' + zone : ''} (${date.toISOString()} UTC)`;
}

/**
 * The file as a string.
 *  head: [[label, value], ...] in the order to print, values may be empty.
 *  columns: the column headings; rows: arrays in the same order.
 */
export function buildResultsCsv({ head, columns, rows }) {
  const lines = [];
  for (const [label, value] of head) lines.push([label, value ?? ''].map(csvCell).join(','));
  lines.push('');
  lines.push(columns.map(csvCell).join(','));
  for (const r of rows) lines.push(r.map(csvCell).join(','));
  return '﻿' + lines.join('\r\n') + '\r\n';
}

/** Hands the text to the browser as a file to save. */
export function saveCsv(filename, csv) {
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

/** The confidence as one cell: the page's label and the route's level. */
export function confidenceText(level, label) {
  if (!level) return 'not rated';
  return label && label.toLowerCase() !== level ? `${label} (${level})` : level;
}

/** A file name from the question: letters and digits kept, the rest a hyphen. */
export function fileStem(text, fallback = 'search') {
  const s = String(text || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-+|-+$/g, '');
  return (s || fallback).slice(0, 60);
}

export const PASSAGE_COLUMNS = ['position', 'author', 'work', 'reference start', 'reference end',
  'score', 'strong', 'description'];

/** One passage of a one-text or whole-corpus list as a row. */
export function passageRow(r, position) {
  return [position, r.author || '', r.title || r.display_name || r.work || '',
    r.ref_start || '', r.ref_end || r.ref_start || '', r.score ?? '',
    r.strong ? 'yes' : 'no', r.gist || ''];
}
