# Realistic seabed boulders -> rocks.glb  (python3 -I build_rocks.py <out_dir>)
# Each rock: icosphere -> squashed -> fractured by plane cuts -> fbm weathering,
# vertex colours (stone mottling, darker cracks, algae on top-facing surfaces)
# plus a tiling grain texture and normal map for close-up detail.
import bpy, bmesh, sys, math
import numpy as np
from PIL import Image
OUT = sys.argv[1]; T = '/home/claude/work/tex/'
bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------- tiling detail textures ----------
def tile_noise(n, cells, seed):
    r = np.random.default_rng(seed).random((cells, cells))
    r = np.tile(r, (3, 3))
    im = Image.fromarray((r * 255).astype(np.uint8)).resize((n * 3, n * 3), Image.BICUBIC)
    a = np.asarray(im, float)[n:2 * n, n:2 * n] / 255
    return a
N = 512
h = sum(tile_noise(N, c, s) * w for c, s, w in [(8, 1, 0.45), (24, 2, 0.3), (64, 3, 0.15), (160, 4, 0.10)])
alb = 0.78 + 0.32 * (h - h.mean())
speck = np.random.default_rng(9).random((N, N)) > 0.996
alb = np.where(speck, alb * 1.25, alb)
Image.fromarray((np.clip(np.dstack([alb] * 3), 0, 1) * 255).astype(np.uint8)).save(T + 'rock_grain.png')
gy, gx = np.gradient(h)
nrm = np.dstack([-gx * 14, gy * 14, np.ones_like(h)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(T + 'rock_n.png')

# ---------- 3D value noise ----------
class Noise3:
    def __init__(self, seed, size=32):
        self.g = np.random.default_rng(seed).random((size, size, size)); self.s = size
    def __call__(self, p):
        p = p % self.s
        i = np.floor(p).astype(int); f = p - i
        f = f * f * (3 - 2 * f)
        s = self.s; g = self.g
        def G(dx, dy, dz): return g[(i[:, 0] + dx) % s, (i[:, 1] + dy) % s, (i[:, 2] + dz) % s]
        x00 = G(0, 0, 0) * (1 - f[:, 0]) + G(1, 0, 0) * f[:, 0]
        x10 = G(0, 1, 0) * (1 - f[:, 0]) + G(1, 1, 0) * f[:, 0]
        x01 = G(0, 0, 1) * (1 - f[:, 0]) + G(1, 0, 1) * f[:, 0]
        x11 = G(0, 1, 1) * (1 - f[:, 0]) + G(1, 1, 1) * f[:, 0]
        y0 = x00 * (1 - f[:, 1]) + x10 * f[:, 1]; y1 = x01 * (1 - f[:, 1]) + x11 * f[:, 1]
        return y0 * (1 - f[:, 2]) + y1 * f[:, 2]
    def fbm(self, p, oct=5, ridged=False):
        tot = 0; amp = 0.5; fr = 1.0
        for _ in range(oct):
            v = self(p * fr + 17.3 * fr)
            if ridged: v = 1 - abs(v * 2 - 1)
            tot += v * amp; amp *= 0.5; fr *= 2.03
        return tot

def srgb2lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def hexc(hx): return np.array([(hx >> 16) & 255, (hx >> 8) & 255, hx & 255]) / 255

mat = bpy.data.materials.new('NMR_Rock'); mat.use_nodes = True
nt = mat.node_tree; b = nt.nodes['Principled BSDF']
vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(T + 'rock_grain.png'); tex.image.pack()
mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
nt.links.new(vc.outputs['Color'], mix.inputs[6]); nt.links.new(tex.outputs['Color'], mix.inputs[7])
nt.links.new(mix.outputs[2], b.inputs['Base Color'])
ntex = nt.nodes.new('ShaderNodeTexImage'); ntex.image = bpy.data.images.load(T + 'rock_n.png'); ntex.image.pack()
ntex.image.colorspace_settings.name = 'Non-Color'
nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
nt.links.new(ntex.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
b.inputs['Roughness'].default_value = 0.92

VARIANTS = [
    dict(seed=3, scale=(1.35, 1.0, 0.72), cuts=9, base=0x5b5850, alt=0x6e6a60),
    dict(seed=7, scale=(1.0, 0.9, 0.95), cuts=11, base=0x4c5254, alt=0x5f6666),
    dict(seed=12, scale=(1.6, 1.1, 0.55), cuts=8, base=0x3c3e3b, alt=0x4d4f4a),
    dict(seed=21, scale=(0.9, 0.8, 1.25), cuts=10, base=0x56524a, alt=0x6a6458),
    dict(seed=33, scale=(1.25, 1.2, 0.8), cuts=12, base=0x4a4d48, alt=0x5c605a),
]

for idx, V in enumerate(VARIANTS):
    rng = np.random.default_rng(V['seed']); nz = Noise3(V['seed'])
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    co = np.array([v.co[:] for v in bm.verts])
    co *= np.array(V['scale'])
    # fracture: clamp to random planes -> flat broken faces
    for _ in range(V['cuts']):
        n = rng.normal(size=3); n[2] = abs(n[2]) * 0.8 if rng.random() < 0.6 else n[2] * 0.4
        n /= np.linalg.norm(n)
        ext = np.max(co @ n); d = ext * rng.uniform(0.72, 0.9)
        dot = co @ n
        over = dot > d
        co[over] -= np.outer(dot[over] - d, n) * rng.uniform(0.85, 1.0)
    # weathering along the radial direction
    rad = co / np.linalg.norm(co, axis=1, keepdims=True)
    disp = (nz.fbm(co * 1.6, 5) - 0.5) * 0.22 + (nz.fbm(co * 5.0 + 40, 4, ridged=True) - 0.5) * 0.06
    co += rad * disp[:, None]
    # flat bottom, slightly sunk into the sand
    zmin = co[:, 2].min(); cut = zmin + (co[:, 2].max() - zmin) * 0.18
    co[:, 2] = np.where(co[:, 2] < cut, cut - (cut - co[:, 2]) * 0.08, co[:, 2])
    co[:, 2] -= cut
    for v, p in zip(bm.verts, co): v.co = p
    bm.normal_update()

    # cavity estimate: vertex vs neighbour average along the normal
    cav = np.zeros(len(bm.verts))
    for v in bm.verts:
        avg = sum((e.other_vert(v).co for e in v.link_edges), v.co * 0) / len(v.link_edges)
        cav[v.index] = (v.co - avg).dot(v.normal)
    cav = np.clip(cav / (np.abs(cav).std() * 2.5 + 1e-6), -1, 1)
    nzs = np.array([v.normal.z for v in bm.verts])
    mott = nz.fbm(co * 2.2 + 99, 4)
    base = srgb2lin(hexc(V['base'])); alt = srgb2lin(hexc(V['alt']))
    col = base[None] * (1 - mott[:, None]) + alt[None] * mott[:, None]
    col *= (0.75 + 0.35 * (cav[:, None] * 0.5 + 0.5))                  # cracks darker, edges lighter
    algae = np.clip(nzs, 0, 1) ** 2 * np.clip((nz.fbm(co * 3 + 7, 4) - 0.42) * 3, 0, 1)
    col = col * (1 - algae[:, None] * 0.7) + srgb2lin(hexc(0x3f5a3a))[None] * algae[:, None] * 0.7
    low = np.clip(1 - co[:, 2] / 0.35, 0, 1)
    col *= (1 - 0.35 * low[:, None])                                      # dark contact shadow at the sand
    coralline = (nz.fbm(co * 6 + 3, 3) > 0.68) & (nzs > 0.1)
    col = np.where(coralline[:, None], col * 0.5 + srgb2lin(hexc(0x9a7a80))[None] * 0.5, col)

    me = bpy.data.meshes.new(f'Rock_{idx}'); bm.to_mesh(me); bm.free()
    attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, c in enumerate(col): attr.data[i].color = (*np.clip(c, 0, 1), 1)
    me.color_attributes.active_color = attr
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(f'Rock_{idx}', me); bpy.context.scene.collection.objects.link(ob)
    # box-projected UVs for the tiling grain
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=0.9)
    bpy.ops.object.mode_set(mode='OBJECT'); ob.select_set(False)
    ob.location = (idx * 3.2 - 6.4, 0, 0)

bpy.ops.wm.save_as_mainfile(filepath=OUT + '/rocks.blend', compress=True)
for o in bpy.data.objects: o.location = (0, 0, 0)
kw = dict(filepath=OUT + '/rocks_raw.glb', export_format='GLB', export_yup=True)
try:
    bpy.ops.export_scene.gltf(**kw, export_vertex_color='ACTIVE')
except TypeError:
    bpy.ops.export_scene.gltf(**kw)
print('rocks ok')
