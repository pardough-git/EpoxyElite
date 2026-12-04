#!/usr/bin/env python3
"""SEO pass over the built site in public/. Safe to run more than once.

Usage: python3 -I tools/seo_pass.py <repo-root>

- Consistent location: based in Austin, serving San Antonio, New Braunfels and San Marcos.
- Page titles and descriptions (tools/content/seo.json).
- Business structured data on every page, BlogPosting data on blog posts.
- Alt text for every image that has none, built from the photo's file name.
- WebP copies of the photos (originals stay for old links and social previews).
- The first image on each page loads right away; the rest load lazily.
- noindex on pages that shouldn't be in Google; sitemap rebuilt with dates.
"""
import sys, re, json, html, datetime
from pathlib import Path
from PIL import Image

REPO = Path(sys.argv[1]); PUB = REPO / 'public'
SEO = json.loads((REPO / 'tools/content/seo.json').read_text())
SITE = 'https://epoxyelitellc.com'
TOWNS = ['Austin', 'San Antonio', 'New Braunfels', 'San Marcos']

BUSINESS = {
    "@context": "https://schema.org", "@type": "HomeAndConstructionBusiness", "@id": SITE + "/#business",
    "name": "Epoxy Elite", "legalName": "Epoxy Elite LLC", "url": SITE + "/",
    "image": SITE + "/images/2025/01/corvette_24-1024x684.jpg",
    "telephone": "+1-830-335-4347", "email": "ryan@epoxyelitellc.com",
    "address": {"@type": "PostalAddress", "addressLocality": "Austin", "addressRegion": "TX", "addressCountry": "US"},
    "areaServed": [{"@type": "City", "name": f"{t}, TX"} for t in TOWNS],
    "knowsAbout": ["Epoxy flooring", "Garage floor coatings", "Polymer flake epoxy", "Metallic epoxy", "Resin quartz flooring"],
    "sameAs": ["https://www.instagram.com/epoxyelitellc", "https://www.facebook.com/profile.php?id=61576099496947"],
}
BUSINESS_LD = '<script type="application/ld+json">' + json.dumps(BUSINESS, separators=(',', ':')) + '</script>'

# Body wording: one consistent service area.
TEXT_REPLACE = [
    ('Serving Austin, San Antonio &amp; Central Texas', 'Austin-based · Serving San Antonio, New Braunfels &amp; San Marcos'),
    ('installed with care across Austin, San Antonio and Central Texas.',
     'installed with care across Austin, San Antonio, New Braunfels and San Marcos.'),
    ('Contact Epoxy Elite in San Antonio for', 'Contact Epoxy Elite for'),
    ('homeowners and businesses in San Antonio trust us', 'homeowners and businesses across Austin and San Antonio trust us'),
    ('Perfect for San Antonio homeowners', 'Perfect for Central Texas homeowners'),
    ('throughout San Antonio.', 'throughout Austin, San Antonio and the towns in between.'),
    ('projects across San Antonio', 'projects across Austin and San Antonio'),
    ('flooring in San Antonio?', 'flooring in Austin and San Antonio?'),
    ('in San Antonio and beyond', 'in Austin, San Antonio and beyond'),
    (' in San Antonio.', ' in Austin, San Antonio, New Braunfels and San Marcos.'),
    (' in San Antonio,', ' in Austin and San Antonio,'),
    (' in San Antonio ', ' in Austin and San Antonio '),
    (' in San Antonio<', ' in Austin and San Antonio<'),
    ('Serving Austin and surrounding areas,', 'Serving Austin, San Antonio, New Braunfels and San Marcos,'),
    ('Serving Austin and beyond,', 'Serving Austin, San Antonio, New Braunfels and San Marcos,'),
    ('href="/epoxy-flooring/"', 'href="/flooring-services/"'),  # page never existed on the new site
]

