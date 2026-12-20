"""Build client/src/data/v3_blog_posts.json from the Version 3 blog itself.

The Research page's "Archived V3 Blog Posts" list held 65 items transcribed from
Wayback Machine captures (61 posts and 4 pages). The blog still runs at
tesserae.caset.buffalo.edu/blog with 75 published posts and 5 pages, so this script
reads every post and page through the blog's REST route and writes the complete set,
with the text taken from the blog, the images it embeds, and each item's own address.

Usage: python3 scripts/blog/build_v3_blog_posts.py [--source URL] [--out PATH]
The default source is the live blog; --source may name a copy of the blog that
answers the same REST route (/?rest_route=/wp/v2/posts).
"""
import argparse
import html
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime

DEFAULT_SOURCE = 'https://tesserae.caset.buffalo.edu/blog'
DEFAULT_OUT = 'client/src/data/v3_blog_posts.json'

# The blog does not expose its user list. The display names come from the bylines
# the blog prints and from the earlier transcriptions, matched by author number.
AUTHOR_NAMES = {
    3: 'ncoffee', 5: 'Chris Forstall', 6: 'James Gawley', 8: 'Caitlin Diddams',
    10: 'Tessa Little', 11: 'Joseph Miller', 12: 'Laura Hambridge', 13: 'Nozomu Okuda',
}


def rest(source, route, **params):
    params['rest_route'] = route
    out, page = [], 1
    while True:
        p = dict(params, per_page=100, page=page)
        with urllib.request.urlopen(source + '/?' + urllib.parse.urlencode(p), timeout=120) as r:
            out += json.load(r)
            pages = int(r.headers.get('X-WP-TotalPages', '1'))
        if page >= pages:
            return out
        page += 1


BLOCK_END = re.compile(r'</(p|div|h[1-6]|li|blockquote|pre|tr|table|ul|ol|figure|figcaption)>', re.I)
BR = re.compile(r'<br\s*/?>', re.I)
LI = re.compile(r'<li[^>]*>', re.I)
TAG = re.compile(r'<[^>]+>')
IMG = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.I)
SCRIPT = re.compile(r'<(script|style)[^>]*>.*?</\1>', re.I | re.S)


def to_text(rendered):
    """Plain text with blank lines between blocks, as the archive page shows it."""
    s = SCRIPT.sub('', rendered)
    s = BR.sub('\n', s)
    s = LI.sub('\n- ', s)
    s = BLOCK_END.sub('\n\n', s)
    s = TAG.sub('', s)
    s = html.unescape(s).replace('\xa0', ' ')
    s = re.sub(r'[ \t]+\n', '\n', s)
    s = re.sub(r'\n{3,}', '\n\n', s)
    return s.strip()


def item(kind, p):
    date = datetime.fromisoformat(p['date'])
    content = p['content']['rendered']
    images = []
    for src in IMG.findall(content):
        src = html.unescape(src)
        if src.startswith('/'):
            src = 'https://tesserae.caset.buffalo.edu' + src
        # The posts embed their images with http addresses; the site answers on https only.
        src = src.replace('http://tesserae.caset.buffalo.edu/', 'https://tesserae.caset.buffalo.edu/')
        # Images under the blog's uploads folder are read from the preserved copy at /v3-blog/,
        # so the archive keeps its images after the WordPress installation is switched off.
        src = src.replace('https://tesserae.caset.buffalo.edu/blog/', '/v3-blog/')
        if src not in images:
            images.append(src)
    return {
        'type': kind,
        'title': html.unescape(TAG.sub('', p['title']['rendered'])).strip(),
        'author': AUTHOR_NAMES.get(p.get('author'), 'Tesserae Project Team'),
        'date': f'{date.strftime("%B")} {date.day}, {date.year}',
        'date_iso': date.strftime('%Y-%m-%d'),
        # The item's address in the preserved copy of the blog, served at /v3-blog/
        # (a link inside dist/ to blog_static/blog, remade by scripts/keep_old_bundles.sh restore).
        'url': '/v3-blog/' + p['link'].split('/blog/', 1)[1] if '/blog/' in p['link'] else p['link'],
        'content': to_text(content),
        'images': images,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', default=DEFAULT_SOURCE)
    ap.add_argument('--out', default=DEFAULT_OUT)
    a = ap.parse_args()
    fields = 'id,slug,link,title,date,author,content'
    posts = rest(a.source, '/wp/v2/posts', _fields=fields)
    pages = rest(a.source, '/wp/v2/pages', _fields=fields)
    items = [item('post', p) for p in posts] + [item('page', p) for p in pages]
    items.sort(key=lambda x: (x['type'] != 'page', x['date_iso']), reverse=False)
    # Pages first in their own order (by date), then posts newest first.
    pages_out = sorted((x for x in items if x['type'] == 'page'), key=lambda x: x['date_iso'])
    posts_out = sorted((x for x in items if x['type'] == 'post'), key=lambda x: x['date_iso'], reverse=True)
    out = pages_out + posts_out
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(f'{len(posts_out)} posts and {len(pages_out)} pages written to {a.out}; '
          f'{sum(1 for x in out if x["images"])} items carry images; '
          f'authors: {sorted({x["author"] for x in out})}')


if __name__ == '__main__':
    main()
