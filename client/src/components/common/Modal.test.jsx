/**
 * Typing inside a dialog keeps the focus where the user put it.
 *
 * A user registering a parallel reported that the annotation box threw him
 * out while he typed (2026-12-28). The dialog's focus effect depended on onClose, which
 * callers pass as a new inline function on every render, so each keystroke
 * (which updates state and renders again) re-ran the effect and moved the
 * focus to the Close button. This test types a sentence into a textarea
 * inside the dialog, through a parent that passes an inline onClose and
 * re-renders on every change, and checks that the focus stays and the text
 * arrives whole.
 */
import { useState } from 'react';
import { describe, expect, it, afterEach } from 'vitest';
import { cleanup, render, screen, fireEvent } from '@testing-library/react';
import Modal from './Modal';

function Harness() {
  const [open, setOpen] = useState(true);
  const [notes, setNotes] = useState('');
  return (
    <div>
      <span data-testid="state">{open ? 'open' : 'closed'}</span>
      <Modal isOpen={open} onClose={() => { setOpen(false); setNotes(''); }} title="Save Parallel">
        <textarea
          aria-label="Notes"
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
      </Modal>
    </div>
  );
}

afterEach(cleanup);

describe('Modal', () => {
  it('keeps the focus in a textarea while the user types, with an inline onClose', () => {
    render(<Harness />);
    const box = screen.getByLabelText('Notes');
    box.focus();
    expect(document.activeElement).toBe(box);
    const sentence = 'The echo of Aeneid 1.1 here is deliberate, and the next line confirms it.';
    let typed = '';
    for (const ch of sentence) {
      typed += ch;
      fireEvent.change(box, { target: { value: typed } });
      // a space bar on the Close button is what closed the dialog before the fix
      if (ch === ' ') fireEvent.keyDown(document.activeElement, { key: ' ' });
      expect(document.activeElement).toBe(box);
    }
    expect(box.value).toBe(sentence);
    expect(screen.getByTestId('state').textContent).toBe('open');
  });

  it('still closes on Escape with the latest onClose', () => {
    render(<Harness />);
    const box = screen.getByLabelText('Notes');
    box.focus();
    fireEvent.change(box, { target: { value: 'a note' } });
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.getByTestId('state').textContent).toBe('closed');
  });
});
