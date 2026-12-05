# Builds 5 reef fish species (nose at +X, up +Z, length 1) and exports reef_fish.glb
# python3 -I build_fish.py <out_dir>
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector

OUT = sys.argv[1]
TEX = '/home/claude/work/tex/'
bpy.ops.wm.read_factory_settings(use_empty=True)

def img(name, noncolor=False):
    im = bpy.data.images.load(TEX + name); im.pack()
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    return im

SCALES_N = img('scales_n.png', True)
EYE_IMG = img('eye.png')

def material(name, tex, rough=0.35, metal=0.0, alpha=False, normal=False, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = tex
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if alpha:
        nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    if normal:
        nt2 = nt.nodes.new('ShaderNodeTexImage'); nt2.image = SCALES_N
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.3
        nt.links.new(nt2.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    m.use_backface_culling = False
    return m

M_EYE = material('NMF_Eye', EYE_IMG, rough=0.05)

def smooth_interp(pts, xs):
    pts = np.array(pts, float)
    out = []
    for k in range(1, pts.shape[1]):
        y = np.interp(xs, pts[:, 0], pts[:, k])
        ker = np.hanning(9); ker /= ker.sum()
        yp = np.pad(y, 4, mode='edge')
        out.append(np.convolve(yp, ker, mode='valid'))
    return out

class Fish:
    def __init__(self, name, bl, prof, cy=None):
        self.name = name; self.bl = bl
        self.N = 64; self.M = 36
        us = np.linspace(0, 1, self.N)
        self.us = us
        self.top, self.bot, self.w = smooth_interp(prof, us)
        self.cy = np.zeros_like(us) if cy is None else np.interp(us, *zip(*cy))
        self.verts, self.faces, self.uvs, self.mats = [], [], [], []
        self.fin_faces_start = None

    def x(self, u): return 0.5 - u * self.bl
    def at(self, u, arr): return float(np.interp(u, self.us, arr))
    def top_y(self, u): return self.at(u, self.cy) + self.at(u, self.top)
    def bot_y(self, u): return self.at(u, self.cy) - self.at(u, self.bot)
    def half_w(self, u): return self.at(u, self.w)

    def add(self, verts, faces, uvs, mat):
        base = len(self.verts)
        self.verts += verts; self.uvs += uvs
        self.faces += [(tuple(base + i for i in f), mat) for f in faces]

    def body(self):
        V, F, UV = [], [], []
        xs = [self.x(u) for u in self.us]
        ymin = min(self.cy - self.bot); ymax = max(self.cy + self.top)
        xmin, xmax = min(xs), max(xs)
        def uv(x, y): return ((x - xmin) / (xmax - xmin), (y - ymin) / (ymax - ymin))
        for i, u in enumerate(self.us):
            for j in range(self.M):
                th = 2 * math.pi * j / self.M
                s, c = math.sin(th), math.cos(th)
                h = self.top[i] if s > 0 else self.bot[i]
                # slightly squarer cross-section for laterally compressed fish
                cc = math.copysign(abs(c) ** 0.85, c)
                ss = math.copysign(abs(s) ** 0.95, s)
                p = (xs[i], cc * self.w[i], self.cy[i] + ss * h)
                V.append(p); UV.append(uv(p[0], p[2]))
        M = self.M
        for i in range(self.N - 1):
            for j in range(M):
                a = i * M + j; b = i * M + (j + 1) % M
                F.append((a, a + M, b + M, b))
        nose = len(V); V.append((xs[0] + 0.012, 0, self.cy[0])); UV.append(uv(xs[0], self.cy[0]))
        for j in range(M): F.append((nose, (j + 1) % M, j))
        tail = len(V); V.append((xs[-1] - 0.005, 0, self.cy[-1])); UV.append(uv(xs[-1], self.cy[-1]))
        L = (self.N - 1) * M
        for j in range(M): F.append((tail, L + j, L + (j + 1) % M))
        self.add([Vector(v) for v in V], F, UV, 0)
        self.xp = xs[-1]

    def eyes(self, u=0.11, ry=0.35, r=0.028):
        x = self.x(u); y = self.at(u, self.cy) + ry * self.at(u, self.top)
        th = math.asin(max(-0.95, min(0.95, ry)))
        z = self.half_w(u) * math.cos(th) ** 0.85 + r * 0.25
        for side in (1, -1):
            V, F, UV = [], [], []
            n1, n2 = 10, 14
            for i in range(n1 + 1):
                ph = math.pi * i / n1
                for j in range(n2):
                    th = 2 * math.pi * j / n2
                    lx, ly, lz = math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)
                    V.append(Vector((x + lx * r, side * (z + lz * r * 0.7), y + ly * r)))
                    UV.append((0.5 + lx * 0.5, 0.5 + ly * 0.5))
            for i in range(n1):
                for j in range(n2):
                    a = i * n2 + j; b = i * n2 + (j + 1) % n2
                    F.append((a, b, b + n2, a + n2) if side == 1 else (a, a + n2, b + n2, b))
            self.add(V, F, UV, 2)

    def fin(self, base, edge, rows=8):
        # base, edge: lists of Vector of equal length -> lofted grid; UV (s, t)
        n = len(base); V, F, UV = [], [], []
        for i in range(n):
            for k in range(rows):
                t = k / (rows - 1)
                V.append(base[i].lerp(edge[i], t)); UV.append((i / (n - 1), t))
        for i in range(n - 1):
            for k in range(rows - 1):
                a = i * rows + k
                F.append((a, a + 1, a + rows + 1, a + rows))
        self.add(V, F, UV, 1)

    # helpers for typical fins
    def median_fin(self, u0, u1, height, top=True, n=40, back=0.06, shape=None, inset=0.008):
        base, edge = [], []
        for i in range(n):
            s = i / (n - 1); u = u0 + (u1 - u0) * s
            x = self.x(u)
            yb = (self.top_y(u) - inset) if top else (self.bot_y(u) + inset)
            h = height * (shape(s) if shape else math.sin(math.pi * min(1, s * 1.15)) ** 0.6 + 0.05)
            sgn = 1 if top else -1
            base.append(Vector((x, 0, yb)))
            edge.append(Vector((x - back * s - 0.02, 0, yb + sgn * h)))
        self.fin(base, edge)

    def caudal(self, R, spread=55, rshape=None, hgt=None, n=40):
        xp = self.xp + 0.01
        hb = hgt if hgt else self.at(1.0, self.top) * 0.9
        base, edge = [], []
        for i in range(n):
            s = i / (n - 1)
            phi = math.radians(-spread + 2 * spread * s)
            r = R * (rshape(s) if rshape else 1.0)
            yb = -hb + 2 * hb * s
            base.append(Vector((xp + 0.015, 0, self.at(1.0, self.cy) + yb)))
            edge.append(Vector((xp - r * math.cos(phi), 0, self.at(1.0, self.cy) + yb * 0.6 + r * math.sin(phi) * 1.05)))
        self.fin(base, edge)

    def paired(self, u, yoff, length, height, out=0.08, droop=-0.03, n=16, rshape=None, spread=None):
        # pectoral / pelvic pair: base vertical segment on the flank, edge fanned backward
        x = self.x(u); yc = self.at(u, self.cy) + yoff
        z0 = self.half_w(u) * 0.9
        for side in (1, -1):
            base, edge = [], []
            for i in range(n):
                s = i / (n - 1)
                yb = yc - height * 0.25 + height * 0.5 * s
                if spread:
                    phi = math.radians(spread[0] + (spread[1] - spread[0]) * s)
                    r = length * (rshape(s) if rshape else 1)
                    e = Vector((x - r * math.cos(phi), side * (z0 + out * (rshape(s) if rshape else 1)), yc + r * math.sin(phi)))
                else:
                    r = length * (rshape(s) if rshape else math.sin(math.pi * (0.15 + 0.85 * s)) ** 0.5)
                    e = Vector((x - r, side * (z0 + out), yb + droop + (s - 0.5) * height * 0.8))
                base.append(Vector((x, side * z0, yb)))
                edge.append(e)
            if side == -1:
                base.reverse(); edge.reverse()
            self.fin(base, edge)

    def build(self, sp):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(v) for v in self.verts], [], [f for f, m in self.faces])
        uv = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            poly.material_index = self.faces[poly.index][1]
            poly.use_smooth = True
            for li in poly.loop_indices:
                uv.data[li].uv = self.uvs[me.loops[li].vertex_index]
        metal = {'gold': 0.25, 'koi': 0.12}.get(sp, 0.03)
        me.materials.append(material(f'NMF_{sp}_Body', img(f'body_{sp}.png'), rough=0.32, metal=metal, normal=True))
        me.materials.append(material(f'NMF_{sp}_Fin', img(f'fin_{sp}.png'), rough=0.45, alpha=True))
        me.materials.append(M_EYE)
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

