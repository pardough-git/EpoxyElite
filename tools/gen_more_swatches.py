"""Original swatch images for the remaining flake and quartz colors (colors from supplier descriptions or names)."""
import sys, os, random, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location('fs', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen_flake_swatch.py'))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def hexc(s): return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))

def load_flake():
    # import texture() and floor() without running the module's main block
    src = open(spec.origin).read().split("MERINO = ")[0]
    ns = {}; exec(src, ns); return ns

def flake(name, pal, seed):
    ns = load_flake()
    tmp = f'/tmp/_{name}.jpg'
    ns['floor'](ns['texture']([(hexc(c), w) for c, w in pal], seed), tmp)
    im = Image.open(tmp)
    big = im.resize((1024, 1024), Image.LANCZOS)
    d = os.path.join(ROOT, 'public/images/2025/01')
    big.save(f'{d}/{name}-1024x1024.jpg', quality=85); big.save(f'{d}/{name}.jpg', quality=85)

def quartz(name, pal, seed, S=760):
    rnd = random.Random(seed)
    cols, w = zip(*[(hexc(c), w) for c, w in pal])
    im = Image.new('RGB', (S, S), cols[0]); d = ImageDraw.Draw(im)
    for _ in range(26000):
        c = rnd.choices(cols, w)[0]; k = rnd.uniform(.82, 1.12)
        c = tuple(int(max(0, min(255, v * k))) for v in c)
        x, y = rnd.uniform(-6, S + 6), rnd.uniform(-6, S + 6); r = rnd.uniform(2.6, 5.5)
        d.ellipse((x - r, y - r * rnd.uniform(.7, 1), x + r, y + r), fill=c)
        d.ellipse((x - r * .45, y - r * .6, x - r * .05, y - r * .2), fill=tuple(min(255, v + 40) for v in c))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.5))).astype(float) / 255
    yy, xx = np.mgrid[0:S, 0:S] / S
    a = a * (0.9 + 0.1 * (1 - yy))[..., None] + 0.10 * np.exp(-(((xx - .3) / .35) ** 2 + ((yy - .25) / .25) ** 2))[..., None]
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')).resize((380, 380), Image.LANCZOS)
    out.save(os.path.join(ROOT, 'public/images/2025/04', name), quality=86)

FLAKES = {  # from supplier descriptions (Sparrow guessed)
    'FB-714_MUSHROOM_1.4': [('#8a7362', 28), ('#a99482', 22), ('#6b5a4d', 18), ('#b9b4ac', 18), ('#8f8c88', 14)],
    'FB-806_STONYCREEK_1.4': [('#9a8268', 26), ('#7a6553', 18), ('#b5aa9a', 22), ('#8c8a86', 20), ('#d3cdc2', 14)],
    'FB-807_TIDALWAVE_1.4': [('#4b6680', 28), ('#2f455c', 22), ('#7d93a8', 20), ('#5a6670', 16), ('#c9d1d8', 14)],
    'FB-823_DOVETAIL_1.4': [('#8c6f55', 26), ('#a8a39c', 24), ('#efede8', 22), ('#6d6a66', 14), ('#c2ab90', 14)],
    'FB-905_FEATHERGRAY_1.4': [('#a3a3a3', 30), ('#ececea', 26), ('#1e1e20', 12), ('#7a7a7c', 18), ('#c8c8c6', 14)],
    'FB-915_RAVEN_1.4': [('#1b1b1d', 32), ('#6e6f72', 24), ('#efefed', 16), ('#45464a', 18), ('#a5a6a8', 10)],
    'FB-972_SPARROW_1.4': [('#8b725c', 24), ('#c7b59c', 22), ('#6a6560', 18), ('#ece7de', 20), ('#4a3c32', 16)],
}
QUARTZ = {  # colors guessed from the names
    'QB-1006_QUICKSAND_40-S.jpg': [('#c9b08a', 30), ('#a88a63', 25), ('#e8dcc6', 25), ('#7a6248', 20)],
    'QB-1017_AQUARIUM_40-S.jpg': [('#3d86a8', 30), ('#7ec2d6', 25), ('#eef3f4', 25), ('#5f6d75', 20)],
    'QB-1020_CLEARWATER_40-S.jpg': [('#a9cde0', 30), ('#f2f5f6', 30), ('#c7ccd0', 25), ('#6f97b0', 15)],
    'QB-1024_FIREHOUSE_40-S.jpg': [('#b3261e', 40), ('#e04a3a', 20), ('#2a2a2c', 20), ('#f0ece8', 20)],
    'QB-1026_LILAC_40-S.jpg': [('#b7a5cf', 35), ('#f1eef4', 30), ('#8c7aa8', 20), ('#c9c6cc', 15)],
    'QB-2008_IVY_40-S.jpeg': [('#3f6b3a', 35), ('#7fa364', 25), ('#1f3a22', 20), ('#e9ece4', 20)],
    'QB-2010_SIDEWINDER_40-S.jpeg': [('#c2a47a', 30), ('#7a5a3c', 25), ('#2a221d', 20), ('#eadfca', 25)],
    'QB-2012_CARDINAL_40-S.jpeg': [('#9e1b22', 40), ('#6a1218', 25), ('#1c1a1b', 20), ('#d84a44', 15)],
    'QB-2014_SANDHILL_40-S.jpg': [('#d8c8a8', 30), ('#b59c7a', 25), ('#9a9690', 20), ('#f3efe6', 25)],
    'QB-2015_BADLANDS_40-S.jpg': [('#a5532f', 30), ('#c99a6c', 25), ('#5b4438', 25), ('#8f8a84', 20)],
    'QB-2016_CANYON_40-S.jpg': [('#b8613a', 30), ('#d9935e', 25), ('#e8d3b4', 25), ('#6e3f2a', 20)],
    'QB-2020_SANDPIPER_40-S.jpg': [('#8e8273', 30), ('#c8b9a0', 25), ('#f1ede6', 25), ('#4f4a45', 20)],
}
if __name__ == '__main__':
    for i, (n, p) in enumerate(FLAKES.items()): flake(n, p, 200 + i)
    for i, (n, p) in enumerate(QUARTZ.items()): quartz(n, p, 300 + i)
