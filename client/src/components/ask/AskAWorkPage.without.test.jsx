/**
 * The "Without" field of the one-text Theme Search page (2026-12-29): the
 * terms go to the route, the address carries them, and the page says how many
 * passages were left out.
 */
import { describe, expect, it, vi, beforeEach, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import AskAWorkPage from './AskAWorkPage';
import { resultsHead, withoutLine } from '../passages/ThemeSearchPage';
import { mockResponse } from '../../test/mockResponse';

const TEXTS = [
  { id: 'pliny_the_younger.letters.tess', author: 'Pliny the Younger', title: 'Letters', work: 'Letters', is_part: false },
];
const RESULTS = [
  { id: 'w1', work: 'pliny_the_younger.letters', language: 'la', ref_start: 'plin. ep. 6.4', ref_end: 'plin. ep. 6.5', score: 0.85, strong: true, gist: 'To Calpurnia.' },
  { id: 'w2', work: 'pliny_the_younger.letters', language: 'la', ref_start: 'plin. ep. 7.5', ref_end: 'plin. ep. 7.6', score: 0.83, strong: true, gist: 'Longing for his wife.' },
];

beforeEach(() => {
  window.history.replaceState({}, '', '/theme-search?scope=one');
  window.localStorage.clear();
  window.HTMLElement.prototype.scrollIntoView = vi.fn();
  global.fetch = vi.fn((url) => {
    const u = String(url);
    const body = u.startsWith('/api/texts') ? TEXTS
      : u.startsWith('/api/passages/works') ? { works: ['pliny_the_younger.letters'] }
      : u.startsWith('/api/passages/theme-search')
        ? { query: 'wife', results: RESULTS, confidence: { level: 'moderate', fitted: 'x' }, note: 'n',
            without: { terms: ['Trajan'], dropped: 8 } }
      : u.startsWith('/api/passages/lines') ? { lines: [] }
      : { available: false, results: [] };
    return Promise.resolve(mockResponse({ ok: true, json: () => Promise.resolve(body) }));
  });
});
afterEach(cleanup);

async function pick(name, label) {
  fireEvent.click(await screen.findByRole('combobox', { name }));
  fireEvent.pointerDown(within(screen.getByRole('listbox', { name })).getByRole('option', { name: label }));
}

describe('the Without field', () => {
  it('sends the terms, carries them in the address and says how many were left out', async () => {
    render(<AskAWorkPage />);
    await pick('Author', 'Pliny the Younger');
    await pick('Work', 'Letters');
    fireEvent.change(screen.getByPlaceholderText(/a subject in plain words/), { target: { value: "Pliny's wife Calpurnia" } });
    fireEvent.change(screen.getByLabelText('Without'), { target: { value: 'Trajan' } });
    fireEvent.click(screen.getByRole('button', { name: 'Go' }));
    await waitFor(() => expect(global.fetch.mock.calls.map((c) => String(c[0]))
      .some((u) => u.startsWith('/api/passages/theme-search') && u.includes('&without=Trajan'))).toBe(true));
    expect(await screen.findByTestId('ask-without')).toHaveTextContent('8 passages left out by Without: Trajan.');
    expect(window.location.search).toContain('without=Trajan');
  });

  it('an empty field sends nothing', async () => {
    render(<AskAWorkPage />);
    await pick('Author', 'Pliny the Younger');
    await pick('Work', 'Letters');
    fireEvent.change(screen.getByPlaceholderText(/a subject in plain words/), { target: { value: 'wife' } });
    fireEvent.click(screen.getByRole('button', { name: 'Go' }));
    await waitFor(() => expect(global.fetch.mock.calls.map((c) => String(c[0]))
      .some((u) => u.startsWith('/api/passages/theme-search'))).toBe(true));
    const themeCall = global.fetch.mock.calls.map((c) => String(c[0])).find((u) => u.startsWith('/api/passages/theme-search'));
    expect(themeCall).not.toContain('without');
    expect(window.location.search).not.toContain('without');
  });
});

describe('the words and the file', () => {
  it('phrases the dropped count', () => {
    expect(withoutLine({ terms: ['Trajan'], dropped: 8 })).toBe('8 passages left out by Without: Trajan.');
    expect(withoutLine({ terms: ['Trajan', 'wife'], dropped: 1 })).toBe('1 passage left out by Without: Trajan, wife.');
    expect(withoutLine({ terms: ['Trajan'], dropped: 0 })).toBe('No passage left out by Without: Trajan.');
    expect(withoutLine(undefined)).toBe('');
  });

  it('the results file records the field and the count', () => {
    const head = resultsHead({ question: 'q', scope: 'One text', language: 'Latin', texts: 't', confidence: 'c', note: '', shown: 17,
      without: { terms: ['Trajan'], dropped: 8 } });
    expect(head.find(([k]) => k === 'Without')[1]).toBe('Trajan');
    expect(head.find(([k]) => k === 'Left out by Without')[1]).toBe(8);
    const none = resultsHead({ question: 'q', scope: 'One text', language: 'Latin', texts: 't', confidence: 'c', note: '', shown: 25 });
    expect(none.find(([k]) => k === 'Without')).toBeUndefined();
  });
});
