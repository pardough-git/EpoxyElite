"""Rebuild the /flooring-gallery/ mosaic from the real project photos in photo-map.txt."""
import os, re, html
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'public/flooring-gallery/index.html')
NAMES = {'pat': 'Pat', 'opal': 'Opal', 'loon': 'Loon', 'talon': 'Talon', 'rampage': 'Rampage',
         'nordic green': 'Nordic Green', 'cabin fever': 'Cabin Fever'}
SETTING = [('garage', 'Garage'), ('corvette', 'Garage'), ('bathroom', 'Bathroom'), ('walkway', 'Walkway'),
           ('playroom', 'Playroom'), ('office', 'Office'), ('hallway', 'Hallway')]

rows, seen = [], set()
for line in open(os.path.join(ROOT, 'tools/content/photo-map.txt')):
    rel, kind, src = (line.rstrip('\n').split('\t') + ['', ''])[:3]
    if kind != 'exact' or src in seen or not re.search(r'-\d+x\d+\.', rel):
        continue
    path = os.path.join(ROOT, 'public/images', rel)
    if not os.path.exists(path):
        continue
    seen.add(src)
    folder = src.split('/')[0]
    blend = re.sub(r'^f?b?-?\d+\s*', '', folder, flags=re.I).strip()
    name = NAMES.get(blend.lower(), blend.title())
    where = next((v for k, v in SETTING if k in src.lower()), None)
    w, h = Image.open(path).size
    rows.append((f'/images/{rel}', name, where, w, h))

# Prefer a full-size file for the enlarged view when one exists.
def large(url):
    base = re.sub(r'-\d+x\d+(\.\w+)$', r'\1', url)
    for cand in (base, re.sub(r'(\.\w+)$', r'-scaled\1', base)):
        if os.path.exists(os.path.join(ROOT, 'public' + cand)):
            return cand
    return url

# Spread photos of the same blend apart so the mosaic feels varied.
groups = {}
for r in rows:
    groups.setdefault(r[1], []).append(r)
rows = []
while any(groups.values()):
    for k in list(groups):
        if groups[k]:
            rows.append(groups[k].pop(0))

items, wide_n, sq_n = [], 0, 0
for i, (url, name, where, w, h) in enumerate(rows):
    cap = f'{name} flake blend' + (f' · {where}' if where else '')
    alt = f'Epoxy floor with {name} flake blend' + (f', {where.lower()}' if where else '')
    if h > w * 1.2:
        shape = 'tall'
    elif w > h * 1.25:
        shape = 'wide' if wide_n % 2 == 0 else 'square'
        wide_n += 1
    else:
        shape = 'big' if sq_n % 3 == 0 else 'square'
        sq_n += 1
    items.append(
        f'<li class="mosaic__item mosaic__item--{shape}"><a href="{large(url)}" data-lightbox data-caption="{html.escape(cap)}">'
        f'<img src="{url}" alt="{html.escape(alt)}" width="{w}" height="{h}" loading="{"eager" if i < 6 else "lazy"}" decoding="async">'
        f'<span class="mosaic__caption">{html.escape(cap)}</span></a></li>')

block = ('<ul class="mosaic" aria-label="Project photos">' + ''.join(items) + '</ul>'
         '<p class="mosaic__note">Tap any photo to see it larger.</p>')

doc = open(PAGE, encoding='utf-8').read()
start = doc.index('<section class="gallery-image-section"')
end = doc.index('</section>', start)
sec = doc[start:end]
m = re.search(r'<ul class="(gallery-image-section__filter|mosaic)".*$', sec, re.S)
new_sec = sec[:m.start()] + block + '</div>'
doc = doc[:start] + new_sec + doc[end:]
open(PAGE, 'w', encoding='utf-8').write(doc)
print(len(items), 'photos')
