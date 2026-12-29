/**
 * The Theme Search results file. A user keeping a record of a search needs the
 * facts that cite and rerun it above the rows, and the rows in the order shown.
 */
import { describe, expect, it } from 'vitest';
import { buildResultsCsv, csvCell, confidenceText, fileStem, passageRow, PASSAGE_COLUMNS, whenText } from './themeResultsCsv';

describe('the results file', () => {
  it('opens with the two-cell facts, a blank row, the headings and the rows, with a byte-order mark', () => {
    const csv = buildResultsCsv({
      head: [['Tesserae Theme Search', ''], ['Question', 'teach'], ['Scope', 'One text'],
        ['Note', 'No passage stands far above the rest, so the order is less certain.']],
      columns: PASSAGE_COLUMNS,
      rows: [passageRow({ author: 'Lucretius', title: 'De Rerum Natura, Book 5', ref_start: 'lucr. 5.49',
        ref_end: 'lucr. 5.60', score: 0.8152, strong: false, gist: 'A sage, "the teacher", is praised.' }, 1)],
    });
    expect(csv.charCodeAt(0)).toBe(0xFEFF);
    const lines = csv.slice(1).split('\r\n');
    expect(lines[0]).toBe('Tesserae Theme Search,');
    expect(lines[1]).toBe('Question,teach');
    expect(lines[3]).toBe('Note,"No passage stands far above the rest, so the order is less certain."');
    expect(lines[4]).toBe('');
    expect(lines[5]).toBe('position,author,work,reference start,reference end,score,strong,description');
    expect(lines[6]).toBe('1,Lucretius,"De Rerum Natura, Book 5",lucr. 5.49,lucr. 5.60,0.8152,no,"A sage, ""the teacher"", is praised."');
    expect(lines[7]).toBe('');
  });

  it('quotes only cells that need it', () => {
    expect(csvCell('plain')).toBe('plain');
    expect(csvCell('a, b')).toBe('"a, b"');
    expect(csvCell('say "so"')).toBe('"say ""so"""');
    expect(csvCell(null)).toBe('');
  });

  it('names the confidence by the page label and the route level', () => {
    expect(confidenceText('low', 'Closest passages')).toBe('Closest passages (low)');
    expect(confidenceText('strong', 'Strong match')).toBe('Strong match (strong)');
    expect(confidenceText(undefined, undefined)).toBe('not rated');
  });

  it('writes the moment in local time with its zone and in UTC', () => {
    const t = whenText(new Date('2026-12-29T16:05:00Z'));
    expect(t).toMatch(/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}.* \(2026-12-29T16:05:00\.000Z UTC\)$/);
  });

  it('makes a file stem from the question', () => {
    expect(fileStem("Pliny's wife Calpurnia")).toBe('pliny-s-wife-calpurnia');
    expect(fileStem('')).toBe('search');
  });
});
