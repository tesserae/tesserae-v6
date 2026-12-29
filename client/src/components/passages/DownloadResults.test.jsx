/**
 * The Download results button and the files the three scopes build. A user
 * keeping a search as it stood on the day needs the opening facts and the rows
 * in the order shown (a report of 29 December 2026).
 */
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import DownloadResults from './DownloadResults';
import { comparePairsCsv, corpusResultsCsv, resultsHead } from './ThemeSearchPage';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe('the Download results button', () => {
  it('builds the file when pressed and hands it to the browser under the given name', () => {
    const blobs = [];
    vi.stubGlobal('URL', { createObjectURL: vi.fn((b) => { blobs.push(b); return 'blob:x'; }), revokeObjectURL: vi.fn() });
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    render(<DownloadResults filename="tesserae-theme-teach.csv" build={() => 'a,b\r\n'} />);
    fireEvent.click(screen.getByRole('button', { name: 'Download results' }));
    expect(blobs).toHaveLength(1);
    expect(click).toHaveBeenCalledTimes(1);
    click.mockRestore();
  });
});

describe('the whole-corpus file', () => {
  it('opens with the question, scope, language, order and rating, then the rows as shown', () => {
    const data = {
      query: 'the death of Augustus', corpus_version: '2026-12-27', note: 'The top passages stand out.',
      confidence: { level: 'moderate' }, reader: { applied: true, model: 'reader-1' },
      results: [
        { author: 'Tacitus', title: 'Annals, Book 1', ref_start: 'tac. ann. 1.5', ref_end: 'tac. ann. 1.6', score: 0.84, strong: true, gist: 'Augustus dies at Nola.' },
      ],
    };
    const csv = corpusResultsCsv({ data, query: 'the death of Augustus', language: 'la,grc', scopeLabel: '', order: 'score', shownRows: data.results });
    const lines = csv.slice(1).split('\r\n');
    expect(lines[1]).toBe('Question,the death of Augustus');
    expect(lines[2]).toBe('Scope,Whole corpus');
    expect(lines[3]).toBe('Language,"Latin, Greek"');
    expect(lines[4]).toBe('Searched in,the whole corpus');
    expect(lines[6]).toBe('Corpus version,2026-12-27');
    expect(lines[7]).toBe('Ranking,"the index score, re-ranked by reader reader-1"');
    expect(lines[8]).toMatch(/^Order shown,/);
    expect(lines[10]).toBe('Confidence,Moderate match (moderate)');
    expect(lines[11]).toBe('Note,The top passages stand out.');
    expect(lines[12]).toBe('Passages shown,1');
    expect(lines[14]).toBe('position,author,work,reference start,reference end,score,strong,description');
    expect(lines[15]).toBe('1,Tacitus,"Annals, Book 1",tac. ann. 1.5,tac. ann. 1.6,0.84,yes,Augustus dies at Nola.');
  });
});

describe('the two-text file', () => {
  it('names the two works and writes one row per pair with both sides', () => {
    const data = {
      work_a: { display_name: 'Vergil, Aeneid' }, work_b: { display_name: 'Lucan, Civil War' },
      confidence: { level: 'low' }, corpus_version: '2026-12-27',
      pairs: [{ score: 0.93, strong: false,
        a: { author: 'Vergil', title: 'Aeneid, Book 1', ref_start: 'verg. aen. 1.81', ref_end: 'verg. aen. 1.92', gist: 'A storm.', language: 'la' },
        b: { author: 'Lucan', title: 'Civil War, Book 5', ref_start: 'luc. 5.597', ref_end: 'luc. 5.608', gist: 'A storm at sea.', language: 'la' } }],
    };
    const lines = comparePairsCsv(data).slice(1).split('\r\n');
    expect(lines[2]).toBe('Scope,Two texts');
    expect(lines[3]).toBe('Language,Latin');
    expect(lines[4]).toBe('Texts compared,"Vergil, Aeneid against Lucan, Civil War"');
    expect(lines[11]).toBe('Pairs shown,1');
    expect(lines[13]).toBe('position,score,strong,author A,work A,reference start A,reference end A,description A,author B,work B,reference start B,reference end B,description B');
    expect(lines[14]).toBe('1,0.93,no,Vergil,"Aeneid, Book 1",verg. aen. 1.81,verg. aen. 1.92,A storm.,Lucan,"Civil War, Book 5",luc. 5.597,luc. 5.608,A storm at sea.');
  });

  it('the shared head records the link of the page', () => {
    window.history.replaceState({}, '', '/theme-search?scope=one&work=lucretius.de_rerum_natura&lang=la&q=teach');
    const head = resultsHead({ question: 'teach', scope: 'One text', language: 'Latin', texts: 'Lucretius, De Rerum Natura', confidence: 'Closest passages (low)', note: '', shown: 25 });
    expect(head.find(([k]) => k === 'Link')[1]).toMatch(/\/theme-search\?scope=one&work=lucretius\.de_rerum_natura&lang=la&q=teach$/);
  });
});
