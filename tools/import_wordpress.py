#!/usr/bin/env python3
"""Rebuild epoxyelitellc.com as a static site from the recovered WordPress HTML.

Usage: python3 -I tools/build.py <recovered-site-dir> <out-dir>
Reads each recovered page's main content, strips the WordPress/Bricks markup,
rewrites links and image paths to local ones, and wraps it in templates/page.html.
"""
import sys, re, os, json, shutil, html as htmlmod
from pathlib import Path
from bs4 import BeautifulSoup, Comment

SRC = Path(sys.argv[1]); OUT = Path(sys.argv[2])
ROOT = Path(__file__).resolve().parent  # templates/ and content/ live next to this script
TEMPLATE = (ROOT / 'templates/page.html').read_text()
PARTS = {p.stem: p.read_text() for p in (ROOT / 'templates/partials').glob('*.html')}
OVR = json.loads((ROOT / 'content/overrides.json').read_text())

DOMAIN_RE = re.compile(r'^https?://(www\.)?epoxyelitellc\.com')
UPLOAD_RE = re.compile(r'^https?://(www\.)?epoxyelitellc\.com/wp-content/uploads/')
DROP_TAGS = ['script', 'style', 'noscript', 'link', 'meta', 'iframe']
KEEP_ATTRS = {'href', 'src', 'alt', 'id', 'class', 'width', 'height', 'colspan', 'rowspan', 'datetime'}
images_used = set()

def local_img(url):
    url = url.split('?')[0]
    if not UPLOAD_RE.match(url):
        return url
    rel = UPLOAD_RE.sub('', url)
    images_used.add(rel)
    return '/images/' + rel

def local_href(href):
    if not href:
        return href
    href = href.strip()
    if 'page_id=188' in href:
        return '/epoxy-faq/'
    if UPLOAD_RE.match(href):
        return local_img(href)
    if DOMAIN_RE.match(href):
        p = DOMAIN_RE.sub('', href) or '/'
        return p
    if href == '/privacy-policy':
        return None
    return href

def clean_classes(cls):
    out = []
    for c in cls or []:
        if c.startswith(('brxe-', 'bricks-', 'brx-', 'fa', 'css-filter', 'size-', 'wp-image', 'tag', 'brxe')):
            continue
        out.append(c)
    return out

def clean(node, page):
    for t in node.find_all(DROP_TAGS):
        t.decompose()
    for c in node.find_all(string=lambda s: isinstance(s, Comment)):
        c.extract()
    # icons <i class="fa..."> are empty font-awesome glyphs
    for i in node.find_all('i'):
        if 'fa' in ' '.join(i.get('class') or []) or (i.get('class') and not i.get_text(strip=True)):
            i.decompose()
    for svg in node.find_all('svg'):
        svg.decompose()
    for form in node.find_all('form'):
        form.replace_with(BeautifulSoup(PARTS['form'], 'html.parser'))
    for img in node.find_all('img'):
        src = img.get('data-src') or img.get('src') or ''
        if src.startswith('data:'):
            src = ''
        if not src:
            img.decompose(); continue
        img['src'] = local_img(src)
        img['loading'] = 'lazy'
        img['decoding'] = 'async'
    for tag in node.find_all(True):
        attrs = {}
        for k, v in tag.attrs.items():
            if k == 'class':
                v = clean_classes(v)
                if v: attrs['class'] = v
            elif k in KEEP_ATTRS or k in ('loading', 'decoding', 'aria-label', 'type', 'name', 'required', 'placeholder', 'rows', 'action', 'method', 'for', 'autocomplete', 'novalidate', 'hidden', 'tabindex', 'aria-hidden'):
                if k == 'id' and v.startswith('brxe-'):
                    continue
                attrs[k] = v
        tag.attrs = attrs
        if tag.name == 'a':
            h = local_href(tag.get('href'))
            if h is None or h == '#':
                tag.unwrap() if h is None or not tag.get_text(strip=True) else tag.attrs.pop('href', None)
                if h is None: continue
            else:
                tag['href'] = h
            if tag.get('href', '').startswith('http'):
                tag['rel'] = 'noopener'; tag['target'] = '_blank'
        if tag.name == 'span' and not tag.attrs:
            tag.unwrap()
    # drop empty wrappers
    for _ in range(3):
        for tag in node.find_all(['div', 'li', 'p', 'figure', 'a']):
            if not tag.get_text(strip=True) and not tag.find(['img', 'input', 'textarea', 'button', 'select']):
                tag.decompose()
    return node

def page_meta(soup):
    title = soup.title.get_text(strip=True) if soup.title else 'Epoxy Elite'
    d = soup.find('meta', attrs={'name': 'description'})
    desc = d['content'] if d and d.get('content') else ''
    return title, desc

def build_page(path, rel):
    soup = BeautifulSoup(path.read_text(encoding='utf-8', errors='replace'), 'lxml')
    title, desc = page_meta(soup)
    main = soup.find(id='brx-content')
    url = '/' + rel.replace('index.html', '')
    ov = OVR.get(url, {})
    for sel in ov.get('remove', []):
        for t in main.select(sel):
            t.decompose()
    main = clean(main, url)
    body = main.decode_contents()
    for a, b in ov.get('replace', []):
        if a not in body:
            print('  WARN replace not found on', url, ':', a[:60], file=sys.stderr)
        body = body.replace(a, b)
    for a, b in OVR.get('*', {}).get('replace', []):
        body = body.replace(a, b)
    title = ov.get('title', title)
    desc = ov.get('description', desc)
    first_img = main.find('img')
    og_img = 'https://epoxyelitellc.com' + first_img['src'] if first_img and first_img['src'].startswith('/') else ''
    out = TEMPLATE
    for k, v in {
        'TITLE': htmlmod.escape(title), 'DESCRIPTION': htmlmod.escape(desc, quote=True),
        'CANONICAL': 'https://epoxyelitellc.com' + url, 'OG_IMAGE': og_img,
        'HEADER': PARTS['header'], 'FOOTER': PARTS['footer'], 'MAIN': body,
        'BODY_CLASS': 'page-home' if url == '/' else 'page-inner',
    }.items():
        out = out.replace('{{' + k + '}}', v)
    dest = OUT / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out, encoding='utf-8')
    return url, title

def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT.parent / 'public' / 'assets', OUT / 'assets')
    pages = []
    for f in sorted(SRC.rglob('index.html')):
        rel = str(f.relative_to(SRC))
        pages.append(build_page(f, rel))
    # sitemap + robots
    urls = ''.join(f'<url><loc>https://epoxyelitellc.com{u}</loc></url>' for u, _ in pages if not u.startswith('/category/'))
    (OUT / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    (OUT / 'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: https://epoxyelitellc.com/sitemap.xml\n')
    (ROOT / 'content/images-needed.txt').write_text('\n'.join(sorted(images_used)) + '\n')
    missing = [i for i in sorted(images_used) if not (OUT / 'images' / i).exists()]
    print(f'{len(pages)} pages, {len(images_used)} images referenced, {len(missing)} missing')

main()
