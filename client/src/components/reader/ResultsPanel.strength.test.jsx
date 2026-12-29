/**
 * The Similar Passages tab says how strong its list is.
 *
 * A user reading Pliny's Letters found the Similar passages "random" (a report
 * of 28 December 2026). Every one of the lists checked that day stood below
 * the route's strong line, and the panel said nothing about it, so the list
 * read as a list of parallels. A sentence above the list now gives the count
 * of strong matches, the lift of the closest and where strong begins, and says
 * when none is strong.
 */
import { describe, expect, it, vi, afterEach } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import ResultsPanel, { similarStrengthText } from './ResultsPanel';

const UNITS = [{ ref: 'plin. ep. 1.1.1', text: 'Frequenter hortatus es ut epistulas colligerem.' }];

function hit(strongFlags, lift) {
  return {
    source: { id: 'src', work: 'pliny.letters', display_name: 'Pliny the Younger, Letters' },
    results: strongFlags.map((strong, i) => ({
      id: `w${i}`, language: 'la', work: `author${i}.work`, display_name: `Author ${i}, Work`,
      ref_start: `${i + 1}.1`, score: 0.8 - i * 0.01, strong, gist: 'A letter opens.',
    })),
    confidence: { top: 0.8, baseline: 0.8 - lift, lift, strong_lift: 0.09 },
  };
}

function mount(response) {
  global.fetch = vi.fn(() => Promise.resolve({ json: () => Promise.resolve(response) }));
  render(
    <ResultsPanel
      selection={{ refStart: 'plin. ep. 1.1.1', refEnd: 'plin. ep. 1.1.1', startIdx: 0, endIdx: 0 }}
      language="la" work="pliny.letters.tess" units={UNITS} onOpenPassage={vi.fn()} initialTab="similar"
    />,
  );
}

afterEach(cleanup);

describe('the strength line of the Similar Passages tab', () => {
  it('says when none of the passages is strong, with the lift of the closest', async () => {
    mount(hit([false, false, false], 0.0612));
    const line = await screen.findByTestId('similar-strength');
    expect(line).toHaveTextContent('None of these 3 passages is a strong match.');
    expect(line).toHaveTextContent('The closest stands 0.061 above the typical score of the index, and strong begins at 0.090.');
    expect(line).toHaveTextContent('nearest passages in content, not recorded parallels');
  });

  it('counts the strong matches when there are some', async () => {
    mount(hit([true, true, false], 0.1204));
    const line = await screen.findByTestId('similar-strength');
    expect(line).toHaveTextContent('2 of these 3 passages are strong matches');
    expect(line).toHaveTextContent('0.120 above');
  });

  it('leaves out the strong line when an older response has none', () => {
    const text = similarStrengthText({ results: [{ strong: false }], confidence: { lift: 0.05 } });
    expect(text).toBe('This one passage is not a strong match. The closest stands 0.050 above the typical score of the index. It is the nearest passage in content, not a recorded parallel.');
  });
});
