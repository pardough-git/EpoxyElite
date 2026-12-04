import random, math, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np

def texture(pal, seed, S=2400, n=170000, size=(5, 11)):
    rnd = random.Random(seed)
    cols, w = zip(*pal)
    im = Image.new('RGB', (S, S), cols[0]); d = ImageDraw.Draw(im)
    for _ in range(n):
        c = rnd.choices(cols, w)[0]
        c = tuple(max(0, min(255, v + rnd.randint(-6, 6))) for v in c)
        x, y = rnd.uniform(-20, S + 20), rnd.uniform(-20, S + 20)
        r = rnd.uniform(*size); k = rnd.randint(5, 8); a0 = rnd.uniform(0, 6.28)
        pts = [(x + r * rnd.uniform(.45, 1) * math.cos(a0 + i * 6.283 / k), y + r * rnd.uniform(.45, 1) * math.sin(a0 + i * 6.283 / k)) for i in range(k)]
        d.polygon(pts, fill=c)
    return im

def floor(tex, out):
    S = tex.size[0]
    # perspective: top edge far (narrower region shown larger), bottom near
    W = H = 1200
    src_quad = [(0, 0), (S, 0), (S*0.68, S), (S*0.32, S)]  # tl tr br bl in texture
    # find coeffs mapping output -> input
    def coeffs(pa, pb):
        m = []
        for (x, y), (X, Y) in zip(pa, pb):
            m.append([x, y, 1, 0, 0, 0, -X*x, -X*y]); m.append([0, 0, 0, x, y, 1, -Y*x, -Y*y])
        A = np.array(m, float); B = np.array(pb, float).reshape(8)
        return np.linalg.solve(A, B).tolist()
    c = coeffs([(0,0),(W,0),(W,H),(0,H)], src_quad)
    im = tex.transform((W, H), Image.PERSPECTIVE, c, Image.BICUBIC)
    a = np.asarray(im).astype(float) / 255
    yy, xx = np.mgrid[0:H, 0:W] / H
    # soft overhead light reflection + gentle falloff
    glow = np.exp(-(((xx - .62) / .45) ** 2 + ((yy - .30) / .22) ** 2))
    a = a * 0.85 + a.mean((0, 1)) * 0.15
    a = a * (0.86 + 0.16 * yy[..., None]) + 0.10 * glow[..., None]
    a = a * (1 - 0.18 * ((xx - .5) ** 2 + (yy - .55) ** 2)[..., None])
    a += np.random.default_rng(1).normal(0, .012, a.shape)
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8'))
    # depth of field: blur far area
    far = im.filter(ImageFilter.GaussianBlur(1.6))
    mask = Image.fromarray((np.clip(1 - yy / .35, 0, 1) * 255).astype('uint8'))
    im = Image.composite(far, im, mask)
    im = im.resize((600, 600), Image.LANCZOS)
    im.save(out, quality=82)

MERINO = [((112,116,122),30),((84,88,95),14),((86,86,118),24),((172,124,78),18),((226,200,186),14)]
MOON = [((196,194,191),30),((168,166,164),20),((222,220,217),22),((240,238,234),18),((146,144,142),10)]
CHICKADEE = [((226,214,190),28),((206,182,150),18),((136,132,126),18),((62,50,48),14),((242,240,236),14),((176,170,160),8)]
CANYON = [((228,218,198),26),((198,186,166),20),((194,98,60),18),((62,140,160),16),((60,50,50),14),((240,236,226),6)]
JOBS = {'merino': (MERINO, 7, 'FB-971_MERINO_1.4.jpg'), 'moonmist': (MOON, 11, 'FB-906_MOONMIST_1.4.jpg'),
        'chickadee': (CHICKADEE, 13, 'FB-967_CHICKADEE_1.4.jpg'), 'coldwater': (CANYON, 17, 'FB-304_COLDWATERCANYON_1.4.jpg')}
for name in (sys.argv[2:] or JOBS):
    pal, seed, fn = JOBS[name]
    floor(texture(pal, seed), sys.argv[1] + '/' + fn)