FOOTER_AREAS = ('<p class="footer-areas">Service areas: <a href="/epoxy-flooring-austin-tx/">Austin</a>, '
                '<a href="/epoxy-flooring-san-antonio-tx/">San Antonio</a>, '
                '<a href="/epoxy-flooring-new-braunfels-tx/">New Braunfels</a>, '
                '<a href="/epoxy-flooring-san-marcos-tx/">San Marcos</a></p>')

# ---------- alt text ----------
METALLIC = {'whalepearl': 'Whale Pearl', 'greatwhitecaviardolphin': 'Great White, Caviar and Dolphin',
            'pearlocean': 'Pearl Ocean', 'azureocean': 'Azure Ocean', 'mauicaribbeangreatwhite': 'Maui, Caribbean and Great White',
            'margaritakona': 'Margarita and Kona', 'sandalsandbar': 'Sandal and Sandbar', 'shipwrecklager': 'Shipwreck and Lager',
            'starfishcoral': 'Starfish and Coral'}
NAMED = {
    'Residential-Epoxy-Flooring': 'Flake epoxy floor in a home hallway',
    'Garage-Epoxy-Coatings': 'Flake epoxy garage floor with a grill and blue walls',
    'Custom-Epoxy-Solutions': 'Custom flake epoxy floor in a bathroom',
    'Decorative-Epoxy-Flooring': 'Flake epoxy floor in a commercial office',
    'corvette': 'White sports car parked on a Talon flake epoxy garage floor',
    'thumbnail_IMG_9575': 'Talon flake epoxy garage floor under a sports car',
    'rampage_bike': 'Motorcycle on a Rampage flake epoxy garage floor',
    'flake-1': 'Close-up of a Bambi flake epoxy floor',
    'flake-2': 'Close-up of a Galaxy flake epoxy floor',
    'unnamed-2025-04-23T093329': 'Flake epoxy floor in an office with a desk chair',
    'unnamed-2025-04-23T093739': 'Flake epoxy floor in a garage with golf clubs and shelving',
    'vecteezy_vibrant-coating-application': 'Freshly coated flake epoxy floor in a commercial space',
    'rockhard-usa': 'Flake epoxy floor in a garage with a cooler, rake and broom',
    'commercial-epoxy-office': 'Gray flake epoxy floor in a commercial office',
    'garage-epoxy-upgrade': 'Flake epoxy garage floor upgrade',
    'f9303_pumice': 'Epoxy floor with Pumice flake blend',
    'vecteezy_villa-interior': 'Living room with brown epoxy flooring',
    'vecteezy_a-living-room': 'Living room with a glossy epoxy floor',
}
SCENES = {'garage': 'garage', 'bathroom': 'bathroom', 'hallway': 'hallway', 'office': 'office', 'walkway': 'walkway',
          'bench': 'with a bench', 'playroom': 'playroom', 'drive': 'driveway', 'garden': 'garden path'}

def nice(word):
    word = re.sub(r'([a-z])([A-Z])', r'\1 \2', word.replace('-', ' ').replace('_', ' '))
    return ' '.join(w.capitalize() for w in word.split())

def alt_for(src):
    name = src.rsplit('/', 1)[-1]
    stem = re.sub(r'\.(jpe?g|png|webp|avif)$', '', name, flags=re.I)
    stem = re.sub(r'-\d+x\d+$', '', stem).replace('-scaled', '')
    for key, text in NAMED.items():
        if stem.startswith(key):
            return text
    m = re.match(r'PB-\d+_(\w+)', stem)
    if m:
        return f"{METALLIC.get(m.group(1).lower(), nice(m.group(1)))} metallic epoxy color sample"
    m = re.match(r'QB-\d+_([A-Z_]+?)_40', stem)
    if m:
        return f"{nice(m.group(1).lower())} resin quartz color sample"
    m = re.match(r'(?i)fb-\d+_(.+)', stem)
    if m:
        rest = m.group(1)
        parts = re.split(r'[_ ]', rest)
        color = []
        for p in parts:
            if re.match(r'^[\d.]+$', p) or p.lower() in ('staged', 'ow1', 'ow8') or re.match(r'^\d', p):
                break
            if p.lower() in SCENES: break
            color.append(p)
        color = nice(' '.join(color).lower().replace('cabinfever', 'cabin fever').replace('stonycreek', 'stony creek')
                     .replace('tidalwave', 'tidal wave').replace('feathergray', 'feather gray')
                     .replace('coldwatercanyon', 'coldwater canyon').replace('moonmist', 'moon mist'))
        scene = next((SCENES[p.lower()] for p in parts if p.lower() in SCENES), None)
        if re.search(r'_1\.4$', rest) or '/swatch/' in src:
            return f"{color} flake epoxy color sample"
        text = f"Epoxy floor with {color} flake blend"
        return text + (f", {scene}" if scene else '')
    return 'Epoxy floor installed by Epoxy Elite'

