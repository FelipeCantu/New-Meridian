# Lotus flower, lily pad and antique key -> lotus.glb  (python3 -I build_lotus.py <out_dir>)
import bpy, sys, math, random
import numpy as np
from PIL import Image
from mathutils import Vector, Matrix
OUT = sys.argv[1]; T = '/home/claude/work/tex/'
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------- textures ----------
W, H = 256, 512
s, t = np.meshgrid(np.linspace(0, 1, W), np.linspace(1, 0, H))
base = np.array([0.97, 0.93, 0.90]); tip = np.array([0.93, 0.52, 0.62]); root = np.array([0.95, 0.96, 0.82])
k = np.clip((t - 0.45) / 0.55, 0, 1)[..., None] ** 1.6
col = base * (1 - k) + tip * k
col = np.where((t < 0.15)[..., None], root * (1 - t[..., None] / 0.15) + col * (t[..., None] / 0.15), col)
veins = np.abs(((s - 0.5) * (14 / (0.3 + t)) ) % 1.0 - 0.5) < 0.05
col = np.where(veins[..., None], col * 0.93, col)
Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(T + 'petal.png')

P = 512
ys, xs = np.mgrid[0:P, 0:P] / (P - 1) * 2 - 1
r = np.sqrt(xs ** 2 + ys ** 2); a = np.arctan2(ys, xs)
g1 = np.array([0.10, 0.30, 0.12]); g2 = np.array([0.22, 0.45, 0.16]); rim = np.array([0.30, 0.16, 0.12])
col = g1 * (1 - r[..., None]) + g2 * r[..., None]
vein = np.abs(((a / (2 * np.pi)) * 26) % 1.0 - 0.5) < 0.035
col = np.where(vein[..., None], col * 1.25, col)
col = np.where((r > 0.975)[..., None], rim, col)
rnd = np.random.default_rng(2).random((32, 32))
col = col * (0.9 + 0.2 * np.asarray(Image.fromarray((rnd * 255).astype(np.uint8)).resize((P, P), Image.BICUBIC), float)[..., None] / 255)
Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(T + 'pad.png')

def mat_tex(name, file, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    tx = m.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(T + file); tx.image.pack()
    m.node_tree.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; m.use_backface_culling = False
    return m

def mat_col(name, rgb, rough=0.5, metal=0.0, emis=None, estr=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emis:
        b.inputs['Emission Color'].default_value = (*emis, 1); b.inputs['Emission Strength'].default_value = estr
    return m

M_PETAL = mat_tex('NML_Petal', 'petal.png', 0.55)
M_PAD = mat_tex('NML_Pad', 'pad.png', 0.4)
M_POD = mat_col('NML_Pod', (0.85, 0.62, 0.12), 0.6, emis=(1.0, 0.7, 0.2), estr=0.25)
M_STAMEN = mat_col('NML_Stamen', (0.95, 0.78, 0.25), 0.6)
M_KEY = mat_col('NML_Key', (0.36, 0.26, 0.14), 0.45, 0.85)

class Builder:
    def __init__(self): self.v, self.f, self.uv, self.m = [], [], [], []
    def grid(self, fn, nu, nv, mat, uvfn=None):
        b = len(self.v)
        for i in range(nu):
            for j in range(nv):
                u, w = i / (nu - 1), j / (nv - 1)
                self.v.append(fn(u, w)); self.uv.append(uvfn(u, w) if uvfn else (u, w))
        for i in range(nu - 1):
            for j in range(nv - 1):
                a = b + i * nv + j
                self.f.append((a, a + nv, a + nv + 1, a + 1)); self.m.append(mat)
    def obj(self, name, mats):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in self.v], [], self.f)
        uvl = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            poly.material_index = self.m[poly.index]; poly.use_smooth = True
            for li in poly.loop_indices: uvl.data[li].uv = self.uv[me.loops[li].vertex_index]
        for m in mats: me.materials.append(m)
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

# ---------- lotus ----------
B = Builder()
def petal(rot, tilt, length, width, cup):
    R = Matrix.Rotation(rot, 3, 'Z') @ Matrix.Rotation(tilt, 3, 'Y')
    def fn(u, w):
        # u across (0..1), w along length (0 base .. 1 tip)
        x = (u - 0.5) * width * math.sin(math.pi * min(1, 0.08 + w * 0.92)) ** 0.7 * (1 - 0.35 * w ** 3)
        z = length * w
        y = -cup * (1 - (2 * u - 1) ** 2) * math.sin(math.pi * w * 0.9) + 0.05 * length * w ** 2
        p = Vector((y, x, z))   # petal grows along +Z then tilted outward around Y
        return R @ p
    B.grid(fn, 9, 14, 0)
rings = [(10, 1.25, 0.55, 0.36, 0.06), (8, 0.85, 0.5, 0.34, 0.07), (6, 0.45, 0.42, 0.28, 0.06)]
for n, tilt, L, Wd, cup in rings:
    off = random.random()
    for i in range(n):
        petal(2 * math.pi * (i + off) / n, tilt + random.uniform(-0.08, 0.08), L * random.uniform(0.92, 1.05), Wd, cup)
