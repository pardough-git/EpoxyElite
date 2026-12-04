import numpy as np, sys
from PIL import Image, ImageFilter

def hash2(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0

def quartz(u, v, scale, seed, dist):
    # granular quartz: per-cell random tone, averaged when far away (anti-alias by blending to mean)
    iu = np.floor(u * scale).astype(np.int64); iv = np.floor(v * scale).astype(np.int64)
    r = hash2(iu, iv, seed)
    r2 = hash2(iu + 7, iv + 3, seed + 1)
    # palette: charcoal, mid gray, light gray, a few white and blue-gray granules
    base = np.where(r < .30, .24, np.where(r < .62, .36, np.where(r < .90, .48, .74)))
    tint = np.stack([base, base, base * 1.03 + .02 * (r2 > .7)], -1)
    fade = np.clip((dist - 0.5) / 5, 0, 1)[..., None] * 0.85
    return tint * (1 - fade) + .37 * fade

def render(W, H, cam, look_yaw, pitch, out, seed=3):
    fov = 0.95
    ys, xs = np.mgrid[0:H, 0:W]
    px = (xs / W - .5) * 2 * np.tan(fov / 2); py = -(ys / H - .5) * 2 * np.tan(fov / 2) * H / W
    d = np.stack([px, py, np.ones_like(px)], -1)
    cp, sp = np.cos(pitch), np.sin(pitch); cy, sy = np.cos(look_yaw), np.sin(look_yaw)
    d = np.stack([d[..., 0], d[..., 1] * cp + d[..., 2] * sp, -d[..., 1] * sp + d[..., 2] * cp], -1)
    d = np.stack([d[..., 0] * cy + d[..., 2] * sy, d[..., 1], -d[..., 0] * sy + d[..., 2] * cy], -1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    ox, oy, oz = cam
    inf = 1e9
    WALL_X, FAR_Z, COVE, RIGHT_X = -0.45, 40.0, 0.15, 1.7
    t_floor = np.where(d[..., 1] < -1e-6, -oy / np.minimum(d[..., 1], -1e-6), inf)
    t_wall = np.where(d[..., 0] < -1e-6, (WALL_X - ox) / np.minimum(d[..., 0], -1e-6), inf)
    t_far = np.where(d[..., 2] > 1e-6, (FAR_Z - oz) / np.maximum(d[..., 2], 1e-6), inf)
    t_right = np.where(d[..., 0] > 1e-6, (RIGHT_X - ox) / np.maximum(d[..., 0], 1e-6), inf)
    t = np.minimum(np.minimum(np.minimum(t_floor, t_wall), t_far), t_right)
    P = np.stack([ox + d[..., 0] * t, oy + d[..., 1] * t, oz + d[..., 2] * t], -1)
    img = np.zeros((H, W, 3))
    fl = (t == t_floor); wl = ((t == t_wall) | (t == t_right)) & ~fl; fr = ~fl & ~wl
    # floor
    q = quartz(P[..., 0], P[..., 2], 520, seed, t)
    # glossy reflection streak of a ceiling light running down the hall at x ~ 0.9
    gx = P[..., 0]
    peel = 0.82 + 0.18 * np.sin(P[..., 2] * 2.3 + np.sin(gx * 5) * 1.2) * np.sin(gx * 4 + P[..., 2] * 1.1)
    streak = np.exp(-((gx - 0.7) / (0.22 + 0.03 * P[..., 2])) ** 2) * np.clip((P[..., 2] - .3) / 5, 0, 1) * peel
    sparkle = (hash2(np.floor(P[..., 0] * 160).astype(np.int64), np.floor(P[..., 2] * 160).astype(np.int64), 99) > .93) * np.clip(1 - t / 5, 0, 1)
    floor = q * 0.95 + streak[..., None] * 0.55 + sparkle[..., None] * 0.25
    # darker reflection of the wall/cove near the wall
    near_wall = np.exp(-((gx - WALL_X) / 0.25) ** 2)
    floor *= (1 - 0.35 * near_wall)[..., None]
    img[fl] = floor[fl]
    # wall: cove base (quartz, blue-gray) under painted block
    y = P[..., 1]; z = P[..., 2] + np.where(P[..., 0] > 0, 0.13, 0)
    cove = quartz(z, y, 520, seed + 5, t) * np.array([0.97, 1.0, 1.06])
    block = np.full(y.shape + (3,), 0.90)
    mortar = (np.abs(((y - COVE) % 0.2) - 0.1) > 0.095) | (np.abs(((z + np.floor((y - COVE) / 0.2) * 0.2) % 0.4) - 0.2) > 0.196)
    block[mortar] = 0.80
    noise = (hash2(np.floor(z * 300).astype(np.int64), np.floor(y * 300).astype(np.int64), 11) - .5) * .05
    block += noise[..., None]
    wallc = np.where((y < COVE)[..., None], cove, block)
    wallc *= (0.75 + 0.25 * np.clip(1 - t / 25, 0, 1))[..., None]
    img[wl] = wallc[wl]
    # far wall: warm beige with a dark base strip
    farc = np.where((P[..., 1] < 0.12)[..., None], np.array([.25, .25, .27]), np.array([.80, .76, .66]))
    img[fr] = farc[fr]
    # atmospheric falloff & vignette
    img *= (1 - 0.15 * (((xs / W - .5) * 1.6) ** 2 + ((ys / H - .5) * 1.4) ** 2))[..., None]
    img = np.clip(img, 0, 1) ** 0.95
    im = Image.fromarray((img * 255).astype('uint8'))
    # slight depth blur for distance
    far = im.filter(ImageFilter.GaussianBlur(1.4))
    m = Image.fromarray((np.clip((t - 4) / 8, 0, 1) * 255).astype('uint8'))
    im = Image.composite(far, im, m).filter(ImageFilter.UnsharpMask(1, 40, 2))
    im.save(out, quality=86)

S = 3
render(1024 * S, 682 * S, (-0.12, 0.30, 0.0), 0.02, -0.26, 'gen/q1.jpg')
render(1024 * S, 576 * S, (0.45, 0.45, 0.0), -0.12, -0.30, 'gen/q2.jpg', seed=8)
for f, (w, h) in (('q1', (1024, 682)), ('q2', (1024, 576))):
    Image.open(f'gen/{f}.jpg').resize((w, h), Image.LANCZOS).save(f'gen/{f}.jpg', quality=85)
