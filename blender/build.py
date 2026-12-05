# New Meridian - themed head build (run with Blender's Python: python3 build.py <in.glb> <out_dir>)
# Theme: broken porcelain head, glowing interior, bleached branch crown with blossoms,
# dark butterflies, drifting ceramic shards.
import bpy, bmesh, sys, math, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

SRC, OUT = sys.argv[1], sys.argv[2]
random.seed(1907)
rng = np.random.default_rng(1907)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
head = bpy.data.objects['HeadOfGaul']

# Skull centre and the direction of the break (face points -X, +Z is up, +Y is viewer-left)
C = Vector((0.75, -0.85, 2.7))
N = Vector((-0.55, 0.45, 0.85)).normalized()

# ─────────────────────────── materials ───────────────────────────
def mat(name, color, rough=0.6, metal=0.0, emis=None, estr=0.0, alpha=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emis:
        b.inputs['Emission Color'].default_value = (*emis, 1)
        b.inputs['Emission Strength'].default_value = estr
    return m

def srgb(h):
    c = [((h >> s) & 255) / 255 for s in (16, 8, 0)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

M_bisque  = mat('NM_Bisque',  srgb(0xd9d2c3), 0.92)
M_glow    = mat('NM_InnerGlow', srgb(0x0c3b30), 0.5, emis=srgb(0x52ffc8), estr=2.2)
M_branch  = mat('NM_Branch',  srgb(0xb4c2b8), 0.82)
M_petal   = mat('NM_Blossom', srgb(0xf4dade), 0.45, emis=srgb(0xffd6e2), estr=0.18)
M_center  = mat('NM_BlossomCenter', srgb(0xc85a7c), 0.5)
M_shard   = mat('CeramicShard', srgb(0xf2ede5), 0.1)

M_wing = bpy.data.materials.new('NM_Butterfly'); M_wing.use_nodes = True
nt = M_wing.node_tree; b = nt.nodes['Principled BSDF']
tex = nt.nodes.new('ShaderNodeTexImage')
tex.image = bpy.data.images.load('/home/claude/work/wing.png'); tex.image.pack()
nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
nt.links.new(tex.outputs['Alpha'], b.inputs['Alpha'])
b.inputs['Roughness'].default_value = 0.4
M_wing.blend_method = 'CLIP' if hasattr(M_wing, 'blend_method') else None
try: M_wing.surface_render_method = 'DITHERED'
except Exception: pass
M_wing.use_backface_culling = False
for m in (M_petal, M_center, M_branch):
    m.use_backface_culling = False

def link(obj):
    bpy.context.scene.collection.objects.link(obj); return obj

def mesh_obj(name, verts, faces, material, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    if uvs is not None:
        uv = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li in poly.loop_indices:
                uv.data[li].uv = uvs[me.loops[li].vertex_index]
    me.materials.append(material)
    me.update()
    return link(bpy.data.objects.new(name, me))

# ─────────────────────────── 1. crack the cranium ───────────────────────────
me = head.data
bm = bmesh.new(); bm.from_mesh(me)
bm.verts.ensure_lookup_table()

def jag(d):
    # angular noise around the break axis -> jagged, porcelain-like outline
    t = d - N * d.dot(N)
    ref = Vector((0, 0, 1)).cross(N).normalized(); ref2 = N.cross(ref)
    a = math.atan2(t.dot(ref2), t.dot(ref))
    return (0.07 * math.sin(5 * a + 0.4) + 0.05 * math.sin(11 * a + 1.3)
            + 0.035 * math.sin(23 * a + 2.1) + 0.02 * math.sin(41 * a))

THRESH = 0.70
inside = set()
for v in bm.verts:
    d = v.co - C
    if d.length < 0.3 or v.co.z < 1.6:
        continue
    dn = d.normalized()
    if dn.dot(N) > THRESH + jag(dn):
        inside.add(v.index)
kill = [f for f in bm.faces if any(v.index in inside for v in f.verts)]
rim_verts = {v for f in kill for v in f.verts if v.index not in inside}
bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context='VERTS')
rim_verts = {v for v in rim_verts if v.is_valid}
rim_edges = [e for e in bm.edges if e.is_boundary and e.verts[0] in rim_verts and e.verts[1] in rim_verts]
print('deleted faces', len(kill), 'rim edges', len(rim_edges))

# Give the broken edge thickness: extrude the rim inward toward the skull centre
me.materials.append(M_bisque); bisque_idx = len(me.materials) - 1
ret = bmesh.ops.extrude_edge_only(bm, edges=rim_edges)
new_v = [g for g in ret['geom'] if isinstance(g, bmesh.types.BMVert)]
for v in new_v:
    v.co = v.co + (C - v.co).normalized() * 0.16
for f in [g for g in ret['geom'] if isinstance(g, bmesh.types.BMFace)]:
    f.material_index = bisque_idx
bm.to_mesh(me); bm.free()
me.update()

# Rim positions on the hole (for rooting the branches)
rim_pts = [head.matrix_world @ v.co for v in me.vertices
           if (v.co - C).length > 0.5 and (v.co - C).normalized().dot(N) > THRESH - 0.12
           and (v.co - C).normalized().dot(N) < THRESH + 0.02]

# ─────────────────────────── 2. glowing interior ───────────────────────────
bvh = BVHTree.FromObject(head, bpy.context.evaluated_depsgraph_get())
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=40, radius=1.0, location=(0, 0, 0))
glow = bpy.context.active_object; glow.name = 'NM_InnerGlow'
gm = glow.data
# Depth of the broken rim along the break axis; the glow never rises above it
rim_depth = sorted((p - C).dot(N) for p in rim_pts)[len(rim_pts) // 4]
for v in gm.vertices:
    dirv = Vector((v.co.x * 1.35, v.co.y * 1.55, v.co.z * 1.75))
    target = dirv.length
    dirn = dirv.normalized()
    hit = bvh.ray_cast(C, dirn, 6.0)
    r = min(target, 1.05)
    if hit[0] is not None:
        r = min(target, hit[3] * 0.86)
    dn = dirn.dot(N)
    if dn > 0.25:
        # under the opening: a recessed bowl of light sitting well below the rim
        bowl = 0.45 + 0.35 * max(0.0, min(1.0, (dn - THRESH) / (1 - THRESH)))
        r = min(r, (rim_depth - bowl) / dn)
    v.co = C + dirn * max(r, 0.35)
gm.materials.append(M_glow)
for p in gm.polygons: p.use_smooth = True

# ─────────────────────────── 3. branch crown ───────────────────────────
polylines = []   # list of (points, radii, depth)
tips = []        # (pos, dir, depth)

def rand_unit():
    v = Vector(rng.normal(size=3)); return v.normalized()

def grow(p, d, r, length, depth):
    pts, rads = [p.copy()], [r]
    steps = max(4, int(length / 0.14))
    seg = length / steps
    for i in range(steps):
        # bend: wander + spread away from the crown axis + gentle up-lift
        out = (p - C); out.z = 0
        out = out.normalized() if out.length > 1e-4 else Vector((0, 0, 0))
        d = (d + rand_unit() * 0.22 + out * 0.09 + Vector((0, 0, 0.02))).normalized()
        p = p + d * seg
        r = r * 0.965
        pts.append(p.copy()); rads.append(r)
    polylines.append((pts, rads, depth))
    if depth >= 4 or r < 0.012:
        tips.append((p, d, depth)); return
    kids = random.choice([2, 2, 3]) if depth < 3 else random.choice([1, 2, 2])
    for k in range(kids):
        axis = d.cross(rand_unit()).normalized()
        ang = math.radians(random.uniform(22, 48))
        nd = (Quaternion(axis, ang) @ d).normalized()
        grow(p, nd, r * 0.72, length * random.uniform(0.62, 0.82), depth + 1)
    # side twigs along the parent
    for _ in range(random.randint(0, 2)):
        i = random.randint(len(pts) // 3, len(pts) - 2)
        tw = (d + rand_unit() * 0.9).normalized()
        q = pts[i]
        tp = [q, q + tw * 0.12, q + tw * 0.24 + rand_unit() * 0.03]
        polylines.append((tp, [rads[i] * 0.4, rads[i] * 0.3, rads[i] * 0.2], depth + 1))
        tips.append((tp[-1], tw, depth + 1))

random.shuffle(rim_pts)
roots = []
for p in rim_pts:
    if all((p - q).length > 0.5 for q in roots):
        roots.append(p)
    if len(roots) >= 10: break
print('roots', len(roots))
for p in roots:
    start = p + (C - p) * 0.25            # begin a little inside the cavity
    out = (p - C).normalized()
    d0 = (out * 1.1 + N * 0.35 + Vector((0, 0, 0.35))).normalized()
    grow(start, d0, 0.13, random.uniform(1.9, 2.6), 0)
# a central trunk rising out of the glow
grow(C + N * 0.4, (N + Vector((0, 0, 1))).normalized(), 0.15, 2.0, 0)

cu = bpy.data.curves.new('NM_BranchCurve', 'CURVE')
cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 1
cu.use_fill_caps = True
for pts, rads, dep in polylines:
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, (q, rr) in enumerate(zip(pts, rads)):
        sp.points[i].co = (*q, 1); sp.points[i].radius = rr
cobj = link(bpy.data.objects.new('NM_Branches', cu))
cobj.data.materials.append(M_branch)
bpy.context.view_layer.objects.active = cobj
for o in bpy.context.selected_objects: o.select_set(False)
cobj.select_set(True)
bpy.ops.object.convert(target='MESH')
branches = bpy.context.active_object; branches.name = 'NM_Branches'
for p in branches.data.polygons: p.use_smooth = True

# ─────────────────────────── 4. blossoms ───────────────────────────
pv, pf, cv, cf = [], [], [], []
def blossom(pos, normal, size):
    q = normal.to_track_quat('Z', 'Y')
    rot = Quaternion(normal, random.uniform(0, 6.28))
    R = (rot @ q).to_matrix()
    base = len(pv)
    pv.append(pos + R @ Vector((0, 0, 0.01 * size)))
    for k in range(5):
        a = k * 2 * math.pi / 5
        for (ang, rad, lift) in [(-0.38, 0.55, 0.12), (-0.2, 0.95, 0.25), (0.0, 1.05, 0.3), (0.2, 0.95, 0.25), (0.38, 0.55, 0.12)]:
            aa = a + ang
            pv.append(pos + R @ (Vector((math.cos(aa) * rad, math.sin(aa) * rad, lift)) * size))
        s = base + 1 + k * 5
        for j in range(4):
            pf.append((base, s + j, s + j + 1))
    cb = len(cv)
    for k in range(6):
        a = k * math.pi / 3
        cv.append(pos + R @ (Vector((math.cos(a) * 0.18, math.sin(a) * 0.18, 0.32)) * size))
    cv.append(pos + R @ Vector((0, 0, 0.4 * size)))
    for k in range(6):
        cf.append((cb + k, cb + (k + 1) % 6, cb + 6))

for pts, rads, dep in polylines:
    if dep < 2: continue
    for i in range(1, len(pts), 3):
        if random.random() < 0.55:
            seg = (pts[min(i + 1, len(pts) - 1)] - pts[i - 1]).normalized()
            nrm = (seg.cross(rand_unit()) + rand_unit() * 0.3).normalized()
            blossom(pts[i] + nrm * rads[i], nrm, random.uniform(0.07, 0.12))
for p, d, dep in tips:
    for _ in range(random.randint(1, 3)):
        nrm = (d + rand_unit() * 0.6).normalized()
        blossom(p + rand_unit() * 0.06, nrm, random.uniform(0.08, 0.13))
mesh_obj('NM_Blossoms', pv, pf, M_petal)
mesh_obj('NM_BlossomCenters', cv, cf, M_center)

# ─────────────────────────── 5. butterflies ───────────────────────────
bv, bf, buv = [], [], []
def butterfly(pos, facing, size, open_ang):
    q = facing.to_track_quat('-Y', 'Z')
    R = q.to_matrix()
    for side in (1, -1):
        base = len(bv)
        hinge_rot = Matrix.Rotation(side * open_ang, 3, 'Y')
        # quad: hinge along body (Y axis), wing spans +/-X
        corners = [(0, 0.5), (1, 0.5), (1, -0.5), (0, -0.5)]
        uvs = [(0, 1), (1, 1), (1, 0), (0, 0)]
        for (x, y), uv in zip(corners, uvs):
            local = hinge_rot @ Vector((x * side, y, 0)) * size
            bv.append(pos + R @ local)
            buv.append(uv)
        bf.append((base, base + 1, base + 2, base + 3) if side == 1 else (base, base + 3, base + 2, base + 1))

placed = []
while len(placed) < 14:
    dirn = (N * 0.7 + rand_unit()).normalized()
    if dirn.z < -0.15: continue
    pos = C + dirn * random.uniform(3.0, 5.2)
    if any((pos - q).length < 1.4 for q in placed): continue
    hit = bvh.find_nearest(pos)
    if hit[0] is not None and hit[3] < 0.5: continue
    placed.append(pos)
    face = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.2, 0.3))).normalized()
    butterfly(pos, face, random.uniform(0.6, 0.95), math.radians(random.uniform(15, 55)))