objs = []
# ── Emperor angelfish (juvenile) ──
f = Fish('Fish_Angel', 0.74, [(0, .02, .02, .010), (.07, .12, .11, .040), (.22, .28, .26, .065), (.48, .33, .31, .070), (.72, .25, .23, .055), (.9, .10, .10, .035), (1, .065, .065, .025)])
f.body(); f.eyes(0.13, 0.25, 0.03)
f.median_fin(0.32, 0.97, 0.15, True, back=0.1, shape=lambda s: 0.25 + 0.75 * math.sin(math.pi * min(1, 0.2 + s * 0.85)) ** 0.7)
f.median_fin(0.44, 0.97, 0.13, False, back=0.1, shape=lambda s: 0.25 + 0.75 * math.sin(math.pi * min(1, 0.2 + s * 0.85)) ** 0.7)
f.caudal(0.22, 58, rshape=lambda s: 0.8 + 0.2 * math.sin(math.pi * s))
f.paired(0.28, -0.04, 0.12, 0.06, out=0.05)
f.paired(0.33, -0.22, 0.10, 0.03, out=0.02, droop=-0.06)
objs.append(f.build('angel'))

# ── Lionfish ──
f = Fish('Fish_Lion', 0.78, [(0, .02, .02, .015), (.08, .09, .07, .050), (.28, .15, .12, .085), (.55, .14, .11, .075), (.8, .08, .07, .045), (1, .04, .04, .025)])
f.body(); f.eyes(0.1, 0.45, 0.026)
spines = lambda s: (0.35 + 0.65 * abs(math.sin(13 * math.pi * s)) ** 3) * (1.0 - 0.35 * s) if s < 0.62 else 0.45 * math.sin(math.pi * ((s - 0.62) / 0.38 * 0.9 + 0.1)) ** 0.6
f.median_fin(0.18, 0.95, 0.34, True, n=80, back=0.12, shape=spines)
f.median_fin(0.58, 0.95, 0.14, False, back=0.08)
f.caudal(0.17, 55, rshape=lambda s: 0.85 + 0.15 * math.sin(math.pi * s))
fan = lambda s: 0.55 + 0.45 * abs(math.sin(11 * math.pi * s)) ** 2
f.paired(0.24, -0.02, 0.46, 0.10, out=0.22, n=60, rshape=fan, spread=(70, -60))
f.paired(0.36, -0.12, 0.16, 0.04, out=0.04, droop=-0.08)
objs.append(f.build('lion'))

