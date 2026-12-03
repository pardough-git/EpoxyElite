#!/usr/bin/env python3
"""Fill public/images/ from a folder of original flake-blend photos.

Usage: python3 -I tools/place_photos.py <photos-dir> <repo-root>
Matches each image the pages reference (tools/content/images-needed.txt) to a source
photo by file name, falls back to a photo of the same blend code (FB-xxx) cropped to a
close-up for swatch chips, and uses themed picks for the generic service/blog images.
Images with no honest match (quartz/metallic chips, etc.) are left out, and the site
shows its placeholder for them. Writes a report to tools/content/photo-map.txt.
"""
import sys, re, os
from pathlib import Path
from PIL import Image, ImageOps

SRC, REPO = Path(sys.argv[1]), Path(sys.argv[2])
OUT = REPO / 'public/images'
needed = [l.strip() for l in (REPO / 'tools/content/images-needed.txt').read_text().splitlines() if l.strip()]
photos = [p for p in SRC.rglob('*') if p.suffix.lower() in ('.jpg', '.jpeg', '.png') and p.is_file()]

def norm(stem):
    s = stem.lower()
    s = re.sub(r'-\d+x\d+$', '', s)
    s = re.sub(r'-scaled$', '', s)
    s = re.sub(r'-e\d{8,}$', '', s)
    s = re.sub(r'-1$', '', s)
    return re.sub(r'[^a-z0-9]', '', s)

by_norm = {norm(p.stem): p for p in photos}
def code_of(s):
    m = re.search(r'\bf[b]?-?(\d{3,4})', s.lower().replace('_', ' ').replace('/', ' '))
    return m.group(1) if m else None
by_code = {}
for p in sorted(photos):
    c = code_of(p.parent.name)
    if c: by_code.setdefault(c, []).append(p)

THEMED = {
    'residentialepoxyflooring': 'fb-616 wombat/FB-616_Wombat_1.4_hallway_02.jpg',
    'garageepoxycoatings': 'fb-716 creekbed/FB-716_Creekbed_LMC Garage_01.jpg',
    'customepoxysolutions': 'fb-411 domino/FB-411_Domino_bathroom_2.jpg',
    'decorativeepoxyflooring': 'fb-513 coyote/FB-513_COYOTE_OFFICE_1.4_2.jpg',
    'thumbnailimg9575': 'fb-257 talon/corvette_12.jpg',
    'flake': 'fb-959 bambi/FB-959_Bambi_28.jpg',
    'flake2': 'fb-907 galaxy/FB-907_Galaxy_03.jpg',
    'unnamed20250423t093329337': 'fb-713 keystone/keystone_office_1.8_25.jpg',
    'unnamed20250423t093739254': 'fb-706 madras/FB-706_MADRAS_1.4_10.jpg',
    'vecteezyalivingroomwithalargewindowandamarblefloor58076169': 'fb-713 keystone/keystone_bathroom_1.8_04.jpg',
    'vecteezyvibrantcoatingapplicationonanewlyfinishedfloorinan48817763': 'FB-414 gravel/FB-414_Gravel_LMC Garage_03.jpg',
    'vecteezyvillainteriordesigndecorationstyleinspirationideas45850071': 'fb-4109 mudstone/mudstone_staged_55.jpg',
    'rockhardusa3galepoxycoatingkit563767': 'fb-310 orbit/FB-310_orbit_1.4_2.jpg',
}

def target_size(rel):
    m = re.search(r'-(\d+)x(\d+)\.[a-z]+$', rel)
    return (int(m.group(1)), int(m.group(2))) if m else None

def save(src, rel, chip=False):
    dest = OUT / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    if chip:  # close-up of the floor: a square from the lower-middle of the photo
        w, h = im.size; side = int(min(w, h) * 0.45)
        cx, cy = w // 2, int(h * 0.72)
        im = im.crop((cx - side // 2, cy - side // 2, cx + side // 2, cy + side // 2))
    size = target_size(rel)
    if size:
        im = ImageOps.fit(im, size, Image.LANCZOS)
    elif chip:
        im = im.resize((600, 600), Image.LANCZOS)
    else:
        im.thumbnail((1600, 1600), Image.LANCZOS)
    im.save(dest, 'JPEG', quality=80, optimize=True, progressive=True)

report = []
for rel in needed:
    stem = Path(rel).stem
    n = norm(stem)
    how, src, chip = None, None, False
    if n in by_norm:
        how, src = 'exact', by_norm[n]
    elif n in THEMED and (SRC / THEMED[n]).exists():
        how, src = 'themed', SRC / THEMED[n]
    else:
        c = code_of(stem) if stem.lower().startswith(('fb', 'f9')) else None
        if c and c in by_code:
            how, src, chip = 'blend close-up', by_code[c][0], True
    if src:
        save(src, rel, chip)
        report.append(f'{rel}\t{how}\t{src.relative_to(SRC)}')
    else:
        report.append(f'{rel}\tMISSING\t')
(REPO / 'tools/content/photo-map.txt').write_text('\n'.join(report) + '\n')
miss = [r for r in report if '\tMISSING' in r]
print(f'{len(needed) - len(miss)} placed, {len(miss)} missing')
