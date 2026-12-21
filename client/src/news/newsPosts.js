// The posts of the News page, read at build time from the repository's
// news/ folder (one Markdown file per post, metadata between --- markers at
// the top). A new file there is on the site after the next build and deploy,
// if its name begins with the date, YYYY-MM-DD-slug.md; news/README.md is not a post.
// Newest first; each post's address is /news/<slug>, the file name without
// its leading date and without .md.

const files = import.meta.glob('../../../news/*.md', { query: '?raw', import: 'default', eager: true });

/** Only a file named YYYY-MM-DD-slug.md is a post; README.md and any other file in news/ is not. */
export const isPostFile = (path) => /(^|\/)\d{4}-\d{2}-\d{2}-[^/]+\.md$/.test(String(path));

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
  'August', 'September', 'October', 'November', 'December'];

/** "2026-12-20" shown as "20 December 2026"; anything else shown as written. */
export const formatDate = (iso) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || '').trim());
  if (!m) return String(iso || '');
  return `${Number(m[3])} ${MONTHS[Number(m[2]) - 1] || m[2]} ${m[1]}`;
};

const slugOf = (path) => {
  const base = path.split('/').pop().replace(/\.md$/, '');
  return base.replace(/^\d{4}-\d{2}-\d{2}-/, '');
};

const parse = (path, raw) => {
  const text = String(raw).replace(/\r\n/g, '\n');
  const meta = {};
  let body = text;
  const m = /^---\n([\s\S]*?)\n---\n?/.exec(text);
  if (m) {
    for (const line of m[1].split('\n')) {
      const kv = /^([A-Za-z_]+)\s*:\s*(.*)$/.exec(line);
      if (kv) meta[kv[1].toLowerCase()] = kv[2].trim();
    }
    body = text.slice(m[0].length);
  }
  return {
    slug: slugOf(path),
    title: meta.title || slugOf(path),
    date: meta.date || '',
    author: meta.author || '',
    body: body.trim(),
  };
};

export const NEWS_POSTS = Object.entries(files)
  .filter(([path]) => isPostFile(path))
  .map(([path, raw]) => parse(path, raw))
  .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : a.slug.localeCompare(b.slug)));

export const postBySlug = (slug) => NEWS_POSTS.find((p) => p.slug === slug) || null;