# ── Goldfish (comet) ──
f = Fish('Fish_Gold', 0.6, [(0, .03, .03, .030), (.1, .13, .11, .095), (.35, .21, .17, .13), (.62, .19, .15, .11), (.86, .09, .07, .06), (1, .05, .05, .035)])
f.body(); f.eyes(0.13, 0.25, 0.03)
f.median_fin(0.3, 0.68, 0.13, True, back=0.06)
f.median_fin(0.72, 0.9, 0.07, False, back=0.04)
f.caudal(0.44, 42, rshape=lambda s: 0.45 + 0.55 * abs(2 * s - 1) ** 0.8)
f.paired(0.27, -0.06, 0.11, 0.05, out=0.05)
f.paired(0.48, -0.16, 0.09, 0.03, out=0.03, droop=-0.06)
objs.append(f.build('gold'))

# ── Koi ──
f = Fish('Fish_Koi', 0.8, [(0, .03, .03, .030), (.1, .095, .075, .085), (.35, .145, .105, .115), (.62, .13, .095, .10), (.86, .07, .055, .05), (1, .04, .04, .03)])
f.body(); f.eyes(0.1, 0.25, 0.022)
f.median_fin(0.35, 0.78, 0.08, True, back=0.05)
f.median_fin(0.8, 0.93, 0.05, False, back=0.03)
f.caudal(0.25, 45, rshape=lambda s: 0.55 + 0.45 * abs(2 * s - 1) ** 0.9)
f.paired(0.2, -0.05, 0.13, 0.06, out=0.07)
f.paired(0.5, -0.1, 0.08, 0.03, out=0.03, droop=-0.05)
objs.append(f.build('koi'))

# ── Lined surgeonfish ──
f = Fish('Fish_Surgeon', 0.76, [(0, .03, .03, .020), (.08, .13, .10, .045), (.32, .23, .19, .065), (.6, .21, .17, .06), (.86, .085, .075, .035), (1, .045, .045, .022)])
f.body(); f.eyes(0.12, 0.35, 0.026)
f.median_fin(0.22, 0.95, 0.065, True, back=0.03, shape=lambda s: 0.6 + 0.4 * math.sin(math.pi * s))
f.median_fin(0.45, 0.95, 0.065, False, back=0.03, shape=lambda s: 0.6 + 0.4 * math.sin(math.pi * s))
f.caudal(0.24, 55, rshape=lambda s: 0.4 + 0.6 * abs(2 * s - 1) ** 0.6)
f.paired(0.27, -0.03, 0.13, 0.05, out=0.05)
objs.append(f.build('surgeon'))

for i, o in enumerate(objs):
    o.location = (0, 0, 0)
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/reef_fish.blend', compress=True)
bpy.ops.export_scene.gltf(filepath=OUT + '/reef_fish_raw.glb', export_format='GLB', export_yup=True)
print('fish ok', [(o.name, len(o.data.polygons)) for o in objs])