# seed pod
def pod(u, w):
    a = 2 * math.pi * u
    r = 0.11 * (0.75 + 0.25 * w) if w < 0.98 else 0.11 * (1 - (w - 0.98) / 0.02 * 0.9)
    return Vector((math.cos(a) * r, math.sin(a) * r, 0.02 + 0.12 * min(w, 0.98)))
B.grid(pod, 20, 6, 1)
cap = len(B.v); B.v.append(Vector((0, 0, 0.14))); B.uv.append((0.5, 0.5))
for i in range(19):
    a = 2 * math.pi * i / 19; a2 = 2 * math.pi * (i + 1) / 19
    i0 = len(B.v); B.v += [Vector((math.cos(a) * 0.11, math.sin(a) * 0.11, 0.14)), Vector((math.cos(a2) * 0.11, math.sin(a2) * 0.11, 0.14))]
    B.uv += [(0, 0), (1, 0)]; B.f.append((cap, i0, i0 + 1)); B.m.append(1)
# stamens
for i in range(36):
    a = 2 * math.pi * i / 36 + random.uniform(-0.05, 0.05)
    def st(u, w, a=a):
        rr = 0.13 + 0.06 * w; aa = a + (u - 0.5) * 0.06
        return Vector((math.cos(aa) * rr, math.sin(aa) * rr, 0.02 + 0.12 * w))
    B.grid(st, 2, 3, 2)
lotus = B.obj('Lotus', [M_PETAL, M_POD, M_STAMEN])

# ---------- lily pad ----------
B = Builder()
notch = 0.22
def pad(u, w):
    a = notch / 2 + (2 * math.pi - notch) * u
    r = 0.85 * w
    z = 0.015 * math.sin(a * 5) * w ** 2 + 0.02 * w ** 3
    return Vector((math.cos(a) * r, math.sin(a) * r, z))
B.grid(pad, 48, 8, 0, uvfn=lambda u, w: (0.5 + 0.5 * w * math.cos(notch / 2 + (2 * math.pi - notch) * u),
                                            0.5 + 0.5 * w * math.sin(notch / 2 + (2 * math.pi - notch) * u)))
padobj = B.obj('LilyPad', [M_PAD])

# ---------- antique key ----------
B = Builder()
def tube(path, radius, nu=24, nv=10):
    def fn(u, w):
        p, tng = path(u)
        nrm = tng.orthogonal().normalized(); bn = tng.cross(nrm).normalized()
        a = 2 * math.pi * w
        return p + (nrm * math.cos(a) + bn * math.sin(a)) * radius(u)
    B.grid(fn, nu, nv, 0)
# bow: ring + inner trefoil loops
tube(lambda u: (Vector((math.cos(2 * math.pi * u) * 0.16, 0, 0.16 + math.sin(2 * math.pi * u) * 0.16)), Vector((-math.sin(2 * math.pi * u), 0, math.cos(2 * math.pi * u)))), lambda u: 0.026, 48)
for k in range(3):
    c = Vector((math.cos(k * 2.094 + 1.57) * 0.07, 0, 0.16 + math.sin(k * 2.094 + 1.57) * 0.07))
    tube(lambda u, c=c: (c + Vector((math.cos(2 * math.pi * u) * 0.06, 0, math.sin(2 * math.pi * u) * 0.06)), Vector((-math.sin(2 * math.pi * u), 0, math.cos(2 * math.pi * u)))), lambda u: 0.012, 32)
# collar + shaft
tube(lambda u: (Vector((0, 0, -0.02 - 0.06 * u)), Vector((0, 0, -1))), lambda u: 0.035 + 0.01 * math.sin(math.pi * u), 8)
tube(lambda u: (Vector((0, 0, -0.08 - 0.62 * u)), Vector((0, 0, -1))), lambda u: 0.022, 12)
# bit (teeth) as small boxes
def box(c, size):
    b0 = len(B.v)
    for dx in (-1, 1):
        for dy in (-1, 1):
            for dz in (-1, 1):
                B.v.append(Vector((c[0] + dx * size[0], c[1] + dy * size[1], c[2] + dz * size[2]))); B.uv.append((0, 0))
    for q in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]:
        B.f.append(tuple(b0 + i for i in q)); B.m.append(0)
box((0.07, 0, -0.62), (0.05, 0.012, 0.035)); box((0.11, 0, -0.66), (0.025, 0.012, 0.03)); box((0.07, 0, -0.69), (0.05, 0.012, 0.012))
key = B.obj('Key', [M_KEY])

lotus.location = (-1.5, 0, 0); padobj.location = (0, 0, 0); key.location = (1.6, 0, 0.3)
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/lotus.blend', compress=True)
for o in (lotus, padobj, key): o.location = (0, 0, 0)
bpy.ops.export_scene.gltf(filepath=OUT + '/lotus_raw.glb', export_format='GLB', export_yup=True)
print('lotus ok', len(lotus.data.polygons), len(padobj.data.polygons), len(key.data.polygons))
