// A small Markdown renderer for the News posts: paragraphs, headings (## and
// ###), bulleted and numbered lists, links, bold, italic and inline code.
// Everything is built as React elements, so a post can never inject HTML.

const INLINE = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\[[^\]]+\]\([^)\s]+\))/g;

const linkClass = 'text-red-600 hover:text-red-800 underline';

export const renderInline = (text, keyBase = 'i') => {
  const parts = String(text).split(INLINE).filter((s) => s !== '');
  return parts.map((part, i) => {
    const key = `${keyBase}-${i}`;
    let m;
    if ((m = /^\*\*([^*]+)\*\*$/.exec(part))) return <strong key={key}>{m[1]}</strong>;
    if ((m = /^\*([^*]+)\*$/.exec(part))) return <em key={key}>{m[1]}</em>;
    if ((m = /^`([^`]+)`$/.exec(part))) return <code key={key} className="text-xs bg-gray-100 px-1 rounded">{m[1]}</code>;
    if ((m = /^\[([^\]]+)\]\(([^)\s]+)\)$/.exec(part))) {
      const href = m[2];
      const external = /^https?:\/\//i.test(href) && !href.startsWith(window.location.origin);
      return (
        <a key={key} href={href} className={linkClass}
          {...(external ? { target: '_blank', rel: 'noopener noreferrer' } : {})}>
          {m[1]}
        </a>
      );
    }
    return part;
  });
};

/** The body of a post as a list of React elements. */
export const renderMarkdown = (body) => {
  const lines = String(body || '').replace(/\r\n/g, '\n').split('\n');
  const out = [];
  let para = [];
  let list = null; // { kind: 'ul' | 'ol', items: [] }

  const flushPara = () => {
    if (para.length) {
      out.push(<p key={`p${out.length}`} className="text-gray-700 leading-relaxed mb-4">{renderInline(para.join(' '), `p${out.length}`)}</p>);
      para = [];
    }
  };
  const flushList = () => {
    if (list) {
      const Tag = list.kind;
      const cls = `${list.kind === 'ul' ? 'list-disc' : 'list-decimal'} pl-6 mb-4 text-gray-700 leading-relaxed space-y-1`;
      out.push(
        <Tag key={`l${out.length}`} className={cls}>
          {list.items.map((item, i) => <li key={i}>{renderInline(item, `l${out.length}-${i}`)}</li>)}
        </Tag>
      );
      list = null;
    }
  };

  for (const raw of lines) {
    const line = raw.replace(/\s+$/, '');
    let m;
    if (line.trim() === '') { flushPara(); flushList(); continue; }
    if ((m = /^(#{1,6})\s+(.*)$/.exec(line))) {
      flushPara(); flushList();
      const level = m[1].length;
      const text = renderInline(m[2], `h${out.length}`);
      if (level <= 2) out.push(<h3 key={`h${out.length}`} className="text-lg font-semibold text-gray-900 mt-6 mb-2">{text}</h3>);
      else out.push(<h4 key={`h${out.length}`} className="text-base font-semibold text-gray-900 mt-4 mb-2">{text}</h4>);
      continue;
    }
    if ((m = /^[-*]\s+(.*)$/.exec(line))) {
      flushPara();
      if (!list || list.kind !== 'ul') { flushList(); list = { kind: 'ul', items: [] }; }
      list.items.push(m[1]);
      continue;
    }
    if ((m = /^\d+[.)]\s+(.*)$/.exec(line))) {
      flushPara();
      if (!list || list.kind !== 'ol') { flushList(); list = { kind: 'ol', items: [] }; }
      list.items.push(m[1]);
      continue;
    }
    if (list && /^\s+\S/.test(raw)) { list.items[list.items.length - 1] += ' ' + line.trim(); continue; }
    flushList();
    para.push(line.trim());
  }
  flushPara(); flushList();
  return out;
};
