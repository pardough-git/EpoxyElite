"""Original procedural metallic-epoxy images (marbled swirls) for the Epoxy Elite site."""
import numpy as np, sys, os
from PIL import Image, ImageFilter

class Noise:
    def __init__(self, seed, n=256):
        self.g = np.random.default_rng(seed).random((n, n)); self.n = n
    def __call__(self, x, y):
        n = self.n; xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64)
        fx, fy = x - xi, y - yi; sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        g = self.g; x0, y0 = xi % n, yi % n; x1, y1 = (xi + 1) % n, (yi + 1) % n
        a, b, c, d = g[y0, x0], g[y0, x1], g[y1, x0], g[y1, x1]
        return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy
    def fbm(self, x, y, oct=5):
        out = 0; amp = .5
        for o in range(oct):
            out = out + amp * self(x, y); x = x * 2.03 + 17.1; y = y * 2.01 + 3.7; amp *= .5
        return out

def marble(size, colors, seed, scale=3, warp=0.22):
    N = Noise(seed)
    yy, xx = np.mgrid[0:size, 0:size] / size * scale
    qx = N.fbm(xx, yy); qy = N.fbm(xx + 5.2, yy + 1.3)
    rx = N.fbm(xx + 4 * qx + 1.7, yy + 4 * qy + 9.2); ry = N.fbm(xx + 4 * qx + 8.3, yy + 4 * qy + 2.8)
    f = N.fbm(xx + 4 * rx, yy + 4 * ry, 6)
    f = (f - f.min()) / (f.max() - f.min())
    cols = np.array(colors) / 255.0; n = len(cols)
    # broad colour zones from r, fine flowing bands from f
    zone = np.clip((np.hypot(rx - .5, ry - .5) * 3.2 + f * .6), 0, .999) * (n - 1)
    i = zone.astype(int); t = zone - i; t = t * t * (3 - 2 * t)
    img = cols[i] * (1 - t[..., None]) + cols[np.minimum(i + 1, n - 1)] * t[..., None]
    bands = np.sin(f * 42 + rx * 6) * .5 + .5
    img *= (0.80 + 0.30 * bands ** 3)[..., None]
    lines = np.exp(-((f * 18) % 1 - .5) ** 2 / .004)
    img += lines[..., None] * .10 * cols.max(0)
    sheen = N.fbm(xx * 2 + 30, yy * 2 + 30, 3)
    img *= (0.75 + 0.5 * sheen)[..., None]
    img += (np.random.default_rng(seed).random((size, size, 1)) - .5) * .03
    return np.clip(img, 0, 1)

def to_img(a): return Image.fromarray((a * 255).astype('uint8'))

def room(colors, seed, W, H, out):
    S = 2600
    tex = to_img(marble(S, colors, seed, scale=2.2))
    # perspective floor: far edge (top of floor area) shows full texture width
    hz = int(H * 0.2)
    fh = H - hz
    def coeffs(pa, pb):
        m = []
        for (x, y), (X, Y) in zip(pa, pb):
            m += [[x, y, 1, 0, 0, 0, -X * x, -X * y], [0, 0, 0, x, y, 1, -Y * x, -Y * y]]
        return np.linalg.solve(np.array(m, float), np.array(pb, float).reshape(8)).tolist()
    c = coeffs([(0, 0), (W, 0), (W, fh), (0, fh)], [(0, 0), (S, 0), (S * .72, S), (S * .28, S)])
    floor = np.asarray(tex.transform((W, fh), Image.PERSPECTIVE, c, Image.BICUBIC)).astype(float) / 255
    yy, xx = np.mgrid[0:fh, 0:W]; v = yy / fh; u = xx / W
    # wall + baseboard at top
    wall = np.zeros((hz, W, 3)) + np.array([.80, .74, .64])
    wall *= (0.85 + 0.15 * np.linspace(0, 1, hz))[:, None, None]
    wall[-int(hz * .12):] = [.95, .94, .92]
    # mirror reflection of the wall/baseboard in the gloss near the top of the floor
    refl_h = int(fh * .22)
    refl = wall[::-1][:refl_h] if refl_h <= hz else np.resize(wall[::-1], (refl_h, W, 3))
    k = np.clip(1 - np.arange(refl_h) / refl_h, 0, 1)[:, None, None] * .45
    floor[:refl_h] = floor[:refl_h] * (1 - k) + refl * k
    # ceiling light reflections: soft bright ellipses
    for (cx, cy, rx, ry, a) in [(.42, .30, .07, .03, .9), (.66, .62, .05, .035, .8), (.25, .75, .06, .05, .55)]:
        g = np.exp(-(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2))
        floor += g[..., None] * a
    floor *= (0.9 + 0.15 * v)[..., None]
    img = np.concatenate([wall, floor], 0)
    img *= (1 - .18 * ((np.mgrid[0:H, 0:W][1] / W - .5) ** 2 * 2 + (np.mgrid[0:H, 0:W][0] / H - .55) ** 2 * 2))[..., None]
    im = to_img(np.clip(img, 0, 1))
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(out, quality=86)

def hexc(s): return [int(s[i:i + 2], 16) for i in (1, 3, 5)]

if __name__ == '__main__':
    outdir = sys.argv[1]
    BRONZE = [hexc('#0a0a0c'), hexc('#7a4a2a'), hexc('#c98a55'), hexc('#1c1512'), hexc('#0a0a0c'), hexc('#0a0a0c')]
    PEARL = [hexc('#0d0e10'), hexc('#3c3f45'), hexc('#a7aab0'), hexc('#e2e3e5'), hexc('#5a5e66'), hexc('#121315')]
    room(BRONZE, 4, 1024, 687, f'{outdir}/metallic-bronze-black-1024x687.jpg')
    room(PEARL, 9, 1024, 683, f'{outdir}/metallic-pearl-gray-1024x683.jpg')
    SW = {
        'PB-101_whalepearl': ['#5c6268', '#9aa0a6', '#e6e6e2', '#70767c'],
        'PB-102_greatwhitecaviardolphin': ['#141416', '#7d8287', '#eeeeea', '#3a3d41'],
        'PB-103_pearlocean': ['#16406a', '#3f6f9c', '#e4e4df', '#1f4f80'],
        'PB-104_azureocean': ['#0f2f5c', '#2c6aa8', '#7fb4e0', '#1b4a86'],
        'PB-105_mauicaribbeangreatwhite': ['#0f5a63', '#25a0a8', '#e8ecea', '#1a7a82'],
        'PB-106_margaritakona': ['#3a2416', '#7a8d2a', '#b9cc58', '#5a3a22'],
        'PB-107_sandalsandbar': ['#8a6c4c', '#c6a982', '#e8d8bc', '#a3845f'],
        'PB-108_shipwrecklager': ['#2a1c14', '#6b4a2a', '#c8962e', '#3e2a1a'],
        'PB-109_starfishcoral': ['#b5462a', '#e0794e', '#f2b49a', '#c85a36'],
    }
    for i, (name, cols) in enumerate(SW.items()):
        a = marble(760, [hexc(c) for c in cols], 100 + i, scale=1.6)
        to_img(a).resize((380, 380), Image.LANCZOS).save(f'{outdir}/{name}.jpg', quality=86)