# ---------- images ----------
webp_done = {}
def webp_of(src):
    """Return the .webp path for a local jpg/png, creating it if needed."""
    if src.endswith('.webp') and src.startswith('/images/'):  # already converted: find its source photo
        base = PUB / src.lstrip('/')
        orig = next((base.with_suffix(e) for e in ('.jpg', '.jpeg', '.png', '.JPG') if base.with_suffix(e).exists()), None)
        if orig is None:
            return src
        src = '/' + str(orig.relative_to(PUB))
    if not re.match(r'^/images/.+\.(jpe?g|png)$', src, re.I):
        return src
    if src in webp_done:
        return webp_done[src]
    f = PUB / src.lstrip('/')
    out = f.with_suffix('.webp')
    if f.exists() and (not out.exists() or out.stat().st_mtime < f.stat().st_mtime):
        im = Image.open(f)
        im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
        if im.width > 1200 or im.height > 1200:
            im.thumbnail((1200, 1200), Image.LANCZOS)
        im.save(out, 'WEBP', quality=72, method=6)
    webp_done[src] = '/' + str(out.relative_to(PUB)) if out.exists() else src
    return webp_done[src]

def fix_img(tag, first):
    src = re.search(r'src="([^"]+)"', tag)
    if not src:
        return tag
    s = src.group(1)
    orig = s
    if s.endswith('.webp'):  # already converted: recover the source name for alt text
        orig = s
    if re.search(r'alt=""', tag) or 'alt=' not in tag:
        a = html.escape(alt_for(orig), quote=True)
        tag = re.sub(r'alt=""', f'alt="{a}"', tag) if 'alt=' in tag else tag.replace('<img ', f'<img alt="{a}" ', 1)
    tag = tag.replace(f'src="{s}"', f'src="{webp_of(s)}"')
    if first:
        tag = re.sub(r'\sloading="lazy"', ' loading="eager"', tag)
        if 'fetchpriority' not in tag:
            tag = tag.replace('<img ', '<img fetchpriority="high" ', 1)
    return tag

# ---------- head ----------
def set_meta(h, name, value, prop=False):
    attr = 'property' if prop else 'name'
    v = html.escape(value, quote=True)
    pat = re.compile(rf'<meta (?:{attr}="{name}" content="[^"]*"|content="[^"]*" {attr}="{name}")/?>')
    new = f'<meta {attr}="{name}" content="{v}">'
    return pat.sub(lambda m: new, h, count=1) if pat.search(h) else h.replace('</title>', f'</title>\n{new}', 1)

