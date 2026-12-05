# Procedural textures for the reef fish: body albedo, fin albedo+alpha, eye, scale normal map.
# Body UV: u = 0 tail .. 1 nose, v = 0 belly .. 1 back (side projection). Fin UV: s along base, t base->edge.
import numpy as np
from PIL import Image, ImageFilter
import os
OUT = '/home/claude/work/tex'; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(11)
BW, BH = 1024, 512
FW, FH = 512, 256

def hexc(h): return np.array([(h >> 16) & 255, (h >> 8) & 255, h & 255], float) / 255

def noise(w, h, cells, seed):
    r = np.random.default_rng(seed).random((cells, int(cells * h / w) + 2))
    im = Image.fromarray((r * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im, float) / 255

def fbm(w, h, seed, base=6):
    return (noise(w, h, base, seed) * 0.55 + noise(w, h, base * 2, seed + 1) * 0.28 + noise(w, h, base * 5, seed + 2) * 0.17)

U, V = np.meshgrid(np.linspace(0, 1, BW), np.linspace(1, 0, BH))   # V=1 at top row (back)

# ---------- scales: height + normal map (shared) ----------
def scale_height(w, h, nx=46):
    sx = w / nx; sy = sx * 0.62
    ys, xs = np.mgrid[0:h, 0:w].astype(float)
    row = np.floor(ys / sy)
    xo = xs + (row % 2) * sx * 0.5
    cx = (np.floor(xo / sx) + 0.5) * sx
    cy = (row + 0.15) * sy
    d = np.sqrt(((xo - cx) / (sx * 0.62)) ** 2 + ((ys - cy) / (sy * 1.25)) ** 2)
    return np.clip(1 - d, 0, 1) ** 0.6

SH = scale_height(BW, BH)
gy, gx = np.gradient(SH)
n = np.dstack([-gx * 6, gy * 6, np.ones_like(SH)])
n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(f'{OUT}/scales_n.png')

def finish(col, name, scale_amt=0.12, sheen=0.0):
    # countershading + scale shading + tiny noise
    shade = 0.80 + 0.28 * V[..., None]
    shade = np.where(V[..., None] < 0.3, shade * (1.0 + (0.3 - V[..., None]) * 0.6), shade)
    col = col * (1 - scale_amt + scale_amt * (0.6 + 0.6 * SH[..., None]))
    col = col * (0.95 + 0.1 * fbm(BW, BH, 99)[..., None])
    if sheen:
        col = col + sheen * (SH[..., None] ** 3) * np.array([1, 1, 1])
    col = np.clip(col, 0, 1)
    Image.fromarray((col * 255).astype(np.uint8)).save(f'{OUT}/body_{name}.png')

# ---------- emperor angelfish (juvenile): navy with white + blue concentric rings ----------
navy = hexc(0x0c1a3c); white = hexc(0xf2f4f8); eblue = hexc(0x3f8ff0)
col = np.ones((BH, BW, 3)) * navy
cx, cy = 0.22, 0.5
d = np.sqrt(((U - cx) * 2.0) ** 2 + (V - cy) ** 2) + 0.02 * fbm(BW, BH, 3)
rings = (d * 9.0) % 1.0
front = U > 0.62
arcs = ((U + 0.35 * (V - 0.5) ** 2) * 9.0) % 1.0
pat = np.where(front, arcs, rings)
col = np.where((np.abs(pat - 0.5) < 0.07)[..., None], white, col)
col = np.where((np.abs(pat - 0.18) < 0.04)[..., None], eblue, col)
col = np.where((np.abs(pat - 0.82) < 0.04)[..., None], eblue, col)
finish(col, 'angel', 0.08)

# ---------- lionfish: cream with maroon bands ----------
cream = hexc(0xf1e4d2); maroon = hexc(0x7c2418); rust = hexc(0xa8452a)
col = np.ones((BH, BW, 3)) * cream
w = U * 15 + 0.6 * (V - 0.5) + 0.25 * fbm(BW, BH, 5)
band = (w % 1.0)
col = np.where((band < 0.48)[..., None], maroon * 0.6 + rust * 0.4, col)
thin = ((U * 31 + 0.3 * V) % 1.0) < 0.12
col = np.where((thin & (band >= 0.48))[..., None], rust, col)
belly = V < 0.22
col = np.where(belly[..., None], col * 0.4 + cream * 0.6, col)
finish(col, 'lion', 0.06)

# ---------- goldfish: deep orange back, golden belly, metallic scales ----------
top = hexc(0xd84a06); mid = hexc(0xff7a12); bel = hexc(0xffc060)
t = V[..., None]
col = np.where(t > 0.5, mid + (top - mid) * ((t - 0.5) * 2), bel + (mid - bel) * (t * 2))
col = col * (0.92 + 0.12 * fbm(BW, BH, 7)[..., None])
finish(col, 'gold', 0.22, sheen=0.18)

# ---------- koi (kohaku/sanke): white with red patches, black spots ----------
kw = hexc(0xf3efe8); kr = hexc(0xe0401a); kb = hexc(0x141414)
col = np.ones((BH, BW, 3)) * kw
red = fbm(BW, BH, 21, 5) + 0.25 * (V - 0.4) + 0.18 * (U > 0.82)
col = np.where((red > 0.62)[..., None], kr, col)
blk = fbm(BW, BH, 33, 9)
col = np.where(((blk > 0.70) & (V > 0.45))[..., None], kb, col)
finish(col, 'koi', 0.25, sheen=0.12)

# ---------- lined surgeonfish: yellow / blue lines, pale belly ----------
yl = hexc(0xf4c41c); bl = hexc(0x2457c8); dk = hexc(0x101830); pale = hexc(0xd9d6e8)
col = np.ones((BH, BW, 3)) * yl
y = V + 0.06 * np.sin(U * 6) + 0.015 * fbm(BW, BH, 41)
lines = (y * 13) % 1.0
col = np.where((lines < 0.34)[..., None], bl, col)
col = np.where(((np.abs(lines - 0.0) < 0.05) | (np.abs(lines - 0.34) < 0.05))[..., None], dk, col)
col = np.where((V < 0.33)[..., None], pale * (0.9 + 0.1 * V[..., None]), col)
finish(col, 'surgeon', 0.06)

# ---------- fins ----------
S, T = np.meshgrid(np.linspace(0, 1, FW), np.linspace(1, 0, FH))
def fin(name, base_rgb, edge_rgb, a0, a1, rays=34, ray_dark=0.55, bands=None, edge_line=None):
    t = T[..., None]
    col = base_rgb * (1 - t) + edge_rgb * t
    ray = np.abs(((S * rays) % 1.0) - 0.5) < 0.09
    col = np.where(ray[..., None], col * ray_dark, col)
    if bands is not None:
        bc, freq = bands
        bm = (((T * freq) + 0.15 * np.sin(S * 20)) % 1.0) < 0.45
        col = np.where(bm[..., None], bc, col)
    if edge_line is not None:
        col = np.where((T > 0.9)[..., None], edge_line, col)
    alpha = a0 * (1 - T) + a1 * T
    alpha = np.where(ray, np.minimum(1, alpha + 0.2), alpha)
    alpha = alpha * (1 - np.clip((T - 0.93) / 0.07, 0, 1) * 0.7)
    alpha = alpha * (0.9 + 0.1 * noise(FW, FH, 30, 5))
    rgba = np.dstack([np.clip(col, 0, 1), np.clip(alpha, 0, 1)])
    Image.fromarray((rgba * 255).astype(np.uint8), 'RGBA').save(f'{OUT}/fin_{name}.png')

fin('angel', navy, navy * 1.3, 0.95, 0.85, rays=40, ray_dark=0.8, bands=(white * 0.9, 7), edge_line=eblue)
fin('lion', cream, cream, 0.75, 0.45, rays=22, ray_dark=0.9, bands=(maroon, 6))
fin('gold', hexc(0xff8a20), hexc(0xffc890), 0.85, 0.28, rays=46, ray_dark=0.78)
fin('koi', hexc(0xf6e6dc), hexc(0xf8f4f0), 0.7, 0.3, rays=40, ray_dark=0.85)
fin('surgeon', hexc(0x2a3a70), hexc(0x101a40), 0.95, 0.85, rays=30, ray_dark=0.8, edge_line=bl)

# ---------- eye ----------
E = 256
ys, xs = np.mgrid[0:E, 0:E] / (E - 1) * 2 - 1
r = np.sqrt(xs ** 2 + ys ** 2)
col = np.ones((E, E, 3)) * hexc(0xc89c3c)
col = col * (0.75 + 0.25 * np.cos(np.arctan2(ys, xs) * 18)[..., None] * 0.3 + 0.25)
col = np.where((r < 0.48)[..., None], hexc(0x050505), col)
col = np.where((r > 0.92)[..., None], hexc(0x1a1a1a), col)
hl = np.sqrt((xs + 0.22) ** 2 + (ys + 0.22) ** 2) < 0.12
col = np.where(hl[..., None], np.array([0.95, 0.95, 0.95]), col)
Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(f'{OUT}/eye.png')
print('textures ok')
