import { useCallback, useEffect, useState } from 'react';
import { NEWS_POSTS, postBySlug, formatDate } from '../../news/newsPosts';
import { renderMarkdown } from '../../news/renderMarkdown';

const slugFromPath = (path) => {
  const m = /^\/news\/([^/]+)\/?$/.exec(path);
  return m ? decodeURIComponent(m[1]) : null;
};

/**
 * The News page: /news lists the project's dated posts newest first, and
 * /news/<slug> is one post. The posts are Markdown files in the repository's
 * news/ folder, read at build time (client/src/news/newsPosts.js).
 */
export default function NewsPage() {
  const [path, setPath] = useState(() => window.location.pathname);

  useEffect(() => {
    const onPop = () => setPath(window.location.pathname);
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);

  // The News entry chosen while a post is open (the app has already pushed
  // /news onto the history).
  useEffect(() => {
    const onHome = () => { setPath('/news'); window.scrollTo?.(0, 0); };
    window.addEventListener('tesserae:news-home', onHome);
    return () => window.removeEventListener('tesserae:news-home', onHome);
  }, []);

  const go = useCallback((e, to) => {
    e.preventDefault();
    window.history.pushState({}, '', to);
    setPath(to);
    window.scrollTo?.(0, 0);
  }, []);

  const slug = slugFromPath(path);
  const post = slug ? postBySlug(slug) : null;

  if (slug) {
    return (
      <div className="bg-white rounded-lg shadow p-4 sm:p-8">
        <a href="/news" onClick={(e) => go(e, '/news')}
          className="text-sm text-red-600 hover:text-red-800 mb-4 inline-flex items-center gap-1">
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
          All news
        </a>
        {post ? (
          <article>
            <h2 className="text-2xl font-semibold text-gray-900 mb-1">{post.title}</h2>
            <p className="text-sm text-gray-500 mb-6">
              {formatDate(post.date)}{post.author ? ` · ${post.author}` : ''}
            </p>
            <div className="text-sm sm:text-base">{renderMarkdown(post.body)}</div>
          </article>
        ) : (
          <div>
            <h2 className="text-2xl font-semibold text-gray-900 mb-2">No such post</h2>
            <p className="text-gray-700">There is no news post at this address. The list of posts is at <a href="/news" onClick={(e) => go(e, '/news')} className="text-red-600 hover:underline">/news</a>.</p>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow p-4 sm:p-8">
      <h2 className="text-2xl font-semibold text-gray-900 mb-2">News</h2>
      <p className="text-gray-600 text-sm mb-6">
        Dated posts by the Tesserae project about the site, its texts and its research, newest first.
        Each post has its own address.
      </p>
      {NEWS_POSTS.length === 0 && <p className="text-gray-700">No posts yet.</p>}
      <div className="space-y-6">
        {NEWS_POSTS.map((p) => (
          <article key={p.slug} className="border-b border-gray-100 pb-6 last:border-b-0">
            <h3 className="text-lg font-semibold text-gray-900 mb-1">
              <a href={`/news/${encodeURIComponent(p.slug)}`} onClick={(e) => go(e, `/news/${encodeURIComponent(p.slug)}`)}
                className="hover:text-red-700">{p.title}</a>
            </h3>
            <p className="text-xs text-gray-500 mb-3">{formatDate(p.date)}{p.author ? ` · ${p.author}` : ''}</p>
            <div className="text-sm">{renderMarkdown(p.body)}</div>
          </article>
        ))}
      </div>
    </div>
  );
}