def process(path, h):
    url = '/' + str(path.parent.relative_to(PUB)).replace('.', '') + '/' if path.name == 'index.html' else None
    if url == '//': url = '/'
    if not re.match(r'^/epoxy-flooring-[a-z-]+-tx/$', url or ''):  # town pages are written by hand
        for a, b in TEXT_REPLACE:
            h = h.replace(a, b)
    else:
        h = h.replace(TEXT_REPLACE[0][0], TEXT_REPLACE[0][1]).replace(TEXT_REPLACE[1][0], TEXT_REPLACE[1][1])
    if 'footer-areas' not in h and '<p class="footer-contact">' in h:
        h = h.replace('<p class="footer-contact">', FOOTER_AREAS + '\n      <p class="footer-contact">', 1)
    meta = SEO.get(url or path.name, {})
    if meta.get('title'):
        t = html.escape(meta['title'], quote=False)
        h = re.sub(r'<title>.*?</title>', lambda m: f'<title>{t}</title>', h, count=1, flags=re.S)
        h = set_meta(h, 'og:title', meta['title'], prop=True)
    if meta.get('description'):
        h = set_meta(h, 'description', meta['description'])
        h = set_meta(h, 'og:description', meta['description'], prop=True)
    if meta.get('noindex') and 'name="robots"' not in h:
        h = h.replace('</title>', '</title>\n<meta name="robots" content="noindex, follow">', 1)
    if url and 'rel="canonical"' not in h and not meta.get('noindex'):
        h = h.replace('</title>', f'</title>\n<link rel="canonical" href="{SITE}{url}">', 1)
    # business data
    h = re.sub(r'<script type="application/ld\+json">\{"@context":"https://schema.org","@type":"HomeAndConstructionBusiness".*?</script>',
               lambda m: BUSINESS_LD, h, count=1, flags=re.S)
    # blog posts
    m = re.match(r'^/(\d{4})/(\d{2})/(\d{2})/', url or '')
    if m and '"BlogPosting"' not in h:
        title = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
        img = re.search(r'property="og:image" content="([^"]+)"|content="([^"]+)" property="og:image"', h)
        post = {"@context": "https://schema.org", "@type": "BlogPosting",
                "headline": html.unescape(re.sub('<[^>]+>', '', title.group(1)).strip()) if title else '',
                "datePublished": f"{m.group(1)}-{m.group(2)}-{m.group(3)}", "mainEntityOfPage": SITE + url,
                "image": (img.group(1) or img.group(2)) if img else BUSINESS['image'],
                "author": {"@type": "Organization", "name": "Epoxy Elite", "url": SITE + "/"},
                "publisher": {"@id": SITE + "/#business"}}
        h = h.replace('</head>', '<script type="application/ld+json">' + json.dumps(post, separators=(',', ':')) + '</script>\n</head>', 1)
    # images: first image inside <main> loads eagerly
    main_start = h.find('<main')
    count = [0]
    def repl(mm):
        first = mm.start() > main_start >= 0 and count[0] == 0
        if mm.start() > main_start >= 0: count[0] += 1
        return fix_img(mm.group(0), first)
    h = re.sub(r'<img\b[^>]*>', repl, h)
    return h, url, meta

def main():
    sitemap = []
    for f in sorted(PUB.rglob('*.html')):
        h0 = f.read_text()
        h, url, meta = process(f, h0)
        if h != h0:
            f.write_text(h)
        if url and not meta.get('noindex') and f.name == 'index.html':
            sitemap.append(url)
    # also update templates so future pages match
    for t in [REPO / 'tools/templates/page.html', REPO / 'tools/templates/partials/header.html', REPO / 'tools/templates/partials/footer.html']:
        s0 = t.read_text(); s = s0
        for a, b in TEXT_REPLACE: s = s.replace(a, b)
        s = re.sub(r'<script type="application/ld\+json">\{"@context":"https://schema.org","@type":"HomeAndConstructionBusiness".*?</script>', lambda m: BUSINESS_LD, s, flags=re.S)
        if 'footer-areas' not in s and '<p class="footer-contact">' in s:
            s = s.replace('<p class="footer-contact">', FOOTER_AREAS + '\n      <p class="footer-contact">', 1)
        if s != s0: t.write_text(s)
    today = datetime.date.today().isoformat()
    def prio(u):
        return '1.0' if u == '/' else '0.9' if 'epoxy-flooring-' in u and u.endswith('-tx/') else '0.8' if u.startswith(('/services/', '/type-of-epoxy/', '/contact')) else '0.6'
    body = ''.join(f'<url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod><priority>{prio(u)}</priority></url>' for u in sorted(sitemap))
    (PUB / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + body + '</urlset>\n')
    print(len(sitemap), 'pages in sitemap,', len(webp_done), 'images referenced')

main()