wings = mesh_obj('NM_Butterflies', bv, bf, M_wing, uvs=buv)

# ─────────────────────────── 6. drifting shards ───────────────────────────
sv, sf = [], []
for i in range(9):
    dirn = (N + rand_unit() * 0.55).normalized()
    pos = C + dirn * random.uniform(2.4, 3.6)
    n = random.randint(5, 7)
    R = rand_unit().to_track_quat('Z', 'Y').to_matrix()
    sz = random.uniform(0.18, 0.42)
    ring = []
    for k in range(n):
        a = k * 2 * math.pi / n + random.uniform(-0.3, 0.3)
        rr = sz * random.uniform(0.5, 1.0)
        ring.append(Vector((math.cos(a) * rr, math.sin(a) * rr, -0.15 * rr * rr / sz)))  # slight curvature
    base = len(sv)
    for v in ring: sv.append(pos + R @ v)
    for v in ring: sv.append(pos + R @ (v + Vector((0, 0, -0.045))))
    sf.append(tuple(base + k for k in range(n)))
    sf.append(tuple(base + n + k for k in reversed(range(n))))
    for k in range(n):
        k2 = (k + 1) % n
        sf.append((base + k, base + n + k, base + n + k2, base + k2))
mesh_obj('NM_Shards', sv, sf, M_shard)

# parent everything under the head so the site's transform applies to all of it
root = link(bpy.data.objects.new('NewMeridianHead', None))
for o in list(bpy.context.scene.objects):
    if o is not root and o.parent is None:
        o.parent = root

for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        print(o.name, len(o.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/head_themed.blend', compress=True)
print('saved')
