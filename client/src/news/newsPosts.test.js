import { describe, it, expect } from 'vitest';
import { isPostFile, NEWS_POSTS, postBySlug } from './newsPosts.js';

describe('news posts come only from dated files', () => {
  it('accepts YYYY-MM-DD-slug.md and nothing else', () => {
    expect(isPostFile('../../../news/2026-12-20-version-3-blog-on-the-research-page.md')).toBe(true);
    expect(isPostFile('../../../news/README.md')).toBe(false);
    expect(isPostFile('../../../news/notes.md')).toBe(false);
    expect(isPostFile('../../../news/2026-12-20.md')).toBe(false);
    expect(isPostFile('../../../news/2026-12-20-draft.txt')).toBe(false);
  });

  it('does not publish news/README.md, which sits in the folder', () => {
    expect(postBySlug('README')).toBeNull();
    for (const post of NEWS_POSTS) {
      expect(post.date).toMatch(/^\d{4}-\d{2}-\d{2}$/);
      expect(post.slug).not.toBe('README');
    }
    expect(NEWS_POSTS.length).toBeGreaterThan(0);
  });
});
